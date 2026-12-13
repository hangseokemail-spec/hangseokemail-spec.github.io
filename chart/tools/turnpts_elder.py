"""변곡점 3차 — 엘더 임펄스 시스템(주봉) 종목 패널 검정 4개. 사전 등록 chart/db/turnpts/prereg3.json(definition·stock_panel·gate) 그대로.
2026-12-14 석스님 전달(트레이딩뷰 Elder Impulse System 글). 측정·통제·관문은 1·2차 공통 틀 chart/tools/turnpts.py 그대로(--set 방식과 같음).
깃허브 Actions(core/heavy 이름 turnpts_elder)에서 돈다:  python3 chart/tools/turnpts_elder.py [--local] [--max N] [--no-check]
결과: chart/db/turnpts/result_elder.json(매수 2·매도 2 + 룩어헤드 검사 + 참고 등급 판정). 중간 파일 result_buy_elder/result_sell_elder.json은 합친 뒤 지움.

정의(prereg3 원문)
- 주봉 = 그 주 마지막 거래일 종가. E = 주봉 종가 EMA13(adjust=False), up_e = E > E.shift(1), dn_e = E < E.shift(1).
  M = EMA12 − EMA26, S = EMA9(M), H = M − S, up_h = H > H.shift(1), dn_h = H < H.shift(1).
  green = up_e & up_h, red = dn_e & dn_h, 나머지 blue.
- 주 w의 색은 주 w 마지막 거래일 종가로 확정, 일간 패널에선 그 다음 거래일부터 다음 주 마지막 거래일까지 '상태'. 진입은 t+1 시가(틀 그대로).
- 매수: elder_turn_green(F(주 마지막 거래일) = green & ~green.shift(1)), elder_green_state(확정된 직전 주 색이 green인 모든 거래일, 상태형).
- 매도: elder_turn_red(F = red & ~red.shift(1)), elder_red_state(확정된 직전 주 색이 red인 거래일, 상태형).

해석 메모(원문이 비는 곳 — 모두 더 보수적인 쪽, 결과 보기 전에 정함)
1) 주 경계 = 금요일 끝 주(pandas 'W-FRI'). '그 주 마지막 거래일'은 SPY 거래일 달력(거래소 일정 — 미리 공개되는 정보, ctx['cal'])으로 정한다.
   한 종목의 주가 '완결'되려면 달력상 그 주 마지막 거래일이 그 종목 자료 마지막 날 이하이고, 그 날이 금요일이거나 달력에 더 뒤 날짜가 있어야 한다.
   완결 안 된 주(자료 끝의 진행 중인 주)는 EMA·MACD 계산에서 뺀다 → 주 중간 값이 섞이지 않음.
2) 전환 사건은 종목의 그 주 마지막 행 날짜 = 달력상 그 주 마지막 거래일일 때만 그 날에 둔다(종목 자료가 그 날 비면 그 주 전환 사건은 버림 —
   '그 주가 끝났다'를 그 날 종가에 알 수 없으므로). 색 자체는 그 주 마지막 행 종가로 계산해 EMA에 넣는다.
3) EMA·MACD는 종목 자료 첫 완결 주부터 adjust=False로 시작하고, 앞 34주(EMA26+신호9 덜 찬 구간)는 색을 비운다(NaN = 판정 없음).
   틀이 앞 250거래일(약 50주)도 버리므로 패널에는 영향이 거의 없다.
4) 전환 사건은 직전 주 색이 판정돼 있을 때만(직전 주 NaN이면 전환으로 세지 않음). green.shift(1) 비교는 '직전 완결 주'.
5) 상태형: 상태(t) = t보다 앞선 마지막 완결 주의 색(종목 행 기준 shift(1) 뒤 앞값 채우기). 켜진 날 모두가 표본(틀 STATE — 첫날만 처리 안 함),
   독립 사건은 틀의 '같은 종목 20거래일(달력 28일 초과) 간격' 그대로.
6) 매도 쪽 주 측정은 1·2차 매도와 같은 '아래 장벽 먼저'(관문 판정). 사전 등록 elder_red_state 기대 '위 먼저 −'는 보조 aux_p2_upfirst로 따로 보고한다.
"""
import argparse, json, os, sys, types
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import turnpts as TP

WARM = 34          # 앞 34주 색 비움(메모 3)


def _cal(ctx):
    """거래일 달력(SPY 날짜, 넘파이 배열 — check가 자르지 않는 정보: 거래소 일정은 미리 공개됨)."""
    cal = ctx.get('cal')
    if cal is None:
        cal = ctx['spy'].index.to_numpy()
    return pd.DatetimeIndex(cal)


def weekly(d, ctx):
    """주봉 색. 반환 DataFrame(index=주 Period): c, color(1 green / -1 red / 0 blue / NaN), evday(종목의 그 주 마지막 행), ok_ev(전환 사건 둘 자리)."""
    key = ('elder', ctx.get('t'), len(d), d.index[-1] if len(d) else None, d.index[0] if len(d) else None)
    cache = ctx.get('cache')
    if cache is not None and key in cache:
        return cache[key]
    cal = _cal(ctx)
    calw = cal.to_period('W-FRI')
    cal_end = pd.Series(cal, index=calw).groupby(level=0).max()
    cal_ok = (cal_end.dt.weekday == 4) | (cal_end < cal.max())
    dw = d.index.to_period('W-FRI')
    wc = d['c'].groupby(dw).last()
    evday = pd.Series(d.index, index=dw).groupby(level=0).max()
    ce = cal_end.reindex(wc.index)
    complete = (cal_ok.reindex(wc.index).fillna(False).astype(bool) & ce.notna() & (ce <= d.index[-1])).to_numpy()
    W = pd.DataFrame({'c': wc, 'evday': evday, 'cal_end': ce})[complete]
    c = W['c']
    E = c.ewm(span=13, adjust=False).mean()
    M = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    S = M.ewm(span=9, adjust=False).mean()
    Hh = M - S
    up_e, dn_e = E > E.shift(1), E < E.shift(1)
    up_h, dn_h = Hh > Hh.shift(1), Hh < Hh.shift(1)
    col = pd.Series(0.0, index=W.index)
    col[up_e & up_h] = 1.0
    col[dn_e & dn_h] = -1.0
    if len(col):
        col.iloc[:min(WARM, len(col))] = np.nan
    W['color'] = col
    W['ok_ev'] = (W['evday'] == W['cal_end'])
    if cache is not None:
        cache[key] = W
    return W


def _turn(d, ctx, val):
    W = weekly(d, ctx)
    col = W['color']; prev = col.shift(1)
    F = (col == val) & prev.notna() & (prev != val) & W['ok_ev']
    out = pd.Series(False, index=d.index)
    days = W.loc[F.to_numpy(), 'evday']
    out[pd.DatetimeIndex(days)] = True
    return out


def _state(d, ctx, val):
    W = weekly(d, ctx)
    s = pd.Series(np.nan, index=d.index)
    s[pd.DatetimeIndex(W['evday'])] = W['color'].to_numpy()
    st = s.ffill().shift(1)            # 확정 다음 거래일부터
    return (st == val).fillna(False).astype(bool)


def elder_turn_green(d, ctx):
    """F(주 마지막 거래일) = green & ~green.shift(1)."""
    return _turn(d, ctx, 1.0)


def elder_green_state(d, ctx):
    """확정된 직전 주 색이 green인 모든 거래일(상태형)."""
    return _state(d, ctx, 1.0)


def elder_turn_red(d, ctx):
    """F = red & ~red.shift(1)."""
    return _turn(d, ctx, -1.0)


def elder_red_state(d, ctx):
    """확정된 직전 주 색이 red인 거래일(상태형)."""
    return _state(d, ctx, -1.0)


def _mod(name, fs, state, aux):
    m = types.ModuleType(name)
    m.CANDS = {f.__name__: f for f in fs}
    m.STATE = tuple(state)
    m.AUX_UPFIRST = aux
    sys.modules[name] = m
    return m


BUY = _mod('turnpts_buy_elder', (elder_turn_green, elder_green_state), ('elder_green_state',), True)
SELL = _mod('turnpts_sell_elder', (elder_turn_red, elder_red_state), ('elder_red_state',), True)
ALL = {**BUY.CANDS, **SELL.CANDS}


# ───────────── 틀에 끼우기: 문맥에 달력, check는 여러 종목 ─────────────
_build = TP.build_ctx


def build_ctx(data, spy, vix, sectors):
    ctx = _build(data, spy, vix, sectors)
    ctx['cal'] = spy.index.to_numpy()
    return ctx


TP.build_ctx = build_ctx
_check = TP.check
CHECK = {}


def check_many(CANDS, data, ctx):
    bad = []; n = 0
    for t in list(data):
        bad += _check(ALL, {t: data[t]}, ctx); n += 1
    CHECK.update({'tickers': n, 'cuts': 'len−60, len−25, len−3', 'cands': list(ALL), 'bad': [list(map(str, b)) for b in bad],
                  'pass': not bad})
    return bad


TP.check = check_many


# ───────────── 참고 등급(ref_final.md 1절) ─────────────
def ref_grade(o):
    """P2(쪽별 y2) 표본 안·밖·전체·독립 부호 모두 같고, 안·밖 |t|≥1.5, 전체·독립 |t|≥2.0, 사건 30건 이상인 해 중 같은 부호 ≥70%, |계수|≥2%p.
    기대 부호 = +(매수 위 먼저 / 매도 아래 먼저). 반대 부호로 전부 맞으면 'opposite'(ref_final 1절: 반대 부호 표시는 hold_warning 구성 4개만 — 여기선 기록만)."""
    if 'p2' not in o:
        return {'grade': None, 'why': ['사건 30건 미만']}
    g = lambda x, k: (x or {}).get(k)
    ts = {'all': g(o['p2']['all'], 't'), 'is': g(o['p2']['is'], 't'), 'oos': g(o['p2']['oos'], 't'), 'indep': g(o['p2_indep'], 't')}
    coef = g(o['p2']['all'], 'coef')
    yrs = o.get('years') or {}
    out = {}
    for sgn, name in ((1, 'expected'), (-1, 'opposite')):
        why = []
        if any(v is None or sgn * v <= 0 for v in ts.values()): why.append(f'부호 안 맞음 {ts}')
        if any(v is None or abs(v) < 1.5 for v in (ts['is'], ts['oos'])): why.append(f"안/밖 |t| {ts['is']}/{ts['oos']} (각 ≥1.5)")
        if any(v is None or abs(v) < 2.0 for v in (ts['all'], ts['indep'])): why.append(f"전체/독립 |t| {ts['all']}/{ts['indep']} (각 ≥2.0)")
        share = (sum((sgn * v['coef']) > 0 for v in yrs.values()) / len(yrs)) if yrs else 0
        if share < 0.7: why.append(f'해마다 같은 부호 {round(share, 2)} < 0.7')
        if coef is None or sgn * coef < 2.0: why.append(f'|계수| {coef}%p (기대 부호 ≥2)')
        out[name] = {'pass': not why, 'why': why}
    out['grade'] = '참고' if out['expected']['pass'] else ('반대 부호 통과(표시 안 함)' if out['opposite']['pass'] else '해당 없음')
    return out


def summary(side, k, o, gate):
    g = lambda x, kk: (x or {}).get(kk)
    sgn1 = 1 if side == 'buy' else -1
    s = {'side': side, 'state': bool(o.get('state')), 'n_events': o.get('n_events'), 'n_is': o.get('n_is'), 'n_oos': o.get('n_oos'),
         'fires_per_stock_year': o.get('fires_per_stock_year')}
    if 'p2' in o:
        s['p2'] = {p: [g(o['p2'][p], 'coef'), g(o['p2'][p], 't')] for p in ('all', 'is', 'oos')}
        s['p2']['indep'] = [g(o['p2_indep'], 'coef'), g(o['p2_indep'], 't'), g(o['p2_indep'], 'n')]
        s['p1_ex20_ctrl'] = {p: [g(o['p1'][p], 'coef'), g(o['p1'][p], 't')] for p in ('all', 'is', 'oos')}
        de = o['desc']
        # 날것 20일 SPY 초과 수익 차이(사건 평균 − 모든 날 평균, %p) — desc의 p1_net은 방향 부호·비용 반영값이라 되돌림
        raw = lambda x: (sgn1 * (x['p1_net'] / 100 + 0.002)) * 100
        s['ex20_raw_diff_pp'] = round(raw(de['all']) - raw(de['base_all_days']), 3)
        s['up_first_pct'] = [de['all']['up_first'], de['base_all_days']['up_first']]
        s['dn_first_pct'] = [de['all']['dn_first'], de['base_all_days']['dn_first']]
        s['years_pos_share'] = o.get('years_pos_share'); s['years_n'] = len(o.get('years') or {})
        s['qtrs'] = g(o['p2']['all'], 'qtrs')
        if 'aux_p2_upfirst' in o:
            s['aux_p2_upfirst'] = {p: [g(o['aux_p2_upfirst'][p], 'coef'), g(o['aux_p2_upfirst'][p], 't')] for p in ('all', 'is', 'oos')}
    s['gate'] = gate
    s['ref'] = ref_grade(o)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--since', default='2004-01-01')
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--check-max', type=int, default=60)
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--out', default=os.path.join(ROOT, 'chart', 'db', 'turnpts'))
    a = ap.parse_args()
    pre = json.load(open(os.path.join(ROOT, 'chart', 'db', 'turnpts', 'prereg3.json')))
    N = int(pre['N_after'])

    def ns(side, check, mx):
        return argparse.Namespace(side=side, set='_elder', since=a.since, max=mx, local=a.local, check=check, n_total=N, out=a.out)

    if not a.no_check:
        TP.run('buy', ns('buy', True, a.check_max))
        print('룩어헤드', CHECK.get('pass'), CHECK.get('tickers'), file=sys.stderr)
    for side in ('buy', 'sell'):
        TP.run(side, ns(side, False, a.max))
    sfx = '_local' if a.local else ''
    R = {'what': '변곡점 3차 — 엘더 임펄스 시스템(주봉) 종목 패널 4개(prereg3.json stock_panel)', 'prereg': 'chart/db/turnpts/prereg3.json',
         'N_after': N, 'notes': __doc__.split('해석 메모')[1].strip(), 'lookahead_check': CHECK or {'skipped': True},
         'ref_rule': 'core/council/2026-12-13-turnpts/ref_final.md 1절', 'summary': {}, 'raw': {}}
    for side in ('buy', 'sell'):
        p = os.path.join(a.out, f'result_{side}_elder{sfx}.json')
        r = json.load(open(p))
        R['raw'][side] = r
        R['asof'] = r['asof']; R['n_tickers'] = r['n_tickers']; R['thr'] = r['gate']['thr']
        for k, o in r['cands'].items():
            R['summary'][k] = summary(side, k, o, r['gate']['by'][k])
        os.remove(p)
    json.dump(R, open(os.path.join(a.out, f'result_elder{sfx}.json'), 'w'), ensure_ascii=False, indent=1)
    print('끝 elder', file=sys.stderr)


if __name__ == '__main__':
    main()
