import unittest,json
from src.graph.store import Store
from src.graph.evidence import inspect,investigate
from src.graph.scenarios import examples
from src.graph.explorer import explore
from src.models.batch_score import explain

class LocalGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store=Store()
        cls.cases=list(examples(cls.store.db))

    def test_controls(self):
        for i,edges in enumerate(self.cases):
            result=inspect(edges)
            self.assertEqual(result,json.loads(json.dumps(result,allow_nan=False)))
            self.assertTrue(all(e['alert'] is None and 'label' not in e for e in edges))
            self.assertEqual(result['networks'][0]['candidate'],i<3)
        self.assertIn('device',inspect(self.cases[3])['accounts'][0]['factors'])
        self.assertEqual(len(self.cases[4]),120)

    def test_patterns(self):
        for edges,expected in zip(self.cases,[{'split','fan_out','pass_through'},{'merge','split','fan_in'},{'cycle','reciprocal'}]):
            self.assertTrue(expected<={p['type'] for p in inspect(edges)['patterns']})
        edges=self.cases[2]
        self.assertEqual(len(inspect(edges+edges)['timeline']),5)
        self.assertEqual(inspect(edges+edges)['volume']['INR'],25000)
        self.assertEqual(len(inspect(edges)['components']['strong']),1)

    def test_direction(self):
        for direction,field in [('forward','src'),('backward','dst')]:
            g=explore(self.store,'1009483043',direction=direction,hops=1,edges=5,nodes=3)
            self.assertLessEqual(len(g['edges']),5)
            self.assertTrue(all(e[field]=='1009483043' for e in g['edges']))
            self.assertLessEqual(len({e[k] for e in g['edges'] for k in ['src','dst']}),3)
        self.assertRaises(TimeoutError,explore,self.store,'1009483043',seconds=0)

    def test_replay(self):
        source=self.store.query('sender',tid=2146)[0]
        demo=Store(True)
        copy=demo.query('receiver',tid=2146)[0]
        self.assertAlmostEqual(source['risk_score'],explain(self.store.db,2146)['risk_score'],places=4)
        self.assertEqual(source['risk_score'],copy['risk_score'])
        self.assertIn('replay',copy['provenance'])
        self.assertEqual(copy['currency'],'INR')
        demo.entities([copy])
        self.assertFalse(self.store.query('sender',tid=-1))

