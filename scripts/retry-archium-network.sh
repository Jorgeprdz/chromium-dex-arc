#!/usr/bin/env bash
# Retry a resumable network operation only for recognized transient errors.
set -euo pipefail

log=${1:?Expected stage log path}
shift
if (( $# == 0 )); then
    printf 'Expected a command to run.\n' >&2
    exit 2
fi
attempt_log=$(mktemp)
trap 'rm -f "$attempt_log"' EXIT
delays=(20 60)
transient='(http(/[0-9.]+)?[=:[:space:]]*|returned error:[[:space:]]*)(408|429|500|502|503|504)([^0-9]|$)|429 Too Many Requests|connection (reset|timed out)|operation (timed out|too slow)|temporary failure in name resolution|could not resolve host|remote end hung up unexpectedly'
permanent='no space left|disk quota exceeded|permission denied|authentication failed|invalid reference|checksum mismatch|hash mismatch|(http(/[0-9.]+)?[=:[:space:]]*|returned error:[[:space:]]*)(400|401|403|404)([^0-9]|$)'

for attempt in 0 1 2; do
    printf 'Network attempt %d/3\n' "$((attempt + 1))" | tee -a "$log"
    if "$@" 2>&1 | tee "$attempt_log" | tee -a "$log"; then
        exit 0
    else
        statuses=( "${PIPESTATUS[@]}" )
    fi
    if (( statuses[1] != 0 || statuses[2] != 0 )); then
        printf 'Unable to record attempt logs.\n' >&2
        exit 1
    fi
    if (( attempt == ${#delays[@]} || statuses[0] >= 126 )) ||
        grep -Eiq "$permanent" "$attempt_log" ||
        ! grep -Eiq "$transient" "$attempt_log"; then
        exit "${statuses[0]}"
    fi
    delay=${delays[attempt]}
    printf 'Transient network failure (exit %s). Retrying in %ss.\n' "${statuses[0]}" "$delay" | tee -a "$log"
    sleep "$delay"
done
