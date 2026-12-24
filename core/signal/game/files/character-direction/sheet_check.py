#!/usr/bin/env python3
"""캐릭터 시트 재기: 배경을 지운 PNG에서 캐릭터를 떼어 내 윤곽 겹침과 밝기를 잰다.

  python3 sheet_check.py [--bg "#a49c8e"] [--view 0] 이름=시트.png 이름=시트.png ...
  python3 sheet_check.py --lineup 이름,이름,이름 줄세운그림.png

- 시트 하나에 여러 칸이 있으면 왼쪽부터 0, 1, 2 순서다. --view 로 견줄 칸을 고른다(-1 이면 맨 오른쪽, 보통 뒷모습).
- 겹침: 두 캐릭터를 같은 키로 맞춰 검게 칠했을 때 함께 덮는 넓이 ÷ 어느 한쪽이라도 덮는 넓이. 60%를 넘으면 몸을 바꾼다.
- 밝기: 0(검정)~100(흰색). 게임 바닥색과 25 넘게 차이 나야 한다.
- 필요한 것: pillow, numpy, scipy, opencv-python-headless
"""
import argparse
from itertools import combinations

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

KEY = 64          # 견줄 때 맞추는 키(px)
MAX_OVERLAP = 60  # %
MIN_LIGHT_GAP = 25


def figures(path):
    """투명한 PNG에서 큰 덩어리를 왼쪽부터 돌려준다. 색 견본처럼 작은 덩어리는 버린다."""
    a = np.array(Image.open(path).convert("RGBA"))
    label, n = ndimage.label(ndimage.binary_closing(a[:, :, 3] > 100, iterations=3))
    boxes = ndimage.find_objects(label)
    tallest = max(b[0].stop - b[0].start for b in boxes)
    out = []
    for i, box in enumerate(boxes, 1):
        if box[0].stop - box[0].start < tallest * 0.4:
            continue
        cut = a[box].copy()
        cut[:, :, 3][label[box] != i] = 0
        out.append((box[1].start, Image.fromarray(cut)))
    return [im for _, im in sorted(out, key=lambda t: t[0])]


def silhouette(im, width=256):
    im = im.resize((max(1, round(im.width * KEY / im.height)), KEY), Image.LANCZOS)
    a = np.array(im)[:, :, 3] > 127
    out = np.zeros((KEY, width), bool)
    left = width // 2 - round(np.where(a)[1].mean())
    x0, x1 = max(0, left), min(width, left + a.shape[1])
    out[:, x0:x1] = a[:, x0 - left:x1 - left]
    return out


def lightness(rgb):
    return cv2.cvtColor(np.asarray(rgb, np.uint8).reshape(1, -1, 3), cv2.COLOR_RGB2LAB)[0, :, 0].mean() / 2.55


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bg", default="#a49c8e", help="게임 바닥색")
    p.add_argument("--view", type=int, default=0, help="견줄 칸")
    p.add_argument("--lineup", help="그림 한 장에 줄 세운 캐릭터 이름(쉼표, 왼쪽부터)")
    p.add_argument("files", nargs="+")
    o = p.parse_args()

    if o.lineup:
        names, figs = o.lineup.split(","), figures(o.files[0])
        if len(names) != len(figs):
            p.error(f"이름은 {len(names)}개인데 그림에서 {len(figs)}명을 찾았습니다")
        who = dict(zip(names, figs))
    else:
        who = {}
        for item in o.files:
            name, _, path = item.partition("=")
            who[name] = figures(path)[o.view]

    bg = lightness(tuple(bytes.fromhex(o.bg.lstrip("#"))))
    for a, b in combinations(who, 2):
        x, y = silhouette(who[a]), silhouette(who[b])
        v = 100 * (x & y).sum() / (x | y).sum()
        print(f"겹침 {a}·{b} {v:.0f}% {'고침' if v > MAX_OVERLAP else '통과'}")
    for name, im in who.items():
        a = np.array(im)
        light = lightness(a[a[:, :, 3] > 127][:, :3])
        gap = abs(light - bg)
        print(f"밝기 {name} {light:.0f}, 바닥 {bg:.0f}, 차이 {gap:.0f} {'통과' if gap >= MIN_LIGHT_GAP else '고침'}")


if __name__ == "__main__":
    main()
