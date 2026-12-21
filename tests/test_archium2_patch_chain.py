"""Sparse preflight for dependent modules that modify the same Chromium file."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "mobile_patches", ROOT / "scripts/archium2-mobile-patches.py"
)
mobile = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mobile)


def digest(data):
    return hashlib.sha256(data).hexdigest()


class PatchChainTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        self.source = root / "source"
        self.source.mkdir()
        (self.source / "file").write_bytes(b"upstream\n")
        self.patches = root / "patches"
        self.patches.mkdir()
        replacement = patch.object(mobile, "PATCHES", self.patches)
        replacement.start()
        self.addCleanup(replacement.stop)
        self.manifest = {
            "modules": [
                self.module("first.patch", b"upstream", b"first"),
                self.module("second.patch", b"first", b"second", ["first.patch"]),
            ]
        }

    def module(self, name, before, after, requires=None):
        data = b"diff --git a/file b/file\n--- a/file\n+++ b/file\n@@ -1 +1 @@\n"
        data += b"-" + before + b"\n+" + after + b"\n"
        (self.patches / name).write_bytes(data)
        return {
            "patch": name,
            "sha256": digest(data),
            "requires": requires or [],
            "files": {"file": {"before": digest(before + b"\n"), "after": digest(after + b"\n")}},
        }

    def test_checks_intermediate_preimages_and_postimages(self):
        combined = mobile.checked_patches(self.manifest, self.source)
        self.assertEqual(b"upstream\n", (self.source / "file").read_bytes())
        subprocess.run(["git", "apply", "-"], cwd=self.source, input=combined, check=True)
        self.assertEqual(b"second\n", (self.source / "file").read_bytes())

    def initialize_checkout(self):
        subprocess.run(["git", "init", "-q"], cwd=self.source, check=True)
        subprocess.run(["git", "add", "file"], cwd=self.source, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com",
             "commit", "-qm", "Pinned source"], cwd=self.source, check=True,
        )
        self.manifest["revision"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.source, text=True
        ).strip()

    def test_apply_can_resume_after_verified_patches(self):
        self.initialize_checkout()
        mobile.apply_patches(self.manifest, self.source)
        mobile.apply_patches(self.manifest, self.source)
        self.assertEqual(b"second\n", (self.source / "file").read_bytes())

    def test_resume_rejects_unrecognized_worktree(self):
        self.initialize_checkout()
        (self.source / "file").write_bytes(b"first\n")
        with self.assertRaises(ValueError):
            mobile.apply_patches(self.manifest, self.source)
        self.assertEqual(b"first\n", (self.source / "file").read_bytes())

    def test_resume_rechecks_patch_bytes(self):
        self.initialize_checkout()
        mobile.apply_patches(self.manifest, self.source)
        (self.patches / "first.patch").write_bytes(b"invalid")
        with self.assertRaisesRegex(ValueError, "Unexpected patch bytes"):
            mobile.apply_patches(self.manifest, self.source)

    def test_rejects_wrong_intermediate_preimage(self):
        self.manifest["modules"][1]["files"]["file"]["before"] = digest(b"upstream\n")
        with self.assertRaisesRegex(ValueError, "second.patch: Unexpected preimage"):
            mobile.checked_patches(self.manifest, self.source)

    def test_rejects_dependency_out_of_order(self):
        self.manifest["modules"].reverse()
        with self.assertRaisesRegex(ValueError, "dependencies"):
            mobile.checked_patches(self.manifest, self.source)


if __name__ == "__main__":
    unittest.main()
