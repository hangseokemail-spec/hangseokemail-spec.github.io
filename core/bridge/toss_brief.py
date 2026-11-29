#!/usr/bin/env python3
"""Seok's Bridge — 토스증권·한국투자증권 자료 요약 (토큰 0, 두 번째 원천).

허브 공지(2026-11-29, core/toss/PLAN.md 4절·8-4절) 1단계:
  - 총평 재료: 개미 쏠림(토스 고객 거래대금 순위) · 순 신고가(한투, NYSE+나스닥) ·
    국내 수급(토스 투자자별 매매) · 국내 신용 과열(한투 신용융자 ÷ 고객예탁금, 20일 변화)
  - 엔진 가격 교차 확인(토스 us_daily 종가 vs 야후 종가, 0.5% 넘게 다르면 경고만)

규칙: 토스·한투를 직접 부르지 않는다 — core/toss/read.py 로만 읽는다.
      없거나 묵었으면(None) 조용히 건너뛰고 원래 원천 그대로 — 발행을 늦추지 않는다.
      첫 달은 참고(그림자)만. 공개 묶음에는 계산 결과만 쓰고 출처 "토스증권"·"한국투자증권"을 단다.

사용: python3 core/bridge/toss_brief.py   (묶음에 들어갈 줄을 찍어 봄)
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'core', 'toss'))
try:
    from read import load, close_map  # noqa: E402
except Exception:  # noqa — read.py가 없거나 깨져도 Bridge는 그대로
    load = close_map = None

LEV = {'SOXL', 'SOXS', 'TQQQ', 'SQQQ', 'TSLL', 'NVDL', 'UPRO', 'SPXL', 'SPXS', 'TNA', 'TZA', 'LABU', 'LABD',
       'FNGU', 'FNGD', 'CONL', 'MSTU', 'MSTX', 'TSLQ', 'NVDD', 'YINN', 'YANG', 'BITX', 'ETHU', 'UVXY', 'SVXY'}


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _jo(won):
    return f'{won / 1e12:+.2f}조'


def crowd():
    """개미 쏠림: 토스 고객 거래대금 상위와 시장 전체 상위의 차이, 레버리지 ETF 비중."""
    d = load('us_rank', max_age_h=96)
    if not d:
        return None
    data = d.get('data') or {}
    toss = (data.get('TOSS_SECURITIES_TRADING_AMOUNT/1d') or {}).get('rankings') or []
    mkt = (data.get('MARKET_TRADING_AMOUNT/1d') or {}).get('rankings') or []
    if not toss:
        return None
    top = toss[:10]
    syms = [r.get('symbol') for r in top]
    lev = [s for s in syms if s in LEV]
    mset = {r.get('symbol') for r in mkt[:20]}
    only = [s for s in syms if s not in mset]
    tot = sum(_f(r.get('tradingAmount')) or 0 for r in top)
    lev_amt = sum(_f(r.get('tradingAmount')) or 0 for r in top if r.get('symbol') in LEV)
    s = (f"토스증권 고객 거래대금 상위 10({d.get('date')}): {', '.join(syms)} — 레버리지·인버스 ETF {len(lev)}개"
         + (f"(상위 10 거래대금의 {100 * lev_amt / tot:.0f}%)" if tot else '')
         + (f" · 시장 전체 상위 20에 없는 쏠림 종목 {', '.join(only)}" if only else ''))
    return s


def net_highs():
    """순 신고가(한투, NYSE+나스닥). 거래소당 100개 한도 — 100이면 '100개 넘음'으로 읽는다."""
    d = load('us_breadth', max_age_h=96, src='kis')
    if not d:
        return None
    sm = (d.get('data') or {}).get('summary') or {}
    parts, cap = [], False
    hi = lo = 0
    for ex, nm in (('NYS', 'NYSE'), ('NAS', '나스닥')):
        v = sm.get(ex) or {}
        h, l = v.get('new_high'), v.get('new_low')
        if h is None or l is None:
            continue
        cap = cap or h >= 100 or l >= 100
        hi, lo = hi + h, lo + l
        parts.append(f"{nm} 신고가 {'100+' if h >= 100 else h}·신저가 {'100+' if l >= 100 else l}")
    if not parts:
        return None
    net = '숫자 대신 방향만(100개 한도에 걸림)' if cap else f'{hi - lo:+d}'
    return f"한국투자증권 신고가·신저가({d.get('date')}): {' / '.join(parts)} → 순 신고가 {net}. 지수 방향과 엇갈리는지 볼 것(그림자 지표)"


def kr_flow():
    """국내 수급: 코스피·코스닥 개인·외국인·기관 순매수(최근 거래일)."""
    d = load('kr_flow', max_age_h=120)
    if not d:
        return None
    out = []
    for mk, nm in (('KOSPI', '코스피'), ('KOSDAQ', '코스닥')):
        rec = ((d.get('data') or {}).get(mk) or {}).get('records') or []
        if not rec:
            continue
        r = rec[0]
        xs = []
        for k, kn in (('individual', '개인'), ('foreigner', '외국인'), ('institution', '기관')):
            b, s = _f((r.get(k) or {}).get('buyAmount')), _f((r.get(k) or {}).get('sellAmount'))
            if b is not None and s is not None:
                xs.append(f'{kn} {_jo(b - s)}')
        if xs:
            out.append(f"{nm}({r.get('date')}) " + ' · '.join(xs))
    return ('토스증권 국내 투자자별 순매수: ' + ' / '.join(out)) if out else None


def kr_credit():
    """국내 신용 과열: 신용융자 잔고 ÷ 고객예탁금, 20거래일 변화. 신용이 예탁금보다 빨리 늘면 과열."""
    d = load('kr_funds', max_age_h=120, src='kis')
    if not d:
        return None
    rows = [r for r in (d.get('data') or []) if _f(r.get('crdt_loan_rmnd')) and _f(r.get('cust_dpmn_amt'))]
    rows.sort(key=lambda r: r.get('bsop_date') or '', reverse=True)
    if not rows:
        return None
    a = rows[0]
    ra = _f(a['crdt_loan_rmnd']) / _f(a['cust_dpmn_amt'])
    s = (f"한국투자증권 고객예탁금·신용융자({a.get('bsop_date')}): 예탁금 {_f(a['cust_dpmn_amt']) / 1e4:.1f}조 · "
         f"신용융자 {_f(a['crdt_loan_rmnd']) / 1e4:.1f}조 · 신용÷예탁금 {100 * ra:.1f}%")
    if len(rows) > 20:
        b = rows[20]
        rb = _f(b['crdt_loan_rmnd']) / _f(b['cust_dpmn_amt'])
        dc = 100 * (_f(a['crdt_loan_rmnd']) / _f(b['crdt_loan_rmnd']) - 1)
        dd = 100 * (_f(a['cust_dpmn_amt']) / _f(b['cust_dpmn_amt']) - 1)
        s += (f" (20거래일 전 {100 * rb:.1f}% — 신용 {dc:+.1f}%, 예탁금 {dd:+.1f}%"
              + (' → 신용이 더 빨리 늘어 과열 쪽' if dc > dd + 2 else ' → 과열 신호 없음') + ')')
    return s


def lines():
    """묶음(bundle.py)에 넣을 줄. 자료가 하나도 없으면 빈 목록."""
    if load is None:
        return []
    out = []
    for fn in (crowd, net_highs, kr_flow, kr_credit):
        try:
            s = fn()
        except Exception as e:  # noqa — 한 칸이 깨져도 나머지는 쓴다
            s = None
            print(f'주의 · 토스·한투 {fn.__name__} 못 읽음: {e}', file=sys.stderr)
        if s:
            out.append('- ' + s)
    return out


def cross_check(px, asof, tol=0.005):
    """엔진 종가(야후) vs 토스 us_daily 종가. 같은 날짜에서 tol 넘게 다른 종목 목록 [(티커, 야후, 토스)].
    토스 자료가 없으면 None. 값은 바꾸지 않는다(첫 달은 경고만)."""
    if close_map is None:
        return None
    try:
        tm = close_map('us_daily', max_age_h=96)
    except Exception:  # noqa
        return None
    if not tm:
        return None
    bad = []
    for t, c in px.items():
        v = tm.get(t) or tm.get(t.replace('-', '.'))
        if not v or v.get('d') != asof or not c:
            continue
        if abs(v['c'] / c - 1) > tol:
            bad.append((t, c, v['c']))
    return bad


if __name__ == '__main__':
    ls = lines()
    print('\n'.join(ls) if ls else '토스·한투 자료 없음(read.py가 None) — 원래 원천 그대로')
