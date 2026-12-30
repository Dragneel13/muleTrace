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

def snapshot(dataset,e):
    if e.kind in ('transaction','alert'):
        if not e.ref.lstrip('-').isdigit(): raise HTTPException(422,'Integer ID required')
        item=(alert if e.kind=='alert' else transaction)(int(e.ref),dataset)
    elif e.kind=='account': item=profile(e.ref,Window(dataset=dataset))
    else:
        with session() as db: item=get(db,e.kind+'s',e.ref,dataset)['body']
    return dict(graph_config=CFG,artifact_ns=version(dataset),snapshot=item,
        model_version=None if dataset.startswith('case') else json.loads(
            Path('artifacts/models/frozen.json').read_text())['version'])

def attach(db,c,e,snap):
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
def cases(dataset:Dataset|None=None,status:str|None=Query(None,max_length=30),q:str=Query('',max_length=100),offset:int=Query(0,ge=0,le=1000000),
          limit:int=Query(25,ge=1,le=100))->Page:
    with session() as db:
        from ...repositories.state import search_cases
        return search_cases(db,dataset,status,q,offset,limit)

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
    if not 0<=index<=4: raise HTTPException(404,'Unknown scenario')
    return fixture('case'+str(index))

@router.get('/scenarios')
def scenarios()->Result:
    return dict(simulated=True,items=[dict(id=i,dataset='case'+str(i),events=len(scenario_events(i))) for i in range(5)])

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

