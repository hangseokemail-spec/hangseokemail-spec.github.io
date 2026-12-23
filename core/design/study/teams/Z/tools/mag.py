#!/usr/bin/env python3
"""지면 재기.
  mag.py measure 그림...       판형비, 색 넓이, 빈자리, 색 진하기를 한 줄 JSON으로
  mag.py grid 그림 나갈그림     5% 눈금을 겹쳐 자리를 눈으로 읽기 좋게
  mag.py sheet 나갈그림 그림...  여러 장을 한 판에(번호 붙음)
빈자리: 가로 40칸 타일 가운데 밝기 흔들림이 표준편차 4 아래인 칸의 몫(찍은 사진 속 빈 하늘도 들어간다)."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def measure(p):
    im = Image.open(p).convert('RGB'); w, h = im.size
    s = im.copy(); s.thumbnail((400, 520))
    q = s.quantize(24, kmeans=2).convert('RGB'); a = np.asarray(q).reshape(-1, 3)
    c, n = np.unique(a, axis=0, return_counts=True); o = np.argsort(-n)
    g = []                                       # 가까운 색끼리 묶기
    for i in o:
        for e in g:
            if np.linalg.norm(e[0] - c[i].astype(int)) < 42:
                e[1] += n[i]; break
        else: g.append([c[i].astype(int), int(n[i])])
    t = sum(e[1] for e in g); g.sort(key=lambda e: -e[1])
    l = np.asarray(s.convert('L')).astype(np.int16); b = max(4, s.width // 40)
    H, W = l.shape[0] // b * b, l.shape[1] // b * b
    v = l[:H, :W].reshape(H // b, b, W // b, b).std(axis=(1, 3))
    x = np.asarray(s).astype(int); sat = (x.max(2) - x.min(2)) / 255
    return {'file': p, 'px': [w, h], '세로/가로': round(h / w, 3),
            '색': [['#%02x%02x%02x' % tuple(int(k) for k in e[0]), round(100 * e[1] / t, 1)] for e in g[:7]],
            '3%넘는색수': sum(e[1] / t >= .03 for e in g), '빈자리%': round(100 * float((v < 4).mean()), 1),
            '진한색%': round(100 * float((sat > .45).mean()), 1), '평균밝기': round(float(l.mean()) / 255, 2)}


def font(n):
    try: return ImageFont.truetype('/root/.fonts/Pretendard-Bold.otf', n)
    except OSError: return ImageFont.load_default()


def grid(p, out):
    im = Image.open(p).convert('RGB')
    if im.width < 1000: im = im.resize((1000, round(im.height * 1000 / im.width)))
    d = ImageDraw.Draw(im); w, h = im.size; f = font(max(12, w // 80))
    for i in range(5, 100, 5):
        c = (255, 0, 160) if i % 10 == 0 else (0, 200, 255)
        d.line([(w * i / 100, 0), (w * i / 100, h)], fill=c); d.line([(0, h * i / 100), (w, h * i / 100)], fill=c)
        if i % 10 == 0: d.text((w * i / 100 + 2, 2), str(i), c, f); d.text((2, h * i / 100 + 2), str(i), c, f)
    im.save(out, quality=82)


def sheet(out, ps, cols=6, cw=260):
    ims = []
    for p in ps:
        try: i = Image.open(p).convert('RGB'); ims.append(i.resize((cw, round(i.height * cw / i.width))))
        except OSError as e: print('못 엶', p, e); ims.append(Image.new('RGB', (cw, cw), 'red'))
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]; hs = [max(i.height for i in r) + 26 for r in rows]
    s = Image.new('RGB', (cols * (cw + 8), sum(hs)), 'white'); d = ImageDraw.Draw(s); y = k = 0
    for r, h in zip(rows, hs):
        for j, i in enumerate(r):
            s.paste(i, (j * (cw + 8), y + 22)); k += 1; d.text((j * (cw + 8) + 2, y + 2), str(k), 'black', font(16))
        y += h
    s.save(out, quality=82)


if __name__ == '__main__':
    c, a = (sys.argv + [''])[1], sys.argv[2:]
    if c == 'measure':
        for p in a: print(json.dumps(measure(p), ensure_ascii=False))
    elif c == 'grid': grid(*a[:2])
    elif c == 'sheet': sheet(a[0], a[1:])
    else: print(__doc__)
