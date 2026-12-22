"""Verify the Frost resource fix against the exact modular patch chain."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PATCHES = ROOT / "patches/archium2"
JAVA = "chrome/android/java/src/org/chromium/chrome/browser/arc/ArcPhoneNavigation.java"
XML = "chrome/android/java/res/values/archium_phone_navigation_strings.xml"


class FrostLintTest(unittest.TestCase):
    def test_frost_navigation_resources_and_accessibility(self):
        modules = json.loads((PATCHES / "manifest.json").read_text())["modules"]
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            for module in modules:
                affected = set(module["files"]) & {JAVA, XML}
                if not affected:
                    continue
                patch = PATCHES / module["patch"]
                self.assertEqual(hashlib.sha256(patch.read_bytes()).hexdigest(), module["sha256"])
                for name in affected:
                    before = module["files"][name]["before"]
                    self.assertEqual(
                        hashlib.sha256((source / name).read_bytes()).hexdigest()
                        if (source / name).exists() else None, before)
                subprocess.run(["git", "apply", "--include=" + JAVA, "--include=" + XML,
                                str(patch)], cwd=source, check=True)
                for name in affected:
                    self.assertEqual(hashlib.sha256((source / name).read_bytes()).hexdigest(),
                                     module["files"][name]["after"])
            java = (source / JAVA).read_text()
            names = {element.attrib["name"] for element in ET.parse(source / XML).getroot()}
            references = set(re.findall(r"R\.string\.(arc_phone_\w+)", java))
            self.assertNotIn("arc_phone_home", names)
            self.assertIn("arc_phone_compact_controls", references)
            self.assertIn("arc_phone_expand_controls", references)
            self.assertLessEqual(references, names)
            self.assertIn("button.setContentDescription(hint)", java)
            self.assertIn("button.setTooltipText(hint)", java)


if __name__ == "__main__":
    unittest.main()
