from .common import connect, save

SEED = 2027
LOCAL = f"""select transaction_id,event_at,sender_account,receiver_account,
    amount source_amount,payment_currency source_payment_currency,received_currency source_received_currency,
    sender_bank_location source_sender_country,receiver_bank_location source_receiver_country,
    payment_type source_payment_type,round(amount * 10,2)::decimal(20,2) sim_amount_inr,
    'India' sim_country,'localized' simulation,
    case payment_type when 'Cash Deposit' then 'SIM cash deposit'
        when 'Cash Withdrawal' then 'SIM cash withdrawal'
        when 'Cheque' then 'SIM cheque'
        when 'Credit card' then 'SIM credit card'
        when 'Debit card' then 'SIM debit card'
        else case when amount*10>100000 then 'SIM NEFT'
            when hash(transaction_id,{SEED})%3=0 then 'SIM IMPS' else 'SIM UPI' end
        end sim_channel from benchmark"""

def generate(db):
    def table(name,sql):
        print(name, save(db,sql,'demo/'+name),flush=True)
        db.execute(f"create view {name} as from 'data/demo/{name}.parquet'")
    db.execute("create view benchmark as from 'data/processed/transactions.parquet'")
    table('transactions',LOCAL)
    table('controls',"""select -i transaction_id,
        timestamp '2023-07-31 09:00:00'+i*interval '2 seconds' event_at,
        'SIM-0' sender_account,'SIM-'||i receiver_account,
        (21000+500*(i%37))::decimal(20,2) sim_amount_inr,
        'India' sim_country,'additional' simulation,'SIM NEFT' sim_channel from range(1,121) r(i)""")
    db.execute("create view events as from transactions union all by name from controls")
    table('banks',"""select i bank_id,'SIM Bank '||i sim_name,true simulated from range(1,13) b(i)""")
    table('accounts',f"""with first_seen as (
        select id account_id,min(event_at) earliest from (
        select sender_account id,event_at from events union all select receiver_account,event_at from events)
        group by id)
        select account_id,true simulated,1+hash(account_id,{SEED},1)%12 bank_id,
        ['Mumbai','Delhi','Bengaluru','Chennai','Pune','Lucknow','Kolkata','Jaipur']
            [(1+hash(account_id,{SEED},2)%8)::int] sim_city,
        case when account_id='SIM-0' then 'business' when account_id like 'SIM-%' then 'salary'
        when hash(account_id,{SEED},3)%10=0 then 'business'
        when hash(account_id,{SEED},3)%10<4 then 'salary' else 'savings' end sim_profile,
        earliest-(30+hash(account_id,{SEED},4)%1800)::int*interval '1 day' sim_opened_at
        from first_seen""")
    table('sessions',f"""select transaction_id, sender_account account_id,
        case when hash(sender_account,{SEED},5)%20=0
        then 'shared-'||(hash(sender_account,{SEED},6)%8000)
        else sender_account||if(hash(transaction_id,{SEED},7)%20=0,'-secondary','-primary') end device_id,
        event_at-interval '30 seconds' sim_started_at,true simulated from events
        where sim_channel in ('SIM UPI','SIM IMPS','SIM NEFT')""")
    table('devices',f"""select device_id,min(sim_started_at) sim_first_seen,
        if(hash(device_id,{SEED},8)%5=0,'iOS','Android') sim_os,true simulated
        from sessions group by device_id""")
    table('complaints',f"""select transaction_id,sender_account account_id,
        event_at+interval '2 days' sim_reported_at,'payment query' sim_reason,true simulated
        from events where hash(transaction_id,{SEED},9)%1000=0""")
    # Only this final step accesses outcomes.
    table('evaluation_truth',"""select *, 'benchmark' origin from 'data/processed/labels.parquet'
        union all select transaction_id,0,'legitimate payroll','additional' from controls""")

if __name__ == '__main__':
    with connect() as db:
        generate(db)
