"""Create minimal local upload directories. Does not contact any provider."""
import argparse
import json
from pathlib import Path
import re
import shutil

from verify_bundle import verify

ROOT = Path(__file__).resolve().parents[1]


def stage(host: str, name: str) -> Path:
    if not re.fullmatch(r'(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z]{2,63}', host):
        raise ValueError("Supply only the lowercase backend DNS hostname")
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,48}', name):
        raise ValueError("Invalid staging directory name")
    bundle = ROOT / '.cloud-data'
    if verify(bundle):
        raise ValueError("Bundle integrity failure")
    files = json.loads((bundle / 'subset.json').read_text())['files']
    # Only accept the reviewed inventory, even if the local manifest changed.
    inventory = json.loads((ROOT / 'reports/cloud_subset.json').read_text())['files']
    if files != inventory:
        raise ValueError("Bundle differs from release inventory")
    dest = ROOT / '.cloud-state' / name
    dest.mkdir(parents=True, exist_ok=False)
    api, ui = dest / 'api', dest / 'ui'

    def copy(source: Path, target: Path):
        if not source.resolve().is_relative_to(ROOT) or source.is_symlink():
            raise ValueError("Unexpected source")
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, target)

    for f in ('Dockerfile', '.dockerignore', 'backend/__init__.py', 'cloud/requirements.txt',
              'cloud/backup_restore.py', 'cloud/serve.py', 'cloud/verify_bundle.py'):
        copy(ROOT / f, api / f)
    for pattern in ('backend/app/**/*.py', 'src/**/*.py', 'configs/*.json'):
        for p in ROOT.glob(pattern):
            copy(p, api / p.relative_to(ROOT))
    copy(ROOT / 'cloud/railway.json', api / 'railway.json')
    for f in ['subset.json', *files]:
        if '..' in Path(f).parts or Path(f).anchor or Path(f).suffix not in ('.json','.ubj','.parquet','.md'):
            raise ValueError(f'Unexpected bundle path {f}')
        copy(bundle / f, api / '.cloud-data' / f)
    if verify(api / '.cloud-data'):
        raise ValueError('Failed to stage bundle')
    front = ROOT / 'frontend'
    for f in ('index.html', 'package.json', 'package-lock.json', 'tsconfig.json', 'vite.config.ts'):
        copy(front / f, ui / f)
    for p in (front/'src').rglob('*'):
        if p.is_file() and p.suffix in ('.tsx', '.ts', '.css'):
            copy(p, ui / p.relative_to(front))
    config = json.loads((front/'vercel.json').read_text())
    config['rewrites'][0]['destination'] = f'https://{host}/api/v1/:path*'
    (ui/'vercel.json').write_text(json.dumps(config, indent=2), encoding='utf8')
    for directory in (api, ui):
        print(directory, sum(p.stat().st_size for p in directory.rglob('*') if p.is_file()), 'bytes')
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('hostname')
    parser.add_argument('--name', default='release')
    args = parser.parse_args()
    stage(args.hostname, args.name)
