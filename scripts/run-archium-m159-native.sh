#!/usr/bin/env bash
set -euo pipefail
slice=0
while :; do
    remaining=$((ARCHIUM_JOB_DEADLINE - $(date +%s) - 100 * 60))
    if (( remaining < 90 )); then
        echo "Continuation required; native link pending."
        echo 'remaining=true' >> "$GITHUB_OUTPUT"
        exit 0
    fi
    slice=$((slice+1))
    if (( remaining > 105 * 60 )); then remaining=6300; fi
    echo "Native slice $slice: ${remaining}s"
    status=0
    bash scripts/run-archium-m159-stage.sh "$WORK" "${remaining}s" \
        bash scripts/build-archium2-m159.sh --native "$CHROMIUM_SRC" "$OUT" || status=$?
    printf '%s\tnative-%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$slice" "$status" "$(df -Pk "$WORK" | tail -1)" >> "$OUT/BUILD-STAGES.tsv"
    case "$status" in
        0) grep -Fx "$GITHUB_SHA" "$OUT/native-complete"; exit 0 ;;
        124) echo "Slice interrupted; Ninja remains pending." ;;
        *) exit "$status" ;;
    esac
done
