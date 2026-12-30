from pathlib import Path
from src.models.batch_score import score,connect,save,time,resources,dump

def main():
    start=time.perf_counter()
    Path('data/investigations').mkdir(exist_ok=True)
    with connect() as db:
        n=score(db)
        print(n,flush=True)
        db.execute("""create view edges as select b.*,s.* exclude(transaction_id),d.sim_amount_inr,d.sim_channel
            from 'data/processed/transactions.parquet' b join 'data/investigations/scores.parquet' s using(transaction_id)
            join 'data/demo/transactions.parquet' d on b.transaction_id=d.transaction_id and b.event_at=d.event_at
            and b.sender_account=d.sender_account and b.receiver_account=d.receiver_account
            and b.payment_currency=d.source_payment_currency and b.received_currency=d.source_received_currency
            and b.amount=d.source_amount and b.payment_type=d.source_payment_type""")
        db.execute('set preserve_insertion_order=false')
        for side in ('sender','receiver'):
            assert save(db,f'select * from edges order by {side}_account,event_at,transaction_id','investigations/'+side)==n
        stats=db.sql("""select count(distinct transaction_id),countif(alert) from 'data/investigations/sender.parquet'""").fetchone()
        assert stats[0]==n==9504852
        dump(Path('reports/graph_build.json'),dict(edges=n,alerts=stats[1],**resources(start)))
if __name__=='__main__':
    main()
