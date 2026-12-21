"""Real AAPT2 name collapse and path optimization preserve Portal verification.

This is a resource fixture with a synthetic manifest; Chromium merge is a distinct CI gate.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))


class OptimizedAliasTest(unittest.TestCase):
    def test_m159_optimizer_patch_matches_approved_portal_config(self):
        manifest = json.loads((ROOT / "patches/archium2/manifest.json").read_text())
        path = "chrome/android/aapt2.config"
        hashes = next(m["files"][path] for m in manifest["modules"] if path in m["files"])
        for key, source in (("before", ".source-reference"), ("after", ".source-modified")):
            self.assertEqual(hashes[key], hashlib.sha256((ROOT / source / path).read_bytes()).hexdigest())
        self.assertIn("drawable/themed_app_icon#no_collapse",
                      (ROOT / ".source-modified" / path).read_text().splitlines())

    def test_pinned_upstream_config_reproduces_missing_themed_alias(self):
        aapt2 = os.environ.get('ARCHIUM_TEST_AAPT2') or shutil.which('aapt2')
        android = os.environ.get('ARCHIUM_TEST_ANDROID_JAR')
        self.assertTrue(aapt2 and android, 'Genuine AAPT2 and Android SDK required')
        spec = importlib.util.spec_from_file_location('fixture', ROOT / 'scripts/check_portal_aapt2_fixture.py')
        fixture = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture)
        with self.assertRaisesRegex(ValueError, 'missing registered launcher resources: drawable/themed_app_icon'):
            fixture.run_aapt2_fixture(Path(android), Path(aapt2), optimize=True,
                                     resource_config=ROOT / '.source-reference/chrome/android/aapt2.config')

    def test_real_aapt2_shortened_alias_and_foreign_manifest_rejection(self):
        aapt2 = os.environ.get('ARCHIUM_TEST_AAPT2') or shutil.which('aapt2')
        android = os.environ.get('ARCHIUM_TEST_ANDROID_JAR')
        self.assertTrue(aapt2 and android, 'Genuine AAPT2 and Android SDK are required for resource regression')
        spec = importlib.util.spec_from_file_location('fixture', ROOT / 'scripts/check_portal_aapt2_fixture.py')
        fixture = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture)
        fixture.run_aapt2_fixture(Path(android), Path(aapt2), optimize=True, verify_negative=True)
        fixture.run_aapt2_fixture(Path(android), Path(aapt2), optimize=True,
                                 verify_negative=True, chromium_images=True)
