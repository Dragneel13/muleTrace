from collections import defaultdict
from .community import components
from .patterns import detect
from .account_risk import assess
from .store import CFG

def inspect(records,**options):
    cfg=CFG|options
    events=sorted({e['id']:dict(e) for e in records}.values(),key=lambda e:(e['ts'],e['id']))
    graph=defaultdict(list)
    devices=defaultdict(set)
    volume=defaultdict(float)
    for e in events:
        graph[e['src']].append(e)
        if e['src']!=e['dst']: graph[e['dst']].append(e)
        if e.get('device'): devices[e['device']].add(e['src'])
        volume[e['currency']]+=e['amount']
    if len(events)>cfg['edges'] or len(graph)>cfg['nodes']: raise ValueError('Local bounds exceeded')
    patterns=detect(events,cfg)
    for e in events:
        e['priority']=e['risk_score']
        e['factors']=['frozen threshold met'] if e['alert'] else []
        e['patterns']=[p['type'] for p in patterns if e['id'] in p['transactions']]
        e['mitigation']=[]
    parts=components(events,cfg['weight'])
    nodes=[]
    for x,local in graph.items():
        shared=any(len(devices[e.get('device')])>1 for e in local if e['src']==x)
        related=[p for p in patterns if x==p['focus']]
        nodes.append(dict(id=x,transactions=[e['id'] for e in local],
            peers=sorted({e[k] for e in local for k in ('src','dst')}-{x}),
            patterns=[p['type'] for p in related],**assess(x,local,related,shared,cfg)))
    networks=[]
    for group in parts['weak']:
        members=[n for n in nodes if n['id'] in group]
        top=max(members,key=lambda n:n['priority'])
        signals=set().union(*(n['factors'] for n in members))
        independent=signals-{'repeat'}
        # A single split can also be a fan-out. Require corroboration beyond that motif.
        distinct_focus={p['focus'] for p in patterns if p['focus'] in group}
        corroborated='alert' in signals or len(distinct_focus)>1
        candidate=top['priority']>=cfg['candidate'] and len(independent)>=2 and corroborated
        # Attribute each event once, to its alert sender or one focal motif.
        support=defaultdict(list)
        for event in events:
            if event['src'] not in group: continue
            owners=sorted({p['focus'] for p in patterns if p['focus'] in group
                           and event['id'] in p['transactions']})
            if event['alert']: support[event['src']].append(event['id'])
            elif owners: support[owners[0]].append(event['id'])
        contributions=[dict(account=n['id'],events=support.get(n['id'],[]),
            points=min(3,len(support.get(n['id'],[]))),mitigation=n['mitigation']) for n in members]
        networks.append(dict(contributions=contributions,review_points=sum(c['points'] for c in contributions),id='network:'+group[0],accounts=group,priority=top['priority'],
            candidate=candidate,lead=top['id'],signals=sorted(signals),corroborated=corroborated,
            mitigation={n['id']:n['mitigation'] for n in members if n['mitigation']},
            transactions=sorted({i for n in members for i in n['transactions']})))
    networks.sort(key=lambda g:(-g['review_points'],g['id']))
    return dict(schema='investigation-v1',accounts=nodes,timeline=events,patterns=patterns,
        networks=networks,components=parts,volume=dict(volume),alerts=[e['id'] for e in events if e['alert']],
        limitations=['Local review priorities only','No confirmed account labels','Device links simulated'])

def investigate(store,account,**options):
    from .explorer import explore
    result=explore(store,account,**options)
    edges=result.pop('edges')
    links={r['id']:r for r in store.entities(edges)}
    for e in edges:
        if e['id'] in links:
            r=links[e['id']]
            e.update(device=r['device'],bank=r['bank'],entity_origin=r['provenance'])
    response=result|inspect(edges,**{k:v for k,v in options.items() if k in CFG})
    if edges:
        from .store import rows
        ids=','.join(str(int(e['id'])) for e in edges)
        response['source_history']=rows(store.db,f"""select transaction_id id,
            sender_events,receiver_events,pair_events,sender_amount_z,receiver_amount_z
            from 'data/features/benchmark/period=*/*.parquet' where transaction_id in ({ids})""")
    return response

