"""Post-build checks. Labels are first opened here."""
import json
from collections import Counter
from pathlib import Path
from .build import CONFIG, ROOT, SPLITS, SOURCE, connection
from .spec import registry

REPORTS = Path('reports')

def verify(db):
    fields = registry(CONFIG['windows_seconds'])
    result = {}
    db.execute(f"""create view facts as from '{ROOT.as_posix()}/benchmark/period=*/*.parquet';
        create view truth as from 'data/processed/labels.parquet'""")
    expected = {'transaction_id':'BIGINT','event_at':'TIMESTAMP','period':'VARCHAR'}
    expected.update({f['name']:f['dtype'] for f in fields})
    actual = {r[0]:r[1] for r in db.execute('describe facts').fetchall()}
    if actual != expected:
        raise ValueError(actual)
    for table in ('facts','truth',SOURCE):
        n,u = db.sql(f'select count(*),count(distinct transaction_id) from {table}').fetchone()
        if n!=u:
            raise ValueError('Duplicate or missing key '+table)
    for table,keys in [('truth','transaction_id'),(SOURCE,'transaction_id,event_at')]:
        if db.sql(f"""select 1 from facts f full join {table} s using({keys})
            where f.transaction_id is null or s.transaction_id is null limit 1""").fetchone():
            raise ValueError('Misaligned '+table)
    for period,(lo,hi) in SPLITS.items():
        n,pos,neg,first,last,bad = db.sql(f"""select count(*),countif(is_laundering=1),
            countif(is_laundering=0),min(event_at),max(event_at),
            countif(sender_last_seconds<=0 or receiver_last_seconds<=0 or pair_last_seconds<=0
                or reverse_last_seconds<=0 or sender_out_degree>sender_out_events
                or receiver_in_degree>receiver_in_events or pair_events>sender_out_events
                or pair_events>receiver_in_events)
            from facts join truth using(transaction_id) where period='{period}'""").fetchone()
        if bad or n!=pos+neg or not lo<=str(first)<=str(last)<hi:
            raise ValueError(period)
        folder = ROOT/'benchmark'/('period='+period)
        result[period] = dict(rows=n,positive=pos,negative=neg,first=str(first),last=str(last),
            bytes=sum(p.stat().st_size for p in folder.glob('*.parquet')),physical_columns=len(fields)+2)
    if sum(x['rows'] for x in result.values())!=db.sql('select count(*) from facts').fetchone()[0]:
        raise ValueError('Unexpected partition')
    return result

def main():
    with connection() as db:
        splits = verify(db)
        examples = db.sql("""select transaction_id,event_at,amount,sender_events,receiver_events,
            sender_amount_mean,sender_last_seconds,pair_events,reverse_events,sender_events_86400s
            from facts where period='train' and (transaction_id=1 or pair_events>0)
            order by transaction_id limit 3""")
        cols = examples.columns
        sample = [dict(zip(cols,row)) for row in examples.fetchall()]
    fields = registry(CONFIG['windows_seconds'])
    counts = dict(Counter(f['category'] for f in fields))
    metrics = json.loads((REPORTS/'build_metrics.json').read_text())
    checks = ['Unique and aligned transaction keys across features, source and labels',
              'Exact source timestamps and partition boundaries',
              'Registry matches physical predictors and types',
              'Positive elapsed times when present and directional degree bounds']
    data = dict(config=CONFIG,features=len(fields),categories=counts,splits=splits,
                build=metrics,examples=sample,checks=checks)
    for name,value in [('split_summary',splits),('feature_engineering_audit',data),('feature_registry',fields)]:
        (REPORTS/(name+'.json')).write_text(json.dumps(value,indent=2,default=str))
    lines = ['# CTGI benchmark audit','',f'{len(fields)} predictors plus transaction_id and event_at. '
        'Hive readers also infer period. Only registry predictors are approved.','']
    lines += [f'- {k} **{v}**' for k,v in counts.items()]
    lines += ['', '## Chronological support','',
              'Period | Rows | Negative | Positive | First | Last | Bytes',
              '--- | --- | --- | --- | --- | --- | ---']
    for name,s in splits.items():
        lines.append(f"{name} | {s['rows']:,} | {s['negative']:,} | {s['positive']:,} | {s['first']} | {s['last']} | {s['bytes']:,}")
    lines += ['', '## Full build','',f"{metrics['seconds']:.2f} seconds including temporary file cleanup. "
        f"Peak process working set {metrics['peak_working_set_bytes']/2**20:.1f} MiB. "
        f"Compressed output {sum(s['bytes'] for s in splits.values()):,} bytes. "
        "Verification and sample excluded. DuckDB buffer budget differs from process memory.",
        '', '## Passed full-data checks','']+['- '+c for c in checks]
    lines += ['', '## Training examples','', ' | '.join(cols),' | '.join(['---']*len(cols))]
    lines += [' | '.join(str(x) if x is not None else 'NULL' for x in row.values()) for row in sample]
    lines += ['', 'See [feature definitions and limitations](../docs/ctgi_feature_engineering.md).']
    (REPORTS/'feature_engineering_audit.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    main()
