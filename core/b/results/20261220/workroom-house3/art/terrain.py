# 실제 지형을 그림으로 — 화면 가로 = 방위(44~316도), 세로 = 앙각을 하늘과 같은 눈금 (e/78)^0.62 로. 하늘은 투명.
# 쓰기: python3 terrain.py <hgt 폴더> <나갈 webp>
import sys, json, numpy as np
from PIL import Image, ImageFilter
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]
src = open('skyline.py').read().split('\nAZ = np.arange')[0]; exec(src)      # 고도 읽는 함수만
A0, A1, POW, EM = 44, 316, .62, 14.0
W, H = 3264, 720; az = np.linspace(A0, A1, W); DS = np.concatenate([np.arange(250, 12000, 20), np.arange(12000, 60000, 60)])
hmax = (EM / 78) ** POW; ys = np.arange(H)[::-1] / H * hmax; es = 78 * ys ** (1 / POW)              # 아래=0도, 위=14도
rng = np.random.default_rng(3)
def noise(w, h, s):
    n = Image.fromarray((rng.random((max(2, h // s), max(2, w // s))) * 255).astype('uint8')).resize((w, h), Image.BICUBIC); return np.asarray(n).astype(float) / 255 - .5
rgb, al = np.zeros((H, W, 3)), np.zeros((H, W)); dist = np.full((H, W), 1e9); shade = np.zeros((H, W)); hz = np.zeros((H, W))
for x in range(W):
    la, lo = prj(az[x], DS); z = elev(la, lo); a = np.degrees(np.arctan2(z - H0 - EYE - DS ** 2 * .87 / 12742000, DS)); m = np.maximum.accumulate(a)
    i = np.searchsorted(m, es); ok = i < len(DS); i = np.clip(i, 0, len(DS) - 1); d = DS[i]
    p, q = prj(az[x], d); s = 45.0; ea, eb = elev(*[p + 0, q + s / 88700]), elev(*[p + 0, q - s / 88700]); na, nb = elev(p + s / 110980, q), elev(p - s / 110980, q)
    gx, gy = (ea - eb) / (2 * s), (na - nb) / (2 * s); n = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); lx, ly, lz = -.45, -.55, .70                # 남서쪽 위에서 부드러운 빛
    shade[:, x] = np.clip((-gx * lx - gy * ly + lz) * n, 0, 1.2); dist[:, x] = d; al[:, x] = ok; hz[:, x] = z[i]
    if x % 800 == 0: print(x, flush=True)
far = np.clip(1 - np.exp(-dist / 9500), 0, 1)[..., None]
f1, f2, f3 = noise(W, H, 5), noise(W, H, 14), noise(W, H, 60)
hi = np.clip((hz - 500) / 600, 0, 1)[..., None]
base = np.array([74, 82, 50]) * (1 - hi) + np.array([86, 80, 66]) * hi                     # 낮은 곳 소나무·밭, 높은 곳 겨울 활엽수(갈색빛)
col = base * (.42 + .85 * shade[..., None]) * (1 + .55 * f1[..., None] + .35 * f2[..., None] + .25 * f3[..., None])
col = col * (1 - .72 * far) + np.array([146, 166, 190]) * .72 * far
top = np.argmax(al > 0, 0)                                                                  # 능선 나무 윤곽(아주 얇게)
img = np.dstack([col.clip(0, 255), al * 255]).astype('uint8'); im = Image.fromarray(img, 'RGBA')
rgbim = im.convert('RGB').filter(ImageFilter.GaussianBlur(.7)); alpha = im.getchannel('A').filter(ImageFilter.GaussianBlur(.8))
rgbim.putalpha(alpha); rgbim.resize((W // 2 * 2, H), Image.LANCZOS).save(sys.argv[2], quality=86, method=6); print('끝', im.size, 'hmax', hmax)
