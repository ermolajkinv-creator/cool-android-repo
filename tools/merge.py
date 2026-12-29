#!/usr/bin/env python3
"""Build a compact, offline, package-keyed catalog without mixing signatures or APKs."""
import collections
import gzip
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'catalog'
valid_id = re.compile(r'[a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)+')
hex64 = re.compile(r'[0-9a-f]{64}')

def read(path):
    reader = gzip.open if path.endswith('.gz') else open
    with reader(root / path, 'rt', encoding='utf8') as fp:
        for record in fp:
            row = json.loads(record)
            if not valid_id.fullmatch(row['id']) or not row.get('name'):
                raise ValueError(row)
            if not row.get('url','').startswith('https://'):
                raise ValueError(row)
            if row['source'] == 'Google Play':
                assert row['url'] == 'https://play.google.com/store/apps/details?id=' + row['id']
                assert not row.get('apk')
            else:
                assert row['apk'].startswith('https://') and hex64.fullmatch(row['sha256'])
                if not hex64.fullmatch(row['signer']):
                    raise ValueError('Missing signer')
                assert int(row['bytes']) > 0 and int(row['code']) > 0
            yield row

def main(goal):
    apps = {}
    counts = collections.Counter()
    for path in ('fdroid.jsonl.gz','play.jsonl.gz','github.jsonl'):
        for item in read(path):
            pid = item.pop('id')
            if path != 'github.jsonl' and len(apps) >= goal and pid not in apps:
                continue
            row = apps.setdefault(pid,dict(id=pid,variants=[]))
            # The stock build stays first. Show the shared title and signature warning
            # on both tabs without copying any install metadata between variants.
            shared = (pid == 'com.zhiliaoapp.musically' and path == 'github.jsonl'
                      and item['source'] == 'GitHub'
                      and any(v['source'] == 'Google Play' for v in row['variants']))
            for key in ('name','category','icon','summary'):
                if item.get(key) and (not row.get(key) or (shared and key in ('name', 'summary'))):
                    row[key] = str(item[key]).strip()[:500]
                item.pop(key, None)
            assert all(v['source'] != item['source'] for v in row['variants']), (pid,item['source'])
            row['variants'].append(item)
            counts[item['source']] += 1
    last = root / 'counts.json'
    rev = max(int(time.time()), (json.loads(last.read_text())['revision'] + 1 if last.exists() else 0))
    data = dict(schema=1, revision=rev, sources=counts, apps=list(apps.values()))
    payload = json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
    assert len(payload)<25_000_000
    (root/'terra.json.gz').write_bytes(gzip.compress(payload,compresslevel=8,mtime=0))
    stats = dict(schema=1,revision=rev,unique=len(apps),direct=sum(any('apk' in v for v in a['variants']) for a in apps.values()),sources=counts)
    (root/'counts.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    print(stats)
if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv)>1 else 10000)
