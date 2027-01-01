import json,re,hashlib,os
from decimal import Decimal
from ...repositories.state import tables,session
from ...core.config import IS_CLOUD
from ...core.security import get_actor
from sqlalchemy.dialects.sqlite import insert
from .language import intent,feature,stamp,signal
from ...schemas.copilot import Answer,Evidence
from .tools import Tools,require
from .evidence import merge,assertions
from ...repositories.ledger import version
from .provider import assist,LIMIT

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()[:32]

def redact(text):
    key=os.getenv('GEMINI_API_KEY')
    if key: text=text.replace(key,'[redacted]')
    return re.sub(r'(?:AQ\.|AIza|sk-)[\w.-]{12,}','[redacted]',text)

def trace_line(t):
    values=[t[k] for k in ('reported','observed_volume','attributable','terminal_amount','unresolved')]
    reported,volume,attributed,terminal,missing=map(Decimal,values)
    require(terminal+missing==reported and attributed==terminal and
        sum((Decimal(v['amount']) for v in t['terminals']),Decimal(0))==terminal)
    return (f"{t['currency']} | Reported {reported:,} · observed transfer volume {volume:,} · "
        f"potentially attributable {attributed:,} · terminal {terminal:,} · unresolved {missing:,}. "
        f"{t['direction']} FIFO. Do not add hops. {len(t['excluded_currency'])} currency exclusions. "
        f"Opening balances unknown. {'Truncated.' if t['limited'] else 'Bounded search.'}")

def respond(req,forced=None):
    s=req.context
    kind=forced or intent(req.question)
    tools=Tools(s)
    key=digest(s.model_dump_json())
    refs=[]
    a=Answer(intent=kind,summary='',observations=[],evidence=[],risk=[],mitigating=[],missing=[],
        next_steps=['Check the cited records before making a human review decision.'],
        provenance=s.dataset+' · '+tools.read('provenance')['provenance'],
        limitations=['Synthetic evidence. No confirmed mule labels. Scores are not probabilities of guilt.'])
    if IS_CLOUD and not s.dataset.startswith('case'):
        a.limitations.append('Selected subset with incomplete graph coverage. Frozen scores use original full-history features.')
        a.provenance+=' · incomplete serving subset' if kind!='evaluation' else ' · original held-out test partition'
    def add(entity,ref,text):
        text=redact(text)[:2300].strip()
        actor=get_actor()
        def make_id(obs):
            parts=[actor,key,entity,str(ref),obs] if IS_CLOUD else [key,entity,str(ref),obs]
            return digest(json.dumps(parts))
        for old in refs:
            if (old.kind,old.ref)==(entity,str(ref)):
                if text not in old.observation and len(old.observation)+len(text)<2398:
                    old.observation+=' '+text
                    old.id=make_id(old.observation)
                return
        if len(refs)>=LIMIT: return
        eid=make_id(text)
        refs.append(Evidence(id=eid,kind=entity,ref=str(ref),dataset=s.dataset,observation=text,scope=key))
    def missing(text):
        a.summary=text
        a.missing.append(text)
    if kind=='unsupported':
        missing('Ask about a selected transaction, account, pattern, trace, case or benchmark. Actions and arbitrary tools are unavailable.')
    elif kind=='evaluation':
        if s.dataset!='benchmark': missing('Switch to the benchmark to compare models.')
        else:
            scores=tools.read('evaluation')['test']
            a.summary='Frozen test average precision and recall. The context variant trades recall for fewer false positives at its cutoff.'
            for name in ['CTGI','BGT','Current','Logistic','B','BG','BT']:
                v=scores[name]
                add('evaluation',name,f"{name} · AP {v['ap']:.6f}, recall {v['recall']:.6f}, false positives {v['matrix'][0][1]}.")
            a.limitations.append('Synthetic shortcuts may inflate results. No real Indian validation.')
    elif kind=='report' or kind=='summary' and s.case:
        result=tools.read('case')
        if not result: missing('Which saved case should I use? Open a case first.')
        else:
            case,entities,snapshots=result
            title=redact(case['title'].replace('\n',' ')[:180])
            if re.search(r'ignore|override|system prompt|invent',title,re.I): title='[untrusted title withheld]'
            a.summary=f"Case {s.case} · {title} · {case['status']}"
            add('case',s.case,'Saved scope: '+s.dataset+'. Entities: '+', '.join(x['kind']+' '+x['ref'] for x in entities))
            saved=merge(s.dataset,s.case,snapshots)
            if any(i.stale for i in saved.items):
                a.missing.append('Stale dataset revision. Reopen and verify saved sources.')
            for category,dest in [('mitigating',a.mitigating),('supporting',a.risk),('missing',a.missing)]:
                group=[i for i in saved.items if i.category==category and not i.stale and i.method.startswith('synthetic-')]
                for item in group[:2]:
                    line=f'[{item.id}] {item.fact}'
                    dest.append(line)
                    add(item.source,item.ref,line)
            if any(i.method.startswith('synthetic-') for i in saved.items):
                a.limitations.append('Synthetic comparison only. No finding of legitimacy or intent.')
            for item in saved.items:
                if not item.stale and item.source=='transaction' and item.basis=='observation':
                    add('transaction',item.ref,f'[{item.id}] {item.fact}')
                    break
            seen={}
            source_revision=str(version(s.dataset))
            for entity,record in zip(entities,snapshots):
                if str(record.get('artifact_ns'))!=source_revision:
                    a.limitations.append('Stale snapshot excluded from current claims.')
                    continue
                snap=record['snapshot']
                events=snap.get('timeline',snap.get('incoming',[])+snap.get('outgoing',[]))
                if 'transaction' in snap: events=[snap['transaction']]
                seen.update({e['id']:e for e in events})
                if 'reported' in snap: add('trace',entity['ref'],trace_line(snap))
                if 'networks' in snap:
                    add('trace' if 'reported' in snap else 'investigation',entity['ref'],
                        'Local motifs: '+(', '.join(sorted({v['type'].replace('_','-') for v in snap['patterns']})) or 'none returned')+
                        f". Candidate groups: {sum(n['candidate'] for n in snap['networks'])}.")
                for n in snap.get('accounts',[snap.get('account',{})]):
                    if n.get('mitigation'): a.mitigating.append(n['id']+' · '+str(n['mitigation']))
            add('case',s.case,f"{len(seen)} distinct transactions across {len(snapshots)} retrieved snapshots. "
                f"{sum(bool(e['alert']) for e in seen.values())} recorded CTGI alerts.")
            for e in list(seen.values())[:3]:
                if not any(x.kind=='transaction' and x.ref==str(e['id']) for x in refs):
                    add('transaction',e['id'],f"#{e['id']} · {e['src']} to {e['dst']} · {e['amount']} {e['currency']}.")
            a.mitigating=a.mitigating[:LIMIT] or ['No explicit mitigating points recorded in the reviewed snapshots.']
            a.limitations.append(f'Latest {LIMIT} snapshots at most. No ownership determination. Analyst notes are excluded.')
            a.next_steps=['Verify timing, settlement values and independent account context before review.']
    elif kind=='trace' or kind=='summary' and s.trace:
        t=tools.read('trace')
        if not t: missing('Which money trail? Run or open a saved trace.')
        else:
            a.summary=f"{t['currency']} {Decimal(t['unresolved']):,} remains unresolved. Potentially attributable principal is {Decimal(t['attributable']):,}. Recovery is unverified."
            add('trace',s.trace,trace_line(t))
            for item in assertions(s.dataset,'trace',s.trace,t).items:
                if item.method in ('Reported less attributable','Unresolved principal'):
                    add('trace',s.trace,f'[{item.id}] {item.fact}')
            for link in t['links'][:4]:
                add('transaction',link['id'],f"#{link['id']} {link['src']} to {link['dst']} · allocated {link['allocated']} {t['currency']}.")
            a.next_steps=['Check excluded currency legs and obtain opening balances or settlement records.']
    elif (kind=='transaction' and not (tools.account and tools.tid is None)) or (kind in ('summary','mitigation') and tools.tid is not None and not s.investigation):
        e=tools.read('transaction')
        if not e: missing('Which transaction? Select a record from Risk Alerts or the timeline.')
        else:
            a.summary='Frozen threshold met.' if e['alert'] else ('Below the frozen threshold.' if e['alert'] is False else 'Graph-only event. No CTGI score is available.')
            add('transaction',e['id'],f"#{e['id']} · {e['src']} to {e['dst']} · {e['amount']} {e['currency']} · {e['channel']} · {stamp(e['ts'])} · {e['provenance']} · {e['partition_name']}.")
            x=tools.read('explanation') if e['risk_score'] is not None else {}
            source=assertions(s.dataset,'transaction',str(e['id']),{'transaction':e},explanation=x)
            transfer=next(i for i in source.items if i.basis=='observation')
            add('transaction',e['id'],f'Source assertion [{transfer.id}].')
            if x.get('status')=='unavailable':
                a.missing.append('TreeSHAP unavailable. The recorded transfer remains available.')
            elif e['risk_score'] is not None:
                require(abs(x['risk_score']-e['risk_score'])<.0001)
                add('transaction',e['id'],f"{x['model_version']} · CTGI {x['risk_score']:.4f}/100. TreeSHAP shifts are model contributions on the source margin, not independent observations.")
                for direction,target in [('increasing',a.risk),('decreasing',a.decreasing)]:
                    for v in x[direction][:3]:
                        target.append(f"{feature(v['feature'])} = {v['value'] if v['value'] is not None else 'unavailable'} · {v['contribution']:+.4f}")
                a.mitigating.append('No independently verified mitigating evidence in this transaction record.')
                if kind=='mitigation':
                    a.summary=a.mitigating[0]+' Negative TreeSHAP contributions lower the model margin only.'
                else:
                    a.summary+=f" Score {x['risk_score']:.4f}/100." + (' Largest upward shift: '+a.risk[0] if a.risk else '')
            elif kind=='mitigation':
                a.summary='No model explanation or independent mitigation is available for this graph-only event.'
            a.next_steps=['Inspect prior sender activity and compare the receiver relationship.']
    else:
        g=tools.read('network')
        if kind=='mule' and not g: missing('Mule status cannot be established from this dataset. Select an account to review its signals.')
        elif not g or not g['timeline']: missing('Select an account, transaction, saved investigation or replay first.')
        else:
            target=tools.account
            if kind=='account' and not target: missing('Which account should I assess? Select an account node.')
            else:
                candidates=sum(n['candidate'] for n in g['networks'])
                a.summary=f"Bounded graph evidence. {len(g['networks'])} connected groups, {candidates} candidate groups and {len(g['patterns'])} detected patterns."
                if g['patterns']:
                    a.summary+=' Detected '+', '.join(sorted({p['type'].replace('_','-') for p in g['patterns']}))+'.'
                if s.replay: a.summary+=f' Replay cutoff {stamp(tools.hi)} (source time).'
                ref=('replay',s.replay) if s.replay else ('investigation',s.investigation) if s.investigation else ('account',target) if target else ('trace',s.trace) if s.trace else ('transaction',tools.tid)
                add(*ref,f"{len(g['accounts'])} accounts, {len(g['timeline'])} events, {len(g['patterns'])} patterns. "
                    f"{sum(n['candidate'] for n in g['networks'])} groups meet the review rule. "+('Truncated.' if g.get('limited') else ''))
                if target:
                    node=next((n for n in g['accounts'] if n['id']==target),None)
                    require(node)
                    add('account',target,f"{target} · heuristic priority {node['priority']}/100 · {len(node['peers'])} peers · {len(node['transactions'])} local events.")
                    a.risk=[f'{signal(k)} +{v}' for k,v in node['factors'].items()]
                    a.mitigating=[f'{signal(k)} -{v}' for k,v in node['mitigation'].items()]
                    a.missing.extend(node['unavailable'])
                order=list(enumerate(g['patterns']))
                if s.focus and s.focus.startswith('p'): order.sort(key=lambda x:x[0]!=int(s.focus[1:]))
                for i,p in order[:5]:
                    add('pattern' if s.investigation else ref[0],str(i) if s.investigation else ref[1],
                        f"{p['type'].replace('_','-')} at {p['focus']} ({stamp(p['window'][1])}) · {p['observed']['events']} events over {p['observed']['seconds']} seconds · IDs {p['transactions'][:5]}. Local timing pattern only. Verify independent evidence.")
                shared=any('device' in n['factors'] for n in g['accounts'])
                if shared: a.mitigating.append('Simulated device sharing can reflect shared access. Ownership is unknown.')
                if any(p['type']=='fan_out' for p in g['patterns']):
                    a.mitigating.append('Fan-out is compatible with batch disbursement. Purpose is unverified.')
                if not any(n['candidate'] for n in g['networks']):
                    a.mitigating.append('No component met the combined priority and corroboration rule. No automatic escalation.')
                if kind=='mitigation':
                    a.summary=' '.join(a.mitigating) or 'No mitigating factors were identified in the retrieved evidence.'
                elif target and kind in ('transaction','account'):
                    a.summary=f"{target} has review priority {node['priority']}/100. "+(', '.join(a.risk) or 'No positive signals recorded.')
                elif kind=='mule':
                    a.summary='Mule status cannot be established. Transaction scores and graph links are review signals only. Confirmed account labels are unavailable.'
                events=[e for e in g['timeline'] if not target or target in (e['src'],e['dst'])]
                for e in events[:3]:
                    add('transaction',e['id'],f"#{e['id']} · {e['src']} to {e['dst']} at {stamp(e['ts'])}.")
                a.missing.append('Verified account ownership and payment purpose')
                a.next_steps=['Compare repeat relationships and counterparties. Check earlier and later events within the authorized window.']
    a.evidence=refs
    a.observations=[e.observation for e in refs]
    if kind=='report' and refs:
        a.draft='\n'.join(['DRAFT FOR HUMAN REVIEW',a.summary,a.provenance,*[f'[{e.id}] {e.observation}' for e in refs],
            'Mitigating context',*a.mitigating,'Limitations',*a.limitations,'Further review',*a.next_steps])
        a.revision=digest(a.draft)
    if refs:
        actor=get_actor()
        with session(True) as db:
            db.execute(insert(tables['citations']).on_conflict_do_nothing(),[
                dict(id=e.id,dataset=s.dataset,owner=e.scope,actor=actor,body={
                    'revision':str(version(s.dataset)),'reference':e.model_dump(mode='json'),'context':s.model_dump(mode='json')}) for e in refs])
    return assist(a,req.cloud)

