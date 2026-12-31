#!/usr/bin/env python3
"""시합의 네 자리에 묻고 잠근다. 토요일 서버 작업 contest-week이 부른다. 규칙 RULES.md, 쓰는 법 README.md.
  python3 core/contest/ask.py run --week 2027-01-02            문제지 → 공시 목록 → 네 자리 → 잠그기(끝난 자리는 건너뜀)
  python3 core/contest/ask.py run --week … --root /tmp/x --dry   API를 부르지 않고 물음과 자료만 만들어 본다
API는 자리 셋(ask, good, stack)에 한 번씩만 부른다. 나머지는 모두 코드. 보유 종목은 어느 자리에도 주지 않는다."""
import argparse, csv, datetime as dt, json, math, os, random, statistics as st, subprocess, sys, tempfile, time, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [HERE, os.path.join(HUB, "core", "tools")]
import contest as C
import claude_api as CA
FIRST = "2027-01-02"                                                                                  # 이 앞의 주는 연습이라 practice/에 두고 성적에 넣지 않는다
MODEL, EFFORT, SEARCHES = "judge", "high", 12
TOOLS = [{"type": "web_search_20260318", "name": "web_search", "max_uses": SEARCHES}, {"type": "code_execution_20260521", "name": "code_execution"}]

FORM = '''마지막에 JSON 하나만 적으세요. 묶음 번호마다 뺄 회사의 기호를 하나씩, 빠짐없이.
{"answers": {"1": "기호", "2": "기호"}}'''
TRIG = '''그리고 앞으로 20거래일 안에(늦어도 {until}까지) 한 회사의 주가를 같은 업종의 다른 회사들과 다르게 움직일 일을 셋까지 적으세요. 자신 있는 것이 없으면 빈 목록이 맞는 답입니다. 이미 일어나 주가에 드러난 일은 적지 마세요.
마지막에 JSON 하나만 적으세요. 묶음 번호는 빠짐없이.
{"answers": {"1": "기호", "2": "기호"},
 "triggers": [{"id": "1", "what": "무엇이 일어나면(예/아니오로 가를 수 있게)", "src": "확인할 원문", "until": "기한 안의 날짜 YYYY-MM-DD", "target": "문제지에 있는 회사 기호", "side": 1 또는 -1, "p_fire": 일어날 확률 0~1, "p_hit": 일어났을 때 그쪽으로 움직일 확률 0~1, "do": "그때 할 일", "wrong_if": "무엇이면 틀린 것인지"}]}'''
GOOD = '''당신은 미국 주식의 앞으로 20거래일 수익률을 비교하는 분석가입니다. 각 묶음에서 한 회사를 빼세요. 점수는 나머지 네 회사의 평균 수익률에서 뺀 회사의 수익률을 뺀 값입니다. 이 점수의 기댓값이 가장 커지도록 고르세요.
- 먼저 코드로 시세 표 전체를 읽고, 각 회사의 여러 기간 수익률과 고점 대비 하락폭을 같은 묶음 안에서 비교하세요. 최근 움직임이 길게 이어진 것인지, 최근에 방향이 바뀐 것인지 구별하세요.
- 다섯 회사 모두에 같은 기준을 적용하세요. 최근 실적과 전망의 변화, 앞으로 20거래일 안에 예정된 일, 최근 주가에 이미 반영된 기대를 함께 살피세요. 일정이 있다는 사실만으로 방향을 정하지 마세요.
- 업종 전체에 함께 작용할 소식과 특정 회사에 유독 크게 작용할 소식을 구별하세요. 같은 업종 안에서도 사업과 수익원이 다를 수 있습니다.
- 각 묶음에서 뺄 후보를 둘까지 좁히고, 두 후보의 순위를 뒤집을 수 있는 사실을 우선 검색하세요. 검색 여력이 부족하면 판단을 바꿀 가능성이 큰 묶음부터 확인하세요. 공시와 회사 발표 등 원문을 우선하세요.
- 나쁜 소식이 더 이어질 경우와 이미 지나치게 반영되어 되돌아갈 경우를 함께 검토하세요. 각 경우의 가능성과 움직임의 크기를 함께 따지세요.
- 같은 사실에서 나온 여러 숫자를 독립된 근거로 거듭 세지 마세요. 자료가 부족하면 모르는 것으로 두세요. 업종과 최근 출렁임을 고려해 묶었으나 회사 사이에 차이가 남아 있습니다. 출렁임이 크다는 사실이나 회사 이름의 인상만으로 고르지 마세요.
- 마지막으로 처음 고른 회사를 빼지 말아야 할 가장 강한 근거를 확인하고, 그래도 기대수익률이 가장 낮다고 판단되는 하나를 고르세요. 확신이 낮아도 모든 묶음에 답하세요.'''
STACK = '''아래 [쌓은 자료]는 출제 전에 만들어 둔 분석 결과입니다. 각 지표의 대상 기간과 예측 대상을 확인하고, 이번 20거래일 상대수익률 판단에 도움이 되는 만큼만 사용하세요. 시세 표와 같은 기초 자료에서 나온 것은 독립된 증거로 세지 마세요. 과거 다른 시험의 성적을 이번 문제의 성적으로 간주하지 마세요. 추가 자료를 쓰지 않는 판단도 허용됩니다.
- 펀더멘털 점수(0~100): 지금 주가에 사서 5년쯤 가질 때의 기대 수익이 높고 실적이 탄탄할수록 높습니다. 앞으로 더 오를 회사를 고르는 시험은 통과하지 못했습니다.
- 기술적 분석 점수(0~100): 주가의 추세가 위를 향할수록 높습니다. 시세 표와 같은 주가로 만들었습니다. 역시 더 오를 회사를 고르는 시험은 통과하지 못했습니다.
- 급락 비율: 과거에 지금과 비슷한 상태였던 때 가운데 석 달 안에 20% 넘게 내린 비율입니다. 20거래일 상대수익률을 맞히는지는 재 본 적이 없습니다.
- 공시 목록은 일어난 공시일 뿐 경보가 아닙니다. S&P 500 안에서 이런 공시 뒤에 더 내린다는 것은 확인되지 않았습니다. 3.01은 거래소를 옮긴다는 알림일 수 있고 2.04는 스스로 일찍 갚는 것일 수 있으니 번호만으로 판단하지 말고 원문을 보세요.
- "모름"은 자료를 만들지 못했다는 뜻이고 나쁜 신호가 아닙니다.'''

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
    """쌓은 자료: 석스 콜의 점수와 지난번보다 달라진 만큼, 그 까닭, 공시 목록, 채점이 끝난 성적. 문제지의 차례대로, 사라 말라는 말은 빼고 준다."""
    b, x = C.load(f"{HUB}/pb/board.json"), C.load(f"{HUB}/pb/extra.json"); by = {r["t"]: r for r in b["rows"]}
    now = {n: [by[n]["buy"]["s"]["f"], by[n]["buy"]["s"]["t"]] for v in q["sets"].values() for n in v}
    past = sorted(w for w in os.listdir(f"{root}/weeks") if w < week and os.path.exists(f"{root}/weeks/{w}/scores.json")); old = C.load(f"{root}/weeks/{past[-1]}/scores.json") if past else {}
    if not os.path.exists(f"{root}/weeks/{week}/scores.json"): C.write_new(f"{root}/weeks/{week}/scores.json", now)
    num = lambda v, f="{:.0f}": "모름" if v is None else f.format(v); G = {"buy": "위", "wait": "가운데", "avoid": "아래"}
    dif = lambda n, i: f"{now[n][i] - old[n][i]:+.0f}" if n in old and None not in (now[n][i], old[n][i]) else "기록 없음"
    t = [f"[시장 상태] {b['macro']['label']}. {b['macro']['line'].split('. ')[0]}.", f"점수 기준일 {b['asof']}, 앞 점수 {past[-1] if past else '없음'}, 급락 비율의 S&P 500 전체 값 {num(b.get('crash') and 100 * b['crash'])}%",
         "문제|기호|펀더멘털 점수|앞 점수와의 차이|등급|기술적 분석 점수|앞 점수와의 차이|등급|급락 비율%|펀더멘털이 본 것"]
    for k, v in q["sets"].items():
        for n in v:
            r = by[n]; e = x["rows"].get(n) or {}; why = "; ".join(f"{a}: {c}" for a, c in e.get("tx", []) if a != "기대")
            t.append("|".join([k, n, num(now[n][0]), dif(n, 0), G.get(r["f"], "모름"), num(now[n][1]), dif(n, 1), G.get(r["c"], "모름"), num(None if r.get("cr") is None else 100 * r["cr"]), f"{why} ({e['up']})" if why and e.get("up") else why or "모름"]))
    t.append("[앞 90일의 공시] " + ("이번 주는 수집하지 못함. 공시가 없었다는 뜻이 아님" if filings is None else "S&P 500 모두를 확인함. 목록에 없으면 해당 공시가 없었음\n종류|기호|접수|뒤에 낸 보고서|원문\n" + "\n".join("|".join((r[0], r[1], r[2], r[4], r[5])) for r in filings)))
    done = [r for r in C.score(root, C.prices(HUB))["all"] if r["weeks"]] if C.chain(root) else []
    t.append("[이 시합의 지난 성적, 20거래일이 다 지난 주만] " + (json.dumps(done, ensure_ascii=False) if done else "아직 없음"))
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
    msgs, text, seen, box, used = [{"role": "user", "content": prompt}], [], [], None, {"turns": 0, "in": 0, "out": 0, "search": 0}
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
        meter.add(model, a["usage"], label, key=name); seen.append(a["model"]); u = a["usage"]
        for x, v in (("turns", 1), ("in", sum(u.get(z) or 0 for z in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))), ("out", u["output_tokens"]), ("search", (u.get("server_tool_use") or {}).get("web_search_requests", 0))): used[x] += v
        box = (a.get("container") or {}).get("id") or box
        text += [b["text"] for b in a["content"] if b["type"] == "text"]
        if a["stop_reason"] != "pause_turn": break
        msgs = msgs + [{"role": "assistant", "content": a["content"]}]
    if a["stop_reason"] != "end_turn": raise SystemExit(f"{label}: 답이 끝나지 않음({a['stop_reason']})")
    assert set(seen) == {seen[0]}; full = "".join(text)
    return seen[0], full, used, CA.parse_json(full[full.rindex('{"answers"'):] if '{"answers"' in full else full)

def ask_arm(root, week, q, meter, arm, prompt, inputs):
    """꼴이 틀린 답은 한 번만 다시 묻는다. 잠그기의 검사를 임시 폴더에서 먼저 해 본다."""
    for _ in range(2):
        at = dt.datetime.now(C.KST).isoformat()
        try:
            model, full, used, a = call(meter, arm, prompt)
            r = {"arm": arm, "model": model, "effort": EFFORT, "prompt": prompt, "run_at": at, "inputs": inputs, "text": full, "used": used, "answers": a["answers"]}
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
    due = "정보 마감은 " + now().strftime("%Y-%m-%d %H:%M") + "(한국 시각)입니다. 이때까지 공개된 사실과 그때 확인할 수 있던 자료만 쓰세요. 앞으로 예정된 일은 이미 알려진 일정과 전망까지만 쓰세요."
    trig = TRIG.replace("{until}", (dt.date.fromisoformat(week) + dt.timedelta(days=30)).isoformat())
    put = {"ask": due + "\n" + sheet(q) + "\n\n" + FORM, "good": f"{GOOD}\n\n{due}\n[문제]\n{sheet(q)}\n\n[시세 표, {last} 종가까지]\n{tab}\n\n{trig}"}
    put["stack"] = put["good"].replace("\n\n" + trig, f"\n\n{STACK}\n\n[쌓은 자료]\n{own}\n\n{trig}")
    inp = {"ask": [], "good": [{"name": "시세 표", "published_at": px_at, "sha256": C.sha(tab)}]}
    inp["stack"] = inp["good"] + [{"name": "석스 콜 점수와 공시, 지난 성적", "published_at": made, "sha256": C.sha(own)}]
    if dry:
        for k, v in put.items():
            with open(f"{d}/dry_{k}.txt", "w", encoding="utf-8") as f: f.write(v)
        print({k: len(v) for k, v in put.items()}, "단순 기준", list(base(q, px, week).items())[:3]); return
    if not os.path.exists(f"{d}/base.json"):
        C.lock(root, week, {"arm": "base", "model": "코드", "prompt": base.__doc__, "run_at": now().isoformat(), "inputs": inp["good"], "answers": base(q, px, week)})
    meter = CA.Meter("contest", "weekly", target=week, bucket="misc"); bad = []
    for group in (("ask",), ("good", "stack")):                                                     # 주된 승부의 두 자리는 같은 때에 묻고 함께 잠근다
        if os.path.exists(f"{d}/{group[-1]}.json"): continue
        order = random.Random(q["seed"]).sample(group, len(group))                                   # 묻는 차례는 주마다 무작위
        got = [ask_arm(root, week, q, meter, arm, put[arm], inp[arm]) for arm in order]
        if None in got: bad += group; continue
        for a in got: C.lock(root, week, a)
    print(f"{week} 쓴 돈 ${meter.usd}, 공시 {'자료 없음' if fl is None else len(fl)}")
    if bad: raise SystemExit(f"잠그지 못한 자리: {bad}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("do", choices=["run"]); p.add_argument("--week", default=last_sat())
    p.add_argument("--root"); p.add_argument("--dry", action="store_true"); a = p.parse_args(); run(a.week, a.root or f"{HERE}/{'practice' if a.week < FIRST else 'data'}", a.dry)
