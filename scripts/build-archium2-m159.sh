#!/usr/bin/env bash
# Build one ARM64 APK from an already synced M159 source checkout.
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
phase=all
case "${1:-}" in
    --setup|--java-only|--java|--native|--package|--verify)
        phase=${1#--}
        shift
        ;;
esac
src=$(cd "${1:?Chromium src required}" && pwd)
out=$(mkdir -p "${2:?Artifact directory required}" && cd "$2" && pwd)
cd "$src"
test "$(uname -s):$(uname -m)" = Linux:x86_64
df -h .
revision=$(jq -er .revision "$root/config/archium2-upstream.json")
test "$(git rev-parse HEAD)" = "$revision"
archium=$(git -C "$root" rev-parse HEAD)
args=$(mktemp)
inputs=$(mktemp)
trap 'rm -f "$args" "$inputs"' EXIT
cat "$root/config/archium2-args.gn" > "$args"
if [[ -n "${CCACHE_DIR:-}" ]]; then
    command -v ccache >/dev/null
    printf '\nuse_siso = false\ncc_wrapper = "ccache"\n' >> "$args"
fi
manifest="$root/patches/archium2/manifest.json"

mkdir -p out
exec 9>out/.archium2-build.lock
flock -n 9
output_id=$archium
if [[ -f ../../ARCHIUM2-OUTPUT-ID ]]; then
    output_id=$(cat ../../ARCHIUM2-OUTPUT-ID)
    test "$output_id" = f79867ed9ca6864f003c50c19eb45cbab15442b1
fi
work="out/Archium2-$output_id"
jq -n --arg archium "$archium" --arg chromium "$revision" \
    --arg args "$(sha256sum "$args" | cut -d ' ' -f1)" \
    --arg manifest "$(sha256sum "$manifest" | cut -d ' ' -f1)" \
    --arg deps "$(sha256sum DEPS | cut -d ' ' -f1)" \
    '{archium:$archium,chromium:$chromium,args_sha256:$args,manifest_sha256:$manifest,deps_sha256:$deps}' \
    > "$inputs"
if [[ -d "$work" ]]; then
    cmp "$inputs" "$work/ARCHIUM2-INPUTS.json"
else
    mkdir "$work"
    cp "$inputs" "$work/ARCHIUM2-INPUTS.json"
fi

run_stage() {
    local name=$1 outcome
    shift
    printf '%s\t%s\tSTART\n' "$(date -u +%FT%TZ)" "$name" | tee -a "$out/BUILD-STAGES.tsv"
    if "$@" 2>&1 | tee -a "$out/$name.log"; then
        printf '%s\t%s\tPASS\n' "$(date -u +%FT%TZ)" "$name" | tee -a "$out/BUILD-STAGES.tsv"
    else
        outcome=$?
        printf '%s\t%s\tFAIL (%d)\n' "$(date -u +%FT%TZ)" "$name" "$outcome" \
            | tee -a "$out/BUILD-STAGES.tsv"
        return "$outcome"
    fi
}

gn="$src/buildtools/linux64/gn"
if [[ "$phase" == all || "$phase" == setup || "$phase" == java-only ]]; then
    run_stage modular-patches python3 "$root/scripts/archium2-mobile-patches.py" "$src" --apply
    run_stage portal python3 "$root/scripts/integrate-archium-portal.py" "$src" --archium2
    if ! cmp -s "$args" "$work/args.gn"; then
        cp "$args" "$work/args.gn"
    fi
    run_stage jdk "$src/third_party/jdk/current/bin/javac" -version
    run_stage gn-gen "$gn" gen "$work" --fail-on-unused-args
    run_stage gn-java-check "$gn" check "$work" //chrome/android:chrome_java
    run_stage gn-jni-check "$gn" check "$work" //chrome/android:chrome_jni_headers
    if [[ "$phase" != java-only ]]; then
        run_stage gn-apk-check "$gn" check "$work" //chrome/android:chrome_public_apk
    fi
    cp "$work/ARCHIUM2-INPUTS.json" "$out/ARCHIUM2-INPUTS.json"
fi
if [[ "$phase" == all || "$phase" == java || "$phase" == java-only ]]; then
    run_stage chrome-jni-headers autoninja -C "$work" chrome_jni_headers
    "$gn" desc "$work" //chrome/android:chrome_jni_headers outputs --format=json > "$out/JNI-OUTPUTS.json"
    run_stage chrome-java autoninja -C "$work" chrome_java
fi
if [[ "$phase" == native ]]; then
    run_stage libchrome autoninja -C "$work" libchrome
    printf '%s\n' "$archium" > "$out/native-complete"
fi
if [[ "$phase" == all || "$phase" == package ]]; then
    run_stage chrome-apk autoninja -C "$work" chrome_public_apk
fi
if [[ "$phase" != all && "$phase" != verify ]]; then
    exit 0
fi
sdk="$src/third_party/android_sdk/public/build-tools/37.0.0"
apk="$work/apks/ChromePublic.apk"
expected_package=app.archium.android
trap 'echo "APK verification failed at line $LINENO: $BASH_COMMAND" >&2' ERR
unzip -tq "$apk"
"$sdk/zipalign" -c -P 16 4 "$apk" > "$out/APK-ALIGNMENT.txt"
"$sdk/aapt2" dump badging "$apk" > "$out/APK-BADGING.txt"
grep -Fx "uses-permission: name='android.permission.CAMERA'" "$out/APK-BADGING.txt"
grep -Fx "uses-permission: name='android.permission.RECORD_AUDIO'" "$out/APK-BADGING.txt"
actual_package=$(sed -n "s/^package: name='\([^']*\)'.*/\1/p" "$out/APK-BADGING.txt")
test "$actual_package" = "$expected_package"
expected_version=$(jq -er .version "$root/config/archium2-upstream.json")
actual_version=$(sed -n "s/^package:.* versionName='\([^']*\)'.*/\1/p" "$out/APK-BADGING.txt")
test "$actual_version" = "$expected_version"
grep -Fx "application-label:'Archium'" "$out/APK-BADGING.txt"
"$sdk/aapt2" dump xmltree "$apk" --file AndroidManifest.xml > "$out/APK-MANIFEST.txt"
python3 "$root/scripts/verify-m159-launcher.py" "$out/APK-MANIFEST.txt" "$out/APK-BADGING.txt" \
    | tee "$out/LAUNCHER.json"
version_code=$(sed -n "s/^package:.* versionCode='\([0-9]*\)'.*/\1/p" "$out/APK-BADGING.txt")
test "$version_code" -gt 808600074
grep -Eq "^native-code:.*'arm64-v8a'" "$out/APK-BADGING.txt"
run_stage portal-apk /usr/bin/python3 "$root/scripts/verify-archium-portal-apk.py" \
    --apk "$apk" --aapt2 "$sdk/aapt2" --package "$expected_package" --report "$out/PORTAL-APK.json"
export JAVA_HOME="$src/third_party/jdk/current"
"$sdk/apksigner" verify --verbose --print-certs "$apk" > "$out/SIGNATURE.txt"
grep -Fx 'Signer #1 certificate SHA-256 digest: 32a2fc74d731105859e5a85df16d95f102d85b22099b8064c5d8915c61dad1e0' "$out/SIGNATURE.txt"

artifact=Archium.apk
cp "$apk" "$out/$artifact"
python3 - "$work/ARCHIUM2-INPUTS.json" "$out" "$version_code" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

inputs, out = map(Path, sys.argv[1:3])
receipt = json.loads(inputs.read_text())
with (out / "Archium.apk").open("rb") as apk:
    apk_sha256 = hashlib.file_digest(apk, "sha256").hexdigest()
receipt.update(
    target="chrome_public_apk",
    abi="arm64-v8a",
    package="app.archium.android",
    version_code=int(sys.argv[3]),
    apk_sha256=apk_sha256,
)
(out / "BUILD-RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
PY
(cd "$out" && sha256sum "$artifact" APK-BADGING.txt SIGNATURE.txt BUILD-RECEIPT.json BUILD-STAGES.tsv PORTAL-APK.json APK-ALIGNMENT.txt JNI-OUTPUTS.json > SHA256SUMS)
