#!/usr/bin/env python3
"""사진 한 장의 밝기, 색, 무게 자리를 잰다. 원본은 저장소에 넣지 않고 재기만 한다.
  photo_measure.py <그림> [--box 왼쪽,위,폭,높이]   box는 눈으로 고른 주제의 자리(화면에 대한 %)
--box를 주면 주제와 배경을 견준다(밝기 차, 채도 차, 자잘함의 비). 무게 자리는 색과 밝기가 튀는 정도로 어림한 값이다.
"""
import argparse, json
import numpy as np
from PIL import Image, ImageFilter


def lab(rgb):
    c = rgb.astype(np.float32) / 255
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]], np.float32)
    x = c @ m.T / np.array([.9505, 1, 1.089], np.float32)
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('img')
    p.add_argument('--box')
    a = p.parse_args()
    im = Image.open(a.img).convert('RGB')
    size = im.size
    im.thumbnail((480, 480))
    v = lab(np.asarray(im))
    L, C = v[..., 0], np.hypot(v[..., 1], v[..., 2])
    hue = np.degrees(np.arctan2(v[..., 2], v[..., 1])) % 360
    h, w = L.shape
    out = {'크기': size, '가로세로': round(size[0] / size[1], 2)}
    out['밝기 5·50·95%'] = [round(float(x)) for x in np.percentile(L, [5, 50, 95])]
    out['넓이%'] = {'어두움(L<25)': round(float((L < 25).mean() * 100)), '중간': round(float(((L >= 25) & (L <= 75)).mean() * 100)), '밝음(L>75)': round(float((L > 75).mean() * 100))}
    out['채도 평균·95%'] = [round(float(C.mean())), round(float(np.percentile(C, 95)))]
    col = C > 12
    names = ['빨강', '주황', '노랑', '연두', '초록', '청록', '하늘', '파랑', '남색', '보라', '자주', '분홍']
    if col.any():
        k = np.histogram(hue[col], 12, (0, 360), weights=C[col])[0]
        k = k / k.sum() * 100
        out['색상 몫%(Lab 각 30도씩, 이름은 어림)'] = {f'{names[i]} {i*30}도': round(float(k[i])) for i in np.argsort(-k)[:4] if k[i] >= 3}
    out['색 거의 없는 넓이%'] = round(float((~col).mean() * 100))
    q = im.quantize(6, method=Image.Quantize.MEDIANCUT, kmeans=4)
    pal = q.getpalette()
    out['대표색'] = [{'hex': '#%02x%02x%02x' % tuple(pal[i * 3:i * 3 + 3]), 'area': round(n / (w * h) * 100)} for n, i in sorted(q.getcolors(), reverse=True)]
    soft = lab(np.asarray(im.filter(ImageFilter.GaussianBlur(max(w, h) / 60))))
    s = np.sqrt(((soft - soft.mean((0, 1))) ** 2).sum(-1))
    s = np.clip(s - np.percentile(s, 70), 0, None)
    if s.sum():
        yy, xx = np.mgrid[:h, :w]
        out['무게 자리%(어림)'] = [round(float((s * xx).sum() / s.sum() / w * 100)), round(float((s * yy).sum() / s.sum() / h * 100))]
    g = np.hypot(*np.gradient(L))
    out['자잘함 평균'] = round(float(g.mean()), 1)
    out['고요한 칸%(8x8로 나눠)'] = round(float(np.mean([g[h*i//8:h*(i+1)//8, w*j//8:w*(j+1)//8].mean() < 1.5 for i in range(8) for j in range(8)]) * 100))
    if a.box:
        x, y, bw, bh = [float(t) / 100 for t in a.box.split(',')]
        m = np.zeros((h, w), bool)
        m[int(y * h):int((y + bh) * h), int(x * w):int((x + bw) * w)] = True
        if not m.any() or m.all():
            p.error('box가 화면을 벗어나거나 전체를 덮어요')
        out['주제'] = {'넓이%': round(float(m.mean() * 100)), '가운데': [round((x + bw / 2) * 100), round((y + bh / 2) * 100)],
                     '밝기 차(주제-배경)': round(float(L[m].mean() - L[~m].mean())), '채도 차': round(float(C[m].mean() - C[~m].mean())),
                     '자잘함 비': round(float(g[m].mean() / max(g[~m].mean(), .01)), 1)}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
