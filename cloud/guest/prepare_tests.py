"""Reuse the existing Playwright workflows against isolated cloud or live guest mode."""
from pathlib import Path
import shutil,sys
base=Path(__file__).parent
release=len(sys.argv)>1 and sys.argv[1]=='p2final'
third=sys.argv[1:]==["p3"]
second=third or release or len(sys.argv)>1 and sys.argv[1]=='p2'
local=second or len(sys.argv)>1 and sys.argv[1] in ('p1','final')
final=local and sys.argv[1]=='final'
out=Path('.cloud-state/p3/browser' if third else '.cloud-state/p2/final/browser' if release else '.cloud-state/p2/browser' if second else '.cloud-state/p1/final/browser' if final else '.cloud-state/p1/browser' if local else '.cloud-state/guest-browser')
if third: shutil.copyfile(base/"phase3.spec.ts",out/"phase3.spec.ts")
if second: shutil.copyfile(base/'phase2.spec.ts',out/'phase2.spec.ts')
if local: shutil.copyfile(base/'phase1.spec.ts',out/'phase1.spec.ts')
src=Path('frontend/tests')
s=(src/'cloud.ts').read_text(encoding='utf8')
s=s[:s.index('export async function signIn')].replace('muletrace:9a','muletrace:p3' if third else 'muletrace:p2final' if release else 'muletrace:p2' if second else 'muletrace:p1final' if final else 'muletrace:p1' if local else 'muletrace:guest-v2')
(out/'cloud.ts').write_text(s.replace('15173','15174').replace('18123','18124'),encoding='utf8')
for name in ['workspace.spec.ts','copilot.spec.ts']:
    s=(src/name).read_text(encoding='utf8').replace('../.cloud-state/screenshots/', '../guest-shots/')
    if name.startswith('workspace'):
        s=s[:s.index('  if (cloud) {')]+s[s.index('  expect(errors).toEqual([]);'):]
    (out/name).write_text(s,encoding='utf8')
for name in ['servers.ts','guest.spec.ts','playwright.config.ts']:
    shutil.copyfile(base/name,out/name)
if final or release:
    for name in ['cloud.ts','playwright.config.ts']:
        path=out/name
        path.write_text(path.read_text(encoding='utf8').replace('15174','15175').replace('18124','18125'),encoding='utf8')


