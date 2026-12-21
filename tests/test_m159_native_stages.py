import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/run-archium-m159-native.sh"


class NativeStages(unittest.TestCase):
    def run_slices(self, body, deadline="4102444800"):
        with tempfile.TemporaryDirectory() as root:
            work = Path(root)
            (work / "scripts").mkdir()
            (work / "scripts/run-archium-m159-stage.sh").write_text(body)
            outputs = work / "outputs"
            outputs.touch()
            env = dict(os.environ, ARCHIUM_JOB_DEADLINE=deadline, WORK=root, OUT=root, CHROMIUM_SRC=root,
                       GITHUB_OUTPUT=str(outputs), GITHUB_SHA="expected")
            run = subprocess.run(["bash", SCRIPT], cwd=root, env=env,
                                 capture_output=True, text=True, timeout=4)
            return run.returncode, outputs.read_text(), run.stdout

    def test_four_interrupted_slices_then_complete(self):
        result, pending, log = self.run_slices("""
echo x >> calls
if (( $(wc -l < calls) < 5 )); then exit 124; fi
echo expected > native-complete
""")
        self.assertEqual((result, pending), (0, ""))
        self.assertIn("Native slice 5", log)

    def test_stale_receipt(self):
        self.assertNotEqual(self.run_slices("echo old > native-complete")[0], 0)

    def test_fail_fast(self):
        self.assertEqual(self.run_slices("exit 42")[:2], (42, ""))

    def test_reserve(self):
        self.assertEqual(self.run_slices("exit 42", "0")[:2], (0, "remaining=true\n"))
