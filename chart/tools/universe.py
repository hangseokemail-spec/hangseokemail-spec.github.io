"""분석 대상 종목 목록을 만든다: S&P 500 전 종목 + 미국 상장 시가총액 상위 100개 기업(외국 ADR 포함) + 사용자가 요청한 종목.
결과: chart/db/universe.json  {asof, list:[{t, name, sector(영문 GICS식), sector_ko, etf, sp500, top100, rank, mcap, watch}]}
사용: python3 universe.py [--offline]   (--offline: 나스닥 목록을 받지 않고 기존 top100 유지)
"""
import os, sys, csv, json, re, io, time, urllib.request, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "db")
UA = {"User-Agent": "Mozilla/5.0"}
SP_URL = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
NQ_URL = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=10000&offset=0&download=true"

SECTOR_ETF = {"Information Technology": "XLK", "Financials": "XLF", "Health Care": "XLV", "Consumer Discretionary": "XLY",
              "Consumer Staples": "XLP", "Energy": "XLE", "Industrials": "XLI", "Materials": "XLB", "Utilities": "XLU",
              "Real Estate": "XLRE", "Communication Services": "XLC"}
SECTOR_KO = {"Information Technology": "정보기술", "Financials": "금융", "Health Care": "헬스케어", "Consumer Discretionary": "경기소비재",
             "Consumer Staples": "필수소비재", "Energy": "에너지", "Industrials": "산업재", "Materials": "소재", "Utilities": "유틸리티",
             "Real Estate": "부동산", "Communication Services": "커뮤니케이션"}
NQ_SECTOR = {"Technology": "Information Technology", "Finance": "Financials", "Health Care": "Health Care", "Energy": "Energy",
             "Industrials": "Industrials", "Consumer Discretionary": "Consumer Discretionary", "Consumer Staples": "Consumer Staples",
             "Telecommunications": "Communication Services", "Utilities": "Utilities", "Real Estate": "Real Estate",
             "Basic Materials": "Materials"}
BAD = re.compile(r"notes? due|zones|%|warrant|preferred|debenture|\bunits?\b|\brights?\b|depositary shares representing|trust preferred", re.I)
CUT = re.compile(r"\s+(class [a-z]|common stock|capital stock|ordinary shares|american depositary|sponsored|registered|new york registry|ads\b|subordinate|depositary).*$", re.I)


def get(url, tries=3):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception as e:
            err = e; time.sleep(3 + 3 * i)
    raise err


def company_key(name):
    k = CUT.sub("", name).lower()
    k = re.sub(r"[^a-z0-9 ]", "", k)
    k = re.sub(r"\b(inc|corp|corporation|co|company|plc|ltd|limited|sa|ag|nv|se|the|holdings?|group)\b", "", k)
    return " ".join(k.split()[:3])


def load_sp500():
    p = os.path.join(DB, "sp500.csv")
    try:
        raw = get(SP_URL).decode("utf-8")
        rows = list(csv.DictReader(io.StringIO(raw)))
        if len(rows) > 480:
            open(p, "w").write(raw)
    except Exception as e:
        print("S&P 500 목록 갱신 실패(기존 파일 사용):", e)
    return {r["Symbol"].replace(".", "-"): r for r in csv.DictReader(open(p))}


def top100(sp):
    rows = json.loads(get(NQ_URL))["data"]["rows"]
    def mc(x):
        try: return float(x.get("marketCap") or 0)
        except Exception: return 0.0
    def dv(x):
        try: return float(x["lastsale"].replace("$", "").replace(",", "")) * float(x["volume"] or 0)
        except Exception: return 0.0
    rows = [x for x in rows if mc(x) > 0 and not BAD.search(x["name"]) and "^" not in x["symbol"]]
    rows.sort(key=mc, reverse=True)
    groups, order = {}, []
    for x in rows[:400]:
        k = company_key(x["name"])
        if k not in groups: groups[k] = []; order.append(k)
        groups[k].append(x)
    out = []
    for k in order:
        g = groups[k]
        sym = lambda x: x["symbol"].replace("/", "-")
        pick = next((x for x in g if sym(x) in sp), None) or max(g, key=dv)
        out.append({"t": sym(pick), "name": CUT.sub("", pick["name"]).strip(), "mcap": round(max(mc(x) for x in g) / 1e9, 1),
                    "sector": NQ_SECTOR.get(pick["sector"]), "country": pick["country"], "dv": dv(pick)})
    return out  # 시가총액 순(거래대금 필터는 시세를 받은 뒤 build에서)


def build(offline=False, px_dir=None):
    sp = load_sp500()
    old = {}
    p = os.path.join(DB, "universe.json")
    if os.path.exists(p):
        old = {x["t"]: x for x in json.load(open(p))["list"]}
    watch = set(json.load(open(os.path.join(DB, "watch.json")))["tickers"]) if os.path.exists(os.path.join(DB, "watch.json")) else set()
    cand = [] if offline else top100(sp)
    if not cand:
        cand = sorted([x for x in old.values() if x.get("top100")], key=lambda x: x.get("rank", 999))
    uni = {}
    for t, r in sp.items():
        s = r["GICS Sector"]
        uni[t] = {"t": t, "name": r["Security"], "sector": s, "sector_ko": SECTOR_KO.get(s, s), "etf": SECTOR_ETF.get(s),
                  "sp500": True, "top100": False, "rank": None, "mcap": None, "watch": t in watch}
    rank = 0
    for x in cand:
        # 거래가 너무 적은 ADR(시가총액 계산이 어긋나는 경우가 많음)은 뺀다: 하루 거래대금 5천만 달러 미만
        if x.get("dv") is not None and x["dv"] < 5e7:
            continue
        rank += 1
        e = uni.get(x["t"]) or {"t": x["t"], "name": x["name"], "sector": x.get("sector"), "sector_ko": SECTOR_KO.get(x.get("sector"), x.get("sector")),
                                "etf": SECTOR_ETF.get(x.get("sector")), "sp500": False, "watch": x["t"] in watch}
        e.update({"top100": True, "rank": rank, "mcap": x.get("mcap"), "country": x.get("country")})
        uni[x["t"]] = e
        if rank == 100: break
    for t in watch:
        if t not in uni:
            uni[t] = {"t": t, "name": old.get(t, {}).get("name", t), "sector": old.get(t, {}).get("sector"), "sector_ko": old.get(t, {}).get("sector_ko"),
                      "etf": old.get(t, {}).get("etf"), "sp500": False, "top100": False, "rank": None, "mcap": None, "watch": True}
    lst = sorted(uni.values(), key=lambda x: (x["rank"] is None, x["rank"] or 0, x["t"]))
    out = {"asof": str(dt.date.today()), "count": len(lst), "top100": sum(1 for x in lst if x["top100"]), "list": lst}
    json.dump(out, open(p, "w"), ensure_ascii=False, indent=0)
    return out


if __name__ == "__main__":
    u = build(offline="--offline" in sys.argv)
    print("종목", u["count"], "상위100", u["top100"])
    print([x["t"] for x in u["list"] if x["top100"]])
    print("S&P 밖 상위100:", [x["t"] for x in u["list"] if x["top100"] and not x["sp500"]])
