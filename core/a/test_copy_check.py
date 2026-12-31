#!/usr/bin/env python3
"""copy_check.py 시험 — 일부러 어긋나게 만든 넘김표·사본으로 고장을 잡는지 본다."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copy_check as cc  # noqa: E402

T1, T2 = "trig_" + "A" * 24, "trig_" + "B" * 24


def setup(root, jobs, copies, prints):
    hub, led = os.path.join(root, "hub"), os.path.join(root, "led")
    os.makedirs(os.path.join(hub, "core/a"))
    os.makedirs(os.path.join(led, "command/a-routines"))
    json.dump({"jobs": jobs}, open(os.path.join(hub, "core/a/HANDOFF.json"), "w"))
    for name, head in copies.items():
        lines = [f"# 사본 {name}"] + [f"- {k}: {v}" for k, v in head.items()] + ["", "본문"]
        open(os.path.join(led, f"command/a-routines/{name}.md"), "w").write("\n".join(lines))
    if prints is not None:
        json.dump({"at": cc.now().isoformat(), "items": prints},
                  open(os.path.join(hub, "core/a/trigger_prints.json"), "w"))
    return hub, led


def run(jobs, copies, prints):
    with tempfile.TemporaryDirectory() as root:
        hub, led = setup(root, jobs, copies, prints)
        res = cc.check(led, hub)
        return {i["job"]: i for i in res["items"]}


ok = 0
cron = "CRON_TZ=Asia/Seoul 50 4,18 * * 1-6"
# 1. 정상: 사본을 가리키고 원본보다 늦게 맞춤
r = run([{"id": "a", "at": "18:50", "todo": [f"command/a-routines/x.md ({T1})"]}],
        {"x": {"A 예약 id": T1, "일정": cron, "원본 맞춘 때": "2026-12-24T14:10:48Z"}},
        {T1: {"updated_at": "2026-12-24T14:10:48Z", "enabled": True, "cron": "CRON_TZ=Asia/Seoul 50 4 * * 1-6"}})
assert r["a"]["state"] == "정상", r; ok += 1
# 2. A 예약 id만 가리킴(12/25 vooy-send 꼴) → 고장, 사본 이름 알려 줌
r = run([{"id": "b", "at": "17:41", "todo": [f"계정 A 예약({T2})과 같게"]}],
        {"card": {"A 예약 id": T2, "일정": "CRON_TZ=Asia/Seoul 41 17 * * *"}}, {})
assert r["b"]["state"] == "고장" and "card.md" in r["b"]["problems"][0], r; ok += 1
# 3. 원본이 사본보다 새것 → 고장
r = run([{"id": "c", "at": "04:50", "todo": ["command/a-routines/x.md"]}],
        {"x": {"A 예약 id": T1, "일정": cron, "원본 맞춘 때": "2026-12-20T00:00:00Z"}},
        {T1: {"updated_at": "2026-12-24T14:10:48Z", "enabled": True, "cron": cron}})
assert r["c"]["state"] == "고장" and "새것" in r["c"]["problems"][0], r; ok += 1
# 4. 사본 없음 → 고장
r = run([{"id": "d", "at": "04:50", "todo": ["command/a-routines/none.md"]}], {}, {})
assert r["d"]["state"] == "고장", r; ok += 1
# 5. 넘김표 시각이 사본 일정에 없음 → 주의
r = run([{"id": "e", "at": "19:00", "todo": ["command/a-routines/x.md"]}],
        {"x": {"A 예약 id": T1, "일정": cron}}, None)
assert r["e"]["state"] == "주의", r; ok += 1
# 6. 원본 지문이 없으면 원본 대조는 '모름'(고장 아님)
assert any("지문" in n for n in r["e"]["notes"]), r; ok += 1
print(f"copy_check 시험 {ok}/6 통과")
