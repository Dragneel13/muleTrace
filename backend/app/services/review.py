from collections import defaultdict
from hashlib import sha256
import json


def grouped(events, reviews, filters, clock, links):
    buckets = defaultdict(dict)
    for event in events:
        tid = str(event['id'])
        aid = str(event.get('alert_id', tid))
        ts = event.get('ts')
        family = ('case', links[tid]) if tid in links else (
            'sender', event['src'], event['channel'], event['tier'])
        width = filters.hours * 3600
        key = (filters.dataset, family, width, ts // width if ts is not None else aid)
        buckets[key][aid] = dict(event, alert_id=aid, review=reviews.get(aid, 'Pending Review'))
    result = []
    for key, members in buckets.items():
        alerts = sorted(members.values(), key=lambda a: a['alert_id'])
        tx = {a['id']: a for a in alerts}
        pending = sum(a['review'] == 'Pending Review' for a in alerts)
        gross = defaultdict(float)
        for a in tx.values():
            gross[a['currency']] += a['amount']
        age = None if clock is None or any(a.get('ts') is None for a in alerts) else clock - min(a['ts'] for a in alerts)
        repeated = len(tx) > 1
        priority = 2 * bool(pending) + int(repeated)
        reason = ('Pending' if pending else 'Reviewed') + (' · repeat activity' if repeated else ' · single event')
        result.append(dict(id=sha256(json.dumps(key).encode()).hexdigest()[:24],
            relation=list(key[1]), members=alerts, transactions=len(tx), pending=pending,
            priority=priority, reason=reason, age=age, gross=gross, exposure=None))
    result.sort(key=lambda g: ((-g['priority'] if filters.rank == 'priority' else
        g['reason'] if filters.rank == 'reason' else 0), -(g['age'] if g['age'] is not None else -1), g['id']))
    return dict(dataset=filters.dataset, total=len(result), alerts=sum(len(g['members']) for g in result),
        transactions=len({a['id'] for g in result for a in g['members']}),
        items=result[filters.offset:filters.offset+filters.limit], offset=filters.offset, limit=filters.limit)


def compare(db, account, start, end):
    lo, hi = db.execute('select min(ts),max(ts) from ledger').fetchone()
    if hi is None or min(hi,end) < max(lo,start):
        return []
    stop = min(hi,end) + 1
    split = max(lo,start,stop-7*86400)
    begin = max(lo,start,split-28*86400)
    result = []
    for left,right in ((begin,split),(split,stop)):
        days = db.execute('select count(distinct ts//86400) from ledger where ts>=? and ts<?',[left,right]).fetchone()[0]
        events = db.execute('''select id, ts, src, dst, amount, currency, alert from ledger
            where ts>=? and ts<? and (src=? or dst=?) order by ts,id''',[left,right,account,account]).fetchall()
        peers, inbound, outbound, alerts = set(), defaultdict(float), defaultdict(float), []
        for tid, ts, src, dst, amount, currency, alert in events:
            if alert: alerts.append(tid)
            if src == dst: continue
            peers.add(dst if src == account else src)
            (outbound if src == account else inbound)[currency] += amount
        result.append(dict(start=left,end=right,days=days,count=len(events),rate=len(events)/days if days else None,
            first=events[0][1] if events else None,last=events[-1][1] if events else None,
            incoming=inbound,outgoing=outbound,peers=len(peers),alerts=alerts,
            examples=[e[0] for e in events[:3]],senders=sum(e[3]==account and e[2]!=account for e in events),
            recipients=sum(e[2]==account and e[3]!=account for e in events)))
    return result

from fractions import Fraction
from ..schemas.intelligence import Assumptions, Projection


def project(model, matrix, cutoff, inputs: Assumptions):
    (tn,fp),(fn,tp)=matrix
    if any(type(x) is not int or x<0 for x in [tn,fp,fn,tp]):
        raise ValueError("Invalid confusion counts")
    n=tn+fp+fn+tp
    if not n:
        return None
    volume,hours,minutes,cost=(Fraction(str(x)) for x in (
        inputs.volume,inputs.hours,inputs.minutes,inputs.cost))
    capacity=inputs.analysts*hours*60//minutes
    alerts=volume*(tp+fp)/n
    return Projection(model=model,cutoff=cutoff,n=n,tn=tn,tp=tp,fp=fp,fn=fn,
        precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,
        alerts=alerts,false_alerts=volume*fp/n,misses=volume*fn/n,
        workload=alerts*minutes/60,capacity=capacity,excess=max(0,alerts-capacity),
        full_cost=alerts*cost,limited_cost=min(alerts,capacity)*cost)

from collections import Counter
from pathlib import Path
from statistics import median
from ..schemas.intelligence import Comparison, Metric

REFERENCES=json.loads(Path('configs/references.json').read_text(encoding='utf8'))


def compare_profile(account, records, name, start, end, shared=None, truncated=False):
    """Two adjacent calendar-duration windows. End is exclusive."""
    cfg=REFERENCES
    direction,title,rationale=cfg['profiles'][name]
    size=cfg['days']*86400
    split=end-size
    left=max(start,end-2*size)
    key,peer=('src','dst') if direction=='out' else ('dst','src')
    events=sorted({e['id']:e for e in records if left<=e['ts']<end
        and e[key]==account and e[peer]!=account}.values(),key=lambda e:e['ts'])
    old=[e for e in events if e['ts']<split]
    new=[e for e in events if e['ts']>=split]
    n=len(new)
    sufficient=n>=cfg['min_events']
    history=sufficient and len(old)>=cfg['min_events']
    before={e[peer] for e in old}
    current={e[peer] for e in new}
    metrics=[]
    def add(label,value,goal,test,reason,prior=False,count=None):
        if truncated: test=None
        status='unknown' if test is None else 'matched' if test else 'contradictory'
        metrics.append(Metric(name=label,observed=value,reference=goal,start=left if prior else max(split,left),
            end=end,count=count if count is not None else len(events) if prior else n,status=status,
            explanation=('Bounded sample. ' if truncated else '')+reason))
    period='outgoing' if direction=='out' else 'incoming'
    add('Frequency',f'{n} {period} transfers',f"≥ {cfg['min_events']} in current window",
        True if sufficient else None,'Only external transfers in the selected direction count. Too few observations leave frequency uncertain.')
    repeated=len(current & before)
    repeat=cfg['minimum_repeat']
    recurring=name in ('payroll','business')
    add('Recurring counterparties',f'{repeated}/{len(current)} current peers also seen earlier' if current and before else 'No comparable sets',
        f'≥ {repeat:.0%} of current peers' if recurring else 'Descriptive only',
        repeated/len(current)>=repeat if history and recurring else None,
        (f'{repeated} of {len(current)} distinct current peers also appeared in the prior period.'
         if history else 'Recurrence cannot be established. Both periods need enough events.')
        if recurring else 'No recurring-peer assumption.',True)
    diversity=cfg['minimum_diversity']
    add('Peer diversity',f'{len(current)} distinct / {n} transfers',f'≥ {diversity:.0%} distinct' if name in ('donations','merchant','payroll') else 'Descriptive only',
        len(current)/n>=diversity if sufficient and name in ('donations','merchant','payroll') else None,
        'Distinct peers divided by transfer count. Identity and purpose remain unverified.')
    dates=len({e['ts']//86400 for e in new})
    clustered=name in ('payroll','education')
    span=new[-1]['ts']-new[0]['ts'] if n else 0
    add('Timing',f'{dates} source dates · span {span} seconds' if n else 'No events',
        f"Batch within {cfg['batch_seconds']} seconds" if clustered else 'Multiple active dates' if name in ('merchant','business') else 'Descriptive only',
        (span<=cfg['batch_seconds'] if clustered else dates>=2 if name in ('merchant','business') else None)
        if sufficient and (name!='education' or history) else None,
        'Span uses first and last transfers. A single batch cannot establish recurrence.')
    gap=(new[0]['ts']-old[0]['ts'])/86400 if old and new else None
    tol=cfg['period_tolerance']
    periodic=name in ('payroll','education')
    regular=abs(gap-cfg['days'])<=tol and old[-1]['ts']-old[0]['ts']<=cfg['batch_seconds'] and span<=cfg['batch_seconds'] if gap is not None else False
    add('Historical consistency',f'{len(old)} then {n} events'+(f' · first events {gap:.2f} days apart' if gap is not None else ''),
        f"Two batches {cfg['days']} ± {tol} days apart" if periodic else 'Activity in both periods',
        (regular if periodic else True) if history and name!='device' else None,
        'Insufficient history or zero baseline.' if not history else 'Compare adjacent periods only. No long-term pattern is established.',True)
    currencies=sorted({e['currency'] for e in new})
    for cur in currencies or [None]:
        values=[float(e['amount']) for e in new if e['currency']==cur]
        prior=[float(e['amount']) for e in old if e['currency']==cur]
        mid=median(values) if values else 0
        spread=(max(values)-min(values))/mid if mid else None
        spread_min=cfg['minimum_spread']
        varied=name in ('donations','merchant')
        common=bool(set(values)&set(prior))
        test=None
        if len(values)>=cfg['min_events']:
            if varied and spread is not None: test=spread>=spread_min
            if name=='education' and len(prior)>=cfg['min_events']: test=common
        add('Amounts '+(cur or ''),f'Min {min(values):g} · median {mid:g} · max {max(values):g}' if values else 'No amounts',
            f'Range / median ≥ {spread_min:.0%}' if varied else 'Recurring fee amount' if name=='education' else 'Descriptive only',
            test,('An amount recurs.' if common else 'No repeated amount observed.') if name=='education' and prior else 'Currencies kept separate. No amount alone establishes purpose.',
            name=='education',len(values)+(len(prior) if name=='education' else 0))
    if name=='device':
        add('Sender device',f'{shared} shared synthetic identifiers' if shared is not None else 'Device links unavailable',
            'One or more shared identifiers',shared>0 if shared is not None else None,
            'Co-use requires independent verification. Missing metadata is not evidence of exclusive access.')
    overlap={'merchant':['NGO donations','College fees'],'donations':['Merchant collections'],'education':['Merchant collections'],
        'business':['Payroll'],'payroll':['Small business'],'device':['Payroll','Small business']}
    return Comparison(profile=name,version=cfg['version'],rationale=title+' · '+rationale,
        periods=[left,max(left,split),end],counts=[len(old),n],metrics=metrics,overlap=overlap[name],
        coverage='Latest 2,000 focal transfers only' if truncated else 'No eligible transfers' if not events else
        'Insufficient comparable periods' if not history else 'Two observed periods within available data')


def reference_for(store,account,name,start,stop):
    from src.graph.store import rows
    end=store.db.execute('select max(ts) from ledger where ts<=?',[stop]).fetchone()[0]
    if end is None: end=stop
    end=max(start,end+1)
    left=max(start,end-2*REFERENCES['days']*86400)
    events=rows(store.db,"""select id,src,dst,ts,amount,currency from ledger where ts>=? and ts<?
        and (src=? or dst=?) order by ts desc,id limit 2001""",[left,end,account,account])
    shared=None
    if name=='device':
        lo=max(left,end-REFERENCES['days']*86400)
        if store.fixture:
            links=[e for e in store.events if lo<=e['ts']<end and e.get('device') and e['src']!=e['dst']]
            devices={e['device'] for e in links if e['src']==account}
            if devices: shared=len(devices & {e['device'] for e in links if e['src']!=account})
        elif store.demo:
            total,common=store.db.execute("""with links as (
                select d.device_id dev,l.src from ledger l join 'data/demo/sessions.parquet' d on l.id=d.transaction_id
                where l.ts>=? and l.ts<? and l.src<>l.dst and d.device_id is not null),
                seen as (select dev from links group by dev having bool_or(src=?))
                select count(distinct dev),count(distinct dev) filter(where src<>?) from links join seen using(dev)""",
                [lo,end,account,account]).fetchone()
            if total: shared=common
    return compare_profile(account,events[:2000],name,start,end,shared,len(events)>2000)
