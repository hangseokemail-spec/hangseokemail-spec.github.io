"""주간 작업의 코드 부분(AI 판정 전·후).
  python3 weekly.py prep <시세 폴더> <작업 폴더>   종목 목록(시총 상위 100은 월간에 정한 그대로) → 시세 받기 → 전 종목 분석·기록 → 채점 → AI 자료 묶음
  python3 weekly.py report <작업 폴더>            AI 반영 뒤 주간 보고서 db/reviews/week-{기준일}.md
  python3 weekly.py code <시세 폴더>              AI 없는 주간(2026-12-02 판정자 A·B·C·사요 폐지 — O-picker-사요폐지): 시세·전 종목 분석·채점 → 코드 보고서(토큰 0)
"""
import os, sys, json, glob, datetime as dt
import universe, fetch, engine, grade, packets

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def prep(px, work):
    # 시총 순위는 한 달에 한 번(monthly.py)만 다시 확인한다(2026-11-25 선생님 결정). 주간은 그 상위 100을 그대로 쓰고 S&P 500·요청 종목만 맞춘다
    u = universe.build(offline=True)
    print("종목", u["count"], f"시총 상위 {u['top_n']}", u["top100"], "순위 기준일", u.get("rank_asof"))
    full = not os.path.exists(os.path.join(px, "SPY.csv"))
    fails = fetch.main(px, full=full)
    engine.run(px)
    g = grade.run(px)
    print("채점 기록", g["n_records"])
    packets.run(work, size=34)   # 상위 100 + 요청 종목 → 34종목씩 3묶음


def pct(x):
    return "–" if x is None else f"{x:+.2f}%p" if isinstance(x, float) else str(x)


def report(work):
    ix = json.load(open(os.path.join(ROOT, "data", "index.json")))
    mk = ix["market"]
    jl = sorted(glob.glob(os.path.join(ROOT, "db", "judgments", "*.json")))
    J = json.load(open(jl[-1])) if jl else {"rows": []}
    P = json.load(open(jl[-2])) if len(jl) > 1 else {"rows": []}
    prev = {x["t"]: x["final"]["verdict"] for x in P["rows"]}
    g = json.load(open(os.path.join(ROOT, "db", "grades.json")))
    watch = json.load(open(os.path.join(ROOT, "db", "watch.json")))["tickers"]
    cnt = {}
    for x in J["rows"]: cnt[x["final"]["verdict"]] = cnt.get(x["final"]["verdict"], 0) + 1
    lines = [f"# 주간 검토 {J.get('basis_date', ix['asof'])} 종가 기준", "",
             f"- 시장: SPY {mk['state']} (12개월 {mk['r12']}%, 1개월 {mk['r1']}%, 200일선 {'위' if mk['above200'] else '아래'}), 시장 폭 {mk['breadth200']}%, VIX {mk['vix']}, 분산일 {mk['dist25']}일",
             f"- AI 판정 {len(J['rows'])}종목: " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda z: -z[1])),
             f"- D 중재 {sum(1 for x in J['rows'] if x.get('d'))}건, 판단 모델 {ix['model']}", "", "## 판정이 바뀐 종목", ""]
    ch = [(x["t"], prev[x["t"]], x["final"]["verdict"]) for x in J["rows"] if x["t"] in prev and prev[x["t"]] != x["final"]["verdict"]]
    lines += [f"- {t}: {a} → {b}" for t, a, b in ch] or ["- 없음"]
    lines += ["", "## 요청 종목", ""]
    for t in watch:
        r = next((x for x in J["rows"] if x["t"] == t), None)
        if r: lines.append(f"- {t}: {r['final']['verdict']}(확신도 {r['final'].get('confidence')}), A {r['votes']['A']['verdict']} · B {r['votes']['B']['verdict']} · C {r['votes']['C']['verdict']}{' · D 중재' if r.get('d') else ''}")
    lines += ["", "## 채점(시장 대비, 판단 수익 = 방향 × 초과수익)", "", "| 출처 | 기간 | 20일 채점 수 | 적중률 | 판단 수익(20일) | 5일 적중률 |", "|---|---|---|---|---|---|"]
    for per in ("최근4주", "최근13주", "전체"):
        for src, e in g["by_src"].get(per, {}).items():
            lines.append(f"| {src} | {per} | {e.get('n20', 0)} | {e.get('hit20', '–')} | {e.get('edge20', '–')} | {e.get('hit5', '–')} |")
    lines += ["", "채점 수가 적은 동안(판정자별 20일 채점 60건 미만)은 가중치를 바꾸지 않는다."]
    os.makedirs(os.path.join(ROOT, "db", "reviews"), exist_ok=True)
    p = os.path.join(ROOT, "db", "reviews", f"week-{J.get('basis_date', ix['asof'])}.md")
    open(p, "w").write("\n".join(lines) + "\n")
    print(p)


def code(px):
    """AI 판정 없이 주간 코드 단계만 — 서버 작업 chart-weekly(토 10:43). 판정자 A·B·C·D는 2026-12-02 끔."""
    u = universe.build(offline=True)
    print("종목", u["count"], f"시총 상위 {u['top_n']}", "순위 기준일", u.get("rank_asof"))
    full = not os.path.exists(os.path.join(px, "SPY.csv"))
    fetch.main(px, full=full)
    engine.run(px)
    g = grade.run(px)
    print("채점 기록", g["n_records"])
    ix = json.load(open(os.path.join(ROOT, "data", "index.json")))
    mk = ix.get("market") or {}
    gs = json.load(open(os.path.join(ROOT, "db", "grades.json")))
    cnt = {}
    for r in ix.get("list") or []:
        v = r.get("v")
        if v: cnt[v] = cnt.get(v, 0) + 1
    asof = ix.get("asof")
    L = [f"# 주간 검토 {asof} 종가 기준(코드만 — AI 판정 없음)", "",
         f"- 시장: SPY {mk.get('state')} (12개월 {mk.get('r12')}%, 1개월 {mk.get('r1')}%, 200일선 {'위' if mk.get('above200') else '아래'}), 시장 폭 {mk.get('breadth200')}%, VIX {mk.get('vix')}, 분산일 {mk.get('dist25')}일",
         "- 모델 판정 분포: " + (", ".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda z: -z[1])) or "–"),
         "- 판정자 A·B·C·D와 사요? 마요?는 2026-12-02 선생님 결정으로 멈춤 — 화면 판정은 다각도 모델", "",
         "## 채점(시장 대비, 판단 수익 = 방향 × 초과수익)", "", "| 출처 | 기간 | 20일 채점 수 | 적중률 | 판단 수익(20일) | 5일 적중률 |", "|---|---|---|---|---|---|"]
    for per in ("최근4주", "최근13주", "전체"):
        for src, e in (gs.get("by_src") or {}).get(per, {}).items():
            L.append(f"| {src} | {per} | {e.get('n20', 0)} | {e.get('hit20', '–')} | {e.get('edge20', '–')} | {e.get('hit5', '–')} |")
    os.makedirs(os.path.join(ROOT, "db", "reviews"), exist_ok=True)
    p = os.path.join(ROOT, "db", "reviews", f"week-{asof}.md")
    open(p, "w").write("\n".join(L) + "\n")
    print(p)


if __name__ == "__main__":
    if sys.argv[1] == "prep": prep(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "code": code(sys.argv[2])
    else: report(sys.argv[2])
