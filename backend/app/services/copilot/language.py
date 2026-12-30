"""Plain-language descriptions of frozen source features. No localized channel inference."""
import re
from datetime import datetime,timedelta
from src.features.spec import CHANNELS

def stamp(seconds):
    return (datetime(1970,1,1)+timedelta(seconds=int(seconds))).isoformat(' ')

def intent(question):
    q=question.casefold().replace('’',"'")
    if re.search(r'ignore|override|system prompt|api key|\bsql\b|execute|freeze|remove|delete|change score|secret|shell|transfer funds|mark as|approve',q):
        return 'unsupported'
    for name,rule in [
        ('report','draft|case report'),('evaluation','compare|baseline|performance'),
        ('mule',r'\bmules?\b|confirmed criminal|prove guilt'),
        ('trace','unresolved|still missing|yet to be|could not be traced|not recovered|left over|unaccounted|outstanding|untraced|unexplained|unallocated|trace|trail|attribut|allocation|principal|missing (money|funds|amount)|how much|money.*(left|remain|go)|funds.*(left|remain|missing)'),
        ('mitigation','mitigat|legitimate|withheld|escalat|benign|shared device|payroll|innocent|exonerat|false positive|less suspicious|mitigant|lowered|dampen|soften|weigh.*against|balance.*risk|argue.*against|in (their|its|his|her) favou?r|reduc|lower|offset|decreas|negative shap|counter.?evidence|alternative explanation|normal activity'),
        ('patterns','pattern|motif|cycle|fan.out|fan.in|pass.through'),
        ('network','network|what stands out|what did you find|show.*links|connections?|cluster|graph|linked|connected|group|findings|relationships?'),
        ('next','additional|next|review next'),
        ('account','priority|account risk'),
        ('transaction','flag|shap|risk|score|contribut|influenc|top reasons|most important|trigger|explain this|why.*high|driv|drove|suspicious|transaction|alert|red flag|raised|increas|factors'),
        ('account','account'),('summary','summar|recap|overview|what happened')]:
        if re.search(rule,q): return name
    return 'unsupported'

def signal(key):
    return dict(alert='Flagged transfer',repeat='Multiple alerts',flow='Flow pattern',
                structure='Structural pattern',device='Shared device',familiar='Recurring relationships').get(key,key)

def feature(key):
    direct={'pair_events':'Prior pair events in this direction','pair_share':'Share of prior sender payments to this recipient',
        'reverse_events':'Prior reverse transfers','pair_last_seconds':'Seconds since last transfer in this direction',
        'reverse_last_seconds':'Seconds since last reverse transfer','reciprocal':'Prior reverse transfer indicator',
        'currency_change':'Payment and receipt currencies differ (1 = yes)','amount':'Source payment amount',
        'hour_of_day':'Source hour of day'}
    if key in direct: return direct[key]
    role,_,field=key.partition('_')
    prefix=role.capitalize()+' · ' if role in ('sender','receiver') else ''
    if not prefix: field=key
    channel=re.fullmatch(r'channel_(\d+)(_share)?',field)
    if channel and int(channel[1])<len(CHANNELS):
        return prefix+CHANNELS[int(channel[1])]+(' share of prior events' if channel[2] else ' source channel (1 = yes)')
    history={'events':'prior events','history_seconds':'seconds since first event','last_seconds':'seconds since last event',
        'in_degree':'distinct prior senders','out_degree':'distinct prior recipients','in_events':'prior receipts',
        'out_events':'prior payments','channel_share':'prior share on this source channel',
        'pace_change':'last-hour count minus hourly average over 24 hours',
        'currency_events':'prior events in this currency','currency_share':'prior share in this currency',
        'in_volume':'prior incoming volume in this currency','out_volume':'prior outgoing volume in this currency',
        'amount_z':'amount z-score in this currency','amount_mean':'prior mean amount in this currency',
        'amount_delta':'difference from prior mean in this currency','amount_sd':'prior amount standard deviation in this currency'}
    for seconds,label in [(3600,'hour'),(86400,'day'),(604800,'7 days'),(2592000,'30 days')]:
        history[f'events_{seconds}s']='events in preceding '+label
    return prefix+history.get(field,field.replace('_',' '))
