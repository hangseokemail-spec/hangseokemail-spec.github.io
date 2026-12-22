# 사진 자리에 넣을 그림 셋을 셈으로 만든다(바깥 사진 없음). 실제로 쓸 때는 자기 사진으로 바꾼다.
import io, numpy as np
from PIL import Image, ImageFilter, ImageDraw
def out(a, q=80):
    im = a if isinstance(a, Image.Image) else Image.fromarray(np.clip(a, 0, 255).astype('uint8')); b = io.BytesIO(); im.convert('RGB').save(b, 'JPEG', quality=q); b.seek(0); return b
def sea(w=960, h=576):                                  # 해 진 뒤의 바다: 수평선과 옆으로 긴 잔물결
    r = np.random.default_rng(5); y = np.linspace(0, 1, h)[:, None]; hz = .56; a = np.zeros((h, w, 3))
    sky = np.clip(y / hz, 0, 1); top, low = np.array([10, 38, 92]), np.array([86, 142, 196])
    a[:] = top + (low - top) * (sky ** 1.6)[..., None]
    n = np.array(Image.fromarray(r.integers(0, 255, (h, 60)).astype('uint8')).resize((w, h), Image.BICUBIC)).astype(float) - 128
    n2 = np.array(Image.fromarray(r.integers(0, 255, (h // 3, 22)).astype('uint8')).resize((w, h), Image.BICUBIC)).astype(float) - 128
    d = np.clip((y - hz) / (1 - hz), 0, 1); water = np.array([64, 116, 168]) * (1 - d)[..., None] + np.array([8, 30, 66]) * d[..., None]
    water = water + ((n * .13 + n2 * .1) * (.35 + d))[..., None]; a = np.where((y > hz)[..., None], water, a)
    im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); dr = ImageDraw.Draw(im); g = int(h * hz)
    for x0, x1, t in ((40, 210, 5), (520, 610, 4), (700, 905, 7)): dr.polygon([(x0, g), (x0 + 24, g - t), ((x0 + x1) // 2, g - t - 3), (x1 - 30, g - t), (x1, g)], fill=(18, 40, 74))
    for x in (90, 160, 560, 770, 840): dr.line([(x, g - 4), (x, g - 3)], fill=(255, 214, 150), width=2)
    return out(im.filter(ImageFilter.GaussianBlur(.6)))
def threads(w=960, h=576):                              # 오래 연 셔터에 남은 느린 물결
    r = np.random.default_rng(8); x = np.linspace(0, 1, w); acc = np.zeros((h, w)); yy = np.arange(h)[:, None]
    for i in range(46):
        k = i / 45; f = 2.1 + .5 * k; y0 = h * (.5 + .26 * (k - .5)) + h * (.27 * (1 - .6 * k)) * np.sin(2 * np.pi * f * x + 1.1 * k + .5) * (.55 + .45 * np.sin(np.pi * x)) + h * .012 * np.sin(2 * np.pi * 34 * x + 9 * k) * np.exp(-((x - .6) / .16) ** 2)
        acc += (.35 + .5 * r.random()) * np.exp(-((yy - y0) / 1.25) ** 2) + .07 * np.exp(-((yy - y0) / 9) ** 2)
    a = np.stack([acc * 74, acc * 104, acc * 190], -1) + np.array([10, 10, 26]); return out(a, 82)
def city(w=1920, h=576):                                # 창에 불 켜진 밤 도시
    r = np.random.default_rng(12); im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
    for y in range(h): k = y / h; d.line([(0, y), (w, y)], fill=(int(14 + 44 * k), int(20 + 34 * k), int(46 + 34 * k)))
    for layer, (c, lo, hi, on) in enumerate([((22, 28, 56), .22, .52, .16), ((14, 18, 38), .38, .72, .3), ((7, 9, 20), .6, .84, .42)]):
        x = -20
        while x < w:
            bw = int(r.integers(54, 130)); t = int(h * r.uniform(lo, hi)); d.rectangle([x, t, x + bw, h], fill=c)
            s = 5 + layer * 2
            for wy in range(t + 8, h - 40, s * 2 + 3):
                for wx in range(x + 7, x + bw - s - 3, s * 2 + 1):
                    if r.random() < on: v = r.uniform(.35, 1); d.rectangle([wx, wy, wx + s - 2, wy + s], fill=tuple(int(q * v) for q in ((255, 206, 128) if r.random() < .8 else (196, 220, 255))))
            x += bw + int(r.integers(2, 12))
        im = im.filter(ImageFilter.GaussianBlur([2.2, 1.1, .5][layer])); d = ImageDraw.Draw(im)
    for i in range(3): yy = h - 26 + i * 7; d.line([(0, yy), (w, yy)], fill=[(255, 120, 90), (255, 220, 160), (120, 40, 40)][i], width=2)
    return out(im.filter(ImageFilter.GaussianBlur(.5)))
