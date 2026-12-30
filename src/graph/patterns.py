from collections import defaultdict,Counter
from .store import CFG

def detect(edges,cfg=CFG):
    history=defaultdict(list)
    out={}
    def emit(kind,node,events,why,strength='structural'):
        events=sorted(events,key=lambda e:(e['ts'],e['id']))
        out.setdefault((kind,node),dict(type=kind,focus=node,
            accounts=sorted({e[k] for e in events for k in ('src','dst')}),
            transactions=[e['id'] for e in events],window=[events[0]['ts'],events[-1]['ts']],
            observed=dict(events=len(events),seconds=events[-1]['ts']-events[0]['ts']),
            explanation=why,strength=strength,context='Local observation only',
            limitation='Routine payments can have this shape. No proof of causal flow.'))
    for e in sorted(edges,key=lambda e:(e['ts'],e['id'])):
        for node,peer in [('src','dst'),('dst','src')]:
            x=e[node]
            past=history[x]
            recent=[v for v in past if e['ts']-v['ts']<=cfg['window']]
            same=[v for v in recent if v[node]==x]+[e]
            if len({v[peer] for v in same})>=cfg['fan']:
                emit('fan_out' if node=='src' else 'fan_in',x,same,'Multiple distinct counterparties in one window')
                old={v[peer] for v in past if v[node]==x and e['ts']-v['ts']>cfg['window']}
                if old and len({v[peer] for v in same}-old)>=cfg['fan']:
                    emit('turnover',x,same,'Several peers absent from older local history')
            if node=='src':
                pair=[v for v in recent if {v['src'],v['dst']}=={x,e['dst']} and v['ts']<e['ts']]
                if len(pair)>=2 and any(v['dst']==x for v in pair):
                    emit('reciprocal',x,pair+[e],'Repeated pair with reverse direction')
                def compatible(v):
                    return v['currency']==v['received']==e['currency']==e['received']
                incoming=[v for v in recent if v['dst']==x and v['ts']<e['ts'] and compatible(v)]
                for v in incoming:
                    group=[r for r in same if r['ts']>v['ts'] and compatible(r)]
                    if len({r['dst'] for r in group})>=2 and .8<=sum(r['amount'] for r in group)/v['amount']<=1.05:
                        emit('split',x,[v]+group,'Several later payments approximate one receipt','flow')
                    if .8<=e['amount']/v['amount']<=1.05:
                        emit('pass_through',x,[v,e],'Similar amount forwarded rapidly','flow')
                if len({v['src'] for v in incoming})>=2 and .8<=e['amount']/sum(v['amount'] for v in incoming)<=1.05:
                    emit('merge',x,incoming+[e],'Payment approximates combined recent receipts','flow')
            past.append(e)
    # Keep one earliest arrival per node and depth per seed.
    ordered=sorted(edges,key=lambda e:e['ts'])
    for first in ordered:
        paths={(first['dst'],1):[first]}
        for e in ordered:
            if not first['ts']<e['ts']<=first['ts']+cfg['window']: continue
            for depth in range(1,cfg['cycle']):
                p=paths.get((e['src'],depth))
                if not p or p[-1]['ts']>=e['ts']: continue
                if e['dst']==first['src'] and depth>=2:
                    emit('cycle',first['src'],p+[e],'Strictly ordered return walk','flow')
                paths.setdefault((e['dst'],depth+1),p+[e])
    return list(out.values())

