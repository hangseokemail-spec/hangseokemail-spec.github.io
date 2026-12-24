#!/usr/bin/env python3
"""캐릭터 시트 재기: 배경을 지운 PNG에서 캐릭터를 떼어 내 윤곽 겹침과 둘레를 잰다.

  python3 sheet_check.py [--bg "#a49c8e"] [--view 0] [--height 96] [--trim 2] 이름=시트.png 이름=시트.png ...
  python3 sheet_check.py --lineup 이름,이름,이름 줄세운그림.png

- 시트 하나에 여러 칸이 있으면 왼쪽부터 0, 1, 2 순서다. --view 로 견줄 칸을 고른다(-1 이면 맨 오른쪽, 보통 뒷모습).
- 겹침: 두 캐릭터를 같은 키로 맞춰 검게 칠했을 때 함께 덮는 넓이 ÷ 어느 한쪽이라도 덮는 넓이. 60%를 넘으면 몸을 바꾼다.
- 둘레: 게임 속 키(--height)로 줄인 뒤 가장자리 안쪽 2px 안에, 바닥과 밝기 25 또는 색 45(Lab 거리) 넘게 다른 점이 있는 자리의 비율. 80% 이상이면 통과.
  그림 전체의 밝기 평균은 진한 테두리와 밝은 몸이 상쇄돼 참고로만 적는다(재는 법은 종이비행단의 edge_check.py에서 옮김).
- 배경을 지운 자리에 옅은 띠가 남으면 둘레가 부풀려진다. 그럴 때는 --trim 2 처럼 원본에서 몇 px 깎고 잰다.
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
MIN_GAP, MIN_COLOR, MIN_SHARE = 25, 45, 80
BAND = 2          # 둘레에서 안쪽으로 볼 폭(px)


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


def lab(rgb):
    return cv2.cvtColor(np.asarray(rgb, np.float32).reshape(1, -1, 3) / 255, cv2.COLOR_RGB2LAB)[0]


def outline(im, bg, height, trim=0):
    """둘레에서 바닥과 갈라져 보이는 비율, 밝기만으로 잰 비율, 전체 평균 밝기 차이."""
    a = np.pad(np.array(im), ((1, 1), (1, 1), (0, 0)))
    if trim:
        a[:, :, 3] = ndimage.grey_erosion(a[:, :, 3], size=2 * trim + 1)
    im = Image.fromarray(a)
    im = im.crop(im.getchannel("A").getbbox())
    im = im.resize((max(1, round(im.width * height / im.height)), height), Image.LANCZOS)
    a = np.pad(np.array(im), ((2, 2), (2, 2), (0, 0)))
    alpha = a[:, :, 3:] / 255
    shown = a[:, :, :3] * alpha + np.array(bg) * (1 - alpha)
    diff = lab(shown).reshape(*a.shape[:2], 3) - lab(bg)[0]
    gap, color = np.abs(diff[:, :, 0]), np.linalg.norm(diff, axis=2)
    body = a[:, :, 3] > 127
    edge = body & ~ndimage.binary_erosion(body)

    def share(hit):
        return 100 * ndimage.maximum_filter(hit & body, size=2 * BAND + 1)[edge].mean()

    mean = abs(lab(a[body][:, :3])[:, 0].mean() - lab(bg)[0, 0])
    return share((gap >= MIN_GAP) | (color >= MIN_COLOR)), share(gap >= MIN_GAP), mean


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bg", default="#a49c8e", help="게임 바닥색")
    p.add_argument("--view", type=int, default=0, help="견줄 칸")
    p.add_argument("--height", type=int, default=96, help="게임 속 키(px)")
    p.add_argument("--trim", type=int, default=0, help="배경 지운 자리의 띠를 깎을 폭(원본 px)")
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

    bg = tuple(bytes.fromhex(o.bg.lstrip("#")))
    for a, b in combinations(who, 2):
        x, y = silhouette(who[a]), silhouette(who[b])
        v = 100 * (x & y).sum() / (x | y).sum()
        print(f"겹침 {a}·{b} {v:.0f}% {'고침' if v > MAX_OVERLAP else '통과'}")
    for name, im in who.items():
        seen, by_light, mean = outline(im, bg, o.height, o.trim)
        print(f"둘레 {name} {seen:.0f}% {'통과' if seen >= MIN_SHARE else '고침'} (밝기만 {by_light:.0f}%, 전체 평균 차이 {mean:.0f})")


if __name__ == "__main__":
    main()
