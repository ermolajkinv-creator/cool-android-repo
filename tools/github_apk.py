#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Inspect a signed, standalone Android APK offline. Requires Android SDK build tools."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess


def _run(tool, *args):
    binary = shutil.which(tool)
    if not binary and os.getenv('ANDROID_HOME'):
        binary = Path(os.environ['ANDROID_HOME']) / 'build-tools' / '35.0.0' / tool
    if not binary:
        raise FileNotFoundError(f'{tool} is required in PATH or Android SDK Build Tools 35.0.0')
    try:
        return subprocess.run([binary, *args], check=True, capture_output=True,
                              encoding='utf-8', timeout=300).stdout
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f'{tool} could not verify or read the APK') from exc


def _signer(output):
    counts = re.findall(r'^Number of signers: (\d+)$', output, re.M)
    certs = re.findall(r'^Signer #(\d+) certificate SHA-256 digest: ([a-fA-F0-9]{64})$',
                       output, re.M)
    if counts != ['1'] or len(certs) != 1 or certs[0][0] != '1':
        raise ValueError('Expected exactly one verified APK signing certificate')
    return certs[0][1].lower()


def _manifest(badging, xml):
    package = re.match(r"package: name='([a-zA-Z][\w]*(?:\.[a-zA-Z][\w]*)+)' "
                       r"versionCode='(\d+)' versionName='([^'\n]*)'(?= |\n|$)",
                       badging, re.ASCII)
    if not package or int(package[2]) < 1:
        raise ValueError('Invalid package or version')
    if (" split=" in badging.splitlines()[0] or
            re.search(r'^\s*A: (?:split=|android:isSplitRequired\([^)]*\)=\(type 0x12\)0x(?!0$))',
                      xml, re.M)):
        raise ValueError('Split APKs are not standalone applications')
    code = int(package[2])
    major = re.search(r'^\s*A: android:versionCodeMajor\([^)]*\)=\(type \w+\)0x(\w+)$', xml, re.M)
    if major:
        code += int(major[1], 16) << 32
    if code > (1 << 53) - 1:
        raise ValueError('Version code exceeds the precision of the store UI')
    label = re.search(r"^application-label:'(.*)'$", badging, re.M)
    if not label:
        # aapt omits application-label when the manifest uses a literal string.
        label = re.search(r'^\s*A: android:label\([^)]*\)="(.*?)" \(Raw:', xml, re.M)
    info = dict(id=package[1], code=code, version=package[3] or str(code),
                name=(label[1].strip() if label else '') or package[1])
    for key, tag in [('minSdk', 'sdkVersion'), ('targetSdk', 'targetSdkVersion'),
                     ('maxSdk', 'maxSdkVersion')]:
        values = re.findall(rf"^{tag}:(.*)$", badging, re.M)
        if values:
            if len(values) != 1 or not re.fullmatch(r"'[1-9]\d*'", values[0]):
                raise ValueError(f'Unsupported {tag}')
            info[key] = int(values[0][1:-1])
    info.setdefault('minSdk', 1)
    info.setdefault('targetSdk', info['minSdk'])
    abi = re.search(r'^native-code:(.*)$', badging, re.M)
    if abi:
        if not re.fullmatch(r"(?:\s+'[\w-]+')+\s*", abi[1], re.ASCII):
            raise ValueError('Invalid native ABIs')
        info['abi'] = ','.join(re.findall(r"'([\w-]+)'", abi[1]))
    return info


def inspect_apk(path):
    """Return one flat catalog record with a verified certificate and SHA-256."""
    path = Path(path).resolve(strict=True)
    before = path.stat()
    if not stat.S_ISREG(before.st_mode) or not before.st_size:
        raise ValueError('Expected a non-empty APK file')
    signer = _signer(_run('apksigner', 'verify', '--verbose', '--print-certs', path))
    info = _manifest(_run('aapt', 'dump', 'badging', path),
                     _run('aapt', 'dump', 'xmltree', path, 'AndroidManifest.xml'))
    checksum = hashlib.sha256()
    with path.open('rb') as apk:
        while chunk := apk.read(1024 * 1024):
            checksum.update(chunk)
    after = path.stat()
    if (not os.path.samestat(before, after) or before.st_size != after.st_size
            or before.st_ctime_ns != after.st_ctime_ns):
        raise ValueError('APK changed during inspection')
    return dict(info, signer=signer, bytes=after.st_size, sha256=checksum.hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_apk(args.apk), ensure_ascii=False))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
