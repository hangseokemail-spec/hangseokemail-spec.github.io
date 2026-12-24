"""VIX 한 원천 — 통합 자료실의 VIX는 이 파일이 만든 것 하나다 (2026-12-12 석스님 "VIX 받아오는 곳 통일 … 같은 문제 안 생기게").

규칙 원본: core/data/VIX.md

- 받는 곳은 공동 시세 풀 하나(prices.yahoo_daily — 16:15 ET 정산 + 5분 전 봉은 받지 않음).
- CBOE 공식 종가(core/series/us_cboe.json, macro_more.py cboe — 하루쯤 늦게 올라옴)가 오면 그 날짜는 공식값이 이긴다:
  풀 bars/^VIX.csv의 종가를 공식값으로 고쳐 쓴다 → 풀을 읽는 모든 앱이 같은 값을 본다.
- 결과 카드 core/series/vix.json(최근 값·전날·변화·원천·정산 여부·기간구조·최근 400일)을 앱이 읽는다.
  풀이 없는 자리(GitHub Actions·클라우드)는 이 파일을 읽는다.

사용: python3 core/data/vix.py build --hub .        (prices-daily·macro-more-daily 회차 끝에 붙어 돈다)
      python3 core/data/vix.py check --hub .        (풀·공식·카드가 서로 같은지 — 다르면 1)
"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prices as P  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
SYM = '^VIX'
TERM = {'vix9d': '^VIX9D', 'vix3m': '^VIX3M', 'vix6m': '^VIX6M'}
KEEP = 400          # 카드에 남길 날 수
TOL = 0.005         # 이보다 크게 다르면 공식값으로 고침(지수 소수 둘째 자리)


def settled_at(d):
    """그 미국 날짜 VIX 정산 시각(16:15 ET)을 KST로."""
    off = P._ny_offset(d)
    return (dt.datetime(d.year, d.month, d.day, 16, 15) - dt.timedelta(hours=off)).replace(tzinfo=dt.timezone.utc).astimezone(KST)


def cboe_official(hub):
    try:
        with open(os.path.join(hub, 'core', 'series', 'us_cboe.json'), encoding='utf-8') as f:
            data = json.load(f).get('data') or {}
    except (OSError, ValueError):
        return {}
    return {d: float(v['vix']) for d, v in data.items() if isinstance(v, dict) and isinstance(v.get('vix'), (int, float))}


def overlay_pool(off):
    """풀 bars/^VIX.csv 종가를 CBOE 공식값으로 고친다. → 고친 [(날짜, 옛 값, 공식값)]"""
    p = P.pool_dir()
    if not p:
        return []
    path = os.path.join(p, 'bars', P.fname(SYM) + '.csv')
    rows = P.read_bars(path)
    fixed = []
    for r in rows:
        o = off.get(r['date'])
        c = r.get('close')
        if o is not None and isinstance(c, (int, float)) and abs(c - o) > TOL:
            fixed.append((r['date'], c, o))
            r['close'] = o
            r['adjclose'] = o
    have = {r['date'] for r in rows}
    lost = [d for d in sorted(off) if rows and rows[0]['date'] < d < rows[-1]['date'] and d not in have]
    for d in lost:   # 야후가 비운 거래일(12/22)은 공식 종가로 줄을 새로 넣는다 — 빠진 채 두면 하루·1주 변화가 이틀 치로 계산된다
        rows.append(dict({k: None for k in rows[-1]}, date=d, close=off[d], adjclose=off[d], volume=0, div=0, split=0))
        fixed.append((d, None, off[d]))
    if fixed:
        P.write_bars(path, sorted(rows, key=lambda r: r['date']))
    return fixed


def build(hub):
    now = P.now_kst()
    off = cboe_official(hub)
    fixed = overlay_pool(off)
    since = (now.date() - dt.timedelta(days=int(KEEP * 1.6))).isoformat()
    r = P.get_daily([SYM] + list(TERM.values()), since=since, app='vix', allow_fetch=True)
    b = r.get(SYM) or []
    hist = []
    for x in b:
        c = x.get('close')
        if not isinstance(c, (int, float)):
            continue
        d = x['date']
        if d in off:
            hist.append([d, round(off[d], 2), 'cboe'])
        else:
            hist.append([d, round(c, 2), 'yahoo'])
    have = {h[0] for h in hist}
    if hist:   # 야후가 비운 날(12/22)은 공식값으로 메운다
        hist += [[d, round(v, 2), 'cboe'] for d, v in off.items() if hist[0][0] < d < hist[-1][0] and d not in have]
    hist = sorted(hist)[-KEEP:]
    if not hist:
        print('VIX: 풀·야후 모두 비어 카드 그대로')
        return 1
    last, prev = hist[-1], (hist[-2] if len(hist) > 1 else None)
    d_last = dt.date.fromisoformat(last[0])
    term = {}
    for k, s in TERM.items():
        tb = r.get(s) or []
        if tb and tb[-1].get('date') == last[0] and isinstance(tb[-1].get('close'), (int, float)):
            term[k] = round(tb[-1]['close'], 2)
    if term.get('vix3m'):
        term['vix_vix3m'] = round(last[1] / term['vix3m'], 3)
    card = {
        'what': 'VIX 한 원천 카드 — 통합 자료실의 VIX는 이것 하나(core/data/VIX.md). 앱은 직접 받지 말고 풀이나 이 파일을 읽는다',
        'rule': '16:15 ET 정산 + 5분 뒤 야후 정산값 → CBOE 공식 종가가 오면 공식값이 이김(풀까지 고침). 장 전·장중 값은 어떤 날짜의 종가로도 쓰지 않음',
        'by': 'core/data/vix.py build',
        'updated': now.strftime('%Y-%m-%d %H:%M KST'),
        'last': {'date': last[0], 'close': last[1], 'src': 'CBOE 공식' if last[2] == 'cboe' else '야후 정산값(16:15 ET 뒤)',
                 'official': last[2] == 'cboe', 'settled_at': settled_at(d_last).strftime('%Y-%m-%d %H:%M KST'),
                 'prev_date': prev[0] if prev else None, 'prev': prev[1] if prev else None,
                 'chg': round(last[1] - prev[1], 2) if prev else None,
                 'chg_pct': round((last[1] / prev[1] - 1) * 100, 2) if prev and prev[1] else None},
        'term': term,
        'pool_src': getattr(b, 'src', None),
        'fixed_today': [{'date': d, 'pool': a, 'cboe': o} for d, a, o in fixed][-20:],
        'hist': hist,
    }
    out = os.path.join(hub, 'core', 'series', 'vix.json')
    old = None
    try:
        with open(out, encoding='utf-8') as f:
            old = json.load(f)
    except (OSError, ValueError):
        pass
    if old and old.get('hist') == hist and old.get('term') == term and not fixed:
        print(f"VIX: 바뀐 것 없음 — {last[0]} {last[1]} ({card['last']['src']})")
        return 0
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(card, f, ensure_ascii=False, separators=(',', ':'))
    fx = f" · 공식값으로 고친 날 {len(fixed)}: " + ', '.join(f'{d} {a}→{o}' for d, a, o in fixed[-5:]) if fixed else ''
    print(f"VIX: {last[0]} {last[1]} ({card['last']['src']}) 전날 {card['last']['prev']} 변화 {card['last']['chg']}{fx}")
    return 0


def check(hub):
    """풀·CBOE 공식·카드가 같은 날짜에 같은 값인지. 다르면 줄마다 적고 1."""
    off = cboe_official(hub)
    try:
        with open(os.path.join(hub, 'core', 'series', 'vix.json'), encoding='utf-8') as f:
            card = {d: v for d, v, _ in json.load(f).get('hist', [])}
    except (OSError, ValueError):
        card = {}
    r = P.get_daily([SYM], since=(P.now_kst().date() - dt.timedelta(days=30)).isoformat(), app='vix-check', allow_fetch=False)
    pool = {x['date']: x['close'] for x in (r.get(SYM) or []) if isinstance(x.get('close'), (int, float))}
    bad = []
    for d in sorted(set(pool) | set(card))[-15:]:
        vals = {k: v for k, v in (('풀', pool.get(d)), ('카드', card.get(d)), ('CBOE', off.get(d))) if v is not None}
        if len(vals) > 1 and max(vals.values()) - min(vals.values()) > TOL:
            bad.append(f'{d} ' + ' · '.join(f'{k} {v:g}' for k, v in vals.items()))
    print('\n'.join(bad) if bad else 'VIX: 풀·카드·CBOE 모두 같음(최근 15일)')
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'check'])
    ap.add_argument('--hub', default='.')
    a = ap.parse_args()
    hub = os.path.abspath(a.hub)
    sys.exit(build(hub) if a.cmd == 'build' else check(hub))


if __name__ == '__main__':
    main()
