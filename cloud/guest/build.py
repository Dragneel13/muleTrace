"""Build an isolated guest release from the approved sanitized Phase 9B snapshot."""
from pathlib import Path
import shutil
import sys
import subprocess

base = Path(__file__).resolve().parent
root = base.parents[1]
source = root/'.cloud-state/phase9b'
dest = root/'.cloud-state'/('guest-'+sys.argv[1])
if dest.exists():
    raise FileExistsError('Preserve the previous guest package before rebuilding')
subprocess.run([sys.executable,root/'cloud/verify_bundle.py','--root',source/'api/.cloud-data'],check=True)
shutil.copytree(source,dest)
# Only application modules. Keep sanitized artifacts, proxy and credentials policy.
for folder, target, files in [
    ('backend/app','api/backend/app',['repositories/state.py','repositories/ledger.py',
        'services/copilot/answer.py','services/copilot/evidence.py','api/v1/copilot.py','schemas/intelligence.py',
        'services/case_report.py','repositories/ledger.py','api/v1/data.py','api/v1/workflow.py','schemas/__init__.py','services/review.py']),
    ('configs','api/configs',['references.json']),
    ('src/graph','api/src/graph',['evidence.py']),
    ('frontend','ui',['index.html']),
    ('frontend/src','ui/src',['main.tsx','components/shared.tsx','pages/Monitor.tsx',
        'pages/Explore.tsx','features/Canvas.tsx','features/Controls.tsx','pages/Cases.tsx',
        'styles/app.css','components/Guide.tsx','components/Journeys.tsx','api/client.ts','components/Activity.tsx','components/CopilotPanel.tsx','pages/Validate.tsx','pages/Trails.tsx','components/Intelligence.tsx'])]:
    for name in files:
        shutil.copyfile(root/folder/name,dest/target/name)
req=dest/'api/cloud/requirements.txt'
with req.open('a',encoding='utf8') as f:
    f.write('\nreportlab==4.4.4\n')
docker=dest/'api/Dockerfile'
docker.write_bytes(docker.read_bytes().replace(b'RUN groupadd --system',
    b'RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*\n\nRUN groupadd --system')
    .replace(b'COPY cloud/serve.py /app/cloud/serve.py',
             b'COPY cloud/serve.py /app/cloud/serve.py\nCOPY cloud/predeploy_backup.py /app/cloud/predeploy_backup.py'))
for name in ('serve.py', 'predeploy_backup.py'):
    shutil.copyfile(root/'cloud'/name, dest/'api/cloud'/name)
ignore=dest/'api/.dockerignore'
ignore.write_bytes(ignore.read_bytes().replace(b'!cloud/serve.py',
    b'!cloud/serve.py\n!cloud/predeploy_backup.py'))
app = dest/'api/backend/app'
shutil.copyfile(base/'auth.py',app/'api/v1/auth.py')
shutil.copyfile(base/'guest.py',app/'guest.py')


def edit(path,*pairs):
    s=path.read_text(encoding='utf8')
    for a,b in pairs:
        if a not in s:
            raise ValueError((path,a))
        s=s.replace(a,b,1)
    path.write_text(s,encoding='utf8')


edit(app/'core/config.py',
     ("COOKIE_NAME = os.getenv('MULE_COOKIE_NAME', 'mule_session')","COOKIE_NAME = '__Host-mule_guest'"),
     ("SESSION_TTL_SECONDS = max(300, min(86400, int(os.getenv('MULE_SESSION_TTL_SECONDS', '28800'))))",
      "SESSION_TTL_SECONDS = 7200"))
edit(app/'core/security.py',("analyst_id = 'analyst-' + secrets.token_hex(8)","analyst_id = 'guest-' + secrets.token_hex(16)"))
security = app/'core/security.py'
text = security.read_text(encoding='utf8')
text = text[:text.index('    if ACCESS_CODE or')] + text[text.index('    if not COOKIE_SECURE'):]
security.write_text(text,encoding='utf8')
edit(app/'db/models.py',("        cursor.close()", """        cursor.execute('PRAGMA max_page_count=49152')
        cursor.execute('PRAGMA journal_size_limit=8388608')
        cursor.close()"""))
edit(app/'repositories/state.py',('        yield db','''        yield db
        if write:
            from ..guest import check_write
            check_write(db, get_actor())'''))
edit(app/'main.py',
    ("('POST', '/api/v1/auth/login')","('POST', '/api/v1/auth/guest')"),
    ("    migrate()\n    yield", """    migrate()
    from .guest import purge
    def clean():
        with session(True) as db:
            purge(db)
    async def housekeeping():
        while True:
            await asyncio.sleep(600)
            try:
                await asyncio.to_thread(clean)
            except SQLAlchemyError:
                logging.error('Guest cleanup deferred')
    clean()
    worker = asyncio.create_task(housekeeping())
    try:
        yield
    finally:
        worker.cancel()
        await asyncio.gather(worker,return_exceptions=True)"""),
    ("                    elif method in MUTATING_METHODS", """                    elif auth_record['role']!='guest' or path.startswith(('/api/v1/admin','/api/v1/system','/api/v1/settings','/api/v1/secrets')):
                        response = error(request,403,'Guest access denied')
                    elif method in MUTATING_METHODS"""),
    ("                        if not allowed:\n                            response = error(request, 429, 'Rate limit exceeded'", """                        if allowed and method in MUTATING_METHODS and path!='/api/v1/auth/logout':
                            allowed, retry_after = rate_limiter.check('all-guest-writes', 180, 60)
                        if not allowed:
                            response = error(request, 429, 'Rate limit exceeded'"""))
# The session endpoint requires a valid cookie before loading any workspace.
ui=dest/'ui/src/main.tsx'
s=ui.read_text(encoding='utf8')
s=s[:s.index('function SignInGate')]+s[s.index('function Shell'):]
s=s[:s.index('function App()')]+(base/'App.tsx').read_text(encoding='utf8')+'\n'+s[s.index('createRoot('):]
ui.write_text(s,encoding='utf8')
credit=next(line for line in (source/'ui/src/main.tsx').read_text(encoding='utf8').splitlines()
            if 'SAML-D.txt' in line and line.rstrip().endswith('&middot;'))
edit(ui,('<div className="origin">','<div className="origin"><a href="/SAML-D.txt" target="_blank" rel="noopener noreferrer" aria-label="SAML-D attribution and licence">SAML-D · CC BY-NC-SA 4.0 ↗</a>'),('  Lock,',''),('● Cloud subset','● Guest Demo'),
     ('aria-label="Sign out"','aria-label="Reset guest session"'),
     ('Sign out and end isolated session','Clear this guest session and return to Overview'),
     ('Authenticated isolated session','Guest Demo · two-hour session · export before reset or expiry'))
# Persist provider-native settings, without the retired config file.
(dest/'api/railway.json').unlink()
print(dest)

