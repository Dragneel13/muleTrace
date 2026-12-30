"""Loopback-only end-to-end check with a separate persistent database."""
import os,json,time,socket,threading
from contextlib import contextmanager
from pathlib import Path
import httpx,uvicorn
os.environ['MULE_DB']=f'data/http-check-{time.time_ns()}.sqlite'
from backend.app.main import app
from src.models.train import resources

@contextmanager
def serve():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,access_log=False,
            proxy_headers=False,log_level='warning'))
        thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started: break
                time.sleep(.05)
            assert server.started
            with httpx.Client(base_url=f'http://127.0.0.1:{port}/api/v1/',timeout=40,trust_env=False) as c:
                yield c
        finally:
            server.should_exit=True
            thread.join(10)
            assert not thread.is_alive()

def main():
    start=time.perf_counter()
    out=[]
    folder=Path(os.environ['MULE_DB']).with_suffix('')
    folder.mkdir(exist_ok=True)
    def call(path,body=None,method=None):
        t=time.perf_counter()
        verb=method or ('POST' if body else 'GET')
        r=c.request(verb,path,json=body)
        ms=round((time.perf_counter()-t)*1000,2)
        print(verb,path,r.status_code,ms,flush=True)
        assert r.status_code==200,r.text[:500]
        v=r.json()
        name=f'{len(out):02}.json'
        (folder/name).write_bytes(r.content)
        out.append(dict(method=verb,path=path,status=r.status_code,ms=ms,bytes=len(r.content),
            response_file=str(folder/name),request_id=r.headers['x-request-id']))
        return v
    with serve() as c:
        call('readiness')
        dashboard=call('dashboard')
        alert=call('alerts?limit=1&ascending=true')['items'][0]
        tid=str(alert['id'])
        call('alerts/'+tid)
        call('accounts/'+alert['src'])
        graph=call('investigations/network',dict(transaction=int(tid),hops=1,edges=50))
        expanded=call('investigations/expand',dict(account=alert['dst'],previous=graph['id'],edges=100))
        call('investigations/patterns',dict(account=alert['dst'],edges=100))
        trail=call('traces',dict(transaction=int(tid),hops=3))
        explanation=call('transactions/'+tid+'/explanation')
        reason='Local HTTP verification'
        case=call('cases',dict(kind='alert',ref=tid,reason=reason,title='Loopback review'))
        key='cases/'+case['id']
        for kind,item in [('investigation',expanded),('trace',trail)]:
            call(key+'/entities',dict(kind=kind,ref=item['id'],reason=reason))
        call(key+'/notes',dict(reason=reason))
        call(key,dict(status='Under Review',reason=reason),'PATCH')
        review=dict(outcome='Needs Investigation',reason=reason)
        call('alerts/'+tid+'/reviews',review)
        call(key+'/decisions',review)
        demo=call('investigations/patterns',dict(dataset='case1',transaction=-1100,hops=5))
        positive=call('traces',dict(dataset='case1',transaction=-1100,hops=5,amount=13000))
        assert {'split','merge'}<={p['type'] for p in demo['patterns']}
        assert float(positive['terminal_amount'])==12000 and float(positive['unresolved'])==1000
        controls=[]
        for i in [3,4]:
            session=call(f'scenarios/{i}/start',method='POST')
            result=call('replays/'+session['id'],dict(action='seek',index=120))
            controls.append(dict(dataset=result['dataset'],events=len(result['timeline']),candidate=result['networks'][0]['candidate']))
            assert not controls[-1]['candidate']
    from backend.app.db.models import engine
    engine.dispose()
    with serve() as c:
        saved=call(key+'/export')
        assert len(saved['evidence'])==3 and saved['decisions'][0]['body']==review
        assert saved['body']['status']=='Under Review'
        assert call('alerts/'+tid)['review']==review['outcome']
    summary=dict(demo_patterns=[p['type'] for p in demo['patterns']],demo_terminal=positive['terminal_amount'],
        overview=dashboard['overview'],alert=alert,expanded_edges=len(expanded['timeline']),
        patterns=len(expanded['patterns']),trace={k:trail[k] for k in ('reported','currency','terminal_amount','unresolved','limited')},
        explanation_score=explanation['risk_score'],case_id=case['id'],status=saved['body']['status'],controls=controls)
    report=dict(requests=out,summary=summary,**resources(start))
    Path('reports/release_live.json').write_text(json.dumps(report,indent=2))
    lines=['# Loopback verification','','Two Uvicorn lifecycles with the SQLAlchemy pool disposed between them. Synthetic data only.',
        '', 'Method | Path | Status | ms | Bytes | Local response','--- | --- | --- | --- | --- | ---']
    for r in out: lines.append(' | '.join(str(r[k]) for k in ('method','path','status','ms','bytes','response_file')))
    lines+=['',f"Elapsed {report['seconds']:.2f} seconds. Combined server and client peak {report['peak_bytes']/2**20:.1f} MiB.",
        '', '~~~json',json.dumps(summary,indent=2),'~~~']
    Path('reports/release_live.md').write_text('\n'.join(lines))
if __name__=='__main__': main()
