import runpy
import unittest
from pathlib import Path

verify = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/verify-m159-launcher.py"))["verify"]
BADGE = "application-label:'Archium'"
TREE = """E: manifest
    E: application
      A: android:label(0x01010001)=@0x7f1403ed
        E: activity
          A: android:name(0x01010003)="Browser"
        E: activity-alias
          A: android:name(0x01010003)="Main"
          A: android:exported(0x01010010)=true
          A: android:targetActivity(0x01010202)="Browser"
            E: intent-filter
                E: action
                  A: android:name(0x01010003)="android.intent.action.MAIN"
                E: category
                  A: android:name(0x01010003)="android.intent.category.LAUNCHER"
"""


class LauncherTest(unittest.TestCase):
    def test_inherited_alias(self):
        self.assertEqual(verify(TREE, BADGE)[0]["target"], "Browser")

    def test_missing_or_invalid_target(self):
        for change in ('LAUNCHER', 'MAIN', 'targetActivity', 'exported', '=true'):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify(TREE.replace(change, 'invalid'), BADGE)

    def test_split_filters(self):
        with self.assertRaises(ValueError):
            verify(TREE.replace('                E: category', '            E: intent-filter\n                E: category'), BADGE)

    def test_incorrect_label(self):
        with self.assertRaises(ValueError):
            verify(TREE.replace('        E: activity-alias','        E: activity-alias\n          A: android:label="Other"'), BADGE)
        with self.assertRaises(ValueError):
            verify(TREE, BADGE+"\nlaunchable-activity: name='Main' label='Other'")
        with self.assertRaises(ValueError):
            verify(TREE, "application-label:'Chromium'")
