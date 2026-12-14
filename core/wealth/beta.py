#!/usr/bin/env python3
"""자산관리사 베타 (JUDGE.md 10절, 석스님 12/10 13:41 "공격적으로 변해야 할때는 베타가 좀 더 큰 종목 … 수비적이어야 할 때는 베타가 낮은 종목")
— 서버 코드, 매일 07:35, 토큰 0.

  python3 core/wealth/beta.py run --ledger <seoks-ledger> [--hub <허브>] [--dry]
대상: 보유 종목 + 후보(논리 카드 축 감시 목록 axes.json watch · 주요 ETF CANDS · TOP100 명부가 있으면 그 종목).
베타 = cov(종목, 지수) / var(지수), 같은 날짜 일간 수익률 — 1년(252일, 기본)·6개월(126일, 보조), 지수 QQQ·SPY.
국내 상장(.KS·.KQ·6자리 코드)은 원화 기준: 지수(QQQ·SPY) × 원/달러(KRW=X)로 바꾼 뒤, 국내 날짜마다 전날 지수 값과 맞춘
1일 시차 베타가 본값(12/14 수신기 판정 — 같은 날짜 베타는 `qqq_same`·`spy_same` 참고로만, `lag: 1`).
→ 장부 wealth/beta.json {made, asof, beta: {티커: {qqq, spy, qqq_6m, spy_6m, n}}} — 판단·대안·화면이 읽는다. 시세는 공동 풀만.
"""
import argparse, datetime as dt, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

LAG_MAX_DAYS = 4
CANDS = ['SPY', 'QQQ', 'SMH', 'SOXX', 'CIBR', 'HACK', 'XLK', 'XLV', 'XLP', 'XLU', 'SCHD', 'VIG', 'USMV', 'SPLV',
         'SHY', 'SGOV', 'BIL', 'VGSH', 'IEF', 'TLT', 'GLD']


def series(bars, fx=None):
    out = {}
    for b in bars or []:
        c = b.get('adjclose') or b.get('close')
        if c:
            if fx is not None:
                r = fx.get(b['date'])
                if not r:
                    continue
                c = c * r
            out[b['date']] = float(c)
    return out


def beta(a, m, n):
    """a, m: {날짜: 값} → 최근 n개 공통 일간 수익률의 베타(None이면 모자람)."""
    ds = sorted(set(a) & set(m))
    if len(ds) < max(60, n // 2) + 1:
        return None, 0
    ds = ds[-(n + 1):]
    ra = [a[ds[i]] / a[ds[i - 1]] - 1 for i in range(1, len(ds))]
    rm = [m[ds[i]] / m[ds[i - 1]] - 1 for i in range(1, len(ds))]
    k = len(rm)
    ma, mm = sum(ra) / k, sum(rm) / k
    var = sum((x - mm) ** 2 for x in rm) / (k - 1)
    if var <= 0:
        return None, k
    cov = sum((x - ma) * (y - mm) for x, y in zip(ra, rm)) / (k - 1)
    return round(cov / var, 2), k


def lag1(a, m):
    """1일 시차 맞춤(12/14 수신기 판정): 국내 날짜 d마다 d보다 앞선 마지막 지수 날짜의 값 → {d: 값}.
    서울 장은 전날 밤 뉴욕 장을 따라가므로 같은 날짜로 재면 베타가 0.2~0.5로 낮게 나온다."""
    ms = sorted(m)
    out, j = {}, -1
    for d in sorted(a):
        while j + 1 < len(ms) and ms[j + 1] < d:
            j += 1
        # 지수 자료가 끊긴 구간은 옛 값을 끌어 쓰지 않음(주말+연휴까지 4일 안만 — 12/14 두 번째 시각)
        if j >= 0 and (dt.date.fromisoformat(d[:10]) - dt.date.fromisoformat(ms[j][:10])).days <= LAG_MAX_DAYS:
            out[d] = m[ms[j]]
    return out


def compute(bars, syms):
    fx = series(bars.get('KRW=X'))
    idx = {'qqq': series(bars.get('QQQ')), 'spy': series(bars.get('SPY'))}
    idx_kr = {k: series(bars.get(k.upper()), fx) for k in idx} if fx else {}
    out = {}
    for t in syms:
        a = series(bars.get(t))
        if not a:
            continue
        kr = t.upper().endswith(('.KS', '.KQ')) or bool(re.match(r'^[0-9][0-9A-Z]{5}$', t.upper()))
        base = idx_kr if kr else idx
        if not base:
            continue
        r = {'basis': '원화' if kr else '달러'}
        for k, m in base.items():
            if kr:
                # 본값은 1일 시차, 같은 날짜 베타는 참고(_same)로만
                ml = lag1(a, m)
                r[k], n = beta(a, ml, 252)
                r[k + '_6m'], _ = beta(a, ml, 126)
                r[k + '_same'], _ = beta(a, m, 252)
            else:
                r[k], n = beta(a, m, 252)
                r[k + '_6m'], _ = beta(a, m, 126)
            r['n'] = max(r.get('n', 0), n)
        if kr:
            r['lag'] = 1
        if r.get('qqq') is not None or r.get('spy') is not None:
            out[t] = r
    return out


def targets(L, hub):
    H = B.holdings(L)
    syms = set(B.held_tickers(H)) | set(CANDS)
    ax = B.load(os.path.join(hub, 'core', 'thesis', 'axes.json'), {}) or {}
    for v in ax.values():
        if isinstance(v, dict):
            syms |= set(v.get('watch') or [])
    t100 = B.load(os.path.join(hub, 'core', 'data', 'top100_syms.json'), None)
    if isinstance(t100, list):
        syms |= set(t100)
    return sorted(s for s in syms if B.TICK_RE.match(s))


def run(L, hub, dry=False, bars=None, t=None):
    t = t or B.now()
    syms = targets(L, hub)
    if bars is None:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as P
        r = P.get_daily(sorted(set(syms) | {'QQQ', 'SPY', 'KRW=X'}), since=(t.date() - dt.timedelta(days=400)).isoformat(),
                        app='wealth', allow_fetch=False)
        bars = {k: list(v) for k, v in r.items()}
    bt = compute(bars, syms)
    asof = max((b[-1]['date'] for b in bars.values() if b), default='')
    doc = {'made': B.stamp(t), 'asof': asof, 'how': '일간 수익률 1년(252)·6개월(126) 베타, 지수 QQQ·SPY(국내 상장은 원화 기준·1일 시차) — core/wealth/beta.py',
           'beta': bt}
    if not dry:
        B.write(os.path.join(L, 'wealth', 'beta.json'), doc, mode=0o644)
    print(f'자산관리사 베타: {len(bt)}/{len(syms)}종목 · 기준 {asof}(이름 안 찍음)')
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    run(os.path.abspath(a.ledger), os.path.abspath(a.hub), a.dry)


if __name__ == '__main__':
    main()
