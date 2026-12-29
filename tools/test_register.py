# SPDX-License-Identifier: GPL-3.0-or-later
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

if __package__:
    from . import register as channel
else:
    import register as channel


class TestChannel(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.catalog = Path(tmp.name) / "github.jsonl"
        self.data = dict(id='dev.test.one', signer='a'*64, sha256='b'*64,
                         code=42, version='1.0', summary='Original')
        channel.register([self.data], self.catalog)

    def test_only_newer_matching_signer(self):
        for change in (dict(code=43, signer='b'*64), dict(code=41),
                       dict(code=42, sha256='1'*64)):
            with self.assertRaises(ValueError):
                channel.register([dict(self.data, **change)], self.catalog)
        self.assertEqual(self.data, json.loads(self.catalog.read_text()))
        new = dict(self.data, code=43, version='1.1', sha256='c'*64)
        new.pop('summary')
        channel.register([new], self.catalog)
        row = json.loads(self.catalog.read_text())
        self.assertEqual(row['summary'], 'Original')
        self.assertEqual(row['code'], 43)

    def test_secret_filter_does_not_trust_a_google_filename(self):
        apk = self.catalog.with_suffix('.apk')
        for name in ('assets/s-google/google.p12', 'com/google/api/client/googleapis/google.p12',
                     'release.p12', 'sign/key.JKS', 'password.txt', '.env'):
            with self.subTest(name=name):
                with zipfile.ZipFile(apk, 'w') as archive:
                    archive.writestr(name, bytes(76476))
                with self.assertRaisesRegex(ValueError, 'embedded key material'):
                    channel.item_for(apk, ref='3'*40)

    def test_lfs_and_non_public_links(self):
        apk = channel.OUT.parents[1] / 'downloads' / 'TerraStore-1.0.0.apk'
        record = channel.item_for(apk, ref='3'*40, large=True)
        self.assertIn('media.githubusercontent.com/media/', record['apk'])
        self.assertTrue(record['apk'].endswith('/large/'+apk.name))
        for ref in ('main', '123', '../escape'):
            with self.assertRaises(ValueError):
                channel.item_for(apk, ref=ref)
        with self.assertRaises(ValueError):
            channel.item_for(apk, link=record['url']+'?token=example', page=record['url'])


if __name__ == '__main__':
    unittest.main()
