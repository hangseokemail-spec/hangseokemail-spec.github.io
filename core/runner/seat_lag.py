#!/usr/bin/env python3
"""자리 밀림 감시(12/25, 신선도 스레드) — 돌아야 할 작업이 자리를 못 잡고 오래 기다리면 몇 분 안에 알린다.

계기: 12/25 09:22~10:01 작은 자리(light) 작업이 40분 가까이 돌지 않았다(finance-map·약정 감시·share-news·후보 찾기).
서버는 살아 있었고 다른 작업은 돌아서, 노선도 스레드가 먼저 알아챘다. 상태 파일에는 그 기다림이 다 적혀 있다:
  - state/state-<줄>.json 의 jobs.<이름>.pending.at  (감시·뒤잇기·밀린 정시 칸이 기다리기 시작한 때)
  - state/queue/<이름>                               (깨움·줄 세움 파일, 파일 시각)
미룸(not_before가 앞날 — 밤 미룸·게임 시간)은 일부러 기다리는 것이라 세지 않는다.

    python3 core/runner/seat_lag.py run --state /srv/seoks/state --hub . [--warn 30] [--alarm 45]
결과: core/ops/seat_lag.json(늘), 크게 밀리면 core/signal/hq/inbox/<시각>-자리밀림.md(2시간에 한 장).
끝 코드는 늘 0 — 감시가 실패로 다시 돌며 자리를 더 잡지 않게.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

KST = dt.timezone(dt.timedelta(hours=9))


def now():
    return dt.datetime.now(KST)


def when(s):
    try:
        t = dt.datetime.fromisoformat(s)
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def lanes(hub):
    """작업 이름 → 작업표의 줄(작업표를 못 읽으면 빈 것 — 그때는 예전처럼 모든 상태 파일을 본다)."""
    try:
        with open(os.path.join(hub, 'core', 'runner', 'jobs.json'), encoding='utf-8') as f:
            return {j['name']: j.get('lane', 'main') for j in json.load(f)['jobs'] if j.get('enabled', True) is not False}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def scan(state, t, hub=None):
    """기다리는 작업 목록 [{job, why, since, min}].
    12/25 큰 자리 진단: 줄을 옮긴 작업의 옛 상태 파일 칸(radar-ko의 state-codex 12/12 등)이 유령으로 세지던 것 — 작업표의 줄 파일만 본다.
    12/26: main에서 다른 줄로 옮긴 작업(gh-secret-put·signal-watch 7,000분대)도 main의 옛 칸이 세지던 것 — runner.job_states와 같은 규칙으로, 제 줄의 상태 파일이 있으면 그것만 보고 없을 때(타이머 없는 줄)만 main을 본다."""
    out = {}
    ln = lanes(hub) if hub else {}
    files = sorted(glob.glob(os.path.join(state, 'state-*.json')))
    have = {os.path.basename(p)[6:-5] for p in files}
    for p in files:
        try:
            with open(p, encoding='utf-8') as f:
                st = json.load(f)
        except (OSError, ValueError):
            continue
        fl = os.path.basename(p)[6:-5]
        for name, js in (st.get('jobs') or {}).items():
            if ln and (name not in ln or fl != (ln[name] if ln[name] in have else 'main')):
                continue
            pd = js.get('pending') or {}
            at = when(pd.get('at'))
            nb = when(pd.get('not_before'))
            if not at or (nb and nb > t):
                continue
            # 처음 기다리기 시작한 때(since, 12/26 실행기 keep_since)부터. 기다리는 동안 한 번이라도 시작했거나 일부러 미뤘으면 그 뒤부터 잰다
            at = when(pd.get('since')) or at
            since = max([at] + [x for x in (None if pd.get('home_tried') and pd.get('since') else when(js.get('last_start')), nb) if x])
            out[name] = {'job': name, 'why': pd.get('why') or 'pending', 'since': since.isoformat(timespec='minutes'),
                         'min': int((t - since).total_seconds() // 60)}
    qd = os.path.join(state, 'queue')
    for p in sorted(glob.glob(os.path.join(qd, '*'))):
        name = os.path.basename(p)
        if ln and name not in ln:
            continue   # 꺼진 작업이 남긴 줄은 기다림이 아니다(12/29 firm-replay 751분, research-hub 469분)
        try:
            since = dt.datetime.fromtimestamp(os.path.getmtime(p), KST)
        except OSError:
            continue
        m = int((t - since).total_seconds() // 60)
        if name not in out or out[name]['min'] < m:
            out[name] = {'job': name, 'why': 'queue', 'since': since.isoformat(timespec='minutes'), 'min': m}
    return sorted(out.values(), key=lambda r: -r['min'])


def busy(state, t):
    """지금 도는 작업 [{job, since, min}]과 쥐인 잠금 이름(1/1: 17개가 밀렸는데 까닭을 보는 log-tail도 함께 밀려 무엇이 막는지 못 봄).
    job- 잠금이 실제로 쥐인 것만 돈다고 본다(옛 상태 칸의 유령을 빼려고). 잠금은 읽기로 열어 시험만 하고 바로 놓는다."""
    import fcntl
    held = []
    for p in sorted(glob.glob(os.path.join(state, 'locks', '*.lock'))):
        try:
            with open(p, encoding='utf-8') as fh:
                try:
                    fcntl.flock(fh, fcntl.LOCK_SH | fcntl.LOCK_NB)
                    fcntl.flock(fh, fcntl.LOCK_UN)
                except BlockingIOError:
                    held.append(os.path.basename(p)[:-5])
        except OSError:
            continue
    start = {}
    for p in glob.glob(os.path.join(state, 'state-*.json')):
        try:
            with open(p, encoding='utf-8') as f:
                jobs = json.load(f).get('jobs') or {}
        except (OSError, ValueError):
            continue
        for n, js in jobs.items():
            st = when(js.get('last_start'))
            if st and (n not in start or st > start[n]):
                start[n] = st
    rows = []
    for n in (h[4:] for h in held if h.startswith('job-')):
        st = start.get(n)
        rows.append({'job': n, 'since': st.isoformat(timespec='minutes') if st else None, 'min': int((t - st).total_seconds() // 60) if st else None})
    return sorted(rows, key=lambda r: -(r['min'] or 0)), [h for h in held if not h.startswith('job-')]


def run(state, hub, warn, alarm):
    t = now()
    rows = scan(state, t, hub)
    running, held = busy(state, t)
    late = [r for r in rows if r['min'] >= warn]
    worst = late[0]['min'] if late else 0
    level = '고장' if (worst >= alarm or len(late) >= 3) else ('늦음' if late else '정상')
    ops = os.path.join(hub, 'core/ops')
    os.makedirs(ops, exist_ok=True)
    jp = os.path.join(ops, 'seat_lag.json')
    try:
        with open(jp, encoding='utf-8') as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    res = {'at': t.isoformat(timespec='minutes'), 'state': level, 'warn_min': warn, 'alarm_min': alarm,
           'waiting': len(rows), 'late': late[:20], 'queue': [r['job'] for r in rows[:40]], 'running': running, 'held': held, 'letter_at': old.get('letter_at')}
    letter = None
    la = when(old.get('letter_at'))
    if level == '고장' and (not la or (t - la).total_seconds() > 7200):
        letter = os.path.join(hub, f"core/signal/hq/inbox/{t:%Y%m%d-%H%M}-자리밀림.md")
        os.makedirs(os.path.dirname(letter), exist_ok=True)
        body = ['# 서버 자리 밀림', '', '보낸 곳: 서버 seat-lag · 받는 곳: hq · 급함: 즉시', '',
                f'돌아야 할 작업 {len(late)}개가 {warn}분 넘게 자리를 못 잡았습니다(가장 긴 것 {worst}분). 서버는 살아 있고 차례만 밀린 상태입니다.', '']
        body += [f"- {r['job']}: {r['why']} · {r['since'][11:16]}부터 {r['min']}분" for r in late[:12]]
        body += ['', '대안: 먼저 core/runner/kick/log-tail.txt로 지금 도는 작업·잠금을 보고, 오래 쥔 작업이 있으면 그 작업을 제 사본(own_clone)·큰 자리로 옮기거나 간격을 늘립니다.',
                 '급한 작업이면 jobs.json에 starve_min을 붙여 먼저 돌게 합니다(순서는 신선도 스레드 한곳에서 바꿈).']
        with open(letter, 'w', encoding='utf-8') as f:
            f.write('\n'.join(body) + '\n')
        res['letter_at'] = t.isoformat(timespec='minutes')
    # 1/1: 하루 커밋 1,700개 가운데 261개가 이 파일 — 커밋 하나마다 서버의 사본 수십 벌이 다시 맞춰진다. 밀린 작업이 그대로면 20분에 한 번만 쓴다
    oa = when(old.get('at'))
    same = old.get('state') == level and [r.get('job') for r in old.get('late') or []] == [r['job'] for r in late[:20]] and 'running' in old
    if same and not letter and oa and (t - oa).total_seconds() < (1140 if level != '정상' else 3540):
        print(f'자리 밀림: {level} · 지난번과 같아 쓰지 않음')
        return res
    with open(jp, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f"자리 밀림: {level} · 기다림 {len(rows)} · {warn}분 넘음 {len(late)} · 가장 긴 것 {worst}분" + (f" · 편지 {letter}" if letter else ''))
    for r in late[:8]:
        print(f"  {r['job']} {r['why']} {r['min']}분")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--state', required=True)
    r.add_argument('--hub', default='.')
    r.add_argument('--warn', type=int, default=30)
    r.add_argument('--alarm', type=int, default=45)
    a = ap.parse_args(argv)
    try:
        run(a.state, a.hub, a.warn, a.alarm)
    except Exception as e:   # 감시가 넘어져 자리를 다시 잡지 않게
        print('자리 밀림 감시 실패', type(e).__name__, e)
    return 0


if __name__ == '__main__':
    sys.exit(main())
