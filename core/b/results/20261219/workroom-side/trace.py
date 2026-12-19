#!/usr/bin/env python3
"""walk-trace.json(shots.js가 1초마다 적은 발끝 좌표)을 지도 그림 위에 선으로 — walk-trace.png. 벽 칸(wallcheck 가림)을 지난 점은 빨간 동그라미."""
import json, importlib.util, sys
from pathlib import Path
from PIL import Image, ImageDraw
D = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('wc', D / 'wallcheck.py'); wc = importlib.util.module_from_spec(spec); sys.argv = ['x']; spec.loader.exec_module(wc)
im, mask = wc.wall_mask(); im = im.convert('RGBA'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
tr = json.loads((D / 'walk-trace.json').read_text()); bad = 0
COL = [(0, 90, 255), (0, 170, 90), (230, 120, 0), (160, 0, 200), (0, 160, 200), (200, 0, 90)]
for i, (n, pts) in enumerate(sorted(tr.items())):
    c = COL[i % len(COL)] + (230,)
    if len(pts) > 1: d.line([tuple(p) for p in pts], fill=c, width=2)
    for x, y in pts:
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=c)
        if 0 <= y < wc.MH and 0 <= x < wc.MW and mask[y][x] and not wc.furn_of(x, y): bad += 1; d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(255, 0, 0, 255), width=2)
Image.alpha_composite(im, ov).convert('RGB').save(D / 'walk-trace.png')
print(f'자취 {len(tr)}명 · 점 {sum(len(v) for v in tr.values())}개 · 벽 칸 위 점 {bad}개 → walk-trace.png')
