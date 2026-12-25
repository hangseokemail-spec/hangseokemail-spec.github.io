#!/usr/bin/env python3
"""서버 실행 기록 읽기 — 본 파일(core/ops/runner_log.jsonl, 최근 8~9일)과 달 파일(core/ops/runner_log/2026-12.jsonl)을 이어서 준다.

나누기는 서버 runner-log 작업이 한다(core/runner/runner.py split_log, 12/22). 9일 안만 보면 본 파일로 충분하고, 더 옛것까지 볼 때 이것을 쓴다.
  python3 core/tools/runner_log.py --since 2026-12-01 [--job chart-daily]
"""
import argparse, glob, json, os

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def rows(hub=HUB, since=None):
    """since('YYYY-MM-DD')부터의 기록 한 줄씩(옛것 먼저). since가 없으면 모두. 깨진 줄은 건너뜀."""
    ops = os.path.join(hub, 'core', 'ops')
    files = [p for p in sorted(glob.glob(os.path.join(ops, 'runner_log', '*.jsonl')))
             if not since or os.path.basename(p)[:7] >= since[:7]]
    for p in files + [os.path.join(ops, 'runner_log.jsonl')]:
        try:
            f = open(p, encoding='utf-8')
        except OSError:
            continue
        with f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and (not since or str(r.get('start') or '')[:10] >= since):
                    yield r


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--since')
    ap.add_argument('--job')
    A = ap.parse_args()
    for r in rows(since=A.since):
        if not A.job or r.get('job') == A.job:
            print(json.dumps(r, ensure_ascii=False))
