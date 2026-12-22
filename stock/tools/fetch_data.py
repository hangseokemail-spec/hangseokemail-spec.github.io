# -*- coding: utf-8 -*-
"""Seok's Stock 시세 수집기.

GitHub Actions에서 하루 두 번 돌며 ../data/ 아래 JSON을 갱신합니다.
- 미국·국내 일별 시세: 야후 파이낸스 chart API (분할 반영 종가 + 배당 이벤트)
  → 브라우저가 배당을 재투자한 총수익 지수를 직접 계산합니다(야후 adjclose와 같은 방식).
- 국내 종목 목록·시총·상장주식수: 네이버 증권
- 야후에서 못 받은 국내 종목은 네이버 일별 시세로 대체(배당 미반영 표시).

사용: python3 stock/tools/fetch_data.py [--only AAPL,005930] [--workers 6]
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import random
import re
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(__file__))
from universe_seed import (US_STOCKS, US_ETFS, US_FUNDS, INDICES,  # noqa: E402
                           KR_STOCK_ALWAYS, KR_ETF_KEYWORDS)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data")
PX = os.path.join(DATA, "px")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
START_TS = 946684800  # 2000-01-01 (국내)
START_US_TS = 473385600  # 1985-01-01 (미국 주식·ETF·펀드·지수: 더 긴 백테스트용)
S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept": "application/json,text/plain,*/*"})


def log(*a):
    print(*a, flush=True)


def get(url, tries=5, timeout=30, **kw):
    last = None
    for i in range(tries):
        try:
            r = S.get(url, timeout=timeout, **kw)
            if r.status_code == 200:
                return r
            last = f"HTTP {r.status_code}"
            if r.status_code in (404, 400):
                break
        except Exception as e:  # noqa: BLE001
            last = str(e)
        time.sleep(1.5 * (i + 1) + random.random())
    raise RuntimeError(f"{url[:90]} -> {last}")


def sig(x, n=6):
    if x is None:
        return None
    return float(f"{x:.{n}g}")


def ymd(d):
    return d.year * 10000 + d.month * 100 + d.day


def num(s):
    if s is None:
        return None
    s = str(s).replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


# ---------------------------------------------------------------- 네이버 목록
def naver_stock_rank(market, pages, size=100):
    out = []
    for p in range(1, pages + 1):
        r = get(f"https://m.stock.naver.com/api/stocks/marketValue/{market}?page={p}&pageSize={size}")
        for s in r.json().get("stocks", []):
            if s.get("stockEndType") != "stock":
                continue
            price = num(s.get("closePrice"))
            mv = num(s.get("marketValue"))  # 억원
            ex = (s.get("stockExchangeType") or {}).get("code") or ("KS" if market == "KOSPI" else "KQ")
            out.append({
                "code": s["itemCode"], "name": s["stockName"], "ex": ex,
                "price": price, "mcap": mv * 1e8 if mv else None,
                "shares": round(mv * 1e8 / price) if (mv and price) else None,
            })
    return out


def naver_etf_list():
    r = get("https://finance.naver.com/api/sise/etfItemList.nhn?etfType=0&targetColumn=market_sum&sortOrder=desc")
    r.encoding = "euc-kr"
    items = json.loads(r.text)["result"]["etfItemList"]
    return [{"code": x["itemcode"], "name": x["itemname"], "price": x.get("nowVal"),
             "mcap": (x.get("marketSum") or 0) * 1e8, "nav": x.get("nav")} for x in items]


POOL_ROOT = os.environ.get("SEOKS_DATA") or os.path.join(os.environ.get("RUNNER_ROOT", "/srv/seoks"), "data")


def _newest(paths, max_days=10):
    """가장 새 파일(이름이 날짜라 이름 순 — 앞 거래일 채우기로 옛 파일이 나중에 써져도 안 헷갈림), 수정 시각 max_days일 안만."""
    paths = [x for x in paths if os.path.isfile(x)]
    if not paths:
        return None
    p = max(paths, key=lambda x: (os.path.basename(os.path.dirname(x)), os.path.basename(x)))
    return p if time.time() - os.path.getmtime(p) < max_days * 86400 else None


def pool_etf_list():
    """공동 데이터 풀의 국내 ETF 전체 목록(O-stock-국내ETF 2026-12-03, core/data/SOURCES.md).
    1순위 공공데이터 증권상품시세(서버 krx_etf/<기준일>.json, T+1 공식) → 2순위 키움 ka40004(서버 kiwoom/<날짜>/etf_all.json).
    서버에서만 있는 파일이라 없으면 ({}, None) — 그때는 네이버 목록만 쓴다. 앱은 원천을 직접 부르지 않는다."""
    import glob
    cands = [("datago", _newest(glob.glob(os.path.join(POOL_ROOT, "krx_etf", "*.json"))
                                + glob.glob(os.path.join(POOL_ROOT, "..", "cache", "krx_etf", "*.json")))),
             ("kiwoom", _newest(glob.glob(os.path.join(POOL_ROOT, "kiwoom", "*", "etf_all.json"))))]
    for src, path in cands:
        if not path:
            continue
        try:
            j = json.load(open(path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        rows = j
        if isinstance(j, dict):
            rows = j.get("etfs") or j.get("items") or j.get("rows") or j.get("data") or {}
        out = {}
        if isinstance(rows, dict):
            for cd, x in rows.items():
                nm = (x or {}).get("name") or (x or {}).get("itmsNm") if isinstance(x, dict) else None
                out[str(cd).strip().upper()[-6:]] = (nm or "").strip()
        elif isinstance(rows, list):
            cols = j.get("cols") if isinstance(j, dict) else None  # 공공데이터 판: cols + rows(줄마다 [srtnCd, itmsNm, …])
            for x in rows:
                if isinstance(x, list) and cols:
                    x = dict(zip(cols, x))
                if not isinstance(x, dict):
                    continue
                cd = x.get("code") or x.get("srtnCd") or x.get("stk_cd") or x.get("k")
                nm = x.get("name") or x.get("itmsNm") or x.get("stk_nm") or x.get("n") or ""
                if cd:
                    out[str(cd).strip().upper().lstrip("A")[-6:]] = str(nm).strip()
        out = {k: v for k, v in out.items() if re.fullmatch(r"[0-9A-Z]{6}", k)}
        if len(out) >= 300:  # 목록이 너무 짧으면 덜 받은 판 — 다음 원천으로
            return out, src
    return {}, None


# ---------------------------------------------------------------- 야후
def yahoo_chart(sym, period1=START_TS):
    now = int(time.time()) + 86400
    url = (f"https://query2.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(sym)}"
           f"?period1={period1}&period2={now}&interval=1d&events=div%2Csplit%2CcapitalGains&includeAdjustedClose=true")
    j = get(url).json()
    res = (j.get("chart") or {}).get("result")
    if not res:
        raise RuntimeError(f"{sym}: empty chart")
    res = res[0]
    meta = res.get("meta", {})
    off = meta.get("gmtoffset", 0) or 0
    is_fx = meta.get("instrumentType") == "CURRENCY" or sym.endswith("=X")
    ts = res.get("timestamp") or []
    q = (res.get("indicators", {}).get("quote") or [{}])[0]
    closes = q.get("close") or []
    adj = ((res.get("indicators", {}).get("adjclose") or [{}])[0]).get("adjclose") or []
    rows = {}
    for i, t in enumerate(ts):
        c = closes[i] if i < len(closes) else None
        # 야후가 마감 뒤 마지막 봉의 종가만 비워 줄 때가 있다(12/22 미국 240종목이 하루 묵음) → 같은 날 meta 종가로 채운다(chart/tools/fetch.py와 같은 규칙)
        if c is None and i == len(ts) - 1 and not is_fx and meta.get("regularMarketPrice") \
                and (int(meta.get("regularMarketTime") or 0) + off) // 86400 == (t + off) // 86400:
            c = float(meta["regularMarketPrice"])
            adj = list(adj[:i]) + [None] * (i - len(adj[:i])) + [c]
        if c is None or c <= 0:
            continue
        dd_ = dt.datetime.fromtimestamp(t + off, dt.UTC).date()
        if is_fx and dd_.weekday() >= 5:
            continue  # 환율 주말 행은 거래일이 아니라 버림(앞으로만 — 2026-12-01 O-hq-시세판정점검)
        rows[ymd(dd_)] = (c, adj[i] if i < len(adj) else None)
    # 장중 오늘 봉은 저장하지 않음: 정규장 마감 + 15분 전이면 오늘 날짜 봉을 버린다(2026-12-01 O-hq-시세판정점검).
    # 환율(24시간 거래)은 마감 개념이 없어 그대로 둔다 — 증분 수집의 겹침 대조(0.2%)가 다음 회차에 바로잡는다.
    tp = (meta.get("currentTradingPeriod") or {}).get("regular") or {}
    if not is_fx and tp.get("end") and time.time() < tp["end"] + 900:
        today_bar = ymd(dt.datetime.fromtimestamp(tp["end"] + off, dt.UTC).date())
        rows.pop(today_bar, None)
    dmap = {}
    evs = res.get("events") or {}
    for kind in ("dividends", "capitalGains"):  # 펀드의 자본이득 분배도 재투자 대상
        for ev in (evs.get(kind) or {}).values():
            d = ymd(dt.datetime.fromtimestamp(ev["date"] + off, dt.UTC).date())
            if ev.get("amount"):
                dmap[d] = dmap.get(d, 0) + ev["amount"]
    dates = sorted(rows)
    # 배당 이상치 걸러내기: 전일 종가의 90% 이상인 분배는 데이터 오류로 보고 버림(분사·스핀오프는 유지)
    pos = {d: i for i, d in enumerate(dates)}
    divs = []
    for d, a in sorted(dmap.items()):
        i = pos.get(d)
        if i is None:
            continue
        if i == 0:
            divs.append([d, sig(a, 6)])  # 증분 수집: 앞 구간과 합칠 때 다시 검사
            continue
        prev_c = rows[dates[i - 1]][0]
        if a >= 0.9 * prev_c:
            continue
        divs.append([d, sig(a, 6)])
    return {
        "dates": dates,
        "close": [rows[d][0] for d in dates],
        "adj": [rows[d][1] for d in dates],
        "divs": divs,
        "name": meta.get("longName") or meta.get("shortName"),
        "currency": meta.get("currency"),
        "type": meta.get("instrumentType"),
    }


def yahoo_shares(sym):
    now = int(time.time()) + 86400
    url = (f"https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/"
           f"{requests.utils.quote(sym)}?type=quarterlyOrdinarySharesNumber,annualOrdinarySharesNumber"
           f"&period1=1104537600&period2={now}")
    try:
        j = get(url, tries=3).json()
    except Exception:  # noqa: BLE001
        return []
    pts = {}
    for r in (j.get("timeseries") or {}).get("result") or []:
        for key in ("quarterlyOrdinarySharesNumber", "annualOrdinarySharesNumber"):
            for v in r.get(key) or []:
                if v and v.get("reportedValue"):
                    d = int(v["asOfDate"].replace("-", ""))
                    pts[d] = v["reportedValue"]["raw"]
    return [[d, int(pts[d])] for d in sorted(pts)]


def naver_daily(code, start="20000101"):
    today = dt.date.today().strftime("%Y%m%d")
    url = (f"https://api.stock.naver.com/chart/domestic/item/{code}/day"
           f"?startDateTime={start}0000&endDateTime={today}2359")
    arr = get(url).json()
    # 장중 오늘 봉은 저장하지 않음(yahoo_chart와 같은 규칙): 한국 정규장 마감 + 15분 전이면 오늘 날짜를 버린다.
    kst = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    live = ymd(kst.date()) if (kst.hour, kst.minute) < (15, 45) else None
    dates, close = [], []
    for x in arr:
        c = x.get("closePrice")
        if c and int(x["localDate"]) != live:
            dates.append(int(x["localDate"]))
            close.append(float(c))
    return {"dates": dates, "close": close, "adj": [None] * len(dates), "divs": []}


# ---------------------------------------------------------------- 저장
def encode(key, raw, shares=None, source="yahoo"):
    dates = raw["dates"]
    d0 = dates[0]
    base = dt.date(d0 // 10000, d0 // 100 % 100, d0 % 100)
    gaps, prev = [], base
    for d in dates[1:]:
        cur = dt.date(d // 10000, d // 100 % 100, d % 100)
        gaps.append((cur - prev).days)
        prev = cur
    out = {"k": key, "d0": d0, "dd": gaps, "c": [sig(c) for c in raw["close"]], "dv": raw["divs"]}
    if shares:
        out["sh"] = shares
    if source != "yahoo":
        out["src"] = source
    return out


def tr_check(raw):
    """배당 이벤트로 만든 총수익 지수가 야후 adjclose와 맞는지(최대 상대오차)."""
    adj = raw["adj"]
    if not adj or adj[-1] is None:
        return None
    divmap = dict((d, a) for d, a in raw["divs"])
    c = raw["close"]
    idx = [1.0]
    for i in range(1, len(c)):
        a = divmap.get(raw["dates"][i], 0)
        base = c[i - 1] - a if c[i - 1] > a else c[i - 1]
        idx.append(idx[-1] * c[i] / base)  # 야후 방식: 배당락일 수익 = 종가 / (전일종가 − 배당)
    # 정규화 비교: 마지막 값 기준
    worst = 0.0
    for i in range(0, len(c), max(1, len(c) // 200)):
        if adj[i] is None:
            continue
        mine = idx[i] / idx[-1]
        theirs = adj[i] / adj[-1]
        worst = max(worst, abs(mine / theirs - 1))
    return worst


def write_json(path, obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == s:
                return False
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)
    return True


# ---------------------------------------------------------------- 월간 순위표
def decode_px(obj):
    d0 = obj["d0"]
    cur = dt.date(d0 // 10000, d0 // 100 % 100, d0 % 100)
    dates = [cur]
    for g in obj["dd"]:
        cur = cur + dt.timedelta(days=g)
        dates.append(cur)
    return dates, obj["c"], dict((d, a) for d, a in obj.get("dv", []))


# 시가총액 보정: ADR은 원주 기준 주식수가 들어오므로 ADR 비율로 나눔, 버크셔 B는 A주 환산 주식수
MCAP_FACTOR = {"TSM": 1 / 5, "BABA": 1 / 8, "BRK-B": 1500}
# 순위표에서 뺄 중복 종목(같은 회사의 다른 주식 종류)
RANK_EXCLUDE = {"GOOG"}


def build_monthly(items):
    """시장별(미국주식/미국ETF/국내주식/국내ETF) 월말 총수익지수·시총·변동성 표.
    순위 전략(시총 상위 N, 모멘텀 상위 N, 저변동성 N)은 이 표만으로 종목을 고르고,
    고른 종목만 일별 시세를 내려받습니다."""
    import math
    groups = {"US_STOCK": [], "US_ETF": [], "KR_STOCK": [], "KR_ETF": []}
    for it in items:
        g = None
        if it["m"] == "US" and it["t"] == "stock" and it.get("g") != "추가" and it["k"] not in RANK_EXCLUDE:
            g = "US_STOCK"
        elif it["m"] == "US" and it["t"] == "etf":
            g = "US_ETF"
        elif it["m"] == "KR" and it["t"] == "stock":
            g = "KR_STOCK"
        elif it["m"] == "KR" and it["t"] == "etf" and it.get("rk") != 0:
            g = "KR_ETF"
        if g:
            groups[g].append(it["k"])
    for g, keys in groups.items():
        months_set, per = set(), {}
        for k in keys:
            path = os.path.join(PX, f"{k}.json")
            if not os.path.exists(path):
                continue
            obj = json.load(open(path, encoding="utf-8"))
            dates, c, dv = decode_px(obj)
            sh = obj.get("sh") or []
            tr, rets = [1.0], [0.0]
            for i in range(1, len(c)):
                a = dv.get(ymd(dates[i]), 0)
                base = c[i - 1] - a if c[i - 1] > a else c[i - 1]
                r = c[i] / base - 1
                rets.append(r)
                tr.append(tr[-1] * (1 + r))
            rows = {}
            for i, d in enumerate(dates):
                ym = d.year * 100 + d.month
                rows[ym] = i  # 그 달 마지막 거래일
            # 마지막 달은 월말이 지난 경우만(진행 중인 달도 포함: 표시용)
            out = {}
            for ym, i in rows.items():
                mc = None
                if sh:
                    di = ymd(dates[i])
                    s_at = sh[0][1]
                    for sd, sv in sh:
                        if sd <= di:
                            s_at = sv
                        else:
                            break
                    mc = c[i] * s_at * MCAP_FACTOR.get(k, 1)
                lo = max(1, i - 62)
                win = rets[lo:i + 1]
                vol = None
                if len(win) >= 40:
                    m = sum(win) / len(win)
                    vol = math.sqrt(sum((x - m) ** 2 for x in win) / (len(win) - 1)) * math.sqrt(252)
                out[ym] = (tr[i], mc, vol)
                months_set.add(ym)
            per[k] = out
        months = sorted(months_set)
        tick = sorted(per)
        # 각 종목은 첫 거래월(o: months 안의 위치)부터 값만 저장
        tbl = {"group": g, "months": months, "tickers": tick, "o": [], "tr": [], "mc": [], "vol": []}
        for k in tick:
            o = per[k]
            first = min(o)
            i0 = months.index(first)
            ms = months[i0:]
            tbl["o"].append(i0)
            tbl["tr"].append([sig(o[m][0], 6) if m in o else None for m in ms])
            tbl["mc"].append([sig(o[m][1], 4) if (m in o and o[m][1]) else None for m in ms])
            tbl["vol"].append([sig(o[m][2], 3) if (m in o and o[m][2]) else None for m in ms])
        write_json(os.path.join(DATA, f"monthly_{g}.json"), tbl)
        log(f"monthly {g}: {len(tick)} tickers x {len(months)} months")


# ---------------------------------------------------------------- 메인
def build_universe():
    U = []
    for t, n, g, al in US_STOCKS:
        U.append({"k": t, "y": t, "n": n, "m": "US", "t": "stock", "g": g, "cur": "USD", "al": al})
    for t, n, g, al in US_ETFS:
        U.append({"k": t, "y": t, "n": n, "m": "US", "t": "etf", "g": g, "cur": "USD", "al": al})
    for t, n, g, al in US_FUNDS:
        U.append({"k": t, "y": t, "n": n, "m": "US", "t": "fund", "g": g, "cur": "USD", "al": al})
    for k, y, n, g, cur in INDICES:
        U.append({"k": k, "y": y, "n": n, "m": "IDX", "t": "index", "g": g, "cur": cur, "al": []})

    kospi = naver_stock_rank("KOSPI", 5)   # 상위 500 (이름·시세 목록용)
    kosdaq = naver_stock_rank("KOSDAQ", 3)  # 상위 300
    # 국내 ETF 목록(O-stock-국내ETF 12/3): 풀(공공데이터 → 키움) + 네이버 — 상장 ETF 전부(레버리지·인버스 포함).
    # 상장폐지된 것은 어느 목록에도 없어 저절로 빠진다(이미 받은 시세 파일은 남김).
    pool, pool_src = pool_etf_list()
    try:
        etfs = naver_etf_list()
    except Exception as e:  # noqa: BLE001
        if not pool:
            raise
        log(f"  네이버 ETF 목록 실패 — 풀({pool_src})만 씀: {str(e)[:80]}")
        etfs = []
    have = {e["code"] for e in etfs}
    for cd, nm in pool.items():
        if cd not in have:
            etfs.append({"code": cd, "name": nm or cd, "price": None, "mcap": 0, "nav": None})
    global KR_ETF_SRC
    KR_ETF_SRC = {"src": pool_src or "naver", "pool": len(pool), "naver": len(have), "all": len(etfs)}
    log(f"  국내 ETF 목록 {len(etfs)}개 (풀 {pool_src or '없음'} {len(pool)} · 네이버 {len(have)})")
    kr_all = {"stocks": [], "etfs": []}
    for s in kospi + kosdaq:
        kr_all["stocks"].append([s["code"], s["name"], s["ex"], s["price"], s["mcap"], s["shares"]])
    for e in etfs:
        kr_all["etfs"].append([e["code"], e["name"], e["price"], e["mcap"]])

    seen = set(x["k"] for x in U)
    info = {s["code"]: s for s in kospi + kosdaq}
    pick = [s["code"] for s in kospi[:120]] + [s["code"] for s in kosdaq[:40]] + KR_STOCK_ALWAYS
    for code in pick:
        if code in seen:
            continue
        seen.add(code)
        s = info.get(code)
        ex = (s or {}).get("ex", "KS")
        U.append({"k": code, "y": f"{code}.{ex}", "n": (s or {}).get("name") or code, "m": "KR",
                  "t": "stock", "g": "코스닥" if ex == "KQ" else "코스피", "cur": "KRW", "al": [],
                  "shares": (s or {}).get("shares")})
    kw = re.compile("|".join(re.escape(k) for k in KR_ETF_KEYWORDS))
    for i, e in enumerate(etfs):
        if e["code"] in seen:
            continue
        seen.add(e["code"])
        row = {"k": e["code"], "y": f"{e['code']}.KS", "n": e["name"], "m": "KR", "t": "etf",
               "g": "국내 ETF", "cur": "KRW", "al": []}
        # 순위 전략(국내 ETF 목록 monthly_KR_ETF)은 예전 후보 그대로(시총 상위 250 + 키워드) — 전부 넣으면
        # 레버리지·인버스가 모멘텀·저변동성 순위에 섞여 전략 뜻이 바뀐다. 나머지는 직접 고르기·검색용(rk 0).
        if not (i < 250 or kw.search(e["name"])):
            row["rk"] = 0
        U.append(row)

    extra = os.path.join(DATA, "extra_tickers.txt")
    if os.path.exists(extra):
        for line in open(extra, encoding="utf-8"):
            t = line.split("#")[0].strip().upper()
            if not t or t in seen:
                continue
            seen.add(t)
            if re.fullmatch(r"\d{6}|\d{5}[A-Z]", t):
                s = info.get(t)
                ex = (s or {}).get("ex", "KS")
                U.append({"k": t, "y": f"{t}.{ex}", "n": (s or {}).get("name") or t, "m": "KR",
                          "t": "stock", "g": "추가", "cur": "KRW", "al": [], "shares": (s or {}).get("shares")})
            else:
                U.append({"k": t, "y": t, "n": t, "m": "US", "t": "stock", "g": "추가", "cur": "USD", "al": []})
    return U, kr_all


KR_ETF_SRC = {}  # 국내 ETF 목록 원천·개수(meta.json kr_etf)
FULL = False  # --full 이면 모든 종목을 처음부터 다시 받음


def load_existing(key):
    path = os.path.join(PX, f"{key}.json")
    if not os.path.exists(path):
        return None
    try:
        obj = json.load(open(path, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    dates, c, _dv = decode_px(obj)
    return {"dates": [ymd(d) for d in dates], "close": list(c), "adj": [None] * len(c),
            "divs": [list(x) for x in obj.get("dv", [])], "sh": obj.get("sh") or [], "src": obj.get("src", "yahoo"), "p1": obj.get("p1", START_TS)}


def merge_incremental(old, new):
    """기존 DB 뒤에 새 날짜만 붙임. 겹치는 날 종가가 0.2% 넘게 다르면(분할·정정) None → 전체 재수집."""
    pos = {d: i for i, d in enumerate(old["dates"])}
    overlap = 0
    for d, c in zip(new["dates"], new["close"]):
        if d in pos:
            overlap += 1
            oc = old["close"][pos[d]]
            if oc and abs(sig(c) / oc - 1) > 0.002:
                return None
    if overlap == 0 and new["dates"] and old["dates"] and new["dates"][0] > old["dates"][-1] + 20:
        return None  # 빈 구간이 너무 김
    last = old["dates"][-1]
    out = {"dates": list(old["dates"]), "close": list(old["close"]), "adj": list(old["adj"]),
           "divs": [list(x) for x in old["divs"]]}
    for d, c, a in zip(new["dates"], new["close"], new["adj"]):
        if d > last:
            out["dates"].append(d)
            out["close"].append(c)
            out["adj"].append(a)
    have = {d for d, _ in out["divs"]}
    p2 = {d: i for i, d in enumerate(out["dates"])}
    for d, a in new["divs"]:
        if d in have or d not in p2:
            continue
        i = p2[d]
        if i > 0 and a >= 0.9 * out["close"][i - 1]:
            continue
        out["divs"].append([d, a])
    out["divs"].sort()
    return out


# ---------------------------------------------------------------- 국내 시세 오류 정리(2026-11-21)
# 야후의 국내 옛 시세(대략 2008년 이전)에 값이 세 배쯤 오르내리며 섞이는 날이 있다(예: 대한전선 2005~2007, LG유플러스 2001~2008).
# 국내 주식은 하루 가격제한폭(지금 ±30%, 2015년 전 ±15%)이 있어 그보다 큰 하루 변동은 실제 거래가 아니다.
# 국내 주식 하루 비율이 이 밖이면 실제 거래가 아님: 가격제한폭 ±15%(2015-06-15 전) / ±30%(그 뒤)보다 한참 큰 변동
KR_STOCK_BAND_OLD, KR_STOCK_BAND = (0.75, 1.30), (0.62, 1.45)  # 애매한 날(유상증자 권리락 등)은 건드리지 않게 크게 벗어난 날만
KR_LIMIT_CHANGE = 20150615
KR_ETF_BAND = (0.38, 2.10)     # 국내 ETF(레버리지 ±60% 포함)는 넉넉하게


def clean_series(raw, u):
    """국내 종목만:
    ① 가격제한폭을 크게 벗어나 튀었다가 10거래일 안에 원래 수준(±15%)으로 돌아오면, 그 사이 값을 앞뒤로 메움(야후 오류)
    ② 그래도 남은 '가격제한폭 밖' 하루 변동(분할·합병·무상증자·감자를 야후가 보정하지 않은 날)은
       그날 수익을 0으로 보고 그 전 가격·배당을 같은 비율로 맞춤(수정주가 방식). 앞부분을 버리지 않는다.
       단, 바로 전 1~5일 값이 멈춰 있었으면 그동안 오르내렸을 만큼은 인정하고, 시세가 7일 넘게 비면 건드리지 않는다.
    고친 내용은 notes로 돌려준다."""
    notes = []
    if u.get("m") != "KR":
        return raw, notes
    c = list(raw["close"])
    dates = raw["dates"]
    n = len(c)

    def band(d):
        if u.get("t") != "stock":
            return KR_ETF_BAND
        return KR_STOCK_BAND_OLD if d < KR_LIMIT_CHANGE else KR_STOCK_BAND

    def gap_days(a, b):
        return (dt.date(b // 10000, b // 100 % 100, b % 100) - dt.date(a // 10000, a // 100 % 100, a % 100)).days

    def out_of_band(i):
        lo, hi = band(dates[i])
        r = c[i] / c[i - 1]
        return r < lo or r > hi

    fixed = 0
    i = 1
    while i < n - 1:
        if out_of_band(i):
            for j in range(i + 1, min(n, i + 11)):
                if abs(c[j] / c[i - 1] - 1) < 0.15:
                    a, b = c[i - 1], c[j]
                    for k in range(i, j):
                        c[k] = a * (b / a) ** ((k - i + 1) / (j - i + 1))
                    fixed += j - i
                    i = j
                    break
        i += 1
    if fixed:
        notes.append(f"튄 값 {fixed}일 메움")
    divs = [list(x) for x in raw.get("divs", [])]
    scale, adj_days = 1.0, []
    for i in range(n - 1, 0, -1):  # 뒤에서부터: 그날 비율 r만큼 그 전 값을 모두 곱해 그날 수익을 0으로
        c[i] *= scale
        r = c[i] / (c[i - 1] * scale)
        lo, hi = band(dates[i])
        L = 0  # 바로 전 값이 몇 번 그대로였나(1~5번: 시세가 안 바뀐 채 거래는 이어진 듯 → 그만큼 따라잡을 수 있음, 6번 넘게: 거래정지 → 재상장)
        while i - 2 - L >= 0 and c[i - 1 - L] == c[i - 2 - L]:
            L += 1
        if 1 <= L <= 5:
            lim = (0.85, 1.15) if dates[i] < KR_LIMIT_CHANGE else (0.70, 1.30)
            lo, hi = min(lo, lim[0] ** (L + 1)), max(hi, lim[1] ** (L + 1))
        if (r < lo or r > hi) and gap_days(dates[i - 1], dates[i]) <= 7:
            scale *= r
            adj_days.append((dates[i], r))
    c[0] *= scale
    if adj_days:
        for x in divs:  # 배당도 같은 비율로(그날 이전 배당만)
            f = 1.0
            for d, r in adj_days:
                if x[0] < d:
                    f *= r
            x[1] = sig(x[1] * f, 6)
        adj_days.sort()
        notes.append("보정 " + ", ".join(f"{d}(×{r:.2f})" for d, r in adj_days[:6]) + (f" 외 {len(adj_days) - 6}일" if len(adj_days) > 6 else ""))
    out = dict(raw)
    out["close"] = c
    out["divs"] = divs
    return out, notes


def clean_existing():
    """네트워크 없이 지금 px 파일만 다시 정리하고 순위표를 다시 만든다: fetch_data.py --clean-only"""
    upath = os.path.join(DATA, "universe.json")
    uni = json.load(open(upath, encoding="utf-8"))
    changed = []
    for it in uni["items"]:
        if it.get("m") != "KR":
            continue
        raw = load_existing(it["k"])
        if not raw or not raw["dates"]:
            continue
        new, notes = clean_series(raw, it)
        if not notes:
            continue
        obj = encode(it["k"], new, raw.get("sh") or None, raw.get("src", "yahoo"))
        if raw.get("p1", START_TS) != START_TS:
            obj["p1"] = raw["p1"]
        write_json(os.path.join(PX, f"{it['k']}.json"), obj)
        changed.append((it["k"], it.get("n"), notes))
    for k, nm, notes in changed:
        log(f"  clean {k} {nm}: {' · '.join(notes)}")
    if changed:
        write_json(upath, uni)
        build_monthly(uni["items"])
        mpath = os.path.join(DATA, "meta.json")
        meta = json.load(open(mpath, encoding="utf-8"))
        meta["updated"] = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        meta["cleaned"] = [[k, " · ".join(n)] for k, _, n in changed]
        write_json(mpath, meta)
    log(f"clean-only: {len(changed)} files")


def start_of(u):
    return START_US_TS if u["m"] in ("US", "IDX") else START_TS


def fred_prepend(raw, series="DEXKOUS"):
    """야후 KRW=X는 2003년 12월부터라, 그 전은 미 연준(FRED) 일별 원/달러 환율로 앞에 붙임(안 되면 stooq)."""
    first = raw["dates"][0]
    rows = []
    srcs = [("FRED", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"), ("stooq", "https://stooq.com/q/d/l/?s=usdkrw&i=d")]
    for name, url in srcs:
        for attempt in range(2):
            try:
                r = requests.get(url, timeout=90, headers={"User-Agent": "Mozilla/5.0 (seoks-stock data bot)", "Accept": "text/csv,*/*"})
                r.raise_for_status()
                for line in r.text.splitlines()[1:]:
                    parts = line.split(",")
                    if len(parts) < 2:
                        continue
                    try:
                        dd = int(parts[0].replace("-", ""))
                        vv = float(parts[4] if name == "stooq" and len(parts) > 4 else parts[1])
                    except ValueError:
                        continue
                    if 19850101 <= dd < first and vv > 0:
                        rows.append((dd, vv))
                if rows:
                    break
            except Exception as e:  # noqa: BLE001
                log(f"  FX: {name} 실패({attempt + 1}) {str(e)[:80]}")
                time.sleep(3)
        if rows:
            rows.sort()
            raw["dates"] = [d for d, _ in rows] + raw["dates"]
            raw["close"] = [v for _, v in rows] + raw["close"]
            raw["adj"] = [None] * len(rows) + raw["adj"]
            log(f"  FX: {name} {len(rows)}일 앞에 붙임({rows[0][0]}~)")
            break
    if not rows:  # 둘 다 실패하면 지난 파일의 앞부분을 그대로 이어 붙임(주간 전체 재수집 때 잃지 않게)
        old = load_existing("FX_USDKRW")
        if old:
            keep = [(d, c) for d, c in zip(old["dates"], old["close"]) if d < first]
            if keep:
                raw["dates"] = [d for d, _ in keep] + raw["dates"]
                raw["close"] = [c for _, c in keep] + raw["close"]
                raw["adj"] = [None] * len(keep) + raw["adj"]
                log(f"  FX: 지난 파일 앞부분 {len(keep)}일 유지")
    return raw


def fetch_full(u):
    key = u["k"]
    src = "yahoo"
    try:
        raw = yahoo_chart(u["y"], start_of(u))
        if u["m"] == "KR" and len(raw["dates"]) < 30:
            raise RuntimeError("too short")
    except Exception as e:  # noqa: BLE001
        if u["m"] == "KR" and re.fullmatch(r"[0-9A-Z]{6}", key):
            raw = naver_daily(key)
            src = "naver"
            if not raw["dates"]:
                raise RuntimeError(f"{key}: no data ({e})") from e
        elif u["m"] == "KR" and u["y"].endswith(".KS"):
            u["y"] = u["y"][:-3] + ".KQ"
            raw = yahoo_chart(u["y"])
        else:
            raise
    if key == "FX_USDKRW":
        raw = fred_prepend(raw)
    return raw, src


def fetch_one(u):
    key = u["k"]
    old = None if FULL else load_existing(key)
    if old is not None and old.get("p1", START_TS) > start_of(u):
        old = None  # 시작일을 앞당겼으면 한 번 전체로 다시 받음
    mode = "full"
    raw, src = None, "yahoo"
    if old and old["dates"]:
        last = old["dates"][-1]
        lastd = dt.date(last // 10000, last // 100 % 100, last % 100)
        try:
            if old["src"] == "naver":
                new = naver_daily(key, (lastd - dt.timedelta(days=14)).strftime("%Y%m%d"))
                src = "naver"
            else:
                p1 = int(dt.datetime(lastd.year, lastd.month, lastd.day, tzinfo=dt.UTC).timestamp()) - 14 * 86400
                new = yahoo_chart(u["y"], p1)
            merged = merge_incremental(old, new)
            if merged is not None:
                raw, mode = merged, "inc"
                raw["name"], raw["type"] = new.get("name"), new.get("type")
        except Exception:  # noqa: BLE001
            raw = None
    if raw is None:
        raw, src = fetch_full(u)
        mode = "full"
    shares = None
    if u["t"] == "stock":
        prev_sh = (old or {}).get("sh") or []
        if u["m"] == "US":
            shares = yahoo_shares(u["y"]) if (mode == "full" or not prev_sh) else prev_sh
        else:
            shares = [x for x in prev_sh] if mode == "inc" else []
        if u.get("shares"):
            today = ymd(dt.date.today())
            cur = int(u["shares"])
            if not shares or abs(shares[-1][1] / cur - 1) > 0.005:
                shares = (shares or []) + [[today, cur]]
    chk = tr_check(raw) if (src == "yahoo" and mode == "full") else None
    raw, cnotes = clean_series(raw, u)
    if cnotes:
        log(f"  clean {key}: {' · '.join(cnotes)}")
    obj = encode(key, raw, shares, src)
    if start_of(u) != START_TS and not (key == "FX_USDKRW" and raw["dates"][0] > 20000101):
        obj["p1"] = start_of(u)  # 환율은 앞부분 보충에 성공했을 때만 완료 표시(실패하면 다음에 다시 시도)
    changed = write_json(os.path.join(PX, f"{key}.json"), obj)
    c = raw["close"]
    meta = {
        "start": raw["dates"][0], "end": raw["dates"][-1], "last": sig(c[-1]),
        "prev": sig(c[-2]) if len(c) > 1 else None, "n_rows": len(c), "src": src,
        "nodiv": src != "yahoo", "mode": mode,
    }
    if (u["n"] == u["k"]) and raw.get("name"):
        u["n"] = raw["name"]
    if u.get("g") == "추가" and raw.get("type") == "ETF":
        u["t"] = "etf"
    return key, meta, chk, changed


def last_us_session():
    """마지막으로 끝난 미국 거래일(YYYYMMDD 정수). 허브 공동 시세풀 core/data/prices.py와 같은 규칙(마감+15분, 반일장 반영),
    그 파일이 없으면 core/calendar.json으로 직접 계산."""
    try:
        sys.path.insert(0, os.path.join(ROOT, "..", "core", "data"))
        import prices  # noqa: E402
        return int(prices.last_us_session(grace_min=15).strftime("%Y%m%d"))
    except Exception:  # noqa: BLE001
        pass
    from zoneinfo import ZoneInfo
    try:
        cal = json.load(open(os.path.join(ROOT, "..", "core", "calendar.json"), encoding="utf-8")).get("us", {})
    except Exception:  # noqa: BLE001
        cal = {}
    closed, half = set(cal.get("closed") or {}), set(cal.get("half_days") or [])
    ny = dt.datetime.now(ZoneInfo("America/New_York"))
    d = ny.date()
    for _ in range(10):
        iso = d.isoformat()
        if d.weekday() < 5 and iso not in closed:
            close = dt.datetime.combine(d, dt.time(13 if iso in half else 16), ZoneInfo("America/New_York"))
            if ny >= close + dt.timedelta(minutes=15):
                break
        d -= dt.timedelta(days=1)
    return int(d.strftime("%Y%m%d"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--full", action="store_true", help="모든 종목을 처음부터 다시 받기(주 1회)")
    ap.add_argument("--clean-only", action="store_true", help="받지 않고 지금 파일의 국내 시세 오류만 정리")
    args = ap.parse_args()
    if args.clean_only:
        clean_existing()
        return
    global FULL
    FULL = args.full
    os.makedirs(PX, exist_ok=True)

    U, kr_all = build_universe()
    if args.only:
        want = set(args.only.split(","))
        todo = [u for u in U if u["k"] in want]
    else:
        todo = U
    log(f"universe {len(U)} / fetch {len(todo)}")

    ok, fail, checks, changed = {}, [], {}, 0
    modes = {"inc": 0, "full": 0}
    with cf.ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(fetch_one, u): u for u in todo}
        for i, f in enumerate(cf.as_completed(futs)):
            u = futs[f]
            try:
                k, meta, chk, ch = f.result()
                ok[k] = meta
                modes[meta["mode"]] += 1
                changed += ch
                if chk is not None:
                    checks[k] = round(chk, 5)
            except Exception as e:  # noqa: BLE001
                fail.append([u["k"], str(e)[:160]])
            if (i + 1) % 50 == 0:
                log(f"  {i + 1}/{len(todo)}  ok={len(ok)} fail={len(fail)}")

    # 이전 universe의 메타 유지(부분 수집 시)
    upath = os.path.join(DATA, "universe.json")
    prev = {}
    if os.path.exists(upath):
        try:
            prev = {x["k"]: x for x in json.load(open(upath, encoding="utf-8"))["items"]}
        except Exception:  # noqa: BLE001
            prev = {}
    items = []
    for u in U:
        m = ok.get(u["k"])
        if m is None and u["k"] in prev and os.path.exists(os.path.join(PX, f"{u['k']}.json")):
            items.append(prev[u["k"]])
            continue
        if m is None:
            continue
        row = {k: v for k, v in u.items() if k not in ("shares",) and v not in (None, [], "")}
        row.update({"s": m["start"], "e": m["end"], "p": m["last"], "pp": m["prev"]})
        if m["nodiv"]:
            row["nodiv"] = 1
        items.append(row)
    now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_json(upath, {"updated": now, "count": len(items), "items": items})
    write_json(os.path.join(DATA, "kr_all.json"), {"updated": now, **kr_all})
    build_monthly(items)
    bad = sorted(checks.items(), key=lambda x: -x[1])[:15]
    # 가격 신선도 검사(2026-12-01 O-hq-시세판정점검): 마지막으로 끝난 미국 거래일(마감+15분, 반일장 반영)보다 묵은 종목
    exp = last_us_session()
    kind = {u["k"]: (u.get("m"), u.get("t")) for u in U}
    us_stale = sorted(k for k, m in ok.items() if kind.get(k, (None,))[0] == "US" and kind[k][1] in ("stock", "etf") and m["end"] < exp)
    us_stale += sorted(x["k"] for x in items if x["k"] not in ok and x.get("m") == "US" and x.get("t") in ("stock", "etf") and x.get("e", 0) < exp)
    # 뮤추얼펀드는 NAV가 마감 몇 시간 뒤에 나와 06:40 회차엔 하루 늦는 게 보통 — 따로 적어 오해 없게
    us_stale_fund = sorted(k for k, m in ok.items() if kind.get(k) == ("US", "fund") and m["end"] < exp)
    if us_stale:
        log(f"  묵은 미국 시세 {len(us_stale)}종목 (기대 {exp}): {', '.join(us_stale[:10])}")
    write_json(os.path.join(DATA, "meta.json"), {
        "updated": now, "fetched": len(ok), "incremental": modes["inc"], "full": modes["full"],
        "failed": fail, "files_changed": changed,
        "tr_check_worst": bad,
        "kr_etf": KR_ETF_SRC,
        "us_expect": exp, "us_stale": us_stale[:100], "us_stale_n": len(us_stale), "us_stale_fund": us_stale_fund,
    })
    log(f"done ok={len(ok)} (증분 {modes['inc']}, 전체 {modes['full']}) fail={len(fail)} changed={changed}")
    for k, e in fail[:30]:
        log("  FAIL", k, e)
    log("TR check worst:", bad[:8])


if __name__ == "__main__":
    main()
