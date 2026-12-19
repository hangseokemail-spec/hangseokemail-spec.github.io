# 시안 A(바탕·거실·회의실·개발실·음악실) + 시안 B(대장실·우편함·리서치실·책장) + 따로 그린 그림방·대기실 → workroom/img/house1/whole.webp
# 쓰기(이 폴더에서): python3 compose.py
import json, numpy as np
from PIL import Image, ImageFilter, ImageDraw
W, H = 2304, 1470; HUB = '../../../../../../'
op = lambda p: Image.open(p).convert('RGB')
A, B = op('draft-a.webp').resize((W, H)), op('draft-b.webp').resize((W, H))
out = A.copy()
def put(src, box, f=1.2):   # box = 화면 좌표(1152×735)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rectangle([round(box[0] * 2), round(box[1] * 2), round(box[2] * 2) - 1, round(box[3] * 2) - 1], fill=255)
    out.paste(src, (0, 0), m.filter(ImageFilter.GaussianBlur(f)))
for x0, x1 in ((136, 352), (576, 784), (792, 1016)): put(B, (x0, 103.5, x1, 270))
put(B, (942, 435, 1012, 511))                       # 음악실 책장·스피커
for p, x, y, box in (('room-art.png', 120, 434, (136, 443, 344, 576)), ('room-wait.png', 792, 312, (808, 318, 1016, 440.5))):
    L = Image.new('RGB', (W, H)); L.paste(op(p).resize((480, 320), Image.LANCZOS), (x * 2, y * 2)); put(L, box)
    if 'wait' in p: put(L, (985, 314.5, 1011, 320))   # 벽 위로 올라온 화분
out.save(HUB + 'workroom/img/house1/whole.webp', quality=88, method=6)
Y = lambda y: (432 + .85 * (y - 432) - 64.8) * 2
m = json.load(open(HUB + 'workroom/house1/house.json'))
for r, v in m['rooms'].items():                     # 방 카드 작은 그림(위에서 본 모습)
    x0, y0, x1, y1 = v['rect']; t, b = Y(y0) - (90 if y0 == 176 else 6), Y(y1); s = min(b - t, (x1 - x0) * 2); cx = x0 + x1
    out.crop((round(cx - s / 2), round(b - s), round(cx + s / 2), round(b))).resize((520, 520), Image.LANCZOS).save(HUB + f'workroom/img/top/{r}.webp', quality=86)
# 어긋남: 옛 원화 윤곽과 견줘 벽·창·문틈이 움직였는지
def edge(i): g = np.asarray(i.convert('L').filter(ImageFilter.GaussianBlur(1.5))).astype(float); a, b = np.gradient(g); return np.hypot(a, b)
import sys
if len(sys.argv) > 1:
    E1, E2 = edge(out), edge(op(sys.argv[1]).resize((W, H)))
    P = lambda y: 432 + .85 * (y - 432) - 64.8
    for n, (a, b, c, d) in {'위 벽': (128, 98, 1024, 108), 'D1·D2 벽': (270, 262, 430, 290), 'D3·D4 벽': (700, 262, 870, 290), '왼 벽·창': (124, 100, 140, 590), '오른 벽·창': (1012, 100, 1030, 590), 'D5·D6 벽': (338, 320, 358, 580), 'D7·D8 벽': (794, 320, 814, 580), '남쪽 창': (400, 572, 752, 594), '발코니': (388, 580, 764, 665), '회의 의자': (400, 150, 530, 262), '소파': (466, 430, 618, 552), '식탁': (606, 340, 722, 424), '개발 책상': (170, 340, 310, 412), '피아노': (862, 440, 944, 500)}.items():
        R = 8; x0, y0, x1, y1 = a * 2, b * 2, c * 2, d * 2; q = E2[y0:y1, x0:x1]; q = (q - q.mean()) / q.std(); best = max(((q * ((w := E1[y0 + dy:y1 + dy, x0 + dx:x1 + dx]) - w.mean()) / (w.std() + 1e-6)).mean(), dx / 2, dy / 2) for dy in range(-R, R + 1) for dx in range(-R, R + 1))
        print(f'{n:10s} 가로 {best[1]:+.1f} 세로 {best[2]:+.1f}px (맞음 {best[0]:.2f})')
