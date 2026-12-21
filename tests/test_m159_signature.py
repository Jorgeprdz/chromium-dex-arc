import runpy
import unittest
from pathlib import Path

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'scripts/archium2_signature.py'))
verify = module['verify_report']
CERT = module['CERT']
REPORT = f"""Verified using v2 scheme (APK Signature Scheme v2): true
Number of signers: 1
V2 Signer: certificate SHA-256 digest: {CERT}
"""


class SignatureTest(unittest.TestCase):
    def test_both_sdk_formats(self):
        for title in ('Signer #1', 'V2 Signer:'):
            self.assertEqual(verify(REPORT.replace('V2 Signer:', title)), CERT)

    def test_fail_closed(self):
        for bad in (REPORT.replace(CERT, '0' * 64), REPORT.replace('true', 'false'),
                    REPORT.replace('signers: 1', 'signers: 2'),
                    REPORT.replace('certificate', 'public key'),
                    REPORT.replace('V2 Signer:', 'Signer #2'),
                    REPORT + f'Signer #2 certificate SHA-256 digest: {CERT}\n', ''):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify(bad)
