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


def reuse(old, asof, last_bar, reg=None):
    """요청 종목만 다시 계산할 때(전 종목 판 아님) 지난 ref를 이어 써도 되는지 — 아스트라 검증 must_fix 1.
    기준일(old.asof = 오늘 기준일)·버전(old.v = 등록부 ref.version)·판정 상태(지금 config에 켜진 종류만)·종목 마지막 봉(= 기준일)이
    모두 맞을 때만 그 종류를 남긴다. D+n이 1..WINDOW 밖이면 버림. 하나도 안 남으면 None(ref·rf 함께 비움)."""
    if not isinstance(old, dict):
        return None
    reg = reg if reg is not None else registry()
    a = pd.Timestamp(asof).normalize()
    if old.get('asof') != str(a.date()):
        return None
    if last_bar is None or pd.Timestamp(last_bar).normalize() != a:
        return None
    ver = (reg.get('ref') or {}).get('version')
    if ver is None or old.get('v') != ver:
        return None
    out = {'asof': old['asof'], 'v': ver}
    for k in config(reg):
        x = old.get(k)
        if isinstance(x, dict) and isinstance(x.get('d'), int) and 1 <= x['d'] <= WINDOW and x.get('on_day'):
            out[k] = x
    return out if any(k in out for k in KINDS) else None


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


# ───────────── 등록부 'ref' 칸 만들기(숫자는 결과 원자료에서 — 손으로 옮기지 않음) ─────────────
# python3 chart/tools/xref.py --registry  → chart/data/xsig_registry.json 의 ref 칸(숫자·문구)을 다시 씀. ref_display는 건드리지 않음(없으면 on).
# 검사 tests/ref_registry.py가 등록부 숫자 = 결과 파일, 명단 = 참고 기준(ref_final.md 1절)을 확인한다.
CRIT = {'sign_all_same': True, 'is_oos_t': 1.5, 'all_indep_t': 2.0, 'years_same': 0.7, 'years_min_events': 30, 'coef_pp': 2.0}
RESULTS = {'buy': 'result_buy.json', 'sell': 'result_sell.json', 'buy2': 'result_buy2.json', 'sell2': 'result_sell2.json'}


def _results():
    out = {}
    for k, fn in RESULTS.items():
        R = json.load(open(os.path.join(ROOT, 'db', 'turnpts', fn), encoding='utf-8'))
        for sid, o in R['cands'].items():
            out[sid] = (fn, o)
    return out


def passes(o):
    """참고 등급 기준(ref_final.md 1절, 사후 기준). 반환 (통과?, 부호 +1/−1).
    결과 파일 'years'는 turnpts.py가 이미 사건 30건 이상인 해만 담음(years_min_events)."""
    if 'p2' not in o:
        return False, 0
    a, i, oo, ind = o['p2']['all'], o['p2']['is'], o['p2']['oos'], o['p2_indep']
    if not all((a, i, oo, ind)):
        return False, 0
    ts = [a['t'], i['t'], oo['t'], ind['t']]
    sg = {1 if t > 0 else -1 for t in ts}
    yrs = o.get('years') or {}
    c = a['coef']
    ys = sum((v['coef'] > 0) == (c > 0) for v in yrs.values()) / len(yrs) if yrs else 0
    ok = (len(sg) == 1 and abs(i['t']) >= CRIT['is_oos_t'] and abs(oo['t']) >= CRIT['is_oos_t'] and abs(a['t']) >= CRIT['all_indep_t']
          and abs(ind['t']) >= CRIT['all_indep_t'] and ys >= CRIT['years_same'] and abs(c) >= CRIT['coef_pp'])
    return ok, (1 if c > 0 else -1)


def _cause(sid, fn, o, reg):
    a = o['p2']['all']; yrs = o.get('years') or {}
    name = next((x.get('name') for x in reg.get('signals', []) if x.get('id') == sid), sid)
    return {'id': sid, 'name': name, 'n': int(o['n_events']), 'p2': [round(a['coef'], 3), a['t']], 'p1': [round(o['p1']['all']['coef'], 3), o['p1']['all']['t']],
            'p2_t_is': o['p2']['is']['t'], 'p2_t_oos': o['p2']['oos']['t'], 'indep_t': o['p2_indep']['t'],
            'qtrs': int(a['qtrs']), 'years30': len(yrs), 'n_other': int(o['n_events']) - sum(int(v['n']) for v in yrs.values()), 'up_first': o['desc']['all']['up_first'], 'dn_first': o['desc']['all']['dn_first'],
            'base_up_first': o['desc']['base_all_days']['up_first'], 'base_dn_first': o['desc']['base_all_days']['dn_first'],
            'no_earn': [round(o['p2_no_earn']['coef'], 3), o['p2_no_earn']['t']] if o.get('p2_no_earn') else None,
            'src': f'chart/db/turnpts/{fn}'}


# 신호 묶음(투표, 2026-12-14 — 합의 core/council/2026-12-14-ensemble/final.md, 정리 chart/TURNPTS.md 17절) 결과로 □ 약점 칸에 붙이는 고정 문장.
# 숫자 없이 늘 같은 문장 — 종목별 '몇 종류 켜짐'은 계산·표시하지 않는다.
VOTE_HOLD_WEAK = '다른 종류의 매수 신호가 함께 울려도 이 약함은 줄지 않았어요 — 같은 급락 상황을 다시 잰 것이라 새 근거는 아니에요(2026.12.11 자료).'


def registry_ref(reg=None):
    reg = reg if reg is not None else registry()
    R = _results()
    pk = R['panic_rebound_loser'][1]
    py = pk['years']; n = pk['n_events']
    c_p = _cause('panic_rebound_loser', *R['panic_rebound_loser'], reg)
    hold = [_cause(s, *R[s], reg) for s in KINDS['hold_ref']]
    svd = next(c for c in hold if c['id'] == 'shock_vol_dn')
    up = R['shock_vol_up'][1]
    f = lambda x, d=2: f'{x:+.{d}f}'.replace('-', '−')
    dn_lo, dn_hi = min(c['dn_first'] for c in hold), max(c['dn_first'] for c in hold)
    oos = [c['p2_t_oos'] for c in hold]
    bpath = os.path.join(ROOT, 'db', 'turnpts', 'ref_bundle.json')
    bundle_ = None
    if os.path.exists(bpath):
        B = json.load(open(bpath, encoding='utf-8'))
        bundle_ = {k: B[k] for k in ('events', 'all_days', 'is', 'oos', 'qtrs', 'years', 'multi_cause_share', 'asof', 'n_tickers')}
        bundle_['title'] = '묶음 기술 통계(통제 전)'
        bundle_['src'] = 'chart/db/turnpts/ref_bundle.json'
        bundle_['note'] = '표시용 참고 — 판정·누적 검정 수 N에 넣지 않음, 통제·회귀 없는 사건 날 평균'
    return {
        'version': '2026-12-14 v1', 'frozen_asof': '2026-12-11', 'council': 'core/council/2026-12-13-turnpts/ref_final.md', 'doc': 'chart/TURNPTS.md 14절',
        'criteria': 'P2(위 장벽 먼저) 표본 안·밖·전체·독립 사건 부호가 모두 같고, 안·밖 각 |t| ≥ 1.5, 전체·독립 각 |t| ≥ 2.0, 사건 30건 이상인 해 중 같은 부호 ≥ 70%, |계수| ≥ 2%p — 결과를 본 뒤 정한 사후 기준',
        'criteria_num': CRIT, 'window': WINDOW, 'gap': GAP, 'rare_qtrs': 40, 'legend': '참고(검증 미달)',
        'fixed': '정식 검증 미달. 결과를 본 뒤 정한 참고 기준입니다. 2026.12.11 자료',
        'live_note': '2026-12-14 이후 실제 성적은 정식 판정 전까지 화면에 내지 않습니다(정식 검증을 흐리지 않게).',
        'cells_note': "'비슷한 종목 대비'는 같은 날 RSI·200일선 거리·12-1 모멘텀·20일 변동성·신저가·급락·52주 낙폭이 비슷한 종목과 비교한 값(통제 뒤)이에요. 위 장벽 = 다음 날 시가 + 2×ATR20, 20거래일 안.",
        'items': [
            {'id': 'buy_ref', 'label': '분할매수', 'title': '분할매수 참고', 'sub': '공포 뒤 낙폭주', 'shape': 'diamond', 'pos': 'below',
             'judge': 'panic_rebound_loser', 'judge_ok': ['shadow'], 'src': KINDS['buy_ref'],
             'line': '공포가 지나고 시장 폭이 되살아나기 시작한 첫날, 고점보다 크게 빠져 있던 종목이에요. 한 번에 말고 나눠 사는 쪽의 참고로만 보세요.',
             'cond': '조건: VIX 10일 최고 30 이상 · 시장 폭(50일선 위 종목 비율)이 10일 최저 25% 이하에서 25%p 이상 회복한 첫날 · 52주 고점 대비 30% 이상 하락',
             'weak': [f"사건의 {round(py['2008']['n'] / n * 100)}%가 2008년 한 해",
                      f"사건 분기 {c_p['qtrs']}개 · 사건 30건 이상인 해 {c_p['years30']}개뿐" + (f"(그 밖의 해 사건 {c_p['n_other']}건)" if c_p['n_other'] > 0 else ''),
                      '생존 편향 — 지금 남아 있는 종목만으로 시험해 유리하게 나왔을 수 있음',
                      f"2022년엔 반대({f(py['2022']['coef'])}%p)",
                      f"통제 전 위 장벽 먼저 {c_p['up_first']}% ≈ 평소 {c_p['base_up_first']}%"],
             'causes': [c_p]},
            {'id': 'hold_ref', 'label': '매수 보류', 'title': '매수 보류 참고', 'sub': '급락 뒤 반등 신호 4종 중 하나', 'shape': 'square', 'pos': 'above',
             'judge': 'hold_warning', 'judge_ok': ['prereg'], 'src': KINDS['hold_ref'],
             'line': '거래량이 터지거나 시장·섹터로 설명되지 않는 급락 뒤, 바닥 신호처럼 보이는 네 가지 중 하나가 켜진 종목이에요.',
             'fixed2': '비슷하게 빠진 다른 종목보다 반등이 약했던 조건입니다. 추가 하락을 뜻하지 않습니다.',
             'causes_note': '원인마다 따로 본 숫자예요. 넷의 평균·최댓값은 묶음 성적이 아닙니다.',
             'weak': [f"통제 전 아래 장벽(−2×ATR) 먼저 {dn_lo}~{dn_hi}% ≈ 평소 {hold[0]['base_dn_first']}% — 더 떨어진다는 근거는 없음",
                      f"표본 밖(2017~) t {f(max(oos))} ~ {f(min(oos))} — 넷 중 {sum(abs(c['p2_t_oos']) < abs(c['p2_t_is']) for c in hold)}개는 표본 안보다 약함",
                      f"8% 넘는 급락 + 거래량 3배는 실적 발표 추정일을 빼면 통계적으로 뚜렷하지 않음({f(svd['no_earn'][0])}%p, t {f(svd['no_earn'][1])})",
                      VOTE_HOLD_WEAK],
             'causes': hold, 'bundle': bundle_}],
        'not_shown': [{'id': 'shock_vol_up', 'name': next((x.get('name') for x in reg.get('signals', []) if x.get('id') == 'shock_vol_up'), ''),
                       'why': f"글자로는 참고 기준(반대 부호)에 들지만 등록된 가설이 아니라 표시하지 않음 — 실적 발표 추정일을 빼면 부호도 뒤집힘(P2 {f(up['p2_no_earn']['coef'])}%p, t {f(up['p2_no_earn']['t'])})"}],
    }


def write_registry():
    reg = registry()
    reg.setdefault('ref_display', 'on')
    reg['ref'] = registry_ref(reg)
    # 키 순서: ref_display·ref는 display 바로 뒤(읽기 쉽게)
    keys = list(reg)
    order = [k for k in keys if k not in ('ref_display', 'ref')]
    i = order.index('display') + 1 if 'display' in order else len(order)
    order = order[:i] + ['ref_display', 'ref'] + order[i:]
    out = {k: reg[k] for k in order}
    with open(REG, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('등록부 ref 칸 씀', out['ref']['version'], '묶음' if out['ref']['items'][1]['bundle'] else '묶음 없음(아직)')


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--bundle', action='store_true')
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--registry', action='store_true')
    A_ = ap.parse_args()
    if A_.bundle:
        bundle(local=A_.local)
    if A_.registry:
        write_registry()
