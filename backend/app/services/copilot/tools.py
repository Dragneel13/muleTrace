from time import monotonic
from datetime import datetime,timedelta
from fastapi import HTTPException
from ...schemas import Graph
from ...schemas.copilot import Scope
from ...repositories.state import get,session,tables,select
from ...repositories.ledger import ledger,epoch
from ...api.v1 import workflow,data
from ...services.graph import build
from src.graph.evidence import inspect
from .provider import LIMIT,TIMEOUT

def require(ok):
    if not ok: raise HTTPException(404,'Evidence not found within this scope')

class Tools:
    def __init__(self,scope:Scope):
        self.scope=scope
        self.deadline=monotonic()+TIMEOUT
        self.records={}
        self.ds=scope.dataset
        self.lo,self.hi=epoch(scope.start),epoch(scope.end)
        self.account,self.tid=scope.account,scope.transaction
        with session() as db:
            for name,key in [('investigations',scope.investigation),('traces',scope.trace),
                             ('cases',scope.case),('sessions',scope.replay)]:
                if key: self.records[name]=get(db,name,key,self.ds)['body']
        if scope.replay:
            state=workflow.replay_state(scope.replay)
            self.hi=min(self.hi,int(state['state']['clock']),scope.cutoff if scope.cutoff is not None else self.hi)
            scope.cutoff=self.hi
            self.records['investigations']=inspect([e for e in state['timeline'] if self.lo<=e['ts']<=self.hi])
        for name in ('investigations','traces'):
            if name in self.records:
                require(all(self.lo<=e['ts']<=self.hi for e in self.records[name]['timeline']))
        self.graph=self.records.get('investigations')
        if scope.focus:
            require(self.graph is not None)
            k,ref=scope.focus[:1],scope.focus[1:]
            if k=='a':
                require(any(n['id']==ref for n in self.graph['accounts']))
                self.account=ref
            elif k=='t':
                require(any(str(e['id'])==ref for e in self.graph['timeline']))
                self.tid=int(ref)
            elif k=='p': require(ref.isdigit() and int(ref)<len(self.graph['patterns']))
            elif k=='d': require(any(e.get('device')==ref for e in self.graph['timeline']))
            else: require(False)
        if self.graph is not None:
            if self.tid is not None: require(any(e['id']==self.tid for e in self.graph['timeline']))
            if self.account: require(any(a['id']==self.account for a in self.graph['accounts']))
        if self.tid is not None:
            with ledger(self.ds) as store: event=store.detail(self.tid)
            require(self.lo<=event['ts']<=self.hi)
            self.records['transaction']=event
        if self.account:
            if scope.replay: require(any(a['id']==self.account for a in self.graph['accounts']))
            else:
                with ledger(self.ds) as store:
                    require(store.db.execute('select 1 from ledger where (src=? or dst=?) and ts between ? and ? limit 1',
                        [self.account,self.account,self.lo,self.hi]).fetchone())

    def local_graph(self):
        if self.graph is not None: return self.graph
        if self.account:
            return build(Graph(dataset=self.ds,account=self.account,hops=1,start=self.scope.start,end=self.scope.end))
        if 'traces' in self.records: return self.records['traces']
        if self.tid is not None:
            return build(Graph(dataset=self.ds,transaction=self.tid,hops=1,start=self.scope.start,end=self.scope.end))
        return None

    def case(self):
        if not self.scope.case: return None
        with session() as db:
            def records(name):
                t=tables[name]
                query=select(t).where(t.c.owner==self.scope.case,t.c.dataset==self.ds).order_by(t.c.created.desc()).limit(LIMIT)
                return [r.body for r in db.execute(query)]
            snapshots=records('evidence')
            entities=records('entities')
            require(len(entities)==len(snapshots))
            for entity,item in zip(entities,snapshots):
                if entity['kind'] in ('trace','investigation'):
                    require(get(db,entity['kind']+'s',entity['ref'],self.ds)['body']==item['snapshot'])
                s=item['snapshot']
                events=s.get('timeline',s.get('incoming',[])+s.get('outgoing',[]))
                if 'transaction' in s: events=[s['transaction']]
                require(all(self.lo<=e['ts']<=self.hi for e in events))
            return self.records['cases'],entities,snapshots

    def read(self,name):
        if monotonic()>self.deadline: raise TimeoutError()
        registry={'transaction':lambda:self.records.get('transaction'),
            'explanation':lambda:data.explain(self.tid,self.ds),
            'account':self.local_graph,'risk':self.local_graph,'network':self.local_graph,
            'patterns':self.local_graph,'trace':lambda:self.records.get('traces'),
            'case':self.case,'evaluation':lambda:data.evaluation('comparison')['result'],
            'provenance':lambda:data.catalogue(self.ds)}
        if name not in registry: raise HTTPException(403,'Read tool unavailable')
        value=registry[name]()
        if monotonic()>self.deadline: raise TimeoutError()
        return value

