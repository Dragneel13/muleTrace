from .train import A,groups,names,np,xgb,json
from .explain import shap,factors
from scipy.special import expit

def load(key):
    model=xgb.Booster(params={'nthread':8})
    model.load_model(A/(key+'.ubj'))
    return model

def scores(key,X):
    if key=='Logistic':
        m=json.loads((A/'Logistic.json').read_text())
        return expit(((X-m['mean'])/m['scale'])@m['coef']+m['bias'])
    return load(key).inplace_predict(X)

class Engine:
    def __init__(self,policy_path=A/'frozen.json',key=None):
        config=json.loads(policy_path.read_text())
        self.key=key or config['selected']
        self.cols=config['groups'][self.key]
        if self.cols!=groups[self.key]: raise ValueError('Schema mismatch')
        self.policy=config['thresholds'][self.key]
        self.model=load(self.key)
        self.version=config['version']
        self.schema=config['schema']

    def batch(self,records):
        if not records: return []
        if any(set(r)!=set(self.cols) for r in records): raise ValueError('Exact predictor keys required')
        X=np.array([[r[c] for c in self.cols] for r in records],dtype=np.float32)
        if np.isinf(X).any(): raise ValueError('Infinite input')
        out=[]
        for row,p,values in zip(X,self.model.inplace_predict(X),shap(self.model,X)):
            high=bool(p>=self.policy['high'])
            out.append(dict(raw=float(p),risk_score=100*float(p),alert=high,
                tier='high' if high else 'medium' if p>=self.policy['medium'] else 'low',
                model_version=self.version+'-'+self.key,schema_version=self.schema,
                **factors(self.cols,row,values)))
        return out

    def predict(self,record):
        return self.batch([record])[0]
