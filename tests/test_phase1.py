import unittest
import zipfile
from pathlib import Path
from src.data.common import connect
from src.data.stage import digest, RAW, HEADER
from src.data.clean import VALIDATE, INDIA
from src.data.demo import LOCAL

class PhaseOne(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = connect()
        for group in ('raw','processed','demo'):
            for path in Path('data',group).glob('*.parquet'):
                name = 'benchmark' if path.stem=='transactions' and group=='processed' else path.stem
                cls.db.execute(f"create view {name} as from '{path.as_posix()}'")
        cls.db.execute("""create view events as from transactions union all by name from controls;
            create view r as from stage""")

    def empty(self,sql):
        self.assertIsNone(self.db.execute(f"select * from ({sql}) limit 1").fetchone(),sql)

    def test_schema(self):
        self.assertEqual(self.db.sql('from stage').columns,['transaction_id']+[x.lower() for x in HEADER])
        self.assertEqual([str(t) for t in self.db.sql('from benchmark').types],
                         ['BIGINT','TIMESTAMP','VARCHAR','VARCHAR','DOUBLE']+['VARCHAR']*5)
        for table in ('benchmark','transactions','accounts','sessions','devices','complaints','india_source'):
            self.assertFalse({'is_laundering','laundering_type'} & set(self.db.sql('from '+table).columns))

    def test_source(self):
        archive, = [p for folder in (Path('.'),RAW.parent) for p in folder.glob('*.zip')]
        with zipfile.ZipFile(archive) as z, z.open(RAW.name) as f, RAW.open('rb') as original:
            self.assertEqual(digest(f),digest(original))
        self.equal_sets("from india_source","select * exclude(is_laundering,laundering_type) from stage where "+INDIA)

    def equal_sets(self,left,right):
        for a,b in [(left,right),(right,left)]:
            self.empty(f"({a}) except all ({b})")

    def test_ids_and_parsing(self):
        self.empty("""select transaction_id from (select transaction_id,row_number() over() n from stage)
            where n<>transaction_id""")
        self.empty("""select transaction_id from stage s full join benchmark b using(transaction_id)
            where s.transaction_id is null or b.transaction_id is null or
            s.sender_account<>b.sender_account or s.receiver_account<>b.receiver_account or
            s.date||' '||s.time<>strftime(event_at,'%Y-%m-%d %H:%M:%S') or
            s.amount::double<>b.amount or s.payment_currency<>b.payment_currency or
            s.received_currency<>b.received_currency""")

    def test_rejections(self):
        query = VALIDATE.replace('from r',"""from (select * replace ('2023-02-29' as date,
            'XYZ' as received_currency,'NaN' as amount,NULL as sender_account) from stage limit 1)""")
        self.assertEqual(self.db.sql(query).fetchone()[-1],'timestamp|direction|amount|received_currency')

    def test_labels(self):
        for table in ('labels','evaluation_truth'):
            self.empty(f"""select transaction_id from stage s full join
                (select * from {table} where transaction_id>0) l using(transaction_id)
                where s.is_laundering is distinct from l.is_laundering::varchar
                or s.laundering_type is distinct from l.laundering_type""")
        self.equal_sets("select transaction_id from controls","select transaction_id from evaluation_truth where is_laundering=0 and origin='additional'")

    def test_localization(self):
        # Compare every derived row with a fresh projection, in bounded partitions.
        for i in range(0,10000000,1000000):
            clause = f" where transaction_id between {i+1} and {i+1000000}"
            self.equal_sets('from transactions'+clause,LOCAL+clause)

    def test_keys(self):
        for table,key in [('accounts','account_id'),('banks','bank_id'),('devices','device_id')]+[
                (t,'transaction_id') for t in ('events','labels','sessions','complaints','evaluation_truth','benchmark')]:
            self.empty(f"select {key} from {table} group by 1 having count(*)<>1 or {key} is null")
        self.empty("from accounts anti join banks using(bank_id)")
        for role in ('sender','receiver'):
            self.empty(f"""select transaction_id from events left join accounts on {role}_account=account_id
                where account_id is null or sim_opened_at>event_at""")
        self.empty("""select transaction_id from sessions s left join devices using(device_id)
            left join events e using(transaction_id) left join accounts a on s.account_id=a.account_id
            where sim_first_seen is null or sim_first_seen>sim_started_at or sim_started_at>event_at
            or sim_started_at<sim_opened_at or sender_account is distinct from s.account_id""")
        self.empty("""select transaction_id from complaints left join events using(transaction_id)
            where sender_account is distinct from account_id or sim_reported_at<=event_at""")
        self.empty("from events anti join evaluation_truth using(transaction_id)")
        self.empty("from evaluation_truth anti join events using(transaction_id)")
