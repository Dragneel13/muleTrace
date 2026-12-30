import json, time, ctypes, platform, hashlib
from pathlib import Path
import numpy as np
import xgboost as xgb
from src.features.audit import verify, connection, CONFIG, registry

A=Path('artifacts/models')
R=Path('reports')
params=json.loads(Path('configs/model_config.json').read_text())
fields=registry(CONFIG['windows_seconds'])
names=[f['name'] for f in fields]
groups={'Current':[n for n,f in zip(names,fields) if f['endpoint']=='current']}
for key in ['B','BG','BT','BGT','CTGI']:
    groups[key]=[f['name'] for f in fields if key=='CTGI' or f['category'][0].upper() in key]
groups['Logistic']=groups['Current']

def dump(path,obj):
    path.write_text(json.dumps(obj,indent=2,default=lambda v:v.tolist(),allow_nan=False))

def check(items):
    if items!=fields or any(f['simulated'] or not f['approved_for_training'] for f in items):
        raise ValueError('Unapproved schema')

def resources(start):
    if platform.system()=='Windows':
        c=(ctypes.c_size_t*10)()
        assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(c),ctypes.sizeof(c))
        peak=c[1]
    else:
        import resource
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    return dict(seconds=time.perf_counter()-start,peak_bytes=peak)

def data(period,cols):
    check(json.loads((R/'feature_registry.json').read_text()))
    if not set(cols)<=set(names): raise ValueError('Unknown predictor')
    size=json.loads((R/'split_summary.json').read_text())[period]['rows']
    X=np.empty((size,len(cols)),np.float32,order='F')
    ids=np.empty(size,np.int64)
    y=np.empty(size,np.int8)
    days=np.empty(size,np.int32)
    offset=0
    with connection() as db:
        db.execute("create table labels as select transaction_id,is_laundering from 'data/processed/labels.parquet'")
        for p in sorted(Path('data/features/benchmark/period='+period).glob('*.parquet')):
            result=db.execute(f"""select transaction_id,is_laundering,epoch(event_at)::bigint//86400 as day_id,
                {','.join(cols)} from '{p.as_posix()}' join labels using(transaction_id) order by transaction_id""")
            batch=result.fetchnumpy()
            end=offset+len(batch['transaction_id'])
            for k,out in [('transaction_id',ids),('is_laundering',y),('day_id',days)]:
                out[offset:end]=batch[k]
            for j,k in enumerate(cols):
                X[offset:end,j]=np.ma.filled(batch[k].astype(np.float32),np.nan)
            offset=end
            del batch
    assert offset==size and np.all(days[1:]>=days[:-1])
    return X,y,days,ids

def matrix(X,y):
    return xgb.QuantileDMatrix(X,label=y,max_bin=params['max_bin'],nthread=params['nthread'])

def main():
    start=time.perf_counter()
    if (A/'frozen.json').exists():
        raise RuntimeError('Use a fresh workspace for reproduction. Frozen models already exist.')
    A.mkdir(parents=True,exist_ok=True)
    check(json.loads((R/'feature_registry.json').read_text()))
    with connection() as db:
        assert verify(db)==json.loads((R/'split_summary.json').read_text())
    X,y,d,_=data('train',names)
    cut=np.searchsorted(d,int(np.datetime64('2023-04-20').astype(int)))
    ratio=(cut-y[:cut].sum())/y[:cut].sum()
    print('verified',cut,ratio,flush=True)
    train=matrix(X[:cut],y[:cut])
    valid=xgb.QuantileDMatrix(X[cut:],label=y[cut:],ref=train,max_bin=64,nthread=8)
    search=[]
    for power in [.5,1.]:
        model=xgb.train(dict(params,scale_pos_weight=float(ratio**power)),train,60,
            evals=[(valid,'internal')],early_stopping_rounds=8,verbose_eval=10)
        search.append((model.best_score,power,model.best_iteration+1))
    del train,valid,model
    _,power,rounds=max(search)
    weight=float(((len(y)-y.sum())/y.sum())**power)
    print(search,flush=True)
    for key,cols in groups.items():
        print(key,time.perf_counter()-start,flush=True)
        Z=X if cols==names else X[:,[names.index(k) for k in cols]]
        if key=='Logistic':
            from sklearn.linear_model import LogisticRegression
            from sklearn.preprocessing import StandardScaler
            from threadpoolctl import threadpool_limits
            with threadpool_limits(limits=2):
                scaler=StandardScaler()
                z=scaler.fit_transform(Z)
                lr=LogisticRegression(class_weight='balanced',max_iter=150).fit(z,y)
                dump(A/'Logistic.json',dict(mean=scaler.mean_,scale=scaler.scale_,coef=lr.coef_[0],bias=lr.intercept_[0]))
        else:
            q=matrix(Z,y)
            model=xgb.train(dict(params,scale_pos_weight=weight),q,rounds)
            model.save_model(A/(key+'.ubj'))
            del q,model
        del Z
    dump(A/'training.json',dict(params=params,groups=groups,search=search,weight=weight,rounds=rounds,
        schema=hashlib.sha256((R/'feature_registry.json').read_bytes()).hexdigest(),
        version=xgb.__version__,python=platform.python_version(),resources=resources(start)))

if __name__=='__main__':
    main()
