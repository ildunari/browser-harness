#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PROFILE="${1:?profile}"
STAMP="$(date +%Y%m%d-%H%M%S)"
BASE_URL="${BASE_URL:-http://127.0.0.1:8766}"
MAX_ATTEMPTS="${MAX_ATTEMPTS:-1}"
METRICS="benchmark-individual-metrics-${PROFILE}-${STAMP}.jsonl"
COMBINED="$(pwd)/results-${PROFILE}-individual-combined-${STAMP}.json"
status=0
for task in 1 2 3 4 5 6 7 8 9 10; do
  attempt=1
  task_ok=0
  result=""
  events=""
  log="last-${PROFILE}-task${task}.log"
  while [ "$attempt" -le "$MAX_ATTEMPTS" ]; do
    curl -fsS "$BASE_URL/reset" >/dev/null
    t0=$(python3 - <<'PY'
import time; print(time.time())
PY
)
    set +e
    out=$(RESET_BEFORE=0 BASE_URL="$BASE_URL" ./run_model_benchmark_split.sh "$PROFILE" "$task" "$task" 2>&1)
    code=$?
    set -e
    printf '%s\n' "$out" > "$log"
    result=$(printf '%s\n' "$out" | sed -n 's/^RESULT_JSON=//p' | tail -1)
    events=$(printf '%s\n' "$out" | sed -n 's/^EVENTS_JSON=//p' | tail -1)
    t1=$(python3 - <<'PY'
import time; print(time.time())
PY
)
    verify_code=1
    if [ -s "$result" ]; then
      set +e
      python3 ./verify_result.py "$result" "$events" >/dev/null
      verify_code=$?
      set -e
    fi
    python3 - <<PY >> "$METRICS"
import json
print(json.dumps({'profile':'$PROFILE','task':$task,'attempt':$attempt,'exit_code':$code,'verify_exit_code':$verify_code,'seconds':round(float('$t1')-float('$t0'),2),'result_path':'$result','events_path':'$events','log':'$log'}))
PY
    printf '%s\n' "$out"
    if [ "$code" -eq 0 ] && [ "$verify_code" -eq 0 ]; then
      task_ok=1
      break
    fi
    attempt=$((attempt + 1))
  done
  if [ "$task_ok" -ne 1 ]; then status=1; fi
done
python3 - <<'PY' "$PROFILE" "$METRICS" "$COMBINED"
import json, sys
from pathlib import Path
profile=sys.argv[1]; metrics=Path(sys.argv[2]); out=Path(sys.argv[3])
combined={'model_profile': profile, 'run_mode':'individual-fresh-context-per-task', 'tasks': []}
seen=set()
for line in metrics.read_text().splitlines():
    if not line.strip(): continue
    m=json.loads(line); rp=m.get('result_path')
    if m.get('verify_exit_code') != 0:
        continue
    if rp and Path(rp).exists():
        data=json.loads(Path(rp).read_text())
        for task in data.get('tasks', []):
            tid=task.get('id')
            if tid not in seen:
                combined['tasks'].append(task)
                seen.add(tid)
out.write_text(json.dumps(combined, indent=2))
print(out)
PY
python3 ./verify_result.py "$COMBINED"
python3 - <<'PY' "$METRICS"
import json, sys
from pathlib import Path
rows=[json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines() if x.strip()]
print(json.dumps({
  'tasks': len({r.get('task') for r in rows}),
  'attempts': len(rows),
  'total_seconds': round(sum(r.get('seconds', 0) for r in rows), 2),
  'failed_tasks': sorted({r['task'] for r in rows if r.get('verify_exit_code') != 0}),
}, indent=2))
PY
printf '%s\n' "$(pwd)/$METRICS"
exit "$status"
