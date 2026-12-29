"""기사 하나를 시각 자료가 들어간 티스토리 글로 그린다. AI를 부르지 않는다.

티스토리 편집기는 svg, script, 빈 태그를 지운다. 그래서 그림은 모두 inline style을 쓴 div로 그리고 칸마다 &nbsp;를 둔다.
아스트라가 만든 블록(viz_prompt.md)은 check_block을 통과한 것만 싣는다: 숫자가 본문에 있는지, 막대 길이가 적힌 숫자와 맞는지.
"""
import html
import re

INK, SUB, GREEN, SAND, PAPER, LINE = "#1d2521", "#5d665f", "#1f5c4a", "#c9bfa8", "#f7f4ec", "#e4dfd2"
UP, DOWN = "#c8402f", "#2b5fa8"          # 한국식: 오르면 빨강, 내리면 파랑
WAY = {"유리": (UP, "#fbebe8"), "불리": (DOWN, "#e9f0f9"), "엇갈림": ("#6b5d3a", "#f3eddc")}


def esc(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(str(s), quote=True))


def div(style, inner="&nbsp;"):
    return f'<div style="{style}">{inner}</div>'


def txt(s, size=16, color=INK, weight=400, extra=""):
    return div(f"font-size:{size}px;line-height:1.55;word-break:normal;color:{color};font-weight:{weight};{extra}", esc(s))


def card(title, inner, kind=""):
    head = (txt(kind, 13, GREEN, 700, "margin-bottom:4px;") if kind else "") + txt(title, 19, INK, 700, "margin-bottom:18px;line-height:1.4;word-break:keep-all;")
    return div(f"margin:34px 0;padding:22px 20px;background:{PAPER};border-top:3px solid {GREEN};text-align:left;", head + inner)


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
    skip = ("type", "after", "v", "from", "to", "on", "dir", "way")
    if isinstance(b, dict):
        return " ".join(words(v) for k, v in b.items() if k not in skip)
    if isinstance(b, list):
        return " ".join(words(x) for x in b)
    return str(b)


def check_block(b, article):
    """실을 수 있으면 '', 아니면 까닭"""
    have = set(nums(" ".join(article["text"] + [article.get("what", ""), article.get("why", ""), article.get("watch", "")])))
    miss = [n for n in nums(words(b)) if n not in have]
    if miss:
        return "본문에 없는 숫자 " + ", ".join(miss)
    if b["type"] not in DRAW:
        return "모르는 종류"
    if not 0 <= b.get("after", -1) < len(article["text"]):
        return "자리가 없음"
    if b["type"] == "bars" and not same_scale([(r["v"], r["show"]) for r in b["rows"]]):
        return "막대 길이와 숫자가 다름"
    if b["type"] == "share" and not same_scale([(r["v"], r["show"]) for r in b["parts"]]):
        return "비중과 숫자가 다름"
    if b["type"] == "change" and not all(same_scale([(r["from"], r["show_from"]), (r["to"], r["show_to"])]) for r in b["rows"]):
        return "앞뒤 길이와 숫자가 다름"
    return ""


# ── 그림 ──────────────────────────────────────────────
def bar(width, color, h=22):
    return f'<span style="display:inline-block;vertical-align:top;height:{h}px;width:{width:.1f}%;background:{color};">&nbsp;</span>'


def track(inner, h=22):
    return div(f"font-size:0;line-height:0;white-space:nowrap;height:{h}px;overflow:hidden;", inner)


def pair(left, right, color=INK):
    return ('<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:6px;">'
            f'<span style="font-size:15px;color:{SUB};line-height:1.4;">{esc(left)}</span>'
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
    return out + "".join(txt(s, 14, SUB) for s in small)


def share(b):
    total = sum(abs(float(p["v"])) for p in b["parts"]) or 1
    on = any(p.get("on") for p in b["parts"])
    col = [GREEN if p.get("on") or not on and i == 0 else (SAND, "#a89c80", "#8b9a8f")[i % 3] for i, p in enumerate(b["parts"])]
    line = track("".join(bar(abs(float(p["v"])) / total * 100, c, 44) for p, c in zip(b["parts"], col)), 44)
    keys = "".join(div("flex:1 1 130px;border-left:4px solid %s;padding-left:10px;" % c, txt(p["name"], 15, SUB) + txt(p["show"], 22, INK, 700))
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


def timeline(b):
    out = ""
    for i, x in enumerate(b["items"]):
        c = GREEN if x.get("on") else SAND
        out += (f'<div style="border-left:3px solid {c};padding:0 0 {0 if i == len(b["items"]) - 1 else 20}px 16px;">'
                + txt(x["at"], 17, GREEN if x.get("on") else INK, 700) + txt(x["t"], 16) + (txt(x["v"], 15, SUB) if x.get("v") else "") + "</div>")
    return out


def flow(b):
    out = []
    for i, s in enumerate(b["steps"]):
        last = i == len(b["steps"]) - 1
        out.append(div(f"padding:14px 16px;background:{GREEN if last else '#ffffff'};border:1px solid {GREEN if last else LINE};",
                       txt(f"{i + 1}. {s['t']}", 17, "#ffffff" if last else INK, 700) + txt(s["d"], 15, "#e3eee9" if last else SUB)))
    return div(f"text-align:center;font-size:16px;line-height:1;color:{GREEN};padding:6px 0;", "▼").join(out)


def versus(b):
    out = ""
    for s in b["sides"]:
        c, bg = WAY.get(s.get("way"), (GREEN, "#e8f0ec"))
        pts = "".join(txt("· " + p, 15, INK, 400, "margin-top:6px;") for p in s["points"])
        out += div(f"flex:1 1 200px;background:#ffffff;border-top:4px solid {c};padding:16px;",
                   txt(s["name"], 18, INK, 700) + div("margin:6px 0 4px;", f'<span style="display:inline-block;background:{bg};color:{c};font-size:14px;font-weight:700;padding:3px 9px;line-height:1.5;">{esc(s["head"])}</span>') + pts)
    return div("display:flex;flex-wrap:wrap;gap:12px;", out)


DRAW = {"bars": bars, "share": share, "change": change, "timeline": timeline, "flow": flow, "versus": versus}


def block(b):
    return card(b["title"], DRAW[b["type"]](b))


def brief_fig(f):
    """브리프에 이미 있는 그림. 이어 붙인 막대도 읽는다"""
    if not any(r.get("parts") for r in f["rows"]):
        return card(f["title"], bars(f))
    top = max(sum(p["v"] for p in r["parts"]) for r in f["rows"])
    out = ""
    for r in f["rows"]:
        cells = "".join(bar(p["v"] / top * 100, GREEN if p.get("on") else SAND) for p in r["parts"])
        out += div("margin-bottom:16px;", pair(r["label"], r["show"]) + track(cells) + txt(", ".join(f'{p["name"]} {p["v"]}' for p in r["parts"]), 14, SUB))
    return card(f["title"], out + "".join(txt(f[k], 14, SUB) for k in ("note", "foot") if f.get(k)))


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


def strong_num(s):
    """문단마다 첫 핵심 숫자 하나만 굵게"""
    e = esc(s)
    return re.sub(r"(?<![\d.,(~조억만])(\d[\d,.]*(?:조|억)?(?:\d[\d,]*만)?\s?(?:%|달러|배|유로|곳|개|명)(?![\d]))", r"<strong>\1</strong>", e, count=1)


def para(s, bold=True):
    # 이 블로그의 PC 스킨은 p의 바깥 간격과 안쪽 간격을 0으로 덮어써 문단이 붙는다. 그래서 div로 쓴다
    return div(f"font-size:18px;line-height:1.9;color:{INK};padding:0 0 22px;text-align:justify;text-justify:inter-character;word-break:normal;", strong_num(s) if bold else esc(s))


def head(s):
    return f'<h3 data-ke-size="size23" style="font-size:23px;line-height:1.4;font-weight:700;color:{INK};word-break:keep-all;margin:48px 0 18px;padding-left:12px;border-left:5px solid {GREEN};">{esc(s)}</h3>'


def summary(a):
    rows = [(n, a[k]) for k, n in (("what", "무슨 일"), ("why", "왜 중요한가"), ("watch", "볼 것")) if a.get(k)]
    inner = "".join(div(f"padding:14px 0;border-bottom:1px solid {LINE};", txt(n, 14, GREEN, 700) + txt(t, 18, INK, 500)) for n, t in rows)
    return div(f"margin:26px 0 40px;border-top:3px solid {GREEN};", inner)


def companies(us):
    out = ""
    for u in us:
        c, bg = WAY.get(u["way"], (GREEN, PAPER))
        name = f'<span style="font-size:18px;font-weight:700;color:{INK};">{esc(u["name"])}</span>' + (f' <span style="font-size:14px;color:{SUB};">{esc(u["t"])}</span>' if u.get("t") else "")
        badge = f'<span style="background:{bg};color:{c};font-size:14px;font-weight:700;padding:3px 10px;white-space:nowrap;">{esc(u["way"])}</span>'
        out += div(f"padding:14px 0;border-bottom:1px solid {LINE};", '<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:4px;"><span>' + name + "</span>" + badge + "</div>" + txt(u["why"], 16, SUB))
    return card("이 소식에 움직이는 미국 기업", out)


def guess(g):
    p = float(g["p"])
    return card(g["say"], pair(f'{g["by"]}까지', f"{g['p']}%", GREEN) + track(bar(p, GREEN) + bar(100 - p, LINE)) + txt(f'틀렸다고 볼 때: {g["wrong"]}', 15, SUB, 400, "margin-top:12px;"), "예측")


def fig_place(a, used):
    """그림 숫자가 가장 많이 나오는 문단 뒤. 이미 블록이 있으면 다음으로 많은 문단"""
    want = set(nums(words(a["fig"])))
    order = sorted(range(len(a["text"])), key=lambda i: (-len(want & set(nums(a["text"][i]))), i))
    return next((i for i in order if i not in used), order[0])


def body(a, plan=None, log=print):
    """a: 기사, plan: 아스트라의 설계 {hook, heads, blocks} 또는 없음"""
    plan, n = plan or {}, len(a["text"])
    at = {}
    way = {u["name"]: u["way"] for u in a.get("us") or []}
    for b in plan.get("blocks", []):
        for s in b.get("sides") or []:          # 유리와 불리는 브리프의 판단을 따른다
            s["way"] = way.get(s.get("name"), s.get("way"))
        try:
            bad = check_block(b, a)
        except (KeyError, TypeError, ValueError) as e:
            bad = f"모양이 다름 {e}"
        if not bad and b["after"] in at:
            bad = "한 문단 뒤에 그림이 둘"
        if bad:
            log(f"  뺀 그림 [{b.get('title')}]: {bad}")
        else:
            at[b["after"]] = block(b)
    if a.get("fig"):
        at.setdefault(i := fig_place(a, at), "")
        at[i] += brief_fig(a["fig"])
    if a.get("keys") and not any(b.get("type") == "timeline" for b in plan.get("blocks", [])):
        i = next((i for i in range(n) if i not in at), n - 1)
        at[i] = at.get(i, "") + card("한눈에 보는 일정", timeline({"items": [{"at": k["at"], "t": k["t"], "v": k["v"], "on": j == 0} for j, k in enumerate(a["keys"])]}))
    heads = plan.get("heads") or []
    if len(heads) != n:
        heads = [""] * n
    out = [txt(plan["hook"], 20, SUB, 500, "margin:8px 0 4px;word-break:keep-all;")] if plan.get("hook") else []
    out.append(summary(a))
    for i, t in enumerate(a["text"]):
        out += [head(heads[i])] if heads[i] and i else []
        out += [para(c, bold=j == 0) for j, c in enumerate(chunks(t))]
        out.append(at.get(i, ""))
    out += [companies(a["us"]) if a.get("us") else "", guess(a["guess"]) if a.get("guess") else ""]
    return "\n".join(x for x in out if x)
