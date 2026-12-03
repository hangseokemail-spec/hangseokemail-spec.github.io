#!/usr/bin/env python3
"""'지금 판' 한 장 — core/NOW.md 자동 생성 (O-hq-군살빼기 ②, 2026-12-03 선생님 13:35).

세션이 시작할 때 WIKI 전체 대신 이 한 장(3KB 안팎)을 먼저 읽는다. 필요할 때만 WIKI·선생님 편 해당 절.
  python3 core/tools/now.py            # core/NOW.md 다시 씀(바뀐 게 없으면 파일 그대로)
  python3 core/tools/now.py --print    # 쓰지 않고 출력만
읽는 곳: core/orders/*.md(상태 새로·진행·막힘), core/decisions/<달>.jsonl(최근 14일)·pins.jsonl,
         core/orders/replies/(LAST_READ 뒤 · 최근 3일의 선생님 할 일·판단 필요·채팅 몫), replies/log.jsonl.
돌리는 곳: 서버 작업 `now`(매시 10분 + 주문서·회신·결정 푸시 때). 토큰 0.
"""
import datetime as dt
import glob
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
CORE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(CORE, "NOW.md")
LIMIT = 3500  # 바이트(한글 한 자 3바이트 — 넘으면 회신 줄·오래된 결정부터 줄임)
SKIP_APPS = {"editorial", "model_book", "my_book"}  # 매일 나오는 논설·모델 포트 결정 줄은 '지금 판'에 안 올림


def now():
    return dt.datetime.now(KST)


def jl(p):
    out = []
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def short(s, n):
    s = re.sub(r"\s+", " ", str(s)).strip()
    s = re.sub(r"\*\*|`", "", s)
    return s if len(s) <= n else s[: n - 1] + "…"


def orders():
    """앱별 [(짧은 번호, 상태 한 마디)] — 새로·진행·막힘만."""
    res = {}
    for p in sorted(glob.glob(os.path.join(CORE, "orders", "*.md"))):
        app = os.path.basename(p)[:-3]
        if app in ("README", "b-account"):
            continue
        t = open(p, encoding="utf-8").read()
        for m in re.finditer(r"(?m)^#{2,4} (O-[^\s]+)[^\n]*?\[상태:\s*([^\]\n]*)\]", t):
            oid, st = m.group(1), m.group(2).strip()
            head = st.split("(")[0].split("—")[0].strip()
            if not (head.startswith("새로") or head.startswith("진행") or head.startswith("막힘")):
                continue
            tag = head[:2]
            if "확인만" in st:
                tag = "확인만"
            elif "선생님" in st and tag == "막힘":
                tag = "막힘·선생님"
            elif "wip" in st:
                tag = "진행·wip"
            res.setdefault(app, []).append((oid.replace(f"O-{app}-", ""), tag, oid, st))
    return res


def decisions(days=14, n=8):
    cut = (now() - dt.timedelta(days=days)).date().isoformat()
    ds = []
    for p in sorted(glob.glob(os.path.join(CORE, "decisions", "20*.jsonl"))):
        for d in jl(p):
            if d.get("kind") == "decision" and d.get("date", "") >= cut and d.get("app") not in SKIP_APPS \
                    and d.get("type") != "keep":
                ds.append(d)
    return ds[-n:]


def reply_files(days=3):
    rd = os.path.join(CORE, "orders", "replies")
    cut = (now() - dt.timedelta(days=days)).strftime("%Y-%m-%d-%H%M")
    try:
        last = open(os.path.join(rd, "LAST_READ"), encoding="utf-8").read().strip()
    except OSError:
        last = ""
    last_key = last.replace(" ", "-").replace(":", "")
    files = sorted(f for f in os.listdir(rd) if f.endswith(".md") and re.match(r"\d{4}-\d{2}-\d{2}-\d{4}", f))
    unread = [f for f in files if f[:15] > last_key] if last_key else files
    asks, chat = [], []
    for f in files:
        if f[:15] < cut:
            continue
        try:
            t = open(os.path.join(rd, f), encoding="utf-8").read()
        except OSError:
            continue
        for line in t.splitlines():
            s = line.strip().lstrip("-").strip()
            s2 = re.sub(r"\*\*", "", s)
            if s2.startswith("#") or len(s2) < 12:
                continue
            if s2.startswith("선생님 할 일") and not re.match(r"선생님 할 일:\s*없음", s2):
                asks.append((f[:15], short(s2.split(":", 1)[-1], 90)))
            if "채팅 몫" in s2 and not re.search(r"채팅 몫[^:]*:\s*없음", s2):
                chat.append((f[:15], short(s2, 110)))
    return last, unread, asks, chat


def build():
    t = now()
    od = orders()
    lines = [f"# 지금 판 — {t:%Y-%m-%d %H:%M} KST (자동, core/tools/now.py)",
             "세션은 이 한 장부터 읽는다. 자세한 것은 그때만 `core/WIKI.md`·선생님 편 해당 절·주문서 원문.",
             "",
             "## 금지·시간 창",
             "- 화~토 04:20~08:45: news-data·news·seoks·허브 chart/·desk/·core/bridge 쓰기 금지(급한 고침만)",
             "- 서버 heavy는 13~21시 시작 안 함 · 미국 휴장 다음 날 Paper·풍향계·Bridge 쉼 · 예약 고치기는 전략실 채팅만",
             "- 시작 전 `core/tools/claim.py take <키>` · 화면·설정 바꾸기 전 `decision_guard.py check` · 회신 파일은 막힘·판단·선생님 할 일·채팅 몫만(나머지 `replylog.py add`)",
             ""]
    last, unread, asks, chat = reply_files()
    lines.append("## 선생님 할 일 · 채팅 몫 대기")
    lines.append(f"- 회신 LAST_READ {last or '없음'} 뒤 {len(unread)}장 안 읽음")
    blk = [(o, a, s) for a, lst in od.items() for (_, tag, o, s) in lst if tag == "막힘·선생님"]
    for o, a, s in blk[:4]:
        lines.append(f"- [막힘·선생님] {o}: {short(s, 70)}")
    seen = set()
    ask_lines = []
    for f, s in chat[-4:]:
        if s[:40] not in seen:
            seen.add(s[:40])
            ask_lines.append(f"- [채팅 몫 {f[5:10]} {f[11:13]}:{f[13:15]}] {s}")
    for f, s in asks[-4:]:
        if s[:40] not in seen:
            seen.add(s[:40])
            ask_lines.append(f"- [선생님 할 일 {f[5:10]}] {s}")
    lines.extend(ask_lines)
    if not (blk or chat or asks):
        lines.append("- 없음")
    lines.append("")
    lines.append("## 진행 중 주문 (새로·진행·막힘 — 원문 core/orders/<앱>.md)")
    for app in sorted(od):
        items = " · ".join(f"{s}({tag})" for s, tag, _, _ in od[app])
        lines.append(f"- **{app}**: {items}")
    if not od:
        lines.append("- 없음")
    lines.append("")
    lines.append("## 지금 유효한 결정 (최근 14일, 논설·모델 포트 일일 판단 뺌 — 원문 core/decisions/)")
    for pn in jl(os.path.join(CORE, "decisions", "pins.jsonl")):
        lines.append(f"- [고정] {short(pn.get('target'), 40)} = {short(pn.get('keep'), 60)} ({short(pn.get('by'), 30)})")
    dec = decisions()
    dec_lines = [f"- {d.get('date', '')[5:]} {d.get('app')} {short(d.get('target'), 30)}: {short(d.get('to') or d.get('chosen'), 60)}"
                 for d in dec]
    lines.extend(dec_lines)
    lg = jl(os.path.join(CORE, "orders", "replies", "log.jsonl"))
    if lg:
        lines.append("")
        lines.append("## 최근 한 줄 회신 (replies/log.jsonl)")
        for r in lg[-5:]:
            lines.append(f"- {r.get('t', '')[5:]} {r.get('order')} — {short(r.get('result'), 70)}")
    text = "\n".join(lines) + "\n"
    # 크기 맞추기: 오래된 결정 줄부터 뺌
    def size():
        return len(("\n".join(lines) + "\n").encode("utf-8"))
    while size() > LIMIT and len(ask_lines) > 3:
        lines.remove(ask_lines.pop(0))
    while size() > LIMIT and len(dec_lines) > 3:
        lines.remove(dec_lines.pop(0))
    while size() > LIMIT and ask_lines:
        lines.remove(ask_lines.pop(0))
    while size() > LIMIT and dec_lines:
        lines.remove(dec_lines.pop(0))
    text = "\n".join(lines) + "\n"
    return text


def main(argv):
    text = build()
    if "--print" in argv:
        print(text)
        print(f"({len(text.encode('utf-8'))} 바이트)", file=sys.stderr)
        return 0
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    # 머리 시각만 다르면 다시 쓰지 않는다(커밋 줄이기)
    strip = lambda s: "\n".join(s.splitlines()[1:])
    if strip(old) == strip(text):
        print("바뀐 것 없음")
        return 0
    open(OUT, "w", encoding="utf-8").write(text)
    print(f"core/NOW.md 씀 ({len(text.encode('utf-8'))} 바이트)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
