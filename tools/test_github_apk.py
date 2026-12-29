# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline tests of the APK metadata importer with Android SDK Build Tools."""

import tempfile
import unittest
from pathlib import Path

if __package__:
    from . import github_apk as apk
else:
    import github_apk as apk


SAMPLE = Path(__file__).resolve().parents[1] / 'downloads' / 'TerraStore-1.0.0.apk'
PACKAGE = "package: name='dev.terra.test' versionCode='32' versionName='3.2'"
SIGNER = "948324568cfdb94e6a16e18e98e5731fe0e76b6c76b711d141a259b8d0cd82e7"


class GithubApkTests(unittest.TestCase):
    def test_signed_apk_and_spaces_in_path(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'Тест Terra Store (1).apk'
            path.write_bytes(SAMPLE.read_bytes())
            self.assertEqual(apk.inspect_apk(path), {
                'id': 'dev.terra.store', 'version': '1.0.0', 'code': 1,
                'name': 'Terra Store', 'minSdk': 26, 'targetSdk': 35,
                'signer': SIGNER, 'bytes': 12035453,
                'sha256': '22154db27f26d340a2706993d50bfca8d32da70df9ffbd9d7dcf6b1704edd173',
            })

    def test_modified_apk_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'corrupted.apk'
            payload = bytearray(SAMPLE.read_bytes())
            payload[len(payload) // 2] ^= 1
            path.write_bytes(payload)
            with self.assertRaisesRegex(ValueError, 'apksigner'):
                apk.inspect_apk(path)

    def test_abi_and_sdk(self):
        badging = PACKAGE + """
sdkVersion:'26'
targetSdkVersion:'34'
maxSdkVersion:'35'
application-label:'Приложение'
native-code: 'arm64-v8a' 'armeabi-v7a'
"""
        self.assertEqual(apk._manifest(badging, ''), {
            'id': 'dev.terra.test', 'version': '3.2', 'code': 32,
            'name': 'Приложение', 'minSdk': 26, 'targetSdk': 34, 'maxSdk': 35,
            'abi': 'arm64-v8a,armeabi-v7a',
        })

    def test_invalid_packages(self):
        for badging, xml in [
            ('', ''),
            (PACKAGE.replace('dev.terra.test', 'not a package'), ''),
            (PACKAGE + " split='config.arm64_v8a'", ''),
            (PACKAGE + "\nsdkVersion:'VanillaIceCream'", ''),
            (PACKAGE + "\nnative-code: error", ''),
            (PACKAGE, '    A: android:isSplitRequired(0x01010591)=(type 0x12)0xffffffff'),
        ]:
            with self.subTest(badging=badging, xml=xml), self.assertRaises(ValueError):
                apk._manifest(badging, xml)

    def test_absent_or_multiple_signers(self):
        one = f'Signer #1 certificate SHA-256 digest: {SIGNER}\n'
        for output in ['', 'Number of signers: 0', 'Number of signers: 1',
                       'Number of signers: 1\n' + one + one,
                       'Number of signers: 2\n' + one + one.replace('#1', '#2')]:
            with self.subTest(output=output), self.assertRaises(ValueError):
                apk._signer(output)


if __name__ == '__main__':
    unittest.main()
