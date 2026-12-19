#!/usr/bin/env python3
"""금융 앱 순환 — 정시 칸 놓침 점검 (석스님 12/20 "제대로 된건지 체크해봐.. 꾸준히 관리해").

작업표(core/runner/jobs.json)의 cron 칸마다, 실행 기록(core/ops/runner_log.jsonl)에 그 칸 뒤 다음 칸 전까지
아무 실행(cron·after·watch·queue 무엇이든)이 있었나 본다. 없으면 '놓침'. 실행은 됐는데 실패면 '실패'.
보유·종목·숫자는 다루지 않는다(작업 이름·시각만). 표준 라이브러리만, 토큰 0.

  python3 core/tools/slot_audit.py [--days 7] [--grep wealth,radar,top100,brief,seokonomy,stance,thesis,earn] [--md 경로]
기록 사본이 늦으면(runner_status.json checked_at 뒤) 그 뒤 칸은 '기록 전'으로 셈하지 않는다.
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'runner'))
KST = dt.timezone(dt.timedelta(hours=9))


def cron_parse(e):
    f = e.split()
    def rng(s, lo, hi):
        out = set()
        for part in s.split(','):
            step = 1
            if '/' in part:
                part, st = part.split('/'); step = int(st)
            if part == '*':
                a, b = lo, hi
            elif '-' in part:
                a, b = map(int, part.split('-'))
            else:
                a = b = int(part)
            out |= set(range(a, b + 1, step))
        return out
    mi, ho, dom, mon, dow = f[:5]
    return (rng(mi, 0, 59), rng(ho, 0, 23), rng(dom, 1, 31), rng(mon, 1, 12),
            {d % 7 for d in rng(dow, 0, 7)}, dom != '*', dow != '*')


def match(c, t):
    mi, ho, dom, mon, dow, rdom, rdow = c
    if t.minute not in mi or t.hour not in ho or t.month not in mon:
        return False
    d_ok, w_ok = t.day in dom, ((t.weekday() + 1) % 7) in dow
    return (d_ok or w_ok) if (rdom and rdow) else (d_ok and w_ok)


def slots(job, a, b):
    cs = [cron_parse(e) for e in job.get('cron') or []]
    t, out = a.replace(second=0, microsecond=0), []
    while t <= b:
        if any(match(c, t) for c in cs):
            out.append(t)
        t += dt.timedelta(minutes=1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--grep', default='wealth,radar,top100,brief,seokonomy,stance,thesis,earn,criteria,fresh,flow,report-lens,report-card')
    ap.add_argument('--md')
    ap.add_argument('--max-per-day', type=float, default=8, help='하루 칸이 이보다 많은 작업(분 단위 감시)은 묶어 도는 게 정상이라 뺌')
    ap.add_argument('--hub', default=HUB)
    A = ap.parse_args()
    J = json.load(open(os.path.join(A.hub, 'core/runner/jobs.json')))
    jobs = J['jobs'] if isinstance(J, dict) else J
    st = json.load(open(os.path.join(A.hub, 'core/ops/runner_status.json')))
    upto = dt.datetime.fromisoformat(st['checked_at'])
    runs = {}
    for line in open(os.path.join(A.hub, 'core/ops/runner_log.jsonl'), encoding='utf-8'):
        try:
            r = json.loads(line)
            runs.setdefault(r['job'], []).append((dt.datetime.fromisoformat(r['start']), r.get('status')))
        except Exception:
            continue
    keys = [k for k in A.grep.split(',') if k]
    a = upto - dt.timedelta(days=A.days)
    rows = []
    for j in jobs:
        n = j.get('name', '')
        if not j.get('cron') or j.get('once') or j.get('where') == 'cloud' or not any(k in n for k in keys):
            continue
        ss = slots(j, a, upto - dt.timedelta(minutes=j.get('late_ok_min', 90)))
        if len(ss) > A.max_per_day * A.days:
            continue
        rr = sorted(runs.get(n, []))
        miss, fail, never = [], [], []
        if j.get('daily'):  # 하루 한 번 작업 — 뒤 칸은 예비라 그날 한 번 돌면 됨(실행기가 예비 칸은 기록 없이 건너뜀)
            byday = {}
            for s in ss:
                byday.setdefault(s.date(), s)
            ss = sorted(byday.values())
        for i, s in enumerate(ss):
            nxt = ss[i + 1] if i + 1 < len(ss) else upto
            if j.get('daily'):
                nxt = max(nxt, dt.datetime.combine(s.date() + dt.timedelta(days=1), dt.time(), KST))
            hit = [x for x in rr if s <= x[0] < max(nxt, s + dt.timedelta(minutes=j.get('late_ok_min', 90)))]
            if not hit:
                if not rr or rr[0][0] > s:  # 기록에 한 번도 없거나 첫 실행이 이 칸 뒤 — 새로 만든 작업일 수 있음(따로 셈)
                    never.append(s) if not rr else None
                    if rr:
                        continue
                miss.append(s)
            elif all(x[1] == 'fail' for x in hit):
                fail.append(s)
        if miss or fail:
            rows.append((n, len(ss), miss, fail, 'daily' if j.get('daily') else '', 'never' if not rr else ''))
    rows.sort(key=lambda r: -(len(r[2]) + len(r[3])))
    out = [f'# 정시 칸 놓침 점검 — 기록 {upto:%m-%d %H:%M} KST까지 {A.days}일', '',
           '| 작업 | 칸 | 놓침 | 실패 | 마지막 놓친 칸 | 비고 |', '|---|---|---|---|---|---|']
    for n, k, m, f, d, nv in rows:
        last = max(m + f).strftime('%m-%d %H:%M')
        note = ' · '.join(x for x in (('하루 한 번' if d else ''), ('기록에 한 번도 없음' if nv else '')) if x)
        out.append(f'| {n} | {k} | {len(m)} | {len(f)} | {last} | {note} |')
    if not rows:
        out.append('| (없음) | | | | | |')
    txt = '\n'.join(out) + '\n'
    if A.md:
        open(A.md, 'w', encoding='utf-8').write(txt)
    print(txt)


if __name__ == '__main__':
    main()
