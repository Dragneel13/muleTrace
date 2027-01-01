"""Build a separate synthetic demo bundle. Run from repository root."""
from pathlib import Path
import json,hashlib,shutil,time
import duckdb

out=Path('.cloud-data')
root=out/'data/investigations'
def sha(p):
    with p.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def build():
    start=time.perf_counter()
    for name,digest in json.loads(Path('reports/release_hashes.json').read_text()).items():
        if sha(Path(name))!=digest: raise ValueError('Frozen artifact drift: '+name)
    root.mkdir(parents=True,exist_ok=True)
    manifest=out/'subset.json'
    manifest.write_text('{}')
    paths=[]
    def copy(name):
        p=out/name
        p.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(name,p)
        paths.append(p)
    for name in ['artifacts/models/CTGI.ubj','artifacts/models/frozen.json','docs/model_card.md',
                 *['reports/'+f+'.json' for f in ('model_evaluation','ablation_study','graph_evaluation','shap_CTGI',
                     'threshold_analysis','model_charts/curves','ui_precision_recall','dataset_audit')],
                 *[f'data/investigations/case{i}.json' for i in range(5)]]:
        copy(name)
    db=duckdb.connect()
    db.execute("set threads=3;set memory_limit='1GB'")
    db.execute("""create view ledger as from 'data/investigations/sender.parquet';
        create temp table anchors as select unnest([sender_account,receiver_account]) id from ledger where transaction_id=2146;
        create temp table subset as from ledger where event_at<'2022-10-09'
        or sender_account in (from anchors) or receiver_account in (from anchors)
        or hash(sender_account)%1000=0 or hash(receiver_account)%1000=0;
        create temp table selected as select transaction_id from subset;
        create temp table accounts as select distinct unnest([sender_account,receiver_account]) account_id from subset""")
    def write(file,sql):
        p=out/'data'/(file+'.parquet')
        p.parent.mkdir(exist_ok=True,parents=True)
        paths.append(p)
        return db.execute(f"copy ({sql}) to '{p.as_posix()}' (format parquet,compression zstd,row_group_size 16384)").fetchone()[0]
    n=write('investigations/sender','from subset order by sender_account,event_at,transaction_id')
    write('investigations/receiver','from subset order by receiver_account,event_at,transaction_id')
    write('investigations/scores','select transaction_id,raw_score,risk_score,alert,tier,model_version from subset')
    ac=write('demo/accounts',"from 'data/demo/accounts.parquet' semi join accounts using(account_id)")
    sessions=write('demo/sessions',"from 'data/demo/sessions.parquet' semi join selected using(transaction_id)")
    parts={}
    for part in ('train','validation','test'):
        sql=f"from 'data/features/benchmark/period={part}/*.parquet' semi join selected using(transaction_id) order by transaction_id"
        parts[part]=write(f'features/benchmark/period={part}/rows',sql)
    full_rows,full_alerts=db.execute("select count(*),countif(alert) from ledger").fetchone()
    counts=db.execute("select count(distinct transaction_id),countif(alert),min(event_at),max(event_at) from subset").fetchone()
    tiers=dict(db.execute("select tier,count(*) from subset group by all order by 1").fetchall())
    alerts_by_period=dict(db.execute("""select case when event_at<'2023-05-20' then 'train'
        when event_at<'2023-07-07' then 'validation' else 'test' end,countif(alert)
        from subset group by all order by 1""").fetchall())
    mismatch=db.execute("""select count(*) from (from subset full join
        (from '.cloud-data/data/features/benchmark/period=*/*.parquet') f using(transaction_id,event_at)
        where sender_account is null or f.period is null)""").fetchone()[0]
    sess_bad=db.execute("""select count(*) from '.cloud-data/data/demo/sessions.parquet' s
        left join selected using(transaction_id) where selected.transaction_id is null""").fetchone()[0]
    sess_dup=db.execute("select count(*)-count(distinct transaction_id) from '.cloud-data/data/demo/sessions.parquet'").fetchone()[0]
    if mismatch or sess_bad or sess_dup or not (0<sessions<=n) or sum(parts.values())!=n or counts[0]!=n or ac!=db.sql('select count(*) from accounts').fetchone()[0]:
        raise ValueError(f'Subset alignment failed: mismatch={mismatch} sess_bad={sess_bad} sess_dup={sess_dup} sessions={sessions} n={n}')
    info=dict(profile='synthetic-subset-v1',rows=n,full_benchmark_rows=full_rows,
        full_benchmark_alerts=full_alerts,coverage_pct=round(100*n/full_rows,4),
        accounts=ac,alerts=counts[1],sessions=sessions,session_coverage_pct=round(100*sessions/n,2),
        periods=parts,alerts_by_period=alerts_by_period,tiers=tiers,
        first=str(counts[2]),last=str(counts[3]),graph_complete=False,full_benchmark_preserved=True,
        score_source='Original full-history frozen CTGI features (precomputed on full 9.5M benchmark)',
        disclosure='Purposively selected synthetic subset. Subset statistics are not full-dataset results. Graph coverage is incomplete outside selected accounts and dates.',
        selection='Before 2022-10-09 or either endpoint of 2146 or DuckDB 1.4.3 hash(account) % 1000 = 0 for either endpoint',
        files={p.relative_to(out).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in paths})
    manifest.write_text(json.dumps(info,indent=2))
    Path('reports/cloud_subset.json').write_text(manifest.read_text())
    print({k:v for k,v in info.items() if k!='files'},sum(p.stat().st_size for p in paths)+manifest.stat().st_size,time.perf_counter()-start)
if __name__=='__main__': build()
