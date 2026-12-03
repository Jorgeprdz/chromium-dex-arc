#!/usr/bin/env bash
# Build one ARM64 APK from an already synced M159 source checkout.
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
src=$(cd "${1:?Chromium src required}" && pwd)
out=$(mkdir -p "${2:?Artifact directory required}" && cd "$2" && pwd)
cd "$src"
test "$(uname -s):$(uname -m)" = Linux:x86_64
df -h .
test "$(awk '/MemTotal:/ { print $2 }' /proc/meminfo)" -ge 15728640

work=out/Archium2
test ! -e "$work"
python3 "$root/scripts/archium2-mobile-patches.py" "$src" --apply
python3 "$root/scripts/integrate-archium-portal.py" "$src" --archium2
mkdir -p "$work"
cp "$root/config/archium2-args.gn" "$work/args.gn"
gn gen "$work"
gn check "$work" //chrome/android:chrome_public_apk
autoninja -C "$work" chrome_public_apk

sdk="$src/third_party/android_sdk/public/build-tools/37.0.0"
apk="$work/apks/ChromePublic.apk"
expected_package=app.archium.android
"$sdk/aapt2" dump badging "$apk" > "$out/APK-BADGING.txt"
actual_package=$(sed -n "s/^package: name='\([^']*\)'.*/\1/p" "$out/APK-BADGING.txt")
test "$actual_package" = "$expected_package"
expected_version=$(jq -er .version "$root/config/archium2-upstream.json")
actual_version=$(sed -n "s/^package:.* versionName='\([^']*\)'.*/\1/p" "$out/APK-BADGING.txt")
test "$actual_version" = "$expected_version"
grep -Fx "application-label:'Archium'" "$out/APK-BADGING.txt"
awk '/^launchable-activity:/ {
    found = 1
    if ($0 !~ / label=\047(Archium)?\047/) exit 1
} END { if (!found) exit 1 }' "$out/APK-BADGING.txt"
version_code=$(sed -n "s/^package:.* versionCode='\([0-9]*\)'.*/\1/p" "$out/APK-BADGING.txt")
test "$version_code" -gt 808600074
grep -Eq "^native-code:.*'arm64-v8a'" "$out/APK-BADGING.txt"
export JAVA_HOME="$src/third_party/jdk/current"
"$sdk/apksigner" verify --verbose --print-certs "$apk" > "$out/SIGNATURE.txt"
grep -Fx 'Signer #1 certificate SHA-256 digest: 32a2fc74d731105859e5a85df16d95f102d85b22099b8064c5d8915c61dad1e0' "$out/SIGNATURE.txt"

artifact=Archium.apk
cp "$apk" "$out/$artifact"
python3 - "$root" "$src" "$out" <<'PY'
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root, src, out = map(Path, sys.argv[1:])
receipt = {
    "archium": subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip(),
    "chromium": subprocess.check_output(["git", "-C", src, "rev-parse", "HEAD"], text=True).strip(),
    "target": "chrome_public_apk",
    "abi": "arm64-v8a",
    "args_sha256": hashlib.sha256((root / "config/archium2-args.gn").read_bytes()).hexdigest(),
    "manifest_sha256": hashlib.sha256((root / "patches/archium2/manifest.json").read_bytes()).hexdigest(),
}
(out / "BUILD-RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
PY
(cd "$out" && sha256sum "$artifact" APK-BADGING.txt SIGNATURE.txt BUILD-RECEIPT.json > SHA256SUMS)
