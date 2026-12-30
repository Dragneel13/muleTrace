import unittest
from src.features.build import connection, joined, CONFIG
from src.features.spec import calculate, registry
from src.graph.temporal import INCIDENCE

W = CONFIG['windows_seconds']

def fixture(end=6):
    with connection() as db:
        db.execute(f"""create view source as select i transaction_id,
            timestamp '2022-10-07 12:00:00'+s*interval '1 second' event_at,
            a sender_account,b receiver_account,v amount,c payment_currency,c received_currency,
            'ACH' payment_type from (values
            (1,0,'A','B',10,'Euro'),(2,1,'B','A',20,'Euro'),
            (3,2,'A','B',500,'Yen'),(4,2,'A','C',30,'Euro'),
            (5,3600,'A','B',40,'Euro'),(6,3601,'A','B',999,'Euro')
            ) x(i,s,a,b,v,c) where i<={end};
            create view shard as {INCIDENCE};
            create table stats as {calculate(W)}""")
        rows = db.execute(joined(W,'stats')+' order by transaction_id')
        keys = [d[0] for d in rows.description]
        return [dict(zip(keys,row)) for row in rows.fetchall()]

class GraphFixture(unittest.TestCase):
    def test_strict_time(self):
        a,b,c,d,e,f = fixture()
        self.assertEqual((a['sender_events'],a['receiver_events']), (0,0))
        self.assertIsNone(a['sender_amount_mean'])
        self.assertIsNone(a['pair_last_seconds'])
        self.assertEqual(c['sender_events'],d['sender_events'])
        self.assertEqual(d['sender_events'],2)
        self.assertEqual((e['sender_events_3600s'],f['sender_events_3600s']),(4,4))
        self.assertEqual(e['pair_last_seconds'],3598)

    def test_direction_currency(self):
        a,b,c,d,e,f = fixture()
        self.assertEqual((b['pair_events'],b['reverse_events']),(0,1))
        self.assertEqual((e['pair_events'],e['reverse_events'],e['sender_out_degree'],e['sender_in_degree']),(2,1,2,1))
        self.assertEqual(e['receiver_in_degree'],1)
        self.assertIsNone(c['sender_amount_mean'])
        self.assertEqual((e['sender_out_volume'],e['sender_in_volume'],e['sender_amount_mean']),(40,20,20))

    def test_future_and_replay(self):
        self.assertEqual(fixture(5),fixture()[:5])
        self.assertEqual(fixture(),fixture())
        names = {r['name'] for r in registry(W)}
        self.assertEqual(names,set(fixture()[0])-{'event_at','transaction_id'})
        self.assertFalse(names & {'transaction_id','sender_account','receiver_account','is_laundering','laundering_type'})

class FullBenchmark(unittest.TestCase):
    def test_partitions_and_labels(self):
        from src.features.audit import verify
        with connection() as db:
            splits = verify(db)
        self.assertEqual([(x['rows'],x['positive']) for x in splits.values()],
                         [(6690227,6796),(1429816,1436),(1384809,1641)])
