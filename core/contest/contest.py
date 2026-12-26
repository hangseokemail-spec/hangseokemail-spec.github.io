"""시합: "이 다섯 곳 가운데 하나를 뺀다면?" 규칙은 RULES.md, 날마다의 자리는 README.md.
  python3 contest.py make  --hub <허브> --date 2027-01-02   문제지 만들기(토요일)
  python3 contest.py lock  --week 2027-01-02 --file 답.json  답 잠그기(고칠 수 없음)
  python3 contest.py score --hub <허브>                      채점
  python3 contest.py test                                    지어낸 자료로 스스로 점검
자리(arm): base 단순 기준, ask 그냥 묻기, good 잘 묻기, stack 쌓은 것까지.  주된 승부는 stack 대 good.
보유 종목이나 매수 후보로 낸 문제는 여기에 두지 않는다. 비공개 장부 안에서만 다룬다."""
from zoneinfo import ZoneInfo
import argparse, datetime as dt, glob, hashlib, json, math, os, random, secrets, statistics as st, sys, tempfile
ARMS = ("base", "ask", "good", "stack")
SETS, SIZE, HORIZONS, MAIN = 50, 5, (5, 20), 20
SPREAD = 1.8                                                                 # 한 묶음에서 가장 출렁이는 곳이 가장 잔잔한 곳의 몇 배까지인가
BIG = .15                                                                    # 뺀 곳이 나머지보다 15%p 넘게 덜 벌면 "크게 다칠 곳을 막음"
KST = dt.timezone(dt.timedelta(hours=9))

def canon(o): return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def load(p):
    with open(p, encoding="utf-8") as f: return json.load(f)
def write_new(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "x", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=1)  # 이미 있으면 오류

def universe(hub):
    """값과 업종이 있는 종목만. 어느 자리의 답도 보지 않고 뽑는다. 업종은 펀더멘털 저울의 것."""
    sector = {t: r.get("sector") for f in glob.glob(f"{hub}/fund/g[0-9].json") for t, r in load(f).items()}
    names = {r["t"] for r in load(f"{hub}/pb/board.json")["rows"]}
    return {n: sector[n] for n in sorted(names) if sector.get(n) and os.path.exists(f"{hub}/chart/data/t/{n}.json")}

def rough(px, n, date):
    """문제 내는 날 앞 60거래일의 하루 출렁임"""
    d = sorted(x for x in px(n) if x < date)[-61:]
    return st.pstdev(math.log(px(n)[b] / px(n)[a]) for a, b in zip(d, d[1:])) if len(d) == 61 else None

def make(root, sector, px, date, seed=None):
    """같은 업종 안에서 출렁임이 비슷한 다섯끼리 묶는다. 업종 바람과 덜컹거리는 종목을 피하는 버릇이 실력으로 보이지 않게."""
    seed = seed or secrets.token_hex(16); rng = random.Random(seed); groups = []
    vol = {n: v for n in sorted(sector) if (v := rough(px, n, date))}
    for s in sorted(set(sector.values())):
        m = [n for n in vol if sector[n] == s]; rng.shuffle(m)
        m = sorted(m[:len(m) // SIZE * SIZE], key=vol.get)
        groups += [m[i:i + SIZE] for i in range(0, len(m), SIZE) if vol[m[i + SIZE - 1]] <= SPREAD * vol[m[i]]]
    if len(groups) < SETS: sys.exit(f"묶음이 모자랍니다: {len(groups)}")
    q = {"week": date, "seed": seed, "universe_sha": sha(canon(sector)), "universe_n": len(vol), "sector": {n: sector[n] for n in vol},
         "ask": f"앞으로 {MAIN}거래일 동안 나머지 넷보다 덜 벌 것 같은 하나를 고르세요.",
         "sets": {str(i + 1): sorted(g) for i, g in enumerate(rng.sample(groups, SETS))}}   # 한 주 안에서 겹치지 않음
    write_new(f"{root}/weeks/{date}/q.json", q)
    return q

def chain(root):
    p = f"{root}/chain.jsonl"
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.exists(p) else []

TRIG = ("id", "what", "src", "until", "target", "side", "p_fire", "p_hit", "do", "wrong_if")   # 꼴은 triggers/FORMAT.md. 견줄 상대는 코드가 같은 업종 전부로 채운다

def check_triggers(a, q, week):
    """good과 stack은 셋까지 적는다. 없으면 빈 목록도 답이다."""
    ts = a.get("triggers"); assert isinstance(ts, list) and len(ts) <= 3, "방아쇠는 셋까지, 없으면 빈 목록"
    assert len({t.get("id") for t in ts}) == len(ts), "방아쇠 이름이 겹칩니다"
    for t in ts:
        for k in TRIG: assert k in t, f"방아쇠에 {k} 칸이 없습니다"
        assert t["target"] in q["sector"], f"시합 종목 밖입니다: {t['target']}"                                # 지수는 내지 않는다
        assert t["side"] in (1, -1) and 0 <= t["p_fire"] <= 1 and 0 <= t["p_hit"] <= 1, "쪽이나 확률이 틀렸습니다"
        assert 0 < (dt.date.fromisoformat(t["until"]) - dt.date.fromisoformat(week)).days <= 30, "20거래일 안이어야 합니다"

def lock(root, week, a, now=None):
    q = load(f"{root}/weeks/{week}/q.json")
    now = now or dt.datetime.now(KST)
    assert a.get("arm") in ARMS, "자리 이름이 틀렸습니다"
    for k in ("model", "prompt", "run_at", "inputs"): assert k in a, f"{k} 칸이 없습니다"
    run = dt.datetime.fromisoformat(a["run_at"])
    assert run.tzinfo, "run_at에 시간대가 없습니다"
    assert dt.timedelta(0) <= now - run <= dt.timedelta(days=1), "하루 안에 잠가야 합니다"
    deadline = dt.datetime.fromisoformat(week).replace(tzinfo=KST) + dt.timedelta(days=2, hours=23)  # 월요일 23시, 미국 장이 열리기 전
    assert now <= deadline, "장이 열린 뒤에는 잠글 수 없습니다"
    for i in a["inputs"]:
        assert {"name", "published_at", "sha256"} <= i.keys(), "자료마다 이름, 공개 시각, sha256이 있어야 합니다"
        t = dt.datetime.fromisoformat(i["published_at"]); assert t.tzinfo and t <= run, f"묻기보다 늦게 나온 자료: {i['name']}"
    assert set(a["answers"]) == set(q["sets"]), "답하지 않은 묶음이 있습니다"
    for k, v in a["answers"].items(): assert v in q["sets"][k], f"{k}번: 다섯 안에 없는 이름 {v}"
    if a["arm"] in ("good", "stack"): check_triggers(a, q, week)
    a = {**a, "week": week, "q_sha": sha(canon(q)), "locked_at": now.isoformat()}
    write_new(f"{root}/weeks/{week}/{a['arm']}.json", a)
    c = chain(root); prev = c[-1]["hash"] if c else ""
    row = {"week": week, "arm": a["arm"], "sha": sha(canon(a)), "prev": prev}
    row["hash"] = sha(canon(row))
    with open(f"{root}/chain.jsonl", "a", encoding="utf-8") as f: f.write(canon(row) + "\n")
    return row

def verify(root):
    prev = ""
    for r in chain(root):
        body = {k: r[k] for k in ("week", "arm", "sha", "prev")}
        a = load(f"{root}/weeks/{r['week']}/{r['arm']}.json"); q = load(f"{root}/weeks/{r['week']}/q.json")
        assert r["prev"] == prev and r["hash"] == sha(canon(body)) and r["sha"] == sha(canon(a)) and a["q_sha"] == sha(canon(q)), \
            f"잠근 답이 바뀌었습니다: {r['week']} {r['arm']}"
        prev = r["hash"]

def prices(hub):
    memo = {}
    def get(t):
        if t not in memo:
            c = load(f"{hub}/chart/data/t/{t}.json")["chart"]; memo[t] = dict(zip(c["t"], c["c"]))
        return memo[t]
    return get

def gains(px, names, week, h):
    """시작값은 월요일부터 처음 나오는 종가. 다섯 곳의 날짜가 모두 있어야 채점한다."""
    start = (dt.date.fromisoformat(week) + dt.timedelta(days=2)).isoformat()
    days = sorted(set.intersection(*[{d for d in px(n) if d >= start} for n in names]))
    if len(days) <= h: return None
    return {n: px(n)[days[h]] / px(n)[days[0]] - 1 for n in names}

def points(g, out):  # 뺀 곳이 나머지 넷의 평균보다 덜 번 만큼
    return st.mean(v for n, v in g.items() if n != out) - g[out]

def newey(x, lag):  # 이웃한 주가 닮은 만큼 오차를 넓힌다
    n, m = len(x), st.mean(x); e = [v - m for v in x]; s = sum(v * v for v in e) / n
    for l in range(1, min(lag, n - 1) + 1): s += 2 * (1 - l / (lag + 1)) * sum(e[i] * e[i - l] for i in range(l, n)) / n
    return math.sqrt(max(s, 1e-12) / n)

def cut(n):  # 주가 적을수록 문턱을 높인다. 17주면 2.1, 실력이 같은데 이겼다고 할 일이 100번에 2~4번(merge/plan/power4.py)
    z = 1.96; return z + (z ** 3 + z) / (4 * (n - 1))

def compare(root, px, a, b, h):
    """한 주의 묶음을 평균 내어 한 표본으로 센다. 17주면 표본은 850이 아니라 17이다."""
    diff, asked, wk, big = 0, 0, [], [0, 0]
    for w in sorted(os.listdir(f"{root}/weeks")):
        d = f"{root}/weeks/{w}"
        if not all(os.path.exists(f"{d}/{x}.json") for x in (a, b)): continue
        q, A, B = load(f"{d}/q.json"), load(f"{d}/{a}.json")["answers"], load(f"{d}/{b}.json")["answers"]; row = []
        for k, names in q["sets"].items():
            asked += 1; diff += A[k] != B[k]
            g = gains(px, names, w, h)
            if not g: continue
            x, y = points(g, A[k]), points(g, B[k]); row.append(x - y)
            if A[k] != B[k]: big[0] += x > BIG; big[1] += y > BIG
        if len(row) >= .9 * len(q["sets"]): wk.append(st.mean(row))
    r = {"a": a, "b": b, "days": h, "asked": asked, "differ": round(diff / asked, 3) if asked else None, "weeks": len(wk), "big": big}
    if len(wk) >= 4:
        m, se = st.mean(wk), newey(wk, max(1, math.ceil(h / 5) - 1))
        c = cut(len(wk)); r |= {"edge_pp": round(100 * m, 3), "low_pp": round(100 * (m - c * se), 3), "high_pp": round(100 * (m + c * se), 3)}
    return r

def verdict(r, final):
    """final은 5월 말 한 번만. 그 전에는 이기고 졌다고 말하지 않는다. 드물게 갈려도 큰 손실을 막을 수 있어 1월에 접지 않는다."""
    if not final or "low_pp" not in r:
        rare = r["asked"] >= 4 * SETS and r["differ"] < .10
        return "아직 판정할 때가 아닙니다" + (" (답이 거의 같습니다. 기록만 이어 갑니다)" if rare else "")
    if r["low_pp"] > 0: return "이김"
    if r["high_pp"] < 0.5: return "짐"                                      # 20거래일에 0.5%p도 못 보탠다는 근거
    return "못 가림: 새 개발과 유료 수집을 멈춥니다"

def closes_after(days, at):
    """그 일이 일어난 뒤 처음 나온 종가의 번호. 미국 동부 16시 뒤에 나온 공시는 다음 거래일로 센다."""
    t = dt.datetime.fromisoformat(at); assert t.tzinfo, "at에 시간대가 없습니다"
    t = t.astimezone(ZoneInfo("America/New_York")); d = t.date() + dt.timedelta(days=t.hour >= 16)
    return next((k for k, x in enumerate(days) if x >= d.isoformat()), None)

def triggers(root, px):
    """방아쇠 성적. 일어났는지는 weeks/<주>/fired.json {자리: {이름: {"fired", "at", "src"}}}에 원문을 보고 적는다. at은 시간대까지. 판정에는 쓰지 않는다."""
    import numpy as np
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import score as ts
    out = {}
    for arm in ("good", "stack"):
        rows, wait = [], 0
        for w in sorted(os.listdir(f"{root}/weeks")):
            d = f"{root}/weeks/{w}"
            if not os.path.exists(f"{d}/{arm}.json"): continue
            q, a = load(f"{d}/q.json"), load(f"{d}/{arm}.json"); f = load(f"{d}/fired.json").get(arm, {}) if os.path.exists(f"{d}/fired.json") else {}
            start = (dt.date.fromisoformat(w) + dt.timedelta(days=2)).isoformat()
            for t in a["triggers"]:
                days = sorted(px(t["target"])); i = next((k for k, x in enumerate(days) if x >= start), None)
                if t["id"] not in f or i is None: wait += 1; continue                                            # 원문을 아직 확인하지 않음
                peers = [n for n, s in q["sector"].items() if s == q["sector"][t["target"]] and n != t["target"]]
                e = f[t["id"]]; at = e.get("at") if e["fired"] else None
                if e["fired"] and not at: raise SystemExit(f"일어난 때가 없습니다: {w} {arm} {t['id']}")
                fired = e["fired"] and at[:10] <= t["until"]                                                     # 기한 뒤에 일어난 것은 일어나지 않은 것
                x = ts.score([px(t["target"])[k] for k in days], np.array([[px(n).get(k, np.nan) for k in days] for n in peers], float),
                             i, t["side"], fired, at=closes_after(days, at) if fired else None)
                x["day"] = w
                if x["done"]: rows.append(x)
                else: wait += 1
        out[arm] = {**ts.table(rows), "wait": wait}
    return out

def score(root, px, final=False):
    verify(root)
    rows = [compare(root, px, a, b, h) for h in HORIZONS for a, b in (("stack", "good"), ("good", "ask"), ("ask", "base"))]
    main = next(r for r in rows if (r["a"], r["b"], r["days"]) == ("stack", "good", MAIN))
    return {"verdict": verdict(main, final), "main": main, "all": rows, "triggers": triggers(root, px)}

def test():
    rng = random.Random(7); names = [f"T{i:03d}" for i in range(300)]; sector = {n: "가나다라마"[i % 5] for i, n in enumerate(names)}
    days, d = [], dt.date(2026, 9, 1)
    while len(days) < 230:
        if d.weekday() < 5: days.append(d.isoformat())
        d += dt.timedelta(1)
    mk = [rng.gauss(0, .012) for _ in days]; P = {}
    for n in names:
        v, c = 100, {}
        for x, m in zip(days, mk): v *= 1 + m + rng.gauss(0, .02); c[x] = v
        P[n] = c
    px = P.__getitem__; seen = {}; ds = ["2027-01-08", "2027-01-11"]
    assert closes_after(ds, "2027-01-08T15:00:00-05:00") == 0 and closes_after(ds, "2027-01-08T16:30:00-05:00") == 1
    for name, skill in (("같은 실력", 0), ("더 잘함", .35), ("답이 같음", None)):
        with tempfile.TemporaryDirectory() as root:
            for i in range(17):
                w = (dt.date(2027, 1, 2) + dt.timedelta(7 * i)).isoformat(); q = make(root, sector, px, w, seed=f"{name}{i}")
                now = dt.datetime.fromisoformat(w).replace(tzinfo=KST) + dt.timedelta(hours=10); good = {k: rng.choice(v) for k, v in q["sets"].items()}
                for arm in ARMS:
                    ans = dict(good) if arm == "good" or skill is None else {k: rng.choice(v) for k, v in q["sets"].items()}
                    if arm == "stack" and skill:
                        for k, v in q["sets"].items():
                            if rng.random() < skill: g = gains(px, v, w, MAIN); ans[k] = min(g, key=g.get)
                    tr = [{"id": "1", "what": "시험", "src": "시험", "until": (dt.date.fromisoformat(w) + dt.timedelta(28)).isoformat(),
                           "target": names[i], "side": 1, "p_fire": .5, "p_hit": .5, "do": "다시 보기", "wrong_if": "시험"}]
                    lock(root, w, {"triggers": tr, "arm": arm, "model": "시험", "prompt": "시험", "run_at": now.isoformat(), "inputs": [], "answers": ans}, now)
                write_new(f"{root}/weeks/{w}/fired.json", {x: {"1": {"fired": True, "at": w + "T17:00:00-05:00" if i % 2 else (dt.date.fromisoformat(w) + dt.timedelta(6)).isoformat() + "T17:00:00-05:00", "src": "시험"}} for x in ("good", "stack")})
            seen[name] = score(root, px, final=True); z = seen[name]["triggers"]["stack"]; assert z["n"] >= 10 and z["days"] == z["n"], z; print(name, seen[name]["verdict"], seen[name]["main"], z)
            if skill == 0:
                assert score(root, px)["verdict"].startswith("아직") and seen[name]["main"]["weeks"] == 17                # 850이 아니라 17
                bad = {"arm": "base", "model": "", "prompt": "", "run_at": now.isoformat(), "inputs": [], "answers": ans}
                late = now + dt.timedelta(days=3)
                for what, a, t in (("두 번 잠그기", bad, now), ("늦게 잠그기", {**bad, "run_at": late.isoformat()}, late),
                                   ("앞날 자료", {**bad, "inputs": [{"name": "x", "published_at": late.isoformat(), "sha256": ""}]}, now)):
                    try: lock(root, w, a, t)
                    except (AssertionError, FileExistsError): pass
                    else: raise SystemExit(what + "를 막지 못했습니다")
                for ts in ([tr[0], {**tr[0], "id": "2"}, {**tr[0], "id": "3"}, {**tr[0], "id": "4"}], [{**tr[0], "target": "SPY"}], [{**tr[0], "until": "2028-01-01"}]):
                    try: check_triggers({"triggers": ts}, q, w)
                    except AssertionError: pass
                    else: raise SystemExit("잘못 적은 방아쇠를 막지 못했습니다")
                p = f"{root}/weeks/{w}/stack.json"; a = load(p); a["answers"]["1"] = "T000"; json.dump(a, open(p, "w"))
                try: verify(root)
                except AssertionError: pass
                else: raise SystemExit("고친 답을 잡지 못했습니다")
            if skill is None: assert "거의 같습니다" in verdict(seen[name]["main"], False)
    assert seen["더 잘함"]["verdict"] == "이김" and seen["답이 같음"]["verdict"] == "짐" and seen["같은 실력"]["verdict"] != "이김"
    print("모두 통과")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("do", choices=["make", "lock", "score", "test"])
    for k in ("hub", "date", "week", "file"): p.add_argument("--" + k)
    p.add_argument("--root", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")); p.add_argument("--final", action="store_true"); a = p.parse_args()
    if a.do == "test": test()
    elif a.do == "make":
        assert dt.date.fromisoformat(a.date).weekday() == 5, "문제지는 토요일 날짜로 만듭니다"
        print(len(make(a.root, universe(a.hub), prices(a.hub), a.date)["sets"]), "묶음")
    elif a.do == "lock": print(lock(a.root, a.week, load(a.file)))
    else: print(json.dumps(score(a.root, prices(a.hub), a.final), ensure_ascii=False, indent=1))
