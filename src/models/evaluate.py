from .train import A,R,fields,names,groups,data,dump,resources,np,json,time,connection
from .predict import scores,load
from .thresholds import policy,queue
from .explain import shap,factors
from sklearn import metrics as m
from sklearn.calibration import calibration_curve

def metrics(y,mask):
    tp=int(y[mask].sum())
    fp=int(mask.sum()-tp)
    fn=int(y.sum()-tp)
    tn=len(y)-tp-fp-fn
    return dict(matrix=[[tn,fp],[fn,tp]],precision=tp/max(tp+fp,1),recall=tp/max(tp+fn,1),
        f1=2*tp/max(2*tp+fp+fn,1),f2=5*tp/max(5*tp+fp+4*fn,1),fpr=fp/max(fp+tn,1))

def curves(y,p):
    pr,re,t=m.precision_recall_curve(y,p)
    f,r,_=m.roc_curve(y,p)
    obs,pred=calibration_curve(y,p,n_bins=20)
    i=np.unique(np.linspace(0,len(t)-1,501).astype(int))
    j=np.unique(np.linspace(0,len(f)-1,501).astype(int))
    return dict(pr_auc=m.auc(re,pr),ap=m.average_precision_score(y,p),roc_auc=m.auc(f,r),
        brier=float(np.mean((p-y)**2))),dict(pr=[re[i],pr[i]],roc=[f[j],r[j]],
        threshold=[t[i],pr[i],re[i]],calibration=[pred,obs])

def slices(X,y,ids,mask):
    col=lambda k:X[:,names.index(k)]
    with connection() as db:
        source=db.sql("""select transaction_id,payment_currency from 'data/processed/transactions.parquet'
            where event_at>='2023-05-20' and event_at<'2023-07-07' order by transaction_id""").fetchnumpy()
        assert np.array_equal(ids,source['transaction_id'])
        currency=source['payment_currency']
    tests={'limited':(col('sender_events')<5)|(col('receiver_events')<5),
        'regular':col('pair_events')>=10,'high GBP':(currency=='UK pounds')&(col('amount')>=20000),
        'frequent':col('sender_events_86400s')>=5}
    tests.update({c:currency==c for c in np.unique(currency)})
    from src.features.spec import CHANNELS
    tests.update({c:col('channel_'+str(i))==1 for i,c in enumerate(CHANNELS)})
    out={}
    for name,s in tests.items():
        out[name]=dict(n=int(s.sum()),positive=int(y[s].sum()),**metrics(y[s],mask[s]))
    return out

def main():
    start=time.perf_counter()
    training=json.loads((A/'training.json').read_text())
    if (A/'frozen.json').exists(): raise RuntimeError('Already frozen. Do not reselect on test.')
    result={}
    charts={}
    policies={}
    for period in ['validation','test']:
        X,y,days,ids=data(period,names)
        result[period]={}
        charts[period]={}
        for key,cols in groups.items():
            print(period,key,flush=True)
            p=scores(key,X[:,[names.index(c) for c in cols]])
            if period=='validation': policies[key]=policy(y,p)
            summary,chart=curves(y,p)
            charts[period][key]=chart
            summary.update(metrics(y,p>=policies[key]['high']))
            summary['capacity']={}
            for k in (50,100,200):
                mask=queue(p,days,k)
                summary['capacity'][str(k)]=metrics(y,mask)
                if period=='validation' and k==100 and key in ('CTGI','BGT'):
                    summary['slices']=slices(X,y,ids,mask)
            result[period][key]=summary
        if period=='validation':
            selected=max(list(groups)[:-1],key=lambda key:result[period][key]['ap'])
            frozen=dict(selected=selected,thresholds=policies,groups=groups,version='ctgi-v1',schema=training['schema'])
            dump(A/'frozen.json',frozen)
            dump(R/'threshold_analysis.json',frozen)
            rng=np.random.default_rng(2027)
            idx=rng.choice(len(y),4096,replace=False)
            for key in sorted({selected,'CTGI'}):
                cols=groups[key]
                sample=X[idx][:,[names.index(c) for c in cols]]
                sh=shap(load(key),sample)
                imp=dict(zip(cols,np.mean(abs(sh[:,:-1]),axis=0)))
                cat={g:sum(float(imp.get(f['name'],0)) for f in fields if f['category']==g)
                    for g in ['behavioural','graph','temporal','context']}
                example=int(sh.sum(axis=1).argmax())
                dump(R/('shap_'+key+'.json'),dict(importance=imp,categories=cat,
                    transaction_id=int(ids[idx[example]]),**factors(cols,sample[example],sh[example])))
            dump(R/'validation.json',result[period])
        del X
    dump(R/'model_evaluation.json',dict(selected=selected,resources=resources(start),**result))
    dump(R/'ablation_study.json',{p:{k:{f:v for f,v in s.items() if f!='slices'}
        for k,s in models.items() if k!='Logistic'} for p,models in result.items()})
    folder=R/'model_charts'
    folder.mkdir(exist_ok=True)
    dump(folder/'curves.json',charts)

if __name__=='__main__':
    main()
