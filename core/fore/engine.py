#!/usr/bin/env python3
"""앞날 예보 (core/fore · 화면 /fore/). 1·3·6개월 앞을 확률로 말하고, 기한이 되면 스스로 채점한다.

  python3 core/fore/engine.py issue [--asof 날짜]   숫자 예보자들이 정해진 질문에 새 예보를 낸다(주 1회)
  python3 core/fore/engine.py settle                기한이 됐거나 이미 닿은 예보를 채점한다(날마다)
  python3 core/fore/engine.py build                 화면 자료 fore/data.json, 통합 PB용 fore/list.json
  python3 core/fore/engine.py signal                통합 PB용 JSON 하나(pb.forecast/1)
  python3 core/fore/engine.py daily                 settle + (토요일이면 issue) + build

지키는 것: 낸 예보(log/<날짜>.json)는 고치지 않는다. 결과는 settled.jsonl에 따로 붙인다.
값은 공동 시세 풀(core/data/prices.py)과 지표 장부(core/data/ledger.py)에서만 읽는다. FORE_ZIP이 있으면 그 자료로 돈다(시험).
"""
import argparse, calendar, datetime as dt, glob, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import odds  # noqa: E402
LOG, OUT = os.path.join(HERE, 'log'), os.path.join(HUB, 'fore'); PAPER = os.path.join(HUB, 'outlook')
KST = dt.timezone(dt.timedelta(hours=9))
VERSION = 'fore-1.0'
RULES = json.load(open(os.path.join(HERE, 'rules.json'), encoding='utf-8'))
BANK = json.load(open(os.path.join(HERE, 'bank.json'), encoding='utf-8'))


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True); t = p + '.tmp'
    json.dump(x, open(t, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(t, p)


# ── 자료 ──
def tickers():
    t = {'^GSPC', '^VIX', '^TNX', '^IRX', 'HYG', 'IEF', 'SPY', 'XLP', 'XLV', 'XLU'}
    for q in BANK['questions'] + BANK['more']:
        t |= {q['s'], q.get('b') or q['s']}
    return sorted((t | {x['s'] for x in RULES['sectors']}) - {'DEFEN'})


def world(asof=None):
    if os.environ.get('FORE_ZIP'):
        sys.path.insert(0, os.path.join(HERE, 'research'))
        import load
        w = load.load(os.environ['FORE_ZIP'])
        stale = []
    else:
        sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
        import prices
        past = np.load(os.path.join(HERE, 'past.npz')); cut = past['dates'][-1]       # 1985년부터 2026-12까지는 묶어 둔 것, 그 뒤만 풀에서
        got = prices.get_daily(tickers(), since=str(cut - np.timedelta64(40, 'D')), app='fore')
        d, px = splice(past, {t: [(r['date'], float(r['close'] if t[0] == '^' or '=' in t else (r['adjclose'] or r['close']))) for r in v if r['close']] for t, v in got.items()})
        last = str(d[-1])
        w = odds.World(d, px)
        stale = [t for t in tickers() if t not in got or got[t][-1]['date'] < str(np.datetime64(last) - 5)]
    if asof:
        k = w.d <= np.datetime64(asof); w = odds.World(w.d[k], {t: v[k] for t, v in w.px.items()})
    w.stale = stale
    return w


def splice(past, got):
    """묶어 둔 옛 시세 뒤에 새 시세를 잇는다. 배당이 붙으면 조정 종가의 과거가 통째로 바뀌므로, 겹치는 마지막 날의 비율로 옛 값을 맞춘다."""
    old = past['dates']
    if '^GSPC' not in got or not got['^GSPC']:
        raise SystemExit('S&P 500 시세가 없어 멈춤')
    new = np.array([a for a, _ in got['^GSPC']], dtype='datetime64[D]'); d = np.concatenate([old, new[new > old[-1]]]); px = {}
    for k, t in enumerate(past['names']):
        t = str(t); o = past['px'][:, k].astype(float); r = got.get(t) or []
        ds = np.array([a for a, _ in r], dtype='datetime64[D]'); v = np.array([b for _, b in r]); x = np.concatenate([o, np.full(len(d) - len(old), np.nan)])
        if len(r):
            i = np.searchsorted(ds, d, side='right') - 1; fresh = np.where((i >= 0) & ((d - ds[np.maximum(i, 0)]).astype(int) <= 7), v[np.maximum(i, 0)], np.nan)
            both = np.where(~np.isnan(o) & np.isin(old, ds))[0]
            if len(both) and t not in odds.DIFF and t != '^VIX':
                x[:len(old)] *= fresh[both[-1]] / o[both[-1]]
            x[len(old):] = fresh[len(old):]
        px[t] = x
    return d, px


def macro(sid, since):
    """지표 [(날짜, 값, 알려진 시각)]. 서버 장부가 먼저, 없으면 허브의 마지막 값 하나."""
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
        import ledger
        r = [(x['date'], x['value'], x['known_at']) for x in ledger.get_series([sid], since=since)[sid] if isinstance(x['value'], (int, float))]
    except Exception:  # noqa: BLE001 - 장부가 없는 곳에서도 채점은 이어진다
        r = []
    s = (jload(os.path.join(HUB, 'core', 'fresh', 'series_latest.json'), {}) or {}).get('series', {}).get(sid)
    if s and not r and isinstance(s['value'], (int, float)):
        r = [(s['date'], s['value'], s['known_at'])]
    return [x for x in r if x[0] >= since]


# ── 달력 ──
def closed():
    return set((jload(os.path.join(HUB, 'core', 'calendar.json'), {}) or {}).get('us', {}).get('closed', {}))


def due_date(asof, span):
    """기준일에서 기한만큼 간 날. span은 달 수이거나 '1w'(7일 뒤), 'ye'(올해의 끝, 12월에 내면 이듬해의 끝). 쉬는 날이면 그다음 거래일(연말은 앞 거래일)."""
    d = dt.date.fromisoformat(asof); off = closed()
    if span == 'ye':
        x = dt.date(d.year + (d.month == 12), 12, 31)
        while x.weekday() > 4 or x.isoformat() in off:
            x -= dt.timedelta(1)
        return x.isoformat()
    if span == '1w':
        x = d + dt.timedelta(7)
    else:
        y, m = divmod(d.month - 1 + span, 12); y += d.year; m += 1; x = dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))
    while x.weekday() > 4 or x.isoformat() in off:
        x += dt.timedelta(1)
    return x.isoformat()


PIN = (     # 날짜와 값을 못 박아 매주 다시 묻는 일: (닮은 질문, 값 정하는 법, 넘는 쪽, 물음, 짧은 이름)
    ('spx_up', lambda x: x[-1], 'end_up', '{due}에 S&P 500이 {level}보다 높다', 'S&P 500 {level} 위'),
    ('spx_dd10', lambda x: x[-1] * .9, 'touch_dn', '{due}까지 S&P 500이 {level}선에 닿는다({from} 값의 10% 아래)', 'S&P 500 {level} 닿음'),
    ('spx_ath', lambda x: np.max(x[-252:]), 'touch_up', '{due}까지 S&P 500이 {from}까지의 최고 {level}선을 넘는다', 'S&P 500 {level} 넘음'),
    ('semi_dd20', lambda x: x[-1] * .8, 'touch_dn', '{due}까지 반도체(SMH)가 {level}에 닿는다({from} 값의 20% 아래)', '반도체 SMH {level} 닿음'),
    ('y10_up', lambda x: round((x[-1] + .5) * 4) / 4, 'touch_up', '{due}까지 미국 10년 금리가 {level}%에 닿는다', '10년 금리 {level}% 닿음'),
    ('oil_up', lambda x: round(x[-1] * 1.15 / 5) * 5, 'touch_up', '{due}까지 브렌트유가 {level}달러에 닿는다', '유가 {level}달러 닿음'),
    ('vix30', lambda x: 30., 'touch_up', '{due}까지 공포지수 VIX가 30을 넘는다', '공포지수 30 넘음'))


def pinned(w, asof):
    """분기 끝마다 한 묶음. 분기 끝 100일 전의 종가로 값을 못 박고, 그 뒤 매주 똑같이 다시 묻는다.
    기한이 매주 밀리는 물음으로는 누가 먼저 알았는지 잴 수 없다(core/div lead.py). 이미 일어난 일은 다시 묻지 않는다."""
    out = []; now = dt.date.fromisoformat(asof)
    for y, m in [(now.year + k, m) for k in (0, 1) for m in (3, 6, 9, 12)]:
        end = dt.date(y, m, calendar.monthrange(y, m)[1]); t0 = end - dt.timedelta(100); left = (end - now).days
        if t0 > now or left <= 6 or y < 2027:     # 첫 묶음은 2027년 3월 말
            continue
        while end.weekday() > 4 or end.isoformat() in closed():
            end -= dt.timedelta(1)
        n = int(np.searchsorted(w.d, np.datetime64(t0.isoformat()), side='right'))
        for like, f, kind, title, short in PIN:
            q = next(x for x in BANK['questions'] if x['id'] == like); x = w.px[q['s']][:n]; x = x[~np.isnan(x)]; since = w.px[q['s']][n:]
            if not len(x):
                continue
            lv = round(float(f(x)), 2)
            if kind.startswith('touch') and np.any(since >= lv if kind == 'touch_up' else since <= lv):
                continue
            out.append(({**q, 'id': f'pin_{like}_{y}q{m // 3}', 'kind': kind, 'unit': 'level', 'k': lv, 'title': title.replace('{from}', f'{t0.month}월 {t0.day}일'), 'short': short}, '1m' if left <= 45 else '3m', end.isoformat()))
    return out


def asks(asof, w=None):
    """이번에 물을 것 [(질문, 기한 이름, 기한 날)]. bank의 17문항 × 1·3·6개월에, 기한마다 문턱이 다른 more와, 자료 w가 있으면 못 박은 물음을 더한다."""
    out = [(q, h, due_date(asof, m)) for q in BANK['questions'] for h, m in BANK['horizons'].items()]
    for q in BANK['more']:
        full = {**next((x for x in BANK['questions'] if x['id'] == q.get('like')), {}), **q}
        out += [({**full, 'k': k}, h, due_date(asof, BANK['horizons'].get(h, h))) for h, k in q['h'].items()]
    return out + (pinned(w, asof) if w is not None else [])


def sessions(a, b):
    off, x, n = closed(), dt.date.fromisoformat(a), 0; end = dt.date.fromisoformat(b)
    while x < end:
        x += dt.timedelta(1); n += x.weekday() < 5 and x.isoformat() not in off
    return n


# ── 섞기: 잘 맞힌 예보자의 몫이 커진다 ──
def who(name):
    return RULES['seats'].get(name, {'kind': 'num', 'label': name})


def blend(by, fam, weights):
    """확률의 로그 오즈를 몫대로 평균. market은 시장이 매긴 확률."""
    w = {k: weights.get(fam, {}).get(k, who(k).get('prior', {}).get(fam, 0)) for k in by}
    if not sum(w.values()):
        w = {k: 1 for k in by}
    s = sum(w.values()); z = sum(w[k] * math.log(p / (1 - p)) for k, p in by.items() if w[k]) / s
    return round(1 / (1 + math.exp(-z)), 3), {k: round(v / s, 3) for k, v in w.items() if v}


def numeric(w, q, n):
    """숫자 예보자 하나하나의 확률."""
    f = q['kind'].split('_')[0]; t = [len(w.d) - 1]; by, eff = {}, None
    for name, g in {'climo': odds.CLIMO, 'scaled': odds.SCALED}.items():
        p, e = odds.prob(w, q, n, t, g)
        if not np.isnan(p[0]):
            by[name] = round(float(p[0]), 3)
            if name == 'climo':
                eff = int(e[0])
    evo = [odds.prob(w, q, n, t, g)[0][0] for g in RULES['survivors'][f]]
    if evo and not np.isnan(evo).any():
        by['evo'] = round(float(np.mean(evo)), 3)      # 시험한 그대로, 다섯의 평균을 한 자리로
    return by, eff


def level(w, q):
    """문턱을 사람이 읽는 값으로. 견주는 질문이면 두 대상의 출발 값."""
    i = len(w.d) - 1
    if q.get('b'):
        return None
    p, k = w.path(q)[i], w.threshold(q)[i]
    return float(p + k if q['s'] in odds.DIFF else math.exp(p + k))


def settle_one(it, w, today):
    """→ (0/1/None, 닿은 날이나 기한, 본 값). None이면 아직 모른다."""
    r = it['resolve']
    if r['type'] == 'px':
        x = w.px.get(r['s'])
        if x is None:
            return None, None, None
        sel = (w.d > np.datetime64(r['from'])) & (w.d <= np.datetime64(it['due'])); x, d = x[sel], w.d[sel]
        ok = ~np.isnan(x); x, d = x[ok], d[ok]
        over = len(w.d) and w.d[-1] >= np.datetime64(it['due'])
        if r['kind'].startswith('touch'):
            hit = np.where(x >= r['level'] if r['kind'] == 'touch_up' else x <= r['level'])[0]
            if len(hit):
                return 1, str(d[hit[0]]), float(x[hit[0]])
            return (0, it['due'], float(x[-1])) if over and len(x) else (None, None, None)
        if not over or not len(x):
            return None, None, None
        if r.get('b'):      # 조정 종가는 배당 때 과거가 바뀌므로 두 대상의 수익률을 지금 자료로 다시 잰다
            j = np.searchsorted(w.d, np.datetime64(r['from'])); e = np.searchsorted(w.d, np.datetime64(it['due']), side='right') - 1
            v = float(np.log(w.px[r['s']][e] / w.px[r['s']][j]) - np.log(w.px[r['b']][e] / w.px[r['b']][j]))
            return int(v > 0), it['due'], round(v * 100, 2)
        if r.get('ref') == 'start':
            j = np.searchsorted(w.d, np.datetime64(r['from'])); v = float(x[-1] / w.px[r['s']][j] - 1)
            return int(v > 0 if r['kind'] == 'end_up' else v < 0), it['due'], round(v * 100, 2)
        return int(x[-1] > r['level'] if r['kind'] == 'end_up' else x[-1] <= r['level']), it['due'], float(x[-1])
    if r['type'] == 'macro':
        rows = [x for x in macro(r['s'], r['since']) if x[0] <= r.get('until', '9999')]
        for d, v, known in rows:
            if v >= r['level'] if r['op'] == '>=' else v <= r['level']:
                return 1, str(known)[:10], v
        late = (dt.date.fromisoformat(it['due']) + dt.timedelta(r.get('wait', 3))).isoformat()
        return (0, it['due'], rows[-1][1]) if today > late and rows else (None, None, None)
    m = (jload(os.path.join(HERE, 'manual.json'), {}) or {}).get(it['id'])      # 사건은 출처를 적어 손으로 가른다
    return (m['hit'], m['at'], m.get('value')) if m else (None, None, None)


def issues():
    return [jload(p) for p in sorted(glob.glob(os.path.join(LOG, '*.json')))]


def settled():
    p = os.path.join(HERE, 'settled.jsonl')
    return [json.loads(x) for x in open(p, encoding='utf-8')] if os.path.exists(p) else []


def settle(w, today):
    done = {x['id'] for x in settled()}; new = []
    for iss in issues():
        for it in iss['items'] + sector_items(iss):
            if it['id'] in done:
                continue
            hit, at, val = settle_one(it, w, today)
            if hit is not None:
                new.append({'id': it['id'], 'q': it['q'], 'h': it['h'], 'fam': it['fam'], 'group': it.get('group', it['q']), 'issued': iss['asof'], 'due': it['due'], 'at': at, 'value': val, 'hit': hit,
                            'p': it['p'], 'base': it.get('base'), 'by': it['by'], **({'code': it['code']} if it.get('code') else {})})
    if new:
        with open(os.path.join(HERE, 'settled.jsonl'), 'a', encoding='utf-8') as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + '\n' for x in new)
    return new


def sector_items(iss):
    """업종 표의 두 확률(시장보다 나음, 15% 하락)을 채점할 수 있는 모양으로."""
    out = []
    for s in iss['sectors']:
        a = {'q': 'sec_rel_' + s['s'], 'p': s['p_beat'], 'base': s['base_beat'], 'resolve': {'type': 'px', 's': s['s'], 'b': 'SPY', 'kind': 'end_up', 'from': iss['asof'], 'level': None}}
        b = {'q': 'sec_dd_' + s['s'], 'p': s['p_drop'], 'base': s['base_drop'], 'resolve': {'type': 'px', 's': s['s'], 'kind': 'touch_dn', 'from': iss['asof'], 'level': s['start'] * .85}}
        out += [{**x, 'id': f'{iss["asof"]}/{x["q"]}', 'h': '3m', 'due': s['due'], 'fam': 'sector', 'by': {}} for x in (a, b)]
    return out


def scored(rows, today):
    """채점에 넣을 것만. 일찍 닿은 것만 먼저 세면 '일어난 일'이 부풀려지므로, 같은 날 낸 예보는 기한이 된 뒤에 함께 센다."""
    return [r for r in rows if r['due'] <= today]


def weigh(rows, today):
    """무리(end·touch·event)마다 예보자의 몫 = 처음 몫 × exp(-로그 벌점의 합).
    같은 무리(시장, 업종, 금리…)의 질문은 한 번의 충격에 함께 맞고 함께 틀린다. 기간이 겹치면 그만큼 나눠 센다.
    몫의 바닥은 floor, 평범한 과거 빈도는 더 높은 바닥(seats의 floor)을 둬 밀려나지 않게 한다.
    채점된 호가 RULES['wait']보다 적으면 처음 몫을 그대로 쓴다(core/div RULES.md 3절. 일찍 몰아주면 운을 고르게 된다)."""
    out = {}; rows = scored(rows, today); early = len({r['issued'] for r in rows}) < RULES['wait']
    for fam in ('end', 'touch', 'event'):
        R = [r for r in rows if r['fam'] == fam]; pri = {k: v['prior'][fam] for k, v in RULES['seats'].items() if v.get('prior', {}).get(fam)}
        loss, n = dict.fromkeys(pri, 0.0), 0.0
        for r in R:
            same = sum(1 for x in R if x.get('group', x['q']) == r.get('group', r['q']) and abs((dt.date.fromisoformat(x['due']) - dt.date.fromisoformat(r['due'])).days)
                       < (dt.date.fromisoformat(r['due']) - dt.date.fromisoformat(r['issued'])).days)
            u = 0 if early else 1 / max(same, 1) * RULES['learn']; n += 1 / max(same, 1)
            for k in pri:
                p = r['by'].get(k, r['p'])      # 답하지 않은 예보자는 섞은 값과 같다고 친다
                loss[k] -= u * math.log(p if r['hit'] else 1 - p)
        lo = min(loss.values(), default=0); w = {k: pri[k] * math.exp(-(loss[k] - lo)) for k in pri}; s = sum(w.values()) or 1
        w = {k: max(v / s, RULES['seats'][k].get('floor', RULES['floor'])) for k, v in w.items()}; s = sum(w.values()) or 1
        out[fam] = {k: round(v / s, 4) for k, v in w.items()}; out[fam + '_n'] = round(n, 1)
    return out


def attention(it):
    """눈여겨볼 순서. 영향 50 + 확률 30 + 평소와 다른 정도 20."""
    imp = it.get('impact', 3); d = abs(it['p'] - it['base']) if it.get('base') is not None else 0.08
    parts = [['일어나면 내 주식에 미치는 영향', round(imp * 10, 1), 50], ['일어날 확률', round(it['p'] * 30, 1), 30], ['평소보다 다른 정도', round(min(d, .2) * 100, 1), 20]]
    return round(sum(x[1] for x in parts), 1), parts


def text(tpl, q, lv, ref, due):
    d = dt.date.fromisoformat(due); f = (lambda x: '' if not x else f'{x:,.0f}' if x >= 200 else f'{x:,.2f}'.rstrip('0').rstrip('.'))
    return tpl.replace('{due}', ('' if (d.month, d.day) != (12, 31) else f'{d.year}년 ') + f'{d.month}월 {d.day}일').replace('{level}', f(lv)).replace('{ref}', f(ref)).replace('{k}', f'{abs(q.get("k") or 0):g}')


def fan(w):
    """S&P 500이 앞으로 있을 만한 폭. 과거 움직임을 그대로 센 것과 요즘 출렁임에 맞춘 것을 반씩 섞은 분위수."""
    q = {'id': 'fan', 's': '^GSPC', 'kind': 'end_up', 'k': 0, 'unit': 'pct'}; v = w.vol(q, 'e20'); x = float(w.px['^GSPC'][-1]); out = []
    for n in (0, 5, 10, 21, 42, 63, 84, 105, 126):
        if n:
            y = w.move(q, n); ok = ~np.isnan(y) & ~np.isnan(v)
            z = np.concatenate([y[ok], y[ok] / v[ok] * v[-1]])
            out.append([n] + [round(x * math.exp(a), 1) for a in np.percentile(z, [5, 25, 50, 75, 95])])
        else:
            out.append([0] + [round(x, 1)] * 5)
    return out


def scenarios(w, items, view):
    """겹치지 않는 네 갈래. 앞의 둘은 '10% 하락'·'저점 붕괴' 예보에서 바로 나오고, 나머지는 과거에 갈린 비율로 나눈다."""
    p = {i['q']: i for i in items if i['h'] == '6m'}
    if not all(k in p for k in ('spx_dd10', 'spx_newlow', 'spx_ath')):
        return []
    q = next(q for q in BANK['questions'] if q['id'] == 'spx_dd10'); n = sessions(str(w.d[-1]), p['spx_dd10']['due']); v, y = w.vol(q, 'e20'), w.path(q)
    low, end = -w.move(q, n), w.move({**q, 'kind': 'end_up'}, n); s = v[-1] / v; x = y[-1]
    lv = {k: p[k]['resolve']['level'] for k in ('spx_dd10', 'spx_newlow', 'spx_ath')}
    ok = ~np.isnan(low) & ~np.isnan(s); safe = np.concatenate([low[ok], low[ok] * s[ok]]) > math.log(lv['spx_newlow']) - x
    top = np.concatenate([end[ok], end[ok] * s[ok]]) > math.log(lv['spx_ath']) - x; share = float((safe & top).sum() / max(safe.sum(), 1))
    # 과거에 각 갈래로 간 때의 가운데 길(요즘 출렁임에 맞춤)
    g, h = (math.log(lv[k]) - x for k in ('spx_newlow', 'spx_ath')); g, deep = max(g, math.log(lv['spx_dd10']) - x), min(g, math.log(lv['spx_dd10']) - x)
    i = np.where(ok & ~np.isnan(end))[0]; lo, en = low[i] * s[i], end[i] * s[i]; mk = {'deep': lo <= deep, 'retest': (lo > deep) & (lo <= g), 'high': (lo > g) & (en > h), 'side': (lo > g) & (en <= h)}
    ns = [0, 10, 21, 42, 63, 84, 105, n]; way = {k: [[m, round(float(math.exp(x + np.median((y[i[c] + m] - y[i[c]]) * s[i[c]]))), 1)] for m in ns] if c.sum() >= 50 else [] for k, c in mk.items()}
    a = min(p['spx_dd10']['p'], p['spx_newlow']['p']); b = max(p['spx_dd10']['p'], p['spx_newlow']['p']) - a; c = 1 - a - b
    ps = {'high': c * share, 'side': c * (1 - share), 'retest': b, 'deep': a}; f = lambda k: f'{lv[k]:,.0f}'  # noqa: E731
    if lv['spx_newlow'] < lv['spx_dd10']:      # 저점이 더 멀면 두 갈래의 경계가 뒤바뀐다
        lv['spx_newlow'], lv['spx_dd10'] = lv['spx_dd10'], lv['spx_newlow']
    due = dt.date.fromisoformat(p['spx_ath']['due']); d = f'{due.month}월 {due.day}일'
    rule = {'high': f'{f("spx_newlow")}선을 지키고 {d}에 {f("spx_ath")}보다 높다', 'side': f'{f("spx_newlow")}선을 지키지만 {d}에 {f("spx_ath")}보다 낮다',
            'retest': f'종가가 {f("spx_newlow")}선을 깨지만 {f("spx_dd10")}선은 지킨다', 'deep': f'종가가 {f("spx_dd10")}선까지 내려간다'}
    return sorted([{'id': k, 'p': round(v, 3), 'rule': rule[k], 'way': way[k], **BANK['scenarios'][k], **view.get(k, {})} for k, v in ps.items()], key=lambda x: -x['p'])


def fill(x, items):
    """글 속의 {예보.기간}을 실제로 낸 확률로 바꾼다. 글과 숫자가 어긋나지 않게."""
    if isinstance(x, str):
        for i in items:
            k = i['id'].split('/')[1]; x = x.replace('{' + k + '}', f'{i["p"] * 100:.0f}%')
            if i.get('base') is not None:      # {예보.기간:평소}는 과거 빈도
                x = x.replace('{' + k + ':평소}', f'{i["base"] * 100:.0f}%')
        return x
    if isinstance(x, list):
        return [fill(v, items) for v in x]
    return {k: fill(v, items) for k, v in x.items()} if isinstance(x, dict) else x


def issue(w, today, extra=None):
    """정해진 질문에 새 예보. extra = AI 예보자의 답과 사건, 글(ai/<날짜>.json)."""
    asof = str(w.d[-1]); extra = extra or {}; path = os.path.join(LOG, asof + '.json')
    if os.path.exists(path):
        raise SystemExit(f'{asof} 예보는 이미 냈다. 낸 예보는 고치지 않는다.')
    wt = weigh(settled(), today); items = []; press = extra.get('press', {}); desk = extra.get('desk', {})

    def seat(key, by, fam):
        """기자들의 답과 그 평균을 더하고 섞는다. 데스크가 고른 질문은 데스크의 값(기자와 숫자 예보자의 범위 안)."""
        mine = {r: x['p'][key] for r, x in press.items() if key in x['p']}
        by.update(mine)
        if mine:
            by['avg'] = round(sum(mine.values()) / len(mine), 3)
        p, mix = blend(by, fam, wt); o = {'p': p, 'mix': mix, 'by': by}
        if key in desk:
            o.update(p=round(min(max(desk[key]['p'], min(by.values())), max(by.values())), 3), rule=p, desk={k: desk[key][k] for k in ('lead', 'why') if desk[key].get(k)})
        return o

    for q, h, due in asks(asof, w):
        if q['s'] in w.stale or np.isnan(w.path(q)[-1]):
            continue
        if q['kind'].startswith('touch') and w.kappa(q)[-1] <= 0:      # 이미 문턱을 넘은 일은 묻지 않는다
            continue
        lv, x = level(w, q), w.px[q['s']][-1]; by, n = numeric(w, q, sessions(asof, due)); w.forget()
        if not by:
            continue
        f = q['kind'].split('_')[0]; r = {'type': 'px', 's': q['s'], 'kind': q['kind'], 'from': asof, 'level': None if lv is None else round(lv, 4)}
        if q.get('b'):
            r['b'] = q['b']
        elif q['unit'] == 'pct' and q['k'] == 0:
            r['ref'] = 'start'
        tx = lambda t: text(t, q, lv, x, due)  # noqa: E731,B023
        it = {'id': f'{asof}/{q["id"]}.{h}', 'q': q['id'], 'h': h, 'due': due, 'fam': f, 'group': q['group'], 'title': tx(q['title']), 'short': tx(q['short']),
              'resolve': r, 'start': round(float(x), 4), 'base': by.get('climo'), 'cases': n, 'impact': q['impact'], 'tone': q['tone'], **seat(f'{q["id"]}.{h}', by, f),
              **{k: extra.get(k, {}).get(q['id']) or q[k] for k in ('why', 'prepare', 'flip')}}
        it['score'], it['parts'] = attention(it); items.append(it)
    void = dict(extra.get('void', {}))
    for e in extra.get('events', []):
        if e['id'] not in void and e['resolve']['type'] == 'macro':       # 묻기 전에 끝난 일은 예보가 아니다
            hit, at, _ = settle_one(e, w, today)
            if hit is not None:
                void[e['id']] = {'why': '묻기 전에 끝난 일', 'at': at}
        if e['id'] in void or e['due'] <= asof:
            continue
        it = {**{k: v for k, v in e.items() if k != 'market'}, 'id': f'{asof}/{e["id"]}', 'q': e['id'], 'fam': 'event', 'base': e.get('base'),
              **seat(e['id'], {'market': e['market']} if e.get('market') is not None else {}, 'event')}
        it['score'], it['parts'] = attention(it); items.append(it)
    order(items); coded(w, asof, items)
    sec = sectors(w, asof, extra, wt)
    doc = {'version': VERSION, 'asof': asof, 'made': dt.datetime.now(KST).isoformat(timespec='seconds'), 'kind': extra.get('kind', '정기'), 'weights': wt, 'items': sorted(fill(items, items), key=lambda x: -x['score']),
           'sectors': sec, 'fan': fan(w), 'scenarios': fill(scenarios(w, items, extra.get('scenarios', {})), items),
           **{k: fill(extra[k], items) for k in ('headline', 'lead', 'actions', 'calendar', 'sources', 'themes', 'flaws', 'reports', 'lone', 'word', 'spread', 'staff', 'caution') if k in extra}, **({'void': void} if void else {})}
    jsave(path, doc)
    return doc


def coded(w, asof, items):
    """기준 예보자: 표나 세는 규칙을 코드로 돌린 답(desk/seats.py coded). 뒤에서 채점만 하고 낸 확률에는 섞지 않는다."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'desk')); C = __import__('seats').coded(w, asof)
    for it in items:
        c = {k: v[f'{it["q"]}.{it["h"]}'] for k, v in C.items() if f'{it["q"]}.{it["h"]}' in v}
        if c:
            it['code'] = c


def order(items):
    """닿는 예보는 기한이 길수록 확률이 줄 수 없다. 어긋나면 가까운 기한 값으로 맞추고 표시한다."""
    for q in {i['q'] for i in items if i['fam'] == 'touch'}:
        last = 0
        for it in sorted((i for i in items if i['q'] == q), key=lambda i: i['due']):
            if it['p'] < last:
                it['p'] = last; it['fixed'] = True; it['score'], it['parts'] = attention(it)
            last = it['p']


def sectors(w, asof, extra, wt):
    """업종 ETF마다 석 달 안에 시장보다 나을 확률과 15% 넘게 빠질 확률. 두 확률 모두 나중에 채점한다."""
    due = due_date(asof, 3); n = sessions(asof, due); out = []; view = extra.get('sector_view', {})
    for s in RULES['sectors']:
        if s['s'] in w.stale or np.isnan(w.px.get(s['s'], np.array([np.nan]))[-1]):
            continue
        a = {'id': 'sec_rel_' + s['s'], 's': s['s'], 'b': 'SPY', 'kind': 'end_up', 'k': 0, 'unit': 'pct'}
        b = {'id': 'sec_dd_' + s['s'], 's': s['s'], 'kind': 'touch_dn', 'k': -15, 'unit': 'pct'}
        pa, pb = numeric(w, a, n)[0], numeric(w, b, n)[0]; w.forget()
        if not pa or not pb:
            continue
        up, _ = blend(pa, 'end', wt); dn, _ = blend(pb, 'touch', wt); x = float(w.px[s['s']][-1])
        out.append({'s': s['s'], 'name': s['name'], 'p_beat': up, 'p_drop': dn, 'base_beat': pa['climo'], 'base_drop': pb['climo'], 'score': round((up * 100 + (1 - dn) * 100) / 2, 1), 'start': round(x, 4), 'due': due, **view.get(s['s'], {})})
    return sorted(out, key=lambda x: -x['score'])


# ── 화면 자료 ──
def report(rows, today):
    """성적: 브라이어 점수(0이 완벽, 0.25는 늘 50%라고 말한 것)와 평범한 과거 빈도와의 비교."""
    every = scored(rows, today); R = [r for r in every if r['fam'] != 'sector']; Z = [r for r in every if r['fam'] == 'sector']
    out = {'n': len(R), 'early': sum(r['due'] > today for r in rows)}
    if Z:
        out['sectors'] = {'n': len(Z), 'brier': round(sum((r['p'] - r['hit']) ** 2 for r in Z) / len(Z), 4), 'brier_base': round(sum((r['base'] - r['hit']) ** 2 for r in Z) / len(Z), 4)}
    if R:
        b = lambda f, X: round(sum((f(r) - r['hit']) ** 2 for r in X) / len(X), 4)  # noqa: E731
        B = [r for r in R if r.get('base') is not None]
        out.update(brier=b(lambda r: r['p'], R), brier_base=b(lambda r: r['base'], B) if B else None, brier_same=b(lambda r: r['p'], B) if B else None)
        names = sorted({k for r in R for k in r['by']})
        out['seats'] = [{'id': k, 'n': len(X), 'brier': b(lambda r: r['by'][k], X), 'mix': b(lambda r: r['p'], X)} for k in names for X in [[r for r in R if k in r['by']]]]
        out['code'] = [{'id': k, 'n': len(X), 'brier': b(lambda r: r['code'][k], X), 'base': b(lambda r: r['base'], X), 'mix': b(lambda r: r['p'], X)} for k in sorted({k for r in B for k in r.get('code', {})}) for X in [[r for r in B if k in r.get('code', {})]]]
        out['calib'] = [{'lo': lo / 5, 'n': len(X), 'said': round(sum(r['p'] for r in X) / len(X), 3), 'was': round(sum(r['hit'] for r in X) / len(X), 3)}
                        for lo in range(5) for X in [[r for r in R if lo / 5 <= r['p'] < (lo + 1) / 5 + (lo == 4)]] if X]
        out['last'] = sorted(R, key=lambda r: r['at'], reverse=True)[:40]
    return out


def now_state(it, w):
    """열려 있는 예보가 지금 어디까지 왔나."""
    r = it['resolve']
    if r['type'] != 'px' or r['s'] not in w.px or np.isnan(w.px[r['s']][-1]):
        return None
    x = float(w.px[r['s']][-1]); o = {'now': round(x, 4)}
    if r.get('b'):
        j = np.searchsorted(w.d, np.datetime64(r['from'])); o['rel'] = round(float(np.log(w.px[r['s']][-1] / w.px[r['s']][j]) - np.log(w.px[r['b']][-1] / w.px[r['b']][j])) * 100, 2)
    elif r['level']:
        o['gap'] = round(r['level'] - x, 3) if r['s'] in odds.DIFF else round((r['level'] / x - 1) * 100, 2)
    return o


def roster():
    d = jload(os.path.join(HERE, 'desk', 'reporters.json'), {}) or {}
    return d.get('gone', []) + d.get('staff', [])


CODE_ONLY = {'climo', 'scaled', 'evo'}     # 이 셋뿐이면 기자에게 묻지 않고 과거 비율과 통계로만 낸 값


def build(w, today):
    I = issues()
    if not I:
        raise SystemExit('아직 낸 예보가 없다')
    S = settled(); done = {x['id']: x for x in S}; main = next((i for i in reversed(I) if i.get('headline')), I[-1]); cur = I[-1]
    fix = jload(os.path.join(HERE, 'errata.json'), {}) or {}       # 잠근 로그는 두고 화면 자료에서만 바로잡는 것(달력의 설명, 참고값의 안내)
    def deco(i):
        return [{**it, **({} if it['by'].keys() - CODE_ONLY else {'basis': 'stat'}), **fix.get('items', {}).get(it['id'], {}), 'state': now_state(it, w), 'done': {k: done[it['id']][k] for k in ('hit', 'at', 'value')} if it['id'] in done else None} for it in i['items']]
    for i in {id(x): x for x in (main, cur)}.values():
        i['calendar'] = [{**c, **{k: v for k, v in fix.get('calendar', {}).get(f"{c['d']}|{c['name']}", {}).items() if k != 'was'}} for c in i.get('calendar', [])]
    d = {'version': VERSION, 'made': dt.datetime.now(KST).isoformat(timespec='seconds'), 'price_asof': str(w.d[-1]), 'stale': w.stale, 'issue': {**main, 'items': deco(main)}, 'latest': None if cur is main else {**cur, 'items': deco(cur)},
         'spx': [[str(a), round(float(b), 2)] for a, b in zip(w.d[-190:], w.px['^GSPC'][-190:])],
         'seats': {**RULES['seats'], **{x['id']: {'label': x['name'], 'press': True} for x in roster()}}, 'weights': weigh(S, today), 'proof': RULES['proof'], 'record': report(S, today),
         'history': [{'asof': i['asof'], 'kind': i['kind'], 'n': len(i['items']), 'done': sum(it['id'] in done for it in i['items'])} for i in I]}
    paper(I, done, today, w)
    jsave(os.path.join(OUT, 'data.json'), d); jsave(os.path.join(OUT, 'list.json'), signal(d))
    return d


def versus(iss, x, done, w):
    """시장과 견주는 글의 그림. 두 갈래(시장보다 더 오름, 덜 오름)와 그동안의 비율(기준일 = 100)."""
    it = next((i for i in iss['items'] if i['q'] == x['about'] and i['h'] == x['h'] and i['resolve'].get('b')), None)
    if not it:
        return None
    a, b = it['resolve']['s'], it['resolve']['b']; k = int(np.searchsorted(w.d, np.datetime64(iss['asof']), side='right')) - 1; y = w.px[a] / w.px[b]; y = y / y[k] * 100; r = done.get(it['id'])
    return {'name': it['short'], 'start': 100, 'rows': [{'name': '시장보다 더 오름', 'p': it['p'], 'tone': 'good'}, {'name': '시장보다 덜 오름', 'p': round(1 - it['p'], 3), 'tone': 'bad'}], 'hit': None if not r else 0 if r['hit'] else 1,
            'line': [[str(d), round(float(v), 2)] for d, v in zip(w.d[max(0, k - 190):], y[max(0, k - 190):]) if not np.isnan(v)]}


def branches(iss, h, done):
    """그 기한의 S&P 500 네 갈래. 오름·크게 오름·크게 내림 예보에서 바로 나오므로 더하면 100%다."""
    it = {i['q']: i for i in iss['items'] if i['h'] == h}
    if not all(k in it for k in ('spx_up', 'spx_big_up', 'spx_big_dn')):
        return None
    up, hi, lo = (it[k]['p'] for k in ('spx_up', 'spx_big_up', 'spx_big_dn')); hi, lo = min(hi, up), min(lo, 1 - up); st = it['spx_up']['start']; a, b = it['spx_big_up']['resolve']['level'], it['spx_big_dn']['resolve']['level']
    f = lambda x: f'{x:,.0f}'; out = [('크게 오름', hi, f'{f(a)} 위', 'good'), ('조금 오름', up - hi, f'{f(st)}~{f(a)}', 'good'), ('조금 내림', 1 - up - lo, f'{f(b)}~{f(st)}', 'bad'), ('크게 내림', lo, f'{f(b)} 아래', 'bad')]  # noqa: E731
    r = done.get(it['spx_up']['id']); v = None if not r else st * (1 + r['value'] / 100); hit = None if v is None else 0 if v > a else 1 if v > st else 2 if v > b else 3
    return {'start': st, 'hi': a, 'lo': b, 'rows': [{'name': n, 'p': round(p, 3), 'range': g, 'tone': t} for n, p, g, t in out], 'end': v and round(v, 1), 'hit': hit}


def paper(I, done, today, w):
    """읽는 전망(/outlook/). 호마다 파일 하나를 남기고, 첫 화면은 index.json 하나로 연다."""
    sys.path.insert(0, os.path.join(HERE, 'desk'))
    import desk
    J = [i for i in I if i.get('reports')]
    if not J:
        return
    out = PAPER; R = desk.staff(); rk = desk.review(today); by = {x['id']: x for x in rk['staff']}; reps = []; wins = {}
    for i in J:
        for x in i['reports']:
            wins.setdefault(x['lead'], []).append(x['kind']); mine = [t for t in i['items'] if t['h'] == x['h']]; short = {t['id'].split('/')[1]: t['short'] for t in i['items']}
            reps.append({**x, **({'trigger': [{**t, 'name': short.get(t['id'], '')} for t in x['trigger']]} if x.get('trigger') else {}), 'asof': i['asof'], 'branch': branches(i, x['h'], done), 'versus': versus(i, x, done, w) if x.get('about') else None, 'items': [{k: t.get(k) for k in ('id', 'short', 'title', 'p', 'base', 'tone', 'due')} | {'hit': done[t['id']]['hit'] if t['id'] in done else None} for t in mine if t['q'] not in ('spx_up', 'spx_big_up', 'spx_big_dn') and not t['q'].startswith('pin_')][:9]})
        press = {r: {k: v for k, v in a.items() if k in ('calls', 'odd', 'turns', 'articles', 'model', 'p', 'note', 'errors')} for r, a in desk.filed(i['asof']).items()}; path = os.path.join(out, 'issue', i['asof'] + '.json')
        q = {t['id'].split('/')[1]: {'short': t['short'], 'title': t['title'], 'h': t['h'], 'p': t['p'], 'base': t.get('base'), 'avg': t['by'].get('avg'), 'desk': t.get('desk')} for t in i['items']}
        if not os.path.exists(path):
            jsave(path, {'asof': i['asof'], 'staff': i.get('staff'), 'word': i.get('word'), 'spread': i.get('spread'), 'press': press, 'q': q})
    cur = desk.filed(J[-1]['asof']); by_q = {t['id'].split('/')[1]: t for t in J[-1]['items']}; far = {'1w': '1주', '1m': '1개월', '3m': '3개월', '6m': '6개월', 'ye': '연말'}
    now = {r: {'year': a['p'].get('spx_up.ye'), 'titles': [[x['kind'], x['title']] for x in a['articles']]} for r, a in cur.items()}      # 기자마다 이번 호에 한 말
    split = [{'title': f'{by_q[k]["short"]}, {far[by_q[k]["h"]]}', 'desk': by_q[k]['p'], 'p': {r: a['p'][k] for r, a in cur.items()}} for k in ('spx_up.3m', 'semi_rel.3m', 'oil_up.3m', 'spx_up.ye', 'spx_newlow.6m') if k in by_q and all(k in a['p'] for a in cur.values())]
    split = sorted(split, key=lambda x: min(x['p'].values()) - max(x['p'].values()))[:4]
    jsave(os.path.join(out, 'index.json'), {'made': dt.datetime.now(KST).isoformat(timespec='seconds'), 'latest': J[-1]['asof'], 'word': J[-1].get('word'), 'spread': J[-1].get('spread'), 'desk': rk['desk'], 'first_due': min(i['due'] for i in J[-1]['items']),
                                              'staff': [{**{k: r[k] for k in ('id', 'name', 'seat', 'line', 'lens', 'method', 'habit', 'from', 'mentor')}, 'model': R['models'][r['model']]['label'], 'wins': len(wins.get(r['id'], [])), 'now': now.get(r['id']), **{k: by[r['id']][k] for k in ('n', 'issues', 'brier', 'vs')}} for r in R['staff']],
                                              'split': split,
                                              'filed': list(desk.filed(J[-1]['asof'])), 'gone': R['gone'], 'bench': R['bench'], 'spx': [[str(a), round(float(b), 2)] for a, b in zip(w.d[-420:], w.px['^GSPC'][-420:]) if not np.isnan(b)], 'issues': [i['asof'] for i in J], 'reports': reps[::-1]})
    jsave(os.path.join(out, 'hub.json'), {'items': [{'date': x['from'], 'label': f'{x["no"]}호', 'title': x['title'], 'summary': x['line'], 'kind': x['kind']} for x in reps[::-1][:12]]})


def signal(d):
    """통합 PB가 읽는 모양. 살까 말까를 정하지 않고, 앞으로의 위험과 날짜를 덧붙이는 데만 쓴다."""
    m = d['issue']; old = d['latest'] and dt.date.fromisoformat(d['latest']['asof']) - dt.date.fromisoformat(m['asof']) > dt.timedelta(35)
    i = d['latest'] if old else m      # 사건과 글이 든 정식 예보가 다섯 주를 넘기면 숫자만의 새 예보를 준다
    return {'schema': 'pb.forecast/1', 'engine': 'forecast', 'engine_version': VERSION, 'computed_at': d['made'], 'data_as_of': i['asof'],
            'valid_until': (dt.date.fromisoformat(i['asof']) + dt.timedelta(35)).isoformat(), 'headline': m.get('headline'), 'actions': m.get('actions', []), 'scenarios': [{k: x[k] for k in ('id', 'name', 'p', 'rule')} for x in i['scenarios']],
            'proof': {'passed': False, 'text': '예보의 실력은 낸 날부터 쌓이는 채점으로만 말한다', 'settled': d['record']['n'], 'brier': d['record'].get('brier'), 'brier_base': d['record'].get('brier_base')},
            'rows': [{'id': x['id'], 'title': x['title'], 'h': x['h'], 'due': x['due'], 'p': x['p'], 'base_rate': x.get('base'), 'score': x['score'], 'tone': x['tone'], 'group': x['group'],
                      'prepare': x['prepare'], 'flip': x['flip'], 'resolve': x['resolve'], 'done': x['done']} for x in i['items']],
            'sectors': [{k: s[k] for k in ('s', 'name', 'p_beat', 'p_drop', 'score', 'due')} for s in i['sectors']], 'calendar': m.get('calendar', []),
            'detail': {'url': 'https://seoks.app/fore/'}}


def main():
    a = argparse.ArgumentParser(); a.add_argument('cmd', choices=['issue', 'settle', 'build', 'signal', 'daily']); a.add_argument('--asof'); a.add_argument('--extra'); o = a.parse_args()
    if o.cmd == 'signal':
        print(json.dumps(jload(os.path.join(OUT, 'list.json')), ensure_ascii=False)); return
    w = world(o.asof); now = dt.datetime.now(KST); today = str(w.d[-1]) if o.asof else now.date().isoformat()
    if o.cmd in ('issue', 'daily'):
        x = jload(o.extra) if o.extra else None
        if o.cmd == 'issue' or (not issues() or w.d[-1] - np.datetime64(issues()[-1]['asof']) > np.timedelta64(7, 'D')):
            i = issue(w, today, x); print('예보', i['asof'], len(i['items']), file=sys.stderr)
    if o.cmd in ('settle', 'daily'):
        print('채점', len(settle(w, today)), file=sys.stderr)
    if o.cmd in ('build', 'daily'):
        build(w, today)


if __name__ == '__main__':
    main()
