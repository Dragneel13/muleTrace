import time
from .store import CFG

def explore(store,account,start='1900-01-01',end='2100-01-01',direction='both',**options):
    cfg=CFG|options
    sides={'forward':['sender'],'backward':['receiver'],'both':['sender','receiver']}[direction]
    deadline=time.monotonic()+cfg['seconds']
    nodes={account}
    frontier={account}
    found={}
    limited=False
    for _ in range(cfg['hops']):
        if not frontier: break
        batch=[]
        for side in sides:
            records=store.query(side,sorted(frontier),start,end,cfg['edges']+1,deadline=deadline)
            limited |= len(records)>cfg['edges']
            batch.extend(records)
        frontier=set()
        for edge in sorted(batch,key=lambda e:(e['ts'],e['id'])):
            new={edge['src'],edge['dst']}-nodes
            if len(nodes)+len(new)>cfg['nodes'] or len(found)>=cfg['edges']:
                limited=True
                continue
            nodes.update(new)
            frontier.update(new)
            found[edge['id']]=edge
    return dict(edges=list(found.values()),limited=limited,frontier=sorted(frontier))

