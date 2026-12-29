#!/usr/bin/env python3
"""공개된 석스 브리프(layout 4)의 기사를 티스토리 글(HTML)로 옮긴다. 글은 고치지 않고, AI도 부르지 않는다.

준비:    python3 core/tistory/to_html.py make <판.json> <나갈폴더>    올릴 글과 목록(list.json)을 만든다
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
    return f'<p data-ke-size="size{size}">{esc(s)}</p>'


def key(date, title):
    return date + "-" + hashlib.sha256(re.sub(r"\s+", "", title).encode()).hexdigest()[:10]


def figure(f):
    if not f or not f.get("rows"):
        return ""
    top = max(abs(float(r["v"])) for r in f["rows"]) or 1
    rows = ""
    for r in f["rows"]:
        w = max(1, round(abs(float(r["v"])) / top * 100))
        color = "#1f5c4a" if r.get("on") else "#b9ae97"
        rows += (f'<div style="margin:10px 0"><div style="font-size:14px">{esc(r["label"])} '
                 f'<strong>{esc(r.get("show", r["v"]))}</strong></div>'
                 f'<div style="height:14px;width:{w}%;background:{color}"></div></div>')
    note = f'<div style="font-size:13px;color:#666">{esc(f["note"])}</div>' if f.get("note") else ""
    return f'<div style="margin:24px 0"><strong>{esc(f.get("title", ""))}</strong>{rows}{note}</div>'


def source(s):
    name, url = esc(s["name"]), s.get("url") or ""
    if re.match(r"https?://", url):
        return f'<li><a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{name}</a></li>'
    return f'<li>{name}{", " + esc(s["at"]) if s.get("at") else ""}</li>'


def page(date, a):
    if not a.get("src"):
        raise ValueError("출처가 없는 기사: " + a["title"])
    parts = [f'<blockquote data-ke-style="style2">{esc(a["line"])}</blockquote>' if a.get("line") else ""]
    parts += [para(t) for t in a["text"]]
    parts += [figure(a.get("fig")), para(a["so"]) if a.get("so") else "",
              "<h3>출처</h3>", "<ul>" + "".join(map(source, a["src"])) + "</ul>",
              '<hr data-ke-type="horizontalRule" data-ke-style="style1">',
              para(f'글: {a["writer"]} · 석스 브리프 {date}', 14), para(FOOT, 14)]
    return "\n".join(p for p in parts if p)


def posted():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {}


def make(src, out):
    d = json.loads(pathlib.Path(src).read_text())
    if d.get("layout") != 4:
        sys.exit("새 방식(layout 4)의 판이 아니라 올리지 않음")
    date, had, out = d.get("edition") or pathlib.Path(src).stem, posted(), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    todo = []
    for a in sorted(d["front"]["hot"], key=lambda a: a["rank"])[:MAX]:
        k = key(date, a["title"])
        if k in had:
            continue
        (out / f"{k}.html").write_text(page(date, a))
        todo.append({"key": k, "rank": a["rank"], "title": a["title"], "file": f"{k}.html"})
    (out / "list.json").write_text(json.dumps(todo, ensure_ascii=False, indent=1))
    print(f"올릴 글 {len(todo)}편")


def done(k, url):
    p = posted()
    p[k] = url
    LEDGER.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    {"make": make, "done": done}[sys.argv[1]](*sys.argv[2:4])
