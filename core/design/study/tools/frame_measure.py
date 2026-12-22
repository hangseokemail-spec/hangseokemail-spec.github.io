#!/usr/bin/env python3
"""작품 한 벌의 그림 여러 장에서 색의 넓이와 짝, 그대로인 자리를 화소로 잰다.
  frame_measure.py a.jpg b.jpg c.jpg d.jpg [--crop x,y,w,h] [--grid 2x2] [--k 8]
--crop  그림 안에서 작품이 차지한 자리만 자른다(%, 모든 그림에 똑같이). 누리집 머리글이나 전시용 바탕을 빼려고 쓴다
--grid  한 장에 여러 쪽이 든 그림(네 쪽 모음)을 쪽마다 나눈다. 쪽 사이 띠는 --gap 12(화소, design-refs 모음의 띠)로 뺀다
나오는 것: roles(색과 넓이 %), pairs(맞닿은 경계가 긴 두 색과 대비), keep(여러 쪽에서 같은 자리에 같은 그림이 있는 곳)
사진이 많으면 roles가 사진 색을 함께 센다. 무엇이 사진인지는 눈으로 갈라 적는다.
"""
import argparse, collections, json
import numpy as np
from PIL import Image


def lum(c):
    v = [x / 255 for x in c]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return round((x + .05) / (y + .05), 1)


def load(paths, crop, grid, gap):
    out = []
    for p in paths:
        im = Image.open(p).convert('RGB')
        if crop:
            x, y, w, h = crop
            im = im.crop((int(im.width * x / 100), int(im.height * y / 100), int(im.width * (x + w) / 100), int(im.height * (y + h) / 100)))
        cx, cy = grid
        for j in range(cy):
            for i in range(cx):
                w, h = (im.width - gap * (cx - 1)) // cx, (im.height - gap * (cy - 1)) // cy
                x, y = i * (w + gap), j * (h + gap)
                out.append(im.crop((x, y, x + w, y + h)))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('img', nargs='+')
    a.add_argument('--crop', type=lambda s: [float(v) for v in s.split(',')])
    a.add_argument('--grid', type=lambda s: [int(v) for v in s.split('x')], default=[1, 1])
    a.add_argument('--gap', type=int, default=0)
    a.add_argument('--k', type=int, default=8)
    o = a.parse_args()
    pages = load(o.img, o.crop, o.grid, o.gap)
    ims = [np.asarray(p.resize((200, 150), Image.NEAREST)).astype(int) for p in pages]
    px = np.concatenate([i.reshape(-1, 3) for i in ims])
    # 가장 흔한 색부터 고르고, 이미 고른 색에서 가까운(34 안) 색은 그 색에 합친다
    cnt = collections.Counter(map(tuple, (px // 8 * 8 + 4).tolist()))
    seeds = []
    for c, _ in cnt.most_common(4000):
        if all(np.linalg.norm(np.subtract(c, s)) > 34 for s in seeds):
            seeds.append(c)
        if len(seeds) >= 40:
            break
    S = np.array(seeds)
    lab = np.concatenate([np.linalg.norm(b[:, None] - S[None], axis=2).argmin(1) for b in np.array_split(px, 40)])
    area = np.bincount(lab, minlength=len(S)) / len(lab) * 100
    top = area.argsort()[::-1][:o.k]
    real = {int(t): np.median(px[lab == t], axis=0).astype(int).tolist() for t in top}
    hx = lambda c: '#%02x%02x%02x' % tuple(c)
    maps, edge = lab.reshape(len(ims), 150, 200), collections.Counter()
    for m in maps:
        for u, v in ((m[:, 1:], m[:, :-1]), (m[1:], m[:-1])):
            d = u != v
            for x, y in zip(np.minimum(u[d], v[d]), np.maximum(u[d], v[d])):
                edge[int(x), int(y)] += 1
    pairs = [{'a': hx(real[x]), 'b': hx(real[y]), 'contrast': contrast(real[x], real[y]), 'edge': round(n / sum(edge.values()) * 100, 1)}
             for (x, y), n in edge.most_common(60) if x in real and y in real][:8]
    # 5% 칸마다: 무늬가 있는데(칸 안의 변화) 다른 쪽에서도 똑같은 칸
    keep = []
    if len(ims) > 1:
        A = np.stack([np.asarray(p.resize((200, 150), Image.BOX)) for p in pages]).astype(float)
        for r in range(20):
            for c in range(20):
                b = A[:, r * 150 // 20:(r + 1) * 150 // 20, c * 10:(c + 1) * 10]
                med = np.median(b, axis=0)
                same = int((np.abs(b - med).mean(axis=(1, 2, 3)) < 6).sum())
                if med.std(axis=(0, 1)).mean() > 8 and same >= max(2, len(ims) * .6):
                    keep.append({'x': c * 5, 'y': r * 5, 'pages': f'{same}/{len(ims)}'})
    print(json.dumps({'pages': len(ims), 'roles': [{'hex': hx(real[int(t)]), 'area': round(float(area[t]), 1)} for t in top],
                      'rest': round(float(100 - area[top].sum()), 1), 'pairs': pairs, 'keep': keep}, ensure_ascii=False).replace('}, {', '},\n {'))


if __name__ == '__main__':
    main()
