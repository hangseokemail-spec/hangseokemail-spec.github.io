"""EIA 원유 재고 후보 M17 시험(O-hq-EIA, 2026-12-03 A 실행기). 쓰는 법: python3 sim_eia_2026-12-03.py <결과.json> [허브 경로]
sim_cmdty_2026-12-03.py와 같은 코드·잣대(사전등록 core/factors/macro_trial_2026-12-03_사전등록_EIA.md) — 6지표 기준을 다시 재서 비교한다.
M17 = 원유 상업 재고(WCESTUS1) 5년 같은 주 평균 대비 %의 13주 변화(+), core/series/us_eia.json m17의 avail(주+7일)부터 계단식."""
import io, json, sys, time, urllib.request, datetime as dt
import numpy as np
import pandas as pd

SEOKS = "/home/claude/seoks"  # seoks 저장소 위치(scripts/liq2.py·data/series.json)
sys.path.insert(0, SEOKS + "/scripts")
import liq2 as L  # noqa: E402
L.START = "2006-01-02"  # 장기 2009~ 구간을 쓰려고 여유를 앞으로(사전등록 장기 = 2009-01~)

UA = "Mozilla/5.0"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sim_eia.json"
HUB = sys.argv[2] if len(sys.argv) > 2 else "/home/claude/hangseokemail-spec.github.io"


def get(url):
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:
            err = e
            time.sleep(3 + 3 * i)
    raise err


def fred(sid):
    import subprocess  # FRED는 파이썬 요청을 끊을 때가 있어 curl로 받는다
    t = subprocess.run(["curl", "-s", "-m", "60", "--retry", "3",
                        f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2005-01-01"],
                       capture_output=True, text=True, check=True).stdout
    df = pd.read_csv(io.StringIO(t))
    df.columns = ["d", "v"]
    s = pd.to_numeric(df["v"], errors="coerce")
    s.index = pd.to_datetime(df["d"])
    return s.dropna()


def yahoo(sym):
    j = json.loads(get(f"https://query2.finance.yahoo.com/v8/finance/chart/{sym}?period1=1104537600&period2=1900000000&interval=1d"))
    r = j["chart"]["result"][0]
    q = r["indicators"]
    adj = (q.get("adjclose") or [{}])[0].get("adjclose")
    cl = adj or q["quote"][0]["close"]
    idx = pd.to_datetime(pd.Series(r["timestamp"]), unit="s").dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
    s = pd.Series(cl, index=idx.values, dtype="float64")
    s = s[~s.index.duplicated(keep="last")]
    return s[s > 0].dropna()


F = {k: fred(k) for k in L.SERIES}
Y = {k: yahoo(s) for k, s in [("spx", "%5EGSPC"), ("ndx", "%5ENDX")]}

end = pd.Timestamp("2026-12-02")
c = L.raw_changes(F, end=end)
bidx = c.index
P = c.apply(L._rpct)


def at(s, lag=1):
    return L._at(s, bidx, lag)


E = json.load(open(HUB + "/core/series/us_eia.json", encoding="utf-8"))
m = [r for r in E["m17"] if r[3] is not None]
m17 = pd.Series([r[3] for r in m], index=pd.to_datetime([r[1] for r in m]), dtype="float64")  # avail 날짜(주+7일) 기준
cand_raw = {"M17": at(m17, lag=0)}  # 부호 +(재고가 5년 평균보다 늘어나는 쪽 = 공급 여유)
CP = {k: L._rpct(v) for k, v in cand_raw.items()}


def axis(extra):
    p = P.copy()
    for k in extra:
        p[k] = CP[k]
    m = p.mean(axis=1).where(p.notna().sum(axis=1) >= 5)
    pc = L._rpct(m)
    return 1 + 4 * pc / 100


# 지수 거래일 앞날 수익·지난 5일 수익
def fwd(s, h):
    return s.shift(-h) / s - 1


IX = {}
for k in ("spx", "ndx"):
    s = Y[k][Y[k].index <= end]
    IX[k] = pd.DataFrame({"f20": fwd(s, 20), "f60": fwd(s, 60), "b5": s / s.shift(5) - 1})


def pick(x, d):
    return x.reindex(x.index.union(d)).ffill(limit=3).reindex(d)


def sp(a, b):
    m = a.notna() & b.notna()
    if m.sum() < 30:
        return None
    return round(float(a[m].rank().corr(b[m].rank())), 4)


LONG0, CUR0 = pd.Timestamp("2009-01-01"), pd.Timestamp("2023-09-21")


def stats(x):
    """x: 영업일 Series(부호 맞춘 값). 지수별 순위상관."""
    out = {}
    for k, df in IX.items():
        v = pick(x, df.index)
        first = v.first_valid_index()
        lo = max(LONG0, first) if first is not None else LONG0
        for h in ("f20", "f60"):
            out[f"{k}_{h}_long"] = sp(v[v.index >= lo], df[h][df.index >= lo])
            out[f"{k}_{h}_cur"] = sp(v[v.index >= CUR0], df[h][df.index >= CUR0])
        out[f"{k}_b5_long"] = sp(v[v.index >= lo], df["b5"][df.index >= lo])
        ok = df["f60"].dropna().index[-130:]
        out[f"{k}_f60_26w"] = sp(v.reindex(ok), df["f60"].reindex(ok))
        out["long_from"] = str(lo.date())
    return out


# 풍향계(심리 0.6, series.json tc)
S = json.load(open(SEOKS + "/data/series.json"))
sd = pd.to_datetime(S["dates"])
tc = pd.Series(S["cols"]["tc"], index=sd, dtype="float64")


def wind_rho(lq):
    l = pick(lq, sd)
    w = (0.6 * (5 - tc) / 4 * 100 + 0.4 * (l - 1) / 4 * 100).clip(0, 100)
    df = IX["spx"]
    d = [x for x in sd if x >= CUR0]
    return sp(w.reindex(d), df["f60"].reindex(d))


def axis_long(lq):
    r = []
    for k in ("spx", "ndx"):
        df = IX[k]
        v = pick(lq, df.index)
        r.append(sp(v[v.index >= LONG0], df["f60"][df.index >= LONG0]))
    return round(float(np.mean(r)), 4), r


def judge(k):
    st = stats(cand_raw[k] if False else CP[k])
    dir_keys = [f"{i}_{h}_{p}" for i in ("spx", "ndx") for h in ("f20", "f60") for p in ("long", "cur")]
    vals = [st[x] for x in dir_keys]
    c1 = all(v is not None and v >= 0 for v in vals)
    lf = np.mean([st[f"{i}_{h}_long"] for i in ("spx", "ndx") for h in ("f20", "f60")])
    b5 = max(abs(st["spx_b5_long"]), abs(st["ndx_b5_long"]))
    c3 = not (b5 >= 0.25 and lf < 0.05)
    c4 = not (st["spx_f60_26w"] < -0.30 and st["ndx_f60_26w"] < -0.30)
    return st, {"1_방향": c1, "3_잡음": c3, "4_확인구간": c4, "통과(1·3·4)": c1 and c3 and c4,
                "장기앞날4평균": round(float(lf), 4), "같은주_최대": round(float(b5), 4)}


base_lq = axis([])
base = {"wind_spx60_cur": wind_rho(base_lq), "axis_long60": axis_long(base_lq)}
res = {"기준_6지표": base, "후보": {}, "자료": {"m17_첫_avail": str(m17.index.min().date()), "m17_끝_avail": str(m17.index.max().date()), "eia_made": E.get("made")}}
passed = []
for k in ("M17",):
    st, j = judge(k)
    lq = axis([k])
    a = wind_rho(lq)
    b = axis_long(lq)
    j["2a_풍향계"] = a
    j["2b_축장기"] = b
    j["2a_통과"] = a is not None and round(a, 4) > round(base["wind_spx60_cur"], 4)
    j["2b_통과"] = b[0] >= base["axis_long60"][0]
    res["후보"][k] = {"순위상관": st, "판정": j}
    if j["통과(1·3·4)"] and j["2a_통과"] and j["2b_통과"]:
        passed.append((a - base["wind_spx60_cur"], k))

# 전진 선택
chosen, cur_lq, cur = [], base_lq, dict(base)
steps = []
pool = [k for _, k in sorted(passed, reverse=True)]
while pool:
    best = None
    for k in pool:
        lq = axis(chosen + [k])
        a, b = wind_rho(lq), axis_long(lq)
        if round(a, 4) > round(cur["wind_spx60_cur"], 4) and b[0] >= cur["axis_long60"][0]:
            if best is None or a > best[1]:
                best = (k, a, b, lq)
    if not best:
        break
    chosen.append(best[0]); pool.remove(best[0])
    cur = {"wind_spx60_cur": best[1], "axis_long60": best[2]}
    steps.append({"더함": best[0], **cur})
res["전진선택"] = {"고름": chosen, "단계": steps}
# 지금 값
last = {k: (None if pd.isna(CP[k].iloc[-1]) else round(float(CP[k].iloc[-1]), 1)) for k in CP}
res["지금_3년백분위(부호 맞춤)"] = last
res["기준_6지표_지금유동성"] = round(float(base_lq.dropna().iloc[-1]), 2)
if chosen:
    res["더한판_지금유동성"] = round(float(axis(chosen).dropna().iloc[-1]), 2)
res["시점"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
