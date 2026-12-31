"""패턴·지표 신호 검출 (검증 연구와 같은 정의). 신호일 종가까지의 정보만 사용."""
import hashlib
import numpy as np, pandas as pd, talib

GAP = 10  # 같은 신호가 10거래일 안에 반복되면 첫 번째만

def load_csv(path, raw=False):
    """배당·분할 조정 봉. raw=True면 분할만 반영된 실제 봉(배당 조정 없음) — 주문선 도달을 볼 때."""
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df.ts, unit="s").dt.normalize()
    df = df.drop_duplicates("date").set_index("date").sort_index()
    if raw: return df[["open", "high", "low", "close", "volume"]].astype(float)
    f = df.adjclose / df.close
    for c in ("open", "high", "low"): df[c] = df[c] * f
    df["close"] = df.adjclose
    return df[["open", "high", "low", "close", "volume"]].astype(float)

CANDLES = {  # TA-Lib 함수: 이름
    "CDLENGULFING": "장악형", "CDLHAMMER": "망치형", "CDLINVERTEDHAMMER": "역망치형", "CDLSHOOTINGSTAR": "유성형",
    "CDLHANGINGMAN": "교수형", "CDLMORNINGSTAR": "샛별형", "CDLEVENINGSTAR": "석별형", "CDL3WHITESOLDIERS": "적삼병",
    "CDL3BLACKCROWS": "흑삼병", "CDLHARAMI": "잉태형", "CDLPIERCING": "관통형", "CDLDARKCLOUDCOVER": "먹구름형",
    "CDLMARUBOZU": "장대봉", "CDLDRAGONFLYDOJI": "잠자리도지", "CDLGRAVESTONEDOJI": "비석도지", "CDL3INSIDE": "쓰리인사이드",
    "CDL3OUTSIDE": "쓰리아웃사이드", "CDLKICKING": "킥킹", "CDLBELTHOLD": "벨트홀드", "CDLHIKKAKE": "히카케",
}

def pivots(h, l, k):
    """스윙 고점·저점 위치. 확정일 = 위치 + k."""
    n = len(h)
    if n < 2 * k + 1: return np.array([], dtype=int), np.array([], dtype=int)
    win = np.lib.stride_tricks.sliding_window_view   # 봉마다 max/min을 부르던 것을 한 번에(값 같음, 12/23)
    return (np.flatnonzero(h[k:n - k] == win(h, 2 * k + 1).max(axis=1)) + k,
            np.flatnonzero(l[k:n - k] == win(l, 2 * k + 1).min(axis=1)) + k)

def chart_patterns(df, k=5, since=0):
    """확정된 스윙만 써서 패턴 완성(넥라인 돌파) 시점을 찾는다.
    since: 이 위치보다 앞에서 끝난 이중바닥·헤드앤숄더는 살피지 않는다(완성일이 서로 얽히지 않아 최근 신호는 그대로).
    삼각형·깃발은 앞 신호와의 간격(GAP)이 뒤로 이어지므로 늘 처음부터 본다."""
    h, l, c = df.high.values, df.low.values, df.close.values
    n = len(c)
    ph, pl = pivots(h, l, k)
    out = []  # (index, name, dir)
    # 각 날짜마다 계산하면 느리므로, 스윙 조합별로 돌파일을 찾는다.
    # 이중바닥: 저점 L1, 고점 P, 저점 L2 (|L1-L2|<3%, P가 저점보다 5%↑, 간격 10~120일) → L2 확정 후 60일 안에 종가가 P 위로
    seq = sorted([(i, "H") for i in ph] + [(i, "L") for i in pl])
    piv = [(i, t) for i, t in seq]
    if since:   # 완성일은 아무리 늦어도 마지막 스윙 + k + 59일 → 그보다 앞 스윙으로 끝나는 조합은 since 뒤에 신호를 못 낸다
        far = next((j for j, (i, _) in enumerate(piv) if i + k + 60 > since), len(piv))
        piv = piv[max(0, far - 4):]
    for a in range(len(piv) - 2):
        (i1, t1), (i2, t2), (i3, t3) = piv[a], piv[a + 1], piv[a + 2]
        if not (10 <= i3 - i1 <= 120): continue
        if (t1, t2, t3) == ("L", "H", "L"):
            L1, P, L2 = l[i1], h[i2], l[i3]
            if abs(L1 - L2) / min(L1, L2) < 0.03 and P / max(L1, L2) > 1.05:
                for t in range(i3 + k, min(n, i3 + k + 60)):
                    if c[t] < min(L1, L2) * 0.97: break
                    if c[t] > P: out.append((t, "이중바닥 돌파", 1)); break
        if (t1, t2, t3) == ("H", "L", "H"):
            H1, V, H2 = h[i1], l[i2], h[i3]
            if abs(H1 - H2) / min(H1, H2) < 0.03 and min(H1, H2) / V > 1.05:
                for t in range(i3 + k, min(n, i3 + k + 60)):
                    if c[t] > max(H1, H2) * 1.03: break
                    if c[t] < V: out.append((t, "이중천장 이탈", -1)); break
    # 헤드앤숄더: H L H L H (가운데가 가장 높고 양 어깨 5% 이내) → 넥라인(두 저점 중 낮은 값) 이탈
    for a in range(len(piv) - 4):
        s = piv[a:a + 5]; ty = tuple(x[1] for x in s); idx = [x[0] for x in s]
        if not (15 <= idx[4] - idx[0] <= 150): continue
        if ty == ("H", "L", "H", "L", "H"):
            ls, hd, rs = h[idx[0]], h[idx[2]], h[idx[4]]
            if hd > max(ls, rs) * 1.02 and abs(ls - rs) / min(ls, rs) < 0.05:
                neck = min(l[idx[1]], l[idx[3]])
                for t in range(idx[4] + k, min(n, idx[4] + k + 40)):
                    if c[t] > hd: break
                    if c[t] < neck: out.append((t, "헤드앤숄더 이탈", -1)); break
        if ty == ("L", "H", "L", "H", "L"):
            ls, hd, rs = l[idx[0]], l[idx[2]], l[idx[4]]
            if hd < min(ls, rs) * 0.98 and abs(ls - rs) / min(ls, rs) < 0.05:
                neck = max(h[idx[1]], h[idx[3]])
                for t in range(idx[4] + k, min(n, idx[4] + k + 40)):
                    if c[t] < hd: break
                    if c[t] > neck: out.append((t, "역헤드앤숄더 돌파", 1)); break
    # 삼각형·박스: 최근 고점 3개·저점 3개(모두 확정) 기준
    # 확정된 스윙은 새 스윙이 확정되는 날에만 바뀐다 → 그날만 조건을 다시 계산하고 나머지 날은 종가만 견준다
    # (예전엔 날마다 스윙 배열을 통째로 걸러 chart-daily 계산의 40%를 씀 — 12/23 시간 초과, 값은 같음)
    last = -999
    days = np.arange(n)
    nh = np.searchsorted(ph, days - k, side="right").tolist(); nl = np.searchsorted(pl, days - k, side="right").tolist()
    cl = c.tolist(); seen = None
    for t in range(260, n):
        if t - last < GAP: continue
        a, b = nh[t], nl[t]
        if a < 3 or b < 3: continue
        if (a, b) != seen:
            seen = (a, b)
            H3, L3 = ph[a - 3:a], pl[b - 3:b]
            first = int(min(H3[0], L3[0]))
            hv, lv = h[H3].tolist(), l[L3].tolist()   # 값이 셋뿐이라 numpy보다 그냥 셈이 빠르다(12/24, 값 같음)
            top, bot = max(hv), min(lv)
            flat_h = (top - min(hv)) / ((hv[0] + hv[1] + hv[2]) / 3) < 0.02
            flat_l = (max(lv) - bot) / ((lv[0] + lv[1] + lv[2]) / 3) < 0.02
            rising_l = lv[0] < lv[1] < lv[2]
            falling_h = hv[0] > hv[1] > hv[2]
        if first < t - 120 or not (flat_h or flat_l): continue
        up_, dn_ = cl[t] > top and cl[t - 1] <= top, cl[t] < bot and cl[t - 1] >= bot
        if flat_h and rising_l and up_:
            out.append((t, "상승삼각형 돌파", 1)); last = t
        elif flat_l and falling_h and dn_:
            out.append((t, "하락삼각형 이탈", -1)); last = t
        elif flat_h and flat_l and up_:
            out.append((t, "박스권 상단 돌파", 1)); last = t
        elif flat_h and flat_l and dn_:
            out.append((t, "박스권 하단 이탈", -1)); last = t
    # 상승 깃발: 20일 +15% 이상 깃대 후 5~15일 조정(되돌림 50% 이하) → 깃대 고점 돌파
    r20 = c / np.r_[np.full(20, np.nan), c[:-20]] - 1
    t = 30
    while t < n - 1:
        if r20[t] >= 0.15:
            top = h[t]; base = c[t - 20]; pole = top - base
            for u in range(t + 5, min(n, t + 16)):
                lo = l[t + 1:u + 1].min()
                if lo < top - 0.5 * pole: break
                if c[u] > top:
                    out.append((u, "상승 깃발 돌파", 1)); break
            t += 20
        else:
            t += 1
    return out

def indicator_signals(df):
    c, h, l, o, v = df.close.values, df.high.values, df.low.values, df.open.values, df.volume.values
    s = {}
    ma50, ma200 = talib.SMA(c, 50), talib.SMA(c, 200)
    up = lambda x, y: (x > y) & (np.r_[np.nan, x[:-1]] <= np.r_[np.nan, y[:-1]])
    dn = lambda x, y: (x < y) & (np.r_[np.nan, x[:-1]] >= np.r_[np.nan, y[:-1]])
    s[("골든크로스", 1)] = up(ma50, ma200)
    s[("데드크로스", -1)] = dn(ma50, ma200)
    s[("200일선 상향 돌파", 1)] = up(c, ma200)
    s[("200일선 하향 이탈", -1)] = dn(c, ma200)
    hi252 = pd.Series(h).shift(1).rolling(252).max().values
    lo252 = pd.Series(l).shift(1).rolling(252).min().values
    av50 = pd.Series(v).shift(1).rolling(50).mean().values
    s[("52주 신고가 돌파", 1)] = (c > hi252) & (np.r_[np.nan, c[:-1]] <= np.r_[np.nan, hi252[:-1]])
    s[("52주 신고가+거래량 1.5배", 1)] = s[("52주 신고가 돌파", 1)] & (v > 1.5 * av50)
    s[("52주 신저가 이탈", -1)] = (c < lo252) & (np.r_[np.nan, c[:-1]] >= np.r_[np.nan, lo252[:-1]])
    rsi = talib.RSI(c, 14)
    s[("RSI 30 하향(과매도)", 1)] = dn(rsi, np.full_like(rsi, 30))
    s[("RSI 70 상향(과매수)", -1)] = up(rsi, np.full_like(rsi, 70))
    macd, sig, _ = talib.MACD(c, 12, 26, 9)
    s[("MACD 골든크로스", 1)] = up(macd, sig)
    s[("MACD 데드크로스", -1)] = dn(macd, sig)
    ub, mb, lb = talib.BBANDS(c, 20, 2, 2)
    s[("볼린저 하단 이탈", 1)] = dn(c, lb)
    s[("볼린저 상단 돌파", -1)] = up(c, ub)
    dh = pd.Series(h).shift(1).rolling(20).max().values
    dl = pd.Series(l).shift(1).rolling(20).min().values
    s[("20일 신고가 돌파", 1)] = (c > dh) & (np.r_[np.nan, c[:-1]] <= np.r_[np.nan, dh[:-1]])
    s[("20일 신저가 이탈", -1)] = (c < dl) & (np.r_[np.nan, c[:-1]] >= np.r_[np.nan, dl[:-1]])
    k_, d_ = talib.STOCH(h, l, c, 14, 3, 0, 3, 0)
    s[("스토캐스틱 침체권 골든크로스", 1)] = up(k_, d_) & (k_ < 20)
    ret1 = c / np.r_[np.nan, c[:-1]] - 1
    s[("거래량 2배 동반 상승(+2%)", 1)] = (v > 2 * av50) & (ret1 > 0.02)
    s[("거래량 2배 동반 하락(−2%)", -1)] = (v > 2 * av50) & (ret1 < -0.02)
    gap = o / np.r_[np.nan, c[:-1]] - 1
    s[("갭 상승 3%↑", 1)] = gap > 0.03
    s[("갭 하락 3%↑", -1)] = gap < -0.03
    r5 = c / np.r_[np.full(5, np.nan), c[:-5]] - 1
    s[("5일 −10% 급락(반등 기대)", 1)] = (r5 < -0.10) & (np.r_[np.nan, r5[:-1]] >= -0.10)
    s[("5일 +10% 급등(되돌림 기대)", -1)] = (r5 > 0.10) & (np.r_[np.nan, r5[:-1]] <= 0.10)
    return s

def dedup(idx):
    keep, last = [], -999
    for i in sorted(idx):
        if i - last >= GAP: keep.append(i); last = i
    return keep


def detect(df, since=0):
    """모든 신호 발생 (위치, 이름, 방향, 종류) 목록. since를 주면 그 위치부터의 신호만(전체를 구해 자른 것과 같음)."""
    c, o, h, l = df.close.values, df.open.values, df.high.values, df.low.values
    ev = []
    for fn, nm in CANDLES.items():
        out = getattr(talib, fn)(o, h, l, c)
        if fn == "CDLGRAVESTONEDOJI": out = -np.abs(out)
        for i in dedup(np.where(out > 0)[0]): ev.append((i, nm + "(상승)", 1, "캔들"))
        for i in dedup(np.where(out < 0)[0]): ev.append((i, nm + "(하락)", -1, "캔들"))
    for (nm, d), mask in indicator_signals(df).items():
        for i in dedup(np.where(np.nan_to_num(mask, nan=0).astype(bool))[0]): ev.append((i, nm, d, "지표"))
    for i, nm, d in chart_patterns(df, since=since): ev.append((i, nm, d, "차트 패턴"))
    return [e for e in ev if e[0] >= since] if since else ev


_RECENT = {}   # 시세 지문 → (몇 봉치, 신호) — 한 번 도는 동안 같은 종목을 두 번 살피지 않게


def recent(df, back):
    """마지막 back봉의 신호 = detect(df)에서 위치 >= len(df) - back인 것. 특징 계산(features)과 화면(engine)이 같은 시세로 두 번 부르던 것을 한 번만 셈한다.
    지문은 날짜와 값 전체로 만든다 — 한 봉이라도 다르면 새로 셈한다."""
    n = len(df); h = hashlib.blake2b(digest_size=16)
    for a in (df.index.values, *(df[c].values for c in ("open", "high", "low", "close", "volume"))):
        h.update(np.ascontiguousarray(a).tobytes())
    key = h.digest(); got = _RECENT.get(key)
    if got is None or got[0] < back:
        got = _RECENT[key] = (back, detect(df, max(0, n - back)))
    return [e for e in got[1] if e[0] >= n - back]
