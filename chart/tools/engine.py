"""차트 분석 엔진 v2: 다각도 확률 모델 + 가격대 + 패턴 + 보조지표 → 종목별 JSON.
사용: python3 engine.py <시세 폴더> [티커 ...]
  - 티커를 주지 않으면 db/universe.json 전 종목을 계산하고 data/index.json, db/log/{날짜}.json(판정 기록)을 쓴다.
  - 종목 JSON의 ai(판정자 A·B·C·D 결과)는 보존한다. ai가 있고 그 판정일 이후 5거래일 안이면 화면 맨 위는 AI 판정.
"""
import os, sys, json, math, datetime as dt, numpy as np, pandas as pd, talib
import features as F
import model as M
import minervini as MV   # 미너비니 SEPA·시장 꼭지/바닥(2026-11-26)
from signals import load_csv, detect, recent
import aggregate as AG   # AI 판정과 모델이 엇갈릴 때 맞추는 규칙(reconcile)
import xsig as XS   # 검증된 보조 신호 — 차트 전체 한 곳(2026-12-13, chart/XSIG.md)
try:   # 변곡점 '참고(검증 미달)' 표시 — xsig와 따로(2026-12-14, chart/TURNPTS.md 14절). 불러오기 실패해도 기존 엔진은 그대로(아스트라 검증 must_fix 2)
    import xref as XR
except Exception as _e:
    XR = None
    print("참고 표시 모듈 불러오기 실패 — 참고 표시만 끔", repr(_e)[:200])

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
STATS = json.load(open(os.path.join(ROOT, "data", "stats.json")))
VOL_CUT = STATS["meta"]["vol_cut"]
CHART_BARS = 320
AI_FRESH_DAYS = 9  # AI 판정이 이 기간(달력일) 안이면 화면 맨 위에 AI 판정을 쓴다
# 2026-12-02 선생님 "판정 내릴때 짧게 보고 바로바로 바꾸라고": 화면 판정은 다각도 모델(매일 종가 + 장중 30분마다 다시 계산)이 정한다.
# 주 1회 판정자 A·B·C(AI) 판정은 화면을 덮지 않고 '판정자 의견'(view.ai_opinion)으로만 붙는다. 되돌리려면 "ai".
VIEW_SOURCE = "model"
STALE_BD = 3   # 마지막 봉이 기준일보다 평일 3일 넘게 늦으면 목록에서 뺌(12/10 AES·TECH 상장 폐지 — 전략실 판정)


def r(x, n=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else round(x, n)


def state4(r12, r1):
    if r12 is None or r1 is None: return None
    if r12 >= 0: return "상승" if r1 >= 0 else "조정"
    return "반등" if r1 >= 0 else "하락"


def vol_group(v):
    if v is None: return None
    return "저변동" if v < VOL_CUT[0] else ("중변동" if v <= VOL_CUT[1] else "고변동")


def stat_for(sig, st, vg):
    s = STATS["signals"].get(sig)
    if not s: return None
    for key, lab in ((f"{st}|{vg}", f"{st} 국면·{vg}"), (st, f"{st} 국면"), (None, "전체")):
        c = s["all"] if key is None else (s["state_vol"].get(key) if "|" in key else s["state"].get(key))
        if c and c["n"] >= 300:
            return {"cond": lab, **c}
    return {"cond": "전체", **s["all"]}


def levels(df, price, atr):
    """스윙 고점·저점 군집으로 지지·저항 가격대."""
    h, l = df.high.values[-260:], df.low.values[-260:]
    k = 5; piv = []
    for i in range(k, len(h) - k):
        if h[i] == h[i - k:i + k + 1].max(): piv.append((h[i], i))
        if l[i] == l[i - k:i + k + 1].min(): piv.append((l[i], i))
    piv.sort()
    tol = max(0.6 * atr, price * 0.012)
    clusters = []
    for p, i in piv:
        if clusters and p - clusters[-1]["hi"] <= tol:
            cl = clusters[-1]; cl["ps"].append(p); cl["hi"] = p; cl["last"] = max(cl["last"], i)
        else:
            clusters.append({"ps": [p], "hi": p, "last": i})
    n = len(h)
    out = [{"price": r(np.mean(cl["ps"])), "touches": len(cl["ps"]), "days_ago": int(n - 1 - cl["last"])} for cl in clusters]
    sup = sorted([x for x in out if x["price"] < price * 0.995], key=lambda x: -x["price"])[:4]
    res = sorted([x for x in out if x["price"] > price * 1.005], key=lambda x: x["price"])[:4]
    return sup, res


def phase_of(st, above200):
    if st == "상승": return "상승 추세", "12개월·1개월 수익률이 모두 플러스"
    if st == "조정":
        if above200 is not False: return "상승 추세 중 조정", "1년 흐름은 위, 최근 1개월만 밀림(200일선 위)"
        return "조정이 깊어짐", "1년 흐름은 위지만 200일선 아래로 내려옴"
    if st == "반등": return "하락 추세 중 반등", "1년 흐름은 아래, 최근 1개월만 반등"
    if st == "하락": return "하락 추세", "1년·1개월 모두 내림, 사지 않는 구간"
    return "판단 자료 부족", "상장 1년 미만이라 장기 국면을 계산할 수 없음"


def indicator_list(df, feat, imp):
    """보조지표 현재값과 쉬운 해석."""
    c, h, l, v = df.close.values, df.high.values, df.low.values, df.volume.values.astype(float)
    f = feat
    def g(k):
        return r(f.get(k), 4)
    out = []
    def add(key, name, value, state, tone, note):
        out.append({"key": key, "name": name, "value": value, "state": state, "tone": tone, "note": note,
                    "weight": r(imp.get(key, 0) * 100, 1)})
    rsi = g("rsi14")
    if rsi is not None:
        add("rsi14", "RSI(14)", f"{rsi:.1f}", "과매수" if rsi >= 70 else "과매도" if rsi <= 30 else ("강세 쪽" if rsi >= 55 else "약세 쪽" if rsi <= 45 else "중립"),
            -1 if rsi >= 70 else 1 if rsi <= 30 else 0, "70 위 과열, 30 아래 과매도. 강한 추세에서는 오래 머물 수 있음")
    m, ms, mh = talib.MACD(c, 12, 26, 9)
    if not np.isnan(mh[-1]):
        rising = mh[-1] > mh[-6] if len(mh) > 6 else None
        st = ("신호선 위" if m[-1] > ms[-1] else "신호선 아래") + (", 히스토그램 커지는 중" if rising else ", 히스토그램 줄어드는 중")
        add("macd_h", "MACD(12·26·9)", f"{m[-1]:.2f} / 신호 {ms[-1]:.2f}", st, 1 if m[-1] > ms[-1] and rising else -1 if m[-1] < ms[-1] and not rising else 0,
            "MACD 선이 신호선 위면 상승 탄력, 아래면 하락 탄력. 히스토그램은 그 차이")
    sk = g("stoch")
    if sk is not None:
        add("stoch", "스토캐스틱(14)", f"{sk:.0f}", "과매수" if sk >= 80 else "과매도" if sk <= 20 else "중립", -1 if sk >= 80 else 1 if sk <= 20 else 0,
            "최근 14일 범위에서 지금 가격 위치(0~100)")
    z = g("z20")
    if z is not None:
        add("z20", "볼린저 밴드(20·2)", f"{z:+.2f}σ", "상단 밖" if z > 2 else "하단 밖" if z < -2 else "밴드 위쪽" if z > 0.5 else "밴드 아래쪽" if z < -0.5 else "가운데",
            -1 if z > 2 else 1 if z < -2 else 0, "20일 평균에서 표준편차 몇 배 떨어졌는지. ±2 밖은 드문 위치")
    bw = g("bbw_rk")
    if bw is not None:
        add("bbw_rk", "볼린저 밴드 폭", f"최근 6개월 중 {bw * 100:.0f}%", "수축(큰 움직임 전)" if bw <= 0.15 else "확장" if bw >= 0.85 else "보통", 0,
            "밴드가 좁게 줄어든 뒤에는 한쪽으로 크게 움직이는 경우가 많음")
    adx, dmi = g("adx"), g("dmi")
    if adx is not None:
        add("adx", "ADX·DMI(14)", f"ADX {adx:.0f} · +DI−DI {dmi:+.0f}" if dmi is not None else f"{adx:.0f}",
            ("추세 뚜렷" if adx >= 25 else "추세 약함(횡보)") + (", 상승 쪽" if (dmi or 0) > 0 else ", 하락 쪽"), (1 if (dmi or 0) > 0 else -1) if adx >= 25 else 0,
            "ADX 25 이상이면 추세가 뚜렷함. +DI가 −DI보다 크면 상승 쪽")
    cci = g("cci")
    if cci is not None:
        add("cci", "CCI(20)", f"{cci:.0f}", "과열" if cci >= 100 else "침체" if cci <= -100 else "중립", -1 if cci >= 200 else 1 if cci <= -200 else 0,
            "평균 가격에서 얼마나 벗어났는지. ±100 밖이면 강한 움직임")
    wr = g("willr")
    if wr is not None:
        add("willr", "윌리엄스 %R(14)", f"{wr:.0f}", "과매수" if wr >= -20 else "과매도" if wr <= -80 else "중립", -1 if wr >= -20 else 1 if wr <= -80 else 0,
            "스토캐스틱과 비슷(−100~0). −20 위 과매수, −80 아래 과매도")
    mfi = g("mfi")
    if mfi is not None:
        add("mfi", "MFI(14)", f"{mfi:.0f}", "과매수" if mfi >= 80 else "과매도" if mfi <= 20 else "중립", -1 if mfi >= 80 else 1 if mfi <= 20 else 0,
            "거래량을 넣은 RSI. 돈이 들어오는지 나가는지")
    cmf = g("cmf")
    if cmf is not None:
        add("cmf", "CMF(20)", f"{cmf:+.2f}", "매집(돈 유입)" if cmf > 0.05 else "분산(돈 유출)" if cmf < -0.05 else "중립", 1 if cmf > 0.05 else -1 if cmf < -0.05 else 0,
            "종가가 하루 범위 위쪽에서 끝나는 날의 거래량이 많으면 플러스")
    obv = g("obv20")
    if obv is not None:
        add("obv20", "OBV 1개월", f"{obv:+.2f}", "상승" if obv > 0.1 else "하락" if obv < -0.1 else "보합", 1 if obv > 0.1 else -1 if obv < -0.1 else 0,
            "오른 날 거래량은 더하고 내린 날은 빼서 쌓은 값의 변화")
    ic = g("ichi_cloud")
    if ic is not None:
        add("ichi_cloud", "일목균형표", "구름 위" if ic > 0 else "구름 아래" if ic < 0 else "구름 안", "구름 위(상승 쪽)" if ic > 0 else "구름 아래(하락 쪽)" if ic < 0 else "구름 안(방향 탐색)",
            1 if ic > 0 else -1 if ic < 0 else 0, "가격이 구름(선행스팬) 위면 상승 추세, 아래면 하락 추세")
    ps = g("psar")
    if ps is not None:
        add("psar", "파라볼릭 SAR", "점이 가격 아래" if ps > 0 else "점이 가격 위", "상승 추세" if ps > 0 else "하락 추세", 1 if ps > 0 else -1,
            "점이 가격 아래에 찍히면 상승, 위에 찍히면 하락. 점이 뒤집히는 날이 전환 신호")
    stt = g("supertrend")
    if stt is not None:
        add("supertrend", "슈퍼트렌드(10·3)", "상승선 위" if stt > 0 else "하락선 아래", "상승" if stt > 0 else "하락", 1 if stt > 0 else -1,
            "ATR로 그린 추세선. 가격이 선 위면 상승 추세")
    sq = g("sqz_on")
    if sq is not None:
        add("sqz_on", "TTM 스퀴즈", "응축 중" if sq >= 1 else "풀림", "에너지 응축(곧 큰 움직임)" if sq >= 1 else "응축 아님", 0,
            "볼린저 밴드가 켈트너 채널 안으로 들어가면 응축. 풀리는 방향을 봄")
    for key, name, note, thr in (("aroon", "아룬 오실레이터(25)", "최근 고점과 저점 중 어느 쪽이 더 최근인지(−100~100)", 50),
                                 ("vortex", "볼텍스(14)", "상승 움직임(VI+)과 하락 움직임(VI−)의 차이", 0.05),
                                 ("kst", "KST", "기간이 다른 변화율 4개를 합친 모멘텀. 신호선 위면 상승", 0.0),
                                 ("trix", "TRIX(15)", "세 번 평활한 변화율. 0 위면 상승 탄력", 0.0),
                                 ("roc10", "ROC(10)", "10거래일 전 대비 변화율(%)", 0.0),
                                 ("ultosc", "얼티밋 오실레이터", "7·14·28일 매수 압력을 합친 값. 70 위 과열, 30 아래 침체", None)):
        x = g(key)
        if x is None: continue
        if key == "ultosc":
            add(key, name, f"{x:.0f}", "과열" if x >= 70 else "침체" if x <= 30 else "중립", -1 if x >= 70 else 1 if x <= 30 else 0, note)
        else:
            add(key, name, f"{x:+.2f}" if abs(x) < 10 else f"{x:+.0f}", "상승 쪽" if x > thr else "하락 쪽" if x < -thr else "중립",
                1 if x > thr else -1 if x < -thr else 0, note)
    kel, don = g("keltner"), g("donch")
    if kel is not None:
        add("keltner", "켈트너 채널", f"{kel:+.2f}", "채널 위 밖" if kel > 1 else "채널 아래 밖" if kel < -1 else "채널 안", 0, "20일 지수평균 ± 2 ATR 채널 안 위치")
    if don is not None:
        add("donch", "돈치안 채널(20)", f"{don * 100:.0f}%", "20일 고점 근처" if don > 0.9 else "20일 저점 근처" if don < 0.1 else "가운데", 0, "최근 20일 최고·최저 범위 안 위치")
    wr2 = g("wk_rsi")
    if wr2 is not None:
        add("wk_rsi", "주봉 RSI(14)", f"{wr2:.0f}", "과열" if wr2 >= 70 else "과매도" if wr2 <= 30 else "중립", -1 if wr2 >= 75 else 1 if wr2 <= 30 else 0,
            "주봉으로 본 RSI. 큰 흐름의 과열·침체")
    return out


def contributions(contrib_row, feat_row):
    """모델 기여도(SHAP, 로그오즈)를 각도별로 묶는다."""
    by = {}
    for k, v in zip(M.FEATS, contrib_row[:-1]):
        a, lab = F.FEATURES[k]
        by.setdefault(a, []).append((float(v), lab, k))
    out = []
    for a in F.ANGLES:
        items = by.get(a, [])
        s = sum(v for v, _, _ in items)
        items.sort(key=lambda x: -abs(x[0]))
        out.append({"angle": a, "score": r(math.tanh(s / 0.12), 3), "raw": r(s, 4),
                    "pos": [lab for v, lab, _ in items if v > 0.004][:2], "neg": [lab for v, lab, _ in items if v < -0.004][:2]})
    return out


def decile(p, cuts):
    return int(np.searchsorted(cuts, p, side="right") + 1)


def hold_low_sells(lv, price):
    """종가보다 높지 않은 매도가는 틀린 값이라 화면에 내지 않는다(12/24 — 규칙은 그대로, 가리기만).
    매수가·손절가와 달리 sell은 통째로 비우고(화면의 가격선은 빈 칸을 못 그림) 계산한 값은 sell_hold에 남긴다. 계획 줄은 '확인 중'이 된다."""
    if any(x is None or x <= r(price) for x in lv["sell"]):
        lv["sell_hold"], lv["sell"] = lv["sell"], []
    return lv


def make_view_model(d, mdl, lv, price, atr):
    """AI 판정이 없을 때 화면 맨 위: 판정·한 줄·볼 것·계획을 코드로 만든다."""
    v = mdl["verdict"]
    f2 = lambda x: f"{x:,.2f}"
    b = lv["buy"]
    s = [x if x is not None and x > r(price) else None for x in lv.get("sell_hold") or lv["sell"]]   # None = 확인 중
    sell_step = lambda i, x: f"{i + 1}차 매도" + ("" if x else "(확인 중)")
    sup = lv["supports"][0]["price"] if lv["supports"] else None
    res = lv["resistances"][0]["price"] if lv["resistances"] else None
    if v == "매수":
        act = f"지금 일부 사고, {f2(b[0])}까지 내려오면 더 삽니다" if b else "지금 일부 사고 손절가를 지킵니다"
    elif v == "분할매수":
        act = ("지금 따라 사지 말고 " + "·".join(f2(x) for x in b) + "에 나눠 사는 주문을 걸어 둡니다") if b else "지금 가격 근처에서 조금씩 나눠 삽니다"
    elif v == "관망":
        parts = []
        if b or sup: parts.append(f"{f2(b[0] if b else sup)}까지 내려와 버티면 분할매수")
        if res: parts.append(f"{f2(res)} 위로 올라서면 매수")
        act = "지금은 지켜보고, " + ", ".join(parts) + "를 검토합니다" if parts else "지금은 지켜봅니다"
    elif v == "분할매도":
        up = "·".join(f2(x) for x in s if x)
        act = "보유 중이면 반등 때 " + (up + "에서 " if up else "") + "나눠 팝니다"
    else:
        act = f"보유 중이면 정리하고, {f2(lv['recheck'])} 위로 올라서기 전에는 사지 않습니다"
    headline = f"{d['phase']} — {act}."
    ang = sorted(mdl["angles"], key=lambda x: -(x["score"] or 0))
    good = [x for x in ang if (x["score"] or 0) > 0.15][:2]
    bad = [x for x in ang[::-1] if (x["score"] or 0) < -0.15][:2]
    watch = []
    if good: watch.append("좋게 보는 근거: " + ", ".join(f"{x['angle']}({x['pos'][0]})" if x["pos"] else x["angle"] for x in good))
    if bad: watch.append("걱정하는 근거: " + ", ".join(f"{x['angle']}({x['neg'][0]})" if x["neg"] else x["angle"] for x in bad))
    if v in ("매수", "분할매수", "관망") and (b or sup):
        watch.append(f"종가가 {f2(b[0] if b else sup)} 근처에서 버티는지")
    elif sup:
        watch.append(f"종가가 지지선 {f2(sup)} 아래로 내려가는지")
    if res: watch.append(f"저항 {f2(res)}을 종가로 넘는지")
    plan = []
    if v in ("매수", "분할매수"):
        if v == "매수": plan.append({"when": "지금", "do": "일부 매수", "price": price})
        for i, x in enumerate(b): plan.append({"when": "내려오면", "do": f"{i + 1}차 매수", "price": x})
        plan.append({"when": "종가가 깨지면", "do": "손절", "price": lv["stop"]})
        for i, x in enumerate(s): plan.append({"when": "올라가면", "do": sell_step(i, x), "price": x})
    elif v == "관망":
        if b or sup: plan.append({"when": "내려와 버티면", "do": "분할매수 검토", "price": b[0] if b else sup})
        if res: plan.append({"when": "종가로 넘으면", "do": "매수 검토", "price": res})
        if sup: plan.append({"when": "종가가 깨지면", "do": "보유분 줄이기", "price": (lv["supports"][1]["price"] if b and len(lv["supports"]) > 1 else sup)})
    else:
        for i, x in enumerate(s): plan.append({"when": "반등하면", "do": sell_step(i, x), "price": x})
        if sup: plan.append({"when": "종가가 깨지면", "do": "남은 것 정리", "price": sup})
        plan.append({"when": "종가로 넘으면", "do": "판단 다시", "price": lv["recheck"]})
    return {"src": "model", "verdict": v, "confidence": None, "headline": headline, "watch": watch[:3], "plan": plan, "date": d["asof"]}


def build_levels(df, price, a, verdict, ma):
    sup, res = levels(df, price, a)
    cands = sorted({round(x["price"], 2) for x in sup} | {round(p, 2) for p in ma if p and p < price}, reverse=True)
    buys = []
    for p in cands:
        if p >= price - 0.3 * a: continue
        if buys and buys[-1] - p < 0.8 * a: continue
        buys.append(p)
        if len(buys) == 2: break
    stop = r((buys[-1] if buys else price) - 1.0 * a)
    hi = float(df.high.iloc[-252:].max())
    sells = [r(x["price"] - 0.15 * a) for x in res[:2]]
    if hi > price * 1.005 and all(abs(hi - s) > a for s in sells) and len(sells) < 2: sells.append(r(hi - 0.15 * a))
    while len(sells) < 2:
        base = sells[-1] if sells else max(price, hi)
        sells.append(r(base + 2 * a))
    sells = sorted(sells)
    chand = float(df.high.iloc[-22:].max()) - 3 * a
    recheck = r((res[0]["price"] if res else price + 2 * a))
    return {"supports": sup, "resistances": res, "buy": buys, "sell": sells, "stop": stop, "trail": r(chand), "recheck": recheck}


def analyze(x, df, frow, contrib, models_meta, mkt, secs, imp):
    tk = x["t"]
    c, h, l, v = df.close, df.high, df.low, df.volume
    n = len(df)
    price = float(c.iloc[-1]); prev = float(c.iloc[-2])
    ma20, ma50, ma200 = c.rolling(20).mean(), c.rolling(50).mean(), c.rolling(200).mean()
    atr = talib.ATR(h.values, l.values, c.values, 14); a = float(atr[-1])
    r12 = float(c.iloc[-1] / c.iloc[-253] - 1) if n > 253 else None
    r1 = float(c.iloc[-1] / c.iloc[-22] - 1) if n > 22 else None
    st = state4(r12, r1)
    above200 = bool(price > ma200.iloc[-1]) if not np.isnan(ma200.iloc[-1]) else None
    phase, phase_note = phase_of(st, above200)
    vol60 = float(c.pct_change().iloc[-60:].std() * np.sqrt(252)); vg = vol_group(vol60)
    # 모델
    meta = models_meta
    cal = meta["calibration"]
    p = {tg: float(frow["p_" + tg]) for tg in M.TGT}
    dec = {tg: decile(p[tg], cal[tg]["cuts"]) for tg in M.TGT}
    phase_down = phase == "하락 추세"
    verdict = str(M.verdict_from(np.array([dec["up20"]]), np.array([phase_down]))[0])
    tab = cal["up20"]["table"][str(dec["up20"])] if str(dec["up20"]) in cal["up20"]["table"] else cal["up20"]["table"][dec["up20"]]
    mdl = {"version": meta["version"], "verdict": verdict,
           "p_up": r(p["up20"] * 100, 1), "p_bottom": r(p["bottom20"] * 100, 1), "p_top": r(p["top20"] * 100, 1),
           "dec_up": dec["up20"], "dec_bottom": dec["bottom20"], "dec_top": dec["top20"],
           "base_up": r(cal["up20"]["base"] * 100, 1), "base_bottom": r(cal["bottom20"]["base"] * 100, 1), "base_top": r(cal["top20"]["base"] * 100, 1),
           "hist": {"hit": r(tab["rate"] * 100, 1), "ex20": r(tab["ex20"] * 100, 2), "n": tab["n"]},
           "angles": contributions(contrib, frow)}
    lv = hold_low_sells(build_levels(df, price, a, verdict, [ma20.iloc[-1], ma50.iloc[-1], ma200.iloc[-1]]), price)
    # 최근 10거래일 패턴
    pats = []
    for i, nm, d_, kind in recent(df, 10):
        s = stat_for(nm, mkt["state"], vg)
        valid = bool(s and s.get("t") is not None and abs(s["t"]) >= 2 and s["n"] >= 300)
        pats.append({"date": str(df.index[i].date()), "name": nm, "base": nm.replace("(상승)", "").replace("(하락)", ""), "kind": kind, "dir": d_,
                     "stat": s, "valid": valid, "effect": ("맞는 편" if s and s["ex"] > 0 else "틀리는 편") if valid else "근거 없음"})
    pats.sort(key=lambda z: z["date"], reverse=True)
    sec = secs.get(x.get("etf"))
    m_, ms, mh = talib.MACD(c.values, 12, 26, 9)
    rsi = talib.RSI(c.values, 14)
    tail = slice(-CHART_BARS, None)
    t = [str(z.date()) for z in df.index[tail]]
    ser = lambda s: [r(z) for z in np.asarray(s)[tail]]
    out = {
        "ticker": tk, "name": x.get("name", tk), "sector": x.get("sector_ko"), "sector_etf": x.get("etf"),
        "top100": bool(x.get("top100")), "rank": x.get("rank"), "mcap": x.get("mcap"), "short_history": n < 260,
        **({"auto": True, "tech_only": True} if x.get("auto") else {}),   # 자동 차트 종목(ETF·펀드 등): 기술적 분석만 — 실적·밸류·판정자 없음
        "asof": str(df.index[-1].date()), "price": r(price), "chg1d": r((price / prev - 1) * 100),
        "market": {k: v for k, v in (mkt or {}).items() if k != "turn"}, "sector_state": ({"state": state4(sec["r12"], sec["r1"]), "r6": r(sec["r6"] * 100, 1), "r1": r(sec["r1"] * 100, 1), "above200": sec["above200"]} if sec else None),
        "stock_state": {"state": st, "r12": r(r12 * 100 if r12 is not None else None, 1), "r1": r(r1 * 100 if r1 is not None else None, 1)},
        "phase": phase, "phase_note": phase_note,
        "trend": {"ma20": r(ma20.iloc[-1]), "ma50": r(ma50.iloc[-1]), "ma200": r(ma200.iloc[-1]), "dist200": r(frow.get("d200", np.nan) * 100, 1),
                  "near52": r(frow.get("near52", np.nan) * 100, 1), "hi52": r(h.iloc[-252:].max()), "lo52": r(l.iloc[-252:].min()),
                  "rsi14": r(rsi[-1], 1), "atr14": r(a), "atr_pct": r(a / price * 100), "vol60": r(vol60 * 100, 1), "vol_group": vg,
                  "relvol": r(v.iloc[-1] / v.iloc[-51:-1].mean()) if v.iloc[-51:-1].mean() > 0 else None,
                  "r12_1": r(frow.get("r12_1", np.nan) * 100, 1), "beta": r(frow.get("beta", np.nan)), "tt_score": r(frow.get("tt_score", np.nan), 0)},
        "model": mdl,
        "indicators": indicator_list(df, frow, imp),
        "patterns": pats,
        "levels": lv,
        # 20·50일선, RSI, MACD는 화면이 종가로 직접 계산한다(매일 올리는 파일 크기를 줄이려고). 200일선만 긴 과거가 필요해 넣는다.
        "chart": {"t": t, "o": ser(df.open), "h": ser(h), "l": ser(l), "c": ser(c), "v": [int(z) for z in v.values[tail]], "ma200": ser(ma200)},
        "ai": None,
    }
    out["view"] = make_view_model(out, mdl, lv, price, a)
    # 미너비니 SEPA 점검(하나의 스타일 — 판정자·사요 담당이 참고, 표본 밖 성적은 db/sepa_validation.json)
    rs_ = frow.get("rs_rating", np.nan)
    try:
        out["sepa"] = MV.sepa_now(df, rs_rating=None if pd.isna(rs_) else float(rs_), mkt=(mkt or {}).get("turn"))
    except Exception as e:
        out["sepa"] = {"ok": False, "why": f"계산 실패: {e!r}"}
    return out


def apply_ai(res):
    """AI 판정이 신선하면 화면 맨 위(view)를 AI 판정으로 바꾼다."""
    ai = res.get("ai")
    if not ai or not ai.get("final"): return res
    try:
        age = (dt.date.fromisoformat(res["asof"]) - dt.date.fromisoformat(ai["basis_date"])).days
    except Exception:
        age = 99
    if age > AI_FRESH_DAYS:
        res["view"]["ai_note"] = f"AI 판정({ai.get('date')})이 오래되어 모델 판정을 보여 줍니다."
        return res
    f = ai["final"]
    model_view = res["view"]   # 모델 화면 판정(엇갈림 '올림'에 씀)
    if VIEW_SOURCE == "model":
        model_view["ai_opinion"] = {"verdict": f["verdict"], "confidence": f.get("confidence"), "date": ai.get("date"),
                                    "headline": f.get("headline") or f.get("summary"), "levels": f.get("levels")}
        return res
    res["view"] = {"src": "ai", "verdict": f["verdict"], "confidence": f.get("confidence"), "headline": f.get("headline") or f.get("summary"),
                   "watch": f.get("watch") or [], "plan": f.get("plan") or [], "date": ai.get("date"), "phase_label": f.get("phase_label")}
    # AI 판정과 모델이 크게 엇갈릴 때(2026-12-02 판정 점검 — 선생님 "시장을 못 따라가는 듯"):
    # AI 매수 쪽 + 모델 1단계면 화면 판정을 관망으로 낮춘다. 모델은 매일(장중 임시 판정도) 다시 계산하므로 주 1회 AI 판정이 묵어도 이 낮춤은 그날그날 걸리고 풀린다.
    # 근거(표본 밖 2012~, 5거래일 간격, 20거래일 뒤 시장 대비): 판정자가 사는 꼴(추세 조건 7개 이상·스테이지 2·상승 추세) 가운데
    #   모델 1단계   = 앞(2023-10~2025-06) −0.64%·적중 43.4%(n 2,755) / 뒤(2025-07~) −0.78%·44.2%(n 2,819) / 전체 −0.24%·46.9%(n 17,605)
    #   같은 꼴 2단계 이상 = 앞 +0.42%·50.2% / 뒤 +1.20%·50.2% / 전체 +0.31%·50.7%. 15해 중 10해에서 1단계 쪽이 더 나빴다.
    #   2단계만 보면 앞 −0.43% / 뒤 +0.86%로 갈려서 경계를 1단계로 잡았다(aggregate.CONFLICT_DEC_DOWN).
    # 한계: 판정자 자신의 성적이 아니라 '판정자가 사는 꼴'로 대신 본 것(AI 판정 채점은 아직 20일치가 없음) — db/grades.json에 AI 20일 채점 60건이 쌓이면 다시 본다.
    AG.reconcile(res["view"], res.get("model"))
    # 올림(2026-12-02 선생님 "너가 권하는 순서대로" — 담당 B 제안 5-2의 1안): 판정자 관망·파는 쪽인데 모델 8단계 이상이면 화면은 모델 판정·모델 가격 계획.
    # 근거(표본 밖, 20거래일 시장 대비): '판정자가 사는 꼴이 아님 + 모델 8단계 이상' 전체 +0.65%(n 90,829)·앞 +0.65%(적중 49.4%)·뒤 +3.21%(60.6%).
    # 앞 기간 적중이 약해 AI 20일 채점 60건이 쌓이면 db/log의 cf로 다시 본다(MONTHLY 2-3). 판정자 원판정은 ai.final·db/judgments에 그대로.
    cf = res["view"].get("conflict") or {}
    if cf.get("kind") == "up":
        v = dict(model_view)
        v["ai_verdict"] = res["view"]["verdict"]; v["ai_headline"] = res["view"].get("headline")
        v["conflict"] = dict(cf, kind="up", note=f"판정자는 {cf['ai']}였지만 다각도 모델이 10단계 중 {cf['dec']}단계(시장보다 강할 쪽)라 모델 판정 {cf['model']}을 보여 줍니다. 모델이 8단계 아래로 내려가면 판정자 판정으로 돌아갑니다.")
        v["ai_date"] = ai.get("date")
        res["view"] = v
    return res


SECTOR_ETFS = [("XLK", "정보기술"), ("XLC", "커뮤니케이션"), ("XLY", "경기소비재"), ("XLF", "금융"), ("XLV", "헬스케어"), ("XLI", "산업재"),
               ("XLE", "에너지"), ("XLB", "소재"), ("XLP", "필수소비재"), ("XLU", "유틸리티"), ("XLRE", "부동산")]


def _ret(s, n):
    return r((s.iloc[-1] / s.iloc[-1 - n] - 1) * 100, 2) if len(s) > n else None


def write_sectors(px_dir, last_day):
    """S&P 500 섹터 ETF 11개 + SPY의 기간별 수익률(1일·1주·1개월·3개월·6개월·연초 이후·12개월)과 200일선 위치."""
    rows = []
    for e, ko in [("SPY", "S&P 500")] + SECTOR_ETFS:
        df = F.load_px(px_dir, e)
        if df is None or df.empty: continue
        s = df.close[df.index <= last_day].dropna()
        if len(s) < 30: continue
        prev = s[s.index.year < s.index[-1].year]
        rows.append({"etf": e, "s": ko, "px": r(s.iloc[-1], 2), "d1": _ret(s, 1), "w1": _ret(s, 5), "m1": _ret(s, 21), "m3": _ret(s, 63),
                     "m6": _ret(s, 126), "ytd": r((s.iloc[-1] / prev.iloc[-1] - 1) * 100, 2) if len(prev) else None, "y1": _ret(s, 252),
                     "above200": bool(len(s) >= 200 and s.iloc[-1] > s.rolling(200).mean().iloc[-1])})
    if len(rows) > 5:
        json.dump({"asof": str(last_day.date()), "list": rows}, open(os.path.join(ROOT, "data", "sectors.json"), "w"), ensure_ascii=False, separators=(",", ":"))


def hilo52(df):
    """52주(252거래일) 종가 기준 신고가·신저가와 거리(섹터 흐름 탭용)."""
    try:
        c = df.close.dropna().iloc[-252:]
        if len(c) < 120: return {}
        hi, lo, now = float(c.max()), float(c.min()), float(c.iloc[-1])
        out = {"h52": r((now / hi - 1) * 100, 1), "l52": r((now / lo - 1) * 100, 1)}
        if now >= hi: out["nh"] = 1
        if now <= lo: out["nl"] = 1
        return out
    except Exception:
        return {}


def market_state(m, px_dir):
    last = m.iloc[-1]
    st = state4(float(last.spy_r12), float(last.spy_r1))
    return {"state": st, "r12": r(last.spy_r12 * 100, 1), "r1": r(last.spy_r1 * 100, 1), "above200": bool(last.spy_d200 > 0),
            "breadth200": r(last.br200 * 100, 0), "vix": r(last.vix, 1), "dist25": r(last.dist25, 0), "asof": str(m.index[-1].date())}


def run(px_dir, only=None, log=True, daily=False, intraday=False):
    """daily=True: 특징·순위·시장 폭은 전 종목으로 계산하고, 파일도 전 종목(S&P 500 + 상위 100 + 요청 종목)에 쓴다.
    2026-12-02 03:44 선생님 "기술적 분석은 s&P500안의 기업 다 실시간으로 챙겨줘" — 예전엔 상위 100 + 요청 종목만 써서 상위 100 밖 종목 파일이 주간 전체 갱신까지 묵었다(BE 11/27).
    장중(intraday=True)도 같은 범위라 data/intraday.json이 전 종목을 담는다. 사요? 마요?(AI 판정)는 범위를 넓히지 않는다(이미 있는 ai 칸만 다시 붙임)."""
    uni = json.load(open(os.path.join(ROOT, "db", "universe.json")))["list"]
    if daily:
        only = [x["t"] for x in uni]
        d, m = F.build(px_dir, uni, dates="last:5", min_bars=60)
        if not intraday:   # 가격 신선도 검사(12/1 장중 판 사고, O-hq-시세판정점검): 마지막 봉 = 마지막으로 끝난 미국 거래일이어야 쓴다
            import us_session
            want, got = us_session.last_session(), d.date.max().date()
            if got != want:
                raise SystemExit(f"기준일 {got} ≠ 마지막으로 끝난 미국 거래일 {want} — 판정 파일을 쓰지 않음(예비 실행이 다시 함)")
        sel = [x for x in uni if x["t"] in set(only)]
        return _finish(px_dir, uni, sel, d, m, log=log, partial=True, intraday=intraday, full=True)
    sel = [x for x in uni if (not only or x["t"] in only)]
    # 특징값: 시장 폭 계산은 S&P 500 전체로 하므로 전 종목 목록을 넘기되 계산은 선택 종목만
    d, m = F.build(px_dir, uni, dates="last:5", min_bars=60) if not only else build_subset(px_dir, uni, sel)
    return _finish(px_dir, uni, sel, d, m, log=log, partial=bool(only), full=not only)


def too_old(last, day):
    """마지막 봉이 기준일보다 평일 STALE_BD일 넘게 늦었나(상장 폐지·수집 끊김). 봉이 없어도 True."""
    return last is None or np.busday_count(last, day) > STALE_BD


def file_asof(t):
    try:
        with open(os.path.join(ROOT, "data", "t", f"{t}.json")) as f:
            return json.load(f)["asof"]
    except (OSError, ValueError, KeyError):
        return None


def merge_index(old, new, dropped, day, asof_of=file_asof, keep=None):
    """지난 목록에 이번에 계산한 줄을 덮는다. 이번에 계산되지 않아 남는 줄은 그 종목 기준일을 보고
    너무 늦으면 빼고(dropped에 더함), 조금 늦으면 old=<기준일>을 단다 — old가 있는 줄은 매수·매도 순위에 올리지 않는다.
    keep: 지금 종목 명단(티커 묶음). 명단에서 빠진 종목의 지난 줄은 바로 지운다(12/25: 잘못 들어왔다 뺀 티커 E·G 등이 며칠 더 남던 것)."""
    new_t, gone, out = {x["t"]: x for x in new}, {x["t"] for x in dropped}, []
    for x in old:
        if x["t"] in gone or (keep is not None and x["t"] not in keep):
            continue
        if x["t"] in new_t:
            out.append(new_t.pop(x["t"])); continue
        a = asof_of(x["t"])
        if too_old(a, day):
            dropped.append({"t": x["t"], "asof": a}); continue
        x = {k: v for k, v in x.items() if k != "old"}
        out.append(dict(x, old=a) if a < str(day) else x)
    return out + list(new_t.values())


def _finish(px_dir, uni, sel, d, m, log=True, partial=False, intraday=False, full=None):
    """full: 전 종목 판인지(부르는 쪽이 명시 — run의 daily 판·티커 없는 판 True, 요청 종목만 False). None이면 not partial.
    참고 표시(ref)는 full일 때만 새로 계산하고, 아니면 지난 ref 중 기준일·버전·판정 상태·마지막 봉이 맞는 것만 이어 쓴다(종목 수로 추정하지 않음).
    intraday=True(장중 임시 판정, tools/intraday.py): 같은 계산을 하되 data/intraday.json 한 장만 쓰고 종목 파일·index·TOP10·기록(db/log)·주봉 파일은 건드리지 않는다."""
    models, meta = M.load()
    AUTO = {x["t"] for x in uni if x.get("auto")}
    imp = meta["importance"]["up20"]["feature"]
    for tg in M.TGT:
        d["p_" + tg] = models[tg].predict(d[M.FEATS])
    last_day = d.date.max()
    today = d[d.date == last_day].set_index("t")
    contrib = models["up20"].predict(today[M.FEATS], pred_contrib=True)
    contrib = {t: contrib[i] for i, t in enumerate(today.index)}
    ranks = today[M.FEATS].rank(pct=True)
    qs = meta["calibration"]["up20"].get("qs")
    def feat_list(tk):
        c = contrib[tk][:-1]; fr = today.loc[tk]; rk = ranks.loc[tk]
        rows = [[k, r(fr[k], 4), round(float(v), 4), r(rk[k], 3)] for k, v in zip(M.FEATS, c)]
        rows.sort(key=lambda z: -abs(z[2]))
        return rows[:40]
    mkt = market_state(m, px_dir)
    # 시장 꼭지·바닥 점검(미너비니·오닐) — 주도주 = 시총 상위 100 중 RS 등급 90 이상(없으면 상위 10)
    try:
        top_i, bot_i = MV.market_scores(m)
        tops = {x["t"] for x in uni if x.get("top100")}
        lead = today[today.index.isin(tops)].sort_values("rs_rating", ascending=False)
        L = lead[lead.rs_rating >= 90]
        if len(L) < 5: L = today[today.index.isin([x["t"] for x in sorted([u for u in uni if u.get("top100")], key=lambda u: u.get("rank") or 999)[:10]])]
        leaders = [{"t": t_, "rs": r(row.rs_rating, 0), "below50": bool(row.d50 < 0)} for t_, row in L.head(15).iterrows()]
        mkt["turn"] = MV.market_now(m, top_i, bot_i, leaders)
        core_rs = today[~today.index.isin(AUTO)].rs_raw   # 자동 차트 종목(auto)은 분포에서 뺀다
        if len(core_rs) > 300 and not intraday:   # 전 종목으로 계산한 날만 RS 분포를 남긴다(요청 종목 하나 다시 계산할 때 RS 등급을 매기려고)
            try:   # 석스 Fab·주도주 준비(O-picker-주도주준비도, prereg core/factors/fab) — 사실 숫자·명단·FTD 두 판 + 그림자. 실패해도 맥박은 그대로
                import fab as FAB
                import sectors as SEC
                def _cl(t_):
                    x_ = SEC.load_px(px_dir, t_)   # 종가만 읽는다(값은 F.load_px의 close와 같음)
                    return None if x_ is None else x_["close"]
                mkt["turn"]["fab"] = FAB.attach(mkt["turn"], _cl, uni, str(last_day.date()))
            except Exception as e:
                print("석스 Fab 계산 실패 — 맥박의 '주도주 준비' 칸만 빠짐", repr(e)[:200])
            json.dump({"asof": str(last_day.date()), "rs_q": [r(z, 5) for z in np.nanquantile(core_rs, np.linspace(0, 1, 201))],
                       "lead50": r(m.lead50.iloc[-1], 4), "lead_bo": r(m.lead_bo.iloc[-1], 4), "near_hi_share": r(m.near_hi_share.iloc[-1], 4), "turn": mkt["turn"]},
                      open(os.path.join(ROOT, "data", "market_turn.json"), "w"), ensure_ascii=False, indent=1)
    except Exception as e:
        print("시장 꼭지·바닥 계산 실패", repr(e))
    secs = {}
    for e in ["XLK", "XLF", "XLV", "XLY", "XLP", "XLE", "XLI", "XLB", "XLU", "XLRE", "XLC"]:
        df = F.load_px(px_dir, e)
        if df is None: continue
        s = df.close
        secs[e] = {"above200": bool(s.iloc[-1] > s.rolling(200).mean().iloc[-1]), "r6": float(s.iloc[-1] / s.iloc[-127] - 1),
                   "r1": float(s.iloc[-1] / s.iloc[-22] - 1), "r12": float(s.iloc[-1] / s.iloc[-253] - 1)}
    if not intraday:
        try:   # 섹터 흐름 탭(12/2 선생님 "S&P 500 섹터별 수익률 한눈에") → data/sectors.json, 코드·토큰 0
            import sectors as SEC
            SEC.build(px_dir)
        except Exception as e:
            print("섹터 수익률 계산 실패", repr(e))
    os.makedirs(os.path.join(ROOT, "data", "t"), exist_ok=True)
    index, snap, live_rows, dropped = [], [], [], []
    xreg, xrows, xpcl = XS.registry(), {}, {}   # xpcl: 시장 문맥 그림자(panic_rebound_loser)용 최근 종가 — 비자동 종목만 320봉(약 1.3MB)
    # 변곡점 '참고(검증 미달)' 표시(ref) — 등록부 ref_display가 on일 때만. 비자동 종목 최근 XR.REF_BARS봉 OHLCV(약 9MB)를 모아 끝에서 한 번 계산.
    # 결과는 종목 파일 'ref'·index 줄 'rf' 칸에만(xsig·콜·점수·순위·기록과 따로). 꺼져 있으면 아무것도 안 모으고 안 씀.
    xr_on, xohl, xr_old = False, {}, {}
    try:   # 등록부 구조 오류 등으로 설정을 못 읽으면 참고 표시만 끔(기존 계산은 그대로 — 아스트라 검증 must_fix 2)
        xr_on = XR is not None and not intraday and bool(XR.config(xreg))
    except Exception as e:
        print("참고 표시 설정 실패 — 참고 표시만 끔", repr(e)[:200])
    try:
        spy_px = F.load_px(px_dir, "SPY")
    except Exception:
        spy_px = None
    for x in sel:
        tk = x["t"]
        df = F.load_px(px_dir, tk)
        if df is not None: df = df[df.index <= last_day]
        # 12/10 전략실 판정(Picker 묵은 종목 AES·TECH — 상장 폐지): 마지막 봉이 기준일보다 평일 STALE_BD일 넘게 늦으면
        # 목록·TOP10·기록에서 뺀다(묵은 값으로 오늘 판정을 내지 않음). 뺀 종목과 그 기준일은 index.json dropped_stale에.
        # 12/24: 이 검사가 'today에 없으면 건너뜀' 뒤에 있어, 상장 폐지된 AES·TECH가 뺀 목록에 못 들고 지난 index 줄로 되살아났다 → 앞으로 옮김.
        if too_old(df.index[-1].date() if df is not None and len(df) else None, last_day.date()):
            dropped.append({"t": tk, "asof": str(df.index[-1].date()) if df is not None and len(df) else None})
            continue
        if tk not in today.index: continue   # 하루~STALE_BD일 늦음 — merge_index가 지난 줄에 old(그 종목 기준일)를 달아 순위에서 뺀다
        try:
            res = analyze(x, df, today.loc[tk], contrib[tk], meta, mkt, secs, imp)
            res["model"]["feats"] = feat_list(tk)
            if qs:
                res["model"]["pct"] = round(float(np.searchsorted(qs, today.loc[tk]["p_up20"]) + 1) / (len(qs) + 1) * 100, 1)
            res["model"]["tail"] = meta["calibration"]["up20"].get("tail")
        except Exception as e:
            print("실패", tk, repr(e)); continue
        p = os.path.join(ROOT, "data", "t", f"{tk}.json")
        if os.path.exists(p):
            try:
                old = json.load(open(p))
                if old.get("ai"): res["ai"] = old["ai"]
                if xr_on and old.get("ref"): xr_old[tk] = old["ref"]   # 전 종목 판이 아닐 때(요청 종목 하나 등)만, 맞는 것만 이어 씀(XR.reuse)
            except Exception:
                pass
        res = apply_ai(res)
        try:   # 검증된 보조 신호(그림자·표시) — 백테스트와 같은 수식. 실패해도 판정은 그대로
            res["xsig"] = XS.compute(df, spy_px[spy_px.index <= last_day] if spy_px is not None else None, xreg)
            if not res.get("auto"): xrows[tk] = res["xsig"]
        except Exception as e:
            print("보조 신호 실패", tk, repr(e))
        if xr_on and not res.get("auto"):   # 참고 표시용 OHLCV — 기준일 이하(df는 위에서 자름), 최근 XR.REF_BARS봉
            try:
                xohl[tk] = XS.to_tv(df).iloc[-XR.REF_BARS:]
            except Exception as e:
                print("참고 표시 자료 실패", tk, repr(e))
        if not res.get("auto") and not intraday:   # 변곡점 그림자용 종가 — 기준일 이하로 자르고 300봉·묵은 종목 규칙은 검사와 같은 XS.panic_pick 한 곳
            try:
                pc_ = XS.panic_pick(df["close"], last_day, STALE_BD)
                if pc_ is not None: xpcl[tk] = pc_
            except Exception as e:
                print("변곡점 그림자 종가 실패", tk, repr(e))
        vw = res["view"]
        if intraday:
            # 화면 판정이 AI면 가격선도 AI 최종 가격선(TOP10·종가 판정과 같게) — 12/02 고침
            lv = ((res.get("ai") or {}).get("final") or {}).get("levels") if vw["src"] == "ai" else None
            lv = lv or res["levels"]
            live_rows.append({"t": tk, "v": vw["verdict"], "src": vw["src"], "mv": res["model"]["verdict"], "d": res["model"]["dec_up"],
                              "pct": res["model"].get("pct"), "p": vw.get("phase_label") or res["phase"], "pr": res["price"], "c": res["chg1d"],
                              "buy": lv.get("buy"), "stop": lv.get("stop"), "sell": lv.get("sell"),
                              "rsi": round(res["trend"]["rsi14"], 1) if res["trend"].get("rsi14") is not None else None,
                              "atr": round(res["trend"]["atr14"], 2) if res["trend"].get("atr14") is not None else None,
                              **({"cf": vw["conflict"]["kind"], "av": vw["conflict"]["ai"]} if vw.get("conflict") else {}),
                              **({"sv": res["sepa"]["verdict"]} if (res.get("sepa") or {}).get("ok") else {}),
                              **({"xs": XS.shown_on(res.get("xsig"))} if XS.shown_on(res.get("xsig")) else {})})
            continue
        json.dump(res, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
        KEY = ("52주 신고가", "52주 신저가", "200일선", "골든크로스", "데드크로스", "돌파", "이탈", "거래량 2배")
        recent_sig = [p_["name"] for p_ in res["patterns"] if p_["kind"] != "캔들" and p_["date"] >= str(df.index[-3].date())
                      and any(k in p_["name"] for k in KEY) and "MACD" not in p_["name"] and "볼린저" not in p_["name"] and "스토캐스틱" not in p_["name"]][:2]
        index.append({"t": tk, "n": res["name"], "s": res["sector"], "v": vw["verdict"], "src": vw["src"], "p": res["phase"],
                      "c": res["chg1d"], "r1": res["stock_state"]["r1"], "d2": res["trend"]["dist200"], "pr": res["price"],
                      "pct": res["model"].get("pct"), "sig": recent_sig, "mv": res["model"]["verdict"],
                      **hilo52(df),
                      "top": res["top100"], "rk": res["rank"], "ai": bool(res["ai"]), "d": res["model"]["dec_up"],
                      **({"auto": True} if res.get("auto") else {}),
                      **({"xs": XS.shown_on(res.get("xsig"))} if XS.shown_on(res.get("xsig")) else {}),
                      **({"cf": vw["conflict"]["kind"], "av": vw["conflict"]["ai"]} if vw.get("conflict") else {}),
                      **({"rs": res["sepa"].get("rs_rating"), "tt": res["sepa"]["tt_pass"], "st": res["sepa"]["stage"], "sv": res["sepa"]["verdict"]} if (res.get("sepa") or {}).get("ok") else {})})
        if res.get("auto"):   # 자동 차트 종목은 채점 기록(db/log)에 넣지 않는다(모델 성적표는 S&P 500·상위 100 기준 그대로)
            continue
        snap.append({"t": tk, "close": res["price"], "verdict": res["model"]["verdict"], "view": vw["verdict"], "src": vw["src"],
                     "p_up": res["model"]["p_up"], "p_bottom": res["model"]["p_bottom"], "p_top": res["model"]["p_top"],
                     "dec": res["model"]["dec_up"], "phase": res["phase"], "atr": res["trend"]["atr14"],
                     **({"cf": vw["conflict"]["kind"], "ai_view": vw["conflict"]["ai"]} if vw.get("conflict") else {}),   # 엇갈림 규칙을 나중에 채점하려고 남김
                     "buy": res["levels"]["buy"], "stop": res["levels"]["stop"], "sell": res["levels"]["sell"]})
    if intraday:
        return live_rows, mkt, str(last_day.date())
    if xr_on:
        try:
            _ref_attach(px_dir, uni, xohl, xr_old, index, spy_px, last_day, xreg, full=(not partial) if full is None else bool(full))
        except Exception as e:   # 어떤 실패도 기존 index·기록·TOP10 쓰기를 막지 않음
            print("참고 표시 실패", repr(e)[:200])
    xohl = None
    ip = os.path.join(ROOT, "data", "index.json")
    if partial and os.path.exists(ip):
        old_ix = json.load(open(ip))
        merged = merge_index(old_ix["list"], index, dropped, last_day.date(), keep={x["t"] for x in uni})
        ix = {"asof": str(last_day.date()), "market": mkt, "model": meta["version"], "list": merged, "full_asof": old_ix.get("full_asof", old_ix["asof"])}
    else:
        ix = {"asof": str(last_day.date()), "market": mkt, "model": meta["version"], "list": index, "full_asof": str(last_day.date())}
    if dropped:
        ix["dropped_stale"] = dropped
        print("묵은 종목 뺌(기준일보다 평일 %d일 넘게 늦음):" % STALE_BD, ", ".join(f"{x['t']}({x['asof']})" for x in dropped))
    if len(index) > 20:
        json.dump(ix, open(ip, "w"), ensure_ascii=False, separators=(",", ":"))
        try:  # 오늘의 TOP10(기술 지표만, 코드로) → data/top10.json
            import top10
            print("오늘의 TOP10(종가 기준):", top10.build()["picks_close"])
        except Exception as e:
            print("TOP10 실패", repr(e))
        if log and len(xrows) > 300:   # 보조 신호 그림자·표시 기록(실시간 채점용, chart/XSIG.md) — 전 종목 판만
            xex, xmk = {}, {}
            try:   # 변곡점 회차 그림자 panic_rebound_loser — ^VIX·전 종목 시장 폭이 필요해 하루 한 번 여기서(기록만, 화면 0 — chart/TURNPTS.md 10절)
                # 종가·VIX는 함수 안에서 기준일(last_day) 이하로 자르고, 결과 날짜 ≠ 기준일·VIX/시장 폭 결손이면 state null + reason,
                # shadow_start 전이면 None(기록 안 함). 실패해도 log_day가 같은 기준일의 기존 정상 기록을 지우지 않는다.
                vx_ = F.load_px(px_dir, "^VIX")   # 원 날짜 그대로(백테스트 turnpts와 같게 — m.vix는 SPY 날짜로 메운 값)
                r_ = XS.panic_shadow_day(xpcl, vx_.close if vx_ is not None else None, last_day, xreg)
                if r_ is not None:
                    xex[XS.PANIC_ID], xmk[XS.PANIC_ID] = r_
            except Exception as e:
                print("변곡점 그림자 계산 실패", repr(e))
                if XS.panic_active(last_day, xreg):
                    xmk[XS.PANIC_ID] = XS.panic_missing(last_day, "error", err=repr(e)[:200])
            try:
                XS.log_day(str(last_day.date()), xrows, extra=xex, mkt=xmk)
            except Exception as e:
                print("보조 신호 기록 실패", repr(e))
        if log:
            os.makedirs(os.path.join(ROOT, "db", "log"), exist_ok=True)
            lp = os.path.join(ROOT, "db", "log", f"{last_day.date()}.json")
            if partial and os.path.exists(lp):  # 같은 날 전체 기록이 이미 있으면 덮지 않고 합친다
                prev = {x["t"]: x for x in json.load(open(lp))["rows"]}
                prev.update({x["t"]: x for x in snap}); snap = list(prev.values())
            json.dump({"date": str(last_day.date()), "model": meta["version"], "market": mkt, "rows": snap},
                      open(os.path.join(ROOT, "db", "log", f"{last_day.date()}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    if not partial or len(sel) <= 20:
        import history
        history.write_all(px_dir, [x["t"] for x in index])
    else:   # 매일 판: 주봉·월봉 파일(data/h)이 아직 없는 자동 차트 종목만 바로 씀(나머지는 주간 전체 갱신 때)
        miss = [x["t"] for x in index if x.get("auto") and not os.path.exists(os.path.join(ROOT, "data", "h", f"{x['t']}.json"))]
        if miss:
            try:
                import history
                history.write_all(px_dir, miss)
                print("자동 차트 종목 주봉·월봉 새로 씀:", len(miss))
            except Exception as e:
                print("자동 차트 종목 주봉·월봉 실패", repr(e))
    print("완료", len(index), "기준일", last_day.date(), "시장", mkt)
    return index


def _write_json_atomic(p, obj):
    """같은 폴더 임시 파일에 끝까지 쓴 뒤 os.replace로 바꿔 넣는다 — 쓰는 도중 실패해도 원본 파일은 그대로(아스트라 검증 must_fix 2).
    실패하면 임시 파일을 지우고 예외를 다시 던진다."""
    import tempfile
    dd = os.path.dirname(os.path.abspath(p))
    fd, tmp = tempfile.mkstemp(prefix="." + os.path.basename(p) + ".", suffix=".tmp", dir=dd)
    try:
        with os.fdopen(fd, "w") as fh:
            json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, p)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _ref_attach(px_dir, uni, xohl, xr_old, index, spy_px, last_day, xreg, full):
    """변곡점 '참고(검증 미달)' 표시 — 종목 파일에 'ref', index 줄에 'rf'만 더한다(다른 칸은 건드리지 않음 — tests/ref_isolation.py·ref_onoff.py).
    full(전 종목 판, 부르는 쪽이 명시): XR.day로 새로 계산. 자료가 모자라면(종목 수 < XR.REF_MIN_N·SPY/VIX 결손) 그날 표시는 비고 지난 ref를 되살리지 않는다.
    full 아님(요청 종목만): 지난 ref 중 기준일 = 오늘 기준일·버전 = 등록부·판정 상태 허용·종목 마지막 봉 = 기준일인 것만 XR.reuse로 이어 씀, 안 맞으면 ref·rf 함께 비움.
    종목 파일은 새로 쓴 판정(ref 없음) 위에 원자 쓰기로 ref를 더하고, 바꿔 넣기에 성공한 줄에만 rf를 단다. 실패하면 그날 참고 표시만 빔."""
    import time as _t
    t0 = _t.time()
    try:
        if full:
            vx = F.load_px(px_dir, "^VIX")
            spy = XS.to_tv(spy_px) if spy_px is not None else None
            refs, info = XR.day(xohl, spy, vx.close if vx is not None else None,
                                {x["t"]: x.get("sector", "?") for x in uni}, last_day, xreg)
            print("참고 표시:", len(refs), "종목", {k: sum(1 for r in refs.values() if r.get(k)) for k in info["kinds"]},
                  "결손" if info["miss"] else "", info["miss"] or "", "실패" if info["err"] else "", info["err"] or "", f"{_t.time() - t0:.1f}초")
        else:
            refs = {}
            for t, r in xr_old.items():
                d_ = xohl.get(t)
                r2 = XR.reuse(r, last_day, d_.index[-1] if d_ is not None and len(d_) else None, xreg)
                if r2:
                    refs[t] = r2
            print("참고 표시(요청 종목만): 지난 표시", len(xr_old), "중 이어 씀", len(refs))
    except Exception as e:
        print("참고 표시 계산 실패", repr(e)); return
    for row in index:
        r = refs.get(row["t"])
        if not r:
            continue
        p = os.path.join(ROOT, "data", "t", f"{row['t']}.json")
        try:
            res = json.load(open(p))
            res["ref"] = r
            _write_json_atomic(p, res)
        except Exception as e:
            print("참고 표시 쓰기 실패", row["t"], repr(e)); continue
        f = XR.rf(r)
        if f: row["rf"] = f


def build_subset(px_dir, uni, sel):
    """일부 종목만 다시 계산할 때: 시장 폭은 전체로, 특징은 선택 종목만."""
    sp = [x["t"] for x in uni if x.get("sp500")]
    m, secs = F.market_frame(px_dir, sp)
    rows = []
    sel_dates = m.index[-5:]
    for x in sel:
        df = F.load_px(px_dir, x["t"])
        if df is None or len(df) < 60: continue
        f = F.stock_features(df, m, secs.get(x.get("etf")), last=len(sel_dates))
        f = f[f.index.isin(sel_dates)]; f.insert(0, "t", x["t"]); rows.append(f)
    d = pd.concat(rows); d.index.name = "date"; d = d.reset_index()
    # 순위 특징은 전 종목 기준이어야 하므로 직전 index.json 계산값이 없으면 0.5로 둔다
    for k in ("rk_r12_1", "rk_r21", "rk_rs3"): d[k] = 0.5
    # RS 등급·시장 꼭지/바닥은 마지막 전 종목 계산(data/market_turn.json)의 분포·주도주 비율로
    try:
        store = json.load(open(os.path.join(ROOT, "data", "market_turn.json")))
    except Exception:
        store = {}
    MV.subset_fill(d, m, store)
    num = [c for c in d.columns if c not in ("t", "date")]
    d[num] = d[num].astype("float32")
    return d, m


def _steal():
    """서버가 옆 가상 서버에 CPU를 빼앗긴 시간(초, 리눅스만). 읽지 못하면 None."""
    try:
        with open("/proc/stat") as f: return int(f.readline().split()[8]) / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError, AttributeError): return None


if __name__ == "__main__":
    import time
    t0, s0 = time.time(), _steal(); px = sys.argv[1]
    try:
        if "--daily" in sys.argv: run(px, daily=True)
        else: run(px, sys.argv[2:] or None)
    finally:   # 12/24: 계산이 느려지면(서버 CPU 몫이 바닥나면) 기록에서 바로 보이게
        w, s1 = time.time() - t0, _steal()
        print(f"걸린 시간 {w:.0f}초 · CPU {time.process_time():.0f}초" + (f" · 빼앗긴 CPU {s1 - s0:.0f}초" if s0 is not None and s1 is not None else ""), flush=True)
