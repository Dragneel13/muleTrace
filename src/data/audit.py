import json
from pathlib import Path
from .common import connect
from .clean import INDIA, CHECKS, PARSE
from .stage import HEADER, RAW

def audit(db):
    db.execute("""create view r as from 'data/raw/stage.parquet';
        create view t as from 'data/processed/transactions.parquet'""")
    def rows(sql):
        result = db.execute(sql)
        keys = [c[0] for c in result.description]
        return [dict(zip(keys,row)) for row in result.fetchall()]
    def one(sql):
        return rows(sql)[0]
    a = {'source':dict(csv_sha256=Path('data/raw/hash.txt').read_text(),bytes=RAW.stat().st_size,
                       columns=len(HEADER), **one("select count(*) as records from r")),
         'schema': {c:'VARCHAR' for c in HEADER},
         'clean schema':dict((x[0],x[1]) for x in db.execute('describe t').fetchall())}
    a['missing or blank'] = one('select '+','.join(f"countif(coalesce(trim({c}),'')='') as {c}" for c in HEADER)+' from r')
    a['invalid including missing'] = one('select '+','.join(f'countif(({expr}) is not true) as "{k}"' for k,expr in CHECKS.items())+f' from ({PARSE})')
    a['coverage'] = one("""select count(*) accepted,min(event_at) first_event,max(event_at) last_event,
        count(distinct event_at::date) active_days,countif(previous_time>event_at) backward_steps,
        countif(previous_time=event_at) adjacent_ties from
        (select event_at,lag(event_at) over(order by transaction_id) previous_time from t)""")
    a['India'] = one(f"""select countif({INDIA}) involved,
        countif(sender_bank_location='India' and receiver_bank_location='India') domestic,
        countif(payment_currency='Indian rupee' or received_currency='Indian rupee') rupee_either_side,
        countif({INDIA} and is_laundering='1') involved_positive from r""")
    for cols in ['payment_type','received_currency','is_laundering','is_laundering,laundering_type']:
        a[cols] = rows(f"select {cols},count(*) n,round(100*count(*)/sum(count(*)) over(),6) pct from r group by all order by n desc,{cols}")
    a['imbalance'] = one("select countif(is_laundering='0')/nullif(countif(is_laundering='1'),0) negatives_per_positive from r")
    a['amount by payment currency'] = rows("""select payment_currency,count(*) n,min(amount) minimum,
        median(amount) p50,quantile_disc(amount,0.95) p95,max(amount) maximum from t group by all order by n desc""")
    a['graph'] = one("""with edges as (select sender_account s,receiver_account d,count(*) n from t group by all),
        outgoing as (select s id,count(*) o,sum(n) events,sum(if(s=d,n,0)) loops from edges group by s),
        incoming as (select d id,count(*) i from edges group by d)
        select count(*) accounts,count(o) senders,count(i) receivers,countif(i>0 and o>0) both_roles,
        sum(o) directed_pairs,sum(events-o) repeat_events,sum(loops) self_transfers,
        max(o) max_out_degree,max(i) max_in_degree,median(coalesce(o,0)) median_out_degree
        from outgoing full join incoming using(id)""")
    # Hash only narrows candidates. Compare all twelve strings for equality.
    cols = ','.join(HEADER)
    a['exact duplicates'] = one(f"""with candidates as
        (select hash({cols}) h from r group by h having count(*)>1)
        select count(*) repeated_groups,coalesce(sum(n),0) rows_in_groups,coalesce(sum(n-1),0) excess_rows
        from (select {cols},count(*) n from r semi join candidates on hash({cols})=h
        group by all having count(*)>1)""")
    a['limitations'] = dict(target='Only transaction outcomes exist. Connectivity does not establish mule status.',
        leakage='Exclude both labels, IDs, future graph activity, complaints and demo copies. Pattern names encode outcomes.',
        absent='No verified customer, KYC, account opening, bank ID, device, session or complaint history.',
        scope='Raw counts except accepted coverage, amounts and graph. No timezone supplied. See docs/data_provenance.md.')
    a['proposed windows'] = rows("""select case when date<'2023-05-20' then '1 train'
        when date<'2023-07-07' then '2 validation' else '3 test' end period,
        count(*) n,countif(is_laundering='1') positives from r group by all order by period""")
    a['demo only'] = {p.stem: one(f"select count(*) n from '{p.as_posix()}'")['n']
                      for p in sorted(Path('data/demo').glob('*.parquet'))}
    return a

def report(a):
    Path('reports/dataset_audit.json').write_text(json.dumps(a,default=str,indent=2))
    lines = ['# SAML-D audit','', 'Team JagteRaho | MuleTrace AI | Incursion 2027 FZ-2']
    for title,values in a.items():
        lines += ['', '## '+title,'']
        if isinstance(values,dict):
            values = [dict(field=k,value=v) for k,v in values.items()]
        lines += [' | '.join(values[0]),' | '.join(['---']*len(values[0]))]
        lines.extend(' | '.join(map(str,row.values())) for row in values)
    Path('reports/dataset_audit.md').write_text('\n'.join(lines)+'\n')

if __name__ == '__main__':
    with connect() as db:
        report(audit(db))
