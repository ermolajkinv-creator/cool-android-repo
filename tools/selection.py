#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Pick distinct Android listings from a CC BY snapshot and public related-app cards."""
import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

if __package__:
    from . import merge, play
else:
    import merge, play

LIMIT = 10_000
SEEDS = merge.root / 'selection-seeds.txt'
OUTPUT = merge.root / 'selection.jsonl.gz'
GENRES = {
    'VIDEO_PLAYERS': 'Video Players', 'MUSIC_AND_AUDIO': 'Music',
    'TRAVEL_AND_LOCAL': 'Travel', 'MAPS_AND_NAVIGATION': 'Navigation',
    'FOOD_AND_DRINK': 'Food', 'AUTO_AND_VEHICLES': 'Auto', 'ART_AND_DESIGN': 'Art',
    'HOUSE_AND_HOME': 'Home', 'HEALTH_AND_FITNESS': 'Health', 'BOOKS_AND_REFERENCE': 'Books',
    'NEWS_AND_MAGAZINES': 'News', 'LIBRARIES_AND_DEMO': 'Libraries',
}
# Editorial exclusions apply only to this recommendation list, never to signed indexes.
SKIP = re.compile(r'casino|1xbet|sports ?bet|real money|slot machines?|credit loan|'
                  r'payday|казино|займ|ставки на спорт|real cash|знакомств|dating|кредит онлайн|'
                  r'\b(?:betting|poker|slots|loans?|adult|xxx|escort)\b', re.I)
RELATED = re.compile(r'("/store/apps/collection/cluster\?gsr=[a-zA-Z0-9_%:=+/-]{1,950}")')


def snapshot(archive):
    with zipfile.ZipFile(archive) as z, z.open('apps.csv') as table:
        for record in csv.DictReader(io.TextIOWrapper(table, encoding='utf-8-sig')):
            genre = record['genre_id']
            if genre in {'GAME_CASINO', 'DATING'} or record['free'] != 'True':
                continue
            category = 'Games' if genre.startswith('GAME_') else GENRES.get(genre, genre.title() or 'Other')
            score = float(record['score'] or 0)
            if score and score < 3.5:
                continue
            n = int(record['min_installs'] or 0)
            result = play.make_record(record['app_id'], record['title'], record['developer'],
                                      record['icon'], category, n)
            if result:
                yield result


def recommendations(pages, seeds=SEEDS, *, last=False):
    for pid in seeds.read_text().splitlines():
        if not play.PKG.fullmatch(pid):
            raise ValueError('Invalid seed package')
        url = play.BASE + play.DETAIL + pid + '&hl=ru&gl=US'
        for stage in range(2):
            key = hashlib.sha256(url.encode()).hexdigest()[:22]
            html = pages.get(key, url)
            if pages.offline and not html:
                raise ValueError('Missing cached page for ' + pid)
            blocks = list(play.data_blocks(html))
            if last and stage == 0:
                listing = play.detail(html, pid, blocks)
                if listing:
                    yield listing
            for block in blocks:
                yield from play.cards(block)
            links = list(dict.fromkeys(RELATED.findall(html)))
            if stage or not links:
                break
            url = play.BASE + json.loads(links[-1 if last else 0]) + '&hl=ru&gl=US'


def choose(archive, pages):
    known = {item['id'] for source in merge.sources if source != OUTPUT.name
             for item in merge.read(source)}
    candidates = {}
    # Use the listing from Play when both sources contain a package.
    for source, rows in [('CC BY', snapshot(archive)), ('Play', recommendations(pages))]:
        for n, row in rows:
            pid = row['id']
            if (pid in known or pid == 'roku.remote.control.tv.remotecontrol'
                    or n < 100000 or len(pid) > 255 or not row.get('icon') or not row.get('author')
                    or SKIP.search(pid + ' ' + row['name'])):
                continue
            candidates[pid] = (n, source, row)
    # Interleave the most downloaded titles of each category. Avoid series of
    # near-identical reskins even if their package IDs differ.
    publishers = collections.Counter()
    titles = set()
    groups = collections.defaultdict(list)
    for pid in sorted(candidates, key=lambda p: (-candidates[p][0], p)):
        n, source, row = candidates[pid]
        author = row['author'].casefold()
        key = author, row['name'].casefold()
        if publishers[author] >= 30 or key in titles:
            continue
        titles.add(key)
        publishers[author] += 1
        groups[row['category']].append((source, row))
    chosen = []
    for i in range(max(map(len, groups.values()), default=0)):
        for cat in sorted(groups):
            if len(groups[cat]) > i:
                chosen.append(groups[cat][i])
                if len(chosen) == LIMIT:
                    return chosen
    raise ValueError(f'Only {len(chosen)} eligible new packages. Previous files retained.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--out', type=Path, default=OUTPUT)
    options = parser.parse_args()
    chosen = choose(options.archive, play.Pages(options.cache, options.offline))
    save(chosen, options.out)


def save(chosen, output):
    raw = ''.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n'
                  for source, row in chosen)
    tmp = output.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(raw.encode(), compresslevel=9, mtime=0))
    tmp.replace(output)
    print(len(chosen), collections.Counter(source for source, _ in chosen))
    print(collections.Counter(row['category'] for _, row in chosen))


if __name__ == '__main__':
    main()
