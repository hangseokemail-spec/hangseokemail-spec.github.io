#!/usr/bin/env python3
"""표지를 눈으로 볼 판 만들기: 글줄 150장(판에 갈래·상 표시 없음), 자동 값 확인 40장, 가판대 24칸."""
import json, random, numpy as np, cv2, covers
from PIL import Image, ImageDraw
S = covers.S; P = lambda j: j['f'] if j['f'].startswith('/') else S + j['f']
def sheet(out, js, cols, w, ratio=1.32, draw=None, gap=8):
    h = round(w * ratio); rows = -(-len(js) // cols); s = Image.new('RGB', (cols * (w + gap), rows * (h + 20)), 'white'); d = ImageDraw.Draw(s)
    for i, j in enumerate(js):
        im = Image.open(P(j)).convert('RGB')
        if draw: im = draw(im, j)
        im.thumbnail((w, h)); x, y = i % cols * (w + gap), i // cols * (h + 20); s.paste(im, (x, y + 18)); d.text((x + 2, y), str(j['n']), 'black', covers_font)
    s.save(out, quality=80)
from mag import font; covers_font = font(15)
if __name__ == '__main__':
    A = json.load(open(S + 'measured.json')); N = [j for j in A if j['set'] == 'new' and j['색수']]; r = random.Random(150)
    m = [j for j in N if j.get('mass') and not j.get('award')]; a = [j for j in N if j.get('award')]; o = [j for j in N if not j.get('mass') and not j.get('award')]
    L = r.sample(m, 40) + r.sample(a, 30) + r.sample(o, 80); r.shuffle(L)
    for i, j in enumerate(L): j['n'] = i + 1
    json.dump([(j['n'], j['f']) for j in L], open(S + 'p/lines.json', 'w'))
    for k in range(0, 150, 12): sheet(S + f'p/L{k // 12 + 1:02d}.jpg', L[k:k + 12], 6, 255)
    def box(im, j):
        im = im.resize((480, round(480 * im.height / im.width))); d = ImageDraw.Draw(im)
        if j['얼굴높이']: 
            x, y, q = j['얼굴x'] * 4.8, j['얼굴y'] * im.height / 100, j['얼굴높이'] * im.height / 200; d.rectangle((x - q * .75, y - q, x + q * .75, y + q), outline='red', width=6)
        c = np.zeros((1, 1, 3))
        for t, k in ((0, '색1'), (1, '색2')):
            L_, C, h = j[k + '_L'], j[k + '_C'], np.radians(j[k + '_h']); la, lb = L_ + .3963377774 * C * np.cos(h) + .2158037573 * C * np.sin(h), 0
            l = (L_ + .3963377774 * C * np.cos(h) + .2158037573 * C * np.sin(h)) ** 3; m_ = (L_ - .1055613458 * C * np.cos(h) - .0638541728 * C * np.sin(h)) ** 3; s = (L_ - .0894841775 * C * np.cos(h) - 1.2914855480 * C * np.sin(h)) ** 3
            rgb = [4.0767416621 * l - 3.3077115913 * m_ + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m_ - .3413193965 * s, -.0041960863 * l - .7034186147 * m_ + 1.7076147010 * s]
            rgb = tuple(int(255 * min(1, max(0, 12.92 * v if v < .0031308 else 1.055 * max(v, 0) ** (1 / 2.4) - .055))) for v in rgb); d.rectangle((t * 240, im.height - 40, t * 240 + 240, im.height), fill=rgb)
        d.text((4, 4), f"색{j['색수']} 빈{j['빈자리']:.0f} 글{j['글덩이']}", 'lime', font(34), stroke_width=3, stroke_fill='black'); return im
    for k in (0, 20): sheet(S + f'p/V{k // 20 + 1}.jpg', L[k:k + 20], 7, 150, draw=box)
    # 가판대: 같은 갈래 12장 × 24칸, 자리는 제비
    G = {}
    for j in N: G.setdefault(j['g'], {}).setdefault(j['tid'], []).append(j)
    R = []; r = random.Random(24)
    for q in range(24):
        g = r.choice([g for g in G if len(G[g]) >= 24]); T = r.sample(sorted(G[g]), 12); c = [dict(r.choice(G[g][t])) for t in T]
        for i, j in enumerate(c): j['n'] = f'{q + 1}-{i + 1}'
        R.append([(j['n'], j['f']) for j in c]); sheet(S + f'p/r{q + 1:02d}.jpg', c, 6, 88, gap=4)
    json.dump(R, open(S + 'p/racks.json', 'w'))
    for k in range(6):
        I = [Image.open(S + f'p/r{k * 4 + i + 1:02d}.jpg') for i in range(4)]; w, h = I[0].size; s = Image.new('RGB', (w * 2 + 24, h * 2 + 20), 'white')
        for i, im in enumerate(I): s.paste(im, (i % 2 * (w + 24), i // 2 * (h + 20)))
        s.save(S + f'p/R{k + 1}.jpg', quality=82)
