#!/usr/bin/env python3
"""힉스필드 4×3 동작 시트 → 작업실 아틀라스(한 줄 12칸 × 160px, 투명 webp) (12/19 B 실행기).
칸마다 그림 덩어리를 찾아 시트 전체에 같은 배율(서 있는 키 중앙값 = 144px)로 줄이고, 발끝을 y=159, 가운데를 x=80에 맞춘다(기존 아틀라스와 같은 자리).
배경이 투명이 아니면 네 귀퉁이 색과 가까운 칸을 투명으로 뺀다.
쓰는 법: python3 cut_sheet.py <시트.png> <출력.webp> [--order 0,1,…,11] [--check 확인.png]
"""
import argparse, statistics
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--order'); ap.add_argument('--check'); ap.add_argument('--h', type=int, default=144)
a = ap.parse_args()
im = Image.open(a.src).convert('RGBA'); W, H = im.size
px = im.load()
if im.getchannel('A').getextrema()[0] > 200:   # 투명 아님 → 귀퉁이 색 빼기
    bg = [px[2, 2], px[W - 3, 2], px[2, H - 3], px[W - 3, H - 3]]
    for y in range(H):
        for x in range(W):
            r, g, b, _ = px[x, y]
            if min(abs(r - c[0]) + abs(g - c[1]) + abs(b - c[2]) for c in bg) < 36: px[x, y] = (r, g, b, 0)
cw, ch = W / 4, H / 3
cells = []
for i in range(12):
    c = im.crop((round(i % 4 * cw), round(i // 4 * ch), round((i % 4 + 1) * cw), round((i // 4 + 1) * ch)))
    bb = c.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
    cells.append((c, bb))
hs = [bb[3] - bb[1] for _, bb in cells if bb]
k = a.h / statistics.median(hs)
order = [int(v) for v in a.order.split(',')] if a.order else list(range(12))
atlas = Image.new('RGBA', (1920, 160), (0, 0, 0, 0))
for slot, i in enumerate(order):
    c, bb = cells[i]
    if not bb: continue
    f = c.crop(bb); w, h = f.size; kk = min(k, 156 / w, 158 / h)
    f = f.resize((max(1, round(w * kk)), max(1, round(h * kk))), Image.LANCZOS)
    atlas.alpha_composite(f, (slot * 160 + 80 - f.size[0] // 2, 159 - f.size[1]))
atlas.save(a.out, quality=90, method=6)
if a.check:
    g = Image.new('RGBA', atlas.size, (90, 150, 90, 255)); g.alpha_composite(atlas); g.convert('RGB').save(a.check)
print(a.out, '배율', round(k, 3), '칸', len(hs))
