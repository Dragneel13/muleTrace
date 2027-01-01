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


    def test_phase1_reconcile(self):
        from datetime import datetime
        data=self.call('transactions?dataset=case1')
        ts=data['items'][-1]['ts']
        edge=datetime.utcfromtimestamp(ts).isoformat()
        for date in [edge,'1901-01-01']:
            args='?dataset=case1&start='+date+'&end='+date
            d=self.call('dashboard'+args)
            raw=self.call('transactions'+args+'&limit=1')
            self.assertEqual(raw['total'],int(date==edge))
            self.assertEqual(raw['total'],d['overview']['transactions'])
            self.assertEqual(self.call('accounts'+args)['total'],2*raw['total'])
            self.assertEqual(self.call('cases'+args)['total'],sum(d['cases'].values()))
        args='?dataset=benchmark&q=2146&match=transaction'
        self.assertEqual(self.call('alerts'+args)['total'],1)
        self.assertEqual(self.call('alerts'+args+'&review=Pending%20Review')['total'],1)
        self.assertEqual(self.call('queue'+args)['alerts'],1)
        self.call('context?dataset=case2&tx=-1100',status=404)
        self.call('context?dataset=case1&revision=old',status=409)
        self.call('context?dataset=case1&tx=-1100&account=D11')
        self.call('accounts/D11?dataset=case1&end=1901-01-01',status=404)

    def test_phase1_sample(self):
        self.call('scenarios/99',status=404)
        s='sample?dataset=case1&seed=4294967295'
        self.assertEqual(self.call(s),self.call(s))
        self.assertIsNone(self.call(s+'&q=missing')['item'])
        self.assertEqual(self.call(s+'&q=-1100&match=transaction')['item']['id'],-1100)
        self.assertIsNone(self.call(s+'&alerts_only=true')['item'])

    def test_phase1_attachment(self):
        trace=self.call('traces',dict(transaction=-1100,dataset='case1',amount=13000,hops=5))
        link=dict(kind='trace',ref=trace['id'],reason='reconciliation')
        case=self.call('cases',dict(dataset='case1',title='Phase one',**link))
        path='cases/'+case['id']
        self.call(path+'/entities',link)
        self.call('context?dataset=case2&case='+case['id'],status=404)
        saved=self.call(path+'/export')['evidence']
        self.assertEqual(len(saved),1)
        snap=saved[0]['body']['snapshot']
        self.assertEqual(snap['request']['transaction'],-1100)
        self.assertEqual(snap['dataset'],'case1')
        self.assertIn('FIFO',snap['convention'])
        self.assertTrue(snap['limitations'])
        self.assertEqual([float(snap[k]) for k in ('reported','attributable','unresolved','observed_volume','terminal_amount')],[13000,12000,1000,48000,12000])

    def test_phase1_grouping(self):
        from backend.app.services.review import grouped
        from backend.app.api.v1.data import Queue
        a=dict(id=1,alert_id='1a',src='001',dst='hub',amount=10,currency='USD',channel='wire',tier='high',ts=1)
        events=[a,a,dict(a,alert_id='1b'),dict(a,id=2,alert_id='2',currency='INR'),dict(a,id=3,alert_id='3',src='002')]
        first,second=[grouped(events,{'1a':'Closed'},Queue(limit=1,offset=i),99,{}) for i in range(2)]
        self.assertEqual((first['total'],first['alerts'],first['transactions']),(2,4,3))
        g=first['items'][0]
        self.assertNotEqual(g['id'],second['items'][0]['id'])
        self.assertEqual((g['transactions'],g['pending'],len(g['members'])),(2,2,3))
        self.assertEqual(g['gross'],{'USD':10,'INR':10})
        self.assertIsNone(g['exposure'])
        self.assertIsNone(grouped([dict(a,ts=None)],{},Queue(),99,{})['items'][0]['age'])
        self.assertEqual(grouped(events,{},Queue(),99,dict.fromkeys(['1','2','3'],'case'))['total'],1)

    def test_phase1_history(self):
        import duckdb
        from backend.app.services.review import compare
        with duckdb.connect() as db:
            db.execute("""create table ledger as select * from (values
            (1,0,'A','A',9,'USD',true),(2,86400,'B','A',5,'INR',false),
            (3,604800,'A','C',8,'USD',false),(4,1209599,'B','A',1,'INR',true))
            t(id,ts,src,dst,amount,currency,alert)""")
            a,b=compare(db,'A',0,1209599)
            self.assertEqual((a['end'],b['start'],b['first']),(604800,)*3)
            self.assertEqual((a['count'],a['peers'],a['rate'],a['outgoing']),(2,1,1,{}))
            self.assertEqual((b['alerts'],b['outgoing']),([4],{'USD':8}))
            self.assertEqual(compare(db,'A',0,0)[0]['rate'],None)

    def test_phase1_support(self):
        from src.graph.evidence import inspect
        from backend.app.repositories.ledger import fixture
        base=fixture('case1')[0]
        events=[dict(base,id=i,src='A',dst=str(i),ts=i,alert=True,risk_score=99) for i in range(5)]
        one=inspect(events)['networks'][0]
        many=inspect(events+[dict(base,id=8,src='1',dst='A',ts=9,alert=True,risk_score=99)])['networks'][0]
        self.assertGreater(many['review_points'],one['review_points'])
        self.assertEqual(sum(bool(c['points']) for c in one['contributions']),1)
        ids=[i for c in many['contributions'] for i in c['events']]
        self.assertEqual(len(ids),len(set(ids)))
