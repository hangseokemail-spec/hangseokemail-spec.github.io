"""계산 방식만 바꿨을 때(속도 고침 등) 화면과 기록에 나가는 값이 그대로인지 — 옛 코드와 새 코드를 같은 시세로 끝까지 돌려 모든 결과 파일을 견준다.

  python3 chart/tools/tests/engine_same.py <시세 폴더> --old <git 판> [--new <git 판>] [--out 결과.json]
  (--new를 빼면 지금 작업 폴더의 코드. 시세 폴더는 fetch.py가 만든 것. 저장소 안에는 --out 말고 아무것도 쓰지 않는다)

네 갈래: ① 매일 전 종목 ② 이어서 요청 종목만 ③ 장중 임시 판정 ④ 까다로운 시세(새로 상장, 하루~사흘 늦음, 멈춤, 거래량 0)로 다시 ①②③
그리고 학습용 특징 표(dates="sample")를 칸마다 견준다. 끝 코드 0 = 모두 같음.
"""
import argparse, io, json, os, shutil, subprocess, sys, tarfile, tempfile, time

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
IGNORE = {"made", "updated", "built", "gen", "generated", "at"}   # 만든 시각
STEP = r'''
import json, os, pickle, sys, time
sys.path.insert(0, "."); px, what, out = sys.argv[1:4]
import features as F, engine as E
uni = json.load(open("../db/universe.json"))["list"]
t = time.process_time()
if what == "daily":
    E.run(px, daily=True); print("CPU 매일", round(time.process_time() - t, 1), flush=True)
    E.run(px, [x["t"] for x in uni[::60]])
elif what == "intraday":
    rows, mkt, asof = E.run(px, daily=True, intraday=True)
    json.dump([rows, mkt, asof], open(out, "w"), ensure_ascii=False, default=str)
else:
    d, m = F.build(px, uni[::12], dates="sample"); d.to_pickle(out)
print("CPU 전체", round(time.process_time() - t, 1))
'''


def tree(ref, to):
    paths = ["chart", "core/factors", "core/ports", "core/data", "core/calendar.json", "stock/data/fund"]
    if ref:
        have = [p for p in paths if subprocess.run(["git", "cat-file", "-e", f"{ref}:{p}"], cwd=HUB, capture_output=True).returncode == 0]
        tar = subprocess.run(["git", "archive", ref, *have], cwd=HUB, capture_output=True, check=True).stdout
        tarfile.open(fileobj=io.BytesIO(tar)).extractall(to, filter="data")
    else:
        for p in paths:
            s = os.path.join(HUB, p)
            if os.path.isdir(s): shutil.copytree(s, os.path.join(to, p), ignore=shutil.ignore_patterns("__pycache__"))
            elif os.path.exists(s): os.makedirs(os.path.dirname(os.path.join(to, p)), exist_ok=True); shutil.copy(s, os.path.join(to, p))


def hard(px, to):
    """까다로운 시세: 열 종목마다 한 가지씩 — 짧은 이력(59·60·75·130·255·300봉), 마지막 1·3·12봉 없음, 거래량 0 스무 날, 가운데 300일 빔."""
    shutil.copytree(px, to)
    fs = sorted(f for f in os.listdir(to) if f.endswith(".csv") and f[:-4] not in ("SPY", "VIX", "QQQ", "HYG", "IEF", "RSP", "IWM") and not f.startswith("XL"))
    kinds = [lambda r, n=n: r[-n:] for n in (59, 60, 75, 130, 255, 300)] + [lambda r, n=n: r[:-n] for n in (1, 3, 12)] + \
            [lambda r: r[:-20] + [",".join(x.split(",")[:-1] + ["0"]) for x in r[-20:]], lambda r: r[:-900] + r[-600:]]
    for i, f in enumerate(fs[::4]):
        p = os.path.join(to, f); L = open(p).read().splitlines()
        open(p, "w").write("\n".join(L[:1] + kinds[i % len(kinds)](L[1:])) + "\n")


def diff(a, b, p, D):
    if isinstance(a, dict) and isinstance(b, dict):
        if list(a) != list(b): D.append([p, "칸 이름이 다름"]); return
        for k in a:
            if k not in IGNORE: diff(a[k], b[k], f"{p}/{k}", D)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): D.append([p, "길이", len(a), len(b)]); return
        for i, (x, y) in enumerate(zip(a, b)): diff(x, y, f"{p}/{i}", D)
    elif a != b and not (a != a and b != b): D.append([p, a, b])


def load(p):
    s = open(p, "rb").read()
    return [json.loads(l) for l in s.splitlines() if l.strip()] if p.endswith("l") else json.loads(s)


def main():
    a = argparse.ArgumentParser(); a.add_argument("px"); a.add_argument("--old", required=True); a.add_argument("--new"); a.add_argument("--out")
    a = a.parse_args(); W = tempfile.mkdtemp(prefix="engine_same_"); px = {"보통": os.path.abspath(a.px), "까다로운": os.path.join(W, "px_hard")}
    hard(px["보통"], px["까다로운"]); jobs, res = [], {"cpu": {}, "files": 0, "diff": [], "err": []}
    for side, ref in (("old", a.old), ("new", a.new)):
        for k in px:
            for what in ("daily", "intraday", "sample"):
                if what == "sample" and k != "보통": continue
                d = os.path.join(W, side, k + "-" + what); os.makedirs(d); tree(ref, d); jobs.append((side, k + "-" + what, d, px[k], what))
    run, wait = [], list(jobs); n = os.cpu_count() or 2
    while wait or run:
        while wait and len(run) < n:
            side, nm, d, p, what = wait.pop(0); log = open(os.path.join(W, f"{side}-{nm}.log"), "w")
            run.append((side, nm, log, subprocess.Popen([sys.executable, "-c", STEP, p, what, os.path.join(W, f"{side}-{nm}.out")], cwd=os.path.join(d, "chart", "tools"),
                                                        stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1"))))
        for x in [x for x in run if x[3].poll() is not None]:
            run.remove(x); x[2].close(); L = open(x[2].name).read().splitlines()
            res["cpu"][f"{x[0]} {x[1]}"] = [l for l in L if l.startswith("CPU")]
            res["err"] += [f"{x[0]} {x[1]}: {l[:200]}" for l in L if "실패" in l or "Error" in l] + ([f"{x[0]} {x[1]}: 끝 코드 {x[3].returncode}"] if x[3].returncode else [])
        time.sleep(0.5)
    for _, nm, *_r, what in jobs[:len(jobs) // 2]:
        if what == "sample":
            import pandas as pd
            A, B = (pd.read_pickle(os.path.join(W, f"{s}-{nm}.out")) for s in ("old", "new")); res["files"] += 1; res["sample_rows"] = len(A)
            try: pd.testing.assert_frame_equal(A, B, check_exact=True)
            except AssertionError as e: res["diff"].append([nm, str(e)[:600]])
            continue
        pairs = [(os.path.join(W, f"{s}-{nm}.out") for s in ("old", "new"))] if what == "intraday" else []
        for sub in ("chart/data", "chart/db"):
            f = {s: {os.path.relpath(os.path.join(r, x), os.path.join(W, s, nm)) for r, _, fs in os.walk(os.path.join(W, s, nm, sub)) for x in fs} for s in ("old", "new")}
            res["diff"] += [[nm, x, "한쪽에만 있음"] for x in sorted(f["old"] ^ f["new"])]
            pairs += [(os.path.join(W, "old", nm, x), os.path.join(W, "new", nm, x)) for x in sorted(f["old"] & f["new"])]
        for A, B in pairs:
            res["files"] += 1
            if open(A, "rb").read() == open(B, "rb").read(): continue
            try: diff(load(A), load(B), nm + ":" + os.path.relpath(A, W), res["diff"])
            except Exception as e: res["diff"].append([A, repr(e)[:200]])
    res["n_diff"], res["diff"], res["err"] = len(res["diff"]), res["diff"][:60], res["err"][:60]
    res["last_bar"] = time.strftime("%Y-%m-%d", time.gmtime(int(open(os.path.join(px["보통"], "SPY.csv")).read().splitlines()[-1].split(",")[0])))
    if a.out: os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True); json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("err", "diff", "cpu")}, ensure_ascii=False, indent=1, default=str)[:6000])
    print("견준 파일", res["files"], "· 다른 값", res["n_diff"], "· 마지막 봉", res["last_bar"])
    bad = res["n_diff"] or any("끝 코드" in e for e in res["err"])
    if not bad: shutil.rmtree(W)
    else: print("작업 폴더", W)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
