#!/usr/bin/env python3
"""작업실 노선도 칸(map)을 서버 예약표와 실행 기록에서 만든다. 손으로 고치는 값은 아래 STOPS의 이름뿐이다.

python3 map_state.py jobs.json runner_status.json [기준 시각] > map.json
상태: run 지금 도는 중, rest 다음 시각을 기다림, late 제때 돈 기록이 없음, bad 실패, off 꺼 둠
종목, 비중, 금액은 읽지도 쓰지도 않는다.
"""
import datetime as D, json, re, sys

KST = D.timezone(D.timedelta(hours=9))
STOPS = [
    ('data', '자료 창고', 'archive', [
        ('시세', '^(prices-daily|toss-us-close|kis-us-close)$'), ('금리와 물가', '^(macro-us|macro-cmdty|feed-macro|macro-event-odds)$'),
        ('공시와 뉴스', '^(feed-sec|alpaca-news|index-watch)$'), ('실적 예상', '^(fh-earnings|yf-est|yf-est-sp500|radar-consensus)$'),
        ('ETF 바뀐 것', '^(etf-us-changes|etf-funetf-rise|rise-relay)$')]),
    ('view', '분석실', 'desk', [
        ('시장국면', '^regime-(daily|reports|arena)$'), ('실적 레이더', '^radar-(watch|rebuild|ko|sync)$'), ('TOP100', '^top100-(daily|px|fund)$'),
        ('저울', '^stock-(data|fund)$'), ('타점', '^ta-build$'), ('차트', '^chart-(daily|weekly|live)$')]),
    ('news', '신문사', 'write', [('새 브리프', '^(fresh-gate-brief|brief-(precheck|lock|release))$'), ('석코노미', '^seokonomy-(week|lock|release)$')]),
    ('acct', '알림과 계좌', 'broadcast', [('석스 콜', '^pb-(live|board)$'), ('자산관리사', '^wealth-(daily|score|push)$')]),
]
LINKS = [('data', 'news'), ('data', 'view'), ('view', 'acct')]


def _set(f, lo, hi):
    out = set()
    for p in f.split(','):
        m = re.fullmatch(r'(\*|\d+)(?:-(\d+))?(?:/(\d+))?', p)
        a, b = (lo, hi) if m[1] == '*' else (int(m[1]), int(m[2] or (hi if m[3] else m[1])))
        out |= set(range(a, b + 1, int(m[3] or 1)))
    return out


def near(crons, t, step):
    """t 뒤(step=1)나 앞(step=-1)에서 가장 가까운 예약 시각. 열흘 안에 없으면 None."""
    best = None
    for c in crons or []:
        mi, h, dom, mon, dow = c.split()
        M, H, A, N, W = _set(mi, 0, 59), _set(h, 0, 23), _set(dom, 1, 31), _set(mon, 1, 12), {x % 7 for x in _set(dow, 0, 7)}
        for k in range(11):
            d = (t + D.timedelta(days=k * step)).date()
            if d.day not in A or d.month not in N or d.isoweekday() % 7 not in W:
                continue
            L = [x for x in (D.datetime(d.year, d.month, d.day, a, b, tzinfo=KST) for a in H for b in M) if (x > t if step > 0 else x < t)]
            if L:
                x = min(L) if step > 0 else max(L)
                best = x if best is None or (x < best if step > 0 else x > best) else best
                break
    return best


def one(name, j, s, now, strict=False):
    last = s.get('last_ok') or s.get('last_end')
    r = {'last': last}
    if not j.get('enabled', True):
        return {**r, 's': 'off'}
    n, p = near(j.get('cron'), now, 1), near(j.get('cron'), now - D.timedelta(hours=1), -1)
    r['next'] = n and n.isoformat()
    if s.get('running') or s.get('state') == 'running':
        return {**r, 's': 'run'}
    if s.get('fail_streak', 0) > 0:
        return {**r, 's': 'bad'}
    return {**r, 's': 'late' if p and (not last or (D.datetime.fromisoformat(last) < p if strict else D.datetime.fromisoformat(last).date() < p.date())) else 'rest'}   # 하루 몫을 이미 했으면 남은 예약 시각에 조용해도 정상


def build(jobs, stat, now):
    J, S = {x['name']: x for x in jobs['jobs']}, stat['jobs']
    rank, stops = ['bad', 'late', 'run', 'rest', 'off'], []
    for sid, name, pic, apps in STOPS:
        A = []
        for an, pat in apps:
            R = [one(n, j, S.get(n, {}), now) for n, j in J.items() if re.search(pat, n)]
            on = [r for r in R if r['s'] != 'off']
            st = min((r['s'] for r in on), key=rank.index) if on else 'off'
            L = [r['last'] for r in R if r['s'] == st and r['last']]   # 늦음과 고장이면 바로 그 작업의 마지막 때
            A.append({'name': an, 's': st, 'last': max(L, default=None), 'next': min((r['next'] for r in on if r.get('next')), default=None)})
        stops.append({'id': sid, 'name': name, 'pic': pic, 'apps': A})
    m = one('finance-map', J['finance-map'], S.get('finance-map', {}), now, True)
    return {'built': stat['checked_at'], 'live': m['s'] in ('run', 'rest'), 'map_last': m['last'], 'stops': stops, 'links': LINKS}


if __name__ == '__main__':
    jobs, stat = (json.load(open(p, encoding='utf-8')) for p in sys.argv[1:3])
    now = D.datetime.fromisoformat(sys.argv[3] if len(sys.argv) > 3 else stat['checked_at'])
    json.dump(build(jobs, stat, now), sys.stdout, ensure_ascii=False, indent=1)
