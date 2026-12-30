from decimal import Decimal
from fastapi import HTTPException
from src.graph.explorer import explore
from src.graph.evidence import inspect
from src.graph.tracing import trace
from src.graph.store import CFG
from ..repositories.ledger import ledger,epoch
from ..repositories.state import session,put,get
from ..core.config import GRAPH,load_subset_info
from ..schemas import Trail

def build(g):
    previous=[]
    if g.previous:
        with session() as db:
            old=get(db,'investigations',g.previous,g.dataset)['body']
        if any(old['request'][k]!=g.model_dump(mode='json')[k] for k in ('start','end','channel')):
            raise HTTPException(422,'Expansion must retain time and channel filters')
        previous=old['timeline']
        if len(previous)>g.edges or len(old['accounts'])>g.nodes:
            raise HTTPException(422,'Expansion bounds cannot discard saved evidence')
        if g.account and g.account not in {a['id'] for a in old['accounts']}:
            raise HTTPException(422,'Expand an account in the saved graph')
    with ledger(g.dataset,g.channel) as l:
        root=l.detail(g.transaction) if g.transaction is not None else None
        account=g.account or root['dst' if g.direction=='backward' else 'src']
        if root and (not epoch(g.start)<=root['ts']<=epoch(g.end) or g.channel and root['channel']!=g.channel):
            raise HTTPException(422,'Seed outside filters')
        sub=explore(l,account,g.start,g.end,g.direction,hops=g.hops,nodes=g.nodes,edges=g.edges,seconds=GRAPH)
        limited=sub['limited'] or getattr(l,'filtered_cap',False)
        unique={}
        nodes=set()
        for e in previous+([root] if root else [])+sub['edges']:
            if e['id'] in unique: continue
            add={e['src'],e['dst']}
            if len(nodes|add)>g.nodes or len(unique)>=g.edges:
                limited=True
                continue
            nodes.update(add)
            unique[e['id']]=e
        events=list(unique.values())
        if root and root['id'] not in unique: raise HTTPException(422,'Increase limits to include seed')
        if not events or account not in nodes: raise HTTPException(404,'No matching activity within bounds')
        links=l.entities(events)
        for r in links:
            unique[r['id']].update(device=r['device'],bank=r['bank'],entity_origin=r['provenance'])
    result=inspect(events)
    subset=load_subset_info()
    is_subset_graph=bool(subset) and not g.dataset.startswith('case')
    result.update(dataset=g.dataset,request=g.model_dump(mode='json'),graph_config=CFG,limited=limited,
        incomplete=True,frontier=sub['frontier'],timed_out=False,
        scope='bounded local graph (subset coverage)' if is_subset_graph else 'bounded local graph')
    if is_subset_graph:
        result['graph_coverage']='subset'
        result['coverage_disclosure']='Incomplete graph coverage: built on the representative cloud benchmark subset, not the full 9.5M ledger.'
    if isinstance(g,Trail):
        if not root and (not g.currency or g.amount is None): raise HTTPException(422,'Account traces require amount and currency')
        t=trace(events,g.transaction,g.account,g.amount,g.currency,g.direction,g.hops,epoch(g.start),epoch(g.end),g.minimum)
        result.update(t,terminal_amount=str(sum((Decimal(v['amount']) for v in t['terminals']),Decimal(0))),
            convention='FIFO with strict timestamp batches. No recovery or ownership implied.')
    return result

def save_graph(g):
    result=build(g)
    with session(True) as db:
        record=put(db,'traces' if isinstance(g,Trail) else 'investigations',g.dataset,result)
    return dict(id=record['id'],**result)

