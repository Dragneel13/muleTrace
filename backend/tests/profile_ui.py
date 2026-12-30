import os,json,time,sys
os.environ['MULE_DB']='data/ui-profile.sqlite'
from backend.app.api.v1.data import dashboard,alerts,Window,Search,version,ROOT
from backend.app.db.models import migrate
from backend.app.repositories.ledger import ledger
from pathlib import Path

def normalize(v):
    if isinstance(v,list): return sorted([normalize(x) for x in v],key=str)
    if isinstance(v,dict): return {k:normalize(x) for k,x in v.items()}
    return round(v,2) if isinstance(v,float) else v

if __name__=='__main__':
    migrate()
    phase=sys.argv[1]
    if phase not in ('before','after'): raise ValueError('before or after')
    if phase=='before':
        # Force original scan logic even when materializations already exist.
        from unittest.mock import patch
        exists=Path.exists
        patch.object(Path,'exists',lambda p: False if p.parent==ROOT and p.name.startswith(('benchmark-','replay-')) else exists(p)).start()
    result={}
    for ds in ['benchmark','replay']:
        for name,call in [('dashboard',lambda:dashboard(Window(dataset=ds))),('alerts',lambda:alerts(Search(dataset=ds,limit=1,ascending=True)))]:
            key=ds+'_'+name
            times=[]
            for i in range(2):
                t=time.perf_counter()
                data=call()
                times.append(round((time.perf_counter()-t)*1000,2))
            result[key]=times
            print(key,times,flush=True)
            file=ROOT/(key+'-original.json')
            if phase=='before': file.write_text(json.dumps(data))
            else: assert normalize(data)==normalize(json.loads(file.read_text()))
        if phase=='before':
            with ledger(ds) as l:
                l.db.execute(f"copy (from ledger where alert) to '{ROOT}/{ds}-{version(ds)}.parquet' (format parquet)")
            data=json.loads((ROOT/(ds+'_dashboard-original.json')).read_text())
            for k in ['dataset','cases','saved_candidate_occurrences']: data.pop(k,None)
            (ROOT/f'{ds}-{version(ds)}.json').write_text(json.dumps(data))
    Path(f'reports/ui-{phase}.json').write_text(json.dumps(result))
