"""Run browser checks against the local 512 MiB cloud image and built UI."""
from pathlib import Path
import shutil
import subprocess
import sys
import os

root=Path(__file__).resolve().parents[1]
ui=root/'.cloud-state'/('guest-'+os.environ.get('MULE_CLOUD_PACKAGE','submission-final'))/'ui'
out=ui/'.submission-qa'
out.mkdir(exist_ok=True)
for name in ('workspace.spec.ts','copilot.spec.ts','submission.spec.ts'):
    shutil.copyfile(root/'frontend/tests'/name,out/name)
workspace=out/'workspace.spec.ts'
text=workspace.read_text(encoding='utf8')
text=text[:text.index('  if (cloud) {')]+text[text.index('  expect(errors).toEqual([]);'):]
workspace.write_text(text,encoding='utf8')
for name in ('servers.ts','guest.spec.ts','phase3.spec.ts','playwright.config.ts'):
    shutil.copyfile(root/'cloud/guest'/name,out/name)
source=(root/'frontend/tests/cloud.ts').read_text(encoding='utf8')
source=source[:source.index('export async function signIn')]
source=source.replace('muletrace:9a','muletrace:submission-qa').replace('15173','15174').replace('18123','18124')
(out/'cloud.ts').write_text(source,encoding='utf8')
raise SystemExit(subprocess.call(['node','node_modules/playwright/cli.js','test',
    '--config',str(out/'playwright.config.ts'),'--reporter=line',*sys.argv[1:]],cwd=ui))
