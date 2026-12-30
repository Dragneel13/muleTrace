"""Verify SHA-256 digests of the cloud subset bundle before serving traffic."""
import argparse
import hashlib
import json
import sys
from pathlib import Path


def sha256_file(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(root: Path) -> int:
    manifest_path = root / 'subset.json'
    if not manifest_path.is_file():
        print(f'ERROR: Missing manifest: {manifest_path}', file=sys.stderr)
        return 1
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    files = manifest.get('files', {})
    if not files:
        print('ERROR: Manifest has no files map', file=sys.stderr)
        return 1
    errors = []
    total_bytes = 0
    for rel, meta in files.items():
        target = root / rel
        if not target.is_file():
            errors.append(f'MISSING: {rel}')
            continue
        actual_bytes = target.stat().st_size
        if actual_bytes != meta['bytes']:
            errors.append(f'SIZE MISMATCH: {rel} ({actual_bytes} != {meta["bytes"]})')
            continue
        actual_hash = sha256_file(target)
        if actual_hash != meta['sha256']:
            errors.append(f'SHA256 MISMATCH: {rel}')
            continue
        total_bytes += actual_bytes
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1
    print(f'Verified {len(files)} cloud bundle files ({total_bytes:,} bytes) against {manifest["profile"]}.')
    return 0


def main():
    parser = argparse.ArgumentParser(description='Verify MuleTrace cloud bundle checksums.')
    parser.add_argument('--root', default='.cloud-data', help='Bundle root directory containing subset.json')
    args = parser.parse_args()
    sys.exit(verify(Path(args.root)))


if __name__ == '__main__':
    main()
