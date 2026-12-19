# 실사 시안(real-a + 남쪽 유리 real-b) → 세로로 조금 밀린 것을 도면에 맞게 펴서 workroom/img/house1/whole.webp + 방 작은 그림
# 쓰기(저장소 맨 위): python3 core/b/results/20261220/workroom-house3/art/real.py <도면에 맞는 옛 원화 png>
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
W, H = 2304, 1470; A = 'core/b/results/20261220/workroom-house3/art/'
op = lambda p: Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS)
out, b = op(A + 'real-a.webp'), op(A + 'real-b.webp'); ref = op(sys.argv[1])
m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rectangle([864, 1138, 1248, 1174], fill=255); out.paste(b, (0, 0), m.filter(ImageFilter.GaussianBlur(1)))
def edge(i): g = np.asarray(i.convert('L').filter(ImageFilter.GaussianBlur(2))).astype(float); return np.abs(np.gradient(g)[0])   # 가로선만
def off(E1, E2, y0, y1, x0=130, x1=1022, R=26):
    q = E2[y0:y1, x0 * 2:x1 * 2]; q = (q - q.mean()) / q.std(); best = (-9, 0)
    for d in range(-R, R + 1):
        if y0 + d < 0 or y1 + d > H: continue
        w = E1[y0 + d:y1 + d, x0 * 2:x1 * 2]; best = max(best, ((q * (w - w.mean()) / (w.std() + 1e-6)).mean(), d))
    return best
def fit(img):
    E1, E2 = edge(img), edge(ref); S = []
    for y0, y1 in ((20, 110), (180, 220), (300, 520), (515, 590), (625, 700), (720, 860), (860, 915), (920, 1130), (1140, 1230), (1250, 1370), (1380, 1450)):
        c, d = off(E1, E2, y0, y1, R=8 if y0 in (180, 1380) else 26); S   # 위 벽·아래 울타리는 비슷한 가로선이 많아 좁게 찾음
        S.append(((y0 + y1) / 2, d, round(c, 2)))
    return S
S = fit(out); print('펴기 전(2배 px)', S)
S = [s for s in S if s[2] > .12]; ys = np.arange(H); sh = np.interp(ys, [0] + [s[0] for s in S] + [H - 1], [0] + [s[1] for s in S] + [0]); sh = np.convolve(np.pad(sh, 30, 'edge'), np.ones(61) / 61, 'valid')
a = np.asarray(out).astype(float); yy = np.clip(ys + sh, 0, H - 1.001); i = yy.astype(int); f = (yy - i)[:, None, None]; out = Image.fromarray((a[i] * (1 - f) + a[i + 1] * f).clip(0, 255).astype('uint8'))
r = fit(out); print('편 뒤(2배 px)', r); open(A + 'align-real.txt', 'w').write('가로선 줄마다 세로 어긋남(2배 px, 맞음)\n' + '\n'.join(map(str, r)))
out.save('workroom/img/house1/whole.webp', quality=88, method=6)
Y = lambda y: (432 + .85 * (y - 432) - 64.8) * 2
for r, v in json.load(open('workroom/house1/house.json'))['rooms'].items():
    x0, y0, x1, y1 = v['rect']; t, e = Y(y0) - (90 if y0 == 176 else 6), Y(y1); s = min(e - t, (x1 - x0) * 2); cx = x0 + x1
    out.crop((round(cx - s / 2), round(e - s), round(cx + s / 2), round(e))).resize((520, 520), Image.LANCZOS).save(f'workroom/img/top/{r}.webp', quality=86)
