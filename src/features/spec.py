"""SQL expressions double as the machine-readable calculation contract."""
from src.graph.temporal import history, PAIR

CHANNELS = ['ACH','Cash Deposit','Cash Withdrawal','Cheque','Credit card','Cross-border','Debit card']
ROLES = {1:'sender',0:'receiver'}

def definitions(windows):
    b,g,t,c = 'behavioural','graph','temporal','context'
    fields = {}
    def add(name,category,sql,kind='INTEGER',window='prior history'):
        fields[name] = (category,sql,kind,window)
    add('events',b,'count(*) over a')
    add('history_seconds',b,'t-min(t) over a')
    add('last_seconds',t,'t-max(t) over a')
    for side,d in [(1,'out'),(0,'in')]:
        add(d+'_events',b,f'count(*) filter(side={side}) over a')
        add(d+'_degree',g,f'count(*) filter(side={side} and first_edge) over a')
        add(d+'_volume',b,f'sum(amount) filter(side={side}) over m','DOUBLE')
    add('currency_events',b,'count(*) over m')
    add('amount_mean',b,'avg(amount) over m','FLOAT')
    add('amount_sd',b,'stddev_samp(amount) over m','FLOAT')
    add('amount_delta',b,'amount-avg(amount) over m','FLOAT')
    add('amount_z',c,'(amount-avg(amount) over m)/nullif(stddev_samp(amount) over m,0)','FLOAT')
    add('currency_share',c,'count(*) over m/nullif(count(*) over a,0)','FLOAT')
    add('channel_share',c,'count(*) over h/nullif(count(*) over a,0)','FLOAT')
    for i,ch in enumerate(CHANNELS):
        add('channel_'+str(i)+'_share',b,f"count(*) filter(channel='{ch}') over a/nullif(count(*) over a,0)",'FLOAT')
    for seconds in windows:
        add(f'events_{seconds}s',t,f'count(*) over {history("node",seconds)}','INTEGER',f'{seconds}s')
    short,long = windows[:2]
    add('pace_change',t,f'count(*) over {history("node",short)} - count(*) over {history("node",long)}*{short}/{long}',
        'FLOAT',f'{short}s vs {long}s')
    return fields

PAIR_FIELDS = {
    'pair_events':('graph','forward_n','INTEGER'),
    'reverse_events':('graph','reverse_n','INTEGER'),
    'reciprocal':('graph','reverse_n>0','INTEGER'),
    'pair_last_seconds':('temporal','t-last_forward','INTEGER'),
    'reverse_last_seconds':('temporal','t-last_reverse','INTEGER'),
    'pair_share':('context','forward_n/nullif(count(*) filter(side=1) over a,0)','FLOAT')}
CURRENT = {
    'amount':('behavioural','amount','DOUBLE'),
    'currency_change':('context','payment_currency<>received_currency','INTEGER'),
    'hour_of_day':('temporal','hour(event_at)','INTEGER')}
for i,ch in enumerate(CHANNELS):
    CURRENT['channel_'+str(i)] = ('behavioural',f"payment_type='{ch}'",'INTEGER')

def cast(name,definition):
    return f"({definition[1]})::{definition[2]} as {name}"

def calculate(windows):
    fields = definitions(windows)
    expressions = [cast(k,v) for k,v in {**fields,**PAIR_FIELDS}.items()]
    return f"""select transaction_id,side,{','.join(expressions)} from ({PAIR})
        window a as {history('node')}, m as {history('node,cur')}, h as {history('node,channel')}"""

def projection(windows):
    cols = [cast(k,v) for k,v in CURRENT.items()]
    for role in ROLES.values():
        cols += [f'{role}.{k} as {role}_{k}' for k in definitions(windows)]
    cols += ['sender.'+k for k in PAIR_FIELDS]
    return ','.join(cols)

def registry(windows):
    result = []
    def record(name,definition,role,window):
        category,sql,kind = definition[:3]
        deps = [] if role=='current' else ['event_at','sender_account','receiver_account']
        if 'amount' in sql or 'over m' in sql:
            deps += ['amount','payment_currency']
        if 'channel' in sql or 'over h' in sql or 'payment_type' in sql:
            deps.append('payment_type')
        if 'received_currency' in sql:
            deps += ['payment_currency','received_currency']
        if 'hour(' in sql:
            deps.append('event_at')
        result.append(dict(name=name,category=category,dtype=kind,calculation=sql,
            dependencies=deps,
            window=window,source='processed/transactions',endpoint=role,
            missing='native NULL if undefined, zero for empty counts',
            simulated=False,approved_for_training=True))
    for name,d in CURRENT.items():
        record(name,d,'current','current')
    for role in ROLES.values():
        for name,d in definitions(windows).items():
            record(role+'_'+name,d,role,d[3])
    for name,d in PAIR_FIELDS.items():
        record(name,d,'sender to receiver','prior history')
    return result
