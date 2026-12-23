#!/usr/bin/env python3
"""브리프 그림 전수 점검 (2026-12-10 석스님 11:35 "차트는 옥타만의 문제가 아닌데 … 다른 것도 다 코드로 점검해서 제대로 나오는거지?")

그림마다 '그림이 그리는 자료의 마지막 값·기간 변화'와 '같은 화면에 적힌 숫자'를 같은 기준일·같은 기간으로 대조한다.
화면 코드(brief/desk.js·lib.js·wind.js·chart/app.js)와 같은 식으로 자료를 읽어 다시 계산할 뿐 — 화면을 띄우지 않는다(토큰 0).

    python3 core/brief/tools/figure_check.py [--ed 2026-12-10] [--md 결과.md] [--json]
    import figure_check; rows = figure_check.run(ed)   # [{fig, tab, src, shown, drawn, ok, what}]
    checks.figure_check(ed) → [(where, what)] — 어긋난 줄만(pre '고칠 것', lock 경고)

어긋남 기준: 값 ±0.3%(bp 계열은 ±1bp) · 변화 ±0.3%p(bp ±1bp) · 기준일 다름 · 기간 다름.
그림에 숫자가 없는 칸은 '자료 기준일 = 판 기준일'과 '빈 점·0으로 떨어지는 점 없음'만.

새 그림을 넣을 때 규칙(README '그림 규칙'): 그림을 그리는 함수는 <svg data-fig="<칸 id>" data-asof="<자료 기준일>" data-v="<마지막 값>">를 남기고,
이 파일 FIGS에 같은 id로 검사 한 줄을 더한다. selftest가 화면 코드의 data-fig 목록과 FIGS를 맞춰 보아 빠진 것을 알린다.
풍향계 자료(/seoks/data)는 SEOKS_DATA 환경 변수 → 허브 옆 seoks 저장소 → seoks.app 순서로 읽는다.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TOL = 0.3          # % · %p
TOL_BP = 1.0       # bp
NEED_ZERO_FREE = 64

# brief/desk.js SER와 같게(키 → 원천·칸·종류)
SER = {
    'spx': ('s', 'spx', 'pct'), 'ndx': ('s', 'ndx', 'pct'), 'vix': ('s', 'vix', 'pt'), 'us10y': ('s', 'us10y', 'bp'),
    'hy': ('s', 'lq_hy', 'bp'), 'dxy': ('s', 'dxy', 'pct'), 'wti': ('c', 'wti', 'pct'), 'gold': ('c', 'gold', 'pct'),
    'kospi': ('s', 'kospi', 'pct'), 'dji': ('s', 'dji', 'pct'), 'ixic': ('s', 'ixic', 'pct'), 'brent': ('c', 'brent', 'pct'),
    'natgas': ('c', 'natgas', 'pct'), 'silver': ('c', 'silver', 'pct'), 'copper': ('c', 'copper', 'pct'), 'sox': ('x', 'sox', 'pct'),
    'mem': ('m', 'ddr5', 'pct'),   # 12/15 Desk 메모리 현물(DRAMeXchange DDR5 16Gb) — core/series/mem_spot.json
}
SER_ASOF = {'us10y': 'us10y', 'hy': 'hy'}      # desk.js asofOf — latest.json asof 칸
LOCKTOK = {'vix': 'vix|last', 'us10y': 'us10y|last', 'spx': 'spx|last', 'ndx': 'ndx|last', 'dxy': 'dxy|last'}
TILES = ['spx', 'ndx', 'sox', 'vix', 'us10y', 'hy', 'dxy', 'wti', 'gold', 'kospi']
# 12/15 Desk 지표판(desk.js DK_ROWS)과 같게 — 브렌트 빠지고 메모리 현물 들어옴(원/달러는 Stock 가격 파일이라 여기서 안 봄)
DESK = ['spx', 'ndx', 'dji', 'vix', 'sox', 'mem', 'kospi', 'us10y', 'hy', 'dxy', 'gold', 'wti', 'natgas', 'silver', 'copper']
# 원천이 본래 하루 늦게 오는 계열(FRED 하이일드 등) — 늦음은 '원천 늦음'으로 적고 어긋남으로 세지 않음(그림·숫자는 같은 날)
LAG_OK = {'hy': 3, 'mem': 4}   # 메모리 현물은 대만 장 기준일(대만 휴장·하루 늦음)
# 화면 코드에 있는 그림 함수 — selftest가 이 목록과 FIGS를 맞춰 본다(새 그림이 생기면 둘 다 더함)
SCREEN_FIGS = {
    'brief/desk.js': ['tileSpark', 'spark', 'chartOpen', 'oddsChart', 'secChart', 'secRows', 'B.pulse', 'B.leaders', 'B.needles'],
    'brief/lib.js': ['mvSpark', 'dial'],
    'brief/wind.js': ['sparkSvg', 'histOpen'],
    'brief/chart.js': ['cardSvg', 'ddSvg'],
}


def J(*p):
    try:
        with open(os.path.join(ROOT, *p), encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


_SK = {}


def seoks(name):
    """풍향계 자료 data/<name>.json — SEOKS_DATA → ../seoks/data(서버 체크아웃·로컬) → seoks.app"""
    if name in _SK:
        return _SK[name]
    import glob as _glob
    cands = [os.environ.get('SEOKS_DATA') or '', os.path.join(os.path.dirname(ROOT), 'seoks', 'data'),
             *sorted(_glob.glob(os.path.join(os.path.dirname(ROOT), 'seoks@*', 'data'))),   # 서버 /srv/seoks/repos/all/seoks@main(12/15 — 자료 없음으로 눈멀던 일)
             os.path.join(os.path.dirname(ROOT), 'hangseokemail-spec', 'seoks', 'data'), '/home/user/hangseokemail-spec/seoks/data']
    for d in cands:
        p = os.path.join(d, name + '.json') if d else ''
        if p and os.path.exists(p):
            try:
                _SK[name] = json.load(open(p, encoding='utf-8'))
                return _SK[name]
            except (OSError, ValueError):
                pass
    try:
        req = urllib.request.Request(f'https://seoks.app/seoks/data/{name}.json', headers={'User-Agent': 'Mozilla/5.0 (seoks-figure-check)'})   # 기본 머리는 Cloudflare가 403(1010)
        with urllib.request.urlopen(req, timeout=15) as r:
            _SK[name] = json.loads(r.read().decode('utf-8'))
    except Exception:  # noqa: BLE001
        _SK[name] = None
    return _SK[name]


def px_rows(f):
    """Stock 가격 파일(d0·dd·c) → [(날짜, 값)] — desk.js pxSeries"""
    if not f or not f.get('c') or f.get('dd') is None:
        return []
    d = dt.date(int(str(f['d0'])[:4]), int(str(f['d0'])[4:6]), int(str(f['d0'])[6:8]))
    out = [(d.isoformat(), f['c'][0])]
    for i, g in enumerate(f['dd']):
        d = d + dt.timedelta(days=g)
        out.append((d.isoformat(), f['c'][i + 1]))
    return [p for p in out[-800:] if p[1] is not None]


def ser(k):
    src, col, _ = SER[k]
    if src == 's':
        s = seoks('series')
        if not s:
            return []
        c = (s.get('cols') or {}).get(col) or []
        return [(x, c[i]) for i, x in enumerate(s.get('dates') or []) if i < len(c) and c[i] is not None]
    if src == 'c':
        c = J('core', 'series', 'us_cmdty.json') or {}
        return [tuple(p) for p in ((c.get('hist') or {}).get(col) or []) if p[1] is not None]
    if src == 'm':
        m = J('core', 'series', 'mem_spot.json') or {}
        if not ((m.get('hist') or {}).get(col)):   # desk.js와 같게 — 비었으면 feed-industry 상태 줄
            m = ((J('core', 'data', 'feeds', 'status.json') or {}).get('feed-industry') or {}).get('mem_spot') or {}
        return [tuple(p) for p in ((m.get('hist') or {}).get(col) or []) if p[1] is not None]
    f = J('stock', 'data', 'px', 'IDX_SOX.json') or J('stock', 'data', 'px', 'SOXX.json')
    return px_rows(f)


def chg(a, kind, back=1):
    if len(a) <= back:
        return None
    x, y = a[-1][1], a[-1 - back][1]
    if x is None or y is None or (kind == 'pct' and not y):   # 12/10 두 번째 시각: 빈 점·0 하나로 칸 검사 전체가 멈추지 않게
        return None
    return (x - y) * 100 if kind == 'bp' else (x - y) if kind == 'pt' else (x / y - 1) * 100


def far(a, b, kind, level=None):
    """두 변화(같은 종류)가 기준 밖인가"""
    if a is None or b is None:
        return False
    if kind == 'bp':
        return abs(a - b) > TOL_BP
    if kind == 'pt':
        return abs(a - b) > max(0.01, abs(level or 0) * TOL / 100)
    return abs(a - b) > TOL


def vfar(a, b):
    return a is not None and b is not None and abs(a - b) > max(1e-9, abs(b) * TOL / 100)


def holes(vals):
    """빈 점·0으로 떨어지는 점 개수"""
    return sum(1 for v in vals if v is None or v == 0)


def fmtv(v, n=2):
    return '–' if v is None else (f'{v:+.{n}f}' if isinstance(v, (int, float)) else str(v))


def row(fig, tab, src, shown, drawn, bad, note=''):
    return {'fig': fig, 'tab': tab, 'src': src, 'shown': shown, 'drawn': drawn, 'ok': not bad, 'what': '; '.join(bad) if bad else (note or '일치')}


def nums_of(ed):
    e = J('core', 'brief', 'editions', f'{ed}.json') if ed else None
    if not e:
        ix = J('core', 'brief', 'editions', 'index.json') or {}
        L = ix.get('list') or ix.get('editions') or []
        last = (L[-1] if L and isinstance(L[-1], str) else (L[-1] or {}).get('ed') if L else None) if L else None
        e = J('core', 'brief', 'editions', f'{last}.json') if last else None
    return e or {}


def locked(N, k):
    t = LOCKTOK.get(k)
    if not t:
        return None
    for n in N.values():
        if n and str(n.get('tok') or '').startswith(t) and isinstance(n.get('v'), (int, float)):
            return n['v']
    return None


def locked_n(N, k):
    t = LOCKTOK.get(k)
    if not t:
        return None
    for n in N.values():
        if n and str(n.get('tok') or '').startswith(t) and isinstance(n.get('v'), (int, float)):
            return n
    return None


def pool_of(N, k):
    """desk.js poolOf — 같은 계열 토큰 가운데 풀 계열(mv.line)이 붙은 것."""
    for n in N.values():
        if n and isinstance(n.get('mv'), dict) and isinstance(n['mv'].get('line'), list) and str(n.get('tok') or '').split('|')[0] == k:
            return n
    return None


def pool_tail(a, n, d):
    """desk.js poolTail(12/11 석스님 검수 — 풍향계 us10y 하루 밀림): 끝 날짜가 판 기준일이고 mv.from부터 거래일 수가 mv.line과 꼭 맞으면 그 구간을 풀 값으로."""
    mv = (n or {}).get('mv') or {}
    L, f = mv.get('line'), mv.get('from')
    if not isinstance(L, list) or not f or not a or str(a[-1][0])[:10] != d:
        return a
    i0 = next((i for i, p in enumerate(a) if str(p[0])[:10] >= f), -1)
    if i0 < 0 or len(a) - i0 != len(L):
        return a
    if str(a[i0][0])[:10] != f:   # 첫 점이 mv.from과 같은 날일 때만(desk.js poolTail과 같게 — 두 번째 시각 12/11)
        return a
    ok = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)  # noqa: E731
    return [(p[0], float(L[i - i0])) if i >= i0 and ok(L[i - i0]) else p for i, p in enumerate(a)]


def lock_series(a, N, k):
    """desk.js serL과 같게(12/10 두 번째 시각 · 12/11 풀 계열 덮기): 잠긴 값 기준일까지 자르고, 풀 계열(mv.line)로 덮고,
    끝 날짜가 같으면 끝 점을 바꾸고, 계열이 늦으면 잠긴 점을 붙인다. 잠긴 수준 값이 없고 하루 변화 토큰만 있으면 덮기만."""
    n = locked_n(N, k)
    q = n if n and n.get('mv') else pool_of(N, k)
    if n and q and q is not n and str(q.get('asof') or '') != str(n.get('asof') or ''):
        q = None
    if not n and not q:
        return a, None
    d = str((n or q).get('asof') or '')[:10]
    if not d:
        return a, None
    a = [p for p in a if str(p[0])[:10] <= d]
    if not a:
        return a, (n or {}).get('v')
    if q:
        a = pool_tail(a, q, d)
    if not n:
        return a, None
    if str(a[-1][0])[:10] == d:
        return a[:-1] + [(a[-1][0], n['v'])], n['v']
    return a + [(d, n['v'])], n['v']


def iso(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def asof_of(k, a):
    lat = seoks('latest') or {}
    return ((lat.get('asof') or {}).get(SER_ASOF.get(k, '')) if k in SER_ASOF else None) or (a[-1][0] if a else '')


def date_bad(k, d, asof):
    if not d or not asof:
        return '기준일 없음'
    if d == asof:
        return ''
    if d > asof:
        return f'자료 {d}가 판 기준일 {asof}보다 뒤(지난 판에 새 값 섞임)'
    gap = (dt.date.fromisoformat(asof) - dt.date.fromisoformat(d)).days
    if gap <= LAG_OK.get(k, 0):
        return ''
    if k in ('kospi',) or SER[k][0] == 'c':   # 코스피는 한국 장, 원자재는 선물 — 미국 장 기준일과 같아야 함
        return f'기준일 {d} ≠ 판 {asof}'
    return f'기준일 {d} ≠ 판 {asof}'


# ── 1. Front 숫자 10칸(tileSpark) + 큰 차트 창(chartOpen) ──
def f_tiles(ed, asof, N):
    out = []
    for k in TILES:
        a0 = ser(k)
        a = [p for p in a0 if p[0] <= asof] if asof else a0   # 판 기준일까지만 — 뒤 날짜가 있으면 따로 알림
        kind = SER[k][2]
        if not a:
            out.append(row(f'Front 숫자 칸 {k}', 'Front', SER[k][1], '–', '–', ['자료 없음 — 칸이 안 그려짐']))
            continue
        bad = []
        # 12/11: Front는 오늘 판도 판 기준일에서 끊어 그린다(app.js showFront BB.cut = e.asof) — 뒤 날짜는 화면에 안 나옴(알림 아님)
        d = asof_of(k, a)
        db = date_bad(k, d, asof)
        if db:
            bad.append(db)
        raw = a[-1][1]
        note = ''
        a2, lv = lock_series(a, N, k)
        if a2 and a2 != a:   # 화면(desk.js serL)과 같게 — 풀 계열 덮기·끝 점 바꾸기를 늘 반영(12/11: 전엔 원천 차가 클 때만 반영해 us10y −8bp를 놓침)
            note = '풀 계열·잠긴 값으로 고친 그림'
            a = a2
        if lv is not None and a2 and raw and vfar(lv, raw):   # 화면(desk.js serL)은 마지막 점을 잠긴 값으로 바꿔 그린다 — 원천 차가 크면(2%↑) 하루 변화가 두 원천에 걸침
            a = a2
            note = f'마지막 점을 잠긴 값 {lv}로(풍향계 계열 {raw}, 차 {abs(lv / raw - 1) * 100:.1f}%)'
            if abs(lv / raw - 1) * 100 > 2:
                bad.append(f'잠긴 값 {lv}과 풍향계 계열 끝 {raw}이 2% 넘게 다름 — 원천 점검')
        last = a[-1][1]
        c3, sp = chg(a, kind, 63), a[-64:]
        sp_ch = chg(sp, kind, len(sp) - 1) if len(sp) > 1 else None
        if far(c3, sp_ch, kind, last):
            bad.append(f'3개월 {fmtv(c3)} ≠ 그림 처음→끝 {fmtv(sp_ch)}')
        h = holes([p[1] for p in sp])
        if h:
            bad.append(f'그림 64점 중 빈 점·0 {h}개')
        # 같은 계열 d1 토큰(Front 글 숫자)과 칸 하루 변화
        c1 = chg(a, kind)
        for n in N.values():
            tk = str((n or {}).get('tok') or '')
            if tk.startswith(k + '|d1') and isinstance(n.get('v'), (int, float)) and far(n['v'], c1, kind, last):
                if not (kind == 'pct' and abs(n['v'] - c1) <= 0.05 + TOL):   # 판 숫자는 소수 첫째 자리 반올림
                    bad.append(f'글 숫자 {n["v"]}({tk}) ≠ 칸 하루 변화 {fmtv(c1)}')
        out.append(row(f'Front 숫자 칸·큰 차트 {k}', 'Front', f'{SER[k][0]}:{SER[k][1]}',
                       f'{lv if lv is not None else last} · 1일 {fmtv(c1)} · 3개월 {fmtv(c3)} · {d}', f'끝 {last} · 64점 {fmtv(sp_ch)}', bad, note))
    return out


# ── 2. Front 숫자 팝업(numPop — 1일·1주·1개월 + 1개월 선) ──
def f_pop(ed, asof, N):
    out = []
    for key, n in sorted(N.items(), key=lambda x: int(re.sub(r'\D', '', x[0]) or 0)):
        mv = (n or {}).get('mv')
        if not mv:
            continue
        tok, v, L = str(n.get('tok') or ''), n.get('v'), mv.get('line') or []
        u = mv.get('u', '%')
        kind = 'bp' if u == 'bp' else 'pt' if u == '' else 'pct'
        bad = []
        if len(L) < 3:
            bad.append('1개월 선 점이 3개 미만')
        else:
            if holes(L):
                bad.append(f'1개월 선 빈 점·0 {holes(L)}개')
            def lc(back):
                if len(L) <= back:
                    return None
                return (L[-1] - L[-1 - back]) * 100 if kind == 'bp' else (L[-1] - L[-1 - back]) if kind == 'pt' else (L[-1] / L[-1 - back] - 1) * 100
            for f, back in (('d1', 1), ('d5', 5), ('d20', 20)):
                if mv.get(f) is not None and far(mv[f], lc(back), kind, L[-1]):
                    bad.append(f'팝업 {f} {mv[f]} ≠ 선 {fmtv(lc(back))}')
            parts = tok.split('|')
            fld = parts[1] if len(parts) > 1 else ''
            if isinstance(v, (int, float)):
                if fld == 'last' and vfar(v, L[-1]) and abs(v - L[-1]) > 0.051:
                    bad.append(f'글 숫자 {v} ≠ 선 끝 {L[-1]}')
                elif fld == 'prev' and vfar(v, L[-2]) and abs(v - L[-2]) > 0.051:   # prev = 바로 전 거래일 값 — 선 끝에서 한 칸 앞
                    bad.append(f'글 숫자(전 거래일) {v} ≠ 선 끝 앞 점 {L[-2]}')
                elif fld in ('d1', 'd5', 'd20') and mv.get(fld) is not None:
                    if far(v, mv[fld], kind, L[-1]) and abs(v - mv[fld]) > 0.051 + (0.5 if kind == 'bp' else 0):
                        bad.append(f'글 숫자 {v} ≠ 팝업 {fld} {mv[fld]}')
        if n.get('asof') and asof and n['asof'] != asof and '|prev' not in tok:
            bad.append(f'숫자 기준일 {n["asof"]} ≠ 판 {asof}')
        al = tok.split('|')[0]
        if al in SER and L:
            a = [p for p in ser(al) if p[0] <= (n.get('asof') or asof or '9')]
            ln_ = locked_n(N, al)
            if not ln_ or str(ln_.get('asof') or '') == str(n.get('asof') or asof or ''):   # 기준일이 다른 잠긴 값은 붙이지 않음(다른 거래일끼리 비교 막기)
                a = lock_series(a, N, al)[0] or a   # 숫자 칸은 desk.js serL 그대로(풀 계열 덮기·잠긴 끝 값)
            if a and vfar(L[-1], a[-1][1]) and abs(L[-1] - a[-1][1]) > 0.051:
                bad.append(f'팝업 선 끝 {L[-1]} ≠ 숫자 칸 계열 끝 {a[-1][1]}(같은 날 다른 원천)')
        out.append(row(f'Front 숫자 팝업 {key} {n.get("label") or al}', 'Front', tok, f'{n.get("d")}', f'선 끝 {L[-1] if L else "–"} · {mv.get("from")}~', bad))
    return out


# ── 3. Desk 시장 카드(spark 6개월) ──
def f_desk(ed, asof, N):
    out = []
    for k in DESK:
        a = [p for p in ser(k) if not asof or p[0] <= asof]
        kind = SER[k][2]
        if not a:
            out.append(row(f'Desk 시장 카드 {k}', 'Desk', SER[k][1], '–', '–', ['자료 없음']))
            continue
        bad = []
        a, _ = lock_series(a, N, k)   # desk.js serL — 기준일 맞춘 뒤 마지막 점 = 잠긴 값
        if not a:
            out.append(row(f'Desk 시장 카드 {k}', 'Desk', SER[k][1], '–', '–', ['잠긴 값 기준일까지 자료 없음']))
            continue
        c6 = chg(a, kind, 126) if len(a) > 126 else None
        # 화면 spark(desk.js): 끝에서 126거래일 전부터 6일 간격 — 6개월 숫자와 같은 구간
        p = a[-127:]
        pts = [q for i, q in enumerate(p) if (len(p) - 1 - i) % 6 == 0]
        sp_ch = chg(pts, kind, len(pts) - 1) if len(pts) > 1 else None
        if c6 is not None and far(c6, sp_ch, kind, a[-1][1]):
            bad.append(f'6개월 {fmtv(c6)} ≠ 그림 처음→끝 {fmtv(sp_ch)}(구간 어긋남)')
        db = date_bad(k, asof_of(k, a), asof)
        if db:
            bad.append(db)
        if holes([q[1] for q in pts]):
            bad.append('그림 빈 점·0')
        out.append(row(f'Desk 시장 카드 {k}', 'Desk', f'{SER[k][0]}:{SER[k][1]}', f'6개월 {fmtv(c6)}', f'그림 {fmtv(sp_ch)}', bad))
    return out


# ── 4. Desk 사건 확률 차트(oddsChart) ──
def f_odds(ed, asof):
    o, ev = J('core', 'data', 'odds.json') or {}, J('core', 'series', 'event_odds.json') or {}
    H = ev.get('history') or {}
    out = []
    for q in o.get('questions') or []:
        if q.get('unit') != '확률':
            continue
        h = H.get(q.get('id'))
        if not h or q.get('now') is None:
            out.append(row(f'Desk 사건 확률 {q.get("id")}', 'Desk', 'core/series/event_odds.json', '–', '–', [] if H else ['사건 확률 이력 파일을 못 읽음 — 그림 검사 못 함'], '이력 없음 — 그림 없음(숫자만)'))
            continue
        last = {kk: vv for kk, vv in (h[-1][1] or h[-1][2] or {}).items() if isinstance(vv, (int, float))}
        if not last:
            continue
        top = max(last, key=lambda x: last[x])
        line = [(r[0], (r[1] or {}).get(top, (r[2] or {}).get(top))) for r in h]
        line = [p for p in line if p[1] is not None]
        bad = []
        upd = str(o.get('updated') or '')[:10]
        if line and line[-1][0] != upd:
            bad.append(f'그림 끝 {line[-1][0]} ≠ 목록 갱신 {upd}')
        elif line and abs(line[-1][1] * 100 - q['now'] * 100) > 1.0:   # 확률은 %p, 1%p 안(하루 한 번 기록 vs 목록 시각)
            bad.append(f'목록 {q["now"] * 100:.1f}% ≠ 그림 끝 {line[-1][1] * 100:.1f}%({top})')
        m = re.search(r'가장 유력: ([^(]+)', q.get('q') or '')
        out.append(row(f'Desk 사건 확률 {q["id"]}', 'Desk', 'core/series/event_odds.json', f'{q["now"] * 100:.1f}%', f'{line[-1][1] * 100:.1f}% ({top})' if line else '–', bad))
    return out


# ── 5. Flow 매크로 보조판 작은 선(sparkSvg) ──
def f_aux(ed, asof):
    mb = J('core', 'series', 'us_macro_board.json') or {}
    out = []
    for c in mb.get('cards') or []:
        f, k = (str(c.get('id') or '') + '.').split('.')[:2]
        cot = 'value' not in c and isinstance(c.get('lev_net_pct'), dict)
        if cot:   # COT 카드 — 화면 값·날짜는 lev_net_pct 칸
            c = dict(c, **{kk: c['lev_net_pct'].get(kk) for kk in ('date', 'value', 'chg_1w', 'chg_1w_kind', 'chg_from')})
        d = J('core', 'series', f + '.json') or {}
        h = (d.get('hist') or {}).get('vix9d_vix3m' if k == 'vix_term' else k)
        if isinstance(h, dict):
            h = h.get('lev')
        if k == 'gdpnow' and isinstance(d.get('snap'), list):
            qq = c.get('quarter') or (d['snap'][-1] or [None, None])[1]
            h = [[x[0], x[2]] for x in d['snap'] if x[1] == qq]
        bad = []
        if isinstance(h, list):   # 12/10 두 번째 시각: 빈 값을 먼저 거르고 점 개수를 센다
            h = [p for p in h if isinstance(p, (list, tuple)) and len(p) >= 2 and isinstance(p[1], (int, float)) and iso(p[0])]
        if not isinstance(h, list) or len(h) < 3:
            out.append(row(f'Flow 보조판 {c.get("name")}', 'Flow', c.get('id'), fmtv(c.get('value'), 3), '–', [], '그림 없음(시계열 없음 — 숫자만)'))
            continue
        lt, lv = str(h[-1][0])[:10], float(h[-1][1])
        if str(c.get('date'))[:10] != lt:
            bad.append(f'카드 기준일 {c.get("date")} ≠ 그림 끝 {lt}')
        if isinstance(c.get('value'), (int, float)) and vfar(c['value'], lv) and abs(c['value'] - lv) > 0.0051:
            bad.append(f'카드 값 {c["value"]} ≠ 그림 끝 {lv}')
        end = dt.date.fromisoformat(lt) - dt.timedelta(days=87)
        p = [x for x in h if str(x[0])[:10] >= end.isoformat()]
        if len(p) >= 2 and isinstance(c.get('chg_1w'), (int, float)):
            t1 = dt.date.fromisoformat(lt)
            wk = [x for x in h if str(x[0])[:10] <= (t1 - dt.timedelta(days=7)).isoformat()]
            if cot:   # 12/22 다8 — 주 2회 자료: 6~8일 앞 가운데 7일에 가장 가까운 줄(macro_us.week_prev와 같은 명세를 따로 적음)
                near = [(abs((t1 - dt.date.fromisoformat(str(x[0])[:10])).days - 7), str(x[0]), x) for x in h if 6 <= (t1 - dt.date.fromisoformat(str(x[0])[:10])).days <= 8]
                wk = [min(near)[2]] if near else []
                if not near:
                    bad.append(f'1주 변화 {c["chg_1w"]}인데 6~8일 앞 줄이 없음')
            if wk:
                ch = lv - float(wk[-1][1])
                if c.get('chg_1w_kind') == '차' and abs(ch - c['chg_1w']) > max(0.011, abs(lv) * TOL / 100):
                    bad.append(f'1주 변화 {c["chg_1w"]} ≠ 그림 {ch:+.3f}')
        if cot:   # 12/22 다8 두 번째 — 비교일(chg_from)도 따로 고른 줄과 같아야 하고, 6~8일 앞 줄이 있으면 1주 변화가 비면 안 됨
            t1 = dt.date.fromisoformat(lt)
            near = [(abs((t1 - dt.date.fromisoformat(str(x[0])[:10])).days - 7), str(x[0])[:10]) for x in h if 6 <= (t1 - dt.date.fromisoformat(str(x[0])[:10])).days <= 8]
            want = min(near)[1] if near else None
            if want and not isinstance(c.get('chg_1w'), (int, float)):
                bad.append(f'6~8일 앞 줄({want})이 있는데 1주 변화가 빔')
            if str(c.get('chg_from') or '')[:10] != (want or ''):
                bad.append(f'1주 변화 비교일 {c.get("chg_from")} ≠ {want}')
        hz = sum(1 for x in p if float(x[1]) == 0)
        if hz and k not in ('srf', 'rrp'):
            bad.append(f'그림 0점 {hz}개')
        if asof and lt < asof and iso(asof):
            gap = (dt.date.fromisoformat(asof) - dt.date.fromisoformat(lt)).days
            note = f'원천 주기상 {gap}일 전 값' if gap > 0 else ''
        else:
            note = ''
        out.append(row(f'Flow 보조판 {c.get("name")}', 'Flow', c.get('id'), f'{c.get("value")} ({c.get("date")})', f'{lv} ({lt})', bad, note))
    return out


# ── 6. Brief 풍향계 — 방향 바늘(dial)·지난 흐름(histOpen)·위험 바늘·낙폭 경고등·시장 체력·섹터 흐름 ──
def f_brief(ed, asof, NN=None):
    NN = NN or {}
    out = []
    w = seoks('wind')
    if not w:
        out.append(row('Brief 풍향계 바늘·지난 흐름', 'Brief', '/seoks/data/wind.json', '–', '–', ['풍향계 자료를 못 읽음']))
    else:
        D = w.get('dates') or []
        for col, nm in (('w', '풍향계 점수'), ('sent', '심리 바람'), ('liq', '유동성 바람')):
            a = w.get(col) or []
            bad = []
            if D and asof and D[-1] != asof:
                bad.append(f'그림 끝 {D[-1]} ≠ 판 {asof}')
            if a and (a[-1] is None):
                bad.append('마지막 값 빔')
            tail = a[-63:]
            if sum(1 for v in tail if v is None):
                bad.append(f'3개월 선 빈 점 {sum(1 for v in tail if v is None)}개')
            if a and a[-1] is not None and not 0 <= a[-1] <= 100:
                bad.append(f'값 {a[-1]}이 0~100 밖(바늘이 끝에 붙음)')
            out.append(row(f'Brief {nm} — 계기판·지난 흐름', 'Brief', f'wind.json {col}', fmtv(a[-1] if a else None, 1), f'선 끝 {a[-1] if a else "–"} · {D[-1] if D else "–"}', bad))
        lat = seoks('latest') or {}
        if lat.get('date') and D and lat['date'] != D[-1]:
            out.append(row('Brief 풍향계 판 날짜', 'Brief', 'latest.json·wind.json', lat['date'], D[-1], [f'풍향계 판 {lat["date"]} ≠ 점수 끝 {D[-1]}']))
        bd = seoks('board/' + str(lat.get('date'))) if lat.get('date') else None
        if not bd:
            out.append(row('미국 증시 현황 지수·TOP40', 'Desk·Brief', f'board/{lat.get("date")}', '–', '–', ['미국 증시 현황 판을 못 읽음 — 검사 못 함']))
        if bd:
            for k, x in (bd.get('indices') or {}).items():
                sp, bad = x.get('spark') or [], []
                if sp and vfar(x.get('close'), sp[-1]):
                    bad.append(f'종가 {x.get("close")} ≠ 선 끝 {sp[-1]}')
                if len(sp) >= 2 and sp[-2] and sp[-1] is not None and x.get('chg') is not None and abs((sp[-1] / sp[-2] - 1) * 100 - x['chg']) > TOL:
                    bad.append(f'등락 {x["chg"]}% ≠ 선 마지막 구간 {(sp[-1] / sp[-2] - 1) * 100:+.2f}%')
                if holes(sp):
                    bad.append('선 빈 점·0')
                if k in SER:
                    a = [p for p in ser(k) if p[0] <= str(bd.get('date') or '')]
                    a, _ = lock_series(a, NN, k)
                    if a and vfar(x.get('close'), a[-1][1]):
                        bad.append(f'현황 종가 {x.get("close")} ≠ Front 숫자 칸 {a[-1][1]} — 같은 날 두 화면 숫자가 다름(원천 차)')
                out.append(row(f'미국 증시 현황 지수 {k}', 'Desk·Brief', f'board/{bd.get("date")} indices', f'{x.get("close")} {fmtv(x.get("chg"))}%', f'선 끝 {sp[-1] if sp else "–"}', bad))
            nb = 0
            bads = []
            for z in bd.get('top40') or []:
                sp = z.get('spark') or []
                if sp and vfar(z.get('price'), sp[-1]):
                    nb += 1
                    bads.append(f'{z.get("t")} 가격 {z.get("price")} ≠ 선 끝 {sp[-1]}')
                elif holes(sp):
                    nb += 1
                    bads.append(f'{z.get("t")} 선 빈 점·0')
            out.append(row(f'신고가 TOP40 작은 선 {len(bd.get("top40") or [])}종목', 'Brief', f'board/{bd.get("date")} top40', '가격', '선 끝', bads[:6], ''))
            if bd.get('date') != asof:
                out.append(row('미국 증시 현황 판 날짜', 'Desk·Brief', 'board', bd.get('date'), asof, [f'현황 판 {bd.get("date")} ≠ 판 {asof}']))
    mt, ts, sec = J('chart', 'data', 'market_turn.json') or {}, J('chart', 'data', 'turn_stats.json') or {}, J('chart', 'data', 'sectors.json') or {}
    t = mt.get('turn') or {}
    bad = [] if mt.get('asof') == asof else [f'자료 {mt.get("asof")} ≠ 판 {asof}']
    if t.get('top_score') is None or not 0 <= t['top_score'] <= 100:
        bad.append(f'꼭지 점수 {t.get("top_score")} 범위 밖')
    out.append(row('Brief 위험 바늘(계기판)', 'Brief', 'chart/data/market_turn.json', fmtv(t.get('top_score'), 0), '같은 값으로 바늘', bad))
    band = t.get('top_band')
    st = (ts.get('top') or {}).get(band) or {}
    bad = [] if st and (ts.get('all') or {}).get('dd5') is not None else [f'구간 {band} 확률표 없음']
    miss = [k for k in ['정상', '주의', '경계', '위험', '심각'] if ((ts.get('top') or {}).get(k) or {}).get('dd5') is None]
    if miss:
        bad.append('막대 빈 구간 ' + '·'.join(miss))
    out.append(row('Brief 낙폭 경고등 구간 막대', 'Brief', 'chart/data/turn_stats.json', f'{band} {st.get("dd5")}%', '같은 값으로 막대', bad))
    L = t.get('leaders') or []
    held = sum(1 for x in L if not x.get('below50'))
    bad = [] if mt.get('asof') == asof else [f'자료 {mt.get("asof")} ≠ 판 {asof}']
    if not L:
        bad.append('대장주 목록 없음')
    cix = J('chart', 'data', 'index.json') or {}
    if L and str(cix.get('asof'))[:10] != str(mt.get('asof'))[:10]:
        bad.append(f'칩 그날 등락 기준일 {cix.get("asof")} ≠ 대장주 {mt.get("asof")} — 등락을 안 붙임')
    out.append(row('Brief 시장 체력 막대', 'Brief', 'market_turn.json leaders', f'{held}/{len(L)}', f'막대 {len(L)}칸', bad))
    sl = sec.get('list') or []
    bad = [] if sec.get('asof') == asof else [f'자료 {sec.get("asof")} ≠ 판 {asof}']
    nn = sum(1 for x in sl for kk in ('d1', 'w1', 'm1', 'm3', 'ytd', 'y1') if x.get(kk) is None)
    if nn:
        bad.append(f'빈 칸 {nn}개')
    out.append(row(f'섹터 흐름 막대·기간 막대 {len(sl)}줄', 'Brief·Desk', 'chart/data/sectors.json', '수익률', '같은 값으로 막대', bad))
    return out


# ── 7. Chart 탭 — 카드 20장·물속 그래프(checks.chart_check) + Picker 종목 화면(chart/app.js 캔들·이평) ──
# 12/10 수신기 판정 2: 인수 완료로 상장 폐지된 종목 — 캔들이 멈춘 게 정상이라 '고칠 것'에서 뺀다(chart 앱 목록 정리는 chart 몫).
DELISTED = {'AES': '2026-12-02 GIP·EQT 컨소시엄 인수 완료로 상장 폐지(마지막 거래 12/1)',
            'TECH': '2026-12-02 Merck KGaA 인수 완료($73 현금)로 상장 폐지(마지막 거래 12/1)'}


def f_chart(ed, asof, with_cards=True):
    out = []
    try:
        if not with_cards:   # 12/10 두 번째 시각: checks.run이 chart_check를 이미 돌림 — 거기서 부를 땐 다시 안 돌림
            raise StopIteration
        sys.path.insert(0, HERE)
        import checks  # noqa: E402
        cf = checks.chart_check()
        out.append(row('Chart 매수·매도 TOP10 카드 20장 + 물속 그래프', 'Chart', 'chart/data/top10·index·h · core/data/drawdown.json', '카드 숫자', '카드 그림', [f'{w}: {t}' for w, t in cf]))
    except StopIteration:
        pass
    except Exception as e:  # noqa: BLE001
        out.append(row('Chart 카드', 'Chart', 'checks.chart_check', '–', '–', [f'검사 실패 {type(e).__name__}: {e}']))
    ix = J('chart', 'data', 'index.json') or {}
    il = {x.get('t'): x for x in ix.get('list') or []}
    td = os.path.join(ROOT, 'chart', 'data', 't')
    bad, n, ma_bad, wk_bad, gone = [], 0, [], [], []
    for t, x in sorted(il.items()):
        if t in DELISTED:
            gone.append(f'{t}: {DELISTED[t]}')
            continue
        d = J('chart', 'data', 't', f'{t}.json')
        if not d:
            bad.append(f'{t} 종목 파일 없음')
            continue
        n += 1
        c = d.get('chart') or {}
        T, C = c.get('t') or [], c.get('c') or []
        if not C or not T or C[-1] is None:
            bad.append(f'{t} 일봉 없음')
            continue
        if T[-1] != str(ix.get('asof'))[:10]:
            bad.append(f'{t} 캔들 끝 {T[-1]} ≠ {ix.get("asof")}')
        if x.get('pr') is not None and vfar(x['pr'], C[-1]):
            bad.append(f'{t} 목록 가격 {x["pr"]} ≠ 캔들 끝 {C[-1]}')
        if d.get('price') is not None and vfar(d['price'], C[-1]):
            bad.append(f'{t} 화면 가격 {d["price"]} ≠ 캔들 끝 {C[-1]}')
        if len(C) >= 2 and C[-2] and d.get('chg1d') is not None and abs((C[-1] / C[-2] - 1) * 100 - d['chg1d']) > TOL:
            bad.append(f'{t} 하루 {d["chg1d"]}% ≠ 캔들 {(C[-1] / C[-2] - 1) * 100:+.2f}%')
        m2 = c.get('ma200') or []
        if len(C) >= 200 and m2 and m2[-1] is not None and all(isinstance(v, (int, float)) for v in C[-200:]):
            sma = sum(C[-200:]) / 200
            if abs(m2[-1] / sma - 1) * 100 > 2.0:     # 서버 200일선(긴 과거) vs 그림 안 일봉 평균 — 2% 넘으면 분할·다른 종목 값 의심
                ma_bad.append(f'{t} 200일선 {m2[-1]} vs 일봉 평균 {sma:.2f}')
        if holes(C[-260:]):
            bad.append(f'{t} 캔들 빈 점·0 {holes(C[-260:])}개')
        h = J('chart', 'data', 'h', f'{t}.json')
        if h:
            W = h.get('w') or {}
            wt, wc = W.get('t') or [], W.get('c') or []
            # 주봉 화면 = 긴 기록(h.w) + 일봉 묶음 — 이어 붙는 곳에서 값이 30% 넘게 뛰면(분할 미반영) 그림에 절벽
            first = T[0] if T else ''
            pre = [(a, b) for a, b in zip(wt, wc) if a < first and b]
            if pre and C and C[0] and abs(C[0] / pre[-1][1] - 1) > 0.30:
                wk_bad.append(f'{t} 주봉 긴 기록 끝 {pre[-1][1]}({pre[-1][0]}) → 일봉 첫 값 {C[0]}({first}) {abs(C[0] / pre[-1][1] - 1) * 100:.0f}% 절벽')
    msg = bad[:10] + (['…외 %d건' % (len(bad) - 10)] if len(bad) > 10 else [])
    out.append(row(f'Picker 종목 화면 캔들 {n}종목', 'Chart', 'chart/data/t/<티커>.json', '목록 가격·하루 등락', '캔들 끝', msg,
                   ('상장 폐지 제외 — ' + ' · '.join(gone)) if gone else ''))
    out.append(row(f'Picker 종목 화면 200일선', 'Chart', 'chart/data/t ma200', '서버 200일선', '일봉 평균', ma_bad[:10] + (['…외 %d건' % (len(ma_bad) - 10)] if len(ma_bad) > 10 else [])))
    out.append(row(f'Picker 주봉·월봉 이음', 'Chart', 'chart/data/h w + t chart', '긴 기록', '일봉', wk_bad[:10] + (['…외 %d건' % (len(wk_bad) - 10)] if len(wk_bad) > 10 else [])))
    return out


# ── 8. Lens·Active ETF — 그림에 숫자 없음(기준일만) ──
def f_misc(ed, asof):
    out = []
    L = J('core', 'brief', 'lens', 'latest.json') or {}
    out.append(row('Lens(그림 없음 — 글·표)', 'Lens', 'core/brief/lens/latest.json', L.get('date'), ed, [] if L.get('date') == ed else [f'Lens 날짜 {L.get("date")} ≠ 판 {ed}']))
    b = J('core', 'etf', 'board.json') or {}
    out.append(row('Active ETF 흐름 막대·국가 막대', 'Desk', 'core/etf/board.json', str(b.get('updated'))[:10], '같은 값으로 막대', [] if str(b.get('updated'))[:10] >= (asof or '') else [f'ETF 판 {b.get("updated")} < 판 기준일 {asof}'], '막대 = 표 숫자 그대로(구조상 일치) · 보유 늦음은 etf_check'))
    return out


def f_surp(ed, asof):
    """12/11 실적 '예상 대비' 두 집계(core/data/surp2.py) — surp_agree가 실제 부호와 맞는지, 엇갈린 칸에 숫자가 실리지 않는지(brief/desk.js surpCell 규칙)."""
    e = J('core', 'data', 'earnings_cal.json') or {}
    cols = e.get('cols') or []
    if 'surp_agree' not in cols:
        return [row('실적 예상 대비 두 집계', 'Desk', 'core/data/earnings_cal.json', '–', '–', [], '두 번째 집계 열 없음(Finnhub 값만 ±3% 규칙)')]
    ix = {c: i for i, c in enumerate(cols)}
    bad, n = [], 0
    sg = lambda v: 0 if not v else (1 if v > 0 else -1)  # noqa: E731
    for r in e.get('rows') or []:
        if not isinstance(r, list) or len(r) != len(cols):
            bad.append(f'줄 길이 {len(r) if isinstance(r, list) else "?"} ≠ 열 {len(cols)}')
            continue
        ag = r[ix['surp_agree']]
        if ag is None:
            continue
        if not isinstance(ag, list) or len(ag) != 2:
            bad.append(f'{r[ix["symbol"]]} surp_agree 모양 {ag!r}')
            continue
        for k, (a, es, s2) in enumerate((('epsActual', 'epsEstimate', 'eps_surp2'), ('revenueActual', 'revenueEstimate', 'rev_surp2'))):
            act, est, v2 = r[ix[a]], r[ix[es]], r[ix[s2]]
            if ag[k] is None:
                continue
            if act is None or not est or v2 is None:
                bad.append(f'{r[ix["symbol"]]} {"EPS" if k == 0 else "매출"} 일치 표시는 있는데 비교 값 없음')
                continue
            n += 1
            v1 = (act / est - 1) * 100 * (-1 if est < 0 else 1)
            # 12/11 수신기 판정 1: 부호가 같아도 두 예상치가 EPS 5%·매출 3% 넘게 다르면 엇갈림(surp2.GAP_EPS·GAP_REV)
            y_est = act / (1 + v2 / 100) if est > 0 and v2 > -100 else None
            gap = abs(y_est / est - 1) if y_est else 0.0
            want = sg(v1) == sg(v2) and gap <= ((0.05, 0.03)[k] + 0.0005)
            if ag[k] != want:
                bad.append(f'{r[ix["symbol"]]} {"EPS" if k == 0 else "매출"} 일치 표시 {ag[k]} ≠ 규칙(부호 {v1:+.2f}·{v2:+.2f}, 예상치 차이 {gap * 100:.1f}%)')
    return [row('실적 예상 대비 두 집계', 'Desk', 'core/data/earnings_cal.json', f'맞춰 본 칸 {n}', '엇갈림(부호 다름·예상치 차이 EPS 5%·매출 3% 넘음) → 집계 엇갈림 · 같음 → 작은 쪽(±3% 규칙)', bad)]


FIGS = [f_tiles, f_pop, f_desk, f_odds, f_aux, f_brief, f_chart, f_misc, f_surp]


def run(ed=None, asof=None, with_cards=True):
    """ed 판의 공개본(editions/<ed>.json)이 있으면 그 nums·asof로, 없으면(08:05 잠금 전 — 숫자 토큰만 있음) 받은 asof와 빈 nums로.
    ed가 없을 때만 가장 최근 공개 판을 쓴다(지난 판으로 오늘을 재지 않게)."""
    e = (J('core', 'brief', 'editions', f'{ed}.json') or {}) if ed else nums_of(None)
    ed = ed or e.get('edition')
    asof = asof or e.get('asof') or ''
    N = e.get('nums') or {}
    rows = []
    for f in FIGS:
        try:
            rows += f(ed, asof, N) if f is not f_chart and f.__code__.co_argcount == 3 else f(ed, asof, with_cards) if f is f_chart else f(ed, asof)
        except Exception as x:  # noqa: BLE001 — 한 칸이 깨져도 나머지는 돈다
            rows.append(row(f.__name__, '?', '-', '-', '-', [f'검사 실패 {type(x).__name__}: {x}'[:200]]))
    return rows


def bad_lines(rows):
    return [('fig.' + r['fig'], r['what']) for r in rows if not r['ok']]


def md(rows, ed):
    n = sum(1 for r in rows if not r['ok'])
    s = [f'# 브리프 그림 전수 점검 — {ed} 판', '', f'그림 {len(rows)}칸 · 어긋남 {n}칸 · 기준: 값 ±{TOL}%(bp ±{TOL_BP:g}bp) · 변화 ±{TOL}%p · 기준일·기간 같음', '',
         '| 그림 | 탭 | 자료 출처 | 적힌 숫자 | 그림 값 | 결과 |', '|---|---|---|---|---|---|']
    for r in rows:
        s.append('| ' + ' | '.join(str(x).replace('|', '/').replace('\n', ' ') for x in (r['fig'], r['tab'], r['src'], r['shown'], r['drawn'], ('✅ ' if r['ok'] else '❌ ') + r['what'])) + ' |')
    return '\n'.join(s) + '\n'


def selftest():
    for f, names in SCREEN_FIGS.items():
        src = open(os.path.join(ROOT, f), encoding='utf-8').read()
        for nm in names:
            assert nm.split('.')[-1] in src, f'{f}에 {nm} 없음 — 그림 목록(SCREEN_FIGS) 갱신'
    found = set()
    for f in SCREEN_FIGS:
        src = open(os.path.join(ROOT, f), encoding='utf-8').read()
        found |= set(re.findall(r'data-fig="([\w.-]+)"', src))
    known = {'tile', 'desk-card', 'pop', 'aux', 'dial', 'hist', 'odds', 'sec', 'lead', 'alarm', 'chart-card', 'dd', 'big'}
    new = sorted(found - known)
    assert not new, f'새 그림 data-fig {new} — figure_check.FIGS에 검사 줄을 더하고 known에 올릴 것'
    assert chg([('a', 100), ('b', 110)], 'pct') == 10.000000000000009 or abs(chg([('a', 100), ('b', 110)], 'pct') - 10) < 1e-9
    assert far(1.0, 1.4, 'pct') and not far(1.0, 1.2, 'pct') and far(-6.7, -4.0, 'bp')
    assert chg([('a', 0), ('b', 1)], 'pct') is None and chg([('a', None), ('b', 1)], 'bp') is None
    NN = {'n1': {'tok': 'vix|last|num1', 'v': 20.7, 'asof': '2026-12-09'}}
    assert lock_series([('2026-12-08', 21.8), ('2026-12-09', 20.6), ('2026-12-10', 19.0)], NN, 'vix')[0][-1] == ('2026-12-09', 20.7)   # 지난 판: 자르고 바꿈
    assert lock_series([('2026-12-08', 21.8)], NN, 'vix')[0] == [('2026-12-08', 21.8), ('2026-12-09', 20.7)]   # 계열이 늦으면 붙임
    print('figure_check selftest 통과')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--ed')
    ap.add_argument('--md')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    rows = run(a.ed)
    ed = a.ed or nums_of(None).get('edition')
    if a.md:
        os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
        open(a.md, 'w', encoding='utf-8').write(md(rows, ed))
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(('OK  ' if r['ok'] else 'BAD ') + r['fig'] + ' — ' + r['what'])
    sys.exit(0 if all(r['ok'] for r in rows) else 1)


if __name__ == '__main__':
    main()
