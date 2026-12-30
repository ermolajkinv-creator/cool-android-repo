"""Offline regression tests. Set TERRA_LIVE=1 for APK download checks."""
import gzip
import hashlib
import io
import json
import os
import ssl
import subprocess
import tempfile
import unittest
import urllib.parse
import zipfile
from pathlib import Path

if __package__:
    from . import fdroid as fd
else:
    import fdroid as fd


def pack(files):
    result = io.BytesIO()
    with zipfile.ZipFile(result, 'w') as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return result.getvalue()


class Trust(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entry = b'{"test":true}'
        mf = (b'Manifest-Version: 1.0\r\n\r\nName: entry.json\r\nSHA-256-Digest: '
              + fd.digest64(entry) + b'\r\n\r\n')
        sf = (b'Signature-Version: 1.0\r\nSHA-256-Digest-Manifest: '
              + fd.digest64(mf) + b'\r\n\r\n')
        # Generate ephemeral test bytes. No production key, trust anchor or internet required.
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                            '-subj', '/CN=unit-test', '-keyout', 'k', '-out', 'cert'],
                           cwd=work, stderr=subprocess.PIPE, check=True)
            signed = subprocess.check_output(
                ['openssl', 'cms', '-sign', '-binary', '-outform', 'DER',
                 '-signer', 'cert', '-inkey', 'k'], input=sf, cwd=work)
            pem = (Path(work) / 'cert').read_text()
            cls.pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
        cls.files = {'META-INF/TEST.SF': sf, 'META-INF/TEST.RSA': signed,
                     'META-INF/MANIFEST.MF': mf, 'entry.json': entry}

    def test_exact_pinned_signer(self):
        self.assertEqual({'test': True}, fd.verify_entry(pack(self.files), self.pin))
        with self.assertRaises(ValueError):
            fd.verify_entry(pack(self.files), '0' * 64)

    def test_tampering(self):
        for name, data in self.files.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                bad = bytes([data[0] ^ 1]) + data[1:]
                fd.verify_entry(pack({**self.files, name: bad}), self.pin)

    def test_hash_and_origin(self):
        source = fd.SOURCES[0]
        data = json.dumps({'repo': {'address': source.url, 'timestamp': 23},
                           'packages': {'info.example': {}}}).encode()
        info = {'name': '/index-v2.json', 'size': len(data), 'numPackages': 1,
                'sha256': hashlib.sha256(data).hexdigest()}
        entry = {'index': info, 'timestamp': 23}
        self.assertIn('info.example', fd.verify_index(source, entry, data))
        with self.assertRaises(ValueError):
            fd.verify_index(source, entry, data[:-1] + b'!')
        with self.assertRaises(ValueError):
            fd.verify_index(fd.SOURCES[1], entry, data)

    def test_paths_stay_in_repo(self):
        for name in ('/../a.apk', '//evil.example/file.apk', '/%2e%2e/a.apk', '/a?x',
                     '/dir//file', '/foo\\bar', 'http://example.org/a.apk'):
            with self.assertRaises(ValueError):
                fd.asset(fd.SOURCES[0].url, name)


class Catalog(unittest.TestCase):
    def test_source_pins(self):
        labels, hosts = set(), set()
        for source in fd.SOURCES:
            with self.subTest(source=source.label):
                address = urllib.parse.urlsplit(source.url)
                self.assertEqual(address.scheme, 'https')
                self.assertTrue(fd.HEX.fullmatch(source.pin))
                self.assertNotIn(source.label, labels)
                # Offline cache filenames are keyed by host.
                self.assertNotIn(address.hostname, hosts)
                labels.add(source.label)
                hosts.add(address.hostname)

    @staticmethod
    def apk(code, abi='', target=24, **extra):
        return {'file': {'name': '/app.apk', 'sha256': f'{code:064x}', 'size': 25},
                'manifest': {'versionCode': code, 'nativecode': [abi] if abi else [],
                             'usesSdk': {'targetSdkVersion': target},
                             'signer': {'sha256': ['a' * 64]}}, 'added': 42, **extra}

    def test_select_latest_eligible(self):
        apk = self.apk
        versions = [apk(6, 'x86'), apk(5, antiFeatures={'KnownVuln': {}}),
                    apk(4, releaseChannels=['Beta']), apk(3, 'arm64-v8a'), apk(2)]
        choices = {v['file']['sha256']: v for v in versions}
        self.assertEqual(fd.select(choices, None), versions[3])
        del choices[versions[3]['file']['sha256']]
        self.assertEqual(fd.select(choices, None), versions[4])
        del choices[versions[4]['file']['sha256']]
        self.assertEqual(fd.select(choices, None), versions[0])
        self.assertEqual(fd.local({'en-US': 'App', 'ru': 'Приложение'}), 'Приложение')

    def test_select_fallback(self):
        apk = self.apk
        rejected = [apk(6, 'mips'), apk(5, 'x86_64', target=23),
                    apk(4, 'armeabi-v7a', antiFeatures={'KnownVuln': {}}),
                    apk(3, 'x86', releaseChannels=['Beta'])]
        choices = {v['file']['sha256']: v for v in rejected}
        self.assertIsNone(fd.select(choices, None))
        for abi in ('armeabi-v7a', 'x86', 'x86_64'):
            with self.subTest(abi=abi):
                versions = dict(choices)
                older, newer = apk(1, 'x86'), apk(2, abi)
                for v in (older, newer):
                    versions[v['file']['sha256']] = v
                self.assertEqual(fd.select(versions, None), newer)

    def test_snapshot_schema(self):
        seen = set()
        origins = {r.label: r.url + '/' for r in fd.SOURCES}
        previews = {r.label: r.preview_ids for r in fd.SOURCES}
        with gzip.open(fd.DEFAULT) as fp:
            for line in fp:
                row = json.loads(line)
                key = (row['source'], row['id'])
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertTrue(fd.PACKAGE.fullmatch(row['id']))
                self.assertTrue(row['name'] and row['url'].startswith('https://'))
                self.assertNotIn(row['id'], previews[key[0]])
                self.assertTrue(row['apk'].startswith(origins[key[0]]))
                if 'icon' in row:
                    self.assertTrue(row['icon'].startswith(origins[key[0]]))
                self.assertTrue(row['apk'].endswith('.apk'))
                self.assertTrue(fd.HEX.fullmatch(row['sha256']) and fd.HEX.fullmatch(row['signer']))
                self.assertTrue(all(type(v) in (str, int) for v in row.values()))
                self.assertIsInstance(row['version'], str)
                for k in ('updated', 'code', 'bytes', 'minSdk', 'targetSdk'):
                    self.assertIsInstance(row[k], int)
                    self.assertGreater(row[k], 0)
                if 'abi' in row:
                    self.assertTrue(fd.SUPPORTED_ABIS.intersection(row['abi'].split(',')))
            self.assertEqual({source for source, package in seen}, set(origins))

    @unittest.skipUnless(os.environ.get('TERRA_LIVE') == '1', 'uses real APK endpoints')
    def test_sample_downloads(self):
        todo = {('F-Droid', 'org.fdroid.fdroid'), ('IzzyOnDroid', 'com.aurora.store'),
                ('Guardian Project', 'org.torproject.android'),
                ('Fedilab', 'app.fedilab.nitterizemelite'), ('Etopa', 'de.ltheinrich.etopa')}
        with gzip.open(fd.DEFAULT) as fp, tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'sample.apk'
            for line in fp:
                row = json.loads(line)
                key = row['source'], row['id']
                if key not in todo:
                    continue
                todo.remove(key)
                data = fd.fetch(row['apk'], min(128 * 1024 * 1024, row['bytes']))
                self.assertEqual(len(data), row['bytes'])
                self.assertEqual(hashlib.sha256(data).hexdigest(), row['sha256'])
                path.write_bytes(data)
                cert = subprocess.check_output(['apksigner', 'verify', '--print-certs', path],
                                               text=True)
                self.assertIn('certificate SHA-256 digest: ' + row['signer'], cert)
                info = subprocess.check_output(['aapt', 'dump', 'badging', path],
                                              text=True).splitlines()[0]
                self.assertIn("name='" + row['id'] + "'", info)
                self.assertIn("versionCode='" + str(row['code']) + "'", info)
        self.assertFalse(todo)


if __name__ == '__main__':
    unittest.main()
