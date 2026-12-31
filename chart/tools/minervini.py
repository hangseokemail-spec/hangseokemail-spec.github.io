"""미너비니 SEPA(종목) + 시장 꼭지·바닥(시장) — 선생님 지시 2026-11-26.
원본 지침: 구글 드라이브 AI/seoks chart/minervini-sepa_SKILL.md · market-turning-points_SKILL.md
("기존 방식을 완전히 이걸로 바꾸라는 것이 아니라 이것도 하나의 지표나 스타일로 간주하고, 비중이나 가중치를 시뮬레이션으로 확인해서 최적의 효과")

수치는 코드로만 계산한다(AI는 해석만). 쓰임:
  1) 날짜마다 특징(features.py가 부름 — 모델 학습·검증): sepa_series(df, f, ...) · market_series(m, ...) · cross_section(d)
  2) 오늘 점검(engine.py가 부름 — 화면·판정자·사요 묶음): sepa_now(df, rs_rating, ...) · market_now(m, leaders, extra)
미래 정보 없음: 모든 값은 그날 종가까지로만.
"""
import numpy as np, pandas as pd

# ── 기준값(원본 지침 그대로, 바꿀 때는 월간 검증 결과로만) ──
TT_RS_MIN = 70          # 트렌드 템플릿 8번: RS 등급 70 이상
PIVOT_BO_VOL = 1.4      # 돌파일 거래량 ≥ 50일 평균 × 1.4(지침 40~50%↑)
CHASE = 0.05            # 피벗에서 5% 넘게 오르면 추격 위험
LAST_CONTRACTION_MAX = 0.10   # 마지막 수축이 10% 넘게 깊으면 경고
STOP_MAX = 0.08         # 손절 최대 7~8%(절대 10% 넘기지 않음)
RISK_PER_TRADE = 0.0125  # 1회 거래 위험(계좌의 1.25~2.5%) — 예시 계산용
EXPO_FLOOR = 0.20       # 노출 제안 = 최소값 + 나머지 × 점수 표 노출 — 2026-11-26 시뮬레이션(앞 2012~2020에서 샤프 최고 0.2, 뒤 2021~에서 확인). 월간에 다시 고른다(db/sepa_policy.json)
try:
    import json as _j, os as _o
    EXPO_FLOOR = float(_j.load(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "..", "db", "sepa_policy.json"))).get("expo_floor", EXPO_FLOOR))
except Exception:
    pass
TOP_BANDS = [(20, "정상", (80, 100)), (40, "주의", (60, 80)), (60, "경계", (40, 60)), (80, "위험", (20, 40)), (100, "심각", (0, 20))]
BOT_BANDS = [(25, "바닥 미확인", (0, 20)), (50, "바닥 시도 중", (20, 40)), (75, "바닥 확인 가능성 높음", (40, 70)), (100, "새 상승 확인", (70, 100))]


# ───────────────────────── 종목: 날짜마다(모델·검증용) ─────────────────────────
def sepa_series(df, f):
    """features.window_part 안에서 부른다. df: 종가·고가·저가·거래량 표(날짜 × 종목), f: 특징 이름 → 표(tt_score 등이 이미 있다). 새 특징을 f에 더한다."""
    c, h, l, v = df["close"], df["high"], df["low"], df["volume"].astype(float)
    ma50, ma150, ma200 = c.rolling(50).mean(), c.rolling(150).mean(), c.rolling(200).mean()
    av50 = v.rolling(50).mean()
    # IBD식 RS 원점수(최근 3개월 두 배 가중) — 순위(1~99)는 build가 날짜마다 매긴다
    f["rs_raw"] = 2 * (c / c.shift(63) - 1) + (c / c.shift(126) - 1) + (c / c.shift(189) - 1) + (c / c.shift(252) - 1)
    # 스테이지(1 바닥 다지기 · 2 상승 · 3 천정 · 4 하락)
    s200 = ma200 / ma200.shift(21) - 1
    st = c * 0 + 1.0
    st[(c < ma200) & (s200 < 0)] = 4
    st[(f["tt_score"] >= 6) & (s200 > 0) & (c > ma150)] = 2
    r12 = c / c.shift(252) - 1
    st[(st == 1) & (r12 > 0.3) & (c < ma50) & (s200 > 0)] = 3
    f["stage"] = st.where(ma200.notna())
    # VCP(변동성 수축) 근사: 네 구간(65~41·40~21·20~11·10~0일 전)의 고저 폭이 차례로 줄어드는 횟수 + 마지막 폭
    def depth(a, b):  # a~b 거래일 전 구간 (고가 최고 − 저가 최저)/고가 최고
        hh = h.shift(b).rolling(a - b + 1).max(); ll = l.shift(b).rolling(a - b + 1).min()
        return (hh - ll) / hh
    d1, d2, d3, d4 = depth(65, 41), depth(40, 21), depth(20, 11), depth(10, 0)
    f["vcp_cnt"] = ((d2 < d1).astype(float) + ((d2 < d1) & (d3 < d2)).astype(float) + ((d2 < d1) & (d3 < d2) & (d4 < d3)).astype(float)).where(d1.notna())
    f["vcp_last"] = d4
    f["vol_dry"] = v.rolling(10).mean() / av50.replace(0, np.nan)
    piv = h.shift(1).rolling(40).max()                    # 피벗 근사: 직전 8주 고가
    f["piv_dist"] = c / piv - 1
    bo = ((c > piv) & (v > PIVOT_BO_VOL * av50.shift(1))).astype(float)
    f["bo5"] = bo.rolling(5).max()                         # 최근 1주 안 거래량 실은 돌파
    f["climax"] = (((c / c.shift(15) - 1) > 0.25) & ((c / ma50 - 1) > 0.25)).astype(float)
    brk50 = ((c < ma50) & (c.shift(1) >= ma50.shift(1)) & (v > PIVOT_BO_VOL * av50.shift(1))).astype(float)
    f["sell50v"] = brk50.rolling(5).max()                  # 최근 1주 안 큰 거래량 50일선 이탈
    return f


# ───────────────────────── 시장: 날짜마다 ─────────────────────────
def ftd_frame(d):
    """오닐 반등 시도·팔로스루 데이(FTD) 상태를 날짜마다(지수 하나). 지침 market-turning-points 3장 ①."""
    c, v, lo = d.close.values, d.volume.values.astype(float), d.low.values
    n = len(c)
    cols = {k: np.full(n, np.nan) for k in ("corr", "rally_days", "ftd_ago", "ftd_no", "ftd_gain", "ftd_volx", "ftd_failed")}
    low_i = day1 = ftd = None
    for i in range(1, n):
        hi63 = c[max(0, i - 63):i + 1].max()
        corr = c[i] < hi63 * 0.95
        if c[i] >= hi63:                                   # 새 고점이면 조정·반등 셈을 끝낸다
            low_i = day1 = None
        elif corr:
            if low_i is None or lo[i] < lo[low_i]:
                low_i, day1 = i, None                      # 새 저점 → 반등 처음부터
            elif day1 is None and c[i] > c[i - 1]:
                day1 = i
            if day1 is not None and (i - day1 + 1) >= 4 and c[i] / c[i - 1] - 1 >= 0.0125 and v[i] > v[i - 1]:
                ftd = (i, i - day1 + 1, c[i] / c[i - 1] - 1, v[i] / v[i - 1], lo[i]); day1 = None; low_i = None
        cols["corr"][i] = float(corr)
        cols["rally_days"][i] = (i - day1 + 1) if day1 is not None else 0
        if ftd is not None and i - ftd[0] <= 60:
            cols["ftd_ago"][i] = i - ftd[0]; cols["ftd_no"][i] = ftd[1]; cols["ftd_gain"][i] = ftd[2]; cols["ftd_volx"][i] = ftd[3]
            cols["ftd_failed"][i] = float(lo[ftd[0] + 1:i + 1].min() < ftd[4]) if i > ftd[0] else 0.0
    return pd.DataFrame(cols, index=d.index)


def market_series(m, spy, qqq, etfs):
    """market_frame 안에서 부른다. 꼭지·바닥 점수에 필요한 시장 수치(주도주 비율은 build가 나중에 넣는다)."""
    c = spy.close.reindex(m.index)
    m["spy_dd"] = c / c.rolling(252, min_periods=60).max() - 1
    m["spy_e21"] = (c > c.ewm(span=21).mean()).astype(float)
    m["spy_m50"] = (c > c.rolling(50).mean()).astype(float)
    if qqq is not None:
        q = qqq.close.reindex(m.index).ffill()
        m["qqq_dd"] = q / q.rolling(252, min_periods=60).max() - 1
    rets = {k: (e.close / e.close.shift(20) - 1).reindex(m.index).ffill() for k, e in etfs.items() if e is not None}
    if all(k in rets for k in ("XLU", "XLP", "XLV", "XLK", "XLY", "QQQ")):
        m["rot20"] = (rets["XLU"] + rets["XLP"] + rets["XLV"]) / 3 - (rets["XLK"] + rets["XLY"] + rets["QQQ"]) / 3
    fs = ftd_frame(spy.reindex(m.index).ffill())
    if qqq is not None:                                     # 두 지수 중 FTD가 더 최근인 쪽
        fq = ftd_frame(qqq.reindex(m.index).ffill())
        use_q = fq.ftd_ago.fillna(99) < fs.ftd_ago.fillna(99)
        fs = fs.where(~use_q, fq)
    for k in fs.columns: m["m_" + k] = fs[k]
    return m


def _band(score, bands):
    for hi, name, rng in bands:
        if score <= hi: return name, rng
    return bands[-1][1], bands[-1][2]


def market_scores(m):
    """꼭지 점수(0~100, 높을수록 위험)·바닥 점수(0~100, 높을수록 바닥 확인) — 날짜마다(벡터). m에 lead50·br50·nh·nl·vix 등이 있어야 한다.
    심리(AAII·풋콜·공포탐욕)는 과거 자료가 없어 VIX로만 셈한다(오늘 점검 market_now는 현황판의 공포탐욕을 더한다)."""
    dist = m.get("dist25", pd.Series(0, index=m.index)).fillna(0)
    p1 = np.select([dist <= 2, dist == 3, dist == 4, dist == 5], [0, 6, 10, 15], 20)
    ld = m.get("lead50", pd.Series(np.nan, index=m.index))
    p2 = np.select([ld < 0.2, ld < 0.4, ld < 0.6], [0, 8, 14], 20); p2 = np.where(ld.isna(), 8, p2)
    br, brc = m.br50, m.br50 - m.br50.shift(21)
    near_hi = m.spy_dd > -0.05
    p3 = np.select([(br < 0.5) & (brc < 0), near_hi & (brc < 0), (br >= 0.6) & (brc >= 0)], [20, 10, 0], 5)
    rot = m.get("rot20", pd.Series(0, index=m.index)).fillna(0)
    p4 = np.select([rot < 0, rot < 0.02, rot < 0.04], [0, 8, 14], 20)
    vx = m.get("vix", pd.Series(15, index=m.index)).fillna(15)
    p5 = 5 * (1 - m.spy_e21) + 5 * (1 - m.spy_m50) + 5 * ((vx > 20) & (vx > vx.shift(20))).astype(float)
    top = pd.DataFrame({"분산일": p1, "주도주 약화": p2, "시장 폭": p3, "방어 순환": p4, "추세·심리": p5}, index=m.index)
    # 바닥
    fa, fno, fg, fv, ff = m.m_ftd_ago, m.m_ftd_no, m.m_ftd_gain, m.m_ftd_volx, m.m_ftd_failed
    ok = fa.notna() & (fa <= 30) & (ff != 1)
    b1 = np.where(ok, 15 + 5 * ((fno >= 4) & (fno <= 7)) + 5 * (fg >= 0.017) + 5 * (fv >= 1.3), np.minimum(5, m.m_rally_days.fillna(0)))
    low20 = br.rolling(20).min()
    b2 = 10 * ((low20 < 0.2) & (brc > 0)).astype(float)
    spy_lo = m.spy.rolling(60).min()
    nl = m.get("nl", pd.Series(0, index=m.index)).fillna(0)
    b2 = b2 + 8 * ((m.spy <= spy_lo * 1.02) & (nl < nl.rolling(60).max() * 0.7) & (m.spy_dd < -0.05)).astype(float)
    b2 = b2 + 7 * ((br - br.shift(10)) >= 0.25).astype(float)
    vpk = vx.rolling(20).max()
    b3 = 8 * ((vpk >= 30) & (vx <= vpk * 0.85)).astype(float)
    nh = m.get("nh", pd.Series(0, index=m.index)).fillna(0)
    b4 = 10 * ((m.spy_dd <= -0.08) & (m.get("near_hi_share", pd.Series(0, index=m.index)).fillna(0) >= 0.05)).astype(float) \
        + 15 * ((m.spy_dd <= -0.05) & (m.get("lead_bo", pd.Series(0, index=m.index)).fillna(0) >= 0.03)).astype(float)
    bot = pd.DataFrame({"FTD": b1, "시장 폭 개선": b2, "심리 극단": b3, "주도주 출현": b4}, index=m.index)
    m["top_score"] = top.sum(axis=1).clip(0, 100)
    m["bot_score"] = bot.sum(axis=1).clip(0, 100)
    m["mkt_phase"] = np.select([(m.spy_dd > -0.05) & (m.spy_m50 == 1), m.spy_dd > -0.10], [1, 2], 3)   # 1 상승 · 2 압력 · 3 조정
    m.loc[m.spy_d200 < 0, "mkt_phase"] = 3
    m["expo"] = exposure_vec(m)
    return top, bot


def exposure_vec(m):
    """주식 노출 제안(중앙값 %): 상승 국면은 꼭지 점수 표, 조정은 바닥 점수 표, 압력은 둘의 평균."""
    def mid(score, bands):
        return np.select([score <= b[0] for b in bands], [sum(b[2]) / 2 for b in bands], bands[-1][2][0])
    t, b = mid(m.top_score, TOP_BANDS), mid(m.bot_score, BOT_BANDS)
    return np.select([m.mkt_phase == 1, m.mkt_phase == 3], [t, b], (t + b) / 2)


def cross_section(d, m):
    """build가 부른다(종목 전체 특징이 모인 뒤): RS 등급(1~99), 트렌드 템플릿 8, 주도주 비율 → 시장 점수 → 종목 행에 붙임."""
    d["rs_rating"] = (d.groupby("date")["rs_raw"].rank(pct=True) * 98 + 1).round()
    d["tt8"] = d["tt_score"] + (d["rs_rating"] >= TT_RS_MIN).astype(float)
    lead = d[d.rs_rating >= 90]
    g = lead.groupby("date")
    m["lead50"] = (g["d50"].apply(lambda x: float((x < 0).mean())) if len(lead) else pd.Series(dtype=float)).reindex(m.index)
    m["lead_bo"] = (d.groupby("date").apply(lambda x: float(((x.rs_rating >= 90) & (x.bo5 > 0)).mean()))).reindex(m.index)
    m["near_hi_share"] = (d.groupby("date")["near52"].apply(lambda x: float((x >= 0.9).mean()))).reindex(m.index)
    # 표본 날짜(5일마다)만 있으니 그 사이는 앞 값으로
    for k in ("lead50", "lead_bo", "near_hi_share"):
        m[k] = m[k].ffill()
    market_scores(m)
    for k in ("top_score", "bot_score", "mkt_phase", "expo", "lead50"):
        d[k] = d["date"].map(m[k])
    d["sepa"] = sepa_score(d)
    return d


def subset_fill(d, m, store):
    """요청 종목 몇 개만 다시 계산할 때(engine.build_subset): 전 종목 분포 없이 RS 등급·시장 점수를 채운다."""
    q = np.array([x for x in (store.get("rs_q") or []) if x is not None], dtype=float)
    d["rs_rating"] = (np.searchsorted(q, d["rs_raw"].values) / max(1, len(q)) * 98 + 1).round() if len(q) else 50.0
    d["tt8"] = d["tt_score"] + (d["rs_rating"] >= TT_RS_MIN).astype(float)
    for k in ("lead50", "lead_bo", "near_hi_share"):
        m[k] = store.get(k, np.nan if k == "lead50" else 0.0)
    market_scores(m)
    for k in ("top_score", "bot_score", "mkt_phase", "expo", "lead50"):
        d[k] = d["date"].map(m[k])
    d["sepa"] = sepa_score(d)
    return d


def sepa_score(d):
    """SEPA 한 줄 점수(0~100, 판정·섞기 시뮬레이션용): 트렌드 템플릿 8(50) + 스테이지 2(10) + VCP·거래량 마름·피벗 근처(25) + 돌파(10) − 경고(climax·50일선 이탈)."""
    s = d["tt8"].fillna(0) / 8 * 50 + 10 * (d["stage"] == 2) + 8 * (d["vcp_cnt"].fillna(0) / 3) \
        + 6 * (d["vcp_last"] <= LAST_CONTRACTION_MAX) + 6 * (d["vol_dry"] < 1) + 5 * ((d["piv_dist"] > -0.05) & (d["piv_dist"] <= CHASE)) \
        + 10 * (d["bo5"] > 0) - 10 * (d["climax"] > 0) - 10 * (d["sell50v"] > 0) - 15 * (d["stage"] == 4)
    return s.clip(0, 100)


# ───────────────────────── 종목: 오늘 점검(화면·판정자·사요) ─────────────────────────
def zigzag(h, l, thr):
    """고가·저가 꺾임점(thr 비율 이상 되돌림). [(i, 'H'|'L', 가격)]"""
    pts = []; mode = None; ext_i = 0; ext = h[0]
    lo_i, lo_v, hi_i, hi_v = 0, l[0], 0, h[0]
    for i in range(1, len(h)):
        if mode in (None, "up"):
            if h[i] > hi_v: hi_i, hi_v = i, h[i]
            if l[i] < hi_v * (1 - thr):
                pts.append((hi_i, "H", hi_v)); mode = "down"; lo_i, lo_v = i, l[i]
        if mode == "down":
            if l[i] < lo_v: lo_i, lo_v = i, l[i]
            if h[i] > lo_v * (1 + thr):
                pts.append((lo_i, "L", lo_v)); mode = "up"; hi_i, hi_v = i, h[i]
    return pts, (mode, hi_i, hi_v, lo_i, lo_v)


def sepa_now(df, rs_rating=None, mkt=None):
    """오늘의 SEPA 점검(원본 지침 1~4·6장). df: 일봉(그날까지). rs_rating: 전 종목 RS 등급(1~99). mkt: market_now 결과."""
    c, h, l, v = df.close, df.high, df.low, df.volume.astype(float)
    n = len(c)
    if n < 210:
        return {"ok": False, "why": "상장 기간이 짧아(200거래일 미만) 트렌드 템플릿을 셀 수 없음"}
    p = float(c.iloc[-1])
    ma50, ma150, ma200 = (float(c.rolling(k).mean().iloc[-1]) for k in (50, 150, 200))
    ma200_21 = float(c.rolling(200).mean().iloc[-22]); ma200_105 = float(c.rolling(200).mean().iloc[-106]) if n > 306 else None
    hi52, lo52 = float(h.iloc[-252:].max()), float(l.iloc[-252:].min())
    av50 = float(v.iloc[-51:-1].mean())
    tt = [
        {"no": 1, "name": "가격 > 150·200일선", "ok": p > ma150 and p > ma200, "val": f"{p:.2f} / {ma150:.2f} · {ma200:.2f}"},
        {"no": 2, "name": "150일선 > 200일선", "ok": ma150 > ma200, "val": f"{ma150:.2f} / {ma200:.2f}"},
        {"no": 3, "name": "200일선 1개월 상승", "ok": ma200 > ma200_21, "val": f"1개월 {(ma200 / ma200_21 - 1) * 100:+.2f}%" + (f" · 5개월 {(ma200 / ma200_105 - 1) * 100:+.1f}%" if ma200_105 else "")},
        {"no": 4, "name": "50일선 > 150·200일선", "ok": ma50 > ma150 and ma50 > ma200, "val": f"{ma50:.2f}"},
        {"no": 5, "name": "가격 > 50일선", "ok": p > ma50, "val": f"{(p / ma50 - 1) * 100:+.1f}%"},
        {"no": 6, "name": "52주 저가 +30% 이상", "ok": p >= lo52 * 1.30, "val": f"{(p / lo52 - 1) * 100:+.0f}%"},
        {"no": 7, "name": "52주 고가 −25% 이내", "ok": p >= hi52 * 0.75, "val": f"{(p / hi52 - 1) * 100:+.1f}%"},
        {"no": 8, "name": f"RS 등급 {TT_RS_MIN} 이상", "ok": (rs_rating or 0) >= TT_RS_MIN, "val": f"{rs_rating:.0f}" if rs_rating is not None else "없음"},
    ]
    passed = sum(1 for x in tt if x["ok"])
    s200 = ma200 / ma200_21 - 1
    r12 = p / float(c.iloc[-253]) - 1 if n > 253 else 0
    if p < ma200 and s200 < 0: stage, sn = 4, "하락 — 200일선 아래, 200일선 내려감 → 매수 금지"
    elif passed >= 7 and s200 > 0 and p > ma150: stage, sn = 2, "상승 — 트렌드 템플릿 통과(에 가까움) → 매수 후보 구간"
    elif r12 > 0.3 and p < ma50 and s200 > 0: stage, sn = 3, "천정 가능 — 크게 오른 뒤 50일선 아래, 흔들림 커짐 → 신규 매수 금지"
    else: stage, sn = 1, "바닥 다지기 — 200일선 옆걸음, 이평선 사이를 오감 → 관망"
    # VCP: 최근 최대 65주 안에서 가장 높은 고가(베이스 시작) 뒤의 수축들
    look = min(n, 325)
    H, L, C, Vv = h.values[-look:], l.values[-look:], c.values[-look:], v.values[-look:]
    atrp = float((h - l).iloc[-20:].mean() / p)
    thr = max(0.03, 1.2 * atrp)
    top_i = int(np.argmax(H[:-5])) if look > 10 else 0
    base_w = (look - 1 - top_i) / 5
    pts, tail = zigzag(H[top_i:], L[top_i:], thr)
    pts = [(i + top_i, k, x) for i, k, x in pts]
    if not pts or pts[0][1] != "H": pts = [(top_i, "H", float(H[top_i]))] + pts
    legs = []
    for a, b in zip(pts, pts[1:]):
        if a[1] == "H" and b[1] == "L": legs.append({"from": round(a[2], 2), "to": round(b[2], 2), "depth": round((a[2] - b[2]) / a[2] * 100, 1), "hi_i": a[0], "lo_i": b[0]})
    mode, hi_i, hi_v, lo_i, lo_v = tail
    if mode == "down" and pts and pts[-1][1] == "H":       # 아직 진행 중인 마지막 되돌림(고점 확정 뒤 내려가는 중)
        legs.append({"from": round(pts[-1][2], 2), "to": round(float(lo_v), 2), "depth": round((pts[-1][2] - lo_v) / pts[-1][2] * 100, 1),
                     "hi_i": pts[-1][0], "lo_i": lo_i + top_i, "open": True})
    legs = legs[-6:]
    dec = all(legs[i]["depth"] < legs[i - 1]["depth"] for i in range(1, len(legs))) if len(legs) >= 2 else False
    T = len(legs)
    last = legs[-1] if legs else None
    pivot = round(float(last["from"]) if last else float(H[top_i]), 2)   # 피벗 = 마지막 수축의 고점
    vdry = float(v.iloc[-10:].mean() / av50) if av50 else None
    vtoday = float(v.iloc[-1] / av50) if av50 else None
    dist = p / pivot - 1
    warn = []
    if last and last["depth"] > LAST_CONTRACTION_MAX * 100: warn.append(f"마지막 수축이 {last['depth']:.0f}%로 깊음(10% 넘음)")
    if T >= 2 and not dec: warn.append("수축 폭이 차례로 줄지 않음(넓고 느슨함)")
    if base_w < 3: warn.append(f"베이스가 {base_w:.0f}주로 짧음(3주 미만)")
    if base_w > 65: warn.append("베이스가 65주 넘게 김")
    recent_bo = None
    for k in range(1, 4):   # 최근 3일 안 돌파
        if C[-k] > pivot and Vv[-k] >= PIVOT_BO_VOL * av50 and (k == len(C) or C[-k - 1] <= pivot):
            recent_bo = str(df.index[-k].date()); break
    if dist > CHASE: status = "추격 위험(피벗 +5% 넘음)"
    elif p > pivot and recent_bo: status = "돌파(거래량 실림)"
    elif p > pivot: status = "피벗 위(돌파 거래량 부족)" if (vtoday or 0) < PIVOT_BO_VOL else "돌파(거래량 실림)"
    elif dist >= -0.05 and T >= 2 and dec and last and last["depth"] <= LAST_CONTRACTION_MAX * 100: status = "피벗 근처(셋업 완성에 가까움)"
    elif T >= 2 and dec: status = "수축 중"
    else: status = "VCP 아님"
    # 매도 신호
    sell = []
    ma50s = c.rolling(50).mean()
    if p < ma50 and v.iloc[-1] > PIVOT_BO_VOL * av50 and float(c.iloc[-2]) >= float(ma50s.iloc[-2]): sell.append("큰 거래량으로 50일선 이탈(오늘)")
    if (p / float(c.iloc[-16]) - 1) > 0.25 and p / ma50 - 1 > 0.25: sell.append("소진형 급등(3주 +25% 넘고 50일선 위 25% 넘음)")
    rets = c.pct_change().iloc[-60:]
    if len(rets) and rets.iloc[-1] == rets.min() and rets.iloc[-1] < -0.03: sell.append("최근 60일 중 가장 큰 하락일(오늘)")
    if p / ma50 - 1 > 0.25: sell.append(f"50일선 위 {(p / ma50 - 1) * 100:.0f}% — 과열")
    # 위험 계획(지침 6장): 진입 = 피벗(이미 넘었으면 지금 가격), 손절 = 마지막 수축 저점 아래와 7~8% 중 가까운 쪽
    entry = pivot if p <= pivot else p
    stop = entry * (1 - STOP_MAX)
    if last and last["to"] < entry and (entry - last["to"] * 0.99) / entry <= STOP_MAX:
        stop = last["to"] * 0.99
    risk = (entry - stop) / entry
    shares = int(10000 * RISK_PER_TRADE / (entry - stop)) if entry > stop else 0
    plan = {"entry": round(entry, 2), "entry_note": f"피벗 {pivot:.2f} 돌파 + 거래량 50일 평균의 {PIVOT_BO_VOL:.1f}배 이상" if p <= pivot else "이미 피벗 위 — 첫 눌림(10일선·거래량 줄며 지지)에서",
            "stop": round(stop, 2), "risk_pct": round(risk * 100, 1), "breakeven_at": round(entry * (1 + 2 * risk), 2),
            "take": [round(entry * 1.20, 2), round(entry * 1.25, 2)], "size_example": f"계좌 1만 달러·위험 1.25% 기준 {shares}주(= 125달러 ÷ (진입 − 손절))"}
    expo = (mkt or {}).get("exposure")
    verdict = "매수 후보" if (stage == 2 and passed >= 8 and status.startswith(("피벗 근처", "돌파"))) else \
              "관심 목록" if (stage == 2 and passed >= 7) or (passed >= 6 and status in ("수축 중", "피벗 근처(셋업 완성에 가까움)")) else "탈락"
    if verdict == "매수 후보" and expo is not None and expo <= 30: verdict = "관심 목록"   # 시장이 조정이면 신규 매수 보류
    need = [f"{x['no']}번({x['name']}: {x['val']})" for x in tt if not x["ok"]]
    return {"ok": True, "asof": str(df.index[-1].date()), "verdict": verdict, "stage": stage, "stage_note": sn,
            "tt_pass": passed, "tt": [{k: (bool(x[k]) if k == "ok" else x[k]) for k in x} for x in tt], "tt_missing": need,
            "rs_rating": rs_rating, "vcp": {"T": T, "depths": [x["depth"] for x in legs], "decreasing": bool(dec), "base_weeks": round(base_w, 1),
                                             "pivot": pivot, "dist_pct": round(dist * 100, 1), "vol_dry": round(vdry, 2) if vdry else None,
                                             "vol_today": round(vtoday, 2) if vtoday else None, "status": status, "recent_breakout": recent_bo, "warnings": warn},
            "sell_signals": sell, "plan": plan, "market_exposure": expo}


# ───────────────────────── 시장: 오늘 점검 ─────────────────────────
def market_now(m, top, bot, leaders=None, fear_greed=None):
    """오늘의 시장 꼭지·바닥 점검(지침 market-turning-points 0·2·3장). leaders: [(티커, 50일선 아래?)], fear_greed: 현황판 공포탐욕(있으면 심리 칸에 더함)."""
    last = m.iloc[-1]; tp = top.iloc[-1].to_dict(); bt = bot.iloc[-1].to_dict()
    sent = 0
    if fear_greed is not None and fear_greed >= 75: sent = 5
    tp["추세·심리"] = min(20, tp["추세·심리"] + sent)
    b_sent = 4 if (fear_greed is not None and fear_greed <= 25) else 0
    bt["심리 극단"] = min(20, bt["심리 극단"] + b_sent)
    ts, bs = round(sum(tp.values())), round(sum(bt.values()))
    phase = {1: "상승", 2: "압력", 3: "조정"}[int(last.mkt_phase)]
    tn, tr = _band(ts, TOP_BANDS); bn, br_ = _band(bs, BOT_BANDS)
    if phase == "상승": ex = tr
    elif phase == "조정": ex = br_
    else: ex = (round((tr[0] + br_[0]) / 2), round((tr[1] + br_[1]) / 2))
    mid = (ex[0] + ex[1]) / 2
    adj = round(EXPO_FLOOR * 100 + (1 - EXPO_FLOOR) * mid)            # 시뮬레이션으로 고른 최종 제안(지침 표 그대로의 값은 exposure_range)
    adj_rng = [round(EXPO_FLOOR * 100 + (1 - EXPO_FLOOR) * ex[0]), round(EXPO_FLOOR * 100 + (1 - EXPO_FLOOR) * ex[1])]
    ftd = None
    if not np.isnan(last.m_ftd_ago):
        ftd = {"ago": int(last.m_ftd_ago), "day_no": int(last.m_ftd_no), "gain_pct": round(float(last.m_ftd_gain) * 100, 2), "volx": round(float(last.m_ftd_volx), 2), "failed": bool(last.m_ftd_failed == 1)}
    return {"asof": str(m.index[-1].date()), "phase": phase, "spy_dd": round(float(last.spy_dd) * 100, 1),
            "qqq_dd": round(float(last.get("qqq_dd", np.nan)) * 100, 1) if "qqq_dd" in m else None,
            "top_score": ts, "top_band": tn, "top_items": {k: round(float(x)) for k, x in tp.items()},
            "bottom_score": bs, "bottom_band": bn, "bottom_items": {k: round(float(x)) for k, x in bt.items()},
            "exposure_range_raw": list(ex), "exposure_raw": mid, "exposure_range": adj_rng, "exposure": adj,
            "exposure_note": f"지침 표 {ex[0]}~{ex[1]}% → 20년 시뮬레이션으로 고른 '최소 {EXPO_FLOOR * 100:.0f}% + 나머지 점수' 적용(낙폭은 크게 줄고 수익은 줄어듦)",
            "facts": {"분산일(25일, SPY·QQQ 중 많은 쪽)": int(last.dist25), "주도주(RS 90+) 50일선 아래%": round(float(last.lead50) * 100) if not np.isnan(last.lead50) else None,
                      "50일선 위 종목%": round(float(last.br50) * 100), "방어−공격 섹터 20일%": round(float(last.get("rot20", 0)) * 100, 1),
                      "SPY 21일 EMA 위": bool(last.spy_e21), "SPY 50일선 위": bool(last.spy_m50), "VIX": round(float(last.vix), 1),
                      "반등 시도 일수": int(last.m_rally_days or 0), "공포탐욕(현황판)": fear_greed},
            "ftd": ftd, "leaders": leaders,
            "note": "꼭지·바닥을 예측하지 않고, 위험이 쌓이는지(꼭지)·바닥이 확인됐는지(바닥)를 규칙으로 셈한다. 신호는 늦게 나올 수 있다."}
