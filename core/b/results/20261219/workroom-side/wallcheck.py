#!/usr/bin/env python3
"""작업실 길 벽 뚫기 검사 (2026-12-19, B 실행기).

workroom/img/apt/whole.webp(2304×1728)를 지도 좌표(1152×864)로 줄이고 벽 칸(밝은 하늘색·흰 벽 윗면)을 가려낸 뒤,
workroom/wr.js의 NODES·EDGES·ROOMS(door·at·seats)·PULL·sofaWay를 읽어 route()·go()와 같은 규칙으로 모든 길을 만들어
벽 칸을 지나는 구간과 좌표를 출력한다.

쓰는 법:  python3 core/b/results/20261219/workroom-side/wallcheck.py [--png 겹친그림.png] [--all]
끝 코드: 0 = 진짜 벽 뚫는 길 없음(가구 위만 남음), 1 = 있음. v38(12/19): 방 '안쪽 점'(inn)·자리별 의자 빼기(seat[6])·가구 칸(FURN) 읽음.
"""
import argparse, json, math, re, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]   # 저장소 맨 위(core/b/results/<날짜>/workroom-side/에서 다섯 칸 위)
JS = (ROOT / 'workroom/wr.js').read_text()
IMG = ROOT / 'workroom/img/apt/whole.webp'
MW, MH = 1152, 864
MIN_RUN = 3        # 벽 칸이 이만큼(지도 px) 이어져야 '뚫음'
SEAT_SKIP = 6      # 자리·문 끝점 둘레는 가구·문틀이라 건너뜀
# 가구 칸(벽 색과 비슷한 민트 소파·의자): 걸린 칸이 이 상자 안이면 '가구'로 따로 셈(끝 코드에 안 넣음) — v38
FURN = {'거실 소파·깔개': [480, 505, 650, 640], '회의실 의자·탁자': [430, 215, 560, 320]}
furn_of = lambda x, y: next((k for k, (x0, y0, x1, y1) in FURN.items() if x0 <= x <= x1 and y0 <= y <= y1), None)


def js_obj(name):
    m = re.search(r'const ' + name + r' = (\{.+?\});', JS)
    src = m.group(1)
    src = re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', src)   # 키에 따옴표
    src = src.replace("'", '"')
    return json.loads(src)


def rooms():
    m = re.search(r'const ROOMS = \[\n(.+?)\n\];', JS, re.S)
    out = []
    for line in m.group(1).splitlines():
        line = line.strip().rstrip(',')
        if not line.startswith('{'):
            continue
        rid = re.search(r"id: '(\w+)'", line).group(1)
        name = re.search(r"name: '([^']+)'", line).group(1)
        door = re.search(r"door: (\[[^\]]+\]|null)", line).group(1)
        at = re.search(r"at: '(\w+)'", line).group(1)
        seats = re.search(r"seats: (\[.+?\])(?:, floor: .*)?\s*}$", line).group(1).replace("'", '"').replace('undefined', 'null')
        inn = re.search(r"inn: (\[\[[^a-z]+?\]\]),", line)
        out.append({'id': rid, 'name': name, 'door': json.loads(door), 'inn': json.loads(inn.group(1)) if inn else [], 'at': at, 'seats': json.loads(seats)})
    return out


NODES = js_obj('NODES')
EDGES = json.loads(re.search(r'const EDGES = (\[.+?\]);', JS).group(1).replace("'", '"'))
PULL = js_obj('PULL')
GATE = js_obj('GATE')
ROOMS = rooms()
RM = {r['id']: r for r in ROOMS}
# 소파 규칙(wr.js와 같게 — 바뀌면 여기도)
m = re.search(r'const SOFA = \(x, y\) => y > (\d+);', JS); SY = int(m.group(1))
m = re.search(r'const sofaWay = \(x, y\) => \[\[x, (\d+)\], \[(\d+), (\d+)\], \[(\d+), (\d+)\]\];', JS)
SW = [int(v) for v in m.groups()]
SOFA = lambda x, y: y > SY
sofa_way = lambda x, y: [[x, SW[0]], [SW[1], SW[2]], [SW[3], SW[4]]]


def node_path(a, b):
    if a == b:
        return [a]
    prev, q = {a: None}, [a]
    while q:
        n = q.pop(0)
        for u, v in EDGES:
            for p, w in ((u, v), (v, u)):
                if p == n and w not in prev:
                    prev[w] = n; q.append(w)
    out, n = [], b
    while n:
        out.insert(0, n); n = prev[n]
    return out


def exit_pts(rid):
    r = RM[rid]   # wr.js exitPts(): 나갈 때 [inn…, door]
    return (r['inn'] + [r['door']]) if r['door'] else []


def route(from_room, cx, cy, to_room, sx, sy):   # wr.js route()와 같은 규칙
    pts = []
    start = RM[from_room]['at'] if from_room else 'RM'
    if from_room:
        if from_room == 'lounge' and SOFA(cx, cy): pts += sofa_way(cx, cy)
        pts += exit_pts(from_room)
    else:
        pts += [[GATE['x'] - 30, GATE['y'] + 10], RM['waitroom']['door']]
    end = RM[to_room]['at'] if to_room else 'RM'
    pts += [NODES[n] for n in node_path(start, end)]
    if to_room:
        pts += list(reversed(exit_pts(to_room)))   # 들어갈 땐 거꾸로
        if to_room == 'lounge' and SOFA(sx, sy): pts += list(reversed(sofa_way(sx, sy)))
        pts.append([sx, sy])
    else:
        pts += [RM['waitroom']['door'], [GATE['x'], GATE['y']]]
    return pts


def wall_mask():
    im = Image.open(IMG).convert('RGB').resize((MW, MH), Image.LANCZOS)
    px = im.load()
    raw = [[False] * MW for _ in range(MH)]
    for y in range(MH):
        for x in range(MW):
            r, g, b = px[x, y]
            hi, lo = max(r, g, b), min(r, g, b)
            # 벽 윗면 = 밝고(>190) 채도 낮고(차 <22) 초록·파랑 기운(g ≥ r-4) — 나무 바닥(r≫b)·베이지 깔개(g<r)는 빠짐
            raw[y][x] = hi > 190 and hi - lo < 22 and g >= r - 4
    # 잡티 거르기: 둘레 3×3 가운데 6칸 이상이 벽이어야 벽
    mask = [[False] * MW for _ in range(MH)]
    for y in range(1, MH - 1):
        for x in range(1, MW - 1):
            if raw[y][x] and sum(raw[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) >= 6:
                mask[y][x] = True
    return im, mask


def walk(mask, pts, skip_ends):
    """연속 점들의 구간마다 벽 칸 연속 길이를 재서 MIN_RUN 이상이면 보고."""
    hits = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L))
        run, first = 0, None
        for k in range(n + 1):
            t = k / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            near = any(math.hypot(x - ex, y - ey) < SEAT_SKIP for ex, ey in skip_ends)
            w = not near and 0 <= int(y) < MH and 0 <= int(x) < MW and mask[int(y)][int(x)]
            if w:
                run += 1; first = first or (round(x), round(y))
                if run == MIN_RUN:
                    hits.append({'seg': i, 'from': pts[i], 'to': pts[i + 1], 'at': first})
            else:
                run, first = 0, None
    # 한 구간에 여러 번 걸려도 한 줄 — 가구 아닌 칸(진짜 벽)이 하나라도 있으면 그 칸을 대표로
    uniq = {}
    for h in hits:
        h['furn'] = furn_of(*h['at'])
        if h['seg'] not in uniq or (uniq[h['seg']]['furn'] and not h['furn']):
            uniq[h['seg']] = h
    return list(uniq.values())


def seats_of(rid):
    r = RM[rid]
    for i, s in enumerate(r['seats']):
        yield i, s[0], s[1], (s[2] if len(s) > 2 else 'S'), (s[6] if len(s) > 6 else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--png'); ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    im, mask = wall_mask()
    ends = [r['door'] for r in ROOMS if r['door']]
    bad, total, segs = [], 0, {}
    starts = [(None, GATE['x'], GATE['y'], 'S', '현관')]
    for r in ROOMS:
        for i, x, y, f, sp in seats_of(r['id']):
            P = (sp or PULL.get(f, [0, 0])) if f != 'S' else [0, 0]
            starts.append((r['id'], x + P[0], y + P[1], f, f"{r['name']} 자리{i}"))
    for fr, cx, cy, _, fname in starts:
        targets = [(None, GATE['x'], GATE['y'], 'S', '현관', None)] + [(r['id'], x, y, f, f"{r['name']} 자리{i}", sp) for r in ROOMS for i, x, y, f, sp in seats_of(r['id'])]
        for to, sx, sy, f, tname, sp in targets:
            if to and to == fr:   # 같은 방 안: go()의 규칙
                P = (sp or PULL.get(f)) if f != 'S' else None
                pts = [[cx, cy]] + ([[sx + P[0], sy + P[1]], [sx, sy]] if P else [[sx, sy]])
                if to == 'lounge' and SOFA(cx, cy) != SOFA(sx, sy):
                    pts[1:1] = sofa_way(cx, cy) if SOFA(cx, cy) else list(reversed(sofa_way(sx, sy)))
            else:
                pts = [[cx, cy]] + route(fr, cx, cy, to, sx, sy)
                P = (sp or PULL.get(f)) if (to and f != 'S') else None
                if P: pts.insert(len(pts) - 1, [sx + P[0], sy + P[1]])
            total += 1
            skip = ends + [pts[0], pts[-1]] + ([pts[-2]] if len(pts) > 1 else [])
            for h in walk(mask, pts, skip):
                key = (tuple(h['from']), tuple(h['to']))
                segs.setdefault(key, {'at': h['at'], 'n': 0, 'eg': f'{fname} → {tname}', 'furn': h['furn']})
                segs[key]['n'] += 1
                bad.append((fname, tname, h))
    wall = {k: v for k, v in segs.items() if not v['furn']}
    furn = {k: v for k, v in segs.items() if v['furn']}
    print(f'길 {total}개 검사 — 진짜 벽 뚫는 구간 {len(wall)}곳 · 가구 위 구간 {len(furn)}곳(참고)')
    for title, grp in (('진짜 벽', wall), ('가구', furn)):
        for (p, q), v in sorted(grp.items(), key=lambda kv: -kv[1]['n']):
            print(f'  [{title}{"·" + v["furn"] if v["furn"] else ""}] 구간 {list(p)} → {list(q)}  첫 칸 {list(v["at"])}  쓰는 길 {v["n"]}개 (예: {v["eg"]})')
    if a.all:
        for fname, tname, h in bad:
            print(f'    {fname} → {tname}: {h["from"]}→{h["to"]} 벽 {h["at"]}')
    if a.png:
        from PIL import ImageDraw
        out = im.copy(); ov = Image.new('RGBA', out.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for y in range(MH):
            for x in range(MW):
                if mask[y][x]: ov.putpixel((x, y), (255, 0, 160, 90))
        for u, v in EDGES: d.line([tuple(NODES[u]), tuple(NODES[v])], fill=(0, 120, 255, 255), width=2)
        for r in ROOMS:
            if r['door']: d.line([tuple(r['door']), tuple(NODES[r['at']])], fill=(0, 200, 120, 255), width=2)
        for (p, q), v in segs.items():
            if v['furn']: d.line([p, q], fill=(255, 170, 0, 200), width=2); continue   # 주황 = 가구 위
            d.line([p, q], fill=(255, 0, 0, 255), width=3); x, y = v['at']; d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=(255, 0, 0, 255), width=2)
        out = Image.alpha_composite(out.convert('RGBA'), ov); out.convert('RGB').save(a.png)
        print('겹친 그림:', a.png)
    sys.exit(1 if wall else 0)


if __name__ == '__main__':
    main()
