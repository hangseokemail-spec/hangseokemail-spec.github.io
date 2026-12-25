#!/usr/bin/env python3
"""시합의 네 자리에 묻고 잠근다. 토요일 서버 작업 contest-week이 부른다. 규칙 RULES.md, 쓰는 법 README.md.
  python3 core/contest/ask.py run --week 2027-01-02            문제지 → 공시 목록 → 네 자리 → 잠그기(끝난 자리는 건너뜀)
  python3 core/contest/ask.py run --week … --root /tmp/x --dry   API를 부르지 않고 물음과 자료만 만들어 본다
API는 자리 셋(ask, good, stack)에 한 번씩만 부른다. 나머지는 모두 코드. 보유 종목은 어느 자리에도 주지 않는다."""
import argparse, csv, datetime as dt, json, math, os, statistics as st, subprocess, sys, tempfile, time, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [HERE, os.path.join(HUB, "core", "tools")]
import contest as C
import claude_api as CA
MODEL, EFFORT, SEARCHES = "judge", "high", 12
TOOLS = [{"type": "web_search_20260318", "name": "web_search", "max_uses": SEARCHES}, {"type": "code_execution_20260521", "name": "code_execution"}]

FORM = '''마지막에 JSON 하나만 적으세요. 묶음 번호마다 뺄 회사의 기호를 하나씩, 빠짐없이.
{"answers": {"1": "기호", "2": "기호"}}'''
TRIG = '''그리고 앞으로 20거래일 안에 한 회사의 주가를 같은 업종의 다른 회사들과 다르게 움직일 일을 셋까지 적으세요. 자신 있는 것이 없으면 빈 목록이 맞는 답입니다. 이미 일어나 주가에 드러난 일은 적지 마세요.
마지막에 JSON 하나만 적으세요. 묶음 번호는 빠짐없이.
{"answers": {"1": "기호", "2": "기호"},
 "triggers": [{"id": "1", "what": "무엇이 일어나면(예/아니오로 가를 수 있게)", "src": "확인할 원문", "until": "YYYY-MM-DD", "target": "문제지에 있는 회사 기호", "side": 1 또는 -1, "p_fire": 일어날 확률 0~1, "p_hit": 일어났을 때 그쪽으로 움직일 확률 0~1, "do": "그때 할 일", "wrong_if": "무엇이면 틀린 것인지"}]}'''
GOOD = '''당신은 미국 주식을 비교하는 분석가입니다. 다섯 회사씩 묶은 문제를 풉니다. 한 묶음은 업종이 같고 최근 출렁임이 비슷합니다. 앞으로 20거래일 동안 나머지 넷의 평균보다 가장 덜 벌 것 같은 하나를 고르세요.
- 회사 이름의 인상이 아니라 자료로 견주세요. 출렁임이 비슷한 묶음이라 "많이 흔들려서"는 까닭이 못 됩니다.
- 20거래일 안에 실적 발표, 소송, 규제, 큰 계약처럼 날짜가 정해진 일이 있는지 먼저 보고, 없으면 최근 움직임과 실적 전망의 변화를 보세요.
- 검색은 답이 갈리는 묶음에 쓰세요. 계산이 필요하면 코드로 하세요.
- 확신이 없어도 하나를 고르세요. 이미 주가에 드러난 나쁜 소식만으로 고르지 마세요.'''
STACK = '''아래 [쌓은 자료]도 함께 보세요. 우리가 날마다 만들어 온 앱들의 답입니다. 맞는다고 확인된 것이 아니니 다른 자료와 똑같이 의심하고 쓰세요.
- 펀더멘털과 기술적 분석의 답은 서로 자주 어긋납니다. 더 오를 회사를 고르는 시험은 둘 다 통과하지 못했고, 크게 다칠 회사를 피하는 시험은 통과했습니다.
- 공시 목록은 "일어난 공시"일 뿐 경보가 아닙니다. S&P 500 안에서 이런 공시 뒤에 더 내린다는 것은 확인되지 않았습니다. 3.01은 거래소를 옮긴다는 알림일 수 있고 2.04는 스스로 일찍 갚는 것일 수 있으니 번호만으로 판단하지 말고 원문을 보세요.'''

def sheet(q):
    return q["ask"] + "\n" + "\n".join(f"{k}번: {', '.join(v)}" for k, v in q["sets"].items())

def table(q, px, week):
    """good과 stack이 똑같이 받는, 시세로만 만든 표"""
    out = ["기호|업종|종가|5일%|20일%|60일%|120일%|250일%|60일 하루 출렁임%|1년 고점에서%"]; last = ""
    for n in sorted({x for v in q["sets"].values() for x in v}):
        d = sorted(x for x in px(n) if x < week); c = [px(n)[x] for x in d]; last = max(last, d[-1])
        r = lambda k: f"{100 * (c[-1] / c[-1 - k] - 1):.1f}" if len(c) > k else ""
        v = 100 * st.pstdev(math.log(b / a) for a, b in zip(c[-61:], c[-60:]))
        out.append("|".join([n, q["sector"][n], f"{c[-1]:.2f}", *(r(k) for k in (5, 20, 60, 120, 250)), f"{v:.2f}", f"{100 * (c[-1] / max(c[-252:]) - 1):.1f}"]))
    return "\n".join(out), last

def base(q, px, week):
    """단순 기준: 지난 1년의 20거래일마다 이 다섯 가운데 꼴찌를 가장 자주 한 회사. 같으면 더 출렁인 회사."""
    ans = {}
    for k, names in q["sets"].items():
        d = sorted(set.intersection(*[{x for x in px(n) if x < week} for n in names]))[-261:]
        cnt = dict.fromkeys(names, 0)
        for i in range(len(d) - 1, 19, -20):
            g = {n: px(n)[d[i]] / px(n)[d[i - 20]] for n in names}; cnt[min(g, key=g.get)] += 1
        ans[k] = max(names, key=lambda n: (cnt[n], C.rough(px, n, week) or 0))
    return ans

def ours(q, root, week, filings):
    """쌓은 자료: 그날의 석스 콜 표(세 앱의 답), 공시 목록, 채점이 끝난 지난 성적"""
    b = C.load(f"{HUB}/pb/board.json"); need = {x for v in q["sets"].values() for x in v}; W = {"buy": "사세요", "wait": "기다리세요", "avoid": "사지 마세요"}
    m = b["macro"]; t = [f"[매크로] {m['label']}: {m['line']}", "[회사마다] 기호|펀더멘털 답|점수|기술적 분석 답|점수|석 달 안 20% 급락한 과거 비율%|가장 센 반대"]
    for r in b["rows"]:
        if r["t"] in need:
            t.append("|".join([r["t"], W.get(r["f"], r["f"]), str(r["buy"]["s"]["f"]), W.get(r["c"], r["c"]), str(r["buy"]["s"]["t"]), f"{100 * r['cr']:.0f}" if r.get("cr") is not None else "", (r.get("con") or "")[:160]]))
    t.append("[앞 90일의 공시] " + ("자료 없음" if filings is None else "방아쇠|기호|접수|뒤에 낸 보고서|원문\n" + "\n".join("|".join((r[0], r[1], r[2], r[4], r[5])) for r in filings)))
    done = [r for r in C.score(root, C.prices(HUB))["all"] if r["weeks"]] if C.chain(root) else []
    t.append("[지난 성적] " + (json.dumps(done, ensure_ascii=False) if done else "아직 채점이 끝난 주가 없습니다"))
    return "\n".join(t), b["made"]

def gather(resp):
    """흘려 받은 답을 한 덩이로 모은다. 이어 물을 때 받은 그대로 돌려보내야 해서 글 말고도 모든 조각을 살린다."""
    a, part = None, {}
    for raw in resp:
        if not raw.startswith(b"data:"): continue
        e = json.loads(raw[5:]); k = e["type"]
        if k == "message_start": a = {**e["message"], "content": []}
        elif k == "content_block_start": a["content"].append(e["content_block"]); part[e["index"]] = ""
        elif k == "content_block_delta":
            b, d = a["content"][e["index"]], e["delta"]
            if d["type"] == "input_json_delta": part[e["index"]] += d["partial_json"]
            elif d["type"] == "citations_delta": b["citations"] = (b.get("citations") or []) + [d["citation"]]
            elif d["type"] == "signature_delta": b["signature"] = d["signature"]
            elif d["type"] in ("text_delta", "thinking_delta"): f = d["type"][:-6]; b[f] = b.get(f, "") + d[f]
        elif k == "content_block_stop":
            if part[e["index"]]: a["content"][e["index"]]["input"] = json.loads(part[e["index"]])
        elif k == "message_delta": a.update({x: v for x, v in e["delta"].items() if v is not None}); a["usage"].update({x: v for x, v in e["usage"].items() if v is not None})
        elif k == "message_stop": return a
        elif k == "error": raise ConnectionError(str(e["error"])[:200])
    raise ConnectionError("끝 신호 없이 끊김")

def call(meter, label, prompt):
    """한 자리에 한 번. 검색이 길어 멈춘 답(pause_turn)은 이어 받는다. 모델이 낮춰지면 멈춘다: 세 자리는 같은 모델이어야 한다."""
    model, note = CA.plan_call(MODEL, meter.bucket)                                                  # 예산이 모자라면 BudgetStop
    if model != CA.tier(MODEL): raise SystemExit(f"예산 규칙이 모델을 낮춤({note}). 이번 주 시합은 쉼")
    msgs, text, seen, box = [{"role": "user", "content": prompt}], [], [], None
    for turn in range(8):
        body = {"model": model, "max_tokens": 32000, "thinking": {"type": "adaptive"}, "output_config": {"effort": EFFORT}, "tools": TOOLS, "messages": msgs, "stream": True, **({"container": box} if box else {})}
        for i in range(4):
            name, val = CA.pick_key()
            try:
                with CA._req("/v1/messages", body, val, timeout=900) as r: a = gather(r); break
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "replace")[:300]
                if e.code not in (429, 500, 502, 503, 529) or i == 3: raise SystemExit(f"{label}: API {e.code} {msg}")
            except OSError:                                                                          # 끊긴 연결
                if i == 3: raise
            time.sleep(20 * 2 ** i)
        meter.add(model, a["usage"], label, key=name); seen.append(a["model"])
        box = (a.get("container") or {}).get("id") or box
        text += [b["text"] for b in a["content"] if b["type"] == "text"]
        if a["stop_reason"] != "pause_turn": break
        msgs = msgs + [{"role": "assistant", "content": a["content"]}]
    if a["stop_reason"] != "end_turn": raise SystemExit(f"{label}: 답이 끝나지 않음({a['stop_reason']})")
    assert set(seen) == {seen[0]}; full = "".join(text)
    return seen[0], full, CA.parse_json(full[full.rindex('{"answers"'):] if '{"answers"' in full else full)

def ask_arm(root, week, q, meter, arm, prompt, inputs):
    """꼴이 틀린 답은 한 번만 다시 묻는다. 잠그기의 검사를 임시 폴더에서 먼저 해 본다."""
    for _ in range(2):
        at = dt.datetime.now(C.KST).isoformat()
        try:
            model, full, a = call(meter, arm, prompt)
            r = {"arm": arm, "model": model, "effort": EFFORT, "prompt": prompt, "run_at": at, "inputs": inputs, "text": full, "answers": a["answers"]}
            if arm != "ask": r["triggers"] = a.get("triggers", [])
            with tempfile.TemporaryDirectory() as t: C.write_new(f"{t}/weeks/{week}/q.json", q); C.lock(t, week, r)
            return r
        except (AssertionError, KeyError, ValueError, TypeError) as e: print(arm, "꼴이 틀림:", str(e)[:200], file=sys.stderr)

def filings_of(week, root, dry):
    p = f"{root}/weeks/{week}/now_{week}.csv"
    if not os.path.exists(p) and not dry:
        try: subprocess.run([sys.executable, f"{HERE}/now.py", week, "--out", os.path.dirname(p)], timeout=1800)
        except subprocess.TimeoutExpired: pass
    if not os.path.exists(p): return None
    with open(p, encoding="utf-8") as f: return list(csv.reader(f))[1:]

def last_sat():
    d = dt.datetime.now(C.KST).date(); return (d - dt.timedelta(days=(d.weekday() + 2) % 7)).isoformat()

def run(week, root, dry):
    assert dt.date.fromisoformat(week).weekday() == 5, "토요일 날짜여야 합니다"
    d = f"{root}/weeks/{week}"; px = C.prices(HUB)
    if not os.path.exists(f"{d}/q.json"): C.make(root, C.universe(HUB), px, week)
    q = C.load(f"{d}/q.json"); fl = filings_of(week, root, dry); tab, last = table(q, px, week); now = lambda: dt.datetime.now(C.KST)
    if (dt.date.fromisoformat(week) - dt.date.fromisoformat(last)).days > 4: raise SystemExit(f"시세가 낡음: {last}")
    own, made = ours(q, root, week, fl); px_at = f"{last}T16:00:00-05:00"
    put = {"ask": f"오늘은 {week}입니다.\n" + sheet(q) + "\n\n" + FORM, "good": f"{GOOD}\n\n오늘은 {week}입니다.\n[문제]\n{sheet(q)}\n\n[시세 표, {last} 종가까지]\n{tab}\n\n{TRIG}"}
    put["stack"] = put["good"].replace("\n\n" + TRIG, f"\n\n{STACK}\n\n[쌓은 자료]\n{own}\n\n{TRIG}")
    inp = {"ask": [], "good": [{"name": "시세 표", "published_at": px_at, "sha256": C.sha(tab)}]}
    inp["stack"] = inp["good"] + [{"name": "석스 콜 표와 공시, 지난 성적", "published_at": made, "sha256": C.sha(own)}]
    if dry:
        for k, v in put.items():
            with open(f"{d}/dry_{k}.txt", "w", encoding="utf-8") as f: f.write(v)
        print({k: len(v) for k, v in put.items()}, "단순 기준", list(base(q, px, week).items())[:3]); return
    if not os.path.exists(f"{d}/base.json"):
        C.lock(root, week, {"arm": "base", "model": "코드", "prompt": base.__doc__, "run_at": now().isoformat(), "inputs": inp["good"], "answers": base(q, px, week)})
    meter = CA.Meter("contest", "weekly", target=week, bucket="misc"); bad = []
    for group in (("ask",), ("good", "stack")):                                                     # 주된 승부의 두 자리는 같은 때에 묻고 함께 잠근다
        if os.path.exists(f"{d}/{group[-1]}.json"): continue
        got = [ask_arm(root, week, q, meter, arm, put[arm], inp[arm]) for arm in group]
        if None in got: bad += group; continue
        for a in got: C.lock(root, week, a)
    print(f"{week} 쓴 돈 ${meter.usd}, 공시 {'자료 없음' if fl is None else len(fl)}")
    if bad: raise SystemExit(f"잠그지 못한 자리: {bad}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("do", choices=["run"]); p.add_argument("--week", default=last_sat())
    p.add_argument("--root", default=f"{HERE}/data"); p.add_argument("--dry", action="store_true"); a = p.parse_args(); run(a.week, a.root, a.dry)
