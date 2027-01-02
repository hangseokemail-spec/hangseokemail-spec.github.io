#!/usr/bin/env python3
"""테두리 재기: 캐릭터를 게임 속 크기로 줄인 뒤, 가장자리가 바탕에서 떨어져 보이는지 잰다.

  python3 edge_check.py --width 126 --bg "#2782f7" --bg "#ffffff" hero.webp foe0.webp ...

- 그림 전체 평균은 진한 테두리와 밝은 몸이 서로 상쇄돼 잘 보이는 그림도 떨어뜨린다. 그래서 가장자리만 본다.
- 가장자리에서 안쪽 --band px 안에, 바탕과 밝기가 25 넘게 다르거나 색이 45(Lab 거리) 넘게 다른 점이 있으면 그 자리는 보이는 것으로 친다.
- 보이는 자리가 둘레의 80%를 넘으면 통과. 밝기만으로 잰 값도 함께 적는다. 이 값이 낮으면 색을 가려 보기 어려운 사람에게는 덜 보인다.
- 기준값 25, 45, 80은 종이비행단 그림 열 남짓을 눈으로 본 결과에 맞춘 출발값이다.
- 필요한 것: pillow, numpy, scipy, opencv-python-headless
"""
import argparse

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

MIN_GAP, MIN_COLOR, MIN_SHARE = 25, 45, 80


def lab(rgb):
    return cv2.cvtColor(np.asarray(rgb, np.float32).reshape(1, -1, 3) / 255, cv2.COLOR_RGB2LAB)[0]


def measure(path, width, bg, band):
    im = Image.open(path).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    a = np.pad(np.array(im), ((2, 2), (2, 2), (0, 0)))
    alpha = a[:, :, 3:] / 255
    shown = a[:, :, :3] * alpha + np.array(bg) * (1 - alpha)
    diff = lab(shown).reshape(*a.shape[:2], 3) - lab(bg)[0]
    gap, color = np.abs(diff[:, :, 0]), np.linalg.norm(diff, axis=2)
    body = a[:, :, 3] > 127
    edge = body & ~ndimage.binary_erosion(body)
    near = lambda hit: 100 * ndimage.maximum_filter(hit & body, size=2 * band + 1)[edge].mean()
    mean = abs(lab(a[body][:, :3])[:, 0].mean() - lab(bg)[0, 0])
    return near((gap >= MIN_GAP) | (color >= MIN_COLOR)), near(gap >= MIN_GAP), mean


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--width", type=int, required=True, help="게임 속 너비(px)")
    p.add_argument("--bg", action="append", required=True, help="바탕색. 여러 번 줄 수 있다")
    p.add_argument("--band", type=int, default=2, help="가장자리에서 안쪽으로 볼 폭(px)")
    p.add_argument("files", nargs="+")
    o = p.parse_args()
    for path in o.files:
        for b in o.bg:
            share, by_light, mean = measure(path, o.width, tuple(bytes.fromhex(b.lstrip("#"))), o.band)
            print(f"{path} 바탕 {b}: 둘레 {share:.0f}% {'통과' if share >= MIN_SHARE else '고침'} (밝기만 {by_light:.0f}%, 전체 평균 차이 {mean:.0f})")


if __name__ == "__main__":
    main()
