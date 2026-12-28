#!/usr/bin/env python3
"""금융 앱 종가 마감 지킴이(app-fresh, 토큰 0) — 2026-12-23 금융 신선도.

계기: 12/23 09시에 타점·펀더멘털 저울·차트 시그널·석스 콜·시장국면이 모두 12/21 미국 종가였다
(시세 풀은 07:48에 12/22 종가를 받았는데 앱들이 시간 초과·아침 창 밀림으로 못 따라옴).

하는 일 (화~토, 미국 장 마감 다음 날 아침):
  1. 시세 풀(core/data/prices/status.json daily.us.expected)이 기대하는 미국 날짜를 기준으로 삼는다.
  2. 앱마다 '무엇의 날짜'를 읽어 기준보다 오래됐는지 본다(APPS 표 — 마감 시각 포함).
  3. 마감이 지났는데 오래됐고, 그 작업이 돌고 있지도 줄 서 있지도 않으면 서버 줄에 한 번 세운다(하루 두 번까지).
     앞 작업(needs)이 아직 오래됐으면 세우지 않고 '앞 작업 기다림'으로 적는다(석스 콜은 타점·저울 뒤).
  4. 마감 + 60분에도 오래됐으면 core/b/inbox/ 에 일감 한 장(앱마다 하루 한 장) — B 실행기가 원인을 본다.
  5. 결과는 core/ops/app_fresh.json(마지막 상태)과 화면용 한 줄 요약.

  python3 core/tools/app_fresh.py check [--hub .] [--root /srv/seoks] [--now ISO]   보기만
  python3 core/tools/app_fresh.py run   [--hub .] [--root /srv/seoks] [--now ISO]   줄 세우기·일감까지
"""
import argparse
import datetime as dt
import json
import os

KST = dt.timezone(dt.timedelta(hours=9))

# 앱 이름, 작업, 파일, 날짜 꺼내기, 마감(KST 시:분), 앞 작업
APPS = [
    # 12/24 석스님 "내일 브리프 오늘처럼 늦으면 안 돼": 브리프 08:20 잠금의 앞 단계 — 늦으면 줄 세움 + 전략실 경보(hq)
    dict(app='시세 풀(브리프)', job='prices-daily', file='core/data/prices/status.json', key=('daily', 'us', 'asof'), due='07:05', hq=True,
         risk='브리프는 시세 풀이 직전 미국 거래일 종가가 아니면 잠그지 않음(px_gate) — 08:20 잠금이 밀림'),
    dict(app='석스 브리프', job='brief-lock', file='core/brief/locked/{day}.json', key=('asof',), due='08:26', hq=True,
         risk='08:30 발행이 늦어짐 — core/brief/check/·runner_log에서 잠금이 왜 안 됐는지 봄'),
    dict(app='Stock 시세', job='stock-data', file='stock/data/meta.json', key=('us_expect',), due='07:40',
         stale=('us_stale_n', 30)),   # 12/25: us_expect는 받은 날짜가 아니라 '기대 날짜'라 시세가 묵어도 늘 통과했다 — 묵은 종목 수(약 1,650종목의 2%)도 함께 봄
    dict(app='시장국면', job='regime-daily', file='regime/verdict.json', key=('asof',), due='08:00'),
    dict(app='차트 시그널', job='chart-daily', file='chart/data/top10.json', key=('asof',), due='08:00'),
    dict(app='타점', job='ta-build', file='ta/data/index.json', key=('asof',), due='08:15'),
    dict(app='펀더멘털 저울', job='fund-daily', file='fund/index.json', key=('price_d',), due='09:30'),
    dict(app='석스 콜', job='pb-board', file='pb/board.json', key=('asof',), due='09:55', needs=['ta-build', 'fund-daily']),
    # 12/25 PR 315·339: pb-board가 같은 회차에 함께 쓰는 두 파일 — board만 새로 되고 이 둘이 옛 날짜로 남는 것을 잡음(줄 세움은 pb-board 한 번으로 묶임)
    dict(app='석스 콜 더 보기', job='pb-board', file='pb/extra.json', key=('asof',), due='09:55', needs=['ta-build', 'fund-daily']),
    dict(app='석스 콜 미래 그림', job='pb-board', file='pb/future.json', key=('asof',), due='09:55', needs=['ta-build', 'fund-daily']),
]
GRACE_B = dt.timedelta(minutes=60)
MAX_QUEUE = 2


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def norm(v):
    """'2026-12-22'·20261222·'2026-12-22T06:00' → '2026-12-22'."""
    if v is None:
        return None
    s = str(v)
    if len(s) == 8 and s.isdigit():
        return f'{s[:4]}-{s[4:6]}-{s[6:]}'
    return s[:10]


def expected(hub, now=None):
    """기대 미국 날짜 = 시세 풀이 적은 기대와 달력으로 구한 직전 미국 거래일 가운데 늦은 쪽(12/24: 풀이 아예 안 돌면 옛 기대가 남아 '괜찮음'으로 보이던 것)."""
    st = jload(os.path.join(hub, 'core', 'data', 'prices', 'status.json'), {}) or {}
    us = (st.get('daily') or {}).get('us') or {}
    exp = norm(us.get('expected'))
    try:
        import sys
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as P  # noqa
        cal = P.last_us_session(now).isoformat() if now else None
        if cal and (not exp or cal > exp):
            exp = cal
    except Exception:  # noqa: BLE001 — 달력을 못 읽으면 풀의 기대만
        pass
    return exp, norm(us.get('asof')), us.get('at')


def pick(hub, a, day):
    d = jload(os.path.join(hub, a['file'].format(day=day)), {}) or {}
    if a.get('stale') and (d.get(a['stale'][0]) or 0) > a['stale'][1]:
        return None
    v = d
    for k in a['key']:
        v = v.get(k) if isinstance(v, dict) else None
    return norm(v)


def brief_rest(hub, day):
    """그날 브리프 발행이 없나(미국 휴장 다음 날) — core/brief/tools/today.py 판정 그대로. 못 불러오면 False(전처럼 봄)."""
    try:
        import sys
        sys.path.insert(0, os.path.join(hub, 'core', 'brief', 'tools'))
        import today
        return not today.is_publish(day)
    except Exception:  # noqa: BLE001
        return False


def job_state(root, job):
    """(돌고 있음, 줄 서 있음, 오늘 줄 세운 횟수는 따로) — 실행기 상태 파일에서 읽기만."""
    running = False
    for f in sorted(os.listdir(os.path.join(root, 'state'))) if root and os.path.isdir(os.path.join(root, 'state')) else []:
        if f.startswith('state-') and f.endswith('.json'):
            js = ((jload(os.path.join(root, 'state', f), {}) or {}).get('jobs') or {}).get(job) or {}
            if js.get('last_start') and (not js.get('last_end') or js['last_end'] < js['last_start']):
                running = True
    queued = bool(root) and os.path.exists(os.path.join(root, 'state', 'queue', job))
    return running, queued


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['check', 'run'])
    ap.add_argument('--hub', default='.')
    ap.add_argument('--root', default=os.environ.get('RUNNER_ROOT', ''))
    ap.add_argument('--now')
    A = ap.parse_args()
    now = dt.datetime.fromisoformat(A.now) if A.now else dt.datetime.now(KST)
    if now.tzinfo is None:
        now = now.replace(tzinfo=KST)
    day = now.strftime('%Y-%m-%d')
    out_p = os.path.join(A.hub, 'core', 'ops', 'app_fresh.json')
    prev = jload(out_p, {}) or {}
    mem = prev.get('mem', {}) if prev.get('day') == day else {}
    exp, pool_asof, pool_at = expected(A.hub, now)
    rows, stale_jobs = [], set()
    if now.isoweekday() not in (2, 3, 4, 5, 6) or not exp:
        rows = []
    else:
        rest = brief_rest(A.hub, now.date())
        for a in APPS:
            got = pick(A.hub, a, day)
            if rest and a['job'] == 'brief-lock':   # 12/26 08:28: 휴장 다음 날이라 브리프가 없는데 '아직 없음' 경보를 보냄
                rows.append(dict(app=a['app'], job=a['job'], got=got, ok=True, why='브리프 없는 날(미국 휴장 다음 날)'))
                continue
            if got and got >= exp:
                rows.append(dict(app=a['app'], job=a['job'], got=got, ok=True))
                continue
            stale_jobs.add(a['job'])
    if exp and now.isoweekday() in (2, 3, 4, 5, 6):
        for a in APPS:
            if a['job'] not in stale_jobs:
                continue
            got = pick(A.hub, a, day)
            hh, mm = map(int, a['due'].split(':'))
            due = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            r = dict(app=a['app'], job=a['job'], got=got, ok=False, due=a['due'], late=now > due)
            if a['job'] not in ('prices-daily', 'brief-lock') and pool_asof and pool_asof < exp:
                r['why'] = f'시세 풀이 아직 {pool_asof}(기대 {exp})'
            elif now > due:
                m = mem.setdefault(a['job'], {'queued': 0, 'b': False})
                running, queued = job_state(A.root, a['job'])
                wait = [n for n in a.get('needs', []) if n in stale_jobs]
                if running:
                    r['why'] = '도는 중'
                elif queued:
                    r['why'] = '줄 서 있음'
                elif a['job'] == 'brief-lock':
                    r['why'] = '잠금 안 됨(잠금 작업이 08:59까지 3분마다 다시 해 봄)'
                elif wait:
                    r['why'] = '앞 작업 기다림: ' + ', '.join(wait)
                elif m['queued'] < MAX_QUEUE and A.mode == 'run' and A.root:
                    os.makedirs(os.path.join(A.root, 'state', 'queue'), exist_ok=True)
                    with open(os.path.join(A.root, 'state', 'queue', a['job']), 'w') as f:
                        f.write(now.isoformat())
                    m['queued'] += 1
                    r['why'] = f'마감 지나 줄 세움({m["queued"]}번째)'
                elif A.mode != 'run' or not A.root:
                    r['why'] = '마감 지남(run이면 줄 세움)'
                else:
                    r['why'] = '줄 세우기 두 번 다 씀'
                if a.get('hq') and not m.get('hq') and A.mode == 'run':   # 브리프 사슬은 마감 지나면 바로 전략실 경보(B 일감 60분을 기다리지 않음)
                    p = os.path.join(A.hub, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-경보-브리프-{a["job"]}.md')
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, 'w', encoding='utf-8') as f:
                        f.write(f'# 경보: {a["app"]}가 {a["due"]}에도 {got or "없음"}(기대 {exp}) — 브리프 08:30 위험\n\n'
                                f'- 보낸 곳: 서버 app-fresh(core/tools/app_fresh.py) · 받는 곳: hq · 급함: 즉시 · 종류: 경보\n'
                                f'- 지금 상태: {r["why"]}\n- 위험: {a["risk"]}\n'
                                f'- 할 일: core/ops/logtail.txt(지금 도는 작업·잠금)와 runner_log로 무엇이 막는지 보고, 막는 작업이 허브 기본 사본을 쥐었으면 그 뒤에 이 작업을 바로 세움. 키·판단 기준은 바꾸지 않음.\n')
                    m['hq'] = True
                    r['hq'] = os.path.relpath(p, A.hub)
                if now > due + GRACE_B and not m['b'] and A.mode == 'run':
                    p = os.path.join(A.hub, 'core', 'b', 'inbox', f'{now:%Y%m%d}-app-fresh-{a["job"]}.md')
                    if not os.path.exists(p):
                        os.makedirs(os.path.dirname(p), exist_ok=True)
                        with open(p, 'w', encoding='utf-8') as f:
                            f.write(f'# {a["app"]}({a["job"]})가 마감 {a["due"]} + 60분에도 {got} 종가(기대 {exp})\n\n'
                                    f'- 보낸 곳: 서버 app-fresh(core/tools/app_fresh.py) · 받는 곳: B 실행기 · 급함: 오늘 안\n'
                                    f'- 지금 상태: {r["why"]}\n'
                                    f'- 할 일: core/ops/runner_log.jsonl·core/ops/logtail.txt에서 {a["job"]} 실패·밀림 원인을 찾아 고치고 다시 돌린다. '
                                    f'판정 기준·가중은 바꾸지 않는다. 결과는 core/b/results/{now:%Y%m%d}/ 한 장.\n')
                        m['b'] = True
                        r['b'] = os.path.relpath(p, A.hub)
            rows.append(r)
    order = {a['app']: i for i, a in enumerate(APPS)}
    rows.sort(key=lambda r: order.get(r['app'], 99))
    late = [r for r in rows if not r['ok'] and r.get('late')]
    res = dict(_설명='금융 앱 종가 마감 지킴이 — core/tools/app_fresh.py', day=day, at=now.isoformat(timespec='minutes'),
               expected=exp, pool=dict(asof=pool_asof, at=pool_at), apps=rows, late=[r['app'] for r in late],
               line=('모두 ' + exp + ' 종가' if exp and rows and all(r['ok'] for r in rows) else
                     ('늦음: ' + ', '.join(f"{r['app']}({r.get('got')})" for r in late) if late else '마감 전')),
               mem=mem)
    if A.mode == 'run':
        os.makedirs(os.path.dirname(out_p), exist_ok=True)
        with open(out_p, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
            f.write('\n')
    print(json.dumps({k: res[k] for k in ('at', 'expected', 'line')}, ensure_ascii=False))
    for r in rows:
        print(('  ok ' if r['ok'] else '  늦음 ' if r.get('late') else '  전 ') + f"{r['app']:<8} {r.get('got')} {r.get('why', '')}")


if __name__ == '__main__':
    main()
