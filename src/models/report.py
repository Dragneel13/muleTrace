import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .train import R,A,json,np,dump

folder=R/'model_charts'
read=lambda path: json.loads(path.read_text())
ev=read(R/'model_evaluation.json')
curves=read(folder/'curves.json')
selected=ev['selected']
training=read(A/'training.json')
policy=read(A/'frozen.json')
test=ev['test']
sh=read(R/('shap_'+selected+'.json'))
plt.rcParams.update({'figure.figsize':(10,6),'axes.spines.top':False,'axes.spines.right':False,
    'axes.grid':True,'grid.alpha':.18,'axes.axisbelow':True,'font.size':11})

def save(key,title,x,y,legend=False):
    plt.title(title,loc='left',pad=16,fontweight='bold',color='#163D35')
    plt.xlabel(x)
    plt.ylabel(y)
    if legend: plt.legend(fontsize=9)
    plt.tight_layout()
    plt.savefig(folder/(key+'.png'),dpi=135)
    plt.close()

for key,title,x,y in [('pr','Precision and recall','Recall','Precision'),
                      ('roc','ROC','False positive rate','True positive rate'),
                      ('calibration','Reliability of uncalibrated scores','Mean score','Observed fraction')]:
    split='validation' if key=='calibration' else 'test'
    if key=='calibration': plt.plot([0,1],[0,1],'k--',alpha=.4)
    for name,c in curves[split].items():
        plt.plot(*c[key],label=name,marker='.' if key=='calibration' else None)
    save(key,title+' | '+split,x,y,True)
t,p,r=curves['validation'][selected]['threshold']
plt.plot(t,p,label='Precision')
plt.plot(t,r,label='Recall')
plt.axvline(policy['thresholds'][selected]['high'],color='#B94B48',ls='--',label='Frozen cutoff')
save('threshold',selected+' | validation','Score threshold','Fraction',True)
for key in test:
    plt.plot([50,100,200],[v['recall'] for v in test[key]['capacity'].values()],marker='o',label=key)
save('capacity','Daily review capacity | test','Alerts per observed day','Recall',True)
for key,title,values in [('comparison','Average precision | test',{k:v['ap'] for k,v in test.items()}),
     ('ablation','F2 at frozen thresholds | test',{k:v['f2'] for k,v in test.items() if k!='Logistic'}),
     ('shap',selected+' | mean absolute TreeSHAP margin',dict(sorted(sh['importance'].items(),key=lambda x:x[1])[-15:]))]:
    bars=plt.barh(list(values),list(values.values()),color='#163D35')
    plt.bar_label(bars,fmt='%.4f',padding=4)
    plt.xlim(0,max(values.values())*1.17)
    save(key,title,'','')
fig,axes=plt.subplots(2,4,figsize=(14,7))
for ax,(k,v) in zip(axes.flat,test.items()):
    ax.imshow(np.log1p(v['matrix']),cmap='Greens')
    ax.set(title=k,xticks=[0,1],yticks=[0,1])
    ax.grid(False)
    for i,row in enumerate(v['matrix']):
        for j,val in enumerate(row):
            ax.text(j,i,f'{val:,}',ha='center',color='white' if val>1500 else 'black')
axes.flat[-1].axis('off')
fig.suptitle('Test counts | rows actual, columns predicted | log colour scale')
fig.tight_layout()
fig.savefig(folder/'confusion.png',dpi=135)
plt.close()
dump(folder/'summary.json',dict(test=test,shap=sh,thresholds=policy['thresholds']))
lines=['# Phase 3 benchmark','',f'Validation AP selected **{selected}** among tree models. Scores are uncalibrated.',
       'Confusion order is TN, FP, FN, TP. Capacity cells show precision / recall.']
for split in ['validation','test']:
    lines+=['','## '+split,'','Model | AP | PR area | ROC area | Precision | Recall | F1 | F2 | FPR | Brier | Confusion',
            '--- | '*10+'---']
    for k,v in ev[split].items():
        lines.append(k+' | '+' | '.join(f'{v[m]:.7f}' for m in ['ap','pr_auc','roc_auc','precision','recall','f1','f2','fpr','brier'])+' | '+str(v['matrix']))
    lines+=['','Model | 50 | 100 | 200','--- | --- | --- | ---']
    for k,v in ev[split].items():
        lines.append(k+' | '+' | '.join(f"{c['precision']:.5f} / {c['recall']:.5f}" for c in v['capacity'].values()))
lines+=['','## Validation slices at 100 per day','',
        'Slice | Rows | Positive | BGT FP | CTGI FP | BGT TP | CTGI TP','--- | --- | --- | --- | --- | --- | ---']
for k,v in ev['validation']['BGT']['slices'].items():
    a,b=v['matrix'],ev['validation']['CTGI']['slices'][k]['matrix']
    lines.append(f"{k} | {v['n']} | {v['positive']} | {a[0][1]} | {b[0][1]} | {a[1][1]} | {b[1][1]}")
lines+=['','## Resources','']
for label,v in [('Training',training['resources']),('Evaluation',ev['resources'])]:
    lines.append(f"- {label} took {v['seconds']:.2f} s with peak working set {v['peak_bytes']/2**20:.1f} MiB.")
for path in sorted(A.glob('*')):
    lines.append(f'- {path.name} occupied {path.stat().st_size:,} bytes.')
lines+=['','See [model card](../docs/model_card.md) for methods, limitations and interpretation.']
(R/'model_evaluation.md').write_text('\n'.join(lines)+'\n')
