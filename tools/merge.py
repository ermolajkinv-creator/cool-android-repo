#!/usr/bin/env python3
"""Build a compact, offline, package-keyed catalog without mixing signatures or APKs."""
import collections
import gzip
import json
import re
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'catalog'
destination = root / 'plus'
collections_files = {'selection.jsonl.gz': 'picked', 'discover.jsonl.gz': 'newPick'}
sources = ('fdroid.jsonl.gz', 'play.jsonl.gz', *collections_files, 'github.jsonl')
valid_id = re.compile(r'[a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)+')
hex64 = re.compile(r'[0-9a-f]{64}')

def read(path):
    reader = gzip.open if path.endswith('.gz') else open
    with reader(root / path, 'rt', encoding='utf8') as fp:
        for record in fp:
            row = json.loads(record)
            if len(row['id']) > 255 or not valid_id.fullmatch(row['id']) or not row.get('name'):
                raise ValueError(row)
            if not row.get('url','').startswith('https://'):
                raise ValueError(row)
            if row['source'] == 'Google Play':
                if (row['url'] != 'https://play.google.com/store/apps/details?id=' + row['id']
                        or any(k in row for k in ('apk', 'sha256', 'code', 'signer'))):
                    raise ValueError('Invalid Play link: ' + row['id'])
            else:
                if (not row['apk'].startswith('https://') or not hex64.fullmatch(row['sha256'])
                        or not hex64.fullmatch(row['signer'])
                        or int(row['bytes']) <= 0 or int(row['code']) <= 0):
                    raise ValueError('Invalid APK metadata: ' + row['id'])
            yield row

def main(minimum=0):
    apps = {}
    counts = collections.Counter()
    for path in sources:
        picks = set()
        for item in read(path):
            pid = item.pop('id')
            row = apps.setdefault(pid,dict(id=pid,variants=[]))
            if path in collections_files:
                if item['source'] != 'Google Play' or pid in picks or any(row.get(k) for k in collections_files.values()):
                    raise ValueError(f'Unexpected selection entry: {pid}')
                picks.add(pid)
                row[collections_files[path]] = True
            # The next Play crawl may rediscover an item in the frozen selection.
            if any(v['source'] == item['source'] for v in row['variants']):
                if path in collections_files and item['source'] == 'Google Play':
                    continue
                raise ValueError(f"Duplicate source for {pid} in {path}")
            # The stock build stays first. Show the shared title and signature warning
            # on both tabs without copying any install metadata between variants.
            shared = (pid == 'com.zhiliaoapp.musically' and path == 'github.jsonl'
                      and item['source'] == 'GitHub'
                      and any(v['source'] == 'Google Play' for v in row['variants']))
            for key in ('name','category','icon','summary'):
                if item.get(key) and (not row.get(key) or (shared and key in ('name', 'summary'))):
                    row[key] = str(item[key]).strip()[:500]
                item.pop(key, None)
            row['variants'].append(item)
            counts[item['source']] += 1
        if path in collections_files and len(picks) != 10000:
            raise ValueError(f'Expected 10,000 distinct packages in {path}, got {len(picks)}')
    if len(apps) < minimum:
        raise ValueError(f'Only {len(apps)} packages, expected at least {minimum}')
    destination.mkdir(exist_ok=True)
    last = destination / 'counts.json'
    rev = max(int(time.time()), (json.loads(last.read_text())['revision'] + 1 if last.exists() else 0))
    data = dict(schema=1, revision=rev, sources=counts, apps=list(apps.values()))
    payload = json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
    packed = gzip.compress(payload, compresslevel=8, mtime=0)
    if len(payload) >= 25_000_000 or len(packed) > 12 * 1024 * 1024:
        raise ValueError('Index too large for the Android client')
    (destination/'terra.json.gz').write_bytes(packed)
    stats = dict(schema=1,revision=rev,unique=len(apps),direct=sum(any('apk' in v for v in a['variants']) for a in apps.values()),sources=counts)
    last.write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    print(stats)
if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv)>1 else 0)
