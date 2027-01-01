import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from pydantic import ValidationError

tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ.setdefault('MULE_DB',tmp.name+'/tests.sqlite')
from backend.app.main import app
from backend.app.schemas.intelligence import Assumptions
from backend.app.services.review import compare_profile, project
from backend.app.services.copilot.evidence import merge
from backend.app.api.v1 import data


class ComparisonTests(unittest.TestCase):
    def events(self,peers='ABCBCD',sender='001'):
        return [dict(id=i,src=sender,dst=peer,ts=10+i+30*86400*(i//3),currency='INR',amount=50) for i,peer in enumerate(peers)]

    def compare(self,events,name='payroll',sender='001'):
        return compare_profile(sender,events,name,0,60*86400)

    def test_repeat_and_counterexample(self):
        good=self.compare(self.events())
        self.assertIn('2/3',good.metrics[1].observed)
        self.assertEqual(good.metrics[1].status,'matched')
        other=self.compare(self.events('ABCDEF'))
        self.assertEqual(other.metrics[1].status,'contradictory')
        self.assertNotEqual(good.metrics[1].observed,other.metrics[1].observed)
        self.assertNotEqual(good.metrics[1].explanation,other.metrics[1].explanation)
        self.assertTrue(any(m.status=='matched' for m in other.metrics))
        self.assertEqual(good,self.compare(self.events()+[dict(self.events()[0],id=8,ts=60*86400)]))
        self.assertEqual(good,self.compare([dict(e,scenario='different') for e in self.events('XYZYZW','Z9')],sender='Z9'))

    def test_sparse_and_device(self):
        for events in [[],self.events()[3:]]:
            result=self.compare(events)
            self.assertEqual(result.metrics[1].status,'unknown')
            self.assertEqual(result.metrics[4].status,'unknown')
            self.assertEqual(self.compare(events,'device').metrics[-1].status,'unknown')
        self.assertEqual(self.compare([], 'education').metrics[-1].status,'unknown')

    def test_collections_and_mixed(self):
        events=[dict(e,src=e['dst'],dst='001',amount=10+e['id']*30,ts=e['ts']+86400*(e['id']%3)) for e in self.events()]
        for name in ['merchant','donations']:
            m=self.compare(events,name)
            self.assertEqual(m.metrics[-1].status,'matched')
            self.assertEqual(m.metrics[2].status,'matched')
        m=self.compare([dict(e,amount=12) for e in events],'merchant')
        self.assertEqual(m.metrics[-1].status,'contradictory')
        self.assertEqual(m.metrics[3].status,'matched')
        self.assertEqual(self.compare(events,'education').metrics[-1].status,'contradictory')
        self.assertEqual(self.compare(self.events(),'business').metrics[1].status,'matched')


class ImpactTests(unittest.TestCase):
    base=dict(volume=10000,analysts=5,hours=8,minutes=10,cost=100)
    def point(self,model='A',matrix=((965,10),(5,20)),**inputs):
        return project(model,matrix,.5,Assumptions(**(self.base|inputs)))

    def test_challenge(self):
        p=self.point()
        self.assertEqual((p.alerts,p.false_alerts,p.misses,p.capacity,p.excess,p.full_cost,p.workload,p.limited_cost),
                         (300,100,50,240,60,30000,50,24000))
        self.assertEqual(p.precision,2/3)
        self.assertEqual(p.recall,.8)
        self.assertEqual(p.model_dump(exclude={'model'}),self.point('B').model_dump(exclude={'model'}))
        self.assertEqual(self.point(hours=.07,minutes=.1).capacity,210)

    def test_boundaries(self):
        p=self.point(analysts=0)
        self.assertEqual((p.excess,p.limited_cost),(300,0))
        p=self.point(volume=0)
        self.assertEqual((p.alerts,p.workload,p.full_cost,p.excess,p.recall),(0,0,0,0,.8))
        p=self.point(matrix=((1,0),(0,0)))
        self.assertIsNone(p.precision)
        self.assertIsNone(p.recall)
        self.assertIsNone(self.point(matrix=((0,0),(0,0))))
        for bad in [dict(minutes=0),dict(cost=-1),dict(analysts=.2),dict(volume=float('nan')),dict(hours=float('inf'))]:
            with self.assertRaises(ValidationError): self.point(**bad)


class IntelligenceAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=TestClient(app).__enter__()
    @classmethod
    def tearDownClass(cls):
        cls.c.__exit__(None,None,None)

    def call(self,path,status=200,**payload):
        r=self.c.request('POST' if payload else 'GET','/api/v1/'+path,json=payload or None)
        self.assertEqual(r.status_code,status,r.text[:300])
        return r.json()

    def test_frozen_points(self):
        path='evaluation/impact?volume=10000&hours=8&analysts=5&minutes=10&cost=100'
        d=self.call(path)
        self.assertTrue(d['comparable'])
        self.assertEqual([(p['model'],p['fp'],p['fn'],p['n']) for p in d['points']],
                         [('BGT',7,4,1384809),('CTGI',2,8,1384809)])
        for field in ['minutes=0','analysts=3.2','volume=nan','cost=-1','hours=inf','cutoff=.2']:
            self.call(path+'&'+field,422)
        with patch.object(data,'project',return_value=None):
            self.assertFalse(self.call(path)['comparable'])
        with patch.object(data,'project',side_effect=OSError()):
            self.call(path,503)

    def test_comparison_api(self):
        self.assertEqual(len(self.call('references')['items']),6)
        base='evidence?dataset=case4&kind=account&ref=SIM-0&profile='
        d=self.call(base+'payroll')
        self.assertEqual(d['comparison']['counts'],[0,120])
        self.assertEqual(d['comparison']['metrics'][1]['status'],'unknown')
        self.assertEqual(self.call(base+'device')['comparison']['metrics'][-1]['status'],'unknown')
        self.assertEqual(self.call('evidence?dataset=case3&kind=account&ref=D31&profile=device')['comparison']['metrics'][-1]['status'],'matched')
        self.call(base+'invalid',422)
        self.call(base+'payroll&start=bad',422)
        self.call(base+'payroll&end=1901-01-01',404)
        self.call('evidence?kind=trace&ref=wrong&dataset=case1',404)

    def test_as_of_and_conflicts(self):
        self.call('evidence?dataset=case1&kind=transaction&ref=-1100&end=1901-01-01',404)
        d=self.call('evidence?dataset=case1&kind=transaction&ref=-1100')
        self.assertTrue(all((i['observed_at'] or 0)<=d['as_of'] for i in d['items']))
        base=dict(dataset='case4',kind='account',ref='SIM-0',reason='check')
        key=self.call('cases',title='Mixed',profile='payroll',**base)['id']
        path='cases/'+key
        for decision in ['No Further Action','Escalated for Review']:
            self.call(path+'/decisions',outcome=decision,reason='independent assessment')
        record=self.call('evidence?dataset=case4&kind=case&ref='+key)
        self.assertEqual(len([x for x in record['items'] if x['basis']=='analyst']),2)
        self.assertEqual(self.call(path)['body']['status'],'Open')
        self.assertEqual(self.call('evidence?dataset=case4&kind=account&ref=SIM-0&profile=payroll&end=2023-07-31T09:00:02')['comparison']['counts'],[0,1])

    def test_trace_and_dedup(self):
        t=self.call('traces',transaction=-1100,dataset='case1',amount=13000,hops=5)
        d=self.call('evidence?kind=trace&dataset=case1&ref='+t['id'])
        self.assertEqual(set(i['category'] for i in d['items']),{'supporting','missing','verify'})
        self.assertTrue(any(i['basis']=='analyst' and '13,000' in i['fact'] for i in d['items']))
        self.assertTrue(any(i['basis']=='derived' and '1,000' in i['fact'] for i in d['items']))
        self.assertTrue(any('12,000' in i['fact'] for i in d['items']))
        self.assertTrue(any('Mixed funds' in i['fact'] for i in d['items']))
        graph=self.call('investigations/network',dataset='case1',transaction=-1100,hops=5)
        g=self.call('evidence?kind=investigation&dataset=case1&ref='+graph['id'])
        a=self.call('evidence?kind=transaction&dataset=case1&ref=-1100')
        def ids(record): return {i['id'] for i in record['items'] if i['basis']=='observation'}
        self.assertEqual(ids(a)&ids(g)&ids(d),ids(a))
        self.assertTrue(ids(a))
        combined=merge('case1','abc',[{'assertions':x} for x in [d,g,a,d]])
        self.assertEqual(len(combined.items),len({i['id'] for x in (a,g,d) for i in x['items']}))
        self.assertFalse(merge('case1','abc',[]).items)
        with patch('backend.app.services.copilot.evidence.version',return_value=1):
            self.assertTrue(all(i.stale for i in merge('case1','abc',[{'assertions':d}]).items))

    def test_snapshots_and_citations(self):
        base=dict(kind='account',ref='SIM-0',reason='check',profile='payroll')
        key=self.call('cases',dataset='case4',title='Payroll',**base)['id']
        path='cases/'+key
        before=self.call(path+'/export')['evidence'][0]
        self.call(path+'/entities',**base)
        self.call(path+'/entities',**(base|dict(profile='business')))
        current=self.call(path+'/export')
        self.assertEqual(current['body']['status'],'Open')
        self.assertEqual(len(current['evidence']),2)
        self.assertEqual(current['evidence'][1],before)
        self.call('evidence?kind=case&dataset=case1&ref='+key,404)
        d=self.call('evidence?kind=case&dataset=case4&ref='+key)
        self.assertTrue({'supporting','mitigating','missing','verify'}<={i['category'] for i in d['items']})
        a=self.call('copilot/summarize',context=dict(case=key,dataset='case4'))
        self.assertTrue(any(i['id'] in str(a['evidence']) for i in d['items']))
        self.assertTrue(any(r['kind']=='transaction' for r in a['evidence']))
        ref=a['evidence'][0]
        with patch('backend.app.repositories.ledger.version',return_value=1):
            self.call('copilot/evidence/'+ref['id']+'?dataset=case4&scope='+ref['scope'],409)

    def test_missing_shap(self):
        args='evidence?dataset=benchmark&kind=alert&ref=2146'
        with patch.object(data,'MODEL',Path('not-a-real-artifact.ubj')):
            d=self.call(args)
            self.assertTrue(any('TreeSHAP' in i['fact'] for i in d['items']))
            self.assertTrue(any(i['basis']=='observation' for i in d['items']))
            a=self.call('copilot/query',context=dict(transaction=2146,dataset='benchmark'),question='Why was this transaction flagged?')
            self.assertTrue(a['missing'])
        d=self.call(args)
        self.assertTrue(any(i['method']=='TreeSHAP' for i in d['items']))
