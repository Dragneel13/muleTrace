"""Offline release check against immutable full-ledger and feature files."""
from pathlib import Path
import hashlib
import json

import duckdb

from verify_bundle import verify


def check():
    bundle = Path('.cloud-data')
    if verify(bundle):
        raise ValueError('Cloud bundle checksum mismatch')
    manifest = json.loads((bundle / 'subset.json').read_text())
    hashes = json.loads(Path('reports/release_hashes.json').read_text())
    for name, expected in hashes.items():
        with Path(name).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
                raise ValueError(f'Frozen file drift in {name}')
    with duckdb.connect() as db:
        db.execute("set threads=2; set memory_limit='768MB'")
        db.execute("""
            create view subset as from '.cloud-data/data/investigations/sender.parquet';
            create view full_ledger as from 'data/investigations/sender.parquet';
            create view features as from '.cloud-data/data/features/benchmark/period=*/*.parquet';
        """)
        rows, unique, alerts = db.execute('select count(*),count(distinct transaction_id),countif(alert) from subset').fetchone()
        if rows != unique or rows != manifest['rows'] or alerts != manifest['alerts']:
            raise ValueError('Cloud totals or uniqueness mismatch')
        # EXCEPT ALL includes nulls and multiplicity. Compare all columns both ways.
        def compare(left, right):
            for a, b in ((left, right), (right, left)):
                if db.execute(f'({a}) except all ({b}) limit 1').fetchone():
                    raise ValueError(f'Lineage mismatch between {left} and {right}')
        compare('from subset', "from '.cloud-data/data/investigations/receiver.parquet'")
        compare('from subset', 'from full_ledger semi join subset using(transaction_id)')
        compare("from '.cloud-data/data/investigations/scores.parquet'",
                'select transaction_id,raw_score,risk_score,alert,tier,model_version from subset')
        compare('select transaction_id,event_at from subset','select transaction_id,event_at from features')
        compare('from features', "from 'data/features/benchmark/period=*/*.parquet' semi join subset using(transaction_id)")
        for i in range(5):
            scenario = Path(f'data/investigations/case{i}.json')
            if scenario.read_bytes() != (bundle / scenario).read_bytes():
                raise ValueError(f'Scenario drift in {scenario}')
        print(f'{rows} transactions, {alerts} alerts, all score and feature rows aligned, 5 scenarios and {len(hashes)} hashes verified')


if __name__ == '__main__':
    check()
