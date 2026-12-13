"""변곡점 '참고(검증 미달)' 표시 — 매일 계산(2026-12-14, 합의안 core/council/2026-12-13-turnpts/ref_final.md, 정리 chart/TURNPTS.md 14절)

석스님 12/14 04:50 "어느 정도 시점에 '지금 조심하세요 … 분할매수 해야 할 때입니다' 이 정도 알려주면 좋은데" → A안(04:52) → Fable·아스트라 합의.
정식 관문(t ≥ 3.46 등)을 넘은 신호가 아니라 '결과를 본 뒤 정한 참고 기준'(사후)에 든 5개를 화면에 '참고(검증 미달)'로만 보인다.

- 분할매수 참고(buy_ref)  = panic_rebound_loser 사건(공포 뒤 시장 폭 회복 때 52주 −30% 이하 종목, 첫날)
- 매수 보류 참고(hold_ref) = sell_climax·residual_snapback·avwap_reclaim·shock_vol_dn 넷 중 하나라도(각 첫날) — hold_warning 동결 정의 그대로
- 같은 종목은 20거래일 간격(앞 사건에서 20봉 안의 재발화는 새 사건이 아님 — 연장·가산 없음), 표시 20거래일(발생일 포함 D+1 … D+20, 다음 거래일 만료).

지킬 것(ref_final.md 5절)
- 수식은 백테스트 원식(chart/tools/turnpts_buy.py·turnpts_buy2.py)과 문맥(turnpts.build_ctx)·첫날(turnpts.first_day)을 그대로 불러 쓴다(복사해 고치지 않음).
- 기존 xsig(shown·그림자 기록)·정식 콜·점수·순위·비중 제안·알림과 완전히 분리: 결과는 종목 파일의 'ref' 칸·index.json 줄의 'rf' 칸에만.
  hold_warning(앞으로 자료 검증)·panic 그림자(data/xsig/log) 기록은 여기서 만들지도 읽지도 않는다 — 표시용 20일·묶음·혼재 처리는 검증 사건 생성에 안 씀.
- 끄기: 등록부(chart/data/xsig_registry.json) 맨 위 "ref_display": "off" 한 줄 → 계산·기록 안 함, 화면도 숨김.
- 자동 내림만: 등록부 ref.items[].judge 신호(정식 판정 대상)의 상태가 judge_ok 밖이 되면(기각·내림·표시 승격) 그 참고는 그날부터 안 씀. 자동 승격 없음.
- 계산 실패는 그 칸(종류)만 비우고 나머지는 그대로. 결손(VIX 기준일 값 없음·종목 수 부족)은 그 종류 전체를 그날 비운다(안 켜짐과 구분해 info에 까닭).
"""
import json, os, sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import turnpts as TP          # build_ctx · first_day · atr_w (백테스트 틀)
import turnpts_buy as TB      # sell_climax · residual_snapback · panic_rebound_loser · avwap_reclaim (원식)
import turnpts_buy2 as TB2    # shock_vol_dn (원식)

ROOT = os.path.abspath(os.path.join(HERE, '..'))
REG = os.path.join(ROOT, 'data', 'xsig_registry.json')

WINDOW = 20       # 표시 거래일(발생일 포함)
GAP = 20          # 같은 종목 사건 간격(거래일) — 앞 사건 뒤 20봉 안의 재발화는 새 사건 아님
REF_BARS = 420    # 종목마다 쓰는 최근 봉(252일 최고가 + 10일 창 + 간격 사슬 여유 — tests/ref_lookahead.py가 전체 기간 계산과 같음을 확인)
REF_MIN_N = 300   # 횡단면(시장 폭·섹터 평균)을 믿을 최소 종목 수 — 미만이면 그날 계산 안 함(요청 종목 하나 다시 계산 등)

FUNCS = {   # 원식 그대로(불러 씀)
    'panic_rebound_loser': TB.panic_rebound_loser,
    'sell_climax': TB.sell_climax,
    'residual_snapback': TB.residual_snapback,
    'avwap_reclaim': TB.avwap_reclaim,
    'shock_vol_dn': TB2.shock_vol_dn,
}
KINDS = {'buy_ref': ['panic_rebound_loser'],
         'hold_ref': ['sell_climax', 'residual_snapback', 'avwap_reclaim', 'shock_vol_dn']}
NEEDS_VIX = {'panic_rebound_loser'}


def registry():
    try:
        return json.load(open(REG, encoding='utf-8'))
    except Exception:
        return {}


def config(reg=None):
    """켜진 참고 종류 {kind: [신호 id]}. ref_display가 on이 아니면 빈 dict. 판정 신호 상태가 judge_ok 밖이면 그 종류는 내림."""
    reg = reg if reg is not None else registry()
    if reg.get('ref_display', 'off') != 'on':
        return {}
    st = {s.get('id'): s.get('status') for s in reg.get('signals', [])}
    out = {}
    for it in (reg.get('ref') or {}).get('items', []):
        k = it.get('id')
        if k not in KINDS:
            continue
        if it.get('judge') and st.get(it['judge']) not in (it.get('judge_ok') or []):
            continue   # 자동 내림(정식 판정에서 기각·내림·승격되면 참고 표시도 그날 내림)
        sigs = [s for s in (it.get('src') or []) if s in FUNCS]
        if sigs == KINDS[k]:   # 명단은 동결 — 등록부와 코드가 다르면 쓰지 않는다
            out[k] = sigs
    return out


def spaced(ev, gap=GAP):
    """bool 배열 → 같은 종목 gap봉 간격 사건만(앞에 남긴 사건에서 gap봉 이상 지나야 새 사건)."""
    ev = np.asarray(ev, dtype=bool)
    keep = np.zeros(len(ev), dtype=bool)
    last = -10 ** 9
    for i in np.flatnonzero(ev):
        if i - last >= gap:
            keep[i] = True
            last = i
    return keep


def events(d, ctx, sigs):
    """한 종목·한 종류. 반환 (남긴 사건 bool 배열, {신호 id: 첫날 bool 배열}). 원식 F → turnpts.first_day → 넷 중 하나라도 → 간격."""
    fd = {}
    for s in sigs:
        F = FUNCS[s](d, ctx).reindex(d.index)
        fd[s] = TP.first_day(F).to_numpy(dtype=bool)
    u = np.zeros(len(d), dtype=bool)
    for v in fd.values():
        u |= v
    return spaced(u), fd


def active(idx, keep, fd, window=WINDOW):
    """마지막 봉 기준 표시 중인 사건 → {on_day, d(D+n, 발생일 = 1), left, src(그날 켜진 원인), hits(창 안 원인별 첫날)} 또는 None."""
    n = len(idx)
    on = np.flatnonzero(keep)
    if not len(on):
        return None
    p = int(on[-1]); k = n - 1 - p + 1
    if k > window:
        return None
    hits = {s: [str(idx[i].date()) for i in np.flatnonzero(v[p:]) + p] for s, v in fd.items()}
    return {'on_day': str(idx[p].date()), 'd': int(k), 'left': int(window - k),
            'src': [s for s, v in fd.items() if v[p]], 'hits': {s: h for s, h in hits.items() if h}}


def _cut(x, a):
    return x[x.index <= a] if x is not None else None


def day(data, spy, vix, sectors, asof, reg=None, bars=REF_BARS, min_n=REF_MIN_N):
    """매일(engine._finish 끝, 전 종목 판만). data: {티커: DataFrame(o,h,l,c,v) 조정가}(비자동 종목), spy: DataFrame(o,h,l,c,v),
    vix: ^VIX 종가 Series(원 날짜), sectors: {티커: 섹터}(universe 'sector' — 백테스트와 같은 칸), asof: 기준일.
    반환 (refs {티커: {asof, v, buy_ref?, hold_ref?}} — 표시 중인 것만, info {kinds, n, miss{kind: 까닭}, err{kind: 건수}}).
    모든 입력은 기준일 이하로 자른다(미래 봉이 섞여도 안 씀). 마지막 봉 ≠ 기준일인 종목은 그날 계산하지 않음."""
    reg = reg if reg is not None else registry()
    cfg = config(reg)
    a = pd.Timestamp(asof).normalize()
    info = {'asof': str(a.date()), 'kinds': sorted(cfg), 'miss': {}, 'err': {}, 'n': 0}
    if not cfg:
        return {}, info
    D = {}
    for t, df in data.items():
        df = _cut(df, a)
        if df is None or not len(df) or df.index[-1] != a:
            continue
        D[t] = df.iloc[-bars:]
    info['n'] = len(D)
    if len(D) < min_n:
        info['miss'] = {k: f'종목 {len(D)} < {min_n}' for k in cfg}
        return {}, info
    sp = _cut(spy, a)
    if sp is None or not len(sp) or sp.index[-1] != a:
        info['miss'] = {k: 'SPY 기준일 값 없음' for k in cfg}
        return {}, info
    sp = sp.iloc[-(bars + 300):]
    vx = _cut(vix.dropna(), a) if vix is not None else None
    vix_ok = vx is not None and len(vx) and vx.index[-1] == a
    kinds = dict(cfg)
    for k, sigs in list(kinds.items()):
        if any(s in NEEDS_VIX for s in sigs) and not vix_ok:
            info['miss'][k] = 'VIX 기준일 값 없음'
            del kinds[k]
    if not kinds:
        return {}, info
    ctx = TP.build_ctx(D, sp, vx.iloc[-(bars + 300):] if vix_ok else None, sectors)
    ver = (reg.get('ref') or {}).get('version')
    out = {}
    for t, d in D.items():
        ctx['t'] = t
        r = {}
        for k, sigs in kinds.items():
            try:
                keep, fd = events(d, ctx, sigs)
                x = active(d.index, keep, fd)
                if x:
                    r[k] = x
            except Exception as e:   # 그 칸만 비움
                info['err'][k] = info['err'].get(k, 0) + 1
                if info['err'][k] <= 3:
                    print('참고 표시 계산 실패', t, k, repr(e)[:160])
        if r:
            out[t] = {'asof': str(a.date()), 'v': ver, **r}
    return out, info


def rf(ref):
    """index.json 줄용 작은 칸: {'b': D+n, 'h': D+n} 중 켜진 것."""
    if not ref:
        return None
    o = {}
    if ref.get('buy_ref'):
        o['b'] = ref['buy_ref']['d']
    if ref.get('hold_ref'):
        o['h'] = ref['hold_ref']['d']
    return o or None


# ───────────── 묶음 기술 통계(일회성, 깃허브 Actions core/heavy 'turnpts_ref_bundle') ─────────────
# ref_final.md 2절: 매수 보류 넷 중 하나라도(20거래일 간격) 묶음의 기술 통계를 과거 자료로 한 번 계산해 등록부에 '표시용 참고'로만.
# 판정·누적 검정 수 N에 넣지 않는다(회귀·t 없음 — 사건 날 평균만). 백테스트와 같은 자료(turnpts.run과 같은 load·종목·앞 250봉 버림).
def bundle(local=False, since='2004-01-01', out=None):
    import time
    import tvpicks as T
    t0 = time.time()
    U = json.load(open(os.path.join(ROOT, 'db', 'universe.json')))
    tick = [x['t'] for x in U['list'] if not x.get('auto')]
    sectors = {x['t']: x.get('sector', '?') for x in U['list']}
    data = T.load(tick + ['SPY', '^VIX'], since, local=local)
    spy = data.pop('SPY'); vixd = data.pop('^VIX', None)
    vix = vixd['c'] if vixd is not None else None
    data = {t: d[~d.index.duplicated()] for t, d in data.items() if len(d) >= (TP.W + 150 if not local else 120)}
    ctx = TP.build_ctx(data, spy, vix, sectors)
    w = 0 if local else TP.W
    rows = []
    sigs = KINDS['hold_ref']
    for t, d in data.items():
        ctx['t'] = t
        keep, fd = events(d, ctx, sigs)
        A = TP.atr_w(d, 20)
        o, _, _ = TP.barrier(d, A)
        ex = T.fwd_excess(d, spy, TP.H).to_numpy()
        df = pd.DataFrame({'date': d.index, 't': t, 'ev': keep, 'out': o, 'ex20': ex,
                           **{'c_' + s: v for s, v in fd.items()}}).iloc[w:]
        rows.append(df)
    P = pd.concat(rows, ignore_index=True).dropna(subset=['ex20', 'out'])

    def desc(X):
        return {'n': int(len(X)), 'up_first': round(float((X['out'] == 1).mean()) * 100, 1),
                'dn_first': round(float((X['out'] == -1).mean()) * 100, 1),
                'p1_net': round(float(X['ex20'].mean() - TP.COST_RT) * 100, 3)}
    E = P[P['ev']]
    R = {'what': '매수 보류 참고 묶음(sell_climax·residual_snapback·avwap_reclaim·shock_vol_dn 넷 중 하나라도, 각 첫날 → 같은 종목 20거래일 간격) 사건 날 기술 통계 — 표시용 참고, 판정·N에 안 넣음',
         'asof': str(spy.index[-1].date()), 'n_tickers': len(data), 'events': desc(E), 'all_days': desc(P),
         'is': desc(E[E['date'] < TP.SPLIT]), 'oos': desc(E[E['date'] >= TP.SPLIT]),
         'qtrs': int(E['date'].dt.to_period('Q').nunique()), 'years': int(E['date'].dt.year.nunique()),
         'by_cause_on_event': {s: int(E['c_' + s].sum()) for s in sigs},
         'multi_cause_share': round(float((E[['c_' + s for s in sigs]].sum(axis=1) >= 2).mean()) * 100, 1),
         'note': 'up_first/dn_first = 진입(t+1 시가) ± 2×ATR20 삼중 장벽 위·아래 먼저(%), p1_net = 비용 0.20% 뺀 20일 SPY 초과(%) 평균. 통제·회귀 없음.',
         'took_s': round(time.time() - t0)}
    out = out or os.path.join(ROOT, 'db', 'turnpts')
    os.makedirs(out, exist_ok=True)
    fn = os.path.join(out, 'ref_bundle' + ('_local' if local else '') + '.json')
    json.dump(R, open(fn, 'w'), ensure_ascii=False, indent=1)
    print('끝 묶음 기술 통계', R['events'], R['all_days'], R['took_s'], '초', file=sys.stderr)
    return R


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--bundle', action='store_true')
    ap.add_argument('--local', action='store_true')
    A_ = ap.parse_args()
    if A_.bundle:
        bundle(local=A_.local)
