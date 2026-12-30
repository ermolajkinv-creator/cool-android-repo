# SPDX-License-Identifier: GPL-3.0-or-later
"""Package identity, variant coverage and channel isolation for the Plus build."""
from collections import Counter
import gzip
import json
import unittest
from xml.etree import ElementTree

if __package__:
    from . import merge, selection
else:
    import merge, selection


class MergeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        packed = (merge.destination / 'terra.json.gz').read_bytes()
        cls.payload = gzip.decompress(packed)
        cls.size = len(packed)
        cls.index = json.loads(cls.payload)
        cls.apps = {a['id']: a for a in cls.index['apps']}

    def test_android_format_and_counts(self):
        self.assertLessEqual(self.size, 12 * 1024 * 1024)
        self.assertLess(len(self.payload), 25_000_000)
        self.assertEqual(list(self.index)[:2], ['schema', 'revision'])
        self.assertEqual(self.index['schema'], 1)
        self.assertEqual(len(self.index['apps']), len(self.apps))
        self.assertTrue(all(list(a)[0] == 'id' for a in self.apps.values()))
        counts = json.loads((merge.destination / 'counts.json').read_bytes())
        self.assertEqual(counts['unique'], len(self.apps))
        self.assertEqual(counts['direct'], sum(any('apk' in v for v in a['variants'])
                                                for a in self.apps.values()))
        self.assertEqual(counts['revision'], self.index['revision'])
        self.assertEqual(counts['sources'], self.index['sources'])
        self.assertEqual(counts['sources'], Counter(v['source'] for a in self.apps.values()
                                                    for v in a['variants']))

    def test_all_variants_preserved(self):
        inputs = {}
        for file in merge.sources:
            for record in merge.read(file):
                key = record.pop('id'), record['source']
                for field in ('name', 'category', 'icon', 'summary'):
                    record.pop(field, None)
                inputs.setdefault(key, record)
        actual = {}
        for pid, row in self.apps.items():
            for variant in row['variants']:
                key = pid, variant['source']
                self.assertNotIn(key, actual)
                self.assertTrue(all(type(v) in (str, int) for v in variant.values()))
                actual[key] = variant
        self.assertEqual(inputs, actual)

    def test_ten_thousand_new_choices(self):
        old = json.loads(gzip.decompress((merge.root / 'terra.json.gz').read_bytes()))
        old_ids = {a['id'] for a in old['apps']}
        self.assertTrue(old_ids <= self.apps.keys())
        picks = list(merge.read('selection.jsonl.gz'))
        self.assertEqual(len(picks), selection.LIMIT)
        ids = {x['id'] for x in picks}
        self.assertEqual(len(ids), selection.LIMIT)
        self.assertFalse(old_ids & ids)
        self.assertEqual(ids, {pid for pid, a in self.apps.items() if a.get('picked')})
        self.assertTrue(all(x['source'] == 'Google Play' and x.get('author') and x.get('icon')
                            for x in picks))
        self.assertLessEqual(max(Counter(x['author'].casefold() for x in picks).values()), 30)

    def test_parallel_package_and_feed(self):
        root = merge.root.parent / 'app/src/main'
        manifest = ElementTree.parse(root / 'AndroidManifest.xml').getroot()
        self.assertEqual(manifest.attrib['package'], 'dev.terra.store.plus')
        authority = manifest.find('application/provider').get('{http://schemas.android.com/apk/res/android}authorities')
        self.assertEqual(authority, 'dev.terra.store.plus.apk')
        code = root / 'java/dev/terra/store'
        self.assertIn('"' + authority + '"', (code / 'ApkProvider.java').read_text())
        self.assertIn('/main/catalog/plus/', (code / 'Index.java').read_text())
        self.assertNotEqual(merge.root, merge.destination)


if __name__ == '__main__':
    unittest.main()
