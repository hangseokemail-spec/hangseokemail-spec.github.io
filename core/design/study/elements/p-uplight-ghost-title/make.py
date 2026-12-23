"""「유령학교」 아래에서 비춘 으스스한 제목. 굵고 가는 차이 큰 획, ㅇ·ㅎ의 눈 셋이 한 곳을 본다. python3 make.py"""
import os, sys, math, random
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H+'/../../teams/P/tools')
from logolib import *
def eye(x, y, r, w, ry=None): return ring(x, y, r, w, ry)
# 굵기: 기둥 58~70, 가로 26~34, 꼬리 6. 한 글자 0..400
yu = [eye(196, 96, 100, 46, 92),
      rs([(4, 238, 10), (40, 216, 34), (196, 212, 44), (352, 208, 38), (398, 178, 9)]),
      rs([(120, 214, 40), (118, 284, 58), (106, 350, 44), (66, 396, 8)]),
      rs([(266, 212, 40), (272, 290, 66), (272, 346, 56), (258, 398, 34), (222, 432, 7)])]
ryeong = [rs([(24, 20, 10), (52, 8, 34), (150, 2, 38), (176, 40, 40), (120, 74, 34), (52, 84, 36), (36, 130, 44), (74, 168, 38), (172, 156, 32), (222, 128, 8)]),
      rs([(318, -96, 9), (336, -58, 34), (332, 40, 66), (330, 140, 60), (322, 214, 12)]),
      rs([(214, 38, 9), (244, 48, 30), (326, 44, 30)]), rs([(206, 100, 9), (240, 108, 28), (326, 104, 28)]),
      eye(196, 330, 98, 45, 92)]
hak = [rs([(84, -34, 8), (108, -14, 34), (164, -10, 38), (196, -34, 8)]), rs([(6, 56, 9), (34, 40, 32), (128, 38, 38), (222, 30, 30), (250, 8, 8)]),
      eye(128, 138, 78, 38, 72),
      rs([(312, -90, 9), (330, -54, 34), (328, 60, 66), (328, 164, 56), (322, 218, 12)]), rs([(328, 96, 34), (376, 90, 32), (416, 66, 8)]),
      rs([(48, 316, 9), (80, 298, 36), (200, 296, 42), (306, 296, 52), (318, 350, 62), (300, 424, 46), (330, 474, 20), (372, 464, 7)])]
gyo = [rs([(40, 44, 9), (70, 18, 36), (200, 12, 44), (322, 10, 54), (332, 70, 60), (322, 146, 42), (300, 206, 9)]),
      rs([(118, 146, 9), (132, 178, 42), (132, 306, 48)]), rs([(222, 236, 9), (236, 262, 40), (238, 306, 46)]),
      rs([(-12, 366, 9), (26, 330, 34), (196, 318, 46), (362, 326, 38), (404, 366, 20), (390, 404, 7)])]
def tf(g, x, y, r, k): return translate(rotate(scale(g, k, k, origin=(200, 180)), r, origin=(200, 180)), x, y)
P = [(236, 104, -4, .98), (724, 142, 5, .98), (262, 540, 3, .93), (744, 578, -5, .94)]
def line(gs, x, mid, dy, rot, k, gap=20):
    """한 줄로 세운다: 앞 글자 끝에서 gap만큼 띄운다"""
    P = []
    for g, y, r in zip(gs, dy, rot):
        b = tf(g, 0, 0, r, k).bounds; P.append((x-b[0], mid+y-(b[1]+b[3])/2, r, k)); x += b[2]-b[0]+gap
    return P
S = [U(g) for g in (yu, ryeong, hak, gyo)]; P = line(S, 92, 330, (26, -20, 8, 14), (-5, 3, -2, 5), .735, 14); P[3] = (P[3][0]-34, *P[3][1:]); G = [tf(rnd(s, 5), *p) for s, p in zip(S, P)]
E = [(tf(Point(196, 96), *P[0]), 47), (tf(Point(196, 330), *P[1]), 46), (tf(Point(128, 138), *P[2]), 33)]
full = U(G); r1 = out(solid(U([full]+[c.buffer(r+14) for c, r in E])).intersection(out(full, 60)), 15)
r1 = U([out(full, 15)]+[c.buffer(r+14) for c, r in E]); r2 = out(ext(r1, 0, 0), 16)
LX, LY = 672, 640     # 등불. 모든 눈이 보고, 모든 빛이 여기서 온다
defs = ('<radialGradient id="bg" gradientUnits="userSpaceOnUse" cx="%d" cy="%d" r="900"><stop offset="0" stop-color="#7a5aa8"/><stop offset=".35" stop-color="#4b3685"/><stop offset="1" stop-color="#1e1748"/></radialGradient>' % (LX, 760)
  + '<radialGradient id="lt" gradientUnits="userSpaceOnUse" cx="%d" cy="%d" r="600"><stop offset="0" stop-color="#fffbd6"/><stop offset=".3" stop-color="#ffe9a3"/><stop offset=".62" stop-color="#bdeed2"/><stop offset="1" stop-color="#86cfd6"/></radialGradient>' % (LX, LY)
  + '<radialGradient id="gl"><stop offset="0" stop-color="#ffe9a3" stop-opacity=".95"/><stop offset=".25" stop-color="#ffd26b" stop-opacity=".45"/><stop offset="1" stop-color="#ffd26b" stop-opacity="0"/></radialGradient>')
def eyes(E, LX, LY, half):
    o = ''
    for i, (c, r) in enumerate(E):
        x, y = c.x, c.y; a = math.atan2(LY-y, LX-x); px, py = x+math.cos(a)*r*.42, y+math.sin(a)*r*.42
        o += '<clipPath id="e%d"><circle cx="%.1f" cy="%.1f" r="%s"/></clipPath><g clip-path="url(#e%d)"><circle cx="%.1f" cy="%.1f" r="%s" fill="#fff"/><circle cx="%.1f" cy="%.1f" r="%.1f" fill="#f0a21f"/><circle cx="%.1f" cy="%.1f" r="%.1f" fill="#1a1036"/><circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff"/>' % (i, x, y, r+4, i, x, y, r+4, px, py, r*.62, px+math.cos(a)*r*.08, py+math.sin(a)*r*.08, r*.36, px-r*.2, py-r*.22, r*.15)
        if i in half: o += '<path d="M%.1f %.1fh%.1fv%.1fq%.1f %.1f %.1f 0z" fill="#3f7f97"/><path d="M%.1f %.1fq%.1f %.1f %.1f 0" fill="none" stroke="#1a1036" stroke-width="7"/>' % (x-r-8, y-r-8, 2*r+16, r*.95, -r-8, r*.3, -2*r-16, x-r-8, y-r*.05-8, r+8, r*.3, 2*r+16)
        o += '</g><circle cx="%.1f" cy="%.1f" r="%s" fill="none" stroke="#1a1036" stroke-width="8"/>' % (x, y, r+3)
    return o
def body(G, E, lx, ly, half, D=1):
    o = path(r2, '#8f6cc9', 'opacity=".7"')+path(r1, '#1a1036')
    for g in G:
        c = g.centroid; a = math.atan2(ly-c.y, lx-c.x); vx, vy = math.cos(a), math.sin(a)
        o += path(g, 'url(#lt)')
        o += path(g.difference(translate(g, vx*9, vy*9)), '#2f6c86', 'opacity=".7"')             # 등불 반대쪽 그늘
        o += path(shine(g, 5, -vx*7, -vy*7, 1.2), '#fffef0')                                     # 등불 쪽 빛
    return o+eyes(E, lx, ly, half)
random.seed(3)
bg = '<rect width="1366" height="1024" fill="url(#bg)"/><g transform="translate(0 330)">'
# 달과 별 대신 창문: 학교 윤곽
bg += '<path d="M0 420L70 400V250L130 170L190 250V380H330V330H470V380H560V210L683 90L806 210V380H900V330H1040V380H1180V250L1240 170L1300 250V400L1366 420V1024H0Z" fill="#3a2d7c"/>'
for x, y in [(104, 290), (362, 420), (430, 420), (940, 420), (1000, 420), (1214, 290), (60, 480), (150, 480), (1190, 480), (1290, 480), (60, 600), (1290, 600)]:
    bg += '<path d="M%d %dv-34q22-30 44 0v34z" fill="%s"/>' % (x, y, '#50409a' if random.random() < .72 else '#f2b84b')
bg += '</g><path d="M0 850Q340 800 683 840T1366 846V1024H0Z" fill="#171039"/>'
# 휜 나무 두 그루
tree = '<path d="M-20 1024C40 860 10 700 60 560C40 640 96 690 60 800C70 900 90 980 130 1024ZM52 640C30 580-10 560-40 550C0 580 20 610 44 690ZM62 620C90 560 130 540 172 536C130 566 100 600 70 680Z" fill="#171039"/>'
bg += tree+'<g transform="translate(1366 0) scale(-1 1)">%s</g>' % tree
bg += '<circle cx="%d" cy="%d" r="430" fill="url(#gl)" opacity=".75"/>' % (LX, 900)
# 등불 든 아이(뒷모습)
kid = '<g transform="translate(652 928) scale(1.35)" stroke="#1a1036" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"><path d="M-22 44V8M10 44V8" stroke-width="14"/><path d="M-40 14C-42-34-28-48-6-48S30-34 28 14Z" fill="#e0503f"/><rect x="-28" y="-34" width="44" height="36" rx="9" fill="#3aa08c"/><path d="M-28-18H16" fill="none"/><path d="M-34-66q-16 14-10 40M22-66q16 14 10 40" fill="none" stroke-width="22"/><path d="M-34-66q-16 14-10 40M22-66q16 14 10 40" fill="none" stroke="#7a4526" stroke-width="11"/><circle cx="-6" cy="-76" r="32" fill="#7a4526"/><path d="M-6-66V-46" fill="none" stroke-width="4"/><path d="M-40-82q34-46 68 0q-34 12-68 0z" fill="#ffd23e"/><circle cx="-6" cy="-108" r="6" fill="#ffd23e"/><path d="M26-22L60-52" fill="none" stroke-width="13"/><path d="M60-58V-30" fill="none"/><path d="M46-30h28l6 40H40Z" fill="#fff3b0"/><path d="M46-30q14-16 28 0" fill="none"/></g>'
LXk = 732
defs = defs.replace('cx="672" cy="640"', 'cx="732" cy="650"')
logo = body(G, E, 732, 900, {1})
open(H+'/demo.html', 'w').write(page('유령학교', defs, bg+logo+'<circle cx="732" cy="890" r="190" fill="url(#gl)"/>'+kid, bg='#171039'))
g = tf(rnd(S[0], 5), 0, 0, 0, 1); e = [(Point(196, 96), 47)]
r1 = U([out(g, 22), Point(196, 96).buffer(62)]); r2 = out(r1, 18)
open(H+'/icon.svg', 'w').write(icon(defs.replace('cx="732" cy="650"', 'cx="150" cy="560"'), '<rect x="-200" y="-200" width="900" height="1000" fill="#4b3685"/><circle cx="180" cy="500" r="330" fill="url(#gl)"/>'+body([g], e, 110, 560, {}), '-72 -42 540 540'))
