"""속도 고침(12/23 chart-daily 시간 초과)이 값을 안 바꿨는지 — 예전 반복을 그대로 옮긴 참조판과 견준다(칼만 점수만 1e-9 안).
사용: python3 chart/tools/tests/speed_same.py [시세 폴더]   (폴더가 없으면 합성 시세만)"""
import glob, importlib, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ST = importlib.import_module("pandas_ta_classic.overlap.supertrend")   # features가 바꿔 끼우기 전에 패키지 원래 반복을 잡아 둔다
LOOP0 = ST._supertrend_loop
import features as F, signals as S, tvpicks as T, xsig as XS


def pivots0(h, l, k):
    ph, pl = [], []
    for i in range(k, len(h) - k):
        if h[i] == h[i - k:i + k + 1].max(): ph.append(i)
        if l[i] == l[i - k:i + k + 1].min(): pl.append(i)
    return ph, pl


def box0(h, l, c, ph, pl, k=5):
    ph, pl = np.array(ph, int), np.array(pl, int); out, last = [], -999
    for t in range(260, len(c)):
        if t - last < S.GAP: continue
        H3, L3 = ph[ph + k <= t][-3:], pl[pl + k <= t][-3:]
        if len(H3) < 3 or len(L3) < 3 or min(H3[0], L3[0]) < t - 120: continue
        hv, lv = h[H3], l[L3]
        fh, fl = (hv.max() - hv.min()) / hv.mean() < 0.02, (lv.max() - lv.min()) / lv.mean() < 0.02
        up, dn = c[t] > hv.max() and c[t - 1] <= hv.max(), c[t] < lv.min() and c[t - 1] >= lv.min()
        nm = ("상승삼각형 돌파" if fh and lv[0] < lv[1] < lv[2] and up else "하락삼각형 이탈" if fl and hv[0] > hv[1] > hv[2] and dn
              else "박스권 상단 돌파" if fh and fl and up else "박스권 하단 이탈" if fh and fl and dn else None)
        if nm: out.append((t, nm)); last = t
    return out


def kalman0(d, smooth=20, look=50, thr=2.05, damp=0.05):
    z = np.log(d["c"].to_numpy()); n = len(z); x = np.array([z[0], 0.0]); P = np.eye(2)
    A = np.array([[1, 1], [0, 1]]); H = np.array([1.0, 0.0]); q = 1.0 / smooth ** 2
    innov, flag, slope, hist = np.zeros(n), np.zeros(n), np.zeros(n), []
    r0 = np.var(np.diff(z[:look + 1])) if n > look + 1 else 1e-4; R = r0
    for i in range(n):
        x = A @ x; P = A @ P @ A.T + q * R * np.array([[0.25, 0.5], [0.5, 1.0]]); e = z[i] - H @ x
        base, cen = (np.var(hist[-look:]), np.mean(hist[-look:])) if len(hist) >= 10 else (r0, 0.0)
        un = abs(e - cen) > thr * np.sqrt(max(base, 1e-12)); Rt = base + (damp * e * e if un else 0.0)
        s = max(float(H @ P @ H + Rt), 1e-12); K = P @ H / s
        x = x + K * e; P = (np.eye(2) - np.outer(K, H)) @ P
        innov[i], flag[i], slope[i] = e, np.sign(e) if un else 0, x[1]; hist.append(e); R = base
    iv = pd.Series(innov)
    return slope > 0, flag > 0, flag < 0, (iv / iv.rolling(look).std()).values


def synth(seed, n, vol):
    r = np.random.default_rng(seed); c = 50 * np.exp(np.cumsum(r.normal(0, vol, n))).round(2 if seed % 2 else 8)
    return pd.DataFrame({"open": c, "high": c * (1 + abs(r.normal(0, vol / 2, n))), "low": c * (1 - abs(r.normal(0, vol / 2, n))),
                         "close": c, "volume": 1e6}, index=pd.bdate_range("2005-01-03", periods=n))


sets = [(f"합성{i}", synth(i, n, v)) for i, (n, v) in enumerate([(60, .02), (61, .02), (300, .01), (3000, .004), (3000, .003), (5500, .02)])]
if len(sys.argv) > 1:
    sets += [(os.path.basename(p), S.load_csv(p)) for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.csv")))[::12]]
bad = nbox = 0
for nm, d in sets:
    h, l, c = d.high.values, d.low.values, d.close.values
    P, P0 = S.pivots(h, l, 5), pivots0(h, l, 5)
    ok = [list(map(int, x)) for x in P] == [list(map(int, x)) for x in P0]
    B = [(t, x) for t, x, _ in S.chart_patterns(d) if "삼각형" in x or "박스" in x]; B0 = box0(h, l, c, *P0)
    nbox += len(B0); ok &= B == B0
    w = pd.Series(h - l).rolling(10).mean().values * 3; mid = (h + l) / 2
    ok &= all(np.array_equal(a, b, equal_nan=True) for a, b in zip(F._supertrend_loop_py(c, mid + w, mid - w, len(c)), LOOP0(c, mid + w, mid - w, len(c))))
    tv = XS.to_tv(d); k, k0 = T.ind_kalman(tv), kalman0(tv)
    ok &= all(np.array_equal(k[x].values.astype(bool), y) for x, y in zip(("state", "event_up", "event_dn"), k0[:3]))
    ok &= np.allclose(k["score"].values, k0[3], rtol=0, atol=1e-9, equal_nan=True)   # 행렬곱 라이브러리(FMA)가 다른 기계는 끝자리만 다를 수 있음
    if not ok: bad += 1; print("다름", nm)
print(f"{'같음' if not bad else '실패'} — {len(sets)}벌, 삼각형·박스 신호 {nbox}개, 다른 것 {bad}")
sys.exit(bool(bad or not nbox))
