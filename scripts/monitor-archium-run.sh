#!/usr/bin/env bash
# Monitor for M159 workflows and artifact downloads. Compatible with macOS Bash 3.2.
set -euo pipefail
umask 077

repo=Jorgeprdz/chromium-dex-arc
if [[ $# -ne 1 || ! "${1:-}" =~ ^[1-9][0-9]*$ ]]; then
    printf 'Run ID numérico requerido. Uso: bash %s RUN_ID\n' "$0" >&2
    exit 2
fi
run_id=$1
if [[ "${ARCHIUM_MONITOR:-}" == linux ]]; then
    exec python3.13 "$(dirname "$0")/monitoring/linux-m159.py" "$run_id"
fi
command -v gh >/dev/null || { printf 'Instala GitHub CLI (gh).\n' >&2; exit 2; }
gh auth status --hostname github.com >/dev/null 2>&1 || {
    printf 'Se requiere una sesión existente de gh en github.com.\n' >&2
    exit 2
}
export GH_PROMPT_DISABLED=1 GH_PAGER=cat
report=$(mktemp -d "${TMPDIR:-/tmp}/archium-m159-$run_id.XXXXXXXX")
trap 'printf "\nMonitor detenido. El run sigue bajo control de GitHub.\n" >&2; exit 130' INT
trap 'printf "\nMonitor detenido.\n" >&2; exit 143' TERM
trap 'rm -rf -- "$report"' EXIT
run_api="repos/$repo/actions/runs/$run_id"
jobs_api="$run_api/jobs?per_page=100"
artifacts_api="$run_api/artifacts?per_page=100"
snapshot_filter='[.id, (.path | split("@")[0] | split("/") | last), .head_branch, .head_sha, .event,
    .status, (.conclusion // "-"), .html_url,
    (try (((if .status == "completed" then (.updated_at | fromdateiso8601) else now end)
      - ((.run_started_at // .created_at) | fromdateiso8601)) | floor | if . < 0 then 0 else . end) catch 0), (.name // "-")] | @tsv'
jobs_filter='def status_text: ascii_upcase | gsub("_"; " ");
    def duration:
      if .started_at then
        " · " + (try (((.completed_at // (now | todateiso8601) | fromdateiso8601)
            - (.started_at | fromdateiso8601)) | floor | tostring) catch "?") + "s"
      else "" end;
    .jobs[]? | ( "\(.name): \((.conclusion // .status) | status_text)" ),
    ((.steps // []) as $steps | $steps[] |
       "  \(.number). \(.name): \((.conclusion // .status) | status_text)\(duration)" +
       (if .status == "in_progress" then " · etapa \(.number) de \($steps | map(.number) | max)" else "" end))'

retry_delay=30
errors=0
while :; do
    if ! snapshot=$(gh api "$run_api" --hostname github.com --jq "$snapshot_filter" 2> "$report/query-error"); then
        if grep -Eq 'HTTP (404|401)' "$report/query-error"; then
            printf 'Run ID no accesible en %s.\n' "$repo" >&2
            exit 2
        fi
        errors=$((errors + 1))
        if (( errors > 4 )); then
            printf 'GitHub no respondió. Puedes reabrir el monitor con el mismo Run ID.\n' >&2
            exit 1
        fi
        printf 'Consulta de GitHub no disponible. Reintento de lectura en %ss.\n' "$retry_delay" >&2
        sleep "$retry_delay"
        if (( retry_delay < 120 )); then retry_delay=$((retry_delay * 2)); fi
        continue
    fi
    errors=0
    retry_delay=30
    IFS=$'\t' read -r actual_id workflow branch sha event status conclusion url elapsed title <<< "$snapshot"
    if [[ "$actual_id" != "$run_id" || "$branch" != feat/archium-2-mobile ||
          "$event" != workflow_dispatch || "$url" != "https://github.com/$repo/actions/runs/$run_id" ||
          ! "$sha" =~ ^[0-9a-f]{40}$ || ! "$elapsed" =~ ^[0-9]+$ ||
          ! "$status" =~ ^[a-z_]+$ || ! "$conclusion" =~ ^([a-z_]+|-)$ ||
          ( "$workflow" != archium2-m159-java.yml && "$workflow" != runner-probe.yml && "$workflow" != archium2-m159-build.yml ) ||
          ( -n "${ARCHIUM_RUN_EXPECTED_SHA:-}" && "$sha" != "$ARCHIUM_RUN_EXPECTED_SHA" ) ]]; then
        printf 'La identidad del run no corresponde a la validación M159 esperada.\n' >&2
        exit 2
    fi
    label=$(printf '%s' "${conclusion#-}" | tr '[:lower:]_' '[:upper:] ')
    if [[ -z "$label" ]]; then
        label=$(printf '%s' "$status" | tr '[:lower:]_' '[:upper:] ')
    fi
    jobs=$(gh api "$jobs_api" --hostname github.com --paginate --jq "$jobs_filter" 2>/dev/null) ||
        jobs='Listado de jobs temporalmente no disponible.'
    heading=$(printf '%s | %s | %02d:%02d:%02d' "$(date -u +%FT%TZ)" "$label" \
        "$((elapsed / 3600))" "$((elapsed / 60 % 60))" "$((elapsed % 60))")
    {
        printf '%s\n' "$heading"
        printf 'Workflow %s (%s)\nRama %s\nCommit %s\n%s\n' "${title:--}" "$workflow" "$branch" "$sha" "$url"
        printf '%s\n' "${jobs:-Aún no hay jobs registrados.}"
    } > "$report/summary.txt"
    if [[ -z "${NO_COLOR:-}" ]] &&
        { [[ "${CLICOLOR_FORCE:-}" == 1 ]] || [[ -t 1 && "${TERM:-dumb}" != dumb ]]; }; then
        case "$conclusion" in
            success) color=32 ;;
            failure|timed_out|startup_failure|action_required) color=31 ;;
            *) color=33 ;;
        esac
        printf '\033[%sm%s\033[0m\n' "$color" "$heading"
        sed '1d' "$report/summary.txt"
    else
        cat "$report/summary.txt"
    fi
    [[ "$status" == completed ]] && break
    sleep 30
done

# Notify at completion even if GitHub's log download or report generation is slow.
if [[ "${ARCHIUM_NOTIFY:-1}" != 0 && "$(uname -s)" == Darwin ]] && command -v osascript >/dev/null; then
    osascript - "$label" "$run_id" >/dev/null 2>&1 <<'APPLESCRIPT' || true
on run argv
    set runStatus to item 1 of argv
    set runID to item 2 of argv
    display notification (runStatus & " · Run " & runID) with title "Archium M159"
end run
APPLESCRIPT
fi

# Fetch terminal metadata once. The report keeps a valid receipt if an endpoint is unavailable.
save_json() {
    local endpoint=$1 destination=$2
    if ! gh api "$endpoint" --hostname github.com > "$report/$destination" 2>/dev/null; then
        printf '{"error":"GitHub endpoint temporarily unavailable"}\n' > "$report/$destination"
        printf 'Metadatos no disponibles: %s\n' "$destination" | tee -a "$report/summary.txt"
    fi
}
save_json "$run_api" run.json
save_json "$jobs_api" jobs.json
save_json "$artifacts_api" artifacts.json
printf '{"repository":"%s","run_id":%s,"workflow":"%s","branch":"%s","commit":"%s","event":"%s","conclusion":"%s","url":"%s"}\n' \
    "$repo" "$run_id" "$workflow" "$branch" "$sha" "$event" "$conclusion" "$url" > "$report/identity.json"
if [[ "$conclusion" != success && "$conclusion" != skipped ]]; then
    if ! gh run view "$run_id" --repo "$repo" --log-failed 2>/dev/null |
        sed -E 's/(gh[pousr]_[[:alnum:]_]+|github_pat_[[:alnum:]_]+|AKIA[A-Z0-9]{16})/[REDACTED]/g; s/([Bb]earer[[:space:]]+)[-A-Za-z0-9._=]+/\1[REDACTED]/g; s/([Tt]oken|[Pp]assword|[Ss]ecret|[Aa][Pp][Ii]_[Kk][Ee][Yy])([[:space:]]*[:=][[:space:]]*)[^[:space:]]+/\1\2[REDACTED]/g' \
        > "$report/failed-jobs.log"; then
        printf '\nGitHub no devolvió todos los logs de fallo.\n' >> "$report/failed-jobs.log"
    fi
fi
{
    printf '\nArtifacts\n'
    gh api "$artifacts_api" --hostname github.com --jq \
        '.artifacts[]? | "\(.name) | \(.size_in_bytes) bytes | expirado=\(.expired)"' 2>/dev/null ||
        printf 'Inventario temporalmente no disponible.\n'
} | tee -a "$report/summary.txt"

destination="${ARCHIUM_REPORT_DIR:-$HOME/Downloads}"
mkdir -p "$destination"
destination=$(cd "$destination" && pwd)
archive="$destination/ARCHIUM-M159-RUN-$run_id.zip"
if ! gh run view "$run_id" --repo "$repo" --log > "$report/jobs.log" 2>/dev/null; then
    printf 'GitHub no devolvió los logs completos.\n' | tee -a "$report/summary.txt"
fi
if [[ -s "$report/jobs.log" ]]; then
    printf '\nÚltimas líneas de progreso de sincronización o compilación\n'
    grep -E 'Still working on:|Syncing projects:|\[[[:space:]]*[0-9]+/[0-9]+([[:space:]][^]]*)?\]|Build (Failure|Succeeded)' "$report/jobs.log" | tail -n 8 || true
fi
if [[ -s "$report/failed-jobs.log" ]]; then
    printf '\nErrores del run\n'
    grep -Ei 'error:|warning: \[[A-Za-z]|FAILED:|timed out|no space|##\[error\]' "$report/failed-jobs.log" | tail -n 12 || true
fi

downloads="$destination/ARCHIUM-M159-RUN-$run_id-artifacts"
if gh api "$artifacts_api" --hostname github.com --jq '.artifacts[]? | select(.expired == false) | .id' 2>/dev/null | grep -q '[0-9]'; then
    mkdir -p "$downloads"
    patterns=(--pattern ARCHIUM-M159-evidence --pattern archium-m159-java-checkpoint-manifest)
    if [[ ! -f "$downloads/ARCHIUM-M159-arm64/Archium.apk" ]]; then
        patterns+=(--pattern ARCHIUM-M159-arm64)
    fi
    if gh run download "$run_id" --repo "$repo" --dir "$downloads" "${patterns[@]}"; then
        while IFS= read -r apk; do
            if (cd "$(dirname "$apk")" && shasum -a 256 -c SHA256SUMS); then
                printf 'APK verificado: %s\n' "$apk" | tee -a "$report/summary.txt"
            else
                printf 'APK con verificación fallida: %s\n' "$apk" | tee -a "$report/summary.txt"
            fi
        done < <(find "$downloads" -type f -name Archium.apk)
    else
        printf 'Descarga de artifacts incompleta: %s\n' "$downloads" | tee -a "$report/summary.txt"
    fi
fi
(
    cd "$report"
    if [[ -f "${ARCHIUM_HISTORY:-}" ]]; then cp "$ARCHIUM_HISTORY" history.json; fi
    if [[ -s jobs.log ]]; then
        sed -E 's/(gh[pousr]_[[:alnum:]_]+|github_pat_[[:alnum:]_]+|AKIA[A-Z0-9]{16})/[REDACTED]/g; s/([Bb]earer[[:space:]]+)[-A-Za-z0-9._=]+/\1[REDACTED]/g' jobs.log > clean.log
        mv clean.log jobs.log
    fi
    shasum -a 256 ./*.json summary.txt > SHA256SUMS
    if [[ -f failed-jobs.log ]]; then shasum -a 256 failed-jobs.log >> SHA256SUMS; fi
    if [[ -s jobs.log ]]; then shasum -a 256 jobs.log >> SHA256SUMS; fi
    # Stage the new ZIP on the destination volume, then atomically replace a previous report.
    temporary_zip=$(mktemp -d "$destination/.archium-run.XXXXXXXX")
    trap 'rm -rf -- "$temporary_zip"' EXIT
    zip -q "$temporary_zip/report.zip" ./*.json summary.txt SHA256SUMS
    if [[ -f failed-jobs.log ]]; then zip -q "$temporary_zip/report.zip" failed-jobs.log; fi
    if [[ -s jobs.log ]]; then zip -q "$temporary_zip/report.zip" jobs.log; fi
    mv -f "$temporary_zip/report.zip" "$archive"
)
printf 'Informe: %s\n' "$archive"
