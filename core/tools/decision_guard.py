#!/usr/bin/env python3
"""결정 대조 — 화면·설정을 바꾸기 전에 선생님 결정을 되돌리는지 본다 (O-hq-군살빼기 ③, 2026-12-03).

계기: 12/2 20:35 선생님이 Active ETF 머리를 'n/N'만으로 정했는데, 뒤 실행이 옛 지시대로 '하루 늦음 M개' 문구를 되살렸다.

  python3 core/tools/decision_guard.py check <열쇠말> [<열쇠말> …] [--to "<바꿀 값>"] [--log <주문> --by <누가>]
  python3 core/tools/decision_guard.py list [--days 30]
  python3 core/tools/decision_guard.py pin "<대상>" "<지킬 값>" --by "선생님 12/2 20:35" [--keys a,b] [--note …]

check — 열쇠말이 **모두** 들어 있는 결정을 찾는다. 대조하는 곳:
  ① core/decisions/pins.jsonl — 되돌리면 안 되는 화면·설정 결정(지휘 본부가 `pin`으로 더함)
  ② core/orders/*.md 에서 '되돌리지 말 것'·'되돌리지 않'·'되돌리지 마' 가 든 줄(주문서에 적힌 선생님 결정)
  ③ core/decisions/<달>.jsonl 최근 --days(기본 30)일의 decision 줄(target·from·to·chosen) —
     --to 값이 그 결정의 from(옛 값)과 같으면 '되돌림'
  끝 코드: 0 = 충돌 없음 · 2 = 충돌(①·② 맞음, 또는 ③ 되돌림) → 그 지시는 건너뛰고,
  --log를 주면 core/orders/replies/log.jsonl 에 '결정과 충돌 — 건너뜀' 한 줄(replylog.py 형식).
  애매하면(③에 맞지만 되돌림은 아님) 1 — 결정 줄을 읽고 판단한다.
"""
import datetime as dt
import glob
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
CORE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PINS = os.path.join(CORE, "decisions", "pins.jsonl")
LOG = os.path.join(CORE, "orders", "replies", "log.jsonl")
REVERT = re.compile(r"되돌리지\s*(말|않|마)")


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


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


def norm(s):
    return re.sub(r"\s+", " ", str(s)).lower()


def has_all(text, keys):
    t = norm(text)
    return all(norm(k) in t for k in keys)


def pins():
    return jl(PINS)


def order_pins():
    out = []
    for p in sorted(glob.glob(os.path.join(CORE, "orders", "*.md"))):
        for i, line in enumerate(open(p, encoding="utf-8"), 1):
            if REVERT.search(line):
                out.append({"src": f"{os.path.relpath(p, os.path.dirname(CORE))}:{i}", "text": line.strip()[:400]})
    return out


def recent_decisions(days):
    cut = (dt.datetime.now(KST) - dt.timedelta(days=days)).date().isoformat()
    out = []
    for p in sorted(glob.glob(os.path.join(CORE, "decisions", "20*.jsonl"))):
        for d in jl(p):
            if d.get("kind") == "decision" and d.get("date", "") >= cut:
                out.append(d)
    return out


def check(keys, to, days):
    hard, soft = [], []
    for pn in pins():
        txt = " ".join(str(pn.get(k, "")) for k in ("target", "keep", "note", "by")) + " " + " ".join(pn.get("keys", []))
        if has_all(txt, keys):
            hard.append(f"[고정 결정 {pn.get('id', '')}] {pn.get('target')} = {pn.get('keep')} ({pn.get('by')})")
    for op in order_pins():
        if has_all(op["text"], keys):
            hard.append(f"[주문서 '되돌리지 말 것' {op['src']}] {op['text'][:200]}")
    for d in recent_decisions(days):
        txt = " ".join(str(d.get(k, "")) for k in ("target", "from", "to", "chosen", "reason"))
        if has_all(txt, keys):
            line = f"[결정 줄 {d.get('id')}] {d.get('target')}: {d.get('from')} → {d.get('to')} ({d.get('by')})"
            if to and d.get("from") and norm(to) == norm(d["from"]):
                hard.append(line + " — 되돌림")
            else:
                soft.append(line)
    return hard, soft


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    days = int(opt(args, "--days", "30"))
    if cmd == "check":
        to = opt(args, "--to")
        order = opt(args, "--log")
        by = opt(args, "--by", "이름 없는 세션")
        keys = [a for a in args if a.strip()]
        if not keys:
            print("열쇠말이 필요하다", file=sys.stderr)
            return 2
        hard, soft = check(keys, to, days)
        for h in hard:
            print("충돌", h)
        for s in soft:
            print("참고", s)
        if hard:
            if order:
                rec = {"t": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M"), "order": order, "by": by,
                       "result": "결정과 충돌 — 건너뜀: " + hard[0][:200]}
                with open(LOG, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return 2
        if soft:
            return 1
        print("충돌 없음")
        return 0
    if cmd == "list":
        for pn in pins():
            print("고정", json.dumps(pn, ensure_ascii=False))
        for op in order_pins():
            print("주문서", op["src"], op["text"][:160])
        for d in recent_decisions(days):
            print("결정", d.get("id"), d.get("target"), d.get("from"), "→", d.get("to"))
        return 0
    if cmd == "pin":
        by = opt(args, "--by", "")
        note = opt(args, "--note", "")
        ks = opt(args, "--keys", "")
        if len(args) < 2 or not by:
            print("쓰는 법: pin \"<대상>\" \"<지킬 값>\" --by \"선생님 MM/DD HH:MM\"", file=sys.stderr)
            return 2
        n = len(pins()) + 1
        rec = {"id": f"P-{dt.datetime.now(KST):%Y%m%d}-{n}", "since": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
               "target": args[0], "keep": args[1], "by": by, "keys": [k for k in ks.split(",") if k], "note": note}
        with open(PINS, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    print("모르는 명령:", cmd, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
