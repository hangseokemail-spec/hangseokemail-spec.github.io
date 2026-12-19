# 밑그림(terrain-guide.png)대로 그린 실사 산 + 실제 능선 → workroom/img/house1/chiak.webp, 구름 → clouds.webp
# 쓰기: python3 chiak.py <산 png> <구름 png> <terr.webp> <나갈 폴더>.  세로 0~253/318 = 앙각 14~0도((e/78)^.62 눈금), 그 아래는 앞들
import sys, numpy as np
from PIL import Image, ImageFilter
m = Image.open(sys.argv[1]).convert('RGB'); k = m.size[1] / 878
W, H, HZ = 3000, 466, 371                                  # 466/318*253 = 371
im = np.asarray(m.crop((0, round(560 * k), m.size[0], m.size[1])).resize((W, H), Image.LANCZOS)).astype(float)
t = np.asarray(Image.open(sys.argv[3]).getchannel('A').resize((W, HZ), Image.LANCZOS)).astype(float); ridge = np.argmax(t > 128, 0)
lum = im.mean(2); sm = np.asarray(Image.fromarray(lum.astype('uint8')).filter(ImageFilter.GaussianBlur(1))).astype(float)
g = np.asarray(Image.fromarray(im.clip(0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(.8))).astype(float)
edge = np.zeros(W)
for x in range(W):                                          # 위에서 내려오며 바로 위 하늘색과 처음 달라지는 곳(밝은 바위도 색으로 구별)
    a = max(14, ridge[x] - 34); ref = np.median(g[max(0, a - 30):a, max(0, x - 6):x + 7].reshape(-1, 3), 0); c = g[a:HZ, x]
    d = abs((c[:, 0] - c[:, 2]) - (ref[0] - ref[2])) * 1.6 + abs(c.mean(1) - ref.mean()); hit = (d[:-2] > 26) & (d[1:-1] > 26) & (d[2:] > 26); edge[x] = a + (np.argmax(hit) if hit.any() else ridge[x] - a)
e = np.array([np.median(edge[max(0, x - 3):x + 4]) for x in range(W)])
px = 14 / HZ; dif = (e - ridge); print('능선 차(화면 세로 비율) 중앙값 %.1fpx 90%% %.1fpx / %d' % (np.median(abs(dif)), np.percentile(abs(dif), 90), H))
y = np.arange(H)[:, None]; al = np.clip(y - e[None] - .5, 0, 1) * 255
hi = np.clip((lum - 120) / 90, 0, 1)[..., None] * ((y < HZ * .86) & (np.arange(W)[None] < W * .55))[..., None]                       # 치악산은 흙산 — 흰 바위를 흙빛으로 눌러 줌
im = im * (1 - hi * .55) + np.array([112, 100, 84]) * hi * .55
o = Image.fromarray(np.dstack([im, al]).clip(0, 255).astype('uint8'), 'RGBA'); o.save(sys.argv[4] + '/chiak.webp', quality=84, method=6)
c = Image.open(sys.argv[2]).convert('RGBA'); c = c.crop((0, int(c.size[1] * .24), c.size[0], int(c.size[1] * .8))); n = np.asarray(c).astype(float)
g = int(c.size[0] * .12); w = np.linspace(0, 1, g)[None, :, None]; p = n.copy(); p[..., :3] *= n[..., 3:] / 255                                 # 양 끝을 겹쳐 이어 붙임(흘러도 안 끊기게)
q = p[:, :-g].copy(); q[:, :g] = p[:, :g] * w + p[:, -g:] * (1 - w); a = q[..., 3:]; q[..., :3] = np.where(a > 0, q[..., :3] * 255 / np.maximum(a, 1), 235)
Image.fromarray(q.clip(0, 255).astype('uint8'), 'RGBA').resize((1800, round(1800 * q.shape[0] / q.shape[1])), Image.LANCZOS).save(sys.argv[4] + '/clouds.webp', quality=80, method=6)
