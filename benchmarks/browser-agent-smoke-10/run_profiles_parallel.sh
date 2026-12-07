#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
METRICS="benchmark-run-metrics-parallel-$(date +%Y%m%d-%H%M%S).jsonl"
PIDS=()
PROFILES=()

run_one() {
  local profile="$1"
  local start end code result
  start=$(python3 - <<'PY'
import time; print(time.time())
PY
)
  echo "RUN $profile" >&2
  set +e
  ./run_model_benchmark_strict.sh "$profile" >"last-${profile}.log" 2>&1
  code=$?
  set -e
  end=$(python3 - <<'PY'
import time; print(time.time())
PY
)
  result=$(grep -oE '/Users/Kosta/[^ ]+results-[^ ]+\.json' "last-${profile}.log" | tail -1 || true)
  python3 - <<PY >> "$METRICS"
import json
start=float('$start'); end=float('$end')
print(json.dumps({"profile":"$profile","exit_code":$code,"seconds":round(end-start,2),"result_path":"$result","log":"last-$profile.log"}))
PY
  cat "last-${profile}.log"
}

for profile in "$@"; do
  PROFILES+=("$profile")
  run_one "$profile" &
  PIDS+=("$!")
  echo "STARTED $profile pid=${PIDS[-1]}" >&2
done

status=0
for pid in "${PIDS[@]}"; do
  if ! wait "$pid"; then
    status=1
  fi
done

echo "$PWD/$METRICS"
exit "$status"
