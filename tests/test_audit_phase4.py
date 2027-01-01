import unittest
from decimal import Decimal
from src.graph.tracing import trace
from src.graph.scenarios import examples
from itertools import islice
from backend.app.services.review import project
from backend.app.schemas.intelligence import Assumptions

class IndependentAudit(unittest.TestCase):
    def test_split_and_merge_ledger(self):
        edges=next(islice(examples(None),1,2))
        # Source amounts by layer, counted once per observed event.
        self.assertEqual([e['amount'] for e in edges],[12000,4000,4000,4000,4000,4000,4000,12000])
        for seed,direction in [(-1100,'forward'),(-1107,'backward')]:
            result=trace(edges,seed=seed,direction=direction,amount=13000)
            self.assertEqual(sum(e['amount'] for e in edges),48000)
            self.assertEqual(Decimal(result['attributable'])+Decimal(result['unresolved']),13000)
            self.assertEqual(sum(Decimal(x['amount']) for x in result['terminals']),12000)
            self.assertEqual(Decimal(result['observed_volume']),48000)
            self.assertEqual(round(12000/13000*100,2),92.31)
    def test_projection_arithmetic(self):
        p=project('fixture',[[965,10],[5,20]],0.5,Assumptions(volume=10000,analysts=5,hours=8,minutes=10,cost=100))
        for field,value in dict(alerts=300,false_alerts=100,misses=50,workload=50,capacity=240,excess=60,full_cost=30000,limited_cost=24000).items():
            self.assertEqual(getattr(p,field),value)
    def test_tied_events_cannot_forward_immediately(self):
        edges=next(islice(examples(None),1,2))
        edges=[dict(e,ts=10) for e in edges]
        result=trace(edges,seed=-1100,amount=13000)
        self.assertEqual(len(result['links']),1)
        self.assertEqual(Decimal(result['unresolved']),1000)
        self.assertTrue(result['tied_batches'])
    def test_duplicate_and_currency_boundary(self):
        edges=next(islice(examples(None),1,2))
        edges[1]=dict(edges[1],received='USD')
        a=trace(edges,seed=-1100,amount=13000,hops=1)
        b=trace(edges+edges,seed=-1100,amount=13000,hops=1)
        self.assertEqual(a,b)
        self.assertIn(edges[1]['id'],a['excluded_currency'])
        self.assertEqual(len(a['links']),1)

if __name__=='__main__':
    unittest.main()
