#!/usr/bin/env python3
"""공개된 석스 브리프(layout 4)의 기사를 티스토리 글(HTML)로 옮긴다. 글은 고치지 않고, AI도 부르지 않는다.

준비:    python3 core/tistory/to_html.py make <판.json> <나갈파일.json>    올릴 글 목록(제목, 태그, 본문)을 만든다
올린 뒤:  python3 core/tistory/to_html.py done <열쇠> <글주소>          posted.json에 적어 두 번 올리지 않는다
"""
import hashlib, html, json, pathlib, re, sys

LEDGER = pathlib.Path(__file__).parent / "posted.json"
FOOT = ("이 글은 AI가 쓰고 석스 브리프에 실린 글입니다. 공부와 정보 공유를 위한 것이며 "
        "특정 종목을 사거나 팔라는 권유가 아닙니다. 투자의 결정과 책임은 읽는 분에게 있습니다.")
MAX = 8


def esc(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(str(s), quote=True))


def para(s, size=16):
    # 티스토리 편집기는 빈 span을 지우고, 이 블로그 스킨은 문단 사이를 띄우지 않는다
    return f'<p data-ke-size="size{size}" style="margin-bottom:1em">{esc(s)}</p>'


def key(date, title):
    return date + "-" + hashlib.sha256(re.sub(r"\s+", "", title).encode()).hexdigest()[:10]


def figure(f):
    if not f or not f.get("rows"):
        return ""
    bars = [r.get("parts") or [{"v": r["v"], "on": r.get("on")}] for r in f["rows"]]
    top = max(sum(abs(float(x["v"])) for x in b) for b in bars) or 1
    rows = ""
    for r, b in zip(f["rows"], bars):
        names = ", ".join(f'{x["name"]} {x["v"]}' for x in b if x.get("name"))
        cells = "".join(
            f'<span style="display:inline-block;height:14px;width:{abs(float(x["v"])) / top * 100:.1f}%;'
            f'background:{"#1f5c4a" if x.get("on") else "#b9ae97"}">&nbsp;</span>' for x in b)
        rows += (f'<div style="margin:10px 0"><div style="font-size:14px">{esc(r["label"])} '
                 f'<strong>{esc(r.get("show", r.get("v", "")))}</strong>{" (" + esc(names) + ")" if names else ""}</div>'
                 f'<div style="font-size:0;white-space:nowrap">{cells}</div></div>')
    small = "".join(f'<div style="font-size:13px;color:#666">{esc(f[k])}</div>' for k in ("note", "foot") if f.get(k))
    return f'<div style="margin:24px 0"><strong>{esc(f.get("title", ""))}</strong>{rows}{small}</div>'


def source(s):
    name, url = esc(s["name"]), s.get("url") or ""
    if re.match(r"https?://", url):
        name = f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{name}</a>'
    return f'<li>{name}{", " + esc(s["at"]) if s.get("at") else ""}</li>'


def items(title, rows):
    return f"<p data-ke-size=\"size16\"><strong>{title}</strong></p><ul>" + "".join(f"<li>{esc(r)}</li>" for r in rows) + "</ul>" if rows else ""


def who(a):
    """기자 이름표를 쓰되 AI라는 것을 숨기지 않는다. 옛 판에는 이름표가 없어 AI 이름을 쓴다."""
    if not a.get("reporter"):
        return a["writer"]
    return f'{a["reporter"]}(AI 기자)' + (f', {a["beat"]}' if a.get("beat") else "")


def story(a):
    """새 칸(what, why, watch)과 옛 칸(line, so)을 모두 읽는다. 하루 총평(editorial)은 올리지 않는다."""
    lead, big = a.get("what") or a.get("line"), a.get("big")
    out = [f'<blockquote data-ke-style="style2">{esc(lead)}</blockquote>' if lead else ""]
    out += [para(t) for t in a.get("text", [])]
    if a.get("fig"):
        out.append(figure(a["fig"]))
    elif big:
        out.append(para(f'**{big["show"]}** {big["label"]}'))
    out.append(items("핵심 숫자", [" ".join(filter(None, (k.get("at"), k["t"], f'**{k["v"]}**'))) for k in a.get("keys") or []]))
    out += [para(name + a[k]) for k, name in (("so", ""), ("why", "**왜** "), ("watch", "**볼 것** ")) if a.get(k)]
    out.append(items("영향을 받는 미국 기업", [f'**{u["name"]}{"(" + u["t"] + ")" if u.get("t") else ""}** {u["way"]}. {u["why"]}' for u in a.get("us") or []]))
    g = a.get("guess")
    if g:
        out.append(para(f'**예측** {g["say"]} ({g["by"]}까지, 확률 {g["p"]}%) 틀렸다고 볼 신호: {g["wrong"]}'))
    return out


def wrap(date, title, name, parts, src):
    if not src:
        raise ValueError("출처가 없는 기사: " + title)
    links = list(dict.fromkeys(map(source, src)))
    parts = parts + ["<h3>출처</h3>", "<ul>" + "".join(links) + "</ul>",
                     '<hr data-ke-type="horizontalRule" data-ke-style="style1">',
                     para(f"글: {name} · 석스 브리프 {date}", 14), para(FOOT, 14)]
    return "\n".join(p for p in parts if p)


def page(date, a):
    return wrap(date, a["title"], who(a), story(a), a.get("src"))


def study(date, front):
    """공부거리: 장들을 이어 한 편으로 만든다."""
    st, parts, src = front["study"], story(front["study"]), []
    for h in front["hot"]:
        parts += [f'<h2 data-ke-size="size26">{esc(h["title"])}</h2>'] + story(h)
        src += h.get("src", [])
    return wrap(date, st["title"], who(st), parts, src)


def tags(a):
    us = a.get("us") or []
    t = ["미국주식", a.get("beat")] + [u["name"] for u in us] + [u.get("t") for u in us] + ["석스브리프"]
    return list(dict.fromkeys(re.sub(r"[\s,#]", "", x) for x in t if x))[:10]


def posted():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {}


def make(src, out):
    d = json.loads(pathlib.Path(src).read_text())
    if d.get("layout") != 4:
        sys.exit("새 방식(layout 4)의 판이 아니라 올리지 않음")
    date, had, out = d.get("edition") or pathlib.Path(src).stem, posted(), pathlib.Path(out)
    front, todo = d["front"], []
    if front.get("kind") == "study":
        arts = [({**front["study"], "rank": 1}, study(date, front))]
    else:
        arts = [(a, page(date, a)) for a in sorted(front["hot"], key=lambda a: a["rank"])[:MAX]]
    for a, text in arts:
        k = key(date, a["title"])
        if k not in had:
            todo.append({"key": k, "rank": a["rank"], "title": a["title"], "tags": tags(a), "html": text})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(todo, ensure_ascii=False, indent=1) + "\n")
    print(f"올릴 글 {len(todo)}편")


def done(k, url):
    p = posted()
    p[k] = url
    LEDGER.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    {"make": make, "done": done}[sys.argv[1]](*sys.argv[2:4])
