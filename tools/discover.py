#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a second, disjoint selection from Play cards and CC BY metadata snapshots."""
import argparse
import collections
import csv
import itertools
import json
from pathlib import Path
import re

if __package__:
    from . import merge, play, selection
else:
    import merge, play, selection

MINIMUM = {'Play': 5000, 'Kaggle': 10000, 'Games': 0, 'Figshare': 100000}
OUTPUT = merge.root / 'discover.jsonl.gz'
SEEDS = merge.root / 'discover-seeds.txt'
GAMES = {'Action', 'Adventure', 'Arcade', 'Board', 'Card', 'Casual', 'Educational',
         'Music', 'Puzzle', 'Racing', 'Role Playing', 'Simulation', 'Strategy',
         'Trivia', 'Word'}
SKIP = re.compile(r'\b(?:bet|hookup|satta|roulette|rummy|jackpot|bingo cash|'
                  r'cash advance|quick cash|cash games?|betting|sportsbook|ставки на футбол|покер|pokerstars|pokerbros|pppoker|'
                  r'colo[u]?r prediction|slot|dating|loans?|bet365|nsfw)\b', re.I)


def metadata(path):
    # Buthayna AlMulla, doi:10.6084/m9.figshare.30816728.v2, CC BY 4.0.
    # Deliberately omit screenshots, descriptions and incomplete app details.
    with path.open(encoding='utf-8') as fp:
        for line in fp:
            app = json.loads(line)
            genre = app.get('Category')
            downloads = str(app.get('Downloads', '')).replace(',', '').rstrip('+')
            if (not downloads.isdigit() or int(downloads) < 100_000
                    or (app.get('Updated on') or '') < '2025-01-01'
                    or not genre or genre in ('Casino', 'Dating')):
                continue
            category = 'Games' if genre in GAMES else genre
            card = play.make_record(app['App ID'], app['App Name'], '', '', category, int(downloads))
            if card:
                card[1]['summary'] += ' · данные 2025 года'
                yield card


def game_search(path):
    # A. Zhukovskyi, doi:10.5281/zenodo.25680529, CC BY 4.0.
    # The search term does not guarantee ad-free play, so make no such claim.
    with path.open(encoding='utf-8-sig', newline='') as fp:
        for record in csv.DictReader(fp):
            card = play.make_record(record['app_id'], record['name'], '', '', 'Games', 0)
            if card:
                yield card


def choose(streams, existing):
    # Prefer current listings, then records with developer and icon.
    # When a source has no publisher field, limit common Android namespaces.
    seen = set(existing)
    publishers = collections.Counter()
    titles = set()
    groups = collections.defaultdict(list)
    for source, stream in streams:
        best = {}
        for n, row in stream:
            pid = row['id']
            if (pid in seen or len(pid) > 255 or n < MINIMUM[source]
                    or selection.SKIP.search(pid + ' ' + row['name'])
                    or SKIP.search(row['name']) or pid.startswith(('com.android.', 'com.google.android.overlay.'))):
                continue
            if source in ('Play', 'Kaggle') and not (row.get('author') and row.get('icon')):
                continue
            category = row['category'].upper().replace(' & ', '_AND_').replace(' ', '_')
            if category == 'VIDEO_PLAYERS_AND_EDITORS':
                category = 'VIDEO_PLAYERS'
            if category in selection.GENRES:
                row = dict(row, category=selection.GENRES[category])
            if pid not in best or n > best[pid][0]:
                best[pid] = n, row
        for pid in sorted(best, key=lambda x: (-best[x][0], x)):
            n, row = best[pid]
            company = row.get('author') or '.'.join(pid.split('.')[:2])
            company = company.casefold()
            key = company, row['name'].casefold()
            if key in titles or publishers[company] >= 24:
                continue
            seen.add(pid)
            titles.add(key)
            publishers[company] += 1
            groups[source].append((source, row))
    chosen = []
    for group in groups.values():
        chosen.extend(group[:selection.LIMIT-len(chosen)])
    if len(chosen) != selection.LIMIT:
        raise ValueError(f'Only {len(chosen)} eligible apps. Previous selection retained.')
    by_category = collections.defaultdict(list)
    for item in chosen:
        by_category[item[1]['category']].append(item)
    return [item for level in itertools.zip_longest(*by_category.values()) for item in level if item]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--games', type=Path, required=True)
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--out', type=Path, default=OUTPUT)
    options = parser.parse_args()
    base = {r['id'] for file in merge.sources if file != OUTPUT.name for r in merge.read(file)}
    pages = play.Pages(options.cache, options.offline)
    live = itertools.chain(selection.recommendations(pages),
                           selection.recommendations(pages, SEEDS, last=True))
    chosen = choose([('Play', live), ('Kaggle', selection.snapshot(options.archive)),
                     ('Games', game_search(options.games)), ('Figshare', metadata(options.metadata))], base)
    selection.save(chosen, options.out)


if __name__ == '__main__':
    main()
