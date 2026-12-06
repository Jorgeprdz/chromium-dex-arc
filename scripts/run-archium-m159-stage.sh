#!/usr/bin/env bash
# Preserve space for build receipts on the same volume as the checkout.
set -euo pipefail
workspace=${1:?workspace path required}
limit=${2:?timeout required}
shift 2

timeout --signal=INT --kill-after=60s "$limit" "$@" &
stage=$!
(
    while kill -0 "$stage" 2>/dev/null; do
        available=$(df -B1 --output=avail "$workspace" | tail -n1)
        printf 'Build volume free: %s bytes\n' "$((available))"
        if (( available < 5 * 1024 * 1024 * 1024 )); then
            printf 'Stopping stage: less than 5 GiB free on the build volume.\n' >&2
            kill -INT "$stage" 2>/dev/null || true
            break
        fi
        sleep 30
    done
) &
watchdog=$!
trap 'kill "$watchdog" 2>/dev/null || true' EXIT
trap 'kill -INT "$stage" 2>/dev/null || true; wait "$stage" || true; exit 130' INT TERM
wait "$stage"
