# 밑그림(terrain-guide.png)대로 그린 실사 산 + 실제 능선 → workroom/img/house1/chiak.webp, 구름 → clouds.webp
# 쓰기: python3 chiak.py <산 png> <구름 png> <terr.webp> <나갈 폴더>.  세로 0~253/318 = 앙각 14~0도((e/78)^.62 눈금), 그 아래는 앞들
import sys, numpy as np
from PIL import Image, ImageFilter
m = Image.open(sys.argv[1]).convert('RGB'); k = m.size[1] / 878
W, H, HZ = 3000, 466, 371                                  # 466/318*253 = 371
im = np.asarray(m.crop((0, round(560 * k), m.size[0], m.size[1])).resize((W, H), Image.LANCZOS)).astype(float)
t = np.asarray(Image.open(sys.argv[3]).getchannel('A').resize((W, HZ), Image.LANCZOS)).astype(float); ridge = np.argmax(t > 128, 0)
lum = im.mean(2); sm = np.asarray(Image.fromarray(lum.astype('uint8')).filter(ImageFilter.GaussianBlur(1))).astype(float)
edge = np.zeros(W)
for x in range(W):                                          # 참 능선 ±26px 안에서 하늘→산으로 가장 크게 어두워지는 곳
    a, b = max(2, ridge[x] - 26), min(HZ - 2, ridge[x] + 30); d = sm[a - 2:b - 2, x] - sm[a + 2:b + 2, x]; edge[x] = a + np.argmax(d)
e = np.array([np.median(edge[max(0, x - 4):x + 5]) for x in range(W)])
X0 = int(W * .84)                                           # 서쪽 끝 먼 산은 옅은 안개빛이라 경계가 흐림 — 하늘색과의 차이로 찾고 매끈하게
for x in range(X0, W):
    c = im[:, x]; sky = np.median(c[:60], 0); d = np.abs(c - sky - 0).sum(1); d = np.convolve(d, np.ones(5) / 5, 'same'); e[x] = np.argmax(d[60:] > 34) + 60 if (d[60:] > 34).any() else ridge[x]
e[X0:] = [np.median(e[max(X0, x - 9):x + 10]) for x in range(X0, W)]
px = 14 / HZ; dif = (e - ridge); print('능선 차(화면 세로 비율) 중앙값 %.1fpx 90%% %.1fpx / %d' % (np.median(abs(dif)), np.percentile(abs(dif), 90), H))
y = np.arange(H)[:, None]; al = np.clip(y - e[None] - .5, 0, 1) * 255
hi = np.clip((lum - 120) / 90, 0, 1)[..., None] * (y < HZ * .86)[..., None]                       # 치악산은 흙산 — 흰 바위를 흙빛으로 눌러 줌
im = im * (1 - hi * .55) + np.array([112, 100, 84]) * hi * .55
o = Image.fromarray(np.dstack([im, al]).clip(0, 255).astype('uint8'), 'RGBA'); o.save(sys.argv[4] + '/chiak.webp', quality=84, method=6)
c = Image.open(sys.argv[2]).convert('RGBA'); c = c.crop((0, int(c.size[1] * .24), c.size[0], int(c.size[1] * .8))); n = np.asarray(c).astype(float)
g = int(c.size[0] * .12); w = np.linspace(0, 1, g)[None, :, None]; p = n.copy(); p[..., :3] *= n[..., 3:] / 255                                 # 양 끝을 겹쳐 이어 붙임(흘러도 안 끊기게)
q = p[:, :-g].copy(); q[:, :g] = p[:, :g] * w + p[:, -g:] * (1 - w); a = q[..., 3:]; q[..., :3] = np.where(a > 0, q[..., :3] * 255 / np.maximum(a, 1), 235)
Image.fromarray(q.clip(0, 255).astype('uint8'), 'RGBA').resize((1800, round(1800 * q.shape[0] / q.shape[1])), Image.LANCZOS).save(sys.argv[4] + '/clouds.webp', quality=80, method=6)
