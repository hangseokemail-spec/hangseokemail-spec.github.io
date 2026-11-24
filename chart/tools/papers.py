"""논문 데이터베이스: db/papers.json (한 번 본 논문은 다시 찾지 않도록 기록).

사용
  python3 papers.py --seed                 기존 DB(db/papers_seed.txt)를 OpenAlex로 채워 papers.json 만들기(처음 한 번)
  python3 papers.py --scan <작업 폴더>      지난 확인일 이후 새 논문 후보를 OpenAlex에서 찾아 <작업 폴더>/papers_new.json에 저장
                                           (이미 papers.json에 있는 논문은 뺌). AI가 읽고 판정한 뒤 --add로 넣는다.
  python3 papers.py --add <판정 JSON>       [{id, status(채택|참고|기각), finding, use, test}] 를 papers.json에 반영하고 마지막 확인일 갱신
papers.json: {last_scan, items:[{id, key, doi, title, authors, year, venue, cited, area, stance, status, finding, use, test, added}]}
"""
import os, sys, json, time, datetime as dt, urllib.request, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "db")
P = os.path.join(DB, "papers.json")
UA = {"User-Agent": "Mozilla/5.0 (mailto:hangseokemail-spec@users.noreply.github.com)"}
QUERIES = [
    "technical analysis stock returns", "technical trading rules profitability", "momentum stock returns",
    "short-term reversal stock returns", "moving average trading strategy", "chart pattern stock prediction",
    "trend following equity", "stock return predictability machine learning price", "deep learning stock chart images",
    "volume price momentum", "volatility timing equity", "market breadth stock market", "support resistance levels stocks",
    "large language model trading agents", "candlestick patterns predictability", "52-week high momentum",
]


def get(url):
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))
        except Exception as e:
            err = e; time.sleep(2 + 2 * i)
    raise err


def abstract(w):
    inv = w.get("abstract_inverted_index")
    if not inv: return ""
    pos = sorted((p, word) for word, ps in inv.items() for p in ps)
    return " ".join(word for _, word in pos)[:1500]


def slim(w):
    return {"id": w["id"].split("/")[-1], "doi": (w.get("doi") or "").replace("https://doi.org/", ""), "title": w.get("title"),
            "authors": ", ".join(a["author"]["display_name"] for a in (w.get("authorships") or [])[:4]),
            "year": w.get("publication_year"), "date": w.get("publication_date"),
            "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
            "cited": w.get("cited_by_count"), "oa_url": (w.get("open_access") or {}).get("oa_url")}


def load():
    return json.load(open(P)) if os.path.exists(P) else {"last_scan": None, "items": []}


def seed():
    db = load()
    have = {x.get("doi") for x in db["items"]}
    for line in open(os.path.join(DB, "papers_seed.txt")):
        if line.startswith("#") or not line.strip(): continue
        key, area, stance, doi = line.strip().split("|")
        if doi in have: continue
        try:
            url = f"https://api.openalex.org/works/{doi.split(':')[1]}" if doi.startswith("openalex:") else f"https://api.openalex.org/works/doi:{urllib.parse.quote(doi)}"
            w = slim(get(url))
        except Exception:
            w = {"id": doi, "doi": doi, "title": None}
        w.update({"key": key, "area": area, "stance": stance, "status": "기존 DB", "added": "2026-11-24"})
        db["items"].append(w)
        time.sleep(0.15)
    db["last_scan"] = db.get("last_scan") or "2026-11-24"
    json.dump(db, open(P, "w"), ensure_ascii=False, indent=0)
    print("논문", len(db["items"]))


def scan(work, since=None, per=8):
    db = load()
    since = since or db.get("last_scan") or "2026-10-01"
    have = {x["id"] for x in db["items"]} | {x.get("doi") for x in db["items"] if x.get("doi")}
    out = {}
    for q in QUERIES:
        url = ("https://api.openalex.org/works?" + urllib.parse.urlencode({
            "search": q, "filter": f"from_publication_date:{since},type:article|preprint", "sort": "relevance_score:desc", "per-page": per}))
        try:
            res = get(url)["results"]
        except Exception as e:
            print("검색 실패", q, e); continue
        for w in res:
            s = slim(w)
            if s["id"] in have or (s["doi"] and s["doi"] in have) or s["id"] in out: continue
            s["abstract"] = abstract(w); s["query"] = q
            out[s["id"]] = s
        time.sleep(0.2)
    os.makedirs(work, exist_ok=True)
    json.dump(list(out.values()), open(os.path.join(work, "papers_new.json"), "w"), ensure_ascii=False, indent=1)
    print("새 후보", len(out), "기준일", since)


def add(path):
    db = load()
    new = json.load(open(path))
    cand = {}
    for p in (os.path.join(os.path.dirname(path), "papers_new.json"),):
        if os.path.exists(p): cand = {x["id"]: x for x in json.load(open(p))}
    have = {x["id"] for x in db["items"]}
    for x in new:
        base = cand.get(x["id"], {})
        e = {k: v for k, v in base.items() if k not in ("abstract", "query")}
        e.update(x); e["added"] = str(dt.date.today())
        if e["id"] in have:
            db["items"] = [y if y["id"] != e["id"] else {**y, **e} for y in db["items"]]
        else:
            db["items"].append(e)
    # 후보 가운데 판정하지 않은 것도 '검토함'으로 남겨 다음 달에 다시 찾지 않게 한다
    judged = {x["id"] for x in new}
    for k, v in cand.items():
        if k not in judged and k not in have:
            db["items"].append({**{a: b for a, b in v.items() if a not in ("abstract", "query")}, "status": "검토함(관련 낮음)", "added": str(dt.date.today())})
    db["last_scan"] = str(dt.date.today())
    json.dump(db, open(P, "w"), ensure_ascii=False, indent=0)
    print("반영", len(new), "전체", len(db["items"]))


if __name__ == "__main__":
    if "--seed" in sys.argv: seed()
    elif "--scan" in sys.argv: scan(sys.argv[sys.argv.index("--scan") + 1])
    elif "--add" in sys.argv: add(sys.argv[sys.argv.index("--add") + 1])
