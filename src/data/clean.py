from .common import connect, save

CURRENCIES = tuple("UK pounds|Euro|US dollar|Indian rupee|Dirham|Swiss franc|Mexican Peso|Pakistani rupee|Albanian lek|Moroccan dirham|Naira|Yen|Turkish lira".split('|'))
INDIA = "(sender_bank_location='India' or receiver_bank_location='India')"
PARSE = f"""select *, try_strptime(date||' '||time,'%Y-%m-%d %H:%M:%S') event_at,
    try_cast(amount as double) value_amount from r"""
CHECKS = {
    'timestamp': "event_at is not null and strftime(event_at,'%Y-%m-%d %H:%M:%S')=date||' '||time",
    'direction': "regexp_full_match(sender_account,'[0-9]+') and regexp_full_match(receiver_account,'[0-9]+')",
    'amount': "isfinite(value_amount) and value_amount>0",
    'payment_currency': f"payment_currency in {CURRENCIES}",
    'received_currency': f"received_currency in {CURRENCIES}",
    'location': "trim(sender_bank_location)<>'' and trim(receiver_bank_location)<>''",
    'payment_type': "trim(payment_type)<>''",
    'label': "is_laundering in ('0','1') and trim(laundering_type)<>''"
}
REASONS = ','.join(f"if(({expr}) is true,NULL,'{name}')" for name,expr in CHECKS.items())
VALIDATE = f"select *, concat_ws('|',{REASONS}) as reasons from ({PARSE})"

def clean():
    with connect() as db:
        db.execute("create view r as from 'data/raw/stage.parquet'")
        n = save(db, "select * from ("+VALIDATE+") where reasons<>''","processed/rejected")
        db.execute("""create view valid as select * from r anti join
            'data/processed/rejected.parquet' using(transaction_id)""")
        print("rejected", n)
        print(save(db,
            """select transaction_id,event_at,sender_account,receiver_account,
            value_amount as amount,payment_currency,received_currency,sender_bank_location,
            receiver_bank_location,payment_type from (""" + PARSE.replace("from r","from valid") + ")",
            "processed/transactions"))
        save(db,"select transaction_id,is_laundering::tinyint is_laundering,laundering_type from valid","processed/labels")
        save(db,"select * exclude(is_laundering,laundering_type) from valid where "+INDIA,"processed/india_source")

if __name__ == '__main__':
    clean()
