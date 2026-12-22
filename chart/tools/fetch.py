"""야후 차트 API에서 일봉(OHLCV, 수정주가)을 받아 시세 폴더에 CSV로 저장한다.
파일이 있으면 마지막 날짜 이후만 받아 붙이고(증분), 없으면 2005년부터 전부 받는다.
사용: python3 fetch.py <시세 폴더> [--full] [--only AAPL,MSFT]
전체 시간 예산(기본 12분, PICKER_FETCH_BUDGET 초)을 넘기거나 야후가 실패한 종목은 공동 시세 풀(core/data/prices.py) 봉으로 메운다. 이미 마감 봉까지 받은 종목은 다시 부르지 않는다.
메운 뒤에도 SPY가 묵었거나 묵은 종목이 20%를 넘으면 끝 코드 1(판정 안 돎 — 12/19·12/22 야후가 느린 날 30~40분을 쓰다 끊기고 성공으로 보이던 것).
야후 다음에 토스증권 자료(서버 수집기가 받아 둔 파일)로 종가 교차 확인·실패 종목 보충 — tools/toss_check.py
대상: db/universe.json 종목 + 시장 자료(SPY, 섹터 ETF 11개, VIX, 신용·금리·폭 비교용 ETF)
"""
import os, sys, json, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import us_session

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0"}
P0 = 1104537600  # 2005-01-01
MARKET = ["SPY", "XLK", "XLF", "XLV", "XLY", "XLP", "XLE", "XLI", "XLB", "XLU", "XLRE", "XLC",
          "^VIX", "HYG", "IEF", "RSP", "IWM", "QQQ"]


def fname(t):
    return t.replace("^", "") + ".csv"


def read_rows(path):
    rows = {}
    if os.path.exists(path):
        for line in open(path).read().splitlines()[1:]:
            ts = line.split(",", 1)[0]
            rows[int(ts)] = line
    return rows


def _write(path, head, lines):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(head + "\n" + "\n".join(lines) + "\n")
    os.replace(tmp, path)   # 쓰다 끊겨도 반쪽 파일이 남지 않게


HEAD = "ts,open,high,low,close,adjclose,volume"


def get(t, out_dir, full=False, allow_partial=False, deadline=None, tries=4):
    """allow_partial=False(기본): 마감 + 15분 전인 날(끝나지 않은 오늘 봉)은 받지도, 캐시에 남기지도 않는다 — 12/1 장중 판 사고(O-hq-시세판정점검).
    장중 임시 판정(intraday.py)만 True로 부른다(임시 폴더 복사본이라 캐시는 그대로)."""
    cut = None if allow_partial else us_session.day_ts(us_session.last_session())
    path = os.path.join(out_dir, fname(t))
    old = {} if full else read_rows(path)
    p1 = P0 if not old else max(old) - 20 * 86400
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(t)}?period1={p1}&period2={int(time.time())}&interval=1d&events=split,div"
    err = ""
    for i in range(tries):
        left = 40 if deadline is None else deadline - time.time()
        if left <= 1:
            return t, "실패 시간 예산 끝" + (f"({err})" if err else "")
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=min(40, left)))
            r = d["chart"]["result"][0]; q = r["indicators"]["quote"][0]
            adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose")
            new = {}
            tss = r.get("timestamp") or []
            m = r.get("meta") or {}
            for k, ts in enumerate(tss):
                vals = [q["open"][k], q["high"][k], q["low"][k], q["close"][k], adj[k] if adj else q["close"][k], q["volume"][k] or 0]
                # 반일장(2026-11-27 추수감사절 다음 날) 뒤 야후가 마지막 봉의 종가만 비워 줄 때가 있다 → 같은 날 meta 종가(regularMarketPrice)로 채운다
                if k == len(tss) - 1 and vals[3] is None and None not in vals[:3] and m.get("regularMarketPrice") \
                        and int(m.get("regularMarketTime") or 0) // 86400 == int(ts) // 86400:
                    vals[3] = vals[4] = float(m["regularMarketPrice"])
                if any(v is None for v in vals[:5]): continue
                day = int(ts) // 86400 * 86400  # 같은 날의 장중·종가 시각 차이를 없앰
                if cut is not None and day > cut: continue   # 끝나지 않은 오늘 봉
                new[day] = f"{day}," + ",".join(str(v) for v in vals)
            if old and new:
                # 분할·배당으로 과거 수정주가가 바뀌었으면 전부 다시 받는다
                common = sorted(set(old) & set(new))
                if common:
                    a = float(old[common[0]].split(",")[5]); b = float(new[common[0]].split(",")[5])
                    if a and abs(b / a - 1) > 0.002:
                        return get(t, out_dir, full=True, allow_partial=allow_partial, deadline=deadline, tries=tries)
            norm_old = {int(k) // 86400 * 86400: v.replace(str(k), str(int(k) // 86400 * 86400), 1) for k, v in old.items()}
            norm_old.update(new)   # 겹치는 날(지난 20일)은 늘 새로 받은 값으로 — 앞서 캐시에 들어간 장중 봉도 그날 종가로 덮인다
            if cut is not None:      # 예전에 장중에 받아 둔 끝나지 않은 봉이 캐시에 남아 있으면 지운다
                norm_old = {k: v for k, v in norm_old.items() if k <= cut}
                if new and cut not in new and cut in norm_old and cut >= min(new):   # 야후가 그날 봉을 안 줬는데 옛(장중일 수 있는) 봉만 남은 경우
                    norm_old.pop(cut)
            if not norm_old: return t, "빈 자료"
            _write(path, HEAD, [norm_old[k] for k in sorted(norm_old)])
            return t, "ok"
        except Exception as e:
            err = str(e)[:80]
            if i < tries - 1: time.sleep(min(2 + 3 * i, max(0, (deadline or 9e12) - time.time())))
    return t, "실패 " + err


def vix_one_source(out_dir):
    """12/12 VIX 한 원천(core/data/VIX.md): 받은 VIX.csv의 종가를 허브 통합 자료실 카드 core/series/vix.json 값으로 맞춘다
    (16:15 ET 정산값·CBOE 공식). 카드가 없으면 그대로. → 고친 날 수"""
    card = os.path.join(HERE, "..", "..", "core", "series", "vix.json")
    path = os.path.join(out_dir, fname("^VIX"))
    try:
        want = {r[0]: float(r[1]) for r in json.load(open(card, encoding="utf-8")).get("hist", [])}
        lines = open(path).read().splitlines()
    except (OSError, ValueError):
        return 0
    n, out = 0, [lines[0]]
    for line in lines[1:]:
        a = line.split(",")
        d = dt.datetime.fromtimestamp(int(a[0]), dt.timezone.utc).date().isoformat()
        w = want.get(d)
        if w is not None and abs(float(a[4]) - w) > 0.005:
            a[4] = a[5] = str(w); n += 1
        out.append(",".join(a))
    if n:
        open(path, "w").write("\n".join(out) + "\n")
        print(f"VIX 한 원천: {n}일 종가를 허브 vix.json 값으로 맞춤")
    return n


def last_ts(path):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 400))
            return int(f.read().decode().strip().splitlines()[-1].split(",", 1)[0])
    except (OSError, ValueError, IndexError):
        return 0


def fill_from_pool(tickers, out_dir):
    """야후가 못 준 종목을 공동 시세 풀 봉으로 메운다. 겹치는 날 조정가가 0.2% 넘게 다르면(배당·분할 재조정) 풀 전체 이력으로 바꾸되, 이력이 짧아지면 쓰지 않는다. → 메운 종목"""
    p = os.path.normpath(os.path.join(HERE, "..", "..", "core", "data"))
    if p not in sys.path: sys.path.insert(0, p)
    try:
        import prices as P
        got = P.get_daily(tickers, app="picker", allow_fetch=False)
    except Exception as e:
        print("공동 시세 풀을 못 읽음:", type(e).__name__); return []
    cut, done = us_session.day_ts(us_session.last_session()), []
    for t in tickers:
        try:
            bars = {r[0]: r for r in P.picker_rows([b for b in got.get(t) or [] if None not in (b["open"], b["high"], b["low"], b["close"], b["adjclose"])]) if r[0] <= cut}
            if not bars or max(bars) != cut: continue
            path = os.path.join(out_dir, fname(t)); old = {k: v for k, v in read_rows(path).items() if k <= cut}
            line = lambda r: ",".join(str(v) for v in r)
            common = sorted(k for k in set(old) & set(bars) if k < cut)[-14:]
            same = common and all(abs(float(old[k].split(",")[5]) / bars[k][5] - 1) <= 0.002 for k in (common[0], common[-1]))
            if old and not same:
                if min(bars) > min(old) + 7 * 86400: continue
                old = {}
            keep = dict(old); keep.update({k: line(r) for k, r in bars.items() if not old or k > max(old) or k == cut})
            _write(path, HEAD, [keep[k] for k in sorted(keep)]); done.append(t)
        except Exception as e:
            print("풀 메우기 실패", t, type(e).__name__)
    return done


def main(out_dir, full=False, only=None, budget=None):
    os.makedirs(out_dir, exist_ok=True)
    if only:
        tickers = only
    else:
        uni = json.load(open(os.path.join(HERE, "..", "db", "universe.json")))["list"]
        tickers = MARKET + [x["t"] for x in uni]
    cut = us_session.day_ts(us_session.last_session())
    deadline = time.time() + float(budget or os.environ.get("PICKER_FETCH_BUDGET") or 720) if not full else None
    gp = os.path.join(out_dir, "_got.json")   # 야후에서 마감 봉까지 받은 종목 → 그 봉 날짜(풀·토스로 메운 종목은 적지 않아 다음 회차에 다시 받음)
    try: seen = json.load(open(gp))
    except (OSError, ValueError): seen = {}
    state = {"n": 0, "ok": 0}

    def one(t):
        if not full and seen.get(t) == cut and last_ts(os.path.join(out_dir, fname(t))) == cut:
            return t, "ok"
        r = get(t, out_dir, full, deadline=deadline, tries=1 if state["n"] >= 30 and not state["ok"] else 4)   # 처음 30종목이 모두 실패하면 야후가 막힌 날 — 재시도로 시간을 쓰지 않음
        state["n"] += 1; state["ok"] += r[1] == "ok"
        return r
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(one, tickers))
    fails = [r for r in res if r[1] != "ok"]
    print("받음", len(res) - len(fails), "실패", len(fails), fails[:15])
    bad = {r[0] for r in fails}
    seen.update({t: cut for t, _ in res if t not in bad and last_ts(os.path.join(out_dir, fname(t))) == cut})
    json.dump(seen, open(gp + ".tmp", "w")); os.replace(gp + ".tmp", gp)
    behind = [t for t in tickers if last_ts(os.path.join(out_dir, fname(t))) != cut]
    if behind and not only:
        f = fill_from_pool(behind, out_dir)
        print(f"공동 시세 풀로 메움 {len(f)}/{len(behind)}", f[:15])
    if "^VIX" in tickers:
        vix_one_source(out_dir)
    if not only:   # 토스증권 교차 확인·실패 종목 보충(두 번째 원천 — 첫 달, core/toss/README.md 3절). 없으면 아무것도 안 함
        import toss_check
        toss_check.daily(out_dir, tickers, [r[0] for r in fails])
        toss_check.kis_watch(tickers)   # 한국투자증권 신고가·거래량 급증 → data/kis_watch.json(관찰 표시만)
    return fails


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1].split(",")
        a = [x for x in a if x != sys.argv[sys.argv.index("--only") + 1]]
    main(a[0], full="--full" in sys.argv, only=only)
    if not only:
        uni = MARKET + [x["t"] for x in json.load(open(os.path.join(HERE, "..", "db", "universe.json")))["list"]]
        cut = us_session.day_ts(us_session.last_session())
        old = [t for t in uni if last_ts(os.path.join(a[0], fname(t))) != cut]
        print(f"마감 봉 없는 종목 {len(old)}/{len(uni)}", old[:15])
        if "SPY" in old or len(old) > 0.2 * len(uni):
            sys.exit(1)
