"""Read-only reproduction from the frozen artifacts. Run from repository root."""
import json
from pathlib import Path
import duckdb
import numpy as np
import xgboost as xgb
from scipy.special import expit

def read(path):
    return json.loads(Path(path).read_text())

policy=read('artifacts/models/frozen.json')
test=read('reports/model_evaluation.json')['test']
reg=read('reports/feature_registry.json')
assert all(f['approved_for_training'] and not f['simulated'] for f in reg)
fields=[f['name'] for f in reg]
assert policy['groups']['CTGI']==fields
assert all(set(g)<=set(fields) for g in policy['groups'].values())
db=duckdb.connect(config={'threads':2,'memory_limit':'700MB'})
db.execute("create view features as select * from 'data/features/benchmark/*/*.parquet'")
db.execute("create view labels as select transaction_id,is_laundering from 'data/processed/labels.parquet'")
print(db.sql("select period,count(*),sum(is_laundering::int),min(event_at),max(event_at) from features join labels using(transaction_id) group by 1").fetchall(),flush=True)
for v in ('features','labels'):
    assert db.sql(f"select count(*), count(distinct transaction_id) from {v}").fetchone()==(9504852,9504852)
models={}
for name in policy['groups']:
    if name!='Logistic':
        m=xgb.Booster()
        m.load_model('artifacts/models/'+name+'.ubj')
        m.set_param({'nthread':2})
        models[name]=m
lr=read('artifacts/models/Logistic.json')
counts={k:np.zeros(4,dtype=int) for k in policy['groups']}
query="select is_laundering,"+",".join(fields)+" from features join labels using(transaction_id) where period='test'"
db.execute("create temp table held as "+query)
for offset in range(0,1384809,65536):
    b=db.execute("select * from held where rowid>=? and rowid<?",[offset,offset+65536]).fetchnumpy()
    y=b['is_laundering'].astype(int)
    X=np.column_stack([np.ma.filled(b[k].astype(np.float32),np.nan) for k in fields])
    for name,names in policy['groups'].items():
        z=X[:,[fields.index(n) for n in names]]
        if name=='Logistic':
            score=expit(((z-lr['mean'])/lr['scale'])@lr['coef']+lr['bias'])
        else:
            score=models[name].inplace_predict(z)
        assert np.isfinite(score).all()
        counts[name]+=np.bincount(2*y+(score>=policy['thresholds'][name]['high']),minlength=4)
for name,v in counts.items():
    tn,fp,fn,tp=map(int,v)
    metrics=[tp/(tp+fp),tp/(tp+fn),2*tp/(2*tp+fp+fn)]
    print(name,len(policy['groups'][name]),policy['thresholds'][name]['high'],v.tolist(),metrics,flush=True)
    assert test[name]['matrix']==[[tn,fp],[fn,tp]]
    assert np.allclose(metrics,[test[name][k] for k in ('precision','recall','f1')],atol=1e-10,rtol=0)
