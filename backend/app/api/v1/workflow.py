from typing import get_args
from pydantic import NaiveDatetime
import time,json
from pathlib import Path
from fastapi import APIRouter,HTTPException,Query
from ...repositories.state import session,listing,get,put,audit
from ...repositories.ledger import fixture,version
from ...schemas import Dataset,Key,Create,Update,Entity,Decision,Note,Result,Playback,Page
from .data import transaction,alert,profile,Window
from src.graph.store import CFG
from src.graph.evidence import inspect

router=APIRouter()

from typing import Annotated
from ...schemas.intelligence import Bundle, Scope
from ...services.copilot.evidence import assertions, merge, digest
from ...services.review import reference_for, REFERENCES
from ...repositories.ledger import ledger,epoch
from .data import explain


@router.get('/references')
def references()->Result:
    return dict(version=REFERENCES['version'],items=[dict(id=k,title=v[1],rationale=v[2])
        for k,v in REFERENCES['profiles'].items()])


def snapshot(dataset,e):
    bounds={k:getattr(e,k) for k in ('start','end') if getattr(e,k,None) is not None}
    try: window=Window(dataset=dataset,**bounds)
    except ValueError as exc: raise HTTPException(422,'Invalid comparison interval') from exc
    comparison=model=None
    if e.profile and e.kind!='account': raise HTTPException(422,'Select an account before comparing')
    if e.kind in ('transaction','alert'):
        if not e.ref.removeprefix('-').isdigit() or len(e.ref)>10: raise HTTPException(422,'Integer ID required')
        item=(alert if e.kind=='alert' else transaction)(int(e.ref),dataset)
        ts=item['transaction']['ts']
        if not epoch(window.start)<=ts<=epoch(window.end):
            raise HTTPException(404,'Transaction outside the selected interval')
        item['patterns']=[p for p in item['patterns'] if epoch(window.start)<=p['window'][0] and p['window'][1]<=ts]
        if item['transaction']['risk_score'] is not None: model=explain(int(e.ref),dataset)
    elif e.kind=='account':
        item=profile(e.ref,window)
        if e.profile:
            with ledger(dataset) as store:
                comparison=reference_for(store,e.ref,e.profile,epoch(window.start),epoch(window.end))
    else:
        with session() as db: item=get(db,e.kind+'s',e.ref,dataset)['body']
        if any(not epoch(window.start)<=v['ts']<=epoch(window.end) for v in item['timeline']):
            raise HTTPException(409,'Saved investigation outside the selected interval')
    bundle=assertions(dataset,e.kind,e.ref,item,comparison,model)
    return dict(graph_config=CFG,artifact_ns=version(dataset),snapshot=item,
        assertions=bundle.model_dump(mode='json'),fingerprint=digest(bundle.model_dump(mode='json')),
        model_version=None if dataset.startswith('case') else item.get('transaction',{}).get('model_version')
        or json.loads(Path('artifacts/models/frozen.json').read_text())['version'])


@router.get('/evidence')
def evidence(e:Annotated[Scope,Query()])->Bundle:
    if e.kind=='case':
        if e.profile: raise HTTPException(422,'Choose an account')
        with session() as db:
            get(db,'cases',e.ref,e.dataset)
            return merge(e.dataset,e.ref,[r['body'] for r in listing(db,'evidence',e.ref)],
                         listing(db,'decisions',e.ref))
    return Bundle.model_validate(snapshot(e.dataset,e)['assertions'])


def attach(db,c,e,snap):
    previous=listing(db,'evidence',c['id'])
    if any(r['body'].get('fingerprint')==snap['fingerprint'] for r in previous): return
    snap['sequence']=len(previous)+1
    put(db,'entities',c['dataset'],dict(kind=e.kind,ref=e.ref),c['id'])
    put(db,'evidence',c['dataset'],snap,c['id'])
    audit(db,c,'attached '+e.kind+' '+e.ref,e.reason)

@router.post('/cases')
def create(e:Create)->Result:
    snap=snapshot(e.dataset,e)
    with session(True) as db:
        c=put(db,'cases',e.dataset,dict(title=e.title,status='Open',priority='Medium'))
        audit(db,c,'created',e.reason)
        attach(db,c,e,snap)
        return c

@router.get('/cases')
def cases(start:NaiveDatetime|None=None,end:NaiveDatetime|None=None,dataset:Dataset|None=None,status:str|None=Query(None,max_length=30),q:str=Query('',max_length=100),offset:int=Query(0,ge=0,le=1000000),
          limit:int=Query(25,ge=1,le=100))->Page:
    with session() as db:
        from ...repositories.state import search_cases
        return search_cases(db,dataset,status,q,offset,limit,start,end)

@router.get('/cases/{key}')
@router.get('/cases/{key}/export')
def details(key:Key)->Result:
    with session() as db:
        return get(db,'cases',key)|{name:listing(db,name,key) for name in ('entities','notes','decisions','evidence','audit')}

@router.patch('/cases/{key}')
def update(key:Key,e:Update)->Result:
    changes=e.model_dump(exclude_none=True,exclude={'reason'})
    if not changes: raise HTTPException(422,'Specify status or priority')
    with session(True) as db:
        c=get(db,'cases',key)
        audit(db,c,'updated',e.reason,c['body'])
        return put(db,'cases',c['dataset'],c['body']|changes,key=key)

@router.post('/cases/{key}/entities')
def entity(key:Key,e:Entity)->Result:
    with session() as db: c=get(db,'cases',key)
    snap=snapshot(c['dataset'],e)
    with session(True) as db: attach(db,c,e,snap)
    return details(key)

@router.post('/cases/{key}/notes')
def note(key:Key,e:Note)->Result:
    with session(True) as db:
        c=get(db,'cases',key)
        audit(db,c,'note',e.reason)
        return put(db,'notes',c['dataset'],e.model_dump(),key)

@router.post('/cases/{key}/decisions')
def decision(key:Key,e:Decision)->Result:
    with session(True) as db:
        c=get(db,'cases',key)
        old=listing(db,'decisions',key)
        audit(db,c,e.outcome,e.reason,old[0]['body'] if old else None)
        return put(db,'decisions',c['dataset'],e.model_dump(),key)

@router.post('/alerts/{tid}/reviews')
def review(tid:int,e:Decision,dataset:Dataset='benchmark')->Result:
    alert(tid,dataset)
    with session(True) as db:
        old=listing(db,'reviews',str(tid),dataset)
        put(db,'audit',dataset,dict(action=e.outcome,reason=e.reason,previous=old[0]['body'] if old else None),str(tid))
        return put(db,'reviews',dataset,e.model_dump(),str(tid))

def scenario_events(index):
    if 'case'+str(index) not in get_args(Dataset): raise HTTPException(404,'Unknown scenario')
    return fixture('case'+str(index))

@router.get('/scenarios')
def scenarios()->Result:
    goals={
        'case0':('Reported scam','Follow the reported payment and review its destinations.'),
        'case1':('Split & merge','Compare movement with the amount attributable to the first transfer.'),
        'case2':('Circular activity','Check directed paths for returning funds.'),
        'case3':('Shared device','Check for independent transfer evidence beyond shared device use.'),
        'case4':('Payroll','Check whether a large fan-out warrants escalation.'),
        'case5':('Synthetic payroll history','Compare two simulated monthly distributions.')}
    items=[]
    for dataset in get_args(Dataset):
        if dataset=='case5': continue  # Additional comparison fixture, not a sixth original scenario.
        if not dataset.startswith('case'): continue
        try: events=fixture(dataset)
        except FileNotFoundError: continue
        if not events: continue
        title,objective=goals.get(dataset,(dataset,'Inspect available evidence.'))
        items.append(dict(dataset=dataset,id=int(dataset[4:]),title=title,objective=objective,
            events=len(events),seed=events[0]['id'],required='Synthetic transaction timeline',
            steps=['Replay','Inspect network']+(['Trace principal'] if dataset=='case1' else []),
            complete='Review findings at the final observed event',example=13000 if dataset=='case1' else None))
    return dict(simulated=True,items=items)

@router.get('/scenarios/{index}')
@router.get('/scenarios/{index}/transactions')
def scenario(index:int)->Result:
    return dict(dataset='case'+str(index),simulation=True,**inspect(scenario_events(index)))

@router.post('/scenarios/{index}/start')
def start(index:int)->Result:
    events=scenario_events(index)
    with session(True) as db:
        return put(db,'sessions','case'+str(index),dict(clock=events[0]['ts'],updated=time.time(),playing=False,speed=1))

@router.get('/replays/{key}')
def replay_state(key:Key)->Result:
    return playback(key)

@router.post('/replays/{key}')
def playback(key:Key,e:Playback|None=None)->Result:
    with session(True) as db:
        r=get(db,'sessions',key)
        events=fixture(r['dataset'])
        b=r['body']
        now=time.time()
        clock=b['clock']+((now-b['updated'])*b['speed'] if b['playing'] else 0)
        if e:
            if e.action=='reset': clock=events[0]['ts']
            if e.action=='seek': clock=events[min(e.index,len(events)-1)]['ts']
            if e.action=='step': clock=next((v['ts'] for v in events if v['ts']>clock),events[-1]['ts'])
            b.update(playing=e.action=='play',speed=e.speed)
        clock=min(clock,events[-1]['ts'])
        b.update(clock=clock,updated=now,playing=b['playing'] and clock<events[-1]['ts'])
        if e: put(db,'sessions',r['dataset'],b,key=key)
        return dict(id=key,dataset=r['dataset'],simulation=True,state=b,**inspect([v for v in events if v['ts']<=clock]))



@router.get('/cases/{key}/report.pdf')
def case_pdf(key:Key):
    from fastapi import Response
    from ...services.case_report import render_case
    case=details(key)
    try:
        pdf=render_case(case)
    except RuntimeError as exc:
        raise HTTPException(503,'PDF generation is unavailable') from exc
    return Response(pdf,media_type='application/pdf',headers={
        'Content-Disposition':f'attachment; filename="MuleTrace-{key}.pdf"',
        'Cache-Control':'private, no-store'})
