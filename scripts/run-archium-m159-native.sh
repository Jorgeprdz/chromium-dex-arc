#!/usr/bin/env bash
# A timed Ninja invocation leaves complete edges in the same output directory.
set -euo pipefail

remaining=$((ARCHIUM_JOB_DEADLINE - $(date +%s) - 58 * 60))
if (( remaining <= 0 )); then
    printf 'Native budget exhausted; preserving available compiler cache and diagnostics.\n'
    exit 0
fi
if (( remaining > 105 * 60 )); then
    remaining=$((105 * 60))
fi
status=0
bash scripts/run-archium-m159-stage.sh "$WORK" "${remaining}s" \
    bash scripts/build-archium2-m159.sh --native "$CHROMIUM_SRC" "$OUT" || status=$?
case "$status" in
    0) ;;
    124)
        printf 'Native slice reached its limit; continuing with the existing Ninja state.\n'
        echo 'remaining=true' >> "$GITHUB_OUTPUT"
        ;;
    *) exit "$status" ;;
esac
