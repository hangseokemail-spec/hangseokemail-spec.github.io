#!/usr/bin/env python3
"""금융 앱 순환 — 정시 칸 놓침 점검 (석스님 12/20 "제대로 된건지 체크해봐.. 꾸준히 관리해").

작업표(core/runner/jobs.json)의 cron 칸마다, 실행 기록(core/ops/runner_log.jsonl)에 그 칸 뒤 다음 칸 전까지
아무 실행(cron·after·watch·queue 무엇이든)이 있었나 본다. 없으면 '놓침'. 실행은 됐는데 실패면 '실패'.
보유·종목·숫자는 다루지 않는다(작업 이름·시각만). 표준 라이브러리만, 토큰 0.

  python3 core/tools/slot_audit.py [--days 7] [--grep wealth,radar,top100,brief,seokonomy,stance,thesis,earn] [--md 경로]
기록 사본이 늦으면(runner_status.json checked_at 뒤) 그 뒤 칸은 '기록 전'으로 셈하지 않는다.

한 번 작업(once) 놓침(12/20 알고리즘 점검 1차 ② — 12/19 brain-fallback-off-1219가 창 09:00~13:00 안에 한 번도 안 돎):
once_until(없으면 once+24시간)이 기록 사본 시각보다 앞인데 once 뒤 실행 기록이 0이면 '놓침'. --grep과 상관없이 모든 켜진 once 작업.
  --once-letter 를 주면 새로 놓친 것만 hq 편지 한 장(core/signal/hq/inbox/<YYYYMMDD-HHMM>-once-놓침.md),
  이미 알린 것은 core/ops/once_missed.json에 적어 두고 되풀이하지 않는다(once 값을 바꾸면 새 작업으로 봄).
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'runner'))
sys.path.insert(0, HERE)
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


def once_misses(jobs, runs, upto, days):
    """켜진 once 작업 가운데 창이 기록 사본 시각 전에 끝났는데 once 뒤 실행이 0인 것 [(이름, once, until)]."""
    out = []
    def p(x):
        t = dt.datetime.fromisoformat(x)
        return t if t.tzinfo else t.replace(tzinfo=KST)
    for j in jobs:
        if not j.get('once') or j.get('enabled', True) is False or j.get('where') == 'cloud' or not j.get('cmd'):
            continue
        try:
            t1 = p(j['once'])
            tu = p(j['once_until']) if j.get('once_until') else t1 + dt.timedelta(hours=24)
        except (TypeError, ValueError):
            continue
        if tu > upto or tu < upto - dt.timedelta(days=days):
            continue
        if not any(x[0] >= t1 - dt.timedelta(minutes=5) for x in runs.get(j['name'], [])):
            out.append((j['name'], j['once'], j.get('once_until') or '(+24시간)'))
    return out


def once_letter(hub, miss, upto):
    """새로 놓친 once만 hq 편지 — 알린 것은 core/ops/once_missed.json."""
    sp = os.path.join(hub, 'core/ops/once_missed.json')
    try:
        seen = json.load(open(sp, encoding='utf-8'))
    except (OSError, ValueError):
        seen = {}
    new = [m for m in miss if seen.get(m[0]) != m[1]]
    if not new:
        return None
    now = dt.datetime.now(KST)
    f = os.path.join(hub, 'core/signal/hq/inbox', f'{now:%Y%m%d-%H%M}-once-놓침.md')
    lines = [f'# 한 번 작업 놓침 {len(new)}건 — 창이 끝났는데 실행 기록 0 (slot_audit, 기록 {upto:%m-%d %H:%M} KST까지)',
             '- 보낸 곳: 서버 slot_audit(토큰 0) · 받는 곳: hq · 급함: 다음 정기 · 종류: 감시', '',
             '| 작업 | once | once_until |', '|---|---|---|']
    lines += [f'| {n} | {a} | {b} |' for n, a, b in new]
    lines += ['', '- 할 일 대안: 아직 필요한 일이면 once·once_until을 앞으로 옮겨 다시 한 번(once 값이 바뀌면 다시 돎), 필요 없으면 enabled:false.',
              '- 원인 보기: 그 시간대 core/ops/runner_log.jsonl 시간당 실행 수(자리 막힘) · 서버 state(once_done)·차례 보기 끊김(eval_next).']
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    seen.update({m[0]: m[1] for m in new})
    json.dump(seen, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return f


_BORN = {}      # {허브: {작업: 처음 들어간 시각}}
_STATUS = {}
BORN_SEC = 60   # git 한 번의 제한(초). 넘기면 모두 '모름'으로 두고 점검은 계속한다


def born_map(hub):
    """작업표(jobs.json) 기록을 한 번만 훑어 {작업: 처음 들어간 커밋 시각}. 얕은 사본의 경계 커밋에 이미 있던 작업은 언제 생겼는지 알 수 없어 뺀다.
    12/25: 작업마다 git log -S를 따로 불러(약 70번) 느린 서버에서 cycle_check가 240초를 넘겨 세 번 연달아 실패하던 것을 한 번으로 줄임."""
    import re, subprocess
    try:
        r = subprocess.run(['git', 'log', '--format=@@@%H %cI', '-p', '-U0', '--', 'core/runner/jobs.json'],
                           cwd=hub, capture_output=True, text=True, timeout=BORN_SEC)
        if r.returncode:
            return {}
        g = subprocess.run(['git', 'rev-parse', '--git-path', 'shallow'], cwd=hub, capture_output=True, text=True, timeout=10).stdout.strip()
        sh = os.path.join(hub, g)
        edge = set(open(sh).read().split()) if g and os.path.exists(sh) else set()
    except (OSError, subprocess.SubprocessError):
        return {}
    first, unknown, cur, t = {}, set(), None, None
    for line in r.stdout.splitlines():
        if line.startswith('@@@'):
            cur, iso = line[3:].split(' ', 1)
            t = dt.datetime.fromisoformat(iso).astimezone(KST)
            continue
        m = re.match(r'\+\s*(?:\{\s*)?"name": "([^"]+)"', line)
        if not m:
            continue
        if cur in edge:
            unknown.add(m.group(1))
        elif m.group(1) not in first or t < first[m.group(1)]:
            first[m.group(1)] = t
    return {k: v for k, v in first.items() if k not in unknown}


def born_at(hub, name):
    """작업이 작업표(jobs.json)에 처음 들어간 시각 — 실행기가 처음 본 때(runner_status의 init)가 있으면 그것, 못 찾으면 None(예전처럼 셈)."""
    init = ((_STATUS.get('jobs') or {}).get(name) or {}).get('init')
    if init:
        try:
            return dt.datetime.fromisoformat(init)
        except (TypeError, ValueError):
            pass
    if hub not in _BORN:
        _BORN[hub] = born_map(hub)
    return _BORN[hub].get(name)


def due(jobs, name, day=None):
    j = next((x for x in jobs if x.get('name') == name), None)
    if not j or j.get('enabled') is False:
        print(f'{name}: 켜진 작업이 없음'); return 1
    d0 = dt.datetime.combine(dt.date.fromisoformat(day) if day else dt.datetime.now(KST).date(), dt.time(), KST)
    got = slots(j, d0, d0 + dt.timedelta(hours=23, minutes=59))
    k = '월화수목금토일'[d0.weekday()]
    if got:
        print(f'{name} {d0:%m/%d}({k}): 정시 칸 ' + ', '.join(f'{x:%H:%M}' for x in got[:12]) + (f' 외 {len(got) - 12}개' if len(got) > 12 else ''))
        return 0
    nxt = slots(j, d0, d0 + dt.timedelta(days=8))
    print(f'{name} {d0:%m/%d}({k}): 정시 칸 없음, 안 도는 것이 정상' + (f'. 다음 칸 {nxt[0]:%m/%d %H:%M}' if nxt else ''))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--grep', default='*', help="쉼표로 이름 조각, '*'(기본) = 모든 작업 — 12/24 금융 총점검: 예전 목록에 chart·macro·morning·evo·pb·fund·regime·stock·ta·etf가 없어 실패가 안 보였음")
    ap.add_argument('--md')
    ap.add_argument('--max-per-day', type=float, default=8, help='하루 칸이 이보다 많은 작업(분 단위 감시)은 묶어 도는 게 정상이라 뺌')
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--due', help='작업 이름 — 그날(--date, 기본 오늘) 정시 칸이 있는지만 말한다. 칸이 없으면 안 돈 것이 정상이다')
    ap.add_argument('--date')
    ap.add_argument('--once-letter', action='store_true', help='새로 놓친 한 번 작업(once)이 있으면 hq 편지 한 장')
    A = ap.parse_args()
    J = json.load(open(os.path.join(A.hub, 'core/runner/jobs.json')))
    jobs = J['jobs'] if isinstance(J, dict) else J
    if A.due:
        return due(jobs, A.due, A.date)
    st = json.load(open(os.path.join(A.hub, 'core/ops/runner_status.json')))
    _STATUS.update(st)
    upto = dt.datetime.fromisoformat(st['checked_at'])
    runs = {}
    import runner_log
    first_seen = {}   # 12/24: 창 앞 기록까지 봐서 '새 작업'인지 가림(주 1회 작업 macro-eia가 새 작업으로 숨던 것)
    for r in runner_log.rows(A.hub, (upto - dt.timedelta(days=max(A.days + 2, 16))).date().isoformat()):
        try:
            t_ = dt.datetime.fromisoformat(r['start'])
            if r.get('status') != 'missed' and (r['job'] not in first_seen or t_ < first_seen[r['job']]):
                first_seen[r['job']] = t_
        except Exception:
            continue
    for r in runner_log.rows(A.hub, (upto - dt.timedelta(days=A.days + 2)).date().isoformat()):
        try:
            if r.get('status') == 'missed':   # watchdog이 적은 '안 돔' 줄은 실행이 아님
                continue
            runs.setdefault(r['job'], []).append((dt.datetime.fromisoformat(r['start']), r.get('status')))
        except Exception:
            continue
    # 12/20 B 연결: 상태 사본(checked_at)이 기록보다 늦게 오르면 기록 마지막 줄 시각까지 본다(0840 일감 대안 ①)
    last = max((t for v in runs.values() for t, _ in v), default=None)
    if last and last.tzinfo and last > upto:
        upto = last
    keys = [k for k in A.grep.split(',') if k]
    every = not keys or '*' in keys
    a = upto - dt.timedelta(days=A.days)
    rows = []
    for j in jobs:
        n = j.get('name', '')
        if not j.get('cron') or j.get('where') == 'cloud' or j.get('enabled') is False or not (every or any(k in n for k in keys)):
            continue
        a_j = a
        if not runs.get(n):   # 12/24: 기록에 한 번도 없는 작업은 작업표에 생긴 뒤의 칸만 센다(top100-daily-late가 만들기 전 칸까지 놓침으로 나옴)
            born = born_at(A.hub, n)
            if born and born > a_j:
                a_j = born
        ss = slots(j, a_j, upto - dt.timedelta(minutes=j.get('late_ok_min', 90)))
        if len(ss) > A.max_per_day * A.days:
            continue
        rr = sorted(runs.get(n, []))
        miss, fail, never = [], [], []
        if j.get('log_skip') is False:  # 12/22: '건너뜀'을 기록에 안 남기는 작업(radar-call-chase)은 기록만 보면 늘 놓침 — 상태 사본의 마지막 끝 시각으로 마지막 칸만 봄
            le = ((st.get('jobs') or {}).get(n) or {}).get('last_end')
            seen = max([x[0] for x in rr] + ([dt.datetime.fromisoformat(le)] if le else []), default=None)
            if ss and (seen is None or seen < ss[-1]):
                rows.append((n, len(ss), [ss[-1]], [], '', '', ''))
            continue
        # audit_daily(12/23 B 실행기 — 금융 순환 남은 빈 곳 0740): 실행기는 칸마다 그대로 돌리되(daily 아님) 뒤 칸이 '예비'인 작업.
        # skip_if·'이미 됨'으로 끝나는 예비 칸이 아침 자리 다툼에 사라져도 그날 한 번 돌았으면 놓침이 아니다(brief-fringe-src 06:15·06:45 등)
        day1 = bool(j.get('daily') or j.get('audit_daily'))
        if day1:  # 하루 한 번 작업 — 뒤 칸은 예비라 그날 한 번 돌면 됨(실행기가 예비 칸은 기록 없이 건너뜀)
            byday = {}
            for s in ss:
                byday.setdefault(s.date(), s)
            ss = sorted(byday.values())
        for i, s in enumerate(ss):
            nxt = ss[i + 1] if i + 1 < len(ss) else upto
            if day1:
                nxt = max(nxt, dt.datetime.combine(s.date() + dt.timedelta(days=1), dt.time(), KST))
            hit = [x for x in rr if s <= x[0] < max(nxt, s + dt.timedelta(minutes=j.get('late_ok_min', 90)))]
            if not hit:
                if not rr or rr[0][0] > s:  # 기록에 한 번도 없거나 첫 실행이 이 칸 뒤 — 새로 만든 작업일 수 있음(따로 셈)
                    never.append(s) if not rr else None
                    if rr:   # 12/24: 작업표에 생긴 시각으로 가림 — 주 1회 작업(macro-eia)의 놓침·실패가 '새 작업'으로 숨던 것
                        born = born_at(A.hub, n)
                        if (born is None or born > s) and not (first_seen.get(n) and first_seen[n] < s):
                            continue
                miss.append(s)
            elif all(x[1] == 'fail' for x in hit):
                fail.append(s)
        if miss or fail:
            rows.append((n, len(ss), miss, fail, ('daily' if j.get('daily') else '예비 칸 — 하루 한 번' if day1 else ''), 'never' if not rr else '',
                         rr[-1][1] if rr else ''))
    rows.sort(key=lambda r: -(len(r[2]) + len(r[3])))
    out = [f'# 정시 칸 놓침 점검 — 기록 {upto:%m-%d %H:%M} KST까지 {A.days}일', '',
           '| 작업 | 칸 | 놓침 | 실패 | 마지막 놓친 칸 | 비고 | 마지막 회차 |', '|---|---|---|---|---|---|---|']
    for n, k, m, f, d, nv, ls in rows:
        last = max(m + f).strftime('%m-%d %H:%M')
        note = ' · '.join(x for x in (('하루 한 번' if d else ''), ('기록에 한 번도 없음' if nv else '')) if x)
        out.append(f'| {n} | {k} | {len(m)} | {len(f)} | {last} | {note} | {ls or "-"} |')
    if not rows:
        out.append('| (없음) | | | | | | |')
    om = once_misses(jobs, runs, upto, A.days)
    out += ['', f'## 한 번 작업(once) 놓침 — 창이 끝났는데 실행 기록 0', '', '| 작업 | once | once_until |', '|---|---|---|']
    out += [f'| {n} | {a} | {b} |' for n, a, b in om] or ['| (없음) | | |']
    if A.once_letter and om:
        lf = once_letter(A.hub, om, upto)
        if lf:
            out += ['', f'hq 편지: {os.path.relpath(lf, A.hub)}']
    txt = '\n'.join(out) + '\n'
    if A.md:
        open(A.md, 'w', encoding='utf-8').write(txt)
    print(txt)


if __name__ == '__main__':
    main()
