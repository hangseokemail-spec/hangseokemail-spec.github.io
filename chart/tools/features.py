"""다각도 특징값: 종목·날짜마다 여러 각도(추세·모멘텀·되돌림·거래량·변동성·상대강도·시장·패턴)의 차트 수치를 계산한다.
모든 값은 그날 종가까지의 정보만 쓴다(미래 정보 없음). 목표값(앞으로 20거래일 결과)은 학습·채점용으로 따로 붙인다.

사용(모듈): build(px_dir, dates="sample"|"last:N"|list) → DataFrame(행 = 종목·날짜)
"""
import os, json, warnings, numpy as np, pandas as pd, talib
from decimal import Decimal
import pandas_ta_classic as pta  # pandas-ta-classic: 슈퍼트렌드
warnings.filterwarnings("ignore")
from signals import load_csv, detect, recent
import minervini as MV   # 미너비니 SEPA·시장 꼭지/바닥(2026-11-26 선생님 지시)

HERE = os.path.dirname(os.path.abspath(__file__))


def _supertrend_loop_py(c_arr, ub_arr, lb_arr, m):
    """pandas-ta-classic 0.9.0 슈퍼트렌드 반복과 같은 계산(한 줄씩 대응). 다른 점은 넘파이 칸 대신 파이썬 실수를 쓰는 것뿐.
    서버엔 numba가 없어 패키지 반복이 순수 파이썬으로 돌아 종목당 0.4~1.4초가 걸렸다(12/23 진단 core/ops/chart_st_diag.txt)."""
    nan = float("nan")
    c, ub, lb = c_arr.tolist(), ub_arr.tolist(), lb_arr.tolist()
    dir_, trend, long, short = [nan] * m, [nan] * m, [nan] * m, [nan] * m
    fu = fl = nan
    for i in range(1, m):
        if fu != fu or fl != fl:
            nu, nl, d = ub[i], lb[i], 1.0
        else:
            nu = ub[i] if ub[i] < fu or c[i - 1] > fu else fu
            nl = lb[i] if lb[i] > fl or c[i - 1] < fl else fl
            d = 1.0 if c[i] > fu else -1.0 if c[i] < fl else dir_[i - 1]
        fu, fl = nu, nl
        if fu != fu or fl != fl: continue
        dir_[i] = d
        if d > 0: trend[i] = long[i] = fl
        else: trend[i] = short[i] = fu
    return tuple(np.array(x, dtype=float) for x in (dir_, trend, long, short))


def _fast_supertrend():
    """numba가 없고 패키지가 위에서 옮긴 판(0.9.0)일 때만 반복을 바꿔 끼운다. 판이 바뀌면 패키지 것을 그대로 쓴다(느려도 값이 먼저)."""
    import importlib, importlib.util
    try: mod = importlib.import_module("pandas_ta_classic.overlap.supertrend")   # 패키지가 늦게 불러오므로 먼저 부른다
    except ImportError: return
    if importlib.util.find_spec("numba") is None and getattr(pta, "__version__", "") == "0.9.0" and hasattr(mod, "_supertrend_loop"):
        mod._supertrend_loop = _supertrend_loop_py


_fast_supertrend()

# 특징 이름 → (각도, 화면 이름)
FEATURES = {
    "d200": ("추세", "200일선 괴리"), "d50": ("추세", "50일선 괴리"), "slope200": ("추세", "200일선 기울기"),
    "slope50": ("추세", "50일선 기울기"), "align": ("추세", "이평선 정배열 정도"), "adx": ("추세", "추세 강도(ADX)"),
    "r2_126": ("추세", "6개월 추세의 곧음"),
    "r12_1": ("모멘텀", "12개월 수익률(최근 1개월 제외)"), "r6_1": ("모멘텀", "6개월 수익률(최근 1개월 제외)"),
    "r3": ("모멘텀", "3개월 수익률"), "near52": ("모멘텀", "52주 고점 근접도"), "up52lo": ("모멘텀", "52주 저점 대비 상승률"),
    "rk_r12_1": ("모멘텀", "12개월 수익률 순위"),
    "r5": ("되돌림", "1주 수익률"), "r21": ("되돌림", "1개월 수익률"), "ma20_atr": ("되돌림", "20일선과의 거리(ATR 배수)"),
    "rk_r21": ("되돌림", "1개월 수익률 순위"),
    "rsi14": ("보조지표", "RSI(14)"), "stochrsi": ("보조지표", "스토캐스틱 RSI"), "stoch": ("보조지표", "스토캐스틱(14)"),
    "macd_h": ("보조지표", "MACD 히스토그램"), "macd_n": ("보조지표", "MACD 선 위치"), "macd_slope": ("보조지표", "MACD 히스토그램 1주 변화"),
    "z20": ("보조지표", "볼린저 밴드 위치"), "bbw_rk": ("보조지표", "볼린저 밴드 폭(수축·확장)"), "keltner": ("보조지표", "켈트너 채널 위치"),
    "donch": ("보조지표", "돈치안 채널 위치(20일)"), "cci": ("보조지표", "CCI(20)"), "willr": ("보조지표", "윌리엄스 %R"),
    "mfi": ("보조지표", "MFI(자금 흐름 지수)"), "cmf": ("보조지표", "CMF(차이킨 자금 흐름)"), "roc10": ("보조지표", "ROC(10일 변화율)"),
    "trix": ("보조지표", "TRIX"), "ultosc": ("보조지표", "얼티밋 오실레이터"), "aroon": ("보조지표", "아룬 오실레이터"),
    "dmi": ("보조지표", "DMI(+DI − −DI)"), "psar": ("보조지표", "파라볼릭 SAR 위치"), "ichi_cloud": ("보조지표", "일목균형표 구름 위치"),
    "ichi_tk": ("보조지표", "일목 전환선−기준선"), "supertrend": ("보조지표", "슈퍼트렌드 위치"),
    "sqz_on": ("보조지표", "TTM 스퀴즈(에너지 응축)"), "sqz_mom": ("보조지표", "스퀴즈 모멘텀"),
    "vortex": ("보조지표", "볼텍스(VI+ − VI−)"), "kst": ("보조지표", "KST − 신호선"),
    "tt_score": ("추세", "미너비니 추세 템플릿 충족 수"), "wk_align": ("추세", "주봉 이평선 정배열(10·30·40주)"), "wk_rsi": ("보조지표", "주봉 RSI"),
    "relvol5": ("거래량", "최근 1주 거래량(50일 평균 대비)"), "updown20": ("거래량", "오른 날/내린 날 거래량 비"),
    "obv20": ("거래량", "OBV 1개월 변화"), "ldv20": ("거래량", "종목 규모(거래대금)"),
    "vol20": ("변동성", "20일 변동성"), "vol60": ("변동성", "60일 변동성"), "volratio": ("변동성", "변동성 확대 비율"),
    "atr_pct": ("변동성", "하루 평균 변동폭(%)"), "max1m": ("변동성", "1개월 최대 하루 상승"), "beta": ("변동성", "시장 민감도(베타)"),
    "rs1": ("상대강도", "시장 대비 1개월"), "rs3": ("상대강도", "시장 대비 3개월"), "rs6": ("상대강도", "시장 대비 6개월"),
    "rs_sec3": ("상대강도", "섹터 대비 3개월"), "sec_r6": ("상대강도", "섹터 6개월 수익률"), "sec_d200": ("상대강도", "섹터 200일선 괴리"),
    "rk_rs3": ("상대강도", "시장 대비 3개월 순위"),
    "spy_r12": ("시장", "시장 12개월 수익률"), "spy_r1": ("시장", "시장 1개월 수익률"), "spy_d200": ("시장", "시장 200일선 괴리"),
    "br200": ("시장", "시장 폭(200일선 위 비율)"), "br50": ("시장", "시장 폭(50일선 위 비율)"), "br200_chg": ("시장", "시장 폭 1개월 변화"),
    "vix": ("시장", "VIX"), "vix_chg5": ("시장", "VIX 1주 변화"), "vix_rel": ("시장", "VIX/50일 평균"),
    "credit20": ("시장", "신용 위험 선호(HYG/IEF 1개월)"), "dist25": ("시장", "분산일 수(최근 25거래일)"),
    "ftd_age": ("시장", "팔로스루 데이 경과일"), "defensive63": ("시장", "방어주 대 공격주(3개월)"), "ew63": ("시장", "동일가중 대 시총가중(3개월)"), "small63": ("시장", "소형주 대 대형주(3개월)"),
    "c_bull5": ("패턴", "최근 1주 상승 캔들 수"), "c_bear5": ("패턴", "최근 1주 하락 캔들 수"),
    "i_bull5": ("패턴", "최근 1주 상승 지표 신호 수"), "i_bear5": ("패턴", "최근 1주 하락 지표 신호 수"),
    "p_bull20": ("패턴", "최근 1개월 상승 차트 패턴"), "p_bear20": ("패턴", "최근 1개월 하락 차트 패턴"),
    "gap21": ("패턴", "최근 1개월 큰 갭 방향·크기"),
    # 미너비니 SEPA(2026-11-26) — 하나의 스타일·각도로 넣고 모델이 비중을 배운다(표본 밖 검증으로 채택)
    "rs_rating": ("미너비니", "RS 등급(1~99, IBD식)"), "tt8": ("미너비니", "트렌드 템플릿 8개 충족 수(RS 포함)"),
    "stage": ("미너비니", "스테이지(1 바닥·2 상승·3 천정·4 하락)"), "vcp_cnt": ("미너비니", "변동성 수축(VCP) 횟수"),
    "vcp_last": ("미너비니", "최근 2주 변동 폭(수축 정도)"), "vol_dry": ("미너비니", "거래량 감소(10일/50일)"),
    "piv_dist": ("미너비니", "피벗(8주 고가)과의 거리"), "bo5": ("미너비니", "최근 1주 거래량 동반 돌파"),
    "climax": ("미너비니", "소진형 급등"), "sell50v": ("미너비니", "최근 1주 큰 거래량 50일선 이탈"), "sepa": ("미너비니", "SEPA 종합 점수"),
    "top_score": ("시장", "시장 꼭지 점수(0~100)"), "bot_score": ("시장", "시장 바닥 점수(0~100)"),
    "lead50": ("시장", "주도주(RS 90+) 50일선 아래 비율"), "expo": ("시장", "제안 주식 노출(%)"),
}
try:   # 미너비니 특징을 모델에 쓸지(월간 sepa_test.py --apply가 정함)
    USE_SEPA = bool(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "db", "sepa_policy.json"))).get("use_in_model", True))
except Exception:
    USE_SEPA = True
FEATURES_BASE = [k for k in FEATURES if FEATURES[k][0] != "미너비니" and k not in ("top_score", "bot_score", "lead50", "expo")]   # 2026-11-24 모델 특징(비교 기준)
ANGLES = ["추세", "모멘텀", "되돌림", "보조지표", "거래량", "변동성", "상대강도", "시장", "패턴", "미너비니"]
TARGETS = ["ex5", "ex20", "ex60", "up20", "bottom20", "top20"]


def load_px(px_dir, t, raw=False):
    p = os.path.join(px_dir, t.replace("^", "") + ".csv")
    return load_csv(p, raw) if os.path.exists(p) else None


def line_scale(raw, date, rec):
    """그날 적어 둔 가격선(손절·매수·매도)을 지금 원시 봉의 분할 기준으로 옮기는 배수 = 지금 원시 종가 ÷ 기록 종가.
    2% 안이면 분할이 없던 것(반올림·늦은 정정)이라 1. 기준일 봉이나 기록 종가가 없으면 None(판정 보류). 배당은 선을 옮기지 않는다(12/22 다4)."""
    d = pd.Timestamp(date)
    if raw is None or d not in raw.index: return None
    try: c, r = float(raw.close.loc[d]), float(rec)
    except (TypeError, ValueError): return None
    if not (c > 0 and r > 0 and c != float("inf") and r != float("inf")): return None   # 유한한 양수끼리만(NaN은 비교에서 거짓)
    C, R = Decimal(repr(c)), Decimal(repr(r))   # 경계는 적힌 가격의 십진값으로 — 102/100 − 1 = 0.020000000000000018이라 딱 2%가 분할로 읽히던 것
    return 1.0 if 98 * R <= 100 * C <= 102 * R else c / r


def distribution_days(d):
    """IBD식 분산일: 지수가 0.2% 넘게 내리고 거래량이 전날보다 많은 날. 25거래일 지나거나 그날 종가보다 5% 오르면 지움."""
    c, v = d.close.values, d.volume.values.astype(float)
    n = len(c); out = np.zeros(n); live = []
    for i in range(1, n):
        if c[i] / c[i - 1] - 1 <= -0.002 and v[i] > v[i - 1]:
            live.append(i)
        live = [j for j in live if i - j < 25 and c[i] < c[j] * 1.05]
        out[i] = len(live)
    return pd.Series(out, index=d.index)


def ftd_age(d, need=4, gain=0.0125):
    """오닐식 팔로스루 데이(바닥 확인) 뒤 지난 거래일 수(60 상한). 5% 넘는 조정 뒤 반등 4일째 이후 1.25%↑ + 거래량 증가."""
    c, v, l = d.close.values, d.volume.values.astype(float), d.low.values
    n = len(c); out = np.full(n, 60.0); last = None; low_i = None
    for i in range(1, n):
        hi63 = c[max(0, i - 63):i + 1].max()
        if c[i] < hi63 * 0.95:
            if low_i is None or l[i] < l[low_i]: low_i = i
        if low_i is not None and i - low_i >= need and c[i] / c[i - 1] - 1 >= gain and v[i] > v[i - 1] and l[low_i] == l[low_i:i + 1].min():
            last = i; low_i = None
        if last is not None: out[i] = min(60, i - last)
        if c[i] >= hi63: low_i = None
    return pd.Series(out, index=d.index)


def market_frame(px_dir, tickers):
    spy = load_px(px_dir, "SPY")
    idx = spy.index
    m = pd.DataFrame(index=idx)
    c = spy.close
    m["spy"] = c
    m["spy_r12"] = c / c.shift(252) - 1
    m["spy_r1"] = c / c.shift(21) - 1
    m["spy_d200"] = c / c.rolling(200).mean() - 1
    m["spy_r5f"] = c.shift(-5) / c - 1
    m["spy_r20f"] = c.shift(-20) / c - 1
    m["spy_r60f"] = c.shift(-60) / c - 1
    for k, s in (("spy_r21", 21), ("spy_r63", 63), ("spy_r126", 126)):
        m[k] = c / c.shift(s) - 1
    m["spy_ret"] = c.pct_change()
    vix = load_px(px_dir, "^VIX")
    if vix is not None:
        v = vix.close.reindex(idx).ffill()
        m["vix"] = v; m["vix_chg5"] = v / v.shift(5) - 1; m["vix_rel"] = v / v.rolling(50).mean()
    def ratio(a, b, n):
        A, B = load_px(px_dir, a), load_px(px_dir, b)
        if A is None or B is None: return np.nan
        r = (A.close / B.close).reindex(idx).ffill()
        return r / r.shift(n) - 1
    m["credit20"] = ratio("HYG", "IEF", 20)
    m["dist25"] = distribution_days(spy)
    q = load_px(px_dir, "QQQ")
    if q is not None:
        m["dist25"] = np.maximum(m["dist25"], distribution_days(q).reindex(idx).fillna(0))
    m["ftd_age"] = ftd_age(spy)
    dfn = [load_px(px_dir, e) for e in ("XLU", "XLP", "XLK", "XLY")]
    if all(x is not None for x in dfn):
        dv = ((dfn[0].close / dfn[0].close.shift(63) + dfn[1].close / dfn[1].close.shift(63)) / 2
              - (dfn[2].close / dfn[2].close.shift(63) + dfn[3].close / dfn[3].close.shift(63)) / 2)
        m["defensive63"] = dv.reindex(idx).ffill()
    m["ew63"] = ratio("RSP", "SPY", 63)
    m["small63"] = ratio("IWM", "SPY", 63)
    # 시장 폭: S&P 500 종목 중 200일선·50일선 위 비율
    a200, a50, cnt, nh, nl = 0, 0, 0, 0, 0
    for t in tickers:
        d = load_px(px_dir, t)
        if d is None or len(d) < 60: continue
        cl = d.close.reindex(idx)
        ok = cl.notna()
        a200 = a200 + ((cl > cl.rolling(200, min_periods=200).mean()) & ok).astype(float)
        a50 = a50 + ((cl > cl.rolling(50, min_periods=50).mean()) & ok).astype(float)
        cnt = cnt + (cl.rolling(200, min_periods=200).mean().notna()).astype(float)
        nh = nh + ((cl >= cl.rolling(252, min_periods=200).max()) & ok).astype(float)
        nl = nl + ((cl <= cl.rolling(252, min_periods=200).min()) & ok).astype(float)
    m["br200"] = a200 / cnt.replace(0, np.nan)
    m["br50"] = a50 / cnt.replace(0, np.nan)
    m["nh"], m["nl"] = nh, nl
    m["br200_chg"] = m.br200 - m.br200.shift(21)
    MV.market_series(m, spy, q, {e: load_px(px_dir, e) for e in ("XLU", "XLP", "XLV", "XLK", "XLY", "QQQ")})
    secs = {}
    for e in ["XLK", "XLF", "XLV", "XLY", "XLP", "XLE", "XLI", "XLB", "XLU", "XLRE", "XLC"]:
        d = load_px(px_dir, e)
        if d is None: continue
        s = d.close.reindex(idx).ffill()
        secs[e] = pd.DataFrame({"sec_r6": s / s.shift(126) - 1, "sec_d200": s / s.rolling(200).mean() - 1, "sec_r63": s / s.shift(63) - 1}, index=idx)
    return m, secs


LOOKBACK = 330   # 창이 정해진 특징이 돌아보는 가장 긴 길이(252거래일 + 여유) — tests/engine_same.py가 전체 계산과 견준다
PANEL = 100      # 한 번에 묶어 셈하는 종목 수(메모리)


def weekly_close(c):
    """c.resample("W-FRI").last().dropna()과 같은 값 — 20년치 금요일 달력을 종목마다 새로 만들지 않는다(12/24)."""
    c = c.dropna(); d = c.index.values.astype("datetime64[D]").astype(np.int64)
    fri = d + (1 - d) % 7   # 1970-01-01(0)은 목요일 → 금요일은 7로 나눈 나머지 1
    end = np.flatnonzero(np.r_[fri[1:] != fri[:-1], True]) if len(d) else np.array([], dtype=int)
    return pd.Series(c.values[end], index=pd.DatetimeIndex(fri[end].astype("datetime64[D]")).as_unit(c.index.unit))


def long_part(df, m, last=None):
    """한 종목에서 처음부터 이어지는 지표(지수평균·RSI·ATR·MACD·SAR·슈퍼트렌드·주봉)와 신호 간격 — 늘 전체 이력으로 셈한다.
    last=N이면 창이 정해진 특징에 필요한 마지막 N + LOOKBACK봉만 남겨 돌려준다. → {"px": 봉, "w": {이름: 배열}}"""
    df = df[~df.index.duplicated()].reindex(m.index.intersection(df.index))
    c, h, l, v = df.close, df.high, df.low, df.volume
    C, H, L, V = c.values, h.values, l.values, v.values.astype(float)
    macd, _, mh = talib.MACD(C, 12, 26, 9)
    W = {"atr": talib.ATR(H, L, C, 14), "adx": talib.ADX(H, L, C, 14), "rsi14": talib.RSI(C, 14),
         "stoch": talib.STOCH(H, L, C, 14, 3, 0, 3, 0)[0], "stochrsi": talib.STOCHRSI(C, 14, 3, 3, 0)[0], "macd": macd, "mh": mh,
         "ema20": c.ewm(span=20, adjust=False).mean().values, "cci": talib.CCI(H, L, C, 20), "willr": talib.WILLR(H, L, C, 14),
         "mfi": talib.MFI(H, L, C, V, 14), "roc10": talib.ROC(C, 10), "trix": talib.TRIX(C, 15), "ultosc": talib.ULTOSC(H, L, C, 7, 14, 28),
         "aroon": talib.AROONOSC(H, L, 25), "dmi": talib.PLUS_DI(H, L, C, 14) - talib.MINUS_DI(H, L, C, 14), "sar": talib.SAR(H, L, 0.02, 0.2),
         "bar": np.arange(len(c), dtype=float)}
    try: W["st"] = pta.supertrend(h, l, c, 10, 3.0).iloc[:, 0].values
    except Exception: W["st"] = np.full(len(c), np.nan)
    wk = weekly_close(c)
    w10, w30, w40 = wk.rolling(10).mean(), wk.rolling(30).mean(), wk.rolling(40).mean()
    wal = ((wk > w10).astype(float) + (w10 > w30).astype(float) + (w30 > w40).astype(float)).where(w40.notna())
    wrsi = pd.Series(talib.RSI(wk.values, 14), index=wk.index)
    # 주봉 값은 그 주가 끝난 다음 날부터 쓴다(미래 정보 방지)
    W["wk_align"] = wal.shift(1).reindex(df.index, method="ffill").values
    W["wk_rsi"] = wrsi.shift(1).reindex(df.index, method="ffill").values
    n = len(df)
    for k in ("cb", "cs", "ib", "is", "pb", "ps"): W[k] = np.zeros(n)
    for i, nm, d, kind in (detect(df) if last is None else recent(df, last + 20)):   # 가장 긴 신호 창이 20봉
        W[{"캔들": "c", "지표": "i", "차트 패턴": "p"}[kind] + ("b" if d > 0 else "s")][i] += 1
    cut = 0 if last is None else max(0, n - last - LOOKBACK)
    return {"px": df.iloc[cut:], "w": {k: x[cut:].copy() for k, x in W.items()} if cut else W}


def window_part(P, m, secs):
    """창이 정해진 특징과 목표값. P: [(열 이름, 섹터 ETF, long_part 결과)] — 날짜가 모두 같은 종목끼리 묶어 표(날짜 × 종목) 하나로 셈한다.
    한 종목씩 셈하면 값은 같은데 판다스를 부르는 비용이 종목마다 100번씩 되풀이된다. → {특징: 표}"""
    idx, cols = P[0][2]["px"].index, [t for t, _, _ in P]
    tab = lambda get: pd.DataFrame(np.column_stack([get(x) for _, _, x in P]), index=idx, columns=cols)
    c, h, l, o, v = (tab(lambda x, k=k: x["px"][k].values) for k in ("close", "high", "low", "open", "volume"))
    W = {k: tab(lambda x, k=k: x["w"][k]) for k in P[0][2]["w"]}
    M = m.reindex(idx)
    minus = lambda a, k: a.sub(M[k], axis=0)
    same = lambda k: pd.DataFrame(np.repeat(M[k].values[:, None], len(cols), axis=1) if k in M else np.nan, index=idx, columns=cols)
    f = {}
    ma20, ma50, ma200 = c.rolling(20).mean(), c.rolling(50).mean(), c.rolling(200).mean()
    atr = W["atr"]
    ret = c / c.shift(1) - 1
    f["d200"] = c / ma200 - 1
    f["d50"] = c / ma50 - 1
    f["slope200"] = ma200 / ma200.shift(20) - 1
    f["slope50"] = ma50 / ma50.shift(10) - 1
    f["align"] = ((c > ma20).astype(float) + (ma20 > ma50).astype(float) + (ma50 > ma200).astype(float)).where(ma200.notna())
    f["adx"] = W["adx"]
    rr = np.log(c).rolling(126).corr(W["bar"], pairwise=False)
    f["r2_126"] = np.sign(rr) * rr ** 2
    f["r12_1"] = c.shift(21) / c.shift(252) - 1
    f["r6_1"] = c.shift(21) / c.shift(126) - 1
    f["r3"] = c / c.shift(63) - 1
    f["near52"] = c / h.rolling(252, min_periods=120).max()
    f["up52lo"] = c / l.rolling(252, min_periods=120).min() - 1
    f["r5"] = c / c.shift(5) - 1
    f["r21"] = c / c.shift(21) - 1
    f["rsi14"] = W["rsi14"]
    sd20 = c.rolling(20).std()
    f["z20"] = (c - ma20) / sd20
    f["ma20_atr"] = (c - ma20) / atr
    f["stoch"] = W["stoch"]
    f["stochrsi"] = W["stochrsi"]
    f["macd_h"] = W["mh"] / atr
    f["macd_n"] = W["macd"] / atr
    f["macd_slope"] = f["macd_h"] - f["macd_h"].shift(5)
    bbw = 4 * sd20 / ma20
    f["bbw_rk"] = bbw.rolling(120, min_periods=60).rank(pct=True)
    f["keltner"] = (c - W["ema20"]) / (2 * atr)
    hh20, ll20 = h.rolling(20).max(), l.rolling(20).min()
    f["donch"] = (c - ll20) / (hh20 - ll20).replace(0, np.nan)
    f["cci"] = W["cci"]
    f["willr"] = W["willr"]
    f["mfi"] = W["mfi"]
    mfm = ((c - l) - (h - c)) / (h - l).replace(0, np.nan)
    vs20 = v.rolling(20).sum().replace(0, np.nan)
    f["cmf"] = (mfm * v).rolling(20).sum() / vs20
    for k in ("roc10", "trix", "ultosc", "aroon", "dmi"): f[k] = W[k]
    f["psar"] = (c - W["sar"]) / atr
    tenkan = (h.rolling(9).max() + l.rolling(9).min()) / 2
    kijun = (h.rolling(26).max() + l.rolling(26).min()) / 2
    span_a = ((tenkan + kijun) / 2).shift(26)
    span_b = ((h.rolling(52).max() + l.rolling(52).min()) / 2).shift(26)
    top, bot = np.maximum(span_a, span_b), np.minimum(span_a, span_b)
    f["ichi_cloud"] = pd.DataFrame(np.where(c > top, (c - top) / atr, np.where(c < bot, (c - bot) / atr, 0.0)), index=idx, columns=cols).where(span_b.notna())
    f["ichi_tk"] = (tenkan - kijun) / atr
    f["supertrend"] = (c - W["st"]) / atr
    # TTM 스퀴즈(pandas-ta-classic squeeze 기본값): 볼린저(20·2, 모표준편차)가 켈트너(20일 평균 ± 1.5 × 평균 실제 변동폭) 안이면 응축
    pc = c.shift(1)
    tr = np.maximum(np.maximum(h - l, (h - pc).abs()), (pc - l).abs())
    bb, kc = 2.0 * c.rolling(20).std(ddof=0), 1.5 * tr.rolling(20).mean()
    f["sqz_on"] = ((ma20 - bb > ma20 - kc) & (ma20 + bb < ma20 + kc)).astype(float).where(kc.notna() & bb.notna())
    f["sqz_mom"] = c.diff(12).rolling(6).mean() / atr
    # 볼텍스(14)·KST — ta 라이브러리 식 그대로. 앞 값이 없는 첫 봉들은 라이브러리처럼 평균 종가로 채운다
    def back(k):
        x = c.shift(k); x.iloc[:k] = np.broadcast_to(c.mean().values, x.iloc[:k].shape); return x
    p1 = back(1)
    trn = np.maximum(np.maximum(h - l, (h - p1).abs()), (l - p1).abs()).rolling(14).sum()
    f["vortex"] = (h - l.shift(1)).abs().rolling(14).sum() / trn - (l - h.shift(1)).abs().rolling(14).sum() / trn
    rc = [((c - back(k)) / back(k)).rolling(w).mean() for k, w in ((10, 10), (15, 10), (20, 10), (30, 15))]
    kst = 100 * (rc[0] + 2 * rc[1] + 3 * rc[2] + 4 * rc[3])
    f["kst"] = (kst - kst.rolling(9, min_periods=0).mean()) / 100
    ma150 = c.rolling(150).mean()
    tt = ((c > ma150) & (c > ma200)).astype(float) + (ma150 > ma200).astype(float) + (ma200 > ma200.shift(21)).astype(float) \
        + ((ma50 > ma150) & (ma50 > ma200)).astype(float) + (c > ma50).astype(float) \
        + (f["up52lo"] >= 0.30).astype(float) + (f["near52"] >= 0.75).astype(float)
    f["tt_score"] = tt.where(ma200.notna())
    f["wk_align"], f["wk_rsi"] = W["wk_align"], W["wk_rsi"]
    f["relvol5"] = v.rolling(5).mean() / v.rolling(50).mean().replace(0, np.nan)
    up = (ret > 0).astype(float); dn = (ret < 0).astype(float)
    f["updown20"] = np.log((v * up).rolling(20).sum() + 1) - np.log((v * dn).rolling(20).sum() + 1)
    obv = (np.sign(ret.fillna(0)) * v).cumsum()
    f["obv20"] = (obv - obv.shift(20)) / vs20
    f["ldv20"] = np.log((c * v).rolling(20).mean() + 1)
    f["vol20"] = ret.rolling(20).std() * np.sqrt(252)
    f["vol60"] = ret.rolling(60).std() * np.sqrt(252)
    f["volratio"] = f["vol20"] / f["vol60"]
    f["atr_pct"] = atr / c
    f["max1m"] = ret.rolling(21).max()
    mr = M.spy_ret
    f["beta"] = ret.rolling(126, min_periods=60).cov(mr, pairwise=False).div(mr.rolling(126, min_periods=60).var(), axis=0)
    f["rs1"] = minus(f["r21"], "spy_r21")
    f["rs3"] = minus(f["r3"], "spy_r63")
    f["rs6"] = minus(c / c.shift(126) - 1, "spy_r126")
    none = np.full(len(idx), np.nan)
    S = {e: secs[e].reindex(idx) for e in {e for _, e, _ in P} if e in secs}
    sec = lambda k: pd.DataFrame(np.column_stack([S[e][k].values if e in S else none for _, e, _ in P]), index=idx, columns=cols)
    f["rs_sec3"] = f["r3"] - sec("sec_r63"); f["sec_r6"] = sec("sec_r6"); f["sec_d200"] = sec("sec_d200")
    for k in ("spy_r12", "spy_r1", "spy_d200", "br200", "br50", "br200_chg", "vix", "vix_chg5", "vix_rel", "credit20", "ew63", "small63", "dist25", "ftd_age", "defensive63"):
        f[k] = same(k)
    # 패턴 신호 수
    for k, a, w in (("c_bull5", "cb", 5), ("c_bear5", "cs", 5), ("i_bull5", "ib", 5), ("i_bear5", "is", 5), ("p_bull20", "pb", 20), ("p_bear20", "ps", 20)):
        f[k] = W[a].rolling(w, min_periods=1).sum()
    gap = (o / pc - 1).where(lambda x: x.abs() >= 0.04, 0.0).values
    win = np.lib.stride_tricks.sliding_window_view(np.vstack([np.zeros((20, len(cols))), gap]), 21, axis=0)   # 21봉 가운데 가장 큰 갭(앞쪽 빈 곳은 0)
    f["gap21"] = pd.DataFrame(np.take_along_axis(win, np.abs(win).argmax(axis=2)[:, :, None], axis=2)[:, :, 0], index=idx, columns=cols)
    MV.sepa_series({"close": c, "high": h, "low": l, "volume": v}, f)
    # 목표값(앞으로)
    for k, hzn in (("ex5", 5), ("ex20", 20), ("ex60", 60)):
        f[k] = minus(c.shift(-hzn) / c - 1, f"spy_r{hzn}f")
    f["up20"] = (f["ex20"] > 0).astype(float).where(f["ex20"].notna())
    fmin = l.shift(-1).rolling(20).min().shift(-19)
    fmax = h.shift(-1).rolling(20).max().shift(-19)
    f["bottom20"] = ((c - fmin <= 0.5 * atr) & (fmax - c >= 1.5 * atr)).astype(float).where(fmin.notna())
    f["top20"] = ((fmax - c <= 0.5 * atr) & (c - fmin >= 1.5 * atr)).astype(float).where(fmax.notna())
    f["close"] = c; f["atr"] = atr
    return f


def long_rows(P, m, secs, sel):
    """window_part 결과를 (종목, 날짜) 줄로 편다 — sel 날짜만. 열: t, 특징들. 색인: 날짜. P의 종목 차례 그대로."""
    f = window_part(P, m, secs)
    at = np.flatnonzero(P[0][2]["px"].index.isin(sel)) if sel is not None else np.arange(len(P[0][2]["px"]))
    out = pd.DataFrame({k: x.values[at].T.ravel() for k, x in f.items()}, index=pd.DatetimeIndex(np.tile(P[0][2]["px"].index[at], len(P))))
    out.insert(0, "t", np.repeat([t for t, _, _ in P], len(at)))
    return out


def stock_features(df, m, sec, last=None):
    """종목 하나의 매일 특징값과 목표값(long_part + window_part). last=N: 마지막 N봉의 값만 쓸 때 — 창이 정해진 특징은 최근 봉만 셈한다."""
    return long_rows([("x", "s", long_part(df, m, last))], m, {"s": sec} if sec is not None else {}, None).drop(columns="t")


def build(px_dir, uni, dates="sample", step=5, min_bars=60):
    """uni: [{t, etf, ...}]. dates: 'sample'(step거래일마다) | 'last:N' | 날짜 목록.
    auto:true 종목(db/watch_auto.json — 석스님 보유·추천과 ETF, 12/11)은 학습·순위·RS 분포·주도주 비율 계산에 넣지 않는다:
    표본(학습·검증, dates='sample')에서는 빼고, 그 밖에는 전 종목(auto 아닌) 분포에 견준 백분위로만 순위 특징을 채운다."""
    if dates == "sample":
        uni = [x for x in uni if not x.get("auto")]
    auto = {x["t"] for x in uni if x.get("auto")}
    sp_tickers = [x["t"] for x in uni if x.get("sp500")]
    m, secs = market_frame(px_dir, sp_tickers)
    idx = m.index
    if dates == "sample":
        sel = idx[252::step]
    elif isinstance(dates, str) and dates.startswith("last:"):
        sel = idx[-int(dates.split(":")[1]):]
    else:
        sel = pd.DatetimeIndex(dates)
    last = len(sel) if isinstance(dates, str) and dates.startswith("last:") else None
    rows, groups = {}, {}
    def flush(g):
        """날짜가 같은 종목 묶음 하나. 묶음이 실패하면 한 종목씩 다시 해서 문제 있는 종목만 뺀다."""
        P = [(t, e, w) for t, e, w in g]
        try:
            r = long_rows(P, m, secs, sel)
        except Exception as e:
            if len(P) == 1: print("특징 실패", P[0][0], e); return
            for q in P: flush([q])
            return
        for t, part in r.groupby("t", sort=False): rows[t] = part
    for x in uni:
        df = load_px(px_dir, x["t"])
        if df is None or len(df) < min_bars: continue
        try:
            w = long_part(df, m, last)
        except Exception as e:
            print("특징 실패", x["t"], e); continue
        key = (len(w["px"]), w["px"].index.values.tobytes()) if last is not None else x["t"]
        g = groups.setdefault(key, []); g.append((x["t"], x.get("etf"), w))
        if last is None or len(g) >= PANEL: flush(groups.pop(key))
    for g in groups.values(): flush(g)
    rows = [rows[x["t"]] for x in uni if len(rows.get(x["t"], ()))]   # 줄 차례는 명단 차례 그대로
    d = pd.concat(rows)
    d.index.name = "date"
    d = d.reset_index()
    A = d[d.t.isin(auto)].copy() if auto else None
    if A is not None and len(A):
        d = d[~d.t.isin(auto)].copy()
    for k, base in (("rk_r12_1", "r12_1"), ("rk_r21", "r21"), ("rk_rs3", "rs3")):
        d[k] = d.groupby("date")[base].rank(pct=True)
    MV.cross_section(d, m)   # RS 등급·트렌드 템플릿 8·주도주 비율·시장 꼭지/바닥 점수
    if A is not None and len(A):
        d = pd.concat([d, auto_fill(A, d, m)], ignore_index=True)
    num = [c for c in d.columns if c not in ("t", "date")]
    d[num] = d[num].astype("float32")
    return d, m


def _pct_vs(vals, ref):
    """vals(한 날짜의 auto 종목 값)를 ref(같은 날짜 전 종목 값) 분포에 견준 백분위(0~1]. 값이 없으면 NaN."""
    ref = np.sort(ref[~np.isnan(ref)])
    if not len(ref):
        return np.full(len(vals), np.nan)
    out = (np.searchsorted(ref, vals, side="right")) / len(ref)
    out = np.where(np.isnan(vals), np.nan, np.clip(out, 1.0 / len(ref), 1.0))
    return out


def auto_fill(A, d, m):
    """auto 종목 행에 순위 특징·RS 등급·시장 점수를 채운다 — 분포는 전 종목(d)에서만, auto는 그 분포를 바꾸지 않는다."""
    A = A.copy()
    for k, base in (("rk_r12_1", "r12_1"), ("rk_r21", "r21"), ("rk_rs3", "rs3"), ("rs_rating", "rs_raw")):
        A[k] = np.nan
        for day, idx in A.groupby("date").groups.items():
            ref = d.loc[d.date == day, base].to_numpy(dtype=float)
            A.loc[idx, k] = _pct_vs(A.loc[idx, base].to_numpy(dtype=float), ref)
    A["rs_rating"] = (A["rs_rating"] * 98 + 1).round()
    A["tt8"] = A["tt_score"] + (A["rs_rating"] >= MV.TT_RS_MIN).astype(float)
    for k in ("top_score", "bot_score", "mkt_phase", "expo", "lead50"):
        A[k] = A["date"].map(m[k])
    A["sepa"] = MV.sepa_score(A)
    return A

