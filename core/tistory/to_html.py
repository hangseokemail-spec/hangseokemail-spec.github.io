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
FOOT = ("이 글은 AI가 쓰고 석스 브리프에 실린 글입니다. 공부와 정보 공유를 위한 것이며 "
        "특정 종목을 사거나 팔라는 권유가 아닙니다. 투자의 결정과 책임은 읽는 분에게 있습니다.")
MAX = 8


def key(date, title):
    return date + "-" + hashlib.sha256(re.sub(r"\s+", "", title).encode()).hexdigest()[:10]


def who(a):
    """기자 이름표를 쓰되 AI라는 것을 숨기지 않는다"""
    return f'{a["reporter"]}(AI 기자)' if a.get("reporter") else a["writer"] + "(AI)"


def foot(date, a):
    return viz.div(f"margin-top:44px;padding-top:16px;border-top:1px solid {viz.LINE};",
                   viz.txt(f"글 {who(a)} · 석스 브리프 {date}", 14, viz.SUB, 700) + viz.txt(FOOT, 14, viz.SUB))


def study(front, plan):
    """공부거리: 장들을 이어 한 편으로 만든다"""
    st = front["study"]
    out = [viz.txt(st["line"], 20, viz.SUB, 500, "margin:8px 0 24px;")] + [viz.para(c) for t in st.get("text", []) for c in viz.chunks(t)]
    out += [viz.brief_fig(st["fig"])] if st.get("fig") else []
    for h in front["hot"]:
        out += [viz.head(h["title"]), viz.txt(h["line"], 18, viz.SUB, 500, "margin-bottom:18px;")]
        out += [viz.para(c) for t in h["text"] for c in viz.chunks(t)]
        out += [viz.brief_fig(h["fig"])] if h.get("fig") else []
        out += [viz.card(h["so"], "", "여기서 가져갈 것")] if h.get("so") else []
    return "\n".join(out)


def tags(a):
    us = a.get("us") or []
    t = ["미국주식", a.get("beat")] + [u["name"] for u in us] + [u.get("t") for u in us] + ["석스브리프"]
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
        arts = [(a, viz.body(a, plan.get(str(a["rank"])))) for a in sorted(front["hot"], key=lambda a: a["rank"])[:MAX]]
    todo = [{"key": key(date, a["title"]), "rank": a["rank"], "title": a["title"], "tags": tags(a), "html": text + foot(date, a)}
            for a, text in arts if key(date, a["title"]) not in had]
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
