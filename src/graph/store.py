import json,time
from pathlib import Path
from threading import Timer
from src.data.common import connect

CFG=json.loads(Path('configs/graph_config.json').read_text())
ROOT='data/investigations'
def rows(db,sql,args=()):
    q=db.execute(sql,args)
    return [dict(zip([d[0] for d in q.description],r)) for r in q.fetchall()]

class Store:
    def __init__(self,demo=False):
        self.db=connect()
        self.demo=demo

    def query(self,side,accounts=None,start='1900-01-01',end='2100-01-01',limit=500,tid=None,deadline=None):
        if side not in ('sender','receiver'): raise ValueError(side)
        if tid is None and not accounts: return []
        where='transaction_id=?' if tid is not None else side+'_account in ('+','.join('?' for _ in accounts)+')'
        args=[tid] if tid is not None else list(accounts)
        attributes="""sim_amount_inr::double amount,'INR' currency,'INR' received,sim_channel channel,
            'localized benchmark replay' provenance""" if self.demo else """
            amount,payment_currency currency,received_currency received,payment_type channel,'benchmark' provenance"""
        sql=f"""select transaction_id id,sender_account src,receiver_account dst,
            epoch(event_at)::bigint ts,{attributes},risk_score,alert,tier,model_version
            from '{ROOT}/{side}.parquet' where {where} and event_at between ? and ?
            order by event_at,transaction_id limit ?"""
        remaining=CFG['seconds'] if deadline is None else deadline-time.monotonic()
        if remaining<=0: raise TimeoutError()
        timer=Timer(remaining,self.db.interrupt)
        timer.start()
        try:
            return rows(self.db,sql,args+[start,end,limit])
        finally:
            timer.cancel()

    def entities(self,edges):
        if not self.demo or not edges: return []
        ids=','.join(str(int(e['id'])) for e in edges)
        return rows(self.db,f"""select s.transaction_id id,s.device_id device,a.bank_id bank,
            'simulated sender links' provenance from 'data/demo/sessions.parquet' s
            join 'data/demo/accounts.parquet' a using(account_id) where transaction_id in ({ids})""")


    def alerts(self,start='1900-01-01',end='2100-01-01',limit=100):
        return rows(self.db,"""select transaction_id id,sender_account src,receiver_account dst,
            risk_score,model_version,epoch(event_at)::bigint ts,'benchmark' provenance
            from 'data/investigations/sender.parquet' where alert and event_at between ? and ?
            order by risk_score desc,transaction_id limit ?""",[start,end,min(limit,CFG['edges'])])
