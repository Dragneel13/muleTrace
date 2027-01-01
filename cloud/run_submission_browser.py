"""Run all local Playwright tests from regular files, including OneDrive placeholders."""
from pathlib import Path
import shutil
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
frontend=root/'frontend'
out=frontend/'.submission-qa'
tests=out/'tests'
tests.mkdir(parents=True,exist_ok=True)
for src in (frontend/'tests').glob('*.ts'):
    shutil.copyfile(src,tests/src.name)
config=out/'playwright.config.ts'
config.write_text("""import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',workers:1,timeout:450000,
  expect:{timeout:35000},use:{channel:'chrome',viewport:{width:1366,height:768},
  baseURL:'http://localhost:15173',screenshot:'only-on-failure'}});
""",encoding='utf8')
raise SystemExit(subprocess.call(['node','node_modules/playwright/cli.js','test',
    '--config',str(config),'--reporter=line',*sys.argv[1:]],cwd=frontend))
