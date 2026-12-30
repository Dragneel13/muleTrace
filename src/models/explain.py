import numpy as np
import xgboost as xgb

def shap(model,X):
    return model.predict(xgb.DMatrix(X,nthread=4),pred_contribs=True)

def factors(cols,row,values,k=4):
    def items(sign):
        result=[]
        for i in np.argsort(-sign*values[:-1]):
            if sign*values[i]<=0 or len(result)>=k: break
            v=None if np.isnan(row[i]) else float(row[i])
            result.append(dict(feature=cols[i],value=v,contribution=float(values[i]),
                text=f"{cols[i].replace('_',' ')} = {v if v is not None else 'unavailable'} "
                     f"shifted the model margin by {values[i]:+.4f}."))
        return result
    return dict(increasing=items(1),decreasing=items(-1),base_margin=float(values[-1]))
