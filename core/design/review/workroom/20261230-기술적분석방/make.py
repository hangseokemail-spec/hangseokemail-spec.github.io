# 기술적 분석 방: 만든 그림의 화면과 종이 위 차트를 코드로 다시 그린다(오르면 빨강, 내리면 파랑, 글자와 숫자 없음)
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
src, out = sys.argv[1:3]
S = 3
def warp(layer, quad, size):  # layer(RGBA)를 quad(왼위 오위 오아 왼아)에 맞춘다
    w, h = layer.size; A = []; B = []
    for (x, y), (u, v) in zip(quad, [(0,0),(w,0),(w,h),(0,h)]):
        A += [[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]; B += [u, v]
    return layer.transform(size, Image.PERSPECTIVE, np.linalg.solve(np.array(A,float), np.array(B,float)), Image.BICUBIC)
im = Image.open(src).convert('RGB')
# 화면
W, H = 700*S, 190*S
sc = Image.new('RGBA', (W, H), (17, 27, 36, 255)); d = ImageDraw.Draw(sc)
for k in range(1, 4): d.line([(0, H*k/4), (W, H*k/4)], fill=(46, 62, 74, 255), width=2*S)
c = [(.12,.36),(.36,.22),(.22,.48),(.48,.36),(.36,.24),(.24,.54),(.54,.74),(.74,.58),(.58,.82),(.76,.96)]
Y = lambda v: H*(1 - v*.86 - .03)
mid = []
for i, (o, e) in enumerate(c):
    x = W*(.075 + i*.0945); col = (238, 74, 62, 255) if e > o else (74, 142, 232, 255)
    d.line([(x, Y(max(o,e)+.07)), (x, Y(min(o,e)-.07))], fill=col, width=5*S)
    d.rounded_rectangle([x-20*S, Y(max(o,e)), x+20*S, Y(min(o,e))], 3*S, fill=col)
    mid.append((x, Y((o+e)/2 - .20)))
P = []
for t in np.linspace(0, 1, 60):
    x = np.interp(t, np.linspace(0,1,10), [m[0] for m in mid]); w = np.exp(-((np.array([m[0] for m in mid])-x)/(W*.11))**2)
    P.append((x, float((w*np.array([m[1] for m in mid])).sum()/w.sum())))
d.line(P, fill=(250, 226, 160, 255), width=5*S, joint='curve')
L = warp(sc, [(194,90),(857,89),(812,239),(238,239)], im.size); im.paste(L, (0,0), L)
# 종이: 가는 선을 지우고 굵게 다시
m = Image.new('L', im.size, 0); ImageDraw.Draw(m).polygon([(376,440),(716,378),(728,520),(684,540),(640,610),(560,672),(380,728)], fill=255)
im.paste(im.filter(ImageFilter.MedianFilter(41)).filter(ImageFilter.GaussianBlur(6)), (0,0), m.filter(ImageFilter.GaussianBlur(4)))
ov = Image.new('RGBA', (im.width*S, im.height*S)); d = ImageDraw.Draw(ov); s = lambda p: [(x*S, y*S) for x, y in p]
for q in ([(388,632),(694,424)], [(392,714),(700,505)]): d.line(s(q), fill=(150,142,122,255), width=4*S)
z = [(402,700),(452,602),(486,640),(530,546),(566,586),(610,488),(640,528),(682,446)]
d.line(s(z), fill=(34,84,82,255), width=9*S, joint='curve')
for p in (z[0], z[-1]): d.ellipse([(p[0]-8)*S,(p[1]-8)*S,(p[0]+8)*S,(p[1]+8)*S], fill=(34,84,82,255))
ov = ov.resize(im.size, Image.LANCZOS); im.paste(ov, (0,0), ov)
# 다른 방과 같은 밝기로
a = np.asarray(im)/255.; a = a**.80
im = ImageEnhance.Color(Image.fromarray((a*255).clip(0,255).astype('uint8'))).enhance(1.04)
im.save(out+'.png'); im.resize((520,520), Image.LANCZOS).save(out+'.webp', quality=88, method=6)
