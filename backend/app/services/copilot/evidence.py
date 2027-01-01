"""Shared assertions for workspaces, case exports and local Copilot citations."""
from decimal import Decimal
from hashlib import sha256
import json
from fastapi import HTTPException
from ...repositories.ledger import version
from ...schemas.intelligence import Assertion, Bundle
from ...core.config import IS_CLOUD
from .language import feature


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:32]


def assertions(dataset,kind,ref,snap,comparison=None,explanation=None):
    rev=str(version(dataset))
    items={}
    coverage=('Incomplete cloud subset' if IS_CLOUD and not dataset.startswith('case') else 'Synthetic source')
    if snap.get('limited'): coverage+=' · truncated graph'
    coverage+=' · up to six transaction examples'
    events=snap.get('timeline',snap.get('incoming',[])+snap.get('outgoing',[]))
    if 'transaction' in snap: events=[snap['transaction']]
    events=sorted({e['id']:e for e in events}.values(),key=lambda e:(e['ts'],e['id']))
    as_of=comparison.periods[-1]-1 if comparison else max((e['ts'] for e in events),default=None)
    def add(category,basis,text,method,units=None,at=None,source=kind,key=ref,limit='Synthetic records only. Purpose and ownership unverified.'):
        source='transaction' if source=='alert' else source
        code=digest([dataset,rev,source,str(key),category,basis,text,method,units,at])
        items[code]=Assertion(id=code,dataset=dataset,revision=rev,source=source,ref=str(key),
            subject=f'{source} {key}',category=category,basis=basis,fact=text,method=method,
            units=units,observed_at=at,limitations=limit,verification={
                'model':'Model interpretation only','analyst':'Unverified input','derived':'Calculated',
                'observation':'Recorded in simulation','unknown':'Unavailable','recommendation':'Pending verification'}[basis])
    if 'reported' in snap:
        cur=snap['currency']
        reported,attributed,gap,terminal=[Decimal(snap[k]) for k in ('reported','attributable','unresolved','terminal_amount')]
        if reported!=attributed+gap or attributed!=terminal:
            raise HTTPException(503,'Inconsistent trace amounts')
        add('supporting','analyst',f'Reported principal {cur} {reported:,}.','Trace input',cur)
        add('supporting','derived',f'Attributable {cur} {attributed:,}. Terminal {cur} {terminal:,}. Same principal.','Strict FIFO',cur)
        add('supporting','derived',f'Unresolved {cur} {gap:,}.','Reported less attributable',cur)
        add('supporting','derived',f"Gross movement {cur} {Decimal(str(snap['observed_volume'])):,}. Do not add hops to principal.",'Observed volume',cur)
        if gap: add('missing','unknown','The reason for the difference is unknown. No external transfer is established.','Unresolved principal')
        add('missing','unknown','Opening balances are unknown. Mixed funds may change attribution.','FIFO limitation')
        add('verify','recommendation','Verify the complaint amount, settlement records and opening balances.','Reconciliation')
        for k in ('excluded_currency','tied_batches','terminals'):
            add('supporting','derived',f"{k.replace('_',' ').capitalize()} · {len(snap.get(k,[]))} records.",'Trace boundaries')
    if comparison:
        for metric in comparison.metrics:
            bucket={'unknown':'missing','matched':'mitigating','contradictory':'supporting'}[metric.status]
            add(bucket,'derived',f"{comparison.profile} · {metric.name} · {metric.status} · {metric.observed}. {metric.explanation}",
                f'{comparison.version} [{metric.start},{metric.end})',limit='Synthetic assumption only. A match cannot clear an alert.')
    if kind=='account':
        a=snap['account']
        add('supporting','derived',f"Local review priority {a['priority']}/100.",'Bounded account heuristic','points',as_of)
        for k,v in a.get('mitigation',{}).items():
            add('mitigating','derived',f'{k} · {v} point reduction.','Account heuristic','points',as_of)
        for w in snap.get('windows',[]):
            add('supporting','derived',f"{w['count']} events · {w['peers']} external peers · {len(w['alerts'])} linked alerts.",
                f"Account window [{w['start']},{w['end']})",'events',w['last'])
    for pattern in snap.get('patterns',[])[:5]:
        add('supporting','derived',f"{pattern['type'].replace('_',' ')} at {pattern['focus']} · events {pattern['transactions'][:6]}.",
            'Bounded graph motif',at=pattern['window'][1],limit='A local motif cannot establish intent.')
    for e in events[:6]:
        add('supporting','observation',f"#{e['id']} · {e['src']} → {e['dst']} · {e['currency']} {e['amount']}.",
            'Source transfer',e['currency'],e['ts'],'transaction',e['id'])
    if kind in ('alert','transaction'):
        event=snap['transaction']
        if event['risk_score'] is not None:
            add('supporting','model',f"CTGI {event['risk_score']:.4f}/100.",'Frozen score','points',event['ts'],
                limit='Model output cannot independently corroborate its inputs.')
        if explanation and 'increasing' in explanation:
            for k in ('increasing','decreasing'):
                for row in explanation[k][:2]:
                    add('supporting','model',f"{feature(row['feature'])} = {row['value']} · margin {row['contribution']:+.4f}.",
                        'TreeSHAP','margin',event['ts'],limit='Model behaviour only. Negative shifts are not independent mitigation.')
        else: add('missing','unknown','TreeSHAP explanation unavailable.','Model availability')
    add('missing','unknown','Verified ownership, external records and payment purpose unavailable.','Coverage check')
    add('verify','recommendation','Check independent records and counterparties before deciding.','Human review')
    return Bundle(dataset=dataset,revision=rev,kind=kind,ref=ref,as_of=as_of,coverage=coverage,
                  items=list(items.values()),comparison=comparison)


def merge(dataset,key,records,decisions=()):
    rev=str(version(dataset))
    items={}
    for record in records:
        saved=record.get('assertions')
        if not saved: continue
        for item in Bundle.model_validate(saved).items:
            if item.dataset!=dataset: raise HTTPException(409,'Snapshot dataset mismatch')
            item.stale=item.revision!=rev
            items.setdefault(item.id,item)
    for decision in decisions:
        fact='Recorded review decision · '+decision['body']['outcome']
        code=digest([dataset,key,decision['id'],fact])
        items[code]=Assertion(id=code,dataset=dataset,revision=rev,source='case',ref=key,
            subject='case '+key,category='supporting',basis='analyst',fact=fact,
            method='Decision log '+decision['created'],limitations='Assessment only. Not independent confirmation.',
            verification='Analyst assessment')
    return Bundle(dataset=dataset,revision=rev,kind='case',ref=key,as_of=None,
        coverage='Saved versions · earlier legacy records may have raw snapshots only' if items else 'No structured evidence attached',
        items=list(items.values()))
