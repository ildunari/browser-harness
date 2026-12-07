#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PROFILE="${1:?profile}"
if [ "${ALLOW_SHARED_PARALLEL:-0}" != "1" ]; then
  cat >&2 <<'EOF'
Refusing shared parallel Smoke-10 run by default.
Use run_profile_individual.sh for GLM/small-context profiles.
Set ALLOW_SHARED_PARALLEL=1 only when each worker has isolated server/session/port.
EOF
  exit 64
fi
STAMP="$(date +%Y%m%d-%H%M%S)"
METRICS="benchmark-split-metrics-${PROFILE}-${STAMP}.jsonl"
PIDS=()
RANGES=("1 5" "6 10")
for range in "${RANGES[@]}"; do
  start="${range% *}"; end="${range#* }"
  (
    t0=$(python3 - <<'PY'
import time; print(time.time())
PY
)
    set +e
    out=$(./run_model_benchmark_split.sh "$PROFILE" "$start" "$end" 2>&1)
    code=$?
    set -e
    log="last-${PROFILE}-tasks${start}-${end}.log"
    printf '%s\n' "$out" > "$log"
    result=$(printf '%s\n' "$out" | grep -oE '/Users/Kosta/[^ ]+results-[^ ]+\.json' | tail -1 || true)
    t1=$(python3 - <<'PY'
import time; print(time.time())
PY
)
    python3 - <<PY >> "$METRICS"
import json
print(json.dumps({'profile':'$PROFILE','range':'$start-$end','exit_code':$code,'seconds':round(float('$t1')-float('$t0'),2),'result_path':'$result','log':'$log'}))
PY
    printf '%s\n' "$out"
  ) &
  PIDS+=("$!")
  echo "STARTED $PROFILE tasks $start-$end pid=${PIDS[-1]}" >&2
done
status=0
for pid in "${PIDS[@]}"; do
  if ! wait "$pid"; then status=1; fi
done
python3 - <<'PY' "$PROFILE" "$METRICS"
import json, sys, glob
from pathlib import Path
profile=sys.argv[1]; metrics=Path(sys.argv[2])
parts=[]
for line in metrics.read_text().splitlines():
    if not line.strip(): continue
    m=json.loads(line); rp=m.get('result_path')
    if rp and Path(rp).exists():
        parts.append(json.loads(Path(rp).read_text()))
combined={'model_profile': profile, 'tasks': []}
for part in sorted(parts, key=lambda d: d.get('task_range',[0])[0]):
    combined['tasks'].extend(part.get('tasks', []))
out=Path(f'results-{profile}-split-combined-{metrics.stem.split("-")[-1]}.json').resolve()
out.write_text(json.dumps(combined, indent=2))
print(out)
PY
printf '%s\n' "$PWD/$METRICS"
exit "$status"
