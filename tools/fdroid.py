#!/usr/bin/env python3
"""Build a Terra Store snapshot from pinned, signed F-Droid v2 repositories."""
import argparse
import base64
import collections
import gzip
import hashlib
import io
import json
import re
import ssl
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import NamedTuple


class Repo(NamedTuple):
    label: str
    url: str
    pin: str
    pages: str = ''
    fallback: str = ''
    preview_ids: tuple[str, ...] = ()


# Repository signing certificates, not web server or APK keys. See catalog/FDROID.md.
SOURCES = (
    Repo('F-Droid', 'https://f-droid.org/repo',
         '43238d512c1e5eb2d6569f4a3afbf5523418b82e0a3ed1552770abb9a9c9ccab',
         'https://f-droid.org/packages/'),
    Repo('IzzyOnDroid', 'https://apt.izzysoft.de/fdroid/repo',
         '3bf0d6abfeae2f401707b6d966be743bf0eee49c2561b9ba39073711f628937a',
         'https://apt.izzysoft.de/packages/'),
    Repo('Guardian Project', 'https://guardianproject.info/fdroid/repo',
         'b7c2eefd8dac7806af67dfcd92eb18126bc08312a7f2d6f3862e46013c7a6135',
         fallback='https://guardianproject.info/fdroid/'),
    # Project feeds pinned in Droid-ify. Collabora uses its canonical signed address.
    Repo('KDE', 'https://cdn.kde.org/android/stable-releases/fdroid/repo',
         '13784ba6c80ff4e2181e55c56f961eed5844cea16870d3b38d58780b85e1158f'),
    Repo('Fedilab', 'https://fdroid.fedilab.app/repo',
         '11f0a69910a4280e2cd3ccc3146337d006be539b18e1a9feace15ff757a94feb'),
    Repo('FUTO', 'https://app.futo.org/fdroid/repo',
         '39d47869d29cbfce4691d9f7e6946a7b6d7e6ff4883497e6e675744ecdfa6d6d'),
    Repo('MM20 Apps', 'https://fdroid.mm20.de/repo',
         '156fbab952f6996415f198f3f29628d24b30e725b0f07a2b49c3a9b5161eee1a',
         preview_ids=('de.mm20.launcher2.nightly',)),
    Repo('SpiritCroc', 'https://s2.spiritcroc.de/fdroid/repo',
         '6612ade7e93174a589cf5ba26ed3ab28231a789640546c8f30375ef045bc9242'),
    Repo('Molly', 'https://molly.im/fdroid/foss/fdroid/repo',
         '5198daef37fc23c14d5ee32305b2af45787bd7df2034de33ad302bdb3446df74'),
    Repo('Bitwarden', 'https://mobileapp.bitwarden.com/fdroid/repo',
         'bc54ea6fd1cd5175bcccc47c561c5726e1c3ed7e686b6db4b18bac843a3efe6c'),
    Repo('SimpleX Chat', 'https://app.simplex.chat/fdroid/repo',
         '9f358ff284d1f71656a2bfaf0e005deae6aa14143720e089f11ff2ddcfeb01ba'),
    Repo('Brave Browser', 'https://brave-browser-apk-release.s3.brave.com/fdroid/repo',
         '3c60de135aa19ec949e998469c908f7171885c1e2805f39eb403ddb0f37b4bd2'),
    Repo('IronFox', 'https://fdroid.ironfoxoss.org/fdroid/repo',
         'c5e291b5a571f9c8cd9a9799c2c94e02ec9703948893f2ca756d67b94204f904',
         preview_ids=('org.ironfoxoss.ironfox.nightly',)),
    Repo('Breezy Weather', 'https://breezy-weather.github.io/fdroid-repo/fdroid/repo',
         '3480a7bb2a296d8f98cb90d2309199b5b9519c1b31978dbcd877adb102af35ee'),
    Repo('Keyguard', 'https://gh.artemchep.com/keyguard-repo-fdroid/repo',
         '03941ce79b081666609c8a48ab6e46774263f6fc0bbf1fa046ccffc60ea643bc'),
    Repo('Cryptomator', 'https://static.cryptomator.org/android/fdroid/repo',
         'f7c3ec3b0d588d3cb52983e9eb1a7421c93d4339a286398e71d7b651e8d8ecdd'),
    Repo('Session', 'https://fdroid.getsession.org/fdroid/repo',
         'db0e5297eb65cc22d6bd93c869943bdcfcb6a07dc69a48a0dd8c7ba698ec04e6'),
    Repo('Threema Libre', 'https://releases.threema.ch/fdroid/repo',
         '5734e753899b25775d90fe85362a49866e05ac4f83c05bef5a92880d2910639e'),
    Repo('Collabora Office', 'https://pkgs.collaboraoffice.com/downloads/fdroid/repo',
         '573258c84e149b5f4d9299e7434b2b69a8410372921d4ae586ba91ec767892cc',
         fallback='https://www.collaboraoffice.com/collabora-office-android-ios/',
         preview_ids=('com.collabora.libreoffice.snapshot',)),
    # Project feeds pinned in Neo Store.
    Repo('Etopa', 'https://ltheinrich.de/fdroid/repo',
         'b90fc7691ec5be977dcbbcb18c3984c794ccafa5bb8712ed2d64f9fd8703b636'),
    Repo('Kuschku', 'https://repo.kuschku.de/fdroid/repo',
         'a0cbc2c29e38ed9542f86a1188412a60c5a756fc4d7a31c4c622242d7ad021f2'),
    Repo('Tagesschau', 'https://fdroid.tagesschau.de/repo',
         'd7e4043234fcb5eaacb1f4d43759a0bf2ed412dc718b8fbb07444078c6e0070c'),
    Repo('xarantolus', 'https://raw.githubusercontent.com/xarantolus/fdroid/main/fdroid/repo',
         '080898ae4309aeceb58915e43a4b7c4a3e2cda40c91738e2c02f58339ab2fbd7'),
)
SKIP = {'KnownVuln', 'DisabledAlgorithm', 'NoSourceSince', 'SourceArchived',
        'ApplicationDebuggable'}
SUPPORTED_ABIS = {'arm64-v8a', 'armeabi-v7a', 'x86', 'x86_64'}
HEX = re.compile('[0-9a-f]{64}')
PACKAGE = re.compile(r'[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)+')
DEFAULT = Path(__file__).resolve().parents[1] / 'catalog' / 'fdroid.jsonl.gz'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify_cms(signature, signed, pin):
    """OpenSSL checks the signature. Verify the actual signer's exact DER pin."""
    with tempfile.TemporaryDirectory() as work:
        sf = Path(work) / 'entry.sf'
        signer = Path(work) / 'signer.pem'
        sf.write_bytes(signed)
        # Repositories have self-signed certificates. Replace CA verification with
        # exact signer pinning below, while retaining full CMS signature verification.
        result = subprocess.run(
            ['openssl', 'cms', '-verify', '-binary', '-inform', 'DER', '-noverify',
             '-content', str(sf), '-signer', str(signer)],
            input=signature, capture_output=True, timeout=15)
        check(result.returncode == 0 and result.stdout == signed, 'invalid CMS signature')
        pem = signer.read_text(encoding='ascii').strip()
        check(pem.count('-----BEGIN CERTIFICATE-----') == 1, 'expected a single signer')
        check(hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest() == pin,
              'untrusted repository signing certificate')


def digest64(data):
    return base64.b64encode(hashlib.sha256(data).digest())


def verify_entry(archive, pin):
    """Accept the small, detached, single-file JAR format used by these repos."""
    with zipfile.ZipFile(io.BytesIO(archive)) as jar:
        names = jar.namelist()
        blocks = [n for n in names if re.fullmatch(r'META-INF/[A-Z0-9_-]+\.RSA', n)]
        check(len(names) == 4 and len(set(names)) == 4 and len(blocks) == 1
              and all(i.file_size <= 256 * 1024 for i in jar.infolist()), 'unexpected JAR')
        sf = jar.read(blocks[0][:-4] + '.SF')
        verify_cms(jar.read(blocks[0]), sf, pin)
        mf = jar.read('META-INF/MANIFEST.MF')
        entry = jar.read('entry.json')
    # Deliberately strict: no ambiguous section names, untrusted extra attributes,
    # duplicate digest fields or fallback to a weaker legacy digest.
    manifest_lines = sf.splitlines()
    check(manifest_lines.count(b'SHA-256-Digest-Manifest: ' + digest64(mf)) == 1
          and manifest_lines.index(b'SHA-256-Digest-Manifest: ' + digest64(mf))
          < manifest_lines.index(b''), 'manifest digest mismatch')
    check(mf.splitlines() == [b'Manifest-Version: 1.0', b'', b'Name: entry.json',
                              b'SHA-256-Digest: ' + digest64(entry), b''],
          'entry digest mismatch')
    return json.loads(entry)


def fetch(url, limit):
    req = urllib.request.Request(url, headers={'User-Agent': 'TerraStore/1.0 index importer'})
    with urllib.request.urlopen(req, timeout=120) as response:
        check(response.status == 200 and response.url.startswith('https://'), 'bad source')
        data = response.read(limit + 1)
    check(0 < len(data) <= limit, 'unexpected download size')
    return data


def verify_index(source, entry, raw):
    desc = entry['index']
    check(desc['name'] == '/index-v2.json' and desc['size'] == len(raw)
          and desc['sha256'] == hashlib.sha256(raw).hexdigest(), 'wrong index content')
    obj = json.loads(raw)
    check(obj['repo']['address'] == source.url
          and obj['repo']['timestamp'] == entry['timestamp']
          and desc['numPackages'] == len(obj['packages']), 'unexpected index metadata')
    return obj['packages']


def download_index(source, offline=None):
    if offline:
        stem = offline / urllib.parse.urlsplit(source.url).hostname
        jar = Path(str(stem) + '.jar').read_bytes()
    else:
        jar = fetch(source.url + '/entry.jar', 1024 * 1024)
    entry = verify_entry(jar, source.pin)
    if offline:
        data = Path(str(stem) + '.json').read_bytes()
    else:
        now = int(time.time() * 1000)
        check(-86400000 <= now - entry['timestamp'] < 45 * 86400000, 'stale signed entry')
        data = fetch(source.url + '/index-v2.json', 256 * 1024 * 1024)
    print(source.label, entry['timestamp'], entry['index']['sha256'], flush=True)
    return verify_index(source, entry, data)


def local(value):
    if not isinstance(value, dict):
        return value
    for key in ('ru', 'ru-RU', 'en-US', 'en', 'en-GB'):
        if value.get(key):
            return value[key]
    return next(iter(value.values()), None)


def text(value, limit=500):
    return ' '.join(str(value).split())[:limit] if value else ''


def asset(base, path):
    check(re.fullmatch(r'/[^?#\\%\x00-\x1f]+', path)
          and not any(s in ('', '.', '..') for s in path[1:].split('/')), 'unsafe asset path')
    return base + urllib.parse.quote(path, safe='/=-._~')


def select(versions, preferred):
    candidates = []
    for key, v in versions.items():
        f, m = v['file'], v['manifest']
        abis, sdk = m.get('nativecode') or [], m.get('usesSdk') or {}
        signers = m.get('signer', {}).get('sha256', [])
        if (v.get('releaseChannels') or SKIP.intersection(v.get('antiFeatures', {}))
                or not f['name'].endswith('.apk') or (abis and SUPPORTED_ABIS.isdisjoint(abis))
                or sdk.get('targetSdkVersion', 0) < 24 or m.get('maxSdkVersion', 999) < 26
                or len(signers) != 1 or not HEX.fullmatch(signers[0])
                or m.get('versionCode', 0) <= 0):
            continue
        check(key == f['sha256'] and HEX.fullmatch(key) and f['size'] > 0, 'bad APK metadata')
        # A newer 32-bit or x86-only build must not displace a usable ARM64 APK.
        rank = (not abis or 'arm64-v8a' in abis, m['versionCode'],
                signers[0] == preferred, v['added'], key)
        candidates.append((rank, v))
    return max(candidates)[1] if candidates else None


def records(source, packages):
    for package in sorted(packages):
        # Some projects distribute previews under a separate ID with no releaseChannels.
        if package in source.preview_ids:
            continue
        metadata = packages[package]['metadata']
        name = text(local(metadata.get('name')), 120)
        if not PACKAGE.fullmatch(package) or not name:
            continue
        v = select(packages[package]['versions'], metadata.get('preferredSigner'))
        if not v:
            continue
        f, m = v['file'], v['manifest']
        sdk = m['usesSdk']
        categories = [c for c in metadata.get('categories', []) if c != source.label]
        url = source.pages + package if source.pages else next(
            (metadata[k] for k in ('webSite', 'sourceCode')
             if metadata.get(k, '').startswith('https://')), source.fallback or source.url + '/')
        # Both UntrackMe editions still list a removed wiki page.
        if source.label == 'Fedilab' and url == 'https://fedilab.app/wiki/nitterizeme/':
            url = 'https://codeberg.org/tom79/UntrackMe'
        row = dict(id=package, name=name, summary=text(local(metadata.get('summary'))),
                   source=source.label, category=next(iter(categories), ''), url=url,
                   apk=asset(source.url, f['name']), sha256=f['sha256'], bytes=f['size'],
                   version=text(m.get('versionName'), 100), code=m['versionCode'],
                   minSdk=sdk.get('minSdkVersion'), targetSdk=sdk['targetSdkVersion'],
                   maxSdk=m.get('maxSdkVersion'), updated=metadata.get('lastUpdated') or v['added'],
                   license=text(metadata.get('license')), author=text(metadata.get('authorName')),
                   signer=m['signer']['sha256'][0], abi=','.join(m.get('nativecode') or []))
        icon = local(metadata.get('icon'))
        if icon and icon.get('name'):
            row['icon'] = asset(source.url, icon['name'])
        yield {k: v for k, v in row.items() if v not in (None, '')}


def build(output, offline=None):
    counts, packages = collections.Counter(), set()
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        path = Path(temp) / 'data.gz'
        with path.open('wb') as stream, gzip.GzipFile(
                filename='', fileobj=stream, mode='wb', mtime=0) as writer:
            for source in SOURCES:
                for row in records(source, download_index(source, offline)):
                    counts[source.label] += 1
                    packages.add(row['id'])
                    writer.write((json.dumps(row, ensure_ascii=False, separators=(',', ':'))
                                  + '\n').encode())
                check(counts[source.label] > 0, 'empty repository')
        path.replace(output)
    print(dict(counts), 'unique packages:', len(packages))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT)
    parser.add_argument('--offline', type=Path,
                        help='Directory of already fetched <host>.jar and <host>.json pairs. '
                             'Skips the freshness window only, still verifies all signatures.')
    args = parser.parse_args()
    build(args.output, args.offline)
