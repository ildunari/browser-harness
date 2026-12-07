#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
METRICS="benchmark-run-metrics-$(date +%Y%m%d-%H%M%S).jsonl"
for profile in "$@"; do
  start=$(python3 - <<'PY'
import time; print(time.time())
PY
)
  echo "RUN $profile" >&2
  set +e
  out=$(./run_model_benchmark_strict.sh "$profile" 2>&1)
  code=$?
  set -e
  printf '%s\n' "$out" > "last-${profile}.log"
  end=$(python3 - <<'PY'
import time; print(time.time())
PY
)
  result=$(printf '%s\n' "$out" | grep -oE '/Users/Kosta/[^ ]+results-[^ ]+\.json' | tail -1 || true)
  python3 - <<PY >> "$METRICS"
import json
start=float('$start'); end=float('$end')
print(json.dumps({"profile":"$profile","exit_code":$code,"seconds":round(end-start,2),"result_path":"$result","log":"last-$profile.log"}))
PY
  printf '%s\n' "$out"
done
echo "$PWD/$METRICS"
