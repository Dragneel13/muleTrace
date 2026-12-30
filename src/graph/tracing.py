from decimal import Decimal
from collections import defaultdict
from itertools import groupby
from .store import CFG

def money(value):
    d=Decimal(str(value))
    if not d.is_finite() or d<0: raise ValueError('Invalid amount')
    return d

def trace(edges,seed=None,account=None,amount=None,currency=None,direction='forward',
          hops=5,start=0,end=10**11,minimum=0):
    if (seed is None)==(account is None) or hops<1: raise ValueError('Choose one seed')
    a,b={'forward':('src','dst'),'backward':('dst','src')}[direction]
    unique={e['id']:e for e in edges if start<=e['ts']<=end}
    if len(unique)>CFG['edges']: raise ValueError('Bound graph before tracing')
    root=unique.get(seed)
    if seed is not None and not root: raise ValueError('Seed outside window')
    if root:
        account=root[a]
        currency=currency or root['currency']
        if amount is None: amount=root['amount']
    if not currency or amount is None: raise ValueError('Account reports require amount and currency')
    reported=money(amount)
    pools=defaultdict(list)
    pools[account].append([reported,[]])
    ordered=sorted(unique.values(),key=lambda e:(e['ts'] if a=='src' else -e['ts'],e['id']))
    links=[]
    ambiguous=[]
    excluded=[]
    initial=Decimal(0)
    for ts,batch in groupby(ordered,key=lambda e:e['ts']):
        group=list(batch)
        pending=defaultdict(list)
        if len(group)>1: ambiguous.append([e['id'] for e in group])
        for e in group:
            if currency!=e['currency'] or currency!=e['received']:
                excluded.append(e['id'])
                continue
            left=money(e['amount'])
            if left<money(minimum) and e!=root: continue
            parts=[]
            for lot in pools[e[a]]:
                balance,path=lot
                if not left: break
                if not balance or len(path)>=hops or (not path and root and e!=root): continue
                take=min(left,balance)
                left-=take
                lot[0]-=take
                if not path: initial+=take
                route=path+[e['id']]
                pending[e[b]].append([take,route])
                parts.append(dict(amount=str(take),path=route))
            if parts:
                links.append(dict(id=e['id'],ts=ts,src=e['src'],dst=e['dst'],observed=str(e['amount']),
                    allocated=str(money(e['amount'])-left),parts=parts))
        for node,lots in pending.items(): pools[node].extend(lots)
    terminals=[dict(account=node,amount=str(v),path=p) for node,lots in pools.items() for v,p in lots if v and p]
    return dict(direction=direction,currency=currency,reported=str(reported),attributable=str(initial),
        unresolved=str(reported-initial),terminals=terminals,links=links,tied_batches=ambiguous,
        excluded_currency=excluded,observed_volume=str(sum((money(e['observed']) for e in links),Decimal(0))),
        ambiguity='Plausible FIFO paths only. Unknown balances and competing sources prevent identification of funds.')

