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


def upstream_files(manifest):
    files = {}
    for module in manifest["modules"]:
        for name, hashes in module["files"].items():
            path = Path(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"Unsafe path: {name}")
            files.setdefault(name, hashes["before"])
    return files


def generate(manifest, source, modified, selected=None):
    modules = manifest["modules"]
    if selected is None:
        if len(upstream_files(manifest)) != sum(len(m["files"]) for m in modules):
            raise ValueError("Select --module when patches share source paths")
    else:
        names = [module["patch"] for module in modules]
        if selected not in names:
            raise ValueError(f"Unknown module: {selected}")
        index = names.index(selected)
        if index:
            predecessor = {"modules": modules[:index]}
            checked_patches(predecessor, source, output=source)
        modules = [modules[index]]

    for module in modules:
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
    for name, expected in upstream_files(manifest).items():
        try:
            with urlopen(base + name, timeout=30) as response:
                data = response.read()
        except HTTPError as error:
            if error.code == 404 and expected is None:
                continue
            raise
        if digest(data) != expected:
            raise ValueError(f"Unexpected upstream source: {name}")
        destination = source / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)


def checked_patches(manifest, source, *, java_probe=False, output=None):
    originals = upstream_files(manifest)
    staged = set()
    patches = []
    with tempfile.TemporaryDirectory(prefix="archium2-patch-check-") as directory:
        scratch = Path(directory).resolve()
        for name in originals:
            before = bytes_at(source, name)
            if before is not None:
                fixture = scratch / name
                fixture.parent.mkdir(parents=True, exist_ok=True)
                fixture.write_bytes(before)

        for module in manifest["modules"]:
            patch = module["patch"]
            if Path(patch).name != patch or patch in staged:
                raise ValueError(f"Unsafe or duplicate module: {patch}")
            if not set(module.get("requires", [])).issubset(staged):
                raise ValueError(f"{patch}: unsatisfied dependencies")
            data = (PATCHES / patch).read_bytes()
            if digest(data) != module["sha256"]:
                raise ValueError(f"Unexpected patch bytes: {patch}")

            stats = subprocess.check_output(
                ["git", "apply", "--numstat", "-z", "-"], cwd=scratch, input=data
            )
            records = [entry.split(b"\t", 2) for entry in stats.rstrip(b"\0").split(b"\0")]
            if (
                any(len(record) != 3 for record in records)
                or [record[2].decode() for record in records] != sorted(module["files"])
            ):
                raise ValueError(f"{patch}: applied paths differ from manifest")

            for name, hashes in module["files"].items():
                before = bytes_at(scratch, name)
                if (digest(before) if before is not None else None) != hashes["before"]:
                    raise ValueError(f"{patch}: Unexpected preimage: {name}")

            subprocess.run(["git", "apply", "-"], cwd=scratch, input=data, check=True)
            for name, hashes in module["files"].items():
                if digest((scratch / name).read_bytes()) != hashes["after"]:
                    raise ValueError(f"{patch}: Unexpected output: {name}")
            staged.add(patch)
            patches.append(data)

        if java_probe:
            implementation = next(scratch.rglob("ArcPhonePullReveal.java"))
            probe = ROOT / "tests/java/archium2/ArcPhonePullRevealProbe.java"
            subprocess.run(["javac", "-d", str(scratch), implementation, probe], check=True)
            subprocess.run(
                ["java", "-cp", scratch, "org.chromium.chrome.browser.ArcPhonePullRevealProbe"],
                check=True,
            )
            print("M159_PULL_REVEAL_JAVA_PROBE=PASS")
        if output is not None:
            for name in originals:
                destination = output / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(scratch / name, destination)
    print(f"M159_MOBILE_PATCH_CHECK=PASS modules={len(patches)} files={len(originals)}")
    return b"".join(patches)


def apply_patches(manifest, source, *, java_probe=False):
    revision = manifest["revision"]
    for command, expected in [("--show-toplevel", str(source)), ("HEAD", revision)]:
        actual = subprocess.check_output(
            ["git", "rev-parse", command], cwd=source, text=True
        ).strip()
        if actual != expected:
            raise ValueError("Apply requires the exact Chromium checkout")

    final = {
        name: hashes["after"]
        for module in manifest["modules"]
        for name, hashes in module["files"].items()
    }
    current = {}
    for name in upstream_files(manifest):
        data = bytes_at(source, name)
        current[name] = digest(data) if data is not None else None

    if current == final:
        # Recheck the complete chain against Git objects on retry, including intermediate hashes.
        with tempfile.TemporaryDirectory(prefix="archium2-originals-") as directory:
            originals = Path(directory).resolve()
            for name, expected in upstream_files(manifest).items():
                if expected is not None:
                    original = originals / name
                    original.parent.mkdir(parents=True, exist_ok=True)
                    original.write_bytes(subprocess.check_output(
                        ["git", "show", revision + ":" + name], cwd=source
                    ))
            checked_patches(manifest, originals, java_probe=java_probe)
        print("M159_MOBILE_PATCH_APPLY=ALREADY_APPLIED")
        return

    patch = checked_patches(manifest, source, java_probe=java_probe)
    subprocess.run(["git", "apply", "-"], cwd=source, input=patch, check=True)
    print("M159_MOBILE_PATCH_APPLY=APPLIED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("--java-probe", action="store_true")
    parser.add_argument("--module", help="Regenerate one module against its verified predecessors")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--regenerate-from", type=Path)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.module and not args.regenerate_from:
        parser.error("--module requires --regenerate-from")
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
        with tempfile.TemporaryDirectory(prefix="archium2-regenerate-") as directory:
            scratch = Path(directory).resolve()
            for name in upstream_files(manifest):
                before = bytes_at(source, name)
                if before is not None:
                    destination = scratch / name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(before)
            generate(manifest, scratch, args.regenerate_from.resolve(), args.module)
        manifest_file.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    if args.apply:
        apply_patches(manifest, source, java_probe=args.java_probe)
    else:
        checked_patches(manifest, source, java_probe=args.java_probe)


if __name__ == "__main__":
    main()
