import unittest
from src.graph.tracing import trace
from src.graph.scenarios import examples

class Money(unittest.TestCase):
    def setUp(self):
        self.rows=next(examples(None))
        self.merge=next(x for i,x in enumerate(examples(None)) if i==1)

    def test_conservation(self):
        for direction,seed in [('forward',-1100),('backward',-1107)]:
            t=trace(self.merge*2,seed=seed,direction=direction,amount=13000)
            self.assertEqual(t['unresolved'],'1000')
            self.assertEqual(sum(int(v['amount']) for v in t['terminals']),12000)
            self.assertEqual(len(t['links']),8)
            times={v['id']:v['ts'] for v in self.merge}
            for v in t['links']:
                self.assertLessEqual(int(v['allocated']),int(v['observed']))
                for p in v['parts']:
                    path=[times[x] for x in p['path']]
                    self.assertEqual(path,sorted(set(path),reverse=direction=='backward'))

    def test_tie_currency(self):
        self.rows[1]['ts']=self.rows[0]['ts']
        self.rows[2]['received']='Euro'
        t=trace(self.rows,seed=-1000)
        self.assertTrue(t['tied_batches'])
        self.assertEqual(t['excluded_currency'],[-1002])
        self.assertEqual([v['id'] for v in t['links']],[-1000,-1003])

    def test_report(self):
        t=trace(self.rows,account='D01',amount=5000,currency='INR',hops=1)
        self.assertEqual(len(t['links']),1)
        self.assertEqual(t['attributable'],'5000')
        t=trace(self.rows,seed=-1000,minimum=4000)
        self.assertEqual(len(t['links']),1)

