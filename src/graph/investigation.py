import json,time
from pathlib import Path
from .store import Store,ROOT
from .evidence import inspect,investigate
from .scenarios import examples
from .tracing import trace
from src.models.batch_score import explain,resources,dump

def follow(store,seed=None,account=None,direction='forward',start=0,end=10**11,hops=5,**kwargs):
    from .explorer import explore
    from datetime import datetime,timedelta
    def stamp(t): return datetime(1970,1,1)+timedelta(seconds=t)
    if seed is not None:
        row=store.query('sender',tid=seed)[0]
        origin=row['src' if direction=='forward' else 'dst']
    else: origin=account
    graph=explore(store,origin,stamp(start),stamp(end),direction,hops=hops)
    return trace(graph['edges'],seed,account,direction=direction,start=start,end=end,hops=hops,**kwargs)|dict(limited=graph['limited'])

def main():
    start=time.perf_counter()
    store=Store()
    db=store.db
    root=Path(ROOT)
    report=dict(build=json.loads(Path('reports/graph_build.json').read_text()),fixtures=[])
    expected=[['split','fan_out','pass_through'],['split','merge','fan_out','fan_in'],
              ['cycle','reciprocal'],[],['fan_out']]
    for i,edges in enumerate(examples(db)):
        result=inspect(edges)
        found=sorted({p['type'] for p in result['patterns']})
        candidates=[n for n in result['networks'] if n['candidate']]
        t=trace(edges,seed=edges[0]['id'])
        if i==0: result['complaint_seed']=edges[0]['id']
        result['trace']=t
        dump(root/f'case{i}.json',result)
        report['fixtures'].append(dict(case=i,patterns=found,expected=expected[i],candidate=bool(candidates),
            included=sum(len(n['accounts']) for n in candidates),nodes=len(result['accounts']),
            edges=len(edges),terminal_total=sum(float(v['amount']) for v in t['terminals']),
            reported=t['reported'],hops=max(len(v['path']) for v in t['terminals']),
            strict=all(all(a<b for a,b in zip(times,times[1:])) for times in
                [[next(e['ts'] for e in edges if e['id']==k) for k in v['path']] for v in t['terminals']])))
    tid,account=db.sql("""select transaction_id,sender_account from 'data/investigations/sender.parquet'
        where alert order by transaction_id limit 1""").fetchone()
    times=[]
    for _ in range(5):
        now=time.perf_counter()
        result=investigate(store,account,hops=2,edges=150,nodes=100)
        times.append(round((time.perf_counter()-now)*1000,2))
    result['explanation']=dict(id=tid,**explain(db,tid))
    dump(root/'benchmark.json',result)
    report.update(query_ms=times,account=account,transaction=tid,response_bytes=(root/'benchmark.json').stat().st_size,
        nodes=len(result['accounts']),edges=len(result['timeline']),limited=result['limited'],**resources(start))
    dump(Path('reports/graph_evaluation.json'),report)
    lines=['# Phase 4 graph evaluation','',f"Build and query measurements are for local synthetic data. {report['build']['edges']:,} source edges.",
        '', 'Case | Nodes | Edges | Candidate | Patterns | Terminal INR | Strict',
        '--- | --- | --- | --- | --- | --- | ---']
    for r in report['fixtures']:
        lines.append(' | '.join(str(r[k]) for k in ['case','nodes','edges','candidate','patterns','terminal_total','strict']))
    lines+=['','## Measurements','']+[f'- {k} = {v}' for k,v in report.items() if k!='fixtures']
    lines+=['','See [methods](../docs/graph_engine.md). These are fixture checks only.']
    Path('reports/graph_evaluation.md').write_text('\n'.join(lines))
if __name__=='__main__':
    main()
