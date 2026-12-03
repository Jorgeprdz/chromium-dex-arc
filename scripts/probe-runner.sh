#!/usr/bin/env bash
set -euo pipefail

# Read-only inventory: never deletes tools, changes mounts, or downloads Chromium.
printf 'Architecture: '
uname -m
printf '\nMemory (MiB):\n'
free -m
printf '\nAvailable storage (bytes):\n'
df -B1 / "${GITHUB_WORKSPACE:-.}"
if [[ -d /mnt ]]; then df -B1 /mnt; fi
printf '\nBlock devices:\n'
lsblk -b -o NAME,SIZE,TYPE,MOUNTPOINTS
printf '\nExisting toolchain storage (bytes):\n'
for tool_dir in /usr/share/dotnet /usr/local/lib/android /opt/hostedtoolcache /opt/ghc /usr/local/swift; do
    if [[ -d "$tool_dir" ]]; then
        du -sx -B1 "$tool_dir"
    fi
done

printf '\nChromium documented baseline: x86_64 Linux, >=8 GiB RAM, >=100 GB free disk.\n'
printf 'Inventory alone does not demonstrate build feasibility or completion time.\n'

if [[ "${1:-}" == --storage-detail ]]; then
    printf '\nBuild filesystem and 110 GiB gate (bytes):\n'
    volume=${RUNNER_TEMP:-.}
    read -r block_size free_blocks user_blocks < <(stat -f -c '%S %f %a' "$volume")
    free_bytes=$((block_size * user_blocks))
    gate_bytes=$((110 * 1024 * 1024 * 1024))
    printf 'free_bytes=%s reserved_or_unavailable_bytes=%s gate_bytes=%s gap_bytes=%s\n' \
        "$free_bytes" "$((block_size * (free_blocks - user_blocks)))" "$gate_bytes" \
        "$((gate_bytes - free_bytes > 0 ? gate_bytes - free_bytes : 0))"
    findmnt -T "$volume" -o TARGET,SOURCE,FSTYPE
    printf '\nLargest runner directories on the build filesystem (inclusive sizes, bytes):\n'
    device=$(stat -c %d "$volume")
    roots=()
    for directory in /usr /opt /var/cache /var/lib; do
        if [[ -d "$directory" && ! -L "$directory" && "$(stat -c %d "$directory")" == "$device" ]]; then
            roots+=("$directory")
        fi
    done
    if (( ${#roots[@]} )); then
        sudo -n timeout 300s du -x -B1 -d 3 -t 268435456 "${roots[@]}" \
            | sort -nr
    fi
fi
