#!/usr/bin/env python3
"""Generate or verify ordered Archium 2 patches against their pinned preimages."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
PATCHES = ROOT / "patches/archium2"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def bytes_at(root, name):
    path = root / name
    if not path.resolve().is_relative_to(root) or any(
        parent.is_symlink() for parent in [path, *path.parents] if parent != root
    ):
        raise ValueError(f"Unsafe source path: {name}")
    return path.read_bytes() if path.is_file() else None


def generate(manifest, source, modified):
    for module in manifest["modules"]:
        sections = []
        for name in sorted(module["files"]):
            before = bytes_at(source, name)
            after = bytes_at(modified, name)
            if not after or before == after:
                raise ValueError(f"Missing or unchanged output: {name}")
            if not after.endswith(b"\n") or before is not None and not before.endswith(b"\n"):
                raise ValueError(f"Expected newline-terminated source: {name}")
            module["files"][name] = {
                "before": digest(before) if before is not None else None,
                "after": digest(after),
            }
            sections.append(f"diff --git a/{name} b/{name}\n".encode())
            if before is None:
                sections.append(b"new file mode 100644\n")
            sections.extend(difflib.diff_bytes(
                difflib.unified_diff, (before or b"").splitlines(keepends=True),
                after.splitlines(keepends=True),
                ("/dev/null" if before is None else f"a/{name}").encode(),
                f"b/{name}".encode(),
            ))
        # Git accepts blank context lines without the otherwise optional space.
        data = b"".join(b"\n" if line == b" \n" else line for line in sections)
        (PATCHES / module["patch"]).write_bytes(data)
        module["sha256"] = digest(data)


def fetch_preimages(manifest, source):
    base = f"https://raw.githubusercontent.com/chromium/chromium/{manifest['revision']}/"
    for module in manifest["modules"]:
        for name, hashes in module["files"].items():
            path = Path(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"Unsafe path: {name}")
            try:
                with urlopen(base + name, timeout=30) as response:
                    data = response.read()
            except HTTPError as error:
                if error.code == 404 and hashes["before"] is None:
                    continue
                raise
            if digest(data) != hashes["before"]:
                raise ValueError(f"Unexpected upstream source: {name}")
            destination = source / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)


def checked_patches(manifest, source, *, java_probe=False):
    names = set()
    combined = b""
    with tempfile.TemporaryDirectory(prefix="archium2-patch-check-") as directory:
        scratch = Path(directory).resolve()
        for module in manifest["modules"]:
            data = (PATCHES / module["patch"]).read_bytes()
            if digest(data) != module["sha256"]:
                raise ValueError(f"Unexpected patch bytes: {module['patch']}")
            for name, hashes in module["files"].items():
                path = Path(name)
                if path.is_absolute() or ".." in path.parts or name in names:
                    raise ValueError(f"Unsafe or duplicate path: {name}")
                names.add(name)
                before = bytes_at(source, name)
                if (digest(before) if before is not None else None) != hashes["before"]:
                    raise ValueError(f"Unexpected preimage: {name}")
                if before is not None:
                    fixture = scratch / name
                    fixture.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source / name, fixture)
            combined += data
        subprocess.run(["git", "apply", "-"], cwd=scratch, input=combined, check=True)
        actual = {p.relative_to(scratch).as_posix() for p in scratch.rglob("*") if p.is_file()}
        if actual != names:
            raise ValueError("Applied paths differ from manifest")
        for module in manifest["modules"]:
            for name, hashes in module["files"].items():
                if digest((scratch / name).read_bytes()) != hashes["after"]:
                    raise ValueError(f"Unexpected output: {name}")
        if java_probe:
            implementation = next(scratch.rglob("ArcPhonePullReveal.java"))
            probe = ROOT / "tests/java/archium2/ArcPhonePullRevealProbe.java"
            subprocess.run(["javac", "-d", str(scratch), implementation, probe], check=True)
            subprocess.run(
                ["java", "-cp", scratch, "org.chromium.chrome.browser.ArcPhonePullRevealProbe"],
                check=True,
            )
            print("M159_PULL_REVEAL_JAVA_PROBE=PASS")
    print(f"M159_MOBILE_PATCH_CHECK=PASS modules={len(manifest['modules'])} files={len(names)}")
    return combined


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("--java-probe", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--regenerate-from", type=Path)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    manifest_file = PATCHES / "manifest.json"
    manifest = json.loads(manifest_file.read_text())
    lock = json.loads((ROOT / "config/archium2-upstream.json").read_text())
    if manifest["revision"] != lock["revision"]:
        raise ValueError("Patch manifest does not match the Chromium lock")
    if args.fetch:
        if args.source:
            parser.error("--fetch uses a temporary source directory")
        with tempfile.TemporaryDirectory(prefix="archium2-upstream-") as directory:
            source = Path(directory).resolve()
            fetch_preimages(manifest, source)
            checked_patches(manifest, source, java_probe=args.java_probe)
        return
    if args.source is None:
        parser.error("source is required unless --fetch is used")
    source = args.source.resolve()
    if args.regenerate_from:
        generate(manifest, source, args.regenerate_from.resolve())
        manifest_file.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    patch = checked_patches(manifest, source, java_probe=args.java_probe)
    if args.apply:
        for command, expected in [
            (["--show-toplevel"], str(source)),
            (["HEAD"], lock["revision"]),
        ]:
            actual = subprocess.check_output(["git", "rev-parse", *command],
                                             cwd=source, text=True).strip()
            if actual != expected:
                raise ValueError("Apply requires the exact Chromium checkout")
        subprocess.run(["git", "apply", "-"], cwd=source, input=patch, check=True)


if __name__ == "__main__":
    main()
