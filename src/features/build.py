import json
import time
import tempfile
import sys
from pathlib import Path
import duckdb
from src.graph.temporal import INCIDENCE, PROJECTION
from .spec import calculate, projection, registry

CONFIG = json.loads(Path('configs/features.json').read_text())
ROOT = Path('data/features')
SOURCE = "'data/processed/transactions.parquet'"
SPLITS = {'train':('2022-10-07','2023-05-20'),
          'validation':('2023-05-20','2023-07-07'),
          'test':('2023-07-07','2023-08-24')}

def connection():
    return duckdb.connect(config={'memory_limit':CONFIG['memory_limit'],'threads':CONFIG['threads'],
                                  'preserve_insertion_order':False})

def joined(windows,table):
    return f"""select source.transaction_id,source.event_at,{projection(windows)}
        from source join {table} sender using(transaction_id)
        join {table} receiver using(transaction_id)
        where sender.side=1 and receiver.side=0"""

def build(db,output,work,shards,windows):
    if sorted(set(windows))!=windows or len(windows)<2 or windows[0]<1:
        raise ValueError('Need ascending positive windows')
    db.execute(f"""copy (select *,hash(node)%{shards} bucket from ({INCIDENCE}))
        to '{work}/edges' (format parquet,partition_by(bucket))""")
    for i in range(shards):
        path = f'{work}/edges/bucket={i}'
        if not Path(path).exists():
            continue
        db.execute(f"create or replace view shard as from '{path}/*.parquet'")
        db.execute(f"""copy (select *,transaction_id//1000000 block_id from ({calculate(windows)}))
            to '{work}/stats' (format parquet,partition_by(block_id),append)""")
        print('Account shard',i+1,flush=True)
    for block in sorted(Path(work,'stats').glob('block_id=*')):
        n = int(block.name.split('=')[1])
        db.execute(f"create or replace view stats as from '{block.as_posix()}/*.parquet'")
        sql = joined(windows,'stats')+f' and source.transaction_id between {n*1000000} and {n*1000000+999999}'
        split = 'case '+ ' '.join(f"when event_at>='{lo}' and event_at<'{hi}' then '{s}'" for s,(lo,hi) in SPLITS.items())+" else error('outside benchmark') end"
        db.execute(f"""copy (select *,{split} as period from ({sql}) order by transaction_id)
            to '{output}' (format parquet,compression zstd,partition_by(period),filename_pattern 'part{n}_{{i}}',overwrite_or_ignore)""")
        print('Output block',n,flush=True)

def run(sample=False):
    start = time.perf_counter()
    windows = CONFIG['windows_seconds']
    with tempfile.TemporaryDirectory(dir=ROOT) as folder, connection() as db:
        work = Path(folder).as_posix()
        output = work+'/sample' if sample else ROOT.as_posix()+'/benchmark'
        db.execute(f"set temp_directory='{work}/spill'")
        suffix = ' order by event_at,transaction_id limit 20000' if sample else ''
        db.execute(f"create view source as select {PROJECTION} from {SOURCE}{suffix}")
        build(db,output,work,2 if sample else CONFIG['account_shards'],windows)
        if sample:
            stats = db.sql(f"""select count(*),count(distinct transaction_id),min(sender_events),
                min(receiver_events),max(pair_events) from '{output}/period=*/*.parquet'""").fetchone()
            print(stats)
            assert stats[:4]==(20000,20000,0,0)
        else:
            Path('reports/feature_registry.json').write_text(json.dumps(registry(windows),indent=2))
    elapsed = time.perf_counter()-start
    print('Elapsed seconds',elapsed)
    if not sample:
        if sys.platform=='win32':
            import ctypes
            counters = (ctypes.c_size_t*10)()
            handle = ctypes.c_void_p(-1)
            if not ctypes.windll.psapi.GetProcessMemoryInfo(handle,ctypes.byref(counters),ctypes.sizeof(counters)):
                raise ctypes.WinError()
            peak = counters[1]
        else:
            import resource
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
        Path('reports/build_metrics.json').write_text(json.dumps(dict(seconds=elapsed,peak_working_set_bytes=peak)))

if __name__=='__main__':
    run('--sample' in sys.argv)
