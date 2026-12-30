from src.models.predict import Engine
from src.models.train import np,resources,time,dump
from src.data.common import connect,save

FEATURES="'data/features/benchmark/period=*/*.parquet'"

def score(db):
    e=Engine()
    db.execute('create table scores(transaction_id bigint,raw_score float)')
    reader=db.cursor().execute(f"select transaction_id,{','.join(e.cols)} from {FEATURES}")
    while True:
        block=reader.fetchmany(32768)
        if not block: break
        ids=np.fromiter((r[0] for r in block),dtype=np.int64)
        matrix=np.array(block,dtype=np.float32)
        preds=e.model.inplace_predict(matrix[:,1:])
        db.register('chunk',np.vstack((ids,preds)))
        db.execute('insert into scores select * from chunk')
    return save(db,f"""select *,raw_score::double*100 risk_score,
        raw_score>={e.policy['high']} alert,case when raw_score>={e.policy['high']} then 'high'
        when raw_score>={e.policy['medium']} then 'medium' else 'low' end tier,
        '{e.version}-{e.key}' model_version from scores""",'investigations/scores')

def explain(db,tid):
    e=Engine()
    row=db.execute(f"select {','.join(e.cols)} from {FEATURES} where transaction_id=?",[tid]).fetchone()
    return e.predict(dict(zip(e.cols,row))) if row else None

