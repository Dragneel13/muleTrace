import unittest
from src.models.train import A,R,fields,groups,check,json,np,xgb,connection
from src.models.predict import Engine,load
from src.models.explain import shap
from src.models.thresholds import queue,policy
from scipy.special import expit

class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=Engine()
        with connection() as db:
            cols=cls.engine.cols
            samples=db.sql(f"""select {','.join(cols)} from
                'data/features/benchmark/period=validation/*.parquet' order by transaction_id limit 8""").fetchall()
            cls.rows=[dict(zip(cols,r)) for r in samples]

    def test_schema(self):
        check(fields)
        for key in ['transaction_id','sender_account','receiver_account','is_laundering','laundering_type','event_at']:
            with self.assertRaises(ValueError):
                check(fields+[dict(name=key)])
            self.assertFalse(any(key in v for v in groups.values()))
        self.assertEqual(groups,json.loads((A/'training.json').read_text())['groups'])

    def test_alignment(self):
        from src.features.audit import verify
        with connection() as db:
            self.assertEqual(verify(db),json.loads((R/'split_summary.json').read_text()))

    def test_batch(self):
        out=self.engine.batch(self.rows)
        for row,score in zip(self.rows,out):
            single=self.engine.predict(dict(reversed(list(row.items()))))
            self.assertAlmostEqual(single['raw'],score['raw'],places=6)
            self.assertTrue(0<=score['risk_score']<=100)
            self.assertEqual(score['alert'],score['raw']>=self.engine.policy['high'])

    def test_unknown(self):
        with self.assertRaises(ValueError): self.engine.predict({})
        with self.assertRaises(ValueError): self.engine.predict(dict(self.rows[0],unknown=1))
        self.assertTrue(np.isfinite(self.engine.predict(dict.fromkeys(self.engine.cols))['raw']))

    def test_reload_explanation(self):
        X=np.asarray([list(r.values()) for r in self.rows],dtype=np.float32)
        values=shap(self.engine.model,X)
        p=load(self.engine.key).inplace_predict(X)
        np.testing.assert_allclose(expit(values.sum(axis=1)),p,atol=1e-5)
        np.testing.assert_allclose(p,[v['raw'] for v in self.engine.batch(self.rows)],atol=1e-6)
        for row,out in zip(self.rows,self.engine.batch(self.rows)):
            for direction,sign in [('increasing',1),('decreasing',-1)]:
                for f in out[direction]:
                    self.assertGreater(sign*f['contribution'],0)
                    self.assertEqual(f['value'],row[f['feature']] if row[f['feature']] is None else float(np.float32(row[f['feature']])))

    def test_freeze(self):
        self.assertEqual((A/'frozen.json').read_bytes(),(R/'threshold_analysis.json').read_bytes())
        y=np.array([0,1,0,1])
        p=np.array([.1,.9,.2,.8])
        self.assertEqual(policy(y,p)['high'],.8)
        self.assertEqual(queue(p,np.array([1,1,2,2]),1).tolist(),[False,True,False,True])
