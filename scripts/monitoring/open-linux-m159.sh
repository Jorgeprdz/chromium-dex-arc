#!/bin/bash
# Launch an independent macOS Terminal session. No background Codex shell required.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
root=$PWD
run=${1:?RUN_ID}
sha=${ARCHIUM_RUN_EXPECTED_SHA:-$(git rev-parse HEAD)}
thread=${ARCHIUM_SESSION:-${CODEX_THREAD_ID:-}}
[[ $run =~ ^[1-9][0-9]*$ && $sha =~ ^[a-f0-9]{40}$ ]]
[[ $(git branch --show-current) == feat/archium-2-mobile ]]
actual=$(gh api "repos/Jorgeprdz/chromium-dex-arc/actions/runs/$run" --jq '[.head_sha,.head_branch,.event,.path]|join(" ")')
[[ "$actual" == "$sha feat/archium-2-mobile workflow_dispatch .github/workflows/runner-probe.yml" ]]
folder=$root/.git/linux-monitor/$sha
mkdir -p "$folder"
launch="$folder/Archium Monitor.command"
wake=0
if [[ $thread =~ ^[0-9a-f-]{36}$ ]] && codex exec resume --help >/dev/null && codex login status >/dev/null 2>&1 && find "$HOME/.codex/sessions" -name "*$thread.jsonl" |grep -q .; then wake=1; fi
{
  echo '#!/bin/bash'
  printf 'cd %q || exit 1\n' "$root"
  if [[ "${ARCHIUM_INSTALL_S25:-}" == "$run" ]]; then
    printf 'export ARCHIUM_INSTALL_S25=%q\n' "$run"
  fi
  printf 'export ARCHIUM_PARENT_RUN=%q\n' "${ARCHIUM_PARENT_RUN:-}"
  echo 'export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"'
  printf 'export ARCHIUM_MONITOR=linux ARCHIUM_RUN_EXPECTED_SHA=%q ARCHIUM_SESSION=%q ARCHIUM_WAKE=%q\n' "$sha" "$thread" "$wake"
  if [[ -x "$root/.git/jdk/openjdk@21/21.0.13.1/bin/java" ]]; then
    echo 'export JAVA_HOME="$PWD/.git/jdk/openjdk@21/21.0.13.1"'
  fi
  printf 'exec /bin/bash scripts/monitor-archium-run.sh %q\n' "$run"
} > "$launch"
chmod 700 "$launch"
open -a Terminal "$launch"
# Follow only the previously verified phone. Its identity stays outside Git.
phone="$root/.git/linux-monitor/phone.sha"
label="local.archium.wifi.$run"
if [[ -s "$phone" ]] && ! launchctl list "$label" >/dev/null 2>&1; then
  cp "$phone" "$folder/phone.sha"
  for i in {1..20}; do
    [[ -s "$folder/state.json" ]] && break
    sleep 1
  done
  test -s "$folder/state.json"
  launchctl submit -l "$label" -o "$folder/wifi.log" -e "$folder/wifi.err" -- /bin/bash -c \
    '/usr/bin/caffeinate -s /opt/homebrew/bin/python3.13 "$1" "$2" && /bin/launchctl remove "$3"' \
    archium "$root/scripts/monitoring/wifi-alert.py" "$folder" "$label"
fi
