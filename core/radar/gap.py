#!/usr/bin/env python3
"""이익 예상과 주가가 엇갈린 회사를 코드로 고르고, 매주 한 곳을 정하고, 지난 것을 채점한다(12/31 석스님이 고르신 보강 1번과 3번).

  python3 core/radar/gap.py --hub . [--ledger L] [--dry]    # core/data/gap.json, core/data/gap_log.json
- 위: 다음 회계연도 주당순이익 예상이 90일 새 5% 넘게 올랐는데 석 달 주가는 S&P 500보다 15%p 넘게 뒤처진 곳
- 아래: 예상이 5% 넘게 낮아졌는데 주가는 10%p 넘게 앞선 곳
- 이번 주 한 곳: 레이더와 TOP100에 모두 있는 '위' 가운데 두 달 안에 뽑히지 않은 곳. kick 변화에 나온 회사, 발표가 가까운 회사, 엇갈림이 큰 회사 차례. 월요일마다 바뀐다
- 채점: 목록에 처음 든 날의 주가를 적고, 60거래일 뒤 S&P 500보다 앞섰는지 센다. 매수 신호가 아니다. 30번이 모이기 전에는 화면에 비율을 띄우지 않는다
세 앱은 gap.json 하나를 함께 읽는다. 키와 AI를 쓰지 않는다."""
import argparse
import csv
import datetime as dt
import json
import os
import urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
CHIP = {'ASML', 'TSM', 'SKHY', 'ARM', 'FN', 'CRDO', 'AMKR'}      # S&P 500 밖의 기술 기업
UP, DOWN, BEHIND, AHEAD, HOLD, ENOUGH = 5, -5, -15, 10, 60, 30


def jl(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def top100():
    """TOP100의 회사 화면이 있는 곳. 못 받으면 빈 묶음이고 그 주는 레이더 명부에서만 고른다"""
    try:
        with urllib.request.urlopen(urllib.request.Request('https://seoks.app/top100/data/reports.json', headers={'User-Agent': 'Mozilla/5.0 seoks'}), timeout=15) as r:
            return set(json.load(r))
    except Exception as e:
        print('TOP100 명단 못 받음:', e)
        return set()


def est(hub):
    d = {}
    for f in ('yf_est_sp500.json', 'yf_est.json'):
        d.update((jl(os.path.join(hub, 'core/data', f)) or {}).get('data', {}))
    return d


def read(x):
    """→ (90일 전, 지금, 변화 %, 30일에 올린 사람, 내린 사람) 또는 None. 이익이 아주 작으면 %가 부풀어 뺀다"""
    q = (x.get('eps_trend') or {}).get('+1y') or {}
    a, b = q.get('90daysAgo'), q.get('current')
    n = ((x.get('earnings_estimate') or {}).get('+1y') or {}).get('numberOfAnalysts')
    if not a or not b or a < .5 or b <= 0 or (n is not None and n < 5):
        return None
    r = (x.get('eps_revisions') or {}).get('+1y') or {}
    return a, b, (b / a - 1) * 100, int(r.get('upLast30days') or 0), int(r.get('downLast30days') or 0)


def scan(hub, E):
    """→ 엇갈린 회사의 줄, 살핀 회사 수, 기준일"""
    out, seen, px = [], 0, {}
    ix = jl(os.path.join(hub, 'tech/data/index.json'))
    radar = set(ix['radar'])
    with open(os.path.join(hub, 'chart/db/sp500.csv'), encoding='utf-8') as f:
        IT = {r['Symbol'] for r in csv.DictReader(f) if r['GICS Sector'] == 'Information Technology'} | CHIP
    twin = {'GOOG', 'FOXA', 'NWSA', 'BRK-B'}       # 한 회사의 두 주식은 한 줄
    for r in ix['rows']:
        t = r[0]
        o = jl(os.path.join(hub, 'tech/data/t', t + '.json'))
        if not o or o['asof'] != ix['asof']:
            continue
        px[t] = o['px']
        e, rel = read(E.get(t) or {}), (o.get('rel') or {}).get('r3')
        if not e or rel is None or t in twin:
            continue
        seen += 1
        side = 'up' if e[2] >= UP and rel <= BEHIND else 'down' if e[2] <= DOWN and rel >= AHEAD else None
        if side:
            er = o.get('er') or {}
            out.append({'t': t, 'n': o['n'], 'side': side, 'eps0': round(e[0], 2), 'eps1': round(e[1], 2), 'eps': round(e[2], 1), 'rel': rel,
                        'up': e[3], 'dn': e[4], 'next': er.get('next'), 'left': er.get('left'), 'radar': t in radar, 'it': t in IT})
    return out, seen, ix['asof'], px


def about(days, today):
    """날짜가 아직 안 나온 회사의 다음 발표 달. 지난해 같은 때 발표한 날에서 어림한다"""
    for d in sorted(days or []):
        n = dt.date.fromisoformat(d) + dt.timedelta(days=364)
        if n > today:
            return n.month if (n - today).days <= 120 else None
    return None


def ask(x):
    """세 앱에 같은 글로 거는 질문"""
    last = ord(x['n'][-1])
    ga = '은' if 0xAC00 <= last <= 0xD7A3 and (last - 0xAC00) % 28 else '는' if 0xAC00 <= last <= 0xD7A3 else '의 주가는'
    if ga == '의 주가는':
        return f"{x['n']}의 이익 예상은 올랐는데 주가는 왜 뒤처졌을까"
    return f"{x['n']}{ga} 이익 예상이 올랐는데 주가는 왜 뒤처졌을까"


def weekly(rows, log, today, kick):
    """이번 주 한 곳. 주 안에서는 바꾸지 않는다"""
    mon = (today - dt.timedelta(days=today.weekday())).isoformat()
    W = log.setdefault('week', [])
    if W and W[-1]['from'] == mon:
        return W[-1]
    late = {w['t'] for w in W if w['from'] >= (today - dt.timedelta(days=60)).isoformat()}
    c = [x for x in rows if x['side'] == 'up' and x['radar'] and x['t'] not in late]
    if not c:
        return None
    both = top100()
    c = [x for x in c if x['t'] in both] or c
    x = max(c, key=lambda x: (x['t'] in kick, x['left'] is not None and x['left'] <= 30, x['eps'] - x['rel'], x['t']))
    W.append({'from': mon, 't': x['t'], 'n': x['n'], 'q': ask(x), 'eps0': x['eps0'], 'eps1': x['eps1'], 'eps': x['eps'], 'rel': x['rel'], 'next': x['next']})
    return W[-1]


def score(rows, log, asof, px):
    """처음 든 날을 적고, HOLD 거래일이 지난 것을 S&P 500과 견준다"""
    A = log.setdefault('seen', [])
    D = log.setdefault('days', [])
    if asof not in D:
        D.append(asof)
    open_ = {x['t'] for x in A if 'end' not in x}
    for x in rows:
        if x['t'] not in open_ and px.get(x['t']) and px.get('SPY'):
            A.append({'t': x['t'], 'side': x['side'], 'at': asof, 'px': px[x['t']], 'spy': px['SPY'], 'eps1': x['eps1']})
    for x in A:
        if 'end' in x or x['at'] not in D or len(D) - 1 - D.index(x['at']) < HOLD or not px.get(x['t']):
            continue
        x['end'], x['ex'] = asof, round((px[x['t']] / x['px'] - px['SPY'] / x['spy']) * 100, 1)
    done = {s: [x['ex'] for x in A if x['side'] == s and 'ex' in x] for s in ('up', 'down')}
    return {s: {'n': len(v), 'beat': sum(e > 0 for e in v), 'avg': round(sum(v) / len(v), 1), 'show': len(v) >= ENOUGH} if v else {'n': 0, 'show': False}
            for s, v in done.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    now = dt.datetime.now(KST)
    rows, seen, asof, px = scan(a.hub, est(a.hub))
    if seen < 400:
        raise SystemExit(f'예상과 주가를 함께 읽은 회사가 {seen}곳뿐이라 멈춤. 앞 자료를 그대로 둔다')
    kick = {}
    for c in (jl(os.path.join(a.hub, 'radar/kick.json')) or {}).get('changes', []):
        for k, w in (('win', '덕 보는 곳'), ('lose', '부담 지는 곳')):
            for x in c.get(k, []):
                kick.setdefault(x['t'], []).append([c['tag'], w])
    days = (jl(os.path.join(a.hub, 'core/data/earn_days.json')) or {}).get('d', {})
    for x in rows:
        x['kick'] = kick.get(x['t'], [])
        if not x['next']:
            x['about'] = about([d[0] for d in days.get(x['t'], [])], now.date())
    p = os.path.join(a.hub, 'core/data/gap_log.json')
    log = jl(p, {}) or {}
    out = {'asof': asof, 'at': now.isoformat(timespec='minutes'), 'of': seen, 'score': score(rows, log, asof, px), 'week': weekly(rows, log, now.date(), kick),
           'up': sorted((x for x in rows if x['side'] == 'up'), key=lambda x: (not x['radar'], x['rel'] - x['eps'])),
           'down': sorted((x for x in rows if x['side'] == 'down'), key=lambda x: (not x['radar'], x['eps'] - x['rel']))}
    print(asof, '살핀 곳', seen, '예상 위', len(out['up']), '예상 아래', len(out['down']), '이번 주', out['week'] and out['week']['q'])
    if a.dry:
        return
    for q, o in ((os.path.join(a.hub, 'core/data/gap.json'), out), (p, log)):
        with open(q + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(q + '.tmp', q)


if __name__ == '__main__':
    main()
