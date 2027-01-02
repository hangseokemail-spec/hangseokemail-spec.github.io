"""기사 하나를 시각 자료가 들어간 티스토리 글로 그린다. AI를 부르지 않는다.

티스토리 편집기는 svg, script, 빈 태그를 지운다. 그래서 그림은 모두 inline style을 쓴 div로 그리고 칸마다 &nbsp;를 둔다.
아스트라가 만든 블록(viz_prompt.md)은 check_block을 통과한 것만 싣는다: 숫자가 본문에 있는지, 막대 길이가 적힌 숫자와 맞는지.
"""
import html
import re

INK, SUB, GREEN, SAND, PAPER, LINE = "#1d2521", "#5d665f", "#1f5c4a", "#c9bfa8", "#f7f4ec", "#e4dfd2"
UP, DOWN = "#c8402f", "#2b5fa8"          # 한국식: 오르면 빨강, 내리면 파랑


def esc(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(str(s), quote=True))


def div(style, inner="&nbsp;"):
    return f'<div style="{style}">{inner}</div>'


def txt(s, size=16, color=INK, weight=400, extra=""):
    return div(f"font-size:{size}px;line-height:1.55;word-break:normal;color:{color};font-weight:{weight};{extra}", esc(s))


def card(title, inner, kind=""):
    """신문 그래픽처럼 얇은 검은 선과 제목만 둔다. 상자, 바탕색, 색 띠는 쓰지 않는다"""
    head = (txt(kind, 14, SUB, 500, "margin-bottom:2px;") if kind else "") + txt(title, 18, INK, 700, "margin-bottom:16px;line-height:1.4;word-break:keep-all;")
    return div(f"margin:30px 0 40px;padding:12px 0 18px;border-top:2px solid {INK};border-bottom:1px solid #cfcac0;text-align:left;", head + inner)


# ── 숫자 검사 ──────────────────────────────────────────
def nums(s):
    return re.findall(r"\d+(?:\.\d+)*", str(s).replace(",", ""))


def value(s):
    """'1억4,770만 달러' → 147700000. 숫자가 하나로 읽히지 않으면 None"""
    s = str(s).replace(",", "").replace(" ", "")
    m = re.fullmatch(r"[^\d]*?(-?)((?:\d+(?:\.\d+)?(?:조|억|만)?)+)[^\d]*", s)
    if not m:
        return None
    unit = {"조": 1e12, "억": 1e8, "만": 1e4, "": 1}
    parts = re.findall(r"(\d+(?:\.\d+)?)(조|억|만)?", m[2])
    if len(parts) > 1 and any(not u for _, u in parts[:-1]):
        return None
    return sum(float(n) * unit[u or ""] for n, u in parts)


def same_scale(pairs):
    """[(v, 표시 글자)]의 비율이 서로 맞는가"""
    got = [(abs(float(v)), value(s)) for v, s in pairs]
    if any(b is None for _, b in got):
        return False
    top = max(a for a, _ in got), max(b for _, b in got)
    return top[0] > 0 and top[1] > 0 and all(abs(a / top[0] - b / top[1]) < 0.02 for a, b in got)


def words(b):
    skip = ("was", "now", "min", "max", "step", "type", "after", "v", "from", "to", "on", "dir", "way")
    if isinstance(b, dict):
        return " ".join(words(v) for k, v in b.items() if k not in skip)
    if isinstance(b, list):
        return " ".join(words(x) for x in b)
    return str(b)


def spread(s):
    """숫자 견주기용. 2026.12.27은 12월 27일로도 쓸 수 있다"""
    got = set(nums(s))
    for d in re.findall(r"\d{4}(?:\.\d{1,2}){1,2}", s):
        got |= set(d.split("."))
    return got


def check_parts(parts, a):
    """다듬은 본문에 원문에 없는 숫자가 들어갔는가"""
    have = spread(" ".join(a["text"]))
    return sorted({n for p in parts for t in [p.get("head", "")] + p["paras"] for n in nums(t)} - have)


def check_block(b, article, n=None):
    """실을 수 있으면 '', 아니면 까닭"""
    have = spread(" ".join(article["text"] + [article.get("what", ""), article.get("why", ""), article.get("watch", "")]))
    miss = [n for n in nums(words(b)) if n not in have]
    if miss:
        return "본문에 없는 숫자 " + ", ".join(miss)
    if b["type"] not in DRAW:
        return "모르는 종류"
    if not 0 <= b.get("after", -1) < (n or len(article["text"])):
        return "자리가 없음"
    if b["type"] == "bars" and not same_scale([(r["v"], r["show"]) for r in b["rows"]]):
        return "막대 길이와 숫자가 다름"
    if b["type"] == "share" and not same_scale([(r["v"], r["show"]) for r in b["parts"]]):
        return "비중과 숫자가 다름"
    if b["type"] == "change" and not all(same_scale([(r["from"], r["show_from"]), (r["to"], r["show_to"])]) for r in b["rows"]):
        return "앞뒤 길이와 숫자가 다름"
    if b["type"] == "dots" and not all(value(r["show_" + k].lstrip("-")) == abs(r[k]) and b["min"] <= r[k] <= b["max"] for r in b["rows"] for k in ("from", "to")):
        return "점 자리와 숫자가 다름"
    return ""


# ── 그림 ──────────────────────────────────────────────
def bar(width, color, h=22):
    return f'<span style="display:inline-block;vertical-align:top;height:{h}px;width:{width:.1f}%;background:{color};">&nbsp;</span>'


def track(inner, h=22):
    return div(f"font-size:0;line-height:0;white-space:nowrap;height:{h}px;overflow:hidden;", inner)


def pair(left, right, color=INK):
    return ('<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:6px;">'
            f'<span style="font-size:16px;color:{SUB};line-height:1.4;">{esc(left)}</span>'
            f'<span style="font-size:20px;font-weight:700;color:{color};line-height:1.3;white-space:nowrap;">{esc(right)}</span></div>')


def bars(b):
    top = max(abs(float(r["v"])) for r in b["rows"]) or 1
    out = ""
    for r in b["rows"]:
        d = r.get("dir")
        c = UP if d == "up" else DOWN if d == "down" else GREEN if r.get("on", not any(x.get("on") for x in b["rows"])) else SAND
        mark = "▲ " if d == "up" else "▼ " if d == "down" else ""
        out += div("margin-bottom:16px;", pair(r["label"], mark + str(r["show"]), c if d else INK) + track(bar(max(1, abs(float(r["v"])) / top * 100), c)))
    small = [b[k] for k in ("unit", "note", "foot") if b.get(k) and not all(str(b[k]) in str(r["show"]) for r in b["rows"])]
    return out + "".join(txt(s, 15, SUB) for s in small)


def share(b):
    total = sum(abs(float(p["v"])) for p in b["parts"]) or 1
    on = any(p.get("on") for p in b["parts"])
    col = [GREEN if p.get("on") or not on and i == 0 else (SAND, "#a89c80", "#8b9a8f")[i % 3] for i, p in enumerate(b["parts"])]
    line = track("".join(bar(abs(float(p["v"])) / total * 100, c, 44) for p, c in zip(b["parts"], col)), 44)
    keys = "".join(div("flex:1 1 130px;border-left:4px solid %s;padding-left:10px;" % c, txt(p["name"], 15, SUB, 400, "word-break:keep-all;") + txt(p["show"], 22, INK, 700))
                   for p, c in zip(b["parts"], col))
    return line + div("display:flex;flex-wrap:wrap;gap:14px;margin-top:16px;", keys)


def change(b):
    out = ""
    for r in b["rows"]:
        a, z = float(r["from"]), float(r["to"])
        top, c = max(abs(a), abs(z)) or 1, UP if z > a else DOWN if z < a else GREEN
        out += div("margin-bottom:20px;", txt(r["label"], 15, SUB, 500, "margin-bottom:6px;")
                   + div("display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px;",
                         f'<span style="font-size:18px;color:{SUB};">{esc(r["show_from"])}</span><span style="font-size:16px;color:{c};">{"▲" if z > a else "▼" if z < a else "="}</span>'
                         f'<span style="font-size:26px;font-weight:700;color:{c};line-height:1.2;">{esc(r["show_to"])}</span>')
                   + (track(bar(a / top * 100, SAND, 10), 10) + div("height:4px;font-size:0;line-height:0;") + track(bar(z / top * 100, c, 10), 10) if min(a, z) > 0 else ""))
    return out


def dots(b):
    """눈금 하나에 앞(빈 점)과 뒤(찬 점). 음수가 있거나 크기가 다른 지수를 함께 보일 때"""
    lo, wide, out = b["min"], b["max"] - b["min"], ""
    dot = lambda fill: f'<span style="display:inline-block;vertical-align:top;box-sizing:border-box;width:14px;height:14px;border-radius:50%;border:3px solid {INK};background:{INK if fill else "#ffffff"};">&nbsp;</span>'
    for r in b["rows"]:
        x, y = sorted((r["from"], r["to"]))
        gap = lambda w, css="": f'<span style="display:inline-block;vertical-align:top;height:14px;width:{w};{css}">&nbsp;</span>'
        out += div("margin-bottom:18px;", '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:6px;">'
                   f'<span style="font-size:16px;color:{INK};">{esc(r["label"])}</span><span style="font-size:16px;color:{SUB};">{esc(r["show_from"])}에서 <strong style="font-size:19px;color:{INK};">{esc(r["show_to"])}</strong></span></div>'
                   + div(f"font-size:0;line-height:0;white-space:nowrap;height:14px;background:linear-gradient({LINE},{LINE}) 0 6px/100% 2px no-repeat;",
                         gap(f"calc({(x - lo) / wide * 100:.2f}% - 7px)") + dot(r["from"] > r["to"]) + gap(f"calc({(y - x) / wide * 100:.2f}% - 14px)", f"background:linear-gradient({INK},{INK}) 0 5px/100% 3px no-repeat;") + dot(r["to"] >= r["from"])))
    marks = range(b["min"], b["max"] + 1, b["step"])
    side = lambda v: "flex-start" if v == b["min"] else "flex-end" if v == b["max"] else "center"
    ticks = "".join(f'<span style="width:0;display:flex;white-space:nowrap;justify-content:{side(v)};">{v}</span>' for v in marks)
    return out + div(f"display:flex;justify-content:space-between;font-size:14px;color:{SUB};line-height:1.4;margin-bottom:8px;", ticks) + txt(f'빈 점은 {b["was"]}, 찬 점은 {b["now"]}', 15, SUB)


def timeline(b):
    out = ""
    for i, x in enumerate(b["items"]):
        c = GREEN if x.get("on") else SAND
        out += (f'<div style="border-left:3px solid {c};padding:0 0 {0 if i == len(b["items"]) - 1 else 20}px 16px;">'
                + txt(x["at"], 17, GREEN if x.get("on") else INK, 700) + txt(x["t"], 16) + (txt(x["v"], 15, SUB) if x.get("v") else "") + "</div>")
    return out


def versus(b):
    out = ""
    for i, s in enumerate(b["sides"]):
        pts = "".join(txt(p, 16, INK, 400, "margin-top:4px;") for p in s["points"])
        out += div("flex:1 1 220px;", txt(s["name"], 17, INK, 700) + txt(s["head"], 16, GREEN, 700, "margin-bottom:4px;") + pts)
    return div("display:flex;flex-wrap:wrap;gap:20px 32px;", out)


DRAW = {"bars": bars, "share": share, "change": change, "dots": dots, "timeline": timeline, "versus": versus}


def block(b):
    return card(b["title"], DRAW[b["type"]](b))


def unit_once(f):
    """값에 이미 '억'이 있으면 설명의 '억 달러'는 '달러'로"""
    big = any(re.search("[억만]", str(r.get("show", ""))) for r in f["rows"])
    return {**f, **{k: re.sub(r"(?:억|만) (달러|세제곱피트)", r"\1", f[k]) for k in ("note", "foot", "unit") if big and f.get(k)}}


def brief_fig(f):
    """브리프에 이미 있는 그림. 이어 붙인 막대도 읽는다"""
    f = unit_once(f)
    if not any(r.get("parts") for r in f["rows"]):
        return card(f["title"], bars(f))
    top = max(sum(p["v"] for p in r["parts"]) for r in f["rows"])
    out = ""
    for r in f["rows"]:
        cells = "".join(bar(p["v"] / top * 100, GREEN if p.get("on") else SAND) for p in r["parts"])
        out += div("margin-bottom:16px;", pair(r["label"], r["show"]) + track(cells) + txt(", ".join(f'{p["name"]} {p["v"]}' for p in r["parts"]), 15, SUB))
    return card(f["title"], out + "".join(txt(f[k], 15, SUB) for k in ("note", "foot") if f.get(k)))


# ── 본문 ──────────────────────────────────────────────
def chunks(p, limit=95):
    """긴 문단을 문장 끝에서 나눠 한 덩어리를 짧게 한다. 글자는 바꾸지 않는다"""
    out, cur = [], ""
    for s in re.split(r"(?<=[다요까오죠]\.)\s+", p):
        if cur and len(cur) + len(s) > limit:
            out.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur and out and len(cur) < 28:
        out[-1] += " " + cur
    elif cur:
        out.append(cur)
    return out


def para(s):
    # 이 블로그의 PC 스킨은 p의 바깥 간격과 안쪽 간격을 0으로 덮어써 문단이 붙는다. 그래서 div로 쓴다
    return div(f"font-size:18px;line-height:1.9;color:{INK};padding:0 0 22px;text-align:justify;text-justify:inter-character;word-break:normal;", esc(s))


def head(s):
    return f'<h3 data-ke-size="size23" style="font-size:24px;line-height:1.4;font-weight:700;color:{INK};word-break:keep-all;margin:40px 0 16px;">{esc(s)}</h3>'


def caption(plan):
    """첫 그림(편집기에 따로 붙인다) 바로 아래 설명. 사진의 때와 곳, 출처도 여기"""
    c = ((plan or {}).get("cover") or {}).get("caption")
    return txt(c, 14, SUB, 400, "margin:0 0 6px;") + "\n" if c else ""


def lead(s):
    """맨 위 한 문장. 본문 첫 문단과 겹치지 않게"""
    return div(f"margin:10px 0 30px;font-size:21px;line-height:1.6;font-weight:700;color:{INK};word-break:keep-all;", esc(s))


def companies(us):
    out = ""
    for i, u in enumerate(us):
        name = f'<span style="font-size:17px;font-weight:700;color:{INK};">{esc(u["name"])}</span>' + (f' <span style="font-size:14px;color:{SUB};">{esc(u["t"])}</span>' if u.get("t") and u["t"] != u["name"] else "")
        out += div(f"padding:{0 if not i else 12}px 0 {0 if i == len(us) - 1 else 12}px;" + ("" if i == len(us) - 1 else f"border-bottom:1px solid {LINE};"),
                   '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;"><span>' + name + f'</span><span style="font-size:16px;font-weight:700;color:{INK};white-space:nowrap;">{esc(u["way"])}</span></div>' + txt(u["why"], 16, SUB))
    return card("관련 미국 종목", out)


def guess(g, why=""):
    """확률은 근거를 한 줄 적을 수 있을 때만 싣는다"""
    _, m, d = str(g["by"]).split("-")
    odds = f' {why} 그래서 {int(m)}월 {int(d)}일까지 이대로일 가능성을 {g["p"]}%로 본다.' if why else ""
    return para(re.sub(r"한다\.$", "할 것으로 본다.", g["say"]) + odds + " " + g["wrong"].replace("틀린 것이다", "이 예측은 틀린다"))


def fig_place(a, used):
    """그림 숫자가 가장 많이 나오는 문단 뒤. 이미 블록이 있으면 다음으로 많은 문단"""
    want = set(nums(words(a["fig"])))
    order = sorted(range(len(a["text"])), key=lambda i: (-len(want & set(nums(a["text"][i]))), i))
    return next((i for i in order if i not in used), order[0])


def body(a, plan=None, log=print):
    """a: 기사, plan: 그날의 설계 {lead, parts:[{head, paras}], blocks, fig_after, nofig, cover} 또는 없음"""
    plan = plan or {}
    parts = plan.get("parts")
    if parts and (bad := check_parts(parts, a)):
        raise SystemExit(f'{a["title"]}: 다듬은 본문에 원문에 없는 숫자 {", ".join(bad)}')
    parts = parts or [{"paras": [t]} for t in a["text"]]
    n, at = len(parts), {}
    for b in plan.get("blocks", []):
        try:
            bad = check_block(b, a, n)
        except (KeyError, TypeError, ValueError) as e:
            bad = f"모양이 다름 {e}"
        if not bad and b["after"] in at:
            bad = "한 묶음 뒤에 그림이 둘"
        if bad:
            log(f"  뺀 그림 [{b.get('title')}]: {bad}")
        else:
            at[b["after"]] = block(b)
    if a.get("fig") and not plan.get("nofig"):
        i = min(plan.get("fig_after", fig_place(a, at)), n - 1)
        at[i] = at.get(i, "") + brief_fig({**a["fig"], "rows": [{**r, "dir": plan.get("fig_dir")} for r in a["fig"]["rows"]]})
    out = [lead(plan.get("lead") or a["what"])]
    for i, p in enumerate(parts):
        out += [head(p["head"])] if p.get("head") else []
        out += [para(t) for t in p["paras"]] + [at.get(i, "")]
    out += [guess(a["guess"], plan.get("guess_why", "")) if a.get("guess") else "", companies(a["us"]) if a.get("us") else ""]
    return "\n".join(x for x in out if x)
