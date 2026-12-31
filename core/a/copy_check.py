#!/usr/bin/env python3
"""계정 A 예약 원본과 넘김 사본이 어긋났는지 코드로 본다(12/25, 신선도 스레드).

계기: 12/25 계정 B의 하루 1장 글로벌 리서치가 넘김표(core/a/HANDOFF.json)에 남은
12/14 옛 지시를 읽음. 같은 날 대조에서 「리포트 카드 일감 보내기」 넘김표도
'Vooy 일감으로'(12/17에 뺀 방식)와 B가 읽을 수 없는 A 예약 id만 가리키고 있었음.

무엇을 보나(서버에서 도는 코드라 예약 목록을 직접 못 본다):
  1. 넘김표 일마다 B가 읽을 지시문이 있나 — todo가 장부 command/a-routines/<x>.md를
     가리키거나, 허브 문서를 가리키거나. A 예약 id(trig_…)만 가리키면 고장
     (그 id의 사본이 있으면 이름을 알려 준다).
  2. 가리킨 파일이 실제로 있나(장부 사본·허브 문서).
  3. 사본 머리의 'A 예약 id'가 넘김표가 말한 id와 같은가.
  4. 넘김표 시각(at)이 사본 일정(cron)의 분·시에 드는가.
  5. 원본 지문 core/a/trigger_prints.json(예약 목록을 볼 수 있는 세션이
     `copy_check.py stamp`로 남김 — 지시문 글은 넣지 않고 고친 시각·켜짐·일정만):
     원본 고친 시각이 사본 머리 '원본 맞춘 때'보다 뒤면 '원본이 더 새것'.
     지문이 9일 넘게 묵으면 이 칸은 '모름'.
결과: core/ops/copy_check.json · .md. 새 고장이 생긴 날에만 hq 편지 한 장.

쓰는 법:
  python3 core/a/copy_check.py check --ledger <seoks-ledger> --hub . [--letter]
  python3 core/a/copy_check.py stamp --hub . <trig_id> <updated_at ISO> <on|off> "<cron>"
  python3 core/a/copy_check.py synced --ledger <seoks-ledger> <사본 이름> <원본 updated_at ISO>
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
COPY_RE = re.compile(r"command/a-routines/([\w\-]+)\.md")
TRIG_RE = re.compile(r"trig_[0-9A-Za-z]{20,}")
HUB_RE = re.compile(r"(core/[\w\-/]+\.(?:md|json))")
PRINT_STALE_D = 9


def now():
    return dt.datetime.now(KST)


def iso(s):
    if not s:
        return None
    s = s.strip().replace("Z", "+00:00")
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def read_copy(path):
    """사본 머리(첫 빈 줄 전 '- 이름: 값' 줄)를 읽는다."""
    head = {}
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for line in text.splitlines()[1:12]:
        m = re.match(r"-\s*([^:]+):\s*(.+)", line)
        if m:
            head[m.group(1).strip()] = m.group(2).strip()
        elif not line.strip():
            break
    return head, text


def cron_slots(cron):
    """'CRON_TZ=Asia/Seoul 50 4,18 * * 1-6' → {'04:50','18:50'} (분·시가 목록일 때만)."""
    if not cron:
        return None
    parts = cron.split()
    if parts and parts[0].startswith("CRON_TZ="):
        parts = parts[1:]
    if len(parts) < 2:
        return None
    mins, hrs = parts[0], parts[1]
    if not re.fullmatch(r"[\d,]+", mins) or not re.fullmatch(r"[\d,]+", hrs):
        return None
    return {f"{int(h):02d}:{int(m):02d}" for h in hrs.split(",") for m in mins.split(",")}


def load_prints(hub):
    p = os.path.join(hub, "core/a/trigger_prints.json")
    if not os.path.exists(p):
        return {"at": None, "items": {}}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def check(ledger, hub):
    with open(os.path.join(hub, "core/a/HANDOFF.json"), encoding="utf-8") as f:
        handoff = json.load(f)
    cdir = os.path.join(ledger, "command/a-routines")
    copies = {}
    if os.path.isdir(cdir):
        for fn in sorted(os.listdir(cdir)):
            if fn.endswith(".md") and not fn.startswith("WEEK") and fn != "DUET.md":
                head, _ = read_copy(os.path.join(cdir, fn))
                copies[fn[:-3]] = head
    by_trig = {}
    for name, head in copies.items():
        tid = (TRIG_RE.findall(head.get("A 예약 id", "")) or [None])[0]
        if tid:
            by_trig.setdefault(tid, []).append(name)

    prints = load_prints(hub)
    p_at = iso(prints.get("at"))
    p_fresh = bool(p_at and (now() - p_at).days < PRINT_STALE_D)
    items = []
    for job in handoff.get("jobs", []):
        jid = job.get("id")
        todo = " ".join(job.get("todo", []))
        refs = sorted(set(COPY_RE.findall(todo)))
        trigs = sorted(set(TRIG_RE.findall(todo)))
        hub_refs = sorted({h for h in HUB_RE.findall(todo)
                           if not h.startswith("core/b/results") and "<" not in h})
        probs, warns, notes = [], [], []
        if not refs and trigs:
            have = [n for t in trigs for n in by_trig.get(t, [])]
            if have:
                probs.append(f"넘김표가 B가 못 읽는 A 예약 id만 가리킴 — 사본 {', '.join(have)}.md 가 있음")
            else:
                probs.append("넘김표가 A 예약 id만 가리키고 장부 사본이 없음")
        for h in hub_refs:
            if not os.path.exists(os.path.join(hub, h)):
                warns.append(f"허브 문서 없음: {h}")
        for r in refs:
            head = copies.get(r)
            if head is None and os.path.exists(os.path.join(cdir, r + ".md")):
                continue  # 사본이 아닌 장부 문서(DUET.md 등)
            if head is None:
                probs.append(f"장부 사본 없음: command/a-routines/{r}.md")
                continue
            tid = (TRIG_RE.findall(head.get("A 예약 id", "")) or [None])[0]
            if trigs and tid and tid not in trigs:
                probs.append(f"{r}.md 의 A 예약 id가 넘김표와 다름")
            slots = cron_slots(head.get("일정"))
            ats = job.get("at")
            ats = [ats] if isinstance(ats, str) else (ats or [])
            if slots is not None:
                miss = [a for a in ats if a not in slots]
                if miss:
                    warns.append(f"넘김표 시각 {', '.join(miss)}가 {r}.md 일정에 없음")
            pr = (prints.get("items") or {}).get(tid or "")
            synced = iso(head.get("원본 맞춘 때"))
            if not pr:
                notes.append(f"{r}: 원본 지문 없음")
            elif not p_fresh:
                notes.append(f"{r}: 원본 지문이 {PRINT_STALE_D}일 넘게 묵음")
            else:
                up = iso(pr.get("updated_at"))
                if synced is None:
                    warns.append(f"{r}.md 에 '원본 맞춘 때'가 없음")
                elif up and up > synced + dt.timedelta(minutes=1):
                    probs.append(f"원본이 사본보다 새것({r}: 원본 {up:%m/%d %H:%M} > 사본 {synced.astimezone(KST):%m/%d %H:%M})")
                if pr.get("enabled") and pr.get("cron") and head.get("일정") and \
                        not (cron_slots(pr["cron"]) or set()) <= (cron_slots(head["일정"]) or set()):
                    warns.append(f"{r}: 원본 일정과 사본 일정이 다름")
                if not pr.get("enabled"):
                    notes.append(f"{r}: 원본 꺼짐 — 사본이 원본 몫")
        state = "고장" if probs else ("주의" if warns else "정상")
        items.append({"job": jid, "state": state, "copies": refs, "problems": probs,
                      "warns": warns, "notes": notes})
    bad = [i for i in items if i["state"] == "고장"]
    return {"at": now().isoformat(timespec="minutes"), "prints_at": prints.get("at"),
            "prints_fresh": p_fresh, "jobs": len(items), "bad": len(bad),
            "warn": sum(1 for i in items if i["state"] == "주의"), "items": items}


def write(hub, res, letter):
    out = os.path.join(hub, "core/ops")
    os.makedirs(out, exist_ok=True)
    old = {}
    jp = os.path.join(out, "copy_check.json")
    if os.path.exists(jp):
        try:
            with open(jp, encoding="utf-8") as f:
                old = json.load(f)
        except ValueError:
            old = {}
    with open(jp, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = [f"# 넘김 지시문 대조 — {res['at']}", "",
             f"넘김표 일 {res['jobs']}개 · 고장 {res['bad']} · 주의 {res['warn']} · 원본 지문 {res['prints_at'] or '없음'}"
             + ("" if res["prints_fresh"] else " (묵음 — 원본 대조는 모름)"), ""]
    for i in res["items"]:
        if i["state"] == "정상":
            continue
        lines.append(f"- **{i['job']}** {i['state']}: " + " · ".join(i["problems"] + i["warns"]))
    with open(os.path.join(out, "copy_check.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    if not letter:
        return None
    key = lambda r: sorted((i["job"], p) for i in r.get("items", []) for p in i.get("problems", []))
    new = [x for x in key(res) if x not in key(old)]
    if not new:
        return None
    stamp = now().strftime("%Y%m%d-%H%M")
    path = os.path.join(hub, f"core/signal/hq/inbox/{stamp}-넘김지시문-어긋남.md")
    body = ["# 넘김 지시문 어긋남", "", "보낸 곳: 서버 a-copy-check · 받는 곳: hq · 급함: 다음 정기", "",
            "계정 B가 읽는 지시문이 원본과 다르거나 비어 있습니다. 이대로면 B가 옛 방식으로 일합니다.", ""]
    body += [f"- {j}: {p}" for j, p in new]
    body += ["", "대안: 넘김표(core/a/HANDOFF.json) todo가 장부 사본 command/a-routines/<이름>.md를 가리키게 고치고,",
             "원본이 바뀌었으면 사본 본문을 원본과 맞춘 뒤 `python3 core/a/copy_check.py synced` 로 '원본 맞춘 때'를 적습니다.",
             f"전체 표: core/ops/copy_check.md"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(body) + "\n")
    return path


def stamp(hub, tid, updated, on, cron):
    p = os.path.join(hub, "core/a/trigger_prints.json")
    d = load_prints(hub)
    d.setdefault("about", "계정 A 예약 원본의 고친 시각·켜짐·일정(지시문 글은 넣지 않음). copy_check.py stamp로 씀.")
    d.setdefault("items", {})[tid] = {"updated_at": updated, "enabled": on == "on", "cron": cron}
    d["at"] = now().isoformat(timespec="minutes")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")


def synced(ledger, name, updated):
    p = os.path.join(ledger, f"command/a-routines/{name}.md")
    with open(p, encoding="utf-8") as f:
        lines = f.read().split("\n")
    row = f"- 원본 맞춘 때: {updated}"
    for i, l in enumerate(lines[:12]):
        if l.startswith("- 원본 맞춘 때:"):
            lines[i] = row
            break
    else:
        at = next((i for i, l in enumerate(lines[:12]) if l.startswith("- 사본 뜬 때:")), 2)
        lines.insert(at + 1, row)
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("--ledger", required=True); c.add_argument("--hub", default=".")
    c.add_argument("--letter", action="store_true")
    s = sub.add_parser("stamp"); s.add_argument("--hub", default="."); s.add_argument("tid"); s.add_argument("updated")
    s.add_argument("on", choices=["on", "off"]); s.add_argument("cron")
    y = sub.add_parser("synced"); y.add_argument("--ledger", required=True); y.add_argument("name"); y.add_argument("updated")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        res = check(a.ledger, a.hub)
        path = write(a.hub, res, a.letter)
        print(f"넘김 지시문 대조: 일 {res['jobs']} · 고장 {res['bad']} · 주의 {res['warn']}" + (f" · 편지 {path}" if path else ""))
        for i in res["items"]:
            if i["state"] != "정상":
                print(f"  {i['job']} {i['state']}: " + " · ".join(i["problems"] + i["warns"]))
    elif a.cmd == "stamp":
        stamp(a.hub, a.tid, a.updated, a.on, a.cron)
    else:
        synced(a.ledger, a.name, a.updated)
    return 0


if __name__ == "__main__":
    sys.exit(main())
