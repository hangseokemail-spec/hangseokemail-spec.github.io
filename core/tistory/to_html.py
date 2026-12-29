#!/usr/bin/env python3
"""공개된 석스 브리프(layout 4)의 기사 하나를 티스토리 글 하나로 옮긴다. 본문은 고치지 않는다. 그리는 일은 viz.py.

준비:    python3 core/tistory/to_html.py make <판.json> <나갈파일.json> [아스트라의 설계 viz.json]
올린 뒤:  python3 core/tistory/to_html.py done <열쇠> <글주소>          posted.json에 적어 두 번 올리지 않는다
맡길 글:  python3 core/tistory/to_html.py prompt <판.json>              아스트라에게 줄 글을 찍는다
"""
import hashlib, json, pathlib, re, sys

import viz

HERE = pathlib.Path(__file__).parent
LEDGER = HERE / "posted.json"
FOOT = "공부하려고 쓴 글이며 특정 종목을 사거나 팔라는 권유가 아닙니다."
MAX = 8


def key(date, title):
    return date + "-" + hashlib.sha256(re.sub(r"\s+", "", title).encode()).hexdigest()[:10]


# 석스님 12/29 20:35 "ai 냄새를 완전히 제거해야 해". 기사 원문에 나오는 회사 이름은 남는다
MADE_BY = re.compile(r"AI\s*기자|인공지능\s*기자|\(AI\)|AI가 (?:쓴|쓰고|만든|작성)|석스\s*브리프|클로드|앤트로픽|오픈AI|오퍼스|아스트라(?!제네카)|챗GPT|제미나이|네온|피클|뮤즈|그록|"
                     r"Claude|Anthropic|OpenAI|Opus|Astra(?!Zeneca)|ChatGPT|Gemini|Neon|Grok|Blender|Higgsfield", re.I)


def leaks(post, a):
    """만든 쪽을 알리는 말 가운데 기사 원문에 없는 것. 기자 이름은 원문에 있어도 걸린다"""
    page = json.dumps([post["title"], post["tags"], post["html"]], ensure_ascii=False)
    src = json.dumps([a.get(k) for k in ("title", "what", "why", "watch", "text", "line", "us", "fig", "keys")], ensure_ascii=False)
    bad = {m[0] for m in MADE_BY.finditer(page) if m[0] not in src or "기자" in m[0]}
    return sorted(bad | {n for n in (a.get("reporter"),) if n and n in page})


def foot():
    return viz.txt(FOOT, 14, viz.SUB, 400, "margin-top:36px;")


def study(front, plan):
    """공부거리: 장들을 이어 한 편으로 만든다"""
    st = front["study"]
    out = [viz.lead(st["line"])] + [viz.para(c) for t in st.get("text", []) for c in viz.chunks(t)]
    out += [viz.brief_fig(st["fig"])] if st.get("fig") else []
    for h in front["hot"]:
        out += [viz.head(h["title"]), viz.txt(h["line"], 18, viz.SUB, 500, "margin-bottom:18px;")]
        out += [viz.para(c) for t in h["text"] for c in viz.chunks(t)]
        out += [viz.brief_fig(h["fig"])] if h.get("fig") else []
        out += [viz.card(h["so"], "", "여기서 가져갈 것")] if h.get("so") else []
    return "\n".join(out)


def tags(a):
    us = a.get("us") or []
    t = ["미국주식", a.get("beat")] + [u["name"] for u in us] + [u.get("t") for u in us]
    return list(dict.fromkeys(re.sub(r"[\s,#]", "", x) for x in t if x))[:10]


def posted():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {}


def load(src):
    d = json.loads(pathlib.Path(src).read_text())
    if d.get("layout") != 4:
        sys.exit("새 방식(layout 4)의 판이 아니라 올리지 않음")
    return d.get("edition") or pathlib.Path(src).stem, d["front"]


def make(src, out, plan=None):
    (date, front), had = load(src), posted()
    plan = json.loads(pathlib.Path(plan).read_text()) if plan else {}
    if front.get("kind") == "study":
        arts = [({**front["study"], "rank": 1}, study(front, plan))]
    else:
        arts = [(a, viz.caption(plan.get(str(a["rank"]))) + viz.body(a, plan.get(str(a["rank"])))) for a in sorted(front["hot"], key=lambda a: a["rank"])[:MAX]]
    todo = [{"key": key(date, a["title"]), "rank": a["rank"], "title": a["title"], "tags": tags(a), "html": text + foot()}
            for a, text in arts if key(date, a["title"]) not in had]
    src_of = {key(date, a["title"]): a for a, _ in arts}
    for t in todo:
        if bad := leaks(t, src_of[t["key"]]):
            sys.exit(f"{t['rank']}번 글에 만든 쪽을 알리는 말이 있어 멈춤: {', '.join(bad)}")
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(todo, ensure_ascii=False, indent=1) + "\n")
    print(f"올릴 글 {len(todo)}편")


def prompt(src):
    use = ("rank", "title", "what", "why", "watch", "text", "fig", "us", "keys", "guess")
    print((HERE / "viz_prompt.md").read_text())
    print(json.dumps([{k: a[k] for k in use if k in a} for a in load(src)[1]["hot"]], ensure_ascii=False, indent=1))


def done(k, url):
    p = posted()
    p[k] = url
    LEDGER.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    {"make": make, "done": done, "prompt": prompt}[sys.argv[1]](*sys.argv[2:])
