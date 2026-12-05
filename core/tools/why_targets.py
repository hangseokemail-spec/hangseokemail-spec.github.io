#!/usr/bin/env python3
"""원인 카드 대상 목록 — 그날 '왜 움직였나'를 찾을 종목·섹터를 코드로 한 번에 고른다(토큰 0).

O-hq-원인카드(2026-12-05 선생님 09:00 "종목이 움직인 이유도 어차피 이유는 하나니까 한곳에서 한번만 찾고 그거 내용 나눠가지는 걸로").
찾는 곳은 풍향계 아침코멘트 4절 '웹 사실 조사' 하나 — 이 목록을 받아 한 종목 한 번만 조사하고,
결과를 core/data/why/<미국 날짜>.json(원인 카드)에 쓴다. 모양·읽는 곳은 core/data/why/README.md.

  python3 core/tools/why_targets.py [미국 날짜] [--board <풍향계 숫자판 JSON 경로>] [--no-fetch] [--print]

대상(겹치면 한 번만, 이유 꼬리표 why_for에 모두 남김):
  ① 풍향계 movers 규칙: S&P 500 강세 상위 3 + 약세 상위 3(현황판 gainers·losers 중 sp) + 시총 상위(mega) ±3%
  ② 52주 신고가·신저가 S&P 500 각 최대 15, 1일 수익률 큰 순(신고가는 현황판 nh_list, 신저가는 현황판 nl_list —
     없으면 공동 시세 풀에서 계산, 풀이 없는 곳(클라우드)에서는 건너뛰고 note에 남김)
  ③ Bridge 규칙 모델 보유(core/model/state.json)·최근 판 관심 종목(core/bridge/hold/) 중 ±3%
  ④ 섹터 ETF(XLK 등 11개) 1일 상·하위 2개 + 1개월(21거래일) 상·하위 1개 — 시세는 공동 시세 풀(core/data/prices.py)
결과: core/data/why/targets/<미국 날짜>.json (+ --print면 화면에도)
"""
import datetime as dt
import glob
import json
import os
import sys
import urllib.request

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
import prices  # noqa: E402

SITE = os.environ.get('SEOKS_SITE', 'https://seoks.app')
SECTOR_ETF = ['XLK', 'XLF', 'XLV', 'XLY', 'XLP', 'XLE', 'XLI', 'XLB', 'XLU', 'XLRE', 'XLC']
MOVE = 3.0       # ±3% 문턱(movers 시총 상위·Bridge 종목)
NHL_MAX = 15     # 신고가·신저가 각 최대


def arg(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else default
    return default


def load_board(us):
    """풍향계 숫자판 — 지정 경로 → 이웃 seoks 저장소 → 공개 주소 순."""
    p = arg('--board')
    cands = [p] if p else []
    for base in (os.environ.get('SEOKS_DIR'), os.path.join(os.path.dirname(HUB), 'seoks'), '/home/claude/seoks'):
        if base:
            cands.append(os.path.join(base, 'data', 'board', f'{us}.json'))
    for c in cands:
        if c and os.path.exists(c):
            return json.load(open(c, encoding='utf-8')), c
    url = f'{SITE}/seoks/data/board/{us}.json?t={int(dt.datetime.now().timestamp())}'
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'seoks-why'})
        return json.load(urllib.request.urlopen(req, timeout=30)), url
    except Exception as e:  # noqa
        return {}, f'못 읽음({e})'


def chg_series(rows):
    """일봉 행 목록 → (1일 %, 21거래일 %)."""
    px = [r.get('adjclose') or r.get('close') for r in rows if (r.get('adjclose') or r.get('close'))]
    d1 = round((px[-1] / px[-2] - 1) * 100, 2) if len(px) >= 2 else None
    m1 = round((px[-1] / px[-22] - 1) * 100, 2) if len(px) >= 22 else None
    return d1, m1


def main():
    pos = [a for a in sys.argv[1:] if not a.startswith('--') and sys.argv[sys.argv.index(a) - 1] not in ('--board',)]
    us = pos[0] if pos else prices.last_us_session().isoformat()
    fetch = '--no-fetch' not in sys.argv
    notes = []
    items = {}   # t -> {"t","chg","why_for":[...],"name"?}

    def add(t, chg, tag, name=None):
        if not t:
            return
        it = items.setdefault(t, {'t': t, 'chg': chg, 'why_for': []})
        if it.get('chg') is None and chg is not None:
            it['chg'] = chg
        if name and not it.get('name'):
            it['name'] = name
        if tag not in it['why_for']:
            it['why_for'].append(tag)

    board, bsrc = load_board(us)
    if board and board.get('date') not in (None, us):
        notes.append(f'현황판 날짜 {board.get("date")} ≠ {us}')
    if not board:
        notes.append(f'풍향계 숫자판 없음 — {bsrc}')

    # ① movers
    g = [r for r in board.get('gainers') or [] if r.get('sp')]
    lo = [r for r in board.get('losers') or [] if r.get('sp')]
    for r in sorted(g, key=lambda r: -(r.get('chg') or 0))[:3]:
        add(r['t'], r.get('chg'), 'S&P500 강세 상위', r.get('name'))
    for r in sorted(lo, key=lambda r: (r.get('chg') or 0))[:3]:
        add(r['t'], r.get('chg'), 'S&P500 약세 상위', r.get('name'))
    for r in board.get('mega') or []:
        if r.get('chg') is not None and abs(r['chg']) >= MOVE:
            add(r['t'], r['chg'], '시총 상위 ±3%', r.get('name'))

    # ② 신고가·신저가 S&P 500
    nh = [r for r in board.get('nh_list') or [] if r.get('sp')]
    for r in sorted(nh, key=lambda r: -abs(r.get('chg') or 0))[:NHL_MAX]:
        add(r['t'], r.get('chg'), '52주 신고가')
    nl = [r for r in board.get('nl_list') or [] if r.get('sp', True)]
    if nl:
        for r in sorted(nl, key=lambda r: -abs(r.get('chg') or 0))[:NHL_MAX]:
            add(r['t'], r.get('chg'), '52주 신저가')
    elif prices.pool_dir():
        try:
            uni = json.load(open(os.path.join(HUB, 'chart', 'db', 'universe.json'), encoding='utf-8'))
            sp = [x['t'] for x in uni.get('list', []) if x.get('sp500')]
            since = (dt.date.fromisoformat(us) - dt.timedelta(days=380)).isoformat()
            r = prices.get_daily([t.replace('.', '-') for t in sp], since=since, app='why', allow_fetch=False)
            lows = []
            for t, b in r.items():
                rows = [x for x in b if x['date'] <= us]
                if len(rows) < 200 or rows[-1]['date'] != us:
                    continue
                low = min(x['low'] for x in rows[-252:-1] if x.get('low'))
                if rows[-1].get('low') and rows[-1]['low'] <= low:
                    lows.append((t, chg_series(rows)[0]))
            for t, c in sorted(lows, key=lambda x: -abs(x[1] or 0))[:NHL_MAX]:
                add(t, c, '52주 신저가')
            notes.append(f'신저가는 공동 시세 풀로 계산({len(lows)}개 중 최대 {NHL_MAX})')
        except Exception as e:  # noqa
            notes.append(f'신저가 계산 실패: {e}')
    else:
        notes.append('신저가 목록 없음 — 현황판 nl_list 없음(O-seoks-신저가목록 전)·공동 시세 풀 없는 곳')

    # ③ Bridge 규칙 모델 보유·관심 종목
    bt = set()
    try:
        st = json.load(open(os.path.join(HUB, 'core', 'model', 'state.json'), encoding='utf-8'))
        for m in (st.get('models') or {}).values():
            bt.update((m.get('pos') or {}).keys())
    except Exception as e:  # noqa
        notes.append(f'규칙 모델 보유 못 읽음: {e}')
    hold = sorted(glob.glob(os.path.join(HUB, 'core', 'bridge', 'hold', '20*.json')))
    if hold:
        try:
            bt.update(json.load(open(hold[-1], encoding='utf-8')).get('tickers') or [])
        except Exception:  # noqa
            pass
    bt = sorted(t for t in bt if t not in ('SGOV', 'BIL', 'SHV', 'CASH'))
    known = {r['t']: r.get('chg') for k in ('gainers', 'losers', 'mega', 'nh_list', 'top40') for r in board.get(k) or []}

    # ④ 섹터 ETF + ③에서 현황판에 없는 종목의 1일 등락은 공동 시세 풀(풀 없으면 야후 바로 — fetch 끄면 풀만)
    need = SECTOR_ETF + [t for t in bt if t not in known]
    since = (dt.date.fromisoformat(us) - dt.timedelta(days=45)).isoformat()
    try:
        r = prices.get_daily(need, since=since, app='why', allow_fetch=fetch)
    except Exception as e:  # noqa
        r = {}
        notes.append(f'시세 못 읽음: {e}')
    chg = {}
    for t, b in r.items():
        rows = [x for x in b if x['date'] <= us]
        if rows and rows[-1]['date'] == us:
            chg[t] = chg_series(rows)
        elif rows:
            notes.append(f'{t} 마지막 봉 {rows[-1]["date"]}(≠{us})')
    for t in bt:
        c = known.get(t, (chg.get(t) or (None,))[0])
        if c is not None and abs(c) >= MOVE:
            add(t, c, 'Bridge 모델 보유·관심 ±3%')

    sec = [(t, *chg[t]) for t in SECTOR_ETF if t in chg and chg[t][0] is not None]
    sectors = []
    if sec:
        by1 = sorted(sec, key=lambda x: -x[1])
        pick = [(x, '1일 상위') for x in by1[:2]] + [(x, '1일 하위') for x in by1[-2:]]
        m = [x for x in sec if x[2] is not None]
        if m:
            bym = sorted(m, key=lambda x: -x[2])
            pick += [(bym[0], '1개월 상위'), (bym[-1], '1개월 하위')]
        seen = {}
        for (t, d1, m1), tag in pick:
            s = seen.setdefault(t, {'s': t, 'chg': d1, 'chg_1m': m1, 'why_for': []})
            s['why_for'].append(tag)
        sectors = list(seen.values())
    else:
        notes.append('섹터 ETF 시세 없음')

    out = {'date': us, 'made': prices.now_kst().strftime('%Y-%m-%d %H:%M'), 'by': 'why_targets.py',
           'board': bsrc, 'items': sorted(items.values(), key=lambda x: -abs(x.get('chg') or 0)),
           'sectors': sectors, 'note': notes}
    d = os.path.join(HUB, 'core', 'data', 'why', 'targets')
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f'{us}.json')
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{p} · 종목 {len(out["items"])} · 섹터 {len(sectors)}' + (f' · 메모 {len(notes)}' if notes else ''))
    if '--print' in sys.argv:
        for it in out['items']:
            print(f"  {it['t']:6} {it.get('chg')}  {', '.join(it['why_for'])}")
        for s in sectors:
            print(f"  [섹터] {s['s']} 1일 {s['chg']} · 1개월 {s['chg_1m']}  {', '.join(s['why_for'])}")
        for n in notes:
            print('  메모:', n)


if __name__ == '__main__':
    main()
