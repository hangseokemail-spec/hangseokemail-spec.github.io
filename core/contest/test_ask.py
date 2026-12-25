"""API와 SEC에 붙지 않고 한 주를 처음부터 끝까지 돌려 본다. 답은 지어낸 것이라 임시 폴더에만 둔다.  python3 core/contest/test_ask.py"""
import contextlib, datetime as dt, json, os, tempfile
import ask, contest as C, claude_api as CA

def sse(content, stop, **top):
    ev = [{"type": "message_start", "message": {"id": "m", "model": "claude-opus-5-6", "content": [], "usage": {"input_tokens": 10, "output_tokens": 1}, **top}}]
    for i, (b, ds) in enumerate(content):
        ev += [{"type": "content_block_start", "index": i, "content_block": b}] + [{"type": "content_block_delta", "index": i, "delta": d} for d in ds] + [{"type": "content_block_stop", "index": i}]
    ev += [{"type": "message_delta", "delta": {"stop_reason": stop}, "usage": {"output_tokens": 50}}, {"type": "message_stop"}]
    return [b"data: " + json.dumps(e, ensure_ascii=False).encode() + b"\n" for e in ev]

def main():
    week = (dt.date.fromisoformat(ask.last_sat()) + dt.timedelta(days=0 if dt.datetime.now(C.KST).weekday() in (5, 6) else 7)).isoformat()
    sent, broken = [], []
    with tempfile.TemporaryDirectory() as root:
        def fake(path, body, key, timeout=0):
            sent.append(json.loads(json.dumps(body))); p = body["messages"][0]["content"]
            if len(body["messages"]) == 1 and "[쌓은 자료]" in p:                                       # 검색이 길어 멈춘 답
                r = sse([({"type": "thinking", "thinking": "", "signature": ""}, [{"type": "signature_delta", "signature": "S"}]),
                         ({"type": "server_tool_use", "id": "x", "name": "web_search", "input": {}}, [{"type": "input_json_delta", "partial_json": '{"query": '}, {"type": "input_json_delta", "partial_json": '"가"}'}])], "pause_turn", container={"id": "box1"})
            else:
                q = C.load(f"{root}/weeks/{week}/q.json"); a = {"answers": {k: v[0] for k, v in q["sets"].items()}, "triggers": []}
                if "[시세 표" in p and not broken: broken.append(1); a["answers"]["1"] = "없는회사"       # 꼴이 틀린 첫 답
                t = "설명 {괄호} 뒤에\n" + json.dumps(a, ensure_ascii=False)
                r = sse([({"type": "text", "text": ""}, [{"type": "text_delta", "text": t[:30]}, {"type": "text_delta", "text": t[30:]}])], "end_turn")
            return contextlib.nullcontext(r)
        CA._req, CA.pick_key, CA.plan_call, CA._write_row, CA._check_alerts = fake, lambda: ("A", "k"), lambda m, b: (CA.tier(m), ""), lambda r: None, lambda: None
        ask.filings_of = lambda *a: None
        ask.run(week, root, False); n = len(sent)
        assert n == 5, n                                                                              # ask 1, good 2(한 번 틀림), stack 2(한 번 이어 받음)
        again = sent[-1]; assert again["container"] == "box1" and again["messages"][1]["content"][0]["signature"] == "S" and again["messages"][1]["content"][1]["input"] == {"query": "가"}
        assert sent[1]["tools"] == sent[-1]["tools"] and "[쌓은 자료]" not in sent[1]["messages"][0]["content"]
        C.verify(root); assert [r["arm"] for r in C.chain(root)] == ["base", "ask", "good", "stack"]
        ask.run(week, root, False); assert len(sent) == n                                              # 다시 돌려도 또 묻지 않는다
        CA.plan_call = lambda m, b: (CA.tier("work"), "낮춤")
        try: ask.call(CA.Meter("t", "t", ledger=False), "good", "x"); raise RuntimeError("낮은 모델로 물었음")
        except SystemExit: pass
    print("모두 통과")

if __name__ == "__main__": main()
