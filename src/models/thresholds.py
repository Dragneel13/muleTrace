import numpy as np
from sklearn.metrics import precision_recall_curve

def policy(y,p):
    precision,recall,t=precision_recall_curve(y,p)
    f=5*precision*recall/(4*precision+recall+1e-16)
    i=f[:-1].argmax()
    return dict(high=float(t[i]),medium=float(min(t[i],np.quantile(p,.99))),validation_f2=float(f[i]))

def queue(p,days,k):
    order=np.argsort(-p,kind='stable')
    order=order[np.argsort(days[order],kind='stable')]
    idx=np.arange(len(p))
    starts=np.maximum.accumulate(np.where(np.r_[True,np.diff(days[order])!=0],idx,0))
    mask=np.zeros(len(p),bool)
    mask[order[idx-starts<k]]=True
    return mask
