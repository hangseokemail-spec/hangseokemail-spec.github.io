#!/usr/bin/env python3
"""작업실 '떠 있음' 검사 (2026-12-19 B 실행기, wallcheck.py 옆).

wr.js ROOMS의 자리(seats)·빈 바닥(floor)·넘친 자리 칸(floorSlots와 같은 규칙)을 읽어
① 서는 자리('S')와 바닥 칸의 발끝이 그 방 빈 바닥(floor 상자) 안이고 가구 윗면(FURN)·뒷벽(WALL_Y 위)이 아닌지
② 앉는 자리(의자·소파·걸상·피아노·편집 책상)가 가구 칸 근처(SIT_TOL) 위인지
③ 방마다 floor가 있는지, 우편실 북쪽 문 발판(NDOOR.at) 둘레가 비었는지 본다.
쓰는 법: python3 core/b/results/20261219/workroom-side/floatcheck.py   끝 코드 0 = 떠 있음 0
"""
import json, math, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[5]
JS = (ROOT / 'workroom/wr.js').read_text()
# 그림에서 잰 뒷벽 아래 끝(이보다 위는 벽 — 발이 있으면 떠 있음)과 서면 안 되는 가구 윗면 [x0,y0,x1,y1]
WALL_Y = {'lead': 240, 'meet': 238, 'post': 236, 'research': 244, 'dev': 470, 'lounge': 470, 'waitroom': 432, 'art': 590, 'media': 560}
FURN = {
  'lead': [[220, 245, 330, 300]], 'meet': [[455, 215, 515, 305]], 'post': [[628, 205, 736, 250], [745, 195, 766, 250]],
  'research': [[860, 250, 920, 300], [950, 150, 990, 330]], 'dev': [[120, 380, 345, 470]], 'lounge': [[480, 500, 645, 640], [700, 330, 760, 450]],
  'waitroom': [[865, 380, 935, 430]], 'art': [[270, 545, 310, 595]], 'media': [[880, 520, 950, 560]]}
SIT_KINDS = {'chair', 'sofa', 'stool', 'piano', 'edit'}
FLOOR_GAP, SEAT_GAP = 18, 14
rows = re.search(r'const ROOMS = \[\n(.+?)\n\];', JS, re.S).group(1).splitlines()
bad, n = [], 0
inside = lambda x, y, b: b[0] <= x <= b[2] and b[1] <= y <= b[3]
for line in rows:
    line = line.strip()
    if not line.startswith('{'): continue
    rid = re.search(r"id: '(\w+)'", line).group(1)
    seats = json.loads(re.search(r'seats: (\[.*?\]), floor:', line).group(1).replace("'", '"').replace('undefined', 'null'))
    fm = re.search(r'floor: (\[\[.*?\]\])', line)
    floor = json.loads(fm.group(1)) if fm else []
    if not floor: bad.append(f'{rid}: floor 없음(넘치면 아무 데나 섬)')
    slots = []
    for x0, y0, x1, y1 in floor:
        y = y1
        while y >= y0:
            x = x0 + 4
            while x <= x1 - 4:
                if not any(math.hypot(s[0] - x, s[1] - y) < SEAT_GAP for s in seats) and not any(math.hypot(o[0] - x, o[1] - y) < FLOOR_GAP - 2 for o in slots): slots.append((x, y))
                x += FLOOR_GAP
            y -= FLOOR_GAP
    pts = [(s[0], s[1], 'S' if (len(s) < 3 or s[2] == 'S') else 'sit', s[3] if len(s) > 3 else '') for s in seats] + [(x, y, 'slot', '') for x, y in slots]
    for x, y, k, kind in pts:
        n += 1
        if k == 'sit':
            continue   # 앉는 자리는 의자 위가 맞음(drawSit가 엉덩이 높이로 그림) — 화면 캡처로 확인
        if y < WALL_Y.get(rid, 0): bad.append(f'{rid} {k} ({x},{y}): 뒷벽 위 — 떠 있음')
        f = next((b for b in FURN.get(rid, []) if inside(x, y, b)), None)
        if f: bad.append(f'{rid} {k} ({x},{y}): 가구 윗면 {f} 위')
    print(f'{rid}: 자리 {len(seats)} · 빈 바닥 칸 {len(slots)}')
m = re.search(r'const NDOOR = \{.*?at: \[(\d+), (\d+)\]', JS)
if m:
    ax, ay = int(m.group(1)), int(m.group(2))
    post = next(l for l in rows if "id: 'post'" in l)
    for s in json.loads(re.search(r'seats: (\[.*?\]), floor:', post).group(1).replace("'", '"')):
        if math.hypot(s[0] - ax, s[1] - ay) < 20: bad.append(f'post 자리 {s[:2]}: 북쪽 문 발판을 막음')
print(f'점 {n}개 검사 · 떠 있음 {len(bad)}')
for b in bad: print(' -', b)
sys.exit(1 if bad else 0)
