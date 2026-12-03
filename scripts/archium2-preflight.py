#!/usr/bin/env python3
"""Check patch applicability on pinned Chromium files without syncing dependencies."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = 'https://chromium.googlesource.com/chromium/src/+/'
MIRROR = 'https://raw.githubusercontent.com/chromium/chromium/'


def fetch(path, revision):
    try:
        with urlopen(f'{UPSTREAM}{revision}/{path}?format=TEXT', timeout=25) as response:
            return base64.b64decode(response.read(), validate=True)
    except HTTPError as error:
        if error.code == 404:
            return None
        if error.code not in (429, 500, 502, 503, 504):
            raise
        # Confirm the exact commit is present before using the official mirror.
        with urlopen(f'{MIRROR}{revision}/chrome/VERSION', timeout=25):
            pass
        try:
            with urlopen(f'{MIRROR}{revision}/{path}', timeout=25) as response:
                return response.read()
        except HTTPError as mirror_error:
            if mirror_error.code == 404:
                return None
            raise


def check(item, revision, checkout):
    path, original, patch = item
    result = {'path': path, 'chromium_157_sha256': original}
    try:
        source = fetch(path, revision)
    except (OSError, URLError, ValueError) as error:
        return {**result, 'status': 'BLOCKED', 'reason': str(error)}
    result['chromium_159_sha256'] = hashlib.sha256(source).hexdigest() if source is not None else None
    if source is not None:
        target = checkout / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source)
    process = subprocess.run(['git', 'apply', '--check', '-'], cwd=checkout,
                             input=patch, capture_output=True, check=False)
    return {**result, 'status': 'FAIL' if process.returncode else 'PASS',
            'reason': process.stderr.decode().strip()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    target = json.loads((ROOT / 'config/archium2-upstream.json').read_text())
    revision = target['revision']
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('Chromium revision must be a full commit hash')
    version = fetch('chrome/VERSION', revision).decode().splitlines()
    if '.'.join(line.split('=', 1)[1] for line in version) != target['version']:
        raise ValueError('Chromium VERSION differs from the target lock')
    manifest = json.loads((ROOT / 'patches/upstream-files.json').read_text())
    patch = (ROOT / 'patches/archium-desktop.patch').read_bytes()
    if hashlib.sha256(patch).hexdigest() != manifest['patch_sha256']:
        raise ValueError('Patch SHA-256 differs from manifest')
    sections = re.split(rb'(?m)(?=^diff --git )', patch)[1:]
    items = {}
    for section in sections:
        match = re.fullmatch(rb'diff --git a/([A-Za-z0-9_./+-]+) b/\1', section.splitlines()[0])
        if not match:
            raise ValueError('Unexpected patch path')
        path = match[1].decode()
        if Path(path).is_absolute() or '..' in Path(path).parts or path in items:
            raise ValueError(f'Unsafe or duplicate patch path: {path}')
        items[path] = (path, manifest['originals'][path], section)
    if items.keys() != manifest['originals'].keys():
        raise ValueError('Manifest and patch paths differ')
    with tempfile.TemporaryDirectory(prefix='archium2-preflight-') as scratch:
        checkout = Path(scratch)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda item: check(item, revision, checkout), items.values()))
        whole = None
        if all(row['status'] == 'PASS' for row in results):
            process = subprocess.run(['git', 'apply', '--check', '-'], cwd=checkout,
                                     input=patch, capture_output=True, check=False)
            whole = {'status': 'FAIL' if process.returncode else 'PASS',
                     'reason': process.stderr.decode().strip()}
    counts = {status: sum(row['status'] == status for row in results)
              for status in ('PASS', 'FAIL', 'BLOCKED')}
    args.report.write_text(json.dumps({'target': target, 'baseline': manifest['revision'],
                                      'counts': counts, 'whole_patch': whole, 'files': results},
                                      indent=2) + '\n')
    print(json.dumps(counts))
    return 0 if whole and whole['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
