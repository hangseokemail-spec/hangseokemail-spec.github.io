#!/usr/bin/env python3
"""하루 1장 글로벌 리서치 — 가판대 '새로 나왔어요/아직 안 봤어요' 표시용 공개 신호(2026-12-16 hq).

석스님 12/16 "글로벌 리서치도 내가 안 읽었으면 안 읽었다고.. 새로 나왔다고 가판대에 알림은 울리게 해줘".
리포트 내용은 공개 저장소에 싣지 않으므로 **날짜만** 내보낸다(제목·주제·숫자 없음).

서버 실행기 작업 research-hub가 허브 폴더에서 부른다:
  python3 core/research/hub_feed.py --index "$RUNNER_TMP/led/research/www/sheets/index.json" --out core/research/hub.json
- 비공개 장부 sheets/index.json의 가장 새 날짜 → core/research/hub.json(가판대 hub 어댑터가 읽음).
- 미리 만든 장(연휴 등, 날짜가 오늘(한국) 뒤)은 그날 0시부터 보이므로 세지 않는다(12/26 고침 — 12/25에 12/27·28 장을 미리 만들자 카드가 12/28로 떴음).
- 날짜가 같으면 파일을 건드리지 않는다(빈 커밋 없음).
표준 라이브러리만 쓴다.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

SUMMARY = "그날 나온 글로벌 증권사 리서치를 사실과 리포트의 논리로 아이패드 가로 한 장에 담아 날마다 쌓는다."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        rows = json.load(open(a.index, encoding="utf-8"))
    except Exception as e:
        print(f"목록을 못 읽음: {a.index} — {e!r}", file=sys.stderr)
        return 1
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).strftime("%Y%m%d")  # 한국 날짜
    ds = sorted({str(r.get("d", "")) for r in rows if re.fullmatch(r"\d{8}", str(r.get("d", ""))) and str(r.get("d")) <= today}, reverse=True)
    if not ds:
        print("쌓인 장 없음 — 그대로")
        return 0
    d = ds[0]
    day = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    out = {
        "key": day,
        "date": day,
        "label": "하루 1장",
        "title": "비공개 · 비밀번호",
        "summary": SUMMARY,
        "count": len(ds),
        "note": "공개 신호 — 날짜만(리포트 내용 없음). core/research/hub_feed.py가 비공개 장부 목록에서 만든다.",
    }
    try:
        old = json.load(open(a.out, encoding="utf-8"))
    except Exception:
        old = None
    if old == out:
        print(f"research-hub: 그대로 {day}")
        return 0
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    sys.path.insert(0, os.path.join(root, "core", "publish"))
    import gate  # 전략실 멈춤(core/publish/stop/research.json) — 12/20 석스님

    halt, why = gate.stopped(root, "research", day)
    if halt:
        print(f"research-hub: {why} — 새 장 신호를 내보내지 않음")
        return 0
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, a.out)
    print(f"research-hub: 새 장 {day} (모두 {len(ds)}장)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
