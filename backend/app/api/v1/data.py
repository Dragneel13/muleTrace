from pydantic import Field
from ...services.review import compare
from fastapi import APIRouter,Query,HTTPException
from typing import Annotated,Literal,get_args
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
from ...schemas import Dataset,Window,Search,Result,Page,Graph,Trail,Trace,Network,Key
from ...repositories.ledger import ledger,version,rows,epoch,explanation,model
from ...repositories.state import session,listing,get,review_map
from ...core.config import ROOT,MODEL,ACTOR,IS_CLOUD,MODE,load_subset_info
from ...core.security import get_actor
from ...services.graph import build,save_graph

router=APIRouter()
Filters=Annotated[Search,Query()]
@router.get('/health')
def health()->Result:
    return {'status':'ok'}

@router.get('/readiness')
def readiness()->Result:
    files=[MODEL,MODEL.parent/'frozen.json',ROOT/'sender.parquet',ROOT/'receiver.parquet',ROOT/'scores.parquet']
    files.extend(ROOT/f'case{i}.json' for i in range(5))
    files.extend(Path('data/demo')/name for name in ('accounts.parquet','sessions.parquet'))
    missing=[str(f) for f in files if not f.is_file()]
    for part in ('train','validation','test'):
        if not any(Path('data/features/benchmark').glob(f'period={part}/*.parquet')):
            missing.append('Phase 2 features '+part)
    if missing:
        detail='Service artifacts incomplete' if IS_CLOUD else 'Restore frozen artifacts or rebuild graph storage: '+str(missing)
        raise HTTPException(503,detail)
    with session() as db:
        if IS_CLOUD: db.exec_driver_sql('SELECT 1').scalar()
        else: get(db,'analysts',ACTOR)
    with ledger('benchmark') as l: l.db.execute('select * from ledger limit 1')
    subset=load_subset_info()
    return dict(database=True,graph=True,model=model(MODEL.stat().st_mtime_ns).key,status='ready',
        mode=MODE,subset=bool(subset),profile=subset['profile'] if subset else 'full-local')

@router.get('/system/info')
def info()->Result:
    from ...services.copilot.provider import enabled as copilot_cloud_enabled
    subset=load_subset_info()
    return dict(actor=get_actor(),mode='cloud demo' if IS_CLOUD else 'local simulation',
        datasets=get_args(Dataset),
        authentication='session-cookie + csrf' if IS_CLOUD else 'loopback demo only',
        copilot_cloud_available=copilot_cloud_enabled(),
        subset=subset)

@router.get('/datasets/{dataset}')
def catalogue(dataset:Dataset)->Result:
    try:
        subset=load_subset_info()
        with ledger(dataset) as l:
            schema=[r[0:2] for r in l.db.execute('describe ledger').fetchall()]
            n=l.db.sql('select count(*) from ledger').fetchone()[0]
            is_subset=bool(subset) and not l.fixture
            out=dict(dataset=dataset,records=n,columns=schema,modified_epoch=version(dataset)/1e9,
                status='processed',compatibility='graph only' if l.fixture else 'benchmark replay' if l.demo else 'CTGI',
                provenance='synthetic scenario' if l.fixture else 'simulated Indian localization' if l.demo else 'synthetic SAML-D',
                quality='fixture checks only' if l.fixture else json.loads(Path('reports/dataset_audit.json').read_text())['invalid including missing'])
            if is_subset:
                out.update(
                    provenance=('selected subset · ' + out['provenance']),
                    quality_scope='Original full 9.5M benchmark audit (not recomputed on subset)',
                    subset=subset,
                )
            return out
    except FileNotFoundError: return dict(dataset=dataset,status='unavailable')

@router.get('/datasets')
def datasets()->Result:
    return dict(items=[catalogue(d) for d in get_args(Dataset)])

@lru_cache(32)
def dashboard_data(dataset,start,end,stamp):
    snapshot=ROOT/f'{dataset}-{stamp}.json'
    if (start,end)==(-2208988800,4102444800) and snapshot.exists():
        return json.loads(snapshot.read_text())
    with ledger(dataset) as l:
        db=l.db
        where=' from ledger where ts between ? and ? '
        def run(cols,suffix=''): return rows(db,'select '+cols+where+suffix,[start,end])
        return dict(overview=run('count(*) transactions,coalesce(countif(alert),0) alerts')[0],
            trends=run('ts//86400 day_number,count(*) transactions,countif(alert) alerts','group by all order by 1'),
            tiers=run('tier,count(*) n','group by all'),channels=run('channel,count(*) n','and alert group by all'),
            volumes=run('currency,sum(amount) amount','group by all'),
            recent=run('*','and alert order by ts desc,id limit 10'),
            score_status='unavailable' if l.fixture else ('original full-history frozen CTGI scores (subset view)' if load_subset_info() else 'frozen benchmark scores'))

@router.get('/dashboard')
@router.get('/dashboard/overview')
def dashboard(w:Annotated[Window,Query()])->Result:
    """Daily trends, volumes by payment currency, recent alerts and saved local candidate counts."""
    d=w.dataset
    with session() as db:
        cases=listing(db,'cases',dataset=d)
        graphs=listing(db,'investigations',dataset=d)
    active=lambda r:w.start.isoformat()[:19]<=r['created'][:19]<=w.end.isoformat()[:19]
    subset=load_subset_info()
    return dict(dataset=d,**dashboard_data(d,epoch(w.start),epoch(w.end),version(d)),
        cases=Counter(c['body']['status'] for c in cases if active(c)),
        saved_candidate_occurrences=sum(n['candidate'] for r in graphs if active(r) for n in r['body']['networks']),
        subset=subset if (subset and not d.startswith('case')) else None)

@router.get('/context')
def restore(dataset:Dataset, account:Key|None=None,tx:int|None=None,originTx:int|None=None,
            graph:Key|None=None,trace:Key|None=None,case:Key|None=None,replay:Key|None=None,
            revision:str|None=Query(None,max_length=32))->Result:
    current=str(version(dataset))
    if revision and revision!=current: raise HTTPException(409,'Dataset version changed')
    with session() as db:
        for table,key in [('investigations',graph),('traces',trace),('cases',case),('sessions',replay)]:
            if key: get(db,table,key,dataset)
    if account or tx is not None or originTx is not None:
        with ledger(dataset) as l:
            if account and not l.db.execute('select 1 from ledger where src=? or dst=? limit 1',[account,account]).fetchone():
                raise HTTPException(404,'Account unavailable')
            for tid in {tx,originTx}-{None}: l.detail(tid)
    return dict(dataset=dataset,revision=current)

class Queue(Search):
    hours:int=Field(24,ge=1,le=168)
    rank:Literal['priority','age','reason']='priority'

class Sample(Search):
    seed:int=Field(0,ge=0,le=4294967295)
    alerts_only:bool=False

@router.get('/queue')
def queue(s:Annotated[Queue,Query()])->Page:
    with ledger(s.dataset) as l: return l.search(s,'groups')

@router.get('/sample')
def sample(s:Annotated[Sample,Query()])->Result:
    with ledger(s.dataset) as l: return l.search(s,'sample')

@router.get('/transactions')
def transactions(s:Filters)->Page:
    with ledger(s.dataset) as l: return l.search(s,'transactions')

@router.get('/alerts')
def alerts(s:Filters)->Page:
    with ledger(s.dataset) as l:
        return l.search(s)|dict(availability='unavailable' if l.fixture else 'available')

@router.get('/transactions/{tid}')
def transaction(tid:int,dataset:Dataset='benchmark')->Result:
    with ledger(dataset) as l: e=l.detail(tid)
    graph=build(Graph(transaction=tid,dataset=dataset,hops=1,edges=50))
    return dict(dataset=dataset,transaction=e,review=review_map(dataset).get(str(tid),'Pending Review'),
        patterns=[p for p in graph['patterns'] if tid in p['transactions']],limited=graph['limited'],
        explanation='unavailable' if e['risk_score'] is None else f'/api/v1/transactions/{tid}/explanation?dataset={dataset}')

@router.get('/alerts/{tid}')
def alert(tid:int,dataset:Dataset='benchmark')->Result:
    item=transaction(tid,dataset)
    if not item['transaction']['alert']: raise HTTPException(404,'Not an alert')
    return item

@router.get('/transactions/{tid}/explanation')
def explain(tid:int,dataset:Dataset='benchmark')->Result:
    """Lazy TreeSHAP on the original benchmark features only."""
    with ledger(dataset) as l:
        e=l.detail(tid)
        if l.fixture: return dict(dataset=dataset,status='unavailable')
    try:
        result=explanation(dataset,tid,(version(dataset),MODEL.stat().st_mtime_ns))
    except (OSError,HTTPException) as exc:
        if isinstance(exc,HTTPException) and exc.status_code!=503: raise
        return dict(dataset=dataset,id=tid,status='unavailable',reason='TreeSHAP source artifact unavailable')
    return dict(dataset=dataset,id=tid,provenance=e['provenance'],partition_name=e['partition_name'],**result)

@router.get('/accounts')
def accounts(s:Filters)->Page:
    with ledger(s.dataset) as l: return l.search(s,'accounts')

@router.get('/accounts/{account}/transactions')
def history(account:Key,s:Filters)->Page:
    with ledger(s.dataset) as l: return l.search(s,'history',account)

@router.get('/accounts/{account}/counterparties')
def peers(account:Key,s:Filters)->Page:
    with ledger(s.dataset) as l: return l.search(s,'counterparties',account)

@router.get('/accounts/{account}')
@router.get('/accounts/{account}/risk')
@router.get('/accounts/{account}/devices')
def profile(account:Key,w:Annotated[Window,Query()])->Result:
    graph=build(Graph(**w.model_dump(),account=account,hops=1))
    local=next(a for a in graph['accounts'] if a['id']==account)
    devices=sorted({e['device'] for e in graph['timeline'] if e.get('device') and e['src']==account})
    metadata=None
    if w.dataset=='replay':
        with ledger(w.dataset) as l:
            metadata=rows(l.db,"from 'data/demo/accounts.parquet' where account_id=?",[account])
    with ledger(w.dataset) as l:
        windows=compare(l.db,account,epoch(w.start),epoch(w.end))
    return dict(dataset=w.dataset,windows=windows,account=local,limited=graph['limited'],kyc='unavailable',
        devices=devices,device_status='simulated' if devices else 'unavailable',simulated_profile=metadata,
        incoming=[e for e in graph['timeline'] if e['dst']==account],outgoing=[e for e in graph['timeline'] if e['src']==account])

@router.post('/investigations/network')
@router.post('/investigations/expand')
@router.post('/investigations/patterns')
@router.post('/investigations/clusters')
def network(g:Graph)->Network:
    """Save and return a bounded graph. Supply previous to merge a saved expansion."""
    return save_graph(g)

@router.get('/investigations/{key}')
def saved(key:Key)->Network:
    with session() as db: return dict(id=key,**get(db,'investigations',key)['body'])

@router.post('/traces')
def create_trace(g:Trail)->Trace:
    """Save a hypothetical FIFO flow with strictly ordered hops."""
    return save_graph(g)

@router.get('/traces/{key}')
def saved_trace(key:Key)->Trace:
    with session() as db: return dict(id=key,**get(db,'traces',key)['body'])

from ...schemas.intelligence import Assumptions, Impact
from ...services.review import project


@router.get('/evaluation/impact')
def impact(inputs:Annotated[Assumptions,Query()])->Impact:
    try:
        result=json.loads(Path('reports/model_evaluation.json').read_text())['test']
        policy=json.loads(Path('reports/threshold_analysis.json').read_text())
        frozen=json.loads(Path('artifacts/models/frozen.json').read_text())
        if policy!=frozen: raise ValueError('Policy mismatch')
        points=[project(k,result[k]['matrix'],policy['thresholds'][k]['high'],inputs)
                for k in ('BGT','CTGI') if k in result and k in policy['thresholds']]
        points=[p for p in points if p is not None]
        comparable=len(points)==2 and len({(p.n,p.tp+p.fn) for p in points})==1
        return Impact(version='impact-v1',artifact=policy['version'],coverage='Synthetic SAML-D · held-out test',
            comparable=comparable,points=points,warning=None if comparable else
            'Comparable held-out counts unavailable. Do not compare models.')
    except (OSError,KeyError,TypeError,ValueError) as exc:
        raise HTTPException(503,'Frozen operating point files unavailable or inconsistent') from exc


@router.get('/evaluation/{section}')
def evaluation(section:Literal['comparison','ablation','confusion','pr','thresholds','capacity','shap','graph','card'])->Result:
    files={'ablation':'ablation_study','pr':'model_charts/curves','shap':'shap_CTGI','graph':'graph_evaluation','thresholds':'threshold_analysis'}
    if section=='card': result=Path('docs/model_card.md').read_text()
    else:
        result=json.loads(Path('reports/'+files.get(section,'model_evaluation')+'.json').read_text())
        if section=='pr' and Path('reports/ui_precision_recall.json').exists():
            result['display_ctgi']=json.loads(Path('reports/ui_precision_recall.json').read_text())
        if section in ('confusion','capacity'):
            result={k:v['matrix' if section=='confusion' else 'capacity'] for k,v in result['test'].items()}
    return dict(warning='Synthetic benchmark only. No validation on real Indian banking traffic.',
        benchmark_scope='Frozen test partition (1,384,809 transactions) from the original 9,504,852-row benchmark. Independent of the serving subset.',
        result=result)

