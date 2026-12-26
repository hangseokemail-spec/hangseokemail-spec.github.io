"""섹터 흐름 탭 자료(12/2 선생님 요청) — 코드만, 토큰 0. 서버 작업 chart-sectors가 chart-daily 뒤에 돈다.

  python sectors.py <시세 캐시 폴더>
  → data/sectors.json : SPY + 섹터 ETF 11개의 1일·1주·1개월·3개월·6개월·연초 이후·1년 수익률, 200일선 대비 %
  → data/hilo.json    : 종목별 52주(252거래일, 종가 기준) 고점·저점 대비 %, 신고가(nh)·신저가(nl), 기간 수익률(r)
시세는 chart-daily(fetch.py)가 받아 둔 캐시만 읽는다(새로 받지 않음). 가벼운 작업(작은 자리, mem_mb 90).
"""
import json, os, sys
import pandas as pd


def load_px(px_dir, t):
    """chart-daily 캐시 CSV(ts·adjclose) 읽기 — signals.load_csv와 같은 규칙(수정주가), talib 없이."""
    p = os.path.join(px_dir, t.replace("^", "") + ".csv")
    if not os.path.exists(p): return None
    try:
        df = pd.read_csv(p, usecols=lambda c: c in ("ts", "adjclose"))   # 쓰는 칸만 읽는다(12/24)
    except Exception:
        return None
    if "ts" not in df or "adjclose" not in df: return None
    df["date"] = pd.to_datetime(df.ts, unit="s").dt.normalize()
    df = df.drop_duplicates("date").set_index("date").sort_index()
    df["close"] = df.adjclose
    return df[["close"]].astype(float)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SECTOR_ETFS = [("XLK", "정보기술"), ("XLC", "커뮤니케이션"), ("XLY", "경기소비재"), ("XLF", "금융"), ("XLV", "헬스케어"), ("XLI", "산업재"),
               ("XLE", "에너지"), ("XLB", "소재"), ("XLP", "필수소비재"), ("XLU", "유틸리티"), ("XLRE", "부동산")]


def r(x, n=2):
    return None if x is None or x != x else round(float(x), n)


def ret(s, n):
    return r((s.iloc[-1] / s.iloc[-1 - n] - 1) * 100) if len(s) > n else None


def sectors(px_dir):
    rows, asof = [], None
    for e, ko in [("SPY", "S&P 500")] + SECTOR_ETFS:
        df = load_px(px_dir, e)
        if df is None or df.empty: continue
        s = df.close.dropna()
        if len(s) < 30: continue
        asof = max(asof or s.index[-1], s.index[-1])
        prev = s[s.index.year < s.index[-1].year]
        ma = s.rolling(200).mean().iloc[-1] if len(s) >= 200 else None
        rows.append({"etf": e, "s": ko, "px": r(s.iloc[-1]), "d1": ret(s, 1), "w1": ret(s, 5), "m1": ret(s, 21), "m3": ret(s, 63),
                     "m6": ret(s, 126), "ytd": r((s.iloc[-1] / prev.iloc[-1] - 1) * 100) if len(prev) else None, "y1": ret(s, 252),
                     "d200": r((s.iloc[-1] / ma - 1) * 100, 1) if ma else None, "above200": bool(ma and s.iloc[-1] > ma)})
    return {"asof": str(asof.date()) if asof is not None else None, "list": rows}


def hilo(px_dir):
    uni = json.load(open(os.path.join(ROOT, "db", "universe.json")))["list"]
    out, last, asof = {}, {}, None
    for u in uni:
        df = load_px(px_dir, u["t"])
        if df is None or df.empty: continue
        c = df.close.dropna().iloc[-252:]
        if len(c) < 120: continue
        asof = max(asof or c.index[-1], c.index[-1])
        hi, lo, now = float(c.max()), float(c.min()), float(c.iloc[-1])
        x = {"h": r((now / hi - 1) * 100, 1), "l": r((now / lo - 1) * 100, 1)}
        a = df.close.dropna()   # 기간 수익률(세부 산업을 기간 단추대로 줄 세우려고 — 12/2 선생님)
        prev = a[a.index.year < a.index[-1].year]
        x["r"] = {"d1": ret(a, 1), "w1": ret(a, 5), "m1": ret(a, 21), "m3": ret(a, 63), "m6": ret(a, 126),
                  "ytd": r((a.iloc[-1] / prev.iloc[-1] - 1) * 100) if len(prev) else None, "y1": ret(a, 252)}
        if now >= hi: x["nh"] = 1
        if now <= lo: x["nl"] = 1
        out[u["t"]], last[u["t"]] = x, c.index[-1]
    out = {t: x for t, x in out.items() if last[t] == asof}   # 시세가 늦은 종목은 뺀다(12/24 상장 폐지된 TECH가 '오늘 52주 신고가'로 남음)
    return {"asof": str(asof.date()) if asof is not None else None, "list": out}


def put(name, d):
    """지금 파일보다 옛 기준일이면 쓰지 않는다(12/26 — 옛 시세 캐시를 가진 PC가 돌아 12/24 자료를 12/23으로 되돌림)."""
    p = os.path.join(ROOT, "data", name)
    try:
        cur = json.load(open(p)).get("asof") or ""
    except (OSError, ValueError):
        cur = ""
    if (d["asof"] or "") < cur:
        print(name, "그대로 둠 — 받은 시세가 더 옛것:", d["asof"], "<", cur)
        return False
    json.dump(d, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
    return True


def build(px_dir):
    S = sectors(px_dir)
    if len(S["list"]) > 5: put("sectors.json", S)
    H = hilo(px_dir)
    if len(H["list"]) > 100: put("hilo.json", H)
    print("섹터", len(S["list"]), "· 52주 고저", len(H["list"]), "·", S["asof"])
    return S, H


if __name__ == "__main__":
    build(sys.argv[1])
