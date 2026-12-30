"""One row per endpoint per edge. No projected adjacency matrix."""
PROJECTION = """transaction_id,event_at,sender_account,receiver_account,amount,
                payment_currency,received_currency,payment_type"""
INCIDENCE = """
select transaction_id,epoch(event_at)::bigint t,amount,payment_currency cur,
       payment_type channel,side,
       if(side=1,sender_account,receiver_account) node,
       if(side=1,receiver_account,sender_account) peer
from source cross join (values (1),(0)) roles(side)
"""

def history(keys, seconds=None):
    start = 'unbounded' if seconds is None else str(int(seconds))
    return f"(partition by {keys} order by t range between {start} preceding and 1 preceding)"

# Mark one representative per direction. It becomes visible only AFTER its whole second.
PAIR = f"""select *,
    row_number() over(partition by node,peer,side order by t,transaction_id)=1 first_edge,
    count(*) filter(side=1) over p forward_n,
    count(*) filter(side=0) over p reverse_n,
    max(t) filter(side=1) over p last_forward,
    max(t) filter(side=0) over p last_reverse
from shard window p as {history('node,peer')}"""

