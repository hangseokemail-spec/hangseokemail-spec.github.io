"""장중 임시 판정 — 미국 장중 한 시간마다(서버 작업 chart-intraday, 12/24부터 — 예전 30분), 지금 가격을 '오늘 봉'으로 넣어 종가 판정과 같은 계산을 한 번 더 한다.
2026-12-01 선생님 지시: "시세는 실시간에 가깝게 되는데 판정이 27일 종가면 너무 늦잖아".

  python intraday.py <시세 캐시 폴더>      (chart-daily와 같은 $RUNNER_CACHE/chart_px — 읽기만)

- 캐시 CSV를 임시 폴더에 복사하고, 야후에서 오늘 봉(장중 값)만 새로 받아 붙인다(캐시·db/log·종목 파일은 안 건드림).
- 오늘 거래량은 장 시작 뒤 지난 시간으로 하루치로 늘려 잡는다(장중 거래량이 작게 보여 거래량 특징이 틀어지지 않게).
- engine.run(daily=True, intraday=True) → data/intraday.json 한 장: 종목별 지금 판정·모델 판정·10단계·국면·가격 계획, 종가 판정과 다르면 표시.
- 모델은 종가로 학습했다 — 장중 값은 '임시'다. 채점·기록(db/log·grades)은 종가 판정만 쓴다. 토큰 없음.
- 장이 아니거나 오늘 봉을 못 받으면 아무것도 안 쓴다. 장 마감 뒤 첫 06:35 chart-daily가 확정 판정을 쓰면 화면은 그쪽을 따른다.
"""
import os, sys, json, time, shutil, tempfile, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import us_session
NY = ZoneInfo("America/New_York")
OUT = os.path.join(ROOT, "data", "intraday.json")


def session_frac(now_ny):
    """정규장 중 지난 비율(0~1). 장 밖·휴장이면 None. 반일장(13:00 마감)·휴장은 core/calendar.json(us_session.bounds)으로 — O-hq-시세판정점검."""
    b = us_session.bounds(now_ny.date())
    if not b: return None
    o, c = b
    if not (o <= now_ny <= c + dt.timedelta(minutes=20)): return None
    return min(1.0, max(0.05, (now_ny - o).total_seconds() / (c - o).total_seconds()))


def main(cache):
    import fetch, engine
    now_ny = dt.datetime.now(NY)
    frac = session_frac(now_ny)
    if frac is None and "--force" not in sys.argv:
        print("장중 아님 — 건너뜀"); return
    frac = frac or 1.0
    today = now_ny.strftime("%Y-%m-%d")
    day_ts = int(dt.datetime.strptime(today, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())
    uni = json.load(open(os.path.join(ROOT, "db", "universe.json")))["list"]
    tickers = fetch.MARKET + [x["t"] for x in uni]
    tmp = tempfile.mkdtemp(prefix="intraday_")
    try:
        t0 = time.time()
        for f in os.listdir(cache):
            if f.endswith(".csv"): shutil.copy(os.path.join(cache, f), tmp)
        with ThreadPoolExecutor(6) as ex:
            res = list(ex.map(lambda t: fetch.get(t, tmp, allow_partial=True), tickers))
        fails = [r for r in res if r[1] != "ok"]
        # 오늘 봉이 들어온 종목만 센다 + 오늘 거래량을 하루치로 늘림
        got = 0
        for t in tickers:
            p = os.path.join(tmp, fetch.fname(t))
            if not os.path.exists(p): continue
            rows = open(p).read().splitlines()
            if len(rows) < 2 or not rows[-1].startswith(f"{day_ts},"): continue
            got += 1
            v = rows[-1].split(",")
            try: v[6] = str(int(float(v[6]) / frac))
            except (ValueError, IndexError): pass
            rows[-1] = ",".join(v); open(p, "w").write("\n".join(rows) + "\n")
        print(f"시세 {time.time()-t0:.0f}초 · 받음 {len(res)-len(fails)} · 실패 {len(fails)} · 오늘 봉 {got} · 장 경과 {frac:.0%}")
        if got < len(tickers) * 0.8:
            print("오늘 봉이 너무 적음 — 쓰지 않음"); return
        rows, mkt, asof = engine.run(tmp, daily=True, intraday=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if asof != today:
        print("기준일이 오늘이 아님", asof, "— 쓰지 않음"); return
    # 종가 판정(data/index.json)과 비교
    try:
        ix = json.load(open(os.path.join(ROOT, "data", "index.json")))
        close = {x["t"]: x for x in ix["list"]}; close_asof = ix.get("asof")
    except Exception:
        close, close_asof = {}, None
    for r in rows:
        c = close.get(r["t"]) or {}
        if c.get("v") and c["v"] != r["v"]: r["was"] = c["v"]
    doc = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "asof": asof, "close_asof": close_asof,
           "session": round(frac, 2), "market": mkt, "changed": sum(1 for r in rows if r.get("was")),
           "note": "장중 임시 판정 — 지금 가격을 오늘 봉으로 넣어 종가 판정과 같은 계산(오늘 거래량은 하루치로 늘려 잡음). 확정은 장 마감 뒤 06:35 종가 판정.",
           "list": rows}
    json.dump(doc, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"장중 판정 {len(rows)}종목 · 종가 판정과 다름 {doc['changed']} · 시장 {mkt.get('state')}")


if __name__ == "__main__":
    main(sys.argv[1])
