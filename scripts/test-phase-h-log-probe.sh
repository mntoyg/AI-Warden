#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/phase-h-log-probe.sh
source "${SCRIPT_DIR}/phase-h-log-probe.sh"

failures=0
assert_case() {
    local name="$1" rc="$2" expected="$3" output="$4" actual
    if phase_h_log_probe_result "$rc" "$output"; then
        actual=0
    else
        actual=$?
    fi
    if [ "$actual" -eq "$expected" ]; then
        printf 'PASS phase H probe %s\n' "$name"
    else
        printf 'FAIL phase H probe %s (got %s, wanted %s)\n' "$name" "$actual" "$expected" >&2
        failures=$((failures + 1))
    fi
}

while IFS='|' read -r name rc expected output; do
    [ -n "$name" ] || continue
    assert_case "$name" "$rc" "$expected" "$output"
done <<'CASES'
accessible|0|0|
file-not-present-after-helper-starts|1|1|
source-path-missing|125|1|invalid mount config: bind source path does not exist
docker-daemon-unavailable|125|2|failed to connect to the Docker API
unrelated-container-create-error|125|2|server error while creating container
probe-timeout|124|2|operation timed out
CASES

if [ "$failures" -ne 0 ]; then
    printf 'FAIL phase H probe self-test (%s failures)\n' "$failures" >&2
    exit 1
fi
printf 'PASS phase H probe self-test (6/6 cases)\n'
