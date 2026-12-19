# 우편실(post) 북쪽 벽 바깥문 그려 넣기 (12/19 B 실행기) — 석스님 20:44 "1층 주택 … 우편함 북쪽으로 문을 하나 내서 배달원이 편지 가지고 들어와"
# 지도 좌표(1152×864) 문틀 x 586~620, y 170~243 (옛 링 조명 자리). 닫힌 문은 그림에 굽고, 열린 모습은 wr.js .ndoor 층이 덮는다.
# 쓰는 법(맨 위에서): python3 core/b/results/20261220/workroom-motion/door_north.py <원본 whole.webp> → workroom/img/apt/whole.webp 덮어씀, 그다음 workroom-light/cut.py
import sys
from PIL import Image, ImageDraw, ImageFilter
src = sys.argv[1] if len(sys.argv) > 1 else 'workroom/img/apt/whole.webp'
im = Image.open(src).convert('RGB'); S = im.size[0] / 1152
R = lambda *v: [round(t * S) for t in v]
d = ImageDraw.Draw(im)
X0, Y0, X1, Y1 = 586, 170, 620, 243
# 그림자(문 둘레 벽에 살짝)
sh = Image.new('L', im.size, 0); ImageDraw.Draw(sh).rectangle(R(X0 - 2, Y0 - 2, X1 + 3, Y1), fill=110)
sh = sh.filter(ImageFilter.GaussianBlur(3 * S)); im.paste((30, 28, 26), (0, 0), sh); d = ImageDraw.Draw(im)
d.rectangle(R(X0, Y0, X1, Y1), fill=(236, 220, 192), outline=(150, 124, 92), width=round(S))            # 문틀
d.rectangle(R(X0 + 3, Y0 + 3, X1 - 3, Y1), fill=(206, 168, 124), outline=(140, 104, 70), width=round(S))   # 문짝
for py0, py1 in ((Y0 + 8, Y0 + 32), (Y0 + 38, Y1 - 8)):                                                    # 오목 판 두 개
    d.rectangle(R(X0 + 7, py0, X1 - 7, py1), fill=(194, 154, 110), outline=(168, 128, 88), width=round(S))
d.line(R(X0 + 7, Y0 + 8, X1 - 7, Y0 + 8), fill=(228, 196, 156), width=round(S))
d.ellipse(R(X1 - 8, Y0 + 34, X1 - 5, Y0 + 37), fill=(222, 180, 70), outline=(150, 110, 40))               # 손잡이
# 문 위 편지 표시(글자 없음): 작은 판에 봉투 그림
d.rounded_rectangle(R(X0 + 8, Y0 - 11, X1 - 8, Y0 - 3), radius=round(2 * S), fill=(242, 236, 224), outline=(150, 124, 92), width=round(S))
d.rectangle(R(X0 + 12, Y0 - 9.5, X1 - 12, Y0 - 4.5), fill=(255, 255, 255), outline=(200, 90, 70), width=max(1, round(S * .6)))
d.line(R(X0 + 12, Y0 - 9.5, (X0 + X1) / 2, Y0 - 6.5, X1 - 12, Y0 - 9.5), fill=(200, 90, 70), width=max(1, round(S * .6)))
# 발판(문턱 앞, 옛 삼각대 다리 가림)
d.rounded_rectangle(R(X0 - 3, Y1, X1 + 3, Y1 + 8), radius=round(2 * S), fill=(150, 108, 76), outline=(110, 78, 52), width=round(S))
d.line(R(X0, Y1 + 4, X1, Y1 + 4), fill=(170, 128, 92), width=round(S))
im.save('workroom/img/apt/whole.webp', quality=88, method=6)
im.resize((1152, 864)).crop((540, 100, 800, 320)).resize((780, 660)).save(sys.argv[2] if len(sys.argv) > 2 else '/tmp/door-check.png')
