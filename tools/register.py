#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Register verified Android builds in the Terra GitHub channel before signing the index."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import urlparse
import zipfile

if __package__:
    from .github_apk import inspect_apk
else:
    from github_apk import inspect_apk

OUT = Path(__file__).resolve().parents[1] / 'catalog' / 'github.jsonl'
OWNER = 'ermolajkinv-creator'
REPO = OWNER + '/cool-android-repo'
HOST = 'https://github.com/' + REPO


def _check_archive_entry(apk, entry):
    # google-api-client 1.34.0 ships 70 public trust anchors. Pin both the
    # exact resource and its content from Maven Central, never a .p12 suffix.
    if entry.filename in ('assets/s-google/google.p12',
                          'com/google/api/client/googleapis/google.p12'):
        if (entry.file_size == 76476 and
                hashlib.sha256(apk.read(entry)).hexdigest() ==
                'c98fba5f11f2f078ddf798fac0dcffa7e4a0ba1a9848e3e23f14210a506e827c'):
            return
    if re.search(r'\.(p12|pfx|keystore|jks|key)$|(?:^|/)(?:password\.txt|\.env)$',
                 entry.filename, re.I):
        raise ValueError(f'Check APK for embedded key material before publication: {entry.filename}')


def item_for(path, *, ref=None, large=False, link=None, page=None,
             name=None, summary=None, category=None, updated=None):
    """Use immutable apks-branch commit links or an existing public GitHub release."""
    path = Path(path)
    if path.suffix != '.apk' or not re.fullmatch(r'[\w.+-]+', path.name, re.ASCII):
        raise ValueError(f'Use a simple public APK filename: {path.name}')
    with zipfile.ZipFile(path) as apk:
        for entry in apk.infolist():
            _check_archive_entry(apk, entry)
    fields = inspect_apk(path)
    if ref:
        if not re.fullmatch('[a-f0-9]{40}', ref) or link or page:
            raise ValueError('Specify either an exact commit or two public release links')
        file = ('large/' if large else '') + path.name
        base = 'media.githubusercontent.com/media' if large else 'raw.githubusercontent.com'
        link = f'https://{base}/{REPO}/{ref}/{file}'
        page = f'{HOST}/blob/{ref}/{file}'
    else:
        for u in (link, page):
            p = urlparse(u or '')
            if (p.scheme != 'https' or p.netloc not in ('github.com', 'raw.githubusercontent.com')
                    or not p.path.startswith(f'/{OWNER}/') or p.query or p.fragment
                    or any(s in ('.','..') for s in p.path.split('/'))):
                raise ValueError('Expected public GitHub links without queries or credentials')
        if not link.endswith('/' + path.name):
            raise ValueError('APK URL does not match local file')
    if name:
        fields['name'] = name
    for key, value in (('summary', summary), ('category', category)):
        if value:
            fields[key] = value
    return dict(fields, source='GitHub', author=OWNER, apk=link, url=page,
                updated=updated or int(time.time() * 1000))


def register(items, output=OUT):
    records = {}
    if output.exists():
        for line in output.read_text(encoding='utf8').splitlines():
            row = json.loads(line)
            records[row['id']] = row
    for item in items:
        appid = item['id']
        prev = records.get(appid)
        if prev:
            if prev['signer'] != item['signer']:
                raise ValueError(f'{appid}: signing certificate changed')
            if item['code'] < prev['code'] or (
                    item['code'] == prev['code'] and item['sha256'] != prev['sha256']):
                raise ValueError(f'{appid}: versionCode must increase for a new build')
            for field in ('category', 'summary'):
                if field in prev and field not in item:
                    item[field] = prev[field]
        records[appid] = item
    tmp = output.with_suffix('.tmp')
    tmp.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n'
                           for row in records.values()), encoding='utf8')
    tmp.replace(output)


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('apk', type=Path)
    args.add_argument('--ref', help='Full Git commit ID of the public APK tree')
    args.add_argument('--large', action='store_true', help='Use Git LFS under large/')
    args.add_argument('--link', help='Public release APK link')
    args.add_argument('--page', help='Public release page')
    args.add_argument('--name')
    args.add_argument('--summary')
    args.add_argument('--category')
    opts = vars(args.parse_args())
    apk = opts.pop('apk')
    item = item_for(apk, **opts)
    register([item])
    print(item['name'], item['id'], item['version'])
