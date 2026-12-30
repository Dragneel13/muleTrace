def assess(node,events,patterns,shared,cfg):
    hits=[e for e in events if e['alert']]
    flow=any(p['strength']=='flow' for p in patterns)
    structure=any(p['strength']=='structural' for p in patterns)
    familiar=len(events)>=4 and len({(e['src'],e['dst']) for e in events})<=len(events)/2
    risk={}
    mitigate={}
    if hits: risk['alert']=cfg['alert']
    if len(hits)>1: risk['repeat']=cfg['repeat']
    if flow: risk['flow']=cfg['flow']
    if structure: risk['structure']=cfg['structure']
    if shared: risk['device']=cfg['device']
    if familiar: mitigate['familiar']=cfg['familiar']
    missing=[]
    if any(e['risk_score'] is None for e in events): missing.append('CTGI')
    if not any(e.get('device') and e['src']==node for e in events): missing.append('sender device')
    return dict(priority=max(0,min(100,sum(risk.values())-sum(mitigate.values()))),
        factors=risk,mitigation=mitigate,unavailable=missing,
        peak_score=max((e['risk_score'] for e in hits),default=None))

