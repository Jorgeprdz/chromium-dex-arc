#!/usr/bin/env python3
"""Reuse the historical artifact format with an exact M159 Java checkpoint identity."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
REPO = "Jorgeprdz/chromium-dex-arc"
ARTIFACT = "archium-m159-java-checkpoint"
SPACE_RESERVE = 2 * 1024**3
SPEC = importlib.util.spec_from_file_location("archium_checkpoint", ROOT / "scripts/archium-checkpoint.py")
checkpoint = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checkpoint)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git_head(path):
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def identity(workspace):
    lock = json.loads((ROOT / "config/archium2-upstream.json").read_text())
    return {
        "schema": 2,
        "workspace": str(workspace.resolve()),
        "commit": git_head(ROOT),
        "revision": lock["revision"],
        "depot_tools": lock["depot_tools_revision"],
        "gn_args_sha256": digest(ROOT / "config/archium2-args.gn"),
        "manifest_sha256": digest(ROOT / "patches/archium2/manifest.json"),
        "abi": "arm64-v8a",
        "runner_os": os.environ["ImageOS"],
        "runner_image_version": os.environ["ImageVersion"],
    }


def prepared_identity(workspace):
    checkout = workspace / "checkout/src"
    if not (workspace / "READY").is_file():
        raise ValueError("Checkpoint has no completed sync and hooks")
    return {
        "deps_sha256": digest(checkout / "DEPS"),
        "chromium_head": git_head(checkout),
        "depot_tools_head": git_head(workspace / "depot_tools"),
        "toolchain_sha256": {
            name: digest(checkout / name)
            for name in (
                "buildtools/linux64/gn",
                "third_party/jdk/current/bin/javac",
                "third_party/siso/cipd/siso",
                "third_party/android_sdk/public/platforms/android-37.2/android.jar",
                "third_party/llvm-build/Release+Asserts/bin/clang",
                "third_party/android_toolchain/ndk/toolchains/llvm/prebuilt/linux-x86_64/"
                "sysroot/usr/include/android/api-level.h",
            )
        },
    }


def gh_api(path):
    return json.loads(subprocess.check_output(["gh", "api", path]))


def download(run, name, destination):
    subprocess.run(
        ["gh", "run", "download", run, "--repo", REPO, "--name", name, "--dir", str(destination)],
        check=True,
    )


# Only this verified parent may cross commits. Keep GN's absolute output path.
PARENT_RUN = "51078653677"
PARENT_SHA = "561569c5968d8b843ee7193e109b04e6617e69e4"
OUTPUT_SHA = "f79867ed9ca6864f003c50c19eb45cbab15442b1"
PARENT_RECEIPT = "92e23a1b6070df98844bf34a2b6d2f3f289795b18fa2b3edd566329e36bf7282"
OLD_PATCHES = "c5ab4ef6d44bc9f52a53f616f0925276c40a07e20cca4399721b781dfb1ab0d1"
NEW_PATCHES = "672a866e88d436d43d6b66e0230f9d6a5cfbe51ceb57ab542b342d421f9e394f"


def transition(workspace, current):
    build = workspace / "checkout/src/out" / ("Archium2-" + OUTPUT_SHA)
    receipt = build / "ARCHIUM2-INPUTS.json"
    inputs = json.loads(receipt.read_text())
    if (inputs["archium"], inputs["manifest_sha256"], current["manifest_sha256"]) != (
        PARENT_SHA, OLD_PATCHES, NEW_PATCHES
    ):
        raise ValueError("Unexpected verification transition")
    subprocess.run(["git", "diff", "--exit-code", "--quiet", PARENT_SHA, "HEAD", "--",
                    "patches", "config", "assets", "scripts/integrate-archium-portal.py",
                    ":(exclude)patches/archium2/manifest.json",
                    ":(exclude)patches/archium2/96-phone-overlay.patch",
                    ":(exclude)patches/archium2/97-site-reveal-glass.patch",
                    ":(exclude)patches/archium2/98-adaway-hosts.patch",
                    ":(exclude)patches/archium2/99-phone-reveal-polish.patch"], cwd=ROOT, check=True)
    manifest = json.loads((ROOT / "patches/archium2/manifest.json").read_text())
    old = json.loads(subprocess.check_output(
        ["git", "show", PARENT_SHA + ":patches/archium2/manifest.json"], cwd=ROOT))
    additions = manifest["modules"][len(old["modules"]):]
    manifest["modules"] = manifest["modules"][:len(old["modules"])]
    names = ["96-phone-overlay.patch", "97-site-reveal-glass.patch", "98-adaway-hosts.patch", "99-phone-reveal-polish.patch"]
    if manifest != old or [module["patch"] for module in additions] != names:
        raise ValueError("Unexpected modules in checkpoint transition")
    source = workspace / "checkout/src"
    for module in additions:
        patch = ROOT / "patches/archium2" / module["patch"]
        if digest(patch) != module["sha256"]:
            raise ValueError(f"Patch digest mismatch: {patch.name}")
        for name, hashes in module["files"].items():
            target = source / name
            if target.is_symlink() or (digest(target) if target.exists() else None) != hashes["before"]:
                raise ValueError(f"Incompatible checkpoint input: {name}")
        subprocess.run(["git", "apply", str(patch)], cwd=source, check=True)
        for name, hashes in module["files"].items():
            if digest(source / name) != hashes["after"]:
                raise ValueError(f"Patched output mismatch: {name}")
    inputs.update(archium=current["commit"], manifest_sha256=NEW_PATCHES)
    # jq formatting is also used by the build's byte-for-byte input gate.
    receipt.write_bytes(subprocess.check_output(["jq", "."], input=json.dumps(inputs).encode()))
    (workspace / "ARCHIUM2-OUTPUT-ID").write_text(OUTPUT_SHA)
    print("M159_PHONE_OVERLAY_TRANSITION=PASS", flush=True)


def native_state(workspace, commit):
    marker = workspace / "ARCHIUM2-OUTPUT-ID"
    if marker.exists():
        if marker.read_text() != OUTPUT_SHA:
            raise ValueError("Unknown Ninja output path")
        commit = OUTPUT_SHA
    build = workspace / "checkout/src/out" / ("Archium2-" + commit)
    names = ("args.gn", "ARCHIUM2-INPUTS.json", ".ninja_log", ".ninja_deps", "build.ninja")
    return {"files": {name: digest(build / name) for name in names},
            "objects": sum(1 for _ in build.rglob("*.o"))}


def pack(workspace, folder, run, native=False):
    expected = identity(workspace)
    prepared = prepared_identity(workspace)
    if prepared["chromium_head"] != expected["revision"] or prepared["depot_tools_head"] != expected["depot_tools"]:
        raise ValueError("Checkpoint toolchain or Chromium pin mismatch")
    size = int(subprocess.check_output(
        ["du", "--apparent-size", "-sB1", str(workspace)], text=True
    ).split()[0])
    # Preserve free disk for continued work and for archive metadata.
    if not native and size + SPACE_RESERVE > shutil.disk_usage(folder.parent).free:
        print("CHECKPOINT=NOT_STAGED (insufficient staging space)")
        return
    header = {**expected, "prepared": prepared, "stage": "chrome-java-and-jni", "unpacked_bytes": size}
    if native:
        info = native_state(workspace, expected["commit"])
        prior = Path(os.environ["OUT"]) / "RESTORED-CHECKPOINT.json"
        old = json.loads(prior.read_text()).get("native", {}) if prior.exists() else {}
        if info["objects"] <= old.get("objects", 0) and not (prior.parent / "native-complete").exists():
            raise ValueError("No new native objects; inspect logs before another dispatch")
        header.update(stage="native", native=info, parent=os.getenv("PARENT_RUN", ""),
                      target="libchrome", linked=(prior.parent / "native-complete").exists())
    checkpoint.pack_actions(
        workspace, f"{ARTIFACT}-{run}", folder / "payload", checkpoint_identity=header
    )
    manifest = folder / "metadata/checkpoint.json"
    manifest.parent.mkdir()
    shutil.copyfile(folder / "payload/group-00/checkpoint.json", manifest)
    print(f"CHECKPOINT_MANIFEST_SHA256={digest(manifest)}")


def restore(workspace, folder, run, expected_sha):
    if not re.fullmatch("[0-9a-f]{64}", expected_sha):
        raise ValueError("Supply the exact published checkpoint manifest SHA-256")
    expected = identity(workspace)
    migrate = run == PARENT_RUN and expected["commit"] != PARENT_SHA
    if migrate:
        parent = subprocess.check_output(["git", "rev-parse", "HEAD^"], cwd=ROOT, text=True).strip()
        base = subprocess.check_output(["git", "rev-parse", "HEAD~5"], cwd=ROOT, text=True).strip()
        if (parent, base, expected_sha, expected["manifest_sha256"]) != (
                "2f367267ea85cfa81325fb1b0dafb589b6eab1ec", PARENT_SHA, PARENT_RECEIPT, NEW_PATCHES):
            raise ValueError("Unapproved checkpoint transition")
        expected = {**expected, "commit": PARENT_SHA, "manifest_sha256": OLD_PATCHES}
    endpoint = f"repos/{REPO}/actions/runs/{run}"
    source = gh_api(endpoint)
    for _ in range(30):
        if source.get("status") == "completed":
            break
        time.sleep(5)
        source = gh_api(endpoint)
    if (source.get("head_sha"), source.get("event"), source.get("status"), source.get("head_branch")) != (
        expected["commit"], "workflow_dispatch", "completed", "feat/archium-2-mobile"
    ) or source.get("path", "").split("@", 1)[0] not in (
        ".github/workflows/archium2-m159-java.yml", ".github/workflows/runner-probe.yml"
    ):
        raise ValueError("Incompatible checkpoint source run")
    products = {
        x["name"]: x for x in gh_api(endpoint + "/artifacts?per_page=100")["artifacts"]
        if not x["expired"]
    }
    if not 0 < products[f"{ARTIFACT}-manifest"]["size_in_bytes"] <= 65536:
        raise ValueError("Unbounded checkpoint manifest")
    download(run, f"{ARTIFACT}-manifest", folder / "metadata")
    manifest = folder / "metadata/checkpoint.json"
    if digest(manifest) != expected_sha:
        raise ValueError("Checkpoint manifest SHA-256 mismatch")
    data = json.loads(manifest.read_text())
    token = f"{ARTIFACT}-{run}"
    stage = data.get("stage")
    if stage not in ("native", "chrome-java-and-jni"):
        raise ValueError("Unknown checkpoint stage")
    checkpoint.validate_manifest(data, {**expected, "tag": token, "stage": stage})
    compressed = sum(part["bytes"] for part in data["parts"])
    payload_size = products[f"{ARTIFACT}-payload"]["size_in_bytes"]
    if not 0 < compressed <= checkpoint.CHUNK_BYTES * checkpoint.MAX_CHUNKS or not compressed <= payload_size <= compressed + 1024**2:
        raise ValueError("Unexpected checkpoint payload size")
    size = data.get("unpacked_bytes")
    if type(size) is not int or size < 1 or max(size + payload_size, 2 * payload_size) + SPACE_RESERVE > shutil.disk_usage(workspace).free:
        raise ValueError("Insufficient disk space for verified checkpoint restore")
    download(run, f"{ARTIFACT}-payload", folder / "payload")
    flat = folder / "restore"
    flat.mkdir()
    shutil.copyfile(manifest, flat / "checkpoint.json")
    for number, part in enumerate(data["parts"]):
        relative = Path(f"group-{number // checkpoint.GROUP_SIZE:02d}") / part["name"]
        path = folder / "payload" / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError("Missing checkpoint part")
        path.rename(flat / path.name)
    checkpoint.restore_actions(workspace, token, flat, checkpoint_identity=expected)
    if prepared_identity(workspace) != data["prepared"]:
        raise ValueError("Restored toolchain or DEPS identity differs from checkpoint")
    if stage == "native" and native_state(workspace, expected["commit"]) != data["native"]:
        raise ValueError("Ninja state differs after extraction")
    if migrate:
        transition(workspace, identity(workspace))
    shutil.copyfile(manifest, folder.parent / "RESTORED-CHECKPOINT.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["pack", "restore"])
    parser.add_argument("workspace", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--run", required=True)
    parser.add_argument("--sha256", default="")
    args = parser.parse_args()
    if (os.environ.get("GITHUB_ACTIONS"), os.environ.get("GITHUB_REPOSITORY")) != ("true", REPO):
        raise SystemExit("Use only in the dedicated GitHub Actions job")
    if not re.fullmatch("[1-9][0-9]*", args.run):
        parser.error("Invalid checkpoint run ID")
    if args.mode == "pack":
        pack(args.workspace, args.folder, args.run, args.native)
    else:
        restore(args.workspace, args.folder, args.run, args.sha256)


if __name__ == "__main__":
    main()
