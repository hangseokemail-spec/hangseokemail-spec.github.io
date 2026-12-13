"""검증된 보조 신호(xsig) — 석스 차트 전체가 같이 쓰는 한 곳 (2026-12-13 석스님 "내 chart 전체에 일괄 반영되게 … 어딘 되고 어딘 안되게 하지 말고")

흐름(한 길):
  등록부 chart/data/xsig_registry.json  ← 신호마다 상태 shadow(그림자: 계산·기록만) / shown(화면 표시) / retired(내림) / rejected(기각)
  계산      xsig.compute(df, spy)         ← 수식은 백테스트와 같은 함수(chart/tools/tvpicks.py)를 그대로 불러 씀 → 화면 값 = 검증한 값
  쓰는 곳   engine._finish                ← 종목 파일 data/t/<티커>.json 의 'xsig' 칸 + index.json 줄의 'xs'(켜진 shown 신호 id)
            → Picker 종목 화면(chart/app.js)·브리프 Chart 탭(brief/chart.js 가운데 판·TOP10 줄)이 같은 칸을 읽고, 설명 팝업은 등록부 한 곳.
  기록      data/xsig/log/<기준일>.json  (chart-daily가 chart/data를 커밋하므로 따로 경로를 더하지 않음)     ← 그림자·표시 신호가 켜진 종목(실시간 성적 채점용, xsig_track.py)
상태를 바꾸는 규칙(협의 최종안 core/council/2026-12-13-chart-ta/final.md C절) — chart/XSIG.md.
  자동 올림은 '꼬리표·팝업 설명(shown)'까지만, 자동 내림은 언제든. TOP10 순서·판정·모델 특징은 이 길로 바꾸지 않는다.
  끄기: 등록부 맨 위 "display": "off" 한 줄이면 전 화면 꼬리표가 숨는다(신호별은 "hide": true).
"""
import json, os, sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REG = os.path.join(ROOT, 'data', 'xsig_registry.json')
sys.path.insert(0, HERE)
import tvpicks as TV   # 수식 원본(백테스트와 같은 코드)

BARS = 1000   # 계산에 쓰는 최근 봉 수(칼만은 앞쪽 상태에 기대므로 넉넉히 — xsig_check가 전체 계산과 값 일치를 확인)

# 신호 id → (df_ohlcv(o,h,l,c,v), spy) 를 받아 bool Series를 돌려주는 함수. 새 신호는 여기 한 줄 + 등록부 한 덩어리.
IMPL = {
    'tsv_bull': lambda d, spy: TV.ind_tsv(d)['div_bull'],
    'kalman_dn': lambda d, spy: TV.ind_kalman(d)['event_dn'],
}


def impl(sig):
    """등록부 신호 → 계산 함수. IMPL에 있으면 그것, 없으면 등록부 'impl' {func: tvpicks 함수 이름, col: 칸, kwargs, spy}로 만든다
    (월간 관문 xsig_gate.py가 통과시킨 새 신호는 코드 수정 없이 이 길로 바로 계산된다)."""
    if sig['id'] in IMPL:
        return IMPL[sig['id']]
    m = sig.get('impl') or {}
    f = getattr(TV, m.get('func', ''), None)
    if not f:
        return None
    kw, col, use_spy, gt = m.get('kwargs') or {}, m.get('col'), m.get('spy'), m.get('gt')

    def g(d, spy):   # xsig_gate.fn과 같은 규칙(연속값이면 사전 등록한 문턱 gt)
        x = (f(d, spy, **kw) if use_spy else f(d, **kw))[col]
        return x > float(gt) if gt is not None and x.dtype != bool and x.dtype != object else x
    return g


def registry():
    try:
        return json.load(open(REG, encoding='utf-8'))
    except Exception:
        return {'signals': []}


def live_ids(reg=None):
    """계산할 신호(그림자·표시)."""
    reg = reg or registry()
    return [s['id'] for s in reg.get('signals', []) if s.get('status') in ('shadow', 'shown') and impl(s)]


def to_tv(df):
    """engine/load_csv 꼴(open·high·low·close·volume) → tvpicks 꼴(o·h·l·c·v)."""
    return df.rename(columns={'open': 'o', 'high': 'h', 'low': 'l', 'close': 'c', 'volume': 'v'})[['o', 'h', 'l', 'c', 'v']]


def compute(df, spy=None, reg=None, bars=BARS):
    """한 종목. 반환 {id: {'on': 오늘 켜짐, 'last': 마지막으로 켜진 날, 'n60': 최근 60거래일 켜진 날 수, 'status': 상태}}."""
    reg = reg or registry()
    st = {s['id']: s.get('status') for s in reg.get('signals', [])}
    rv = {s['id']: s.get('rev') for s in reg.get('signals', [])}
    d = to_tv(df).iloc[-bars:]
    sp = to_tv(spy).iloc[-bars - 300:] if spy is not None else None
    out = {}
    fs = {s['id']: impl(s) for s in reg.get('signals', [])}
    for sid in live_ids(reg):
        try:
            s = fs[sid](d, sp).fillna(False).astype(bool)
        except Exception as e:
            out[sid] = {'err': type(e).__name__, 'status': st.get(sid)}
            continue
        on = s[s]
        out[sid] = {'on': bool(s.iloc[-1]), 'last': str(on.index[-1].date()) if len(on) else None,
                    'n60': int(s.iloc[-60:].sum()), 'status': st.get(sid), 'rev': rv.get(sid), 'asof': str(d.index[-1].date()),
                    'days': [str(x.date()) for x in s.iloc[-130:][s.iloc[-130:]].index]}   # 차트 표시용(최근 130봉 켜진 날)
    return out


def shown_on(xs, reg=None):
    """index.json 줄에 붙일 짧은 목록 — 화면에 보이는(shown) 신호 중 오늘 켜진 것. 등록부 display:off·신호 hide면 비움."""
    reg = reg or _REG_CACHE.setdefault('r', registry())
    if reg.get('display', 'on') != 'on':
        return []
    hid = {s['id'] for s in reg.get('signals', []) if s.get('hide')}
    return [k for k, v in (xs or {}).items() if v.get('status') == 'shown' and v.get('on') and k not in hid]


_REG_CACHE = {}


# ───────────── 시장 문맥이 필요한 그림자(변곡점 회차 2026-12, chart/TURNPTS.md) ─────────────
# panic_rebound_loser는 ^VIX와 전 종목 시장 폭(50일선 위 비율)이 필요해 종목 하나만 보는 compute()에 안 맞는다.
# 그래서 engine이 종목 고리를 돌며 모아 둔 종가(panic_pick — 비자동 종목, 기준일 이하로 자른 뒤 300봉 이상, 최근 PANIC_BARS봉)로
# 하루에 한 번만 panic_shadow_day()를 불러 기록(log)에만 넣는다. 화면·종목 파일(data/t)·index.json에는 아무것도 안 씀.
# 식은 chart/tools/turnpts_buy.py panic_rebound_loser + turnpts.first_day 그대로(tests/turnpts_shadow_consistency.py가 확인).
# 2026-12-13 아스트라 검증 must_fix: 기준일 이하로 명시적으로 자름 · 결과 날짜 = 기준일 검사 · shadow_start 이전 날짜는 안 씀 ·
# VIX·시장 폭 결손은 '안 켜짐(state false)'과 구분(state null + reason) · 실패 때 같은 기준일 정상 기록 보존 · 원자적 쓰기.
PANIC_ID = 'panic_rebound_loser'
PANIC_BARS = 320       # 252일 최고가 + 전날(첫날 판정) + 여유
PANIC_MIN_BARS = 300   # 운영 종목 선택: 기준일 이하로 자른 봉이 이만큼 있어야(engine과 검사가 같은 panic_pick을 씀)
PANIC_MIN_N = 300      # 운영: 그날 시장 폭 분모(50일선이 있는 종목)가 이보다 적으면 결손(517종목 판에서 정상은 500 안팎)


def _ts(x):
    return pd.Timestamp(x).normalize()


def panic_pick(close, asof, stale_bd=3, min_bars=PANIC_MIN_BARS):
    """운영과 같은 종목 선택(engine._finish와 검사가 같이 씀). close: 조정 종가 Series(날짜 색인).
    기준일(asof) 이하로 자르고 → 마지막 봉이 기준일보다 평일 stale_bd일 넘게 늦으면 제외(engine STALE_BD와 같은 규칙) →
    봉 min_bars개 미만 제외 → 최근 PANIC_BARS봉. 제외면 None."""
    if close is None:
        return None
    a = _ts(asof)
    c = close[close.index <= a]
    if len(c) < min_bars or np.busday_count(c.index[-1].date(), a.date()) > stale_bd:
        return None
    return c.iloc[-PANIC_BARS:]


def panic_rebound_loser_day(closes, vix, asof=None):
    """closes: {티커: 조정 종가 Series(최근 PANIC_BARS봉)}, vix: ^VIX 종가 Series(날짜 색인), asof: 기준일(주면 종가·VIX를 그 이하로 자름).
    반환 (켜진 티커 목록, 그날 시장 상태 dict). 사건 = 첫날만(어제는 안 켜졌고 오늘 켜짐). 결손 판단은 panic_shadow_day가 한다."""
    if vix is None or not closes:
        return [], {'err': 'VIX 또는 종가 없음'}
    a = _ts(asof) if asof is not None else None
    if a is not None:   # 미래 봉이 섞여 들어와도 기준일 이후는 계산에 안 쓴다
        closes = {t: s[s.index <= a] for t, s in closes.items()}
        closes = {t: s for t, s in closes.items() if len(s)}
        vix = vix[vix.index <= a]
        if not closes or not len(vix):
            return [], {'err': 'VIX 또는 종가 없음'}
    C = pd.DataFrame({t: s.astype('float64') for t, s in closes.items()}).sort_index()
    C = C.iloc[-PANIC_BARS:]
    sma50 = C.rolling(50).mean()
    valid = C.notna() & sma50.notna()
    breadth = ((C > sma50) & valid).sum(axis=1) / valid.sum(axis=1).replace(0, np.nan)
    bmin = breadth.rolling(10).min()
    vmax = vix.astype('float64').rolling(10).max()
    state = (vmax >= 30) & (bmin <= 0.25) & (breadth - bmin >= 0.25)
    state = state.reindex(C.index).fillna(False).astype(bool)
    last = C.index[-1]
    on = []
    for t, s in closes.items():   # 낙폭은 종목 자기 날짜로(turnpts_buy와 같게 — 합집합 날짜의 빈칸이 252일 창을 끊지 않게)
        c = s.dropna().astype('float64')
        if not len(c) or c.index[-1] != last:
            continue
        dd = c / c.rolling(252).max() - 1
        ev = (state.reindex(c.index).fillna(False).astype(bool) & (dd <= -0.30)).iloc[-2:]
        if len(ev) == 2 and ev.iloc[-1] and not ev.iloc[-2]:
            on.append(t)
    on.sort()
    v10 = vmax.reindex(C.index).iloc[-1]
    mk = {'date': str(last.date()), 'state': bool(state.iloc[-1]), 'vix10max': None if pd.isna(v10) else round(float(v10), 2),
          'br50': None if pd.isna(breadth.iloc[-1]) else round(float(breadth.iloc[-1]), 4),
          'br50_min10': None if pd.isna(bmin.iloc[-1]) else round(float(bmin.iloc[-1]), 4), 'n': int(valid.iloc[-1].sum())}
    return on, mk


def panic_active(asof, reg=None):
    """그날 기록 대상인가: 등록부에서 panic_rebound_loser가 shadow이고 기준일 ≥ shadow_start."""
    reg = reg or registry()
    s = next((x for x in reg.get('signals', []) if x.get('id') == PANIC_ID), None)
    if not s or s.get('status') != 'shadow':
        return False
    st = s.get('shadow_start')
    return not st or str(_ts(asof).date()) >= st


def panic_missing(asof, reason, **kw):
    """결손·실패 표시 — state null(안 켜짐 false와 다름) + reason."""
    return {'date': str(_ts(asof).date()), 'state': None, 'reason': reason, **kw}


def panic_shadow_day(closes, vix, asof, reg=None, min_n=PANIC_MIN_N):
    """운영 매일 기록용. 기록 대상이 아니면(그림자 아님·shadow_start 전) None.
    아니면 (켜진 티커 목록 또는 None, 시장 상태 dict). 결손이면 목록 None, state None + reason:
      vix_missing(VIX 없음) · vix_stale(VIX에 기준일 값 없음) · no_closes · date_mismatch(종가 마지막 날 ≠ 기준일) ·
      breadth_missing(시장 폭·10일 최저 계산 불가) · breadth_thin(분모 종목 < min_n) · vix10_missing."""
    if not panic_active(asof, reg):
        return None
    a = _ts(asof)
    if not closes:
        return None, panic_missing(a, 'no_closes')
    if vix is None or not len(vix.dropna()):
        return None, panic_missing(a, 'vix_missing')
    v = vix.dropna()
    v = v[v.index <= a]
    if not len(v) or v.index[-1] != a:
        return None, panic_missing(a, 'vix_stale', vix_last=str(v.index[-1].date()) if len(v) else None)
    on, mk = panic_rebound_loser_day(closes, v, a)
    if mk.get('err'):
        return None, panic_missing(a, 'no_closes')
    if mk['date'] != str(a.date()):
        return None, panic_missing(a, 'date_mismatch', calc_date=mk['date'])
    if mk['br50'] is None or mk['br50_min10'] is None:
        return None, panic_missing(a, 'breadth_missing', n=mk['n'])
    if mk['n'] < min_n:
        return None, panic_missing(a, 'breadth_thin', n=mk['n'])
    if mk['vix10max'] is None:
        return None, panic_missing(a, 'vix10_missing')
    return on, mk


def _atomic_json(path, obj):
    tmp = f'{path}.tmp{os.getpid()}'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def log_day(asof, rows, root=ROOT, extra=None, mkt=None):
    """rows: {티커: xsig dict}. 켜진 것만 data/xsig/log/<기준일>.json 에(그림자 포함) — 실시간 채점용(xsig_track.py).
    extra: {신호 id: [티커] 또는 None} — 시장 문맥 그림자(panic_rebound_loser 등)를 'on'에 같이. mkt: {신호 id: 그날 시장 상태} → 'mkt' 칸.
    시장 문맥 그림자: mkt의 date ≠ asof면 실패로 본다. 실패·결손(state null)인데 같은 기준일 파일에 정상 기록(state true/false)이
    이미 있으면 그 기록(on·mkt)을 그대로 둔다. 이번에 안 넘어온 시장 문맥 신호의 기존 기록도 그대로 둔다. 쓰기는 임시 파일 → os.replace."""
    asof = str(asof)
    d = os.path.join(root, 'data', 'xsig', 'log')
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f'{asof}.json')
    prev = {}
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding='utf-8'))
        except Exception:
            prev = {}
    pon, pmk = prev.get('on') or {}, prev.get('mkt') or {}
    day = {}
    for t, xs in rows.items():
        for k, v in (xs or {}).items():
            if v.get('on'):
                day.setdefault(k, []).append(t)
    outm = {}
    for k, mk in (mkt or {}).items():
        mk = dict(mk or {})
        if mk.get('state') is not None and mk.get('date') != asof:
            mk = panic_missing(asof, 'date_mismatch', calc_date=mk.get('date'))
        if mk.get('state') is not None:
            outm[k] = mk
            if (extra or {}).get(k):
                day[k] = list(extra[k])
            continue
        old = pmk.get(k)
        if old and old.get('state') is not None and old.get('date') == asof:   # 실패 재실행이 정상 기록을 지우지 않게
            outm[k] = old
            if pon.get(k):
                day[k] = pon[k]
            print('시장 문맥 그림자 결손 — 같은 기준일 기존 정상 기록 보존', k, mk.get('reason'))
        else:
            outm[k] = mk
    for k, old in pmk.items():   # 이번에 안 넘어온 시장 문맥 신호 기록은 그대로
        if k not in outm:
            outm[k] = old
            if pon.get(k):
                day[k] = pon[k]
    for k, ts in (extra or {}).items():   # mkt 없이 넘어온 extra(예전 호출 꼴)
        if k not in outm and ts:
            day[k] = list(ts)
    out = {'asof': asof, 'on': day, 'n': len(rows)}
    if outm:
        out['mkt'] = outm
    _atomic_json(path, out)
