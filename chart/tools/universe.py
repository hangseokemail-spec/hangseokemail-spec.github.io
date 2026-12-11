"""분석 대상 종목 목록을 만든다: S&P 500 전 종목 + 미국 상장 시가총액 상위 100개 기업(외국 ADR 모두 포함) + 사용자가 요청한 종목.
결과: chart/db/universe.json  {asof, top_n, rank_asof, list:[{t, name, sector(영문 GICS식), sector_ko, etf, sp500, top100, rank, mcap, watch, [auto]}]}
  - auto: true = db/watch_auto.json(석스님 보유·추천과 ETF가 섞인 자동 차트 목록, 12/11) — 기술적 분석만, TOP10·순위·시장 폭·채점 밖.
  - 필드 이름 top100의 뜻은 '시총 상위 TOP_N(지금 100) 안'이다(engine·live·화면이 이 이름을 읽음).
  - 시총 순위는 한 달에 한 번(월간 작업 monthly.py) 나스닥 전 종목 목록으로 다시 확인한다. 주간·매일은 --offline으로 그 목록을 그대로 쓴다.
  - 순위로 구성이 바뀌면(들어온·나간 종목) db/universe_changes.json에 남긴다.
사용: python3 universe.py [--offline | --auto-only]   (--offline: 나스닥 목록을 받지 않고 지난 상위 목록·순위 유지 · --auto-only: 자동 차트 종목만 바꿔 끼움)
"""
import os, sys, csv, json, re, io, time, urllib.request, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "db")
UA = {"User-Agent": "Mozilla/5.0"}
SP_URL = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
NQ_URL = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=10000&offset=0&download=true"
TOP_N = 100      # 미국 상장 시총 상위 몇 개까지, ADR 모두 포함(2026-11-25 선생님: 150으로 늘렸다가 같은 날 "그냥 100위까지만 하자")
MIN_DV = 1e7     # 시총 숫자가 어긋나는 거의 안 거래되는 종목만 거름(하루 거래대금 1천만 달러 미만). 2026-11-25 5천만 → 1천만(ADR 모두 포함)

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
CUT = re.compile(r"\s+(class [a-z]|common stock|capital stock|ordinary shares|american depositary|(un)?spon\w*red|registered|new york registry|ads\b|subordinate|depositary|pfd\b).*$", re.I)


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


def top_candidates(sp):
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
    for x in rows[:TOP_N * 4]:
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


def auto_list():
    try:
        return [str(t) for t in json.load(open(os.path.join(DB, "watch_auto.json")))["tickers"]]
    except Exception:
        return []


def auto_names():
    """공동 풀 미국 종목 명부(core/data/companies/us_profile.json)의 이름 — 없으면 티커 그대로."""
    try:
        d = json.load(open(os.path.join(HERE, "..", "..", "core", "data", "companies", "us_profile.json"), encoding="utf-8"))
        ix = {c: i for i, c in enumerate(d["cols"])}
        return {r[ix["t"]]: (r[ix["name"]] or r[ix["name_ko"]]) for r in d["rows"]}
    except Exception:
        return {}


def build(offline=False, px_dir=None):
    sp = load_sp500()
    old = {}
    p = os.path.join(DB, "universe.json")
    if os.path.exists(p):
        old = {x["t"]: x for x in json.load(open(p))["list"]}
    watch = set(json.load(open(os.path.join(DB, "watch.json")))["tickers"]) if os.path.exists(os.path.join(DB, "watch.json")) else set()
    cand = [] if offline else top_candidates(sp)
    online = bool(cand)
    if not cand:
        cand = sorted([x for x in old.values() if x.get("top100")], key=lambda x: x.get("rank", 999))
    uni = {}
    for t, r in sp.items():
        s = r["GICS Sector"]
        uni[t] = {"t": t, "name": r["Security"], "sector": s, "sector_ko": SECTOR_KO.get(s, s), "etf": SECTOR_ETF.get(s),
                  "sp500": True, "top100": False, "rank": None, "mcap": None, "watch": t in watch}
    rank, skipped = 0, []
    for x in cand:
        # 거의 안 거래되는 종목(나스닥 목록의 시가총액이 어긋나는 경우가 많음)만 뺀다: 하루 거래대금 1천만 달러 미만
        if x.get("dv") is not None and x["dv"] < MIN_DV:
            skipped.append({"t": x["t"], "name": x["name"], "mcap": x.get("mcap"), "dv_musd": round(x["dv"] / 1e6, 1)})
            continue
        rank += 1
        e = uni.get(x["t"]) or {"t": x["t"], "name": x["name"], "sector": x.get("sector"), "sector_ko": SECTOR_KO.get(x.get("sector"), x.get("sector")),
                                "etf": SECTOR_ETF.get(x.get("sector")), "sp500": False, "watch": x["t"] in watch}
        e.update({"top100": True, "rank": rank, "mcap": x.get("mcap"), "country": x.get("country")})
        uni[x["t"]] = e
        if rank == TOP_N: break
    for t in watch:
        if t not in uni:
            uni[t] = {"t": t, "name": old.get(t, {}).get("name", t), "sector": old.get(t, {}).get("sector"), "sector_ko": old.get(t, {}).get("sector_ko"),
                      "etf": old.get(t, {}).get("etf"), "sp500": False, "top100": False, "rank": None, "mcap": None, "watch": True}
    # 자동 차트 종목(O-picker-내종목차트 12/11 — tools/watch_auto.py: 석스님 보유·추천과 ETF가 섞인 한 목록). 기술적 분석만 하고
    # TOP10·순위·시장 폭·채점(db/log)에는 넣지 않는다(engine·features가 auto를 보고 뺌). watch 칸은 요청 종목만 true 그대로.
    names = auto_names()
    for t in auto_list():
        if t not in uni:
            o = old.get(t, {})
            uni[t] = {"t": t, "name": names.get(t) or o.get("name") or t, "sector": None, "sector_ko": None, "etf": None,
                      "sp500": False, "top100": False, "rank": None, "mcap": None, "watch": False, "auto": True}
    lst = sorted(uni.values(), key=lambda x: (x["rank"] is None, x["rank"] or 0, x["t"]))
    prev = json.load(open(p)) if os.path.exists(p) else {}
    rank_asof = str(dt.date.today()) if online else prev.get("rank_asof", prev.get("asof"))
    out = {"asof": str(dt.date.today()), "top_n": TOP_N, "rank_asof": rank_asof, "count": len(lst),
           "top100": sum(1 for x in lst if x["top100"]), "auto": sum(1 for x in lst if x.get("auto")), "list": lst}
    json.dump(out, open(p, "w"), ensure_ascii=False, indent=0)
    # 상위 목록 구성 변화 기록(순위를 새로 확인했을 때만)
    old_top = {t: x for t, x in old.items() if x.get("top100")}
    new_top = {x["t"]: x for x in lst if x["top100"]}
    entered = [{"t": t, "name": x["name"], "rank": x["rank"], "mcap": x.get("mcap")} for t, x in new_top.items() if t not in old_top]
    left = [{"t": t, "name": x["name"], "old_rank": x.get("rank"), "still_in_universe": t in uni} for t, x in old_top.items() if t not in new_top]
    out["changes"] = {"entered": sorted(entered, key=lambda z: z["rank"]), "left": left, "skipped_low_volume": skipped}
    if online and (entered or left) and old_top:
        cp = os.path.join(DB, "universe_changes.json")
        hist = json.load(open(cp)) if os.path.exists(cp) else []
        hist.append({"date": str(dt.date.today()), "top_n": TOP_N, "entered": out["changes"]["entered"], "left": left, "skipped_low_volume": skipped})
        json.dump(hist, open(cp, "w"), ensure_ascii=False, indent=1)
    return out


def merge_auto():
    """--auto-only: 지난 universe.json은 그대로 두고 자동 차트 종목(auto)만 db/watch_auto.json대로 바꿔 끼운다
    (매일 저녁 서버 작업 chart-watch-auto — S&P 500 목록·순위는 건드리지 않음)."""
    p = os.path.join(DB, "universe.json")
    u = json.load(open(p))
    base = [x for x in u["list"] if not x.get("auto")]
    have = {x["t"] for x in base}
    old = {x["t"]: x for x in u["list"] if x.get("auto")}
    names = auto_names()
    add = [{"t": t, "name": names.get(t) or old.get(t, {}).get("name") or t, "sector": None, "sector_ko": None, "etf": None,
            "sp500": False, "top100": False, "rank": None, "mcap": None, "watch": False, "auto": True}
           for t in sorted(set(auto_list()) - have)]
    if sorted(old) == [x["t"] for x in add]:
        print("자동 차트 종목 바뀐 것 없음:", len(add)); return u
    u["list"] = base + add
    u["count"] = len(u["list"]); u["auto"] = len(add)
    json.dump(u, open(p, "w"), ensure_ascii=False, indent=0)
    print("자동 차트 종목", len(old), "→", len(add))
    return u


if __name__ == "__main__":
    if "--auto-only" in sys.argv:
        merge_auto(); sys.exit(0)
    u = build(offline="--offline" in sys.argv)
    print("종목", u["count"], f"시총 상위 {TOP_N}:", u["top100"], "순위 기준일", u["rank_asof"])
    print([x["t"] for x in u["list"] if x["top100"]])
    print(f"S&P 밖 상위 {TOP_N}:", [x["t"] for x in u["list"] if x["top100"] and not x["sp500"]])
    print("들어옴:", [z["t"] for z in u["changes"]["entered"]], "나감:", [z["t"] for z in u["changes"]["left"]], "거래 적어 제외:", u["changes"]["skipped_low_volume"])
