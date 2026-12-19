# 눈 덮인 마당: whole.webp를 겨울로 고친 그림을 whole.webp 가로선에 맞게 펴고, 집 안은 투명하게 → workroom/img/house1/whole-snow.webp
# 쓰기(저장소 맨 위): python3 core/b/results/20261220/workroom-house3/art/snow.py <눈 그림 png>
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
W, H = 2304, 1470; op = lambda p: Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS)
im, ref = op(sys.argv[1]), op('workroom/img/house1/whole.webp')
def edge(i, ax): g = np.asarray(i.convert('L').filter(ImageFilter.GaussianBlur(2))).astype(float); return np.abs(np.gradient(g)[ax])
def off(E1, E2, a, b, ax, R=26):
    c = (lambda E, p, q: E[p:q, 280:2030] if ax == 0 else E[260:1200, p:q]); q = c(E2, a, b); q = (q - q.mean()) / q.std(); best = (-9, 0)
    for d in range(-R, R + 1):
        if a + d < 0 or b + d > (H if ax == 0 else W): continue
        w = c(E1, a + d, b + d); best = max(best, ((q * (w - w.mean()) / (w.std() + 1e-6)).mean(), d))
    return best
def fit(i, ax, seg): E1, E2 = edge(i, ax), edge(ref, ax); return [((a + b) / 2, *off(E1, E2, a, b, ax)[::-1]) for a, b in seg]
YS = [(y, y + 130) for y in range(190, 1130, 130)] + [(1130, 1230), (1250, 1400)]; XS = [(x, x + 220) for x in range(20, 2060, 220)]
def warp(a, S, n): S = [s for s in S if s[2] > .15]; t = np.arange(n); s = np.interp(t, [q[0] for q in S], [q[1] for q in S]); s = np.convolve(np.pad(s, 60, 'edge'), np.ones(121) / 121, 'valid'); y = np.clip(t + s, 0, n - 1.001); i = y.astype(int); f = (y - i).reshape(-1, *[1] * (a.ndim - 1)); return a[i] * (1 - f) + a[i + 1] * f
I = lambda a: Image.fromarray(a.clip(0, 255).astype('uint8'))
for ax, seg, n in ((0, YS, H), (1, XS, W), (0, YS, H)):
    S = fit(im, ax, seg); print('전', ax, [(int(a), d, round(c, 2)) for a, d, c in S]); a = np.asarray(im).astype(float)
    im = I(warp(a, S, n) if ax == 0 else warp(a.transpose(1, 0, 2), S, n).transpose(1, 0, 2))
print('뒤', [(d, round(c, 2)) for _, d, c in fit(im, 0, YS)], [(d, round(c, 2)) for _, d, c in fit(im, 1, XS)])
m = Image.new('L', (W, H), 255); ImageDraw.Draw(m).rectangle([254, 190, 2049, 1214], fill=0); im.putalpha(m.filter(ImageFilter.GaussianBlur(1.2)))
im.save('workroom/img/house1/whole-snow.webp', quality=84, method=6)
