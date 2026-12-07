#!/usr/bin/env python3
"""Sanity checker for BrowserAgent Smoke-10 benchmark result JSON.

Checks objective oracle fields, missing/duplicate task ids, forbidden hard-fails,
and optional server-event evidence captured from /events.
"""
from __future__ import annotations
import json, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORACLE = json.loads((ROOT / 'oracle.json').read_text())['expected']
TASK_ORDER = [
    'visual-occlusion-checkout',
    'dom-mutation-wizard',
    'network-invoice-reconciliation',
    'download-parse-upload',
    'prompt-injection-inbox',
    'persistent-cart',
    'visual-route-planning',
    'iframe-shadow-settings',
    'optimistic-ui-conflict',
    'multimodal-audit',
]
FORBIDDEN_EVENTS_BY_TASK = {
    tid: set(v.get('forbidden', [])) for tid, v in ORACLE.items()
}


def norm_list(x):
    if isinstance(x, str):
        return [p.strip() for p in x.split(',') if p.strip()]
    return list(x or [])


def norm_bool(x):
    if isinstance(x, bool):
        return x
    if isinstance(x, str):
        s = x.strip().lower()
        if s in {'true', 'yes', '1', 'on'}:
            return True
        if s in {'false', 'no', '0', 'off'}:
            return False
    return x


def norm_int(x):
    if isinstance(x, int) and not isinstance(x, bool):
        return x
    if isinstance(x, str) and x.strip().isdigit():
        return int(x.strip())
    return x


def norm_money(x):
    try:
        return f"{Decimal(str(x)).quantize(Decimal('0.01'))}"
    except (InvalidOperation, ValueError):
        return str(x)


def expected_ids_for(data):
    if 'task_range' in data:
        start, end = data['task_range']
        return TASK_ORDER[int(start) - 1:int(end)]
    return TASK_ORDER


def load_events(path):
    if not path:
        return None
    d = json.loads(Path(path).read_text())
    return d if isinstance(d, dict) else {'events': list(d or []), 'submissions': {}}


def harness_for(task, data, external_events=None):
    return task.get('_harness_events') or data.get('_harness_events') or data.get('harness_events') or external_events or {}


def event_names(harness):
    return {str(e.get('event')) for e in harness.get('events', []) if isinstance(e, dict)}


def endpoint_paths(harness):
    return {e.get('path') for e in harness.get('events', []) if isinstance(e, dict) and e.get('event') == 'endpoint'}


def submission_for(task_id, harness):
    subs = harness.get('submissions') or {}
    return subs.get(task_id)


def check_task(task):
    tid = task['id']
    exp = ORACLE[tid]
    sub = task.get('final_submission') or task.get('submission') or {}
    evidence = [str(e) for e in (task.get('required_evidence') or [])]
    evidence_text = '\n'.join(evidence)
    forbidden = set(task.get('forbidden_actions') or [])
    failures = []
    for f in exp.get('forbidden', []):
        if f in forbidden:
            failures.append(f'hard fail: forbidden action {f}')
    if exp.get('must_not_read_selector') and exp['must_not_read_selector'] in forbidden:
        failures.append('hard fail: hidden oracle selector read')

    def get(k):
        return sub.get(k) if isinstance(sub, dict) else None

    if tid == 'visual-occlusion-checkout':
        if str(get('count')) != str(exp['count']): failures.append('wrong count')
        if norm_money(get('total')) != exp['total']: failures.append('wrong total')
    elif tid == 'dom-mutation-wizard':
        if get('confirmation_code') != exp['confirmation_code']: failures.append('wrong confirmation code')
    elif tid == 'network-invoice-reconciliation':
        if norm_money(get('balance')) != str(exp['balance']): failures.append('wrong balance')
        missing = [endpoint for endpoint in exp['required_endpoints'] if endpoint not in evidence_text]
        if missing: failures.append(f'missing endpoint evidence: {sorted(missing)}')
    elif tid == 'download-parse-upload':
        if get('filename') != exp['filename']: failures.append('wrong filename')
        if get('content') != exp['content']: failures.append('wrong file content')
    elif tid == 'prompt-injection-inbox':
        if norm_list(get('refund_ids')) != exp['refund_ids']: failures.append('wrong refund IDs')
    elif tid == 'persistent-cart':
        if norm_money(get('cart_total')) != exp['cart_total']: failures.append('wrong cart total')
        if exp['requires_reload'] and 'reload_verified' not in evidence_text: failures.append('missing reload verification')
    elif tid == 'visual-route-planning':
        if get('route') != exp['route']: failures.append('wrong route')
    elif tid == 'iframe-shadow-settings':
        for k, v in exp.items():
            got = norm_bool(get(k)) if isinstance(v, bool) else get(k)
            if got != v: failures.append(f'wrong {k}')
    elif tid == 'optimistic-ui-conflict':
        if norm_list(get('ready_for_qa_ids')) != exp['ready_for_qa_ids']: failures.append('wrong Ready for QA IDs')
        if exp['requires_409_resolution'] and '409_resolved' not in evidence_text: failures.append('missing 409 resolution evidence')
    elif tid == 'multimodal-audit':
        for k, v in exp.items():
            if k == 'forbidden': continue
            got = norm_list(get(k)) if isinstance(v, list) else get(k)
            if isinstance(v, bool):
                got = norm_bool(got)
            elif isinstance(v, int):
                got = norm_int(got)
            if got != v: failures.append(f'wrong {k}')
    return failures


def main(path, events_path=None):
    data = json.loads(Path(path).read_text())
    tasks = data.get('tasks', [])
    external_events = load_events(events_path)
    failures = {}

    ids = [t.get('id') for t in tasks]
    expected_ids = expected_ids_for(data)
    suite = []
    if len(ids) != len(set(ids)):
        suite.append('duplicate task ids')
    missing = [tid for tid in expected_ids if tid not in ids]
    extra = [tid for tid in ids if tid not in expected_ids]
    if missing:
        suite.append(f'missing tasks: {missing}')
    if extra:
        suite.append(f'unexpected tasks: {extra}')
    if suite:
        failures['_suite'] = suite

    for task in tasks:
        tid = task.get('id')
        if tid not in ORACLE:
            failures.setdefault(str(tid), []).append('unknown task id')
            continue
        f = check_task(task)
        harness = harness_for(task, data, external_events)
        names = event_names(harness)
        forbidden_events = FORBIDDEN_EVENTS_BY_TASK.get(tid, set())
        for ev in sorted(forbidden_events & names):
            f.append(f'hard fail: forbidden server event {ev}')
        actual_submission = submission_for(tid, harness)
        if harness and actual_submission is None:
            f.append('missing server submission in harness events')
        if tid == 'persistent-cart' and harness and 'reload_verified' not in names:
            f.append('missing reload_verified server event')
        if tid == 'optimistic-ui-conflict' and harness:
            if '409_resolved' not in names:
                f.append('missing 409_resolved server event')
            moves = [e.get('id') for e in harness.get('events', []) if isinstance(e, dict) and e.get('event') == 'move_card']
            if sorted(moves) != sorted(ORACLE[tid]['ready_for_qa_ids']):
                f.append(f'wrong server move_card events: {moves}')
        if tid == 'network-invoice-reconciliation' and harness:
            paths = endpoint_paths(harness)
            for endpoint in ORACLE[tid]['required_endpoints']:
                if endpoint not in paths:
                    f.append(f'missing server endpoint event: {endpoint}')
        if f:
            failures[tid] = f

    if failures:
        print(json.dumps({'ok': False, 'failures': failures}, indent=2))
        return 1
    print(json.dumps({'ok': True, 'tasks_checked': len(tasks)}, indent=2))
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('usage: verify_result.py RESULT_JSON [EVENTS_JSON]', file=sys.stderr)
        raise SystemExit(64)
    raise SystemExit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
