import json,time
from functools import lru_cache
from contextlib import contextmanager
from fastapi import HTTPException
from src.graph.store import Store,rows
from src.models.predict import Engine
from src.models.batch_score import FEATURES
from ..core.config import ROOT,MODEL
from .state import review_map

def fixture(dataset):
    if dataset=='case5':
        source=fixture('case4')
        current=[dict(e,provenance='Additional synthetic payroll comparison') for e in source]
        prior=[dict(e,id=-1000000-i,ts=e['ts']-30*86400,
                    provenance='Additional synthetic payroll history') for i,e in enumerate(source)]
        return sorted(prior+current,key=lambda e:(e['ts'],e['id']))
    return json.loads((ROOT/(dataset+'.json')).read_text())['timeline']

def epoch(dt):
    return int((dt-dt.__class__(1970,1,1)).total_seconds())

class Ledger(Store):
    def __init__(self,dataset,channel=None):
        super().__init__(dataset=='replay')
        self.dataset=dataset
        self.channel=channel
        self.fixture=dataset.startswith('case')
        if self.fixture:
            self.events=fixture(dataset)
            json_path=(ROOT/(('case4' if dataset=='case5' else dataset)+'.json')).as_posix().replace("'","''")
            self.db.execute(f"""create table ledger as
                select e.id::bigint id,e.src::varchar src,e.dst::varchar dst,e.ts::bigint ts,
                    e.amount::double amount,e.currency::varchar currency,e.received::varchar received,
                    e.channel::varchar channel,null::double risk_score,null::boolean alert,
                    null::varchar tier,null::varchar model_version,e.provenance::varchar provenance,
                    'simulation'::varchar partition_name
                from (select unnest(timeline) e from read_json_auto('{json_path}'))""")
            if dataset=='case5':
                self.db.execute("""insert into ledger select -1000000-row_number() over(order by id desc)+1,
                    src,dst,ts-2592000,amount,currency,received,channel,risk_score,alert,tier,model_version,
                    'Additional synthetic payroll history',partition_name from ledger""")
                self.db.execute("update ledger set provenance='Additional synthetic payroll comparison' where id > -1000000")
        else:
            cols="""sim_amount_inr::double amount,'INR' currency,'INR' received,sim_channel channel,
                'localized benchmark replay' provenance""" if self.demo else """
                amount,payment_currency currency,received_currency received,payment_type channel,'benchmark' provenance"""
            self.db.execute(f"""create view ledger as select transaction_id id,sender_account src,receiver_account dst,
                epoch(event_at)::bigint ts,{cols},risk_score,alert,tier,model_version,
                case when event_at<'2023-05-20' then 'in-sample' when event_at<'2023-07-07' then 'validation'
                else 'held-out test' end partition_name from 'data/investigations/sender.parquet'""")

    def query(self,side,accounts,start,end,limit,deadline):
        if self.fixture:
            key='src' if side=='sender' else 'dst'
            events=[e for e in self.events if e[key] in accounts and epoch(start)<=e['ts']<=epoch(end)]
        else:
            events=super().query(side,accounts,start,end,limit,deadline=deadline)
            for e in events:
                e['partition_name']='in-sample' if e['ts']<1684540800 else 'validation' if e['ts']<1688688000 else 'held-out test'
        if self.channel:
            self.filtered_cap=getattr(self,'filtered_cap',False) or len(events)>=limit
            events=[e for e in events if e['channel']==self.channel]
        return events[:limit]

    def detail(self,tid):
        found=rows(self.db,'from ledger where id=?',[tid])
        if not found: raise HTTPException(404,'Transaction not found')
        if self.fixture: found[0].update(next(e for e in self.events if e['id']==tid))
        return found[0]

    def search(self,s,kind='alerts',account=None):
        cond=['ts between ? and ?']
        args=[epoch(s.start),epoch(s.end)]
        if kind in ('alerts','groups') or (kind=='sample' and s.alerts_only): cond.append('alert')
        if account:
            cond.append('(src=? or dst=?)')
            args.extend([account,account])
        if s.q and s.match=='transaction':
            cond.append('id::varchar=?')
            args.append(s.q)
        elif s.q and s.match=='account':
            cond.append('(src=? or dst=?)')
            args.extend([s.q,s.q])
        elif s.q:
            cond.append('(contains(src,?) or contains(dst,?) or contains(id::varchar,?))')
            args.extend([s.q]*3)
        for key in ('tier','channel','currency'):
            if getattr(s,key):
                cond.append(key+'=?')
                args.append(getattr(s,key))
        if s.bank:
            if not self.demo: raise HTTPException(422,'Simulated sender bank available only in replay')
            cond.append("src in (select account_id from 'data/demo/accounts.parquet' where bank_id=?)")
            args.append(s.bank)
        reviews=review_map(s.dataset)
        if s.review:
            cond.append(('not ' if s.review=='Pending Review' else '')+'list_contains(?,id::varchar)')
            args.append([k for k,v in reviews.items() if (v!='Pending Review' if s.review=='Pending Review' else v==s.review)])
        index=ROOT/f'{s.dataset}-{version(s.dataset)}.parquet'
        source=f"'{index.as_posix()}'" if kind in ('alerts','groups') and not self.fixture and index.exists() else 'ledger'
        sql=f'select * from {source} where '+' and '.join(cond)
        if kind=='sample':
            hit=rows(self.db,sql+' order by hash(id,?),id limit 1',args+[s.seed])
            return dict(dataset=s.dataset,item=hit[0] if hit else None)
        if kind=='groups':
            from ..services.review import grouped
            from .state import listing,session
            with session() as db:
                links={r['body']['ref']:r['owner'] for r in listing(db,'entities',dataset=s.dataset)
                       if r['body']['kind'] in ('transaction','alert')}
            clock=self.db.execute('select max(ts) from ledger where ts<=?',[epoch(s.end)]).fetchone()[0]
            return grouped(rows(self.db,sql,args),reviews,s,clock,links)
        order=('risk_score' if s.sort=='score' else 'ts')+(' asc' if s.ascending else ' desc')+',id'
        if kind=='accounts':
            sql=f"select unnest([src,dst]) account_id from ({sql})"
            sql=f"select account_id,count(*) events from ({sql}) group by account_id"
            if s.q and s.match!='transaction':
                sql+=' having account_id=?' if s.match=='account' else ' having contains(account_id,?)'
                args.append(s.q)
            order='account_id'
        if kind=='counterparties':
            sql=f"select if(src=?,dst,src) peer,count(*) events,max(ts) last_at from ({sql}) group by peer"
            args.insert(0,account)
            order='events desc,peer'
        items=rows(self.db,f"select *,count(*) over() total_rows from ({sql}) order by {order} limit ? offset ?",args+[s.limit,s.offset])
        total=items[0]['total_rows'] if items else self.db.execute(f'select count(*) from ({sql})',args).fetchone()[0]
        for r in items:
            r.pop('total_rows')
            if 'id' in r: r['review']=reviews.get(str(r['id']),'Pending Review')
        return dict(dataset=s.dataset,total=total,items=items,offset=s.offset,limit=s.limit)

@contextmanager
def ledger(dataset,channel=None):
    store=Ledger(dataset,channel)
    try: yield store
    finally: store.db.close()

@lru_cache(2)
def model(version):
    return Engine()

@lru_cache(128)
def explanation(dataset,tid,version):
    e=model(version)
    with ledger(dataset) as l:
        row=l.db.execute(f"select {','.join(e.cols)} from {FEATURES} where transaction_id=?",[tid]).fetchone()
        if not row: raise HTTPException(503,'Missing Phase 2 feature record')
        return e.predict(dict(zip(e.cols,row)))

def version(dataset):
    file=ROOT/(('case4' if dataset=='case5' else dataset)+'.json' if dataset.startswith('case') else 'sender.parquet')
    return file.stat().st_mtime_ns + (5 if dataset=='case5' else 0)

