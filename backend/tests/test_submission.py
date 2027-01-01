import unittest
from backend.app.repositories.ledger import fixture, Ledger
from backend.app.services.case_report import render_case
from backend.app.services.review import project
from backend.app.schemas.intelligence import Assumptions


class SubmissionTests(unittest.TestCase):
    def test_payroll_history_is_separate_and_consistent(self):
        original = fixture('case4')
        events = fixture('case5')
        self.assertEqual(len(events), 2 * len(original))
        self.assertEqual(len({e['id'] for e in events}), len(events))
        self.assertTrue(all('synthetic' in e['provenance'].lower() for e in events))
        self.assertEqual({e['id'] for e in fixture('case4')}, {e['id'] for e in original})
        store = Ledger('case5')
        try:
            rows = store.db.execute('select id,src,dst,ts from ledger').fetchall()
            self.assertEqual(set(rows), {(e['id'],e['src'],e['dst'],e['ts']) for e in events})
        finally:
            store.db.close()

    def test_saved_report_uses_snapshot(self):
        case = dict(id='case-test',dataset='case1',created='2026-01-01',
            body=dict(title='Saved trace',status='Open',priority='Medium'),
            evidence=[dict(body=dict(snapshot=dict(reported='13000',attributable='12000',
                unresolved='1000',observed_volume='48000',currency='INR',terminals=[]),
                assertions=dict(items=[])))],notes=[],decisions=[])
        pdf = render_case(case)
        self.assertTrue(pdf.startswith(b'%PDF'))
        self.assertGreater(len(pdf), 1000)

    def test_projection_independent_fixture(self):
        inputs=Assumptions(volume=10000,analysts=5,hours=8,minutes=10,cost=100)
        result=project('fixture',[[965,10],[5,20]],.5,inputs)
        self.assertEqual((result.alerts,result.false_alerts,result.misses,result.capacity,
            result.workload,result.excess,result.full_cost,result.limited_cost),
            (300,100,50,240,50,60,30000,24000))
