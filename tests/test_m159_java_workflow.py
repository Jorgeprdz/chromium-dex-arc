"""Host tests for pre-sync gating and monitor output, without dispatching GitHub Actions."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class JavaWorkflowTest(unittest.TestCase):
    def run_retry_fixture(self, messages):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            pause = work / "sleep"
            pause.write_text("#!/bin/sh\nexit 0\n")
            pause.chmod(0o755)
            attempt = work / "attempt"
            command = (
                'import json, pathlib, sys; p = pathlib.Path(sys.argv[1]); '
                'index = int(p.read_text()) if p.exists() else 0; '
                'p.write_text(str(index + 1)); '
                'message = json.loads(sys.argv[2])[index]; '
                'print(message or "success"); sys.exit(7 if message else 0)'
            )
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/retry-archium-network.sh"),
                 str(work / "stage.log"), "python3", "-c", command,
                 str(attempt), json.dumps(messages)],
                env={**os.environ, "PATH": f"{work}:{os.environ['PATH']}"},
                capture_output=True, text=True, timeout=10,
            )
            log_path = work / "stage.log"
            return result, (attempt.read_text() if attempt.exists() else "0"), (
                log_path.read_text() if log_path.exists() else ""
            )

    def test_transient_download_failure_retries_and_recovers(self):
        result, attempts, log = self.run_retry_fixture(
            ["fatal: HTTP 429 Too Many Requests", "Connection reset by peer", None]
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(attempts, "3")
        self.assertIn("HTTP 429", log)
        self.assertIn("success", log)

    def test_transient_failure_stops_after_two_retries(self):
        result, attempts, _ = self.run_retry_fixture(["HTTP 503 Service Unavailable"] * 3)
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(attempts, "3")

    def test_permanent_failure_stops_before_retry(self):
        result, attempts, _ = self.run_retry_fixture(
            ["HTTP 429 Too Many Requests\nfatal: No space left on device"]
        )
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(attempts, "1")

    def test_unhosted_capacity_check_stops_before_cleanup_or_sync(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            env = {**os.environ, "RUNNER_ENVIRONMENT": "self-hosted"}
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/prepare-archium2-m159.sh"), "capacity",
                 str(temporary / "work"), str(temporary / "diagnostics")],
                env=env, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((temporary / "work/depot_tools").exists())
            self.assertFalse((temporary / "diagnostics/capacity.json").exists())

    def test_m159_checkpoint_rejects_m157_identity_before_extraction(self):
        spec = importlib.util.spec_from_file_location(
            "packer", ROOT / "scripts/archium-checkpoint.py"
        )
        packer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(packer)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "work"
            workspace.mkdir()
            (workspace / "compiled").write_bytes(b"fixture")
            identity = {"schema": 2, "revision": "m159", "workspace": str(workspace)}
            payload = root / "payload"
            with patch.object(packer, "CHUNK_BYTES", 128):
                packer.pack_actions(workspace, "m159", payload, checkpoint_identity=identity)
                (workspace / "compiled").unlink()
                flat = root / "restore"
                flat.mkdir()
                for file in payload.glob("group-*/*"):
                    file.rename(flat / file.name)
                with self.assertRaisesRegex(ValueError, "Incompatible checkpoint"):
                    packer.restore_actions(
                        workspace, "m159", flat, checkpoint_identity={**identity, "revision": "m157"}
                    )
                self.assertFalse(list(workspace.iterdir()))
                packer.restore_actions(workspace, "m159", flat, checkpoint_identity=identity)
            self.assertEqual((workspace / "compiled").read_bytes(), b"fixture")

    def test_monitor_rejects_non_numeric_run(self):
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/monitor-archium-run.sh"), "123-456"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Run ID", result.stderr)

    def test_completed_monitor_writes_readable_report(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            gh = temporary / "gh"
            gh.write_text("""#!/bin/bash
case "$1 $2" in
  'auth status') exit 0 ;;
  'api repos/Jorgeprdz/chromium-dex-arc/actions/runs/123')
    if [[ "$*" == *--jq* ]]; then
      printf '123\tarchium2-m159-java.yml\tfeat/archium-2-mobile\tabcdef0123456789abcdef0123456789abcdef01\tworkflow_dispatch\tcompleted\tfailure\thttps://github.com/Jorgeprdz/chromium-dex-arc/actions/runs/123\t87\n'
    else
      printf '{"id":123,"status":"completed","conclusion":"failure"}\n'
    fi ;;
  'api repos/Jorgeprdz/chromium-dex-arc/actions/runs/123/jobs?per_page=100')
    jobs='{"jobs":[{"name":"Java","conclusion":"failure","steps":[{"number":4,"name":"Capacity gate","conclusion":"failure"}]},{"name":"Inventory","conclusion":"skipped","steps":null}]}'
    if [[ "$*" == *--jq* ]]; then
      printf '%s\n' "$jobs" | jq -r "${!#}"
    else
      printf '%s\n' "$jobs"
    fi ;;
  'api repos/Jorgeprdz/chromium-dex-arc/actions/runs/123/artifacts?per_page=100')
    printf '{"artifacts":[]}\n' ;;
  'run view') printf 'failure: ghp_abcdefghijklmnopqrstuvwxyz123456\n' ;;
  *) exit 91 ;;
esac
""")
            gh.chmod(0o755)
            uname = temporary / "uname"
            uname.write_text("#!/bin/sh\nprintf 'Darwin\n'\n")
            uname.chmod(0o755)
            notification = temporary / "notification"
            osascript = temporary / "osascript"
            osascript.write_text(
                '#!/bin/sh\ncat > /dev/null\nprintf "%s\n" "$@" > "$NOTIFICATION_RECEIPT"\n'
            )
            osascript.chmod(0o755)
            env = {**os.environ, "PATH": f"{temporary}:{os.environ['PATH']}",
                   "ARCHIUM_REPORT_DIR": str(temporary), "CLICOLOR_FORCE": "1",
                   "NO_COLOR": "", "ARCHIUM_NOTIFY": "1",
                   "NOTIFICATION_RECEIPT": str(notification)}
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/monitor-archium-run.sh"), "123"],
                env=env, capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("\x1b[31m", result.stdout)
            self.assertEqual(notification.read_text().splitlines(), ["-", "FAILURE", "123"])
            self.assertIn("Java: FAILURE", result.stdout)
            self.assertIn("4. Capacity gate: FAILURE", result.stdout)
            self.assertIn("Inventory: SKIPPED", result.stdout)
            with ZipFile(temporary / "ARCHIUM-M159-RUN-123.zip") as report:
                self.assertIsNone(report.testzip())
                self.assertTrue({"run.json", "jobs.json", "summary.txt", "failed-jobs.log",
                                 "artifacts.json", "identity.json", "SHA256SUMS"} <= set(report.namelist()))
                self.assertEqual(json.loads(report.read("identity.json"))["run_id"], 123)
                self.assertNotIn(b"\x1b", report.read("summary.txt"))
                self.assertIn(b"[REDACTED]", report.read("failed-jobs.log"))
                self.assertNotIn(b"ghp_", report.read("failed-jobs.log"))

            gh.write_text(gh.read_text().replace("failure", "success"))
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/monitor-archium-run.sh"), "123"],
                env=env, capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("\x1b[32m", result.stdout)
            self.assertEqual(notification.read_text().splitlines(), ["-", "SUCCESS", "123"])
            with ZipFile(temporary / "ARCHIUM-M159-RUN-123.zip") as report:
                self.assertNotIn("failed-jobs.log", report.namelist())


if __name__ == "__main__":
    unittest.main()
