import csv
import hashlib
import shutil
import zipfile
from pathlib import Path
from .common import connect, save

HEADER = "Time Date Sender_account Receiver_account Amount Payment_currency Received_currency Sender_bank_location Receiver_bank_location Payment_type Is_laundering Laundering_type".split()
RAW = Path("data/raw/SAML-D.csv")

def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()

def stage():
    archive, = [p for folder in (Path('.'), RAW.parent) for p in folder.glob('*.zip')]
    with zipfile.ZipFile(archive) as z:
        if not RAW.exists():
            with z.open(RAW.name) as src, RAW.open('xb') as dst:
                shutil.copyfileobj(src, dst, 1024**2)
        with z.open(RAW.name) as src, RAW.open('rb') as dst:
            checksum = digest(src)
            if checksum != digest(dst):
                raise ValueError("CSV differs from archive")
    with RAW.open() as f:
        if next(csv.reader(f)) != HEADER:
            raise ValueError("Unexpected SAML-D schema")
    with connect() as db:
        db.execute("set threads=1")
        columns = ','.join(f'"{c}" as "{c.lower()}"' for c in HEADER)
        print(save(db, f"""select row_number() over () transaction_id,{columns}
            from read_csv('{RAW.as_posix()}',header=true,all_varchar=true,parallel=false)""","raw/stage"))
    Path("data/raw/hash.txt").write_text(checksum)

if __name__ == '__main__':
    stage()
