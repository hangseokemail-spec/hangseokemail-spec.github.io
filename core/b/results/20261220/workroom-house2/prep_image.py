# 원화(힉스필드 nano_banana_3) → 지도 바탕: 2배 크기로 맞추고, 도면에 없는 스툴 하나(우편함 분류대 남쪽)를 바닥으로 덮고, 도면(ref-plan)과 어긋난 정도를 칸별로 잼
# 쓰기: python3 prep_image.py <원화 png> <ref-plan.png> <나갈 webp>
import sys, numpy as np
from PIL import Image, ImageFilter
src, ref, out = sys.argv[1:4]
W, H = 2304, 1470                                   # 1152×735 의 2배(화면 Y 64.8~799.2)
im = Image.open(src).convert('RGB').resize((W, H), Image.LANCZOS)
a = np.asarray(im).astype(float)
# 스툴 지우기: 같은 높이의 옆 바닥(나뭇결이 가로라 그대로 이어짐)을 부드러운 가장자리로 덮음
x0, y0, x1, y1 = 1372, 408, 1424, 464; dx = -78
m = np.zeros((H, W)); m[y0:y1, x0:x1] = 1
m = np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(3))).astype(float)[..., None] / 255
a = a * (1 - m) + np.roll(a, -dx, axis=1) * m
im = Image.fromarray(a.clip(0, 255).astype('uint8')); im.save(out, quality=84, method=6)
# 어긋남 재기: 윤곽(경사 크기)을 칸마다 ±8px(2배) 밀어 가장 잘 겹치는 자리
def edge(i):
    g = np.asarray(i.convert('L').filter(ImageFilter.GaussianBlur(1.5))).astype(float); gy, gx = np.gradient(g); e = np.hypot(gx, gy); return e
E1 = edge(im); E2 = edge(Image.open(ref).convert('RGB').resize((W, H), Image.LANCZOS))
def best(box):
    x0, y0, x1, y1 = [int(v * 2) for v in box]; R = 10; b = E2[y0:y1, x0:x1]; b = (b - b.mean()) / (b.std() + 1e-6); r = []
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            c = E1[y0 + dy:y1 + dy, x0 + dx:x1 + dx]; c = (c - c.mean()) / (c.std() + 1e-6); r.append(((b * c).mean(), dx / 2, dy / 2))
    return max(r)
P = lambda y: 432 + .85 * (y - 432) - 64.8
for n, (x0, y0, x1, y1) in {'lead': (136, 176, 352, 328), 'meet': (360, 176, 568, 328), 'post': (576, 176, 784, 328), 'research': (792, 176, 1016, 328), 'dev': (136, 392, 344, 528), 'art': (136, 536, 344, 688), 'lounge': (400, 384, 752, 688), 'waitroom': (808, 392, 1016, 528), 'media': (808, 536, 1016, 688), 'D1-D2 벽': (280, 320, 430, 345), 'D3-D4 벽': (712, 320, 860, 345), '발코니': (392, 690, 760, 776)}.items():
    s, dx, dy = best((x0, P(y0), x1, P(y1))); print(f'{n:10s} 가로 {dx:+.1f}px 세로 {dy:+.1f}px (맞음 {s:.2f})')
