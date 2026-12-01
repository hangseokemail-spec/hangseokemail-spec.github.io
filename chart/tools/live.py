"""지금 가격(15~30분 지연): 시총 상위 100 + 요청 종목 + SPY의 최신 가격을 data/live.json에 쓴다.
판정은 바꾸지 않는다(판정은 하루 한 번 종가로). 화면 맨 위·가격 사다리·보드 칸에 '지금 가격'으로만 보인다.
사용: python3 live.py   → 가격이 바뀌었으면 data/live.json을 쓰고 '변경' 출력, 그대로면 '변경 없음'
"""
import os, sys, json, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
UA = {"User-Agent": "Mozilla/5.0"}


def quote(t):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(t)}?range=1d&interval=5m"
    for i in range(3):
        try:
            m = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20))["chart"]["result"][0]["meta"]
            p, prev, ts = m.get("regularMarketPrice"), m.get("chartPreviousClose") or m.get("previousClose"), m.get("regularMarketTime")
            if p is None or ts is None: return t, None
            # [지금 가격, 등락%, 시각(유닉스), 오늘 거래량(지금까지) — 화면이 피벗 돌파 거래량을 가늠할 때 씀]
            return t, [round(float(p), 2), round((p / prev - 1) * 100, 2) if prev else None, int(ts), int(m.get("regularMarketVolume") or 0)]
        except Exception:
            time.sleep(1 + i)
    return t, None


def main():
    uni = json.load(open(os.path.join(ROOT, "db", "universe.json")))["list"]
    watch = set(json.load(open(os.path.join(ROOT, "db", "watch.json")))["tickers"])
    tickers = ["SPY"] + [x["t"] for x in uni if x.get("top100") or x["t"] in watch]
    try:   # 오늘의 TOP10이 S&P 500까지 보므로 후보 종목 가격도(12/02)
        T = json.load(open(os.path.join(ROOT, "data", "top10.json")))
        tickers += [z["t"] for z in T.get("pool", [])[:60] if z["t"] not in tickers]
    except Exception:
        pass
    with ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(quote, tickers))
    import toss_check   # 야후가 못 준 종목만 토스증권 장중 값으로(없으면 그대로)
    res, from_toss = toss_check.live(res, tickers)
    q = {t: v for t, v in res.items() if v}
    p = os.path.join(ROOT, "data", "live.json")
    old = json.load(open(p))["q"] if os.path.exists(p) else {}
    if old and all(old.get(t, [None])[0] == v[0] for t, v in q.items()):
        print("변경 없음"); return
    out = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "note": "야후 시세, 15~30분 지연 가능. 판정은 종가 기준 하루 한 번." + (f" 일부({len(from_toss)}종목)는 토스증권." if from_toss else ""), "q": q}
    json.dump(out, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
    print("변경", len(q))


if __name__ == "__main__":
    main()
