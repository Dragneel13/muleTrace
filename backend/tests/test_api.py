import os,tempfile,unittest
from fastapi.testclient import TestClient
tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ['MULE_DB']=tmp.name+'/state.sqlite'
from backend.app.main import app

class Backend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=TestClient(app).__enter__()
    @classmethod
    def tearDownClass(cls):
        cls.c.__exit__(None,None,None)
    def call(self,path,payload=None,status=200,method=None):
        r=self.c.request(method or ('POST' if payload else 'GET'),'/api/v1/'+path,json=payload)
        self.assertEqual(r.status_code,status,r.text[:300])
        self.assertIn('x-request-id',r.headers)
        return r.json()

    def test_system(self):
        for p in ['health','readiness','system/info','datasets','dashboard','dashboard?dataset=case4','evaluation/comparison','evaluation/graph','evaluation/pr']:
            self.call(p)
        for p in ['alerts?limit=101','accounts?offset=-1','alerts?dataset=bad','alerts?bank=3']:
            self.assertIn('error',self.call(p,status=422))
        self.call('transactions/0',status=404)
        self.call('transactions/2146?dataset=case1',status=404)
        self.call('investigations/network',dict(account='X',edges=501),422)
        self.call('investigations/network',dict(account='X',hops=6),422)
        self.call('investigations/network',dict(account='X'),404)

    def test_transactions(self):
        a=self.call('alerts?limit=1&tier=high&sort=score')
        self.assertEqual(len(a['items']),1)
        self.assertNotEqual(a['items'],self.call('alerts?limit=1&tier=high&sort=score&offset=1')['items'])
        for suffix in ['','/risk','/counterparties','/transactions','/devices']:
            self.call('accounts/1009483043'+suffix)
        self.call('accounts?q=1009483043')
        e=self.call('alerts/2146')
        self.assertNotIn('is_laundering',str(e))
        self.assertEqual(self.call('transactions/2146?dataset=replay')['transaction']['currency'],'INR')
        self.assertIn('increasing',self.call('transactions/2146/explanation'))
        self.assertEqual(self.call('transactions/-1/explanation?dataset=case4')['status'],'unavailable')

    def test_graph(self):
        p=dict(dataset='case1',transaction=-1100,hops=1)
        a=self.call('investigations/network',p)
        b=self.call('investigations/expand',dict(dataset='case1',account='D12',previous=a['id']))
        self.assertEqual(len(b['timeline']),len({e['id'] for e in b['timeline']}))
        self.call('investigations/expand',dict(account='D12',previous=a['id'],dataset='case2'),404)
        t=self.call('traces',p|dict(hops=5,amount=13000))
        self.assertEqual(float(t['terminal_amount']),12000)
        self.assertEqual(float(t['unresolved']),1000)
        self.assertEqual(t,self.call('traces/'+t['id']))

    def test_case(self):
        k=self.call('cases',dict(dataset='case4',title='Control',kind='account',ref='SIM-0',reason='Review'))['id']
        self.call('cases/'+k,dict(status='Under Review',reason='Opened'),method='PATCH')
        self.call('cases/'+k+'/notes',dict(reason='Observed payroll pattern'))
        self.call('cases/'+k+'/decisions',dict(outcome='No Further Action',reason='Control'))
        c=self.call('cases/'+k+'/export')
        self.assertEqual(c['body']['status'],'Under Review')
        self.assertEqual(len(c['notes']),1)
        self.assertEqual(len(c['audit']),5)

    def test_replay(self):
        self.assertEqual(len(self.call('scenarios')['items']),5)
        for i in [3,4]:
            p='scenarios/'+str(i)
            self.assertFalse(self.call(p)['networks'][0]['candidate'])
            key=self.call(p+'/start',method='POST')
            r='replays/'+key['id']
            self.assertEqual(len(self.call(r,dict(action='step'))['timeline']),2)
            self.assertEqual(len(self.call(r,dict(action='reset'))['timeline']),1)

