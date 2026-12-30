"""Materialize display data only. No model fitting, selection or rescoring."""
from pathlib import Path
import json
import numpy as np
from sklearn.metrics import precision_recall_curve, average_precision_score
from backend.app.api.v1.data import dashboard_data
from backend.app.repositories.ledger import ledger,version,ROOT

def main():
    for dataset in ['benchmark','replay']:
        stamp=version(dataset)
        with ledger(dataset) as store:
            store.db.execute(f"copy (from ledger where alert) to '{ROOT}/{dataset}-{stamp}.parquet' (format parquet)")
        out=dashboard_data(dataset,-2208988800,4102444800,stamp)
        (ROOT/f'{dataset}-{stamp}.json').write_text(json.dumps(out))
    with ledger('benchmark') as store:
        values=store.db.sql("""select raw_score,is_laundering from 'data/investigations/scores.parquet'
            join 'data/features/benchmark/period=test/*.parquet' using(transaction_id)
            join 'data/processed/labels.parquet' using(transaction_id)""").fetchnumpy()
    y,p=values['is_laundering'],values['raw_score']
    frozen=json.loads(Path('reports/model_evaluation.json').read_text())['test']['CTGI']['ap']
    actual=average_precision_score(y,p)
    print(len(y),actual,frozen)
    assert len(y)==1384809 and abs(actual-frozen)<1e-7
    precision,recall,_=precision_recall_curve(y,p)
    k=np.flatnonzero(np.diff(recall))
    idx=np.unique(np.r_[0,k,k+1,len(recall)-1])
    Path('reports/ui_precision_recall.json').write_text(json.dumps([recall[idx].tolist(),precision[idx].tolist()]))
if __name__=='__main__': main()
