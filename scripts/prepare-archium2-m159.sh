#!/usr/bin/env bash
# Prepare the disposable hosted Linux runner before any heavy fetch.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
mode=${1:?Expected capacity or sync}
work=${2:?Expected workspace path}
out=${3:?Expected diagnostics path}
mkdir -p "$out" "$work"
export DEPOT_TOOLS_UPDATE=0
export GIT_HTTP_LOW_SPEED_LIMIT=1024
export GIT_HTTP_LOW_SPEED_TIME=90

if [[ "$mode" == capacity ]]; then
    {
        test "$(uname -s):$(uname -m)" = Linux:x86_64
        test "${RUNNER_ENVIRONMENT:-}" = github-hosted
        required=$((110 * 1024 * 1024 * 1024))
        before=$(df -B1 --output=avail "$work" | tail -n1)
        printf 'Image OS=%s version=%s logical CPUs=%s\n' "${ImageOS:-unknown}" "${ImageVersion:-unknown}" "$(nproc)"
        findmnt --target "$work"
        df -i "$work"
        bash "$root/scripts/probe-runner.sh"
        for resource in memory.max cpu.max; do
            if [[ -r "/sys/fs/cgroup/$resource" ]]; then
                printf '%s: ' "$resource"
                cat "/sys/fs/cgroup/$resource"
            fi
        done
        for tool in git curl gh jq flock gcc clang ninja java javac; do
            command -v "$tool" || true
        done
        reclaimable=0
        if (( before < required )); then
            volume=$(stat -c %d "$work")
            # Only disposable hosted tools. DEPS installs the Android SDK inside
            # the Chromium checkout; the image's SDK is a separate installation.
            for directory in /usr/share/dotnet /usr/local/.ghcup /opt/ghc \
                /usr/share/swift /usr/local/swift /usr/local/lib/android \
                /usr/local/share/powershell /usr/local/julia1.13.4; do
                if [[ -d "$directory" && ! -L "$directory" && "$(stat -c %d "$directory")" == "$volume" ]]; then
                    bytes=$(sudo -n du -sx -B1 "$directory" | cut -f1)
                    reclaimable=$((reclaimable + bytes))
                    printf 'Reclaimable %s %s bytes\n' "$directory" "$bytes"
                    sudo -n rm -rf --one-file-system -- "$directory"
                    now=$(df -B1 --output=avail "$work" | tail -n1)
                    if (( now >= required )); then break; fi
                fi
            done
        fi
        after=$(df -B1 --output=avail "$work" | tail -n1)
        memory=$(awk '/MemTotal:/ {print $2 * 1024}' OFMT=%.0f /proc/meminfo)
        if [[ -r /sys/fs/cgroup/memory.max ]]; then
            cap=$(cat /sys/fs/cgroup/memory.max)
            if [[ "$cap" =~ ^[0-9]+$ ]] && (( cap < memory )); then memory=$cap; fi
        fi
        jq -n --argjson before "$((before))" --argjson after "$((after))" \
            --argjson required "$required" --argjson reclaimable "$reclaimable" --argjson ram "$memory" \
            '{free_before_bytes:$before,free_after_bytes:$after,required_bytes:$required,
              selected_toolchain_bytes:$reclaimable,effective_ram_bytes:$ram,
              eligible:($after >= $required and $ram >= 15 * 1024 * 1024 * 1024)}' > "$out/capacity.json"
        cat "$out/capacity.json"
        df -i "$work"
        if ! jq -e .eligible "$out/capacity.json" >/dev/null; then
            printf 'BLOCKED: 110 GiB of disk and 15 GiB of effective RAM required before sync.\n' >&2
            exit 3
        fi
    } 2>&1 | tee "$out/capacity.log"
elif [[ "$mode" == sync ]]; then
    jq -e .eligible "$out/capacity.json" >/dev/null
    unset ANDROID_HOME ANDROID_SDK_ROOT
    lock="$root/config/archium2-upstream.json"
    chromium=$(jq -er '.revision | select(test("^[a-f0-9]{40}$"))' "$lock")
    depot=$(jq -er '.depot_tools_revision | select(test("^[a-f0-9]{40}$"))' "$lock")
    tools="$work/depot_tools"
    sync_root="$work/checkout"
    checkout="$sync_root/src"
    if [[ ! -f "$work/READY" && ! -f "$work/SYNCED" ]]; then
        git init -q "$tools"
        bash "$root/scripts/retry-archium-network.sh" "$out/depot-fetch.log" \
            git -C "$tools" fetch --depth=1 https://chromium.googlesource.com/chromium/tools/depot_tools.git "$depot"
        git -C "$tools" checkout --detach FETCH_HEAD
        test "$(git -C "$tools" rev-parse HEAD)" = "$depot"
        export PATH="$tools:$PATH"
        bash "$tools/ensure_bootstrap"
        mkdir -p "$sync_root"
        cd "$sync_root"
        cat > .gclient <<'GCLIENT'
solutions = [{
    "name": "src",
    "url": "https://chromium.googlesource.com/chromium/src.git",
    "managed": False,
    "custom_deps": {},
    "custom_vars": {},
}]
target_os = ["android"]
GCLIENT
        bash "$root/scripts/retry-archium-network.sh" "$out/deps-sync.log" \
            gclient sync --verbose --no-history --nohooks --revision "src@$chromium"
        test "$(git -C "$checkout" rev-parse HEAD)" = "$chromium"
        printf '%s\n' "$chromium" > "$work/SYNCED"
    fi
    test "$(git -C "$tools" rev-parse HEAD)" = "$depot"
    test "$(git -C "$checkout" rev-parse HEAD)" = "$chromium"
    export PATH="$tools:$PATH"
    cd "$checkout"
    export ANDROID_HOME="$checkout/third_party/android_sdk/public"
    export ANDROID_SDK_ROOT="$ANDROID_HOME"
    install_host_deps() {
        local mirror
        for mirror in archive.ubuntu.com mirrors.mit.edu; do
            printf 'APT mirror: %s\n' "$mirror"
            sudo -n --preserve-env=GITHUB_ACTIONS,GITHUB_REPOSITORY \
                python3 "$root/scripts/configure-archium-apt.py" "$mirror" || return
            if sudo -n timeout --signal=TERM --kill-after=20s 8m \
                ./build/install-build-deps.sh --no-prompt --android &&
                { /usr/bin/python3 -c 'from PIL import features; assert features.check("webp")' ||
                    sudo -n timeout 2m apt-get install -y python3-pil; } &&
                { [[ -z "${CCACHE_DIR:-}" ]] || command -v ccache ||
                    sudo -n timeout --signal=TERM --kill-after=20s 2m apt-get install -y ccache; }; then
                return 0
            fi
            printf 'APT failed against %s.\n' "$mirror" >&2
        done
        return 1
    }
    install_host_deps 2>&1 | tee -a "$out/install-build-deps.log"
    if [[ ! -f "$work/READY" ]]; then
        bash "$root/scripts/retry-archium-network.sh" "$out/hooks.log" gclient runhooks
    fi
    {
        "$checkout/buildtools/linux64/gn" --version
        "$checkout/third_party/jdk/current/bin/javac" -version
        # The production CIPD binary queries Gitiles for metadata on "version".
        # gclient already installed the DEPS-pinned binary; record its local identity.
        siso="$checkout/third_party/siso/cipd/siso"
        test -x "$siso"
        sha256sum "$siso"
        # Chromium uses its own Clang; the DEPS NDK package provides the sysroot.
        clang="$checkout/third_party/llvm-build/Release+Asserts/bin/clang"
        android_jar="$checkout/third_party/android_sdk/public/platforms/android-37.2/android.jar"
        ndk_header="$checkout/third_party/android_toolchain/ndk/toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/include/android/api-level.h"
        if [[ ! -x "$clang" ]]; then
            printf 'Missing executable Chromium Clang: %s\n' "$clang" >&2
            exit 1
        fi
        for file in "$android_jar" "$ndk_header"; do
            if [[ ! -s "$file" ]]; then
                printf 'Missing Android toolchain file: %s\n' "$file" >&2
                exit 1
            fi
        done
        sha256sum "$clang" "$android_jar" "$ndk_header"
    } 2>&1 | tee "$out/toolchain.log"
    printf '%s\n' "$depot" > "$work/READY"
else
    printf 'Unknown preparation mode: %s\n' "$mode" >&2
    exit 2
fi
