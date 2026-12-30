from .store import rows

def examples(db):
    specs=[
        [('01','02',9000),('02','03',3000),('02','04',3000),('02','05',3000),('03','06',3000)],
        [('11','12',12000),('12','13',4000),('12','14',4000),('12','15',4000),
         ('13','16',4000),('14','16',4000),('15','16',4000),('16','17',12000)],
        [('21','22',5000),('22','23',5000),('23','21',5000),('21','22',5000),('22','21',5000)],
        [('31','33',300),('32','33',650)]]
    for n,spec in enumerate(specs):
        yield [dict(id=-1000-100*n-i,src='D'+a,dst='D'+b,amount=v,ts=1690800000+i*30,
            currency='INR',received='INR',channel='SIM IMPS',provenance='synthetic fixture',
            risk_score=None,alert=None,tier=None,model_version=None,
            device='shared-1' if n==3 else 'phone-'+a,bank='SIM Bank '+a[-1])
            for i,(a,b,v) in enumerate(spec)]
    yield rows(db,"""select transaction_id id,sender_account src,receiver_account dst,
        sim_amount_inr::double amount,epoch(event_at)::bigint ts,'INR' currency,'INR' received,
        sim_channel channel,'simulated control' provenance,NULL risk_score,NULL alert,NULL tier,NULL model_version
        from 'data/demo/controls.parquet' order by ts""")

