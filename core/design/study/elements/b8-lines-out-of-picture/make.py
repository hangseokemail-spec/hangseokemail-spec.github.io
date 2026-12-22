# 거리 그림의 한 점에서 흰 줄을 옆 칸 끝까지 뽑고 그 줄 위에 말을 얹는다. 지금과 바꾼 뒤를 같은 눈높이로. 그림은 모두 도형. 지어낸 예. 960x540pt.
import random
from bones import *
D = Deck({'dk1': '0C2233', 'lt1': 'FFFFFF', 'dk2': '9DB2C1', 'lt2': 'DCE4E9', 'accent1': 'C4573B', 'accent2': '4E8B57', 'accent3': '0A4A7C'},
 {'거리와 줄': [('제목', 'title', 0, 40, 18, 880, 44, 30, True, '어디, 언제', 'bg1', 'ctr')]}, num=None)
W, T = 590, 78                                             # 그림의 오른쪽 끝, 위 끝
VX, VY, F = 292, 214, 330                                  # 사라지는 점과 초점
P = lambda X, Y, Z: (VX + F * X / Z, VY + F * (1.6 - Y) / Z)   # X 오른쪽, Y 높이(m), Z 앞뒤(m). 눈높이 1.6m는 잠깐 띄워 4m로 쓴다
P = lambda X, Y, Z: (VX + F * X / Z, VY + F * (4.2 - Y) / Z)
def quad(z, nm, X0, X1, Z0, Z1, col, Y=0): poly(z, nm, [P(X0, Y, Z0), P(X1, Y, Z0), P(X1, Y, Z1), P(X0, Y, Z1)], col)
def box3(z, nm, X0, X1, H, Z0, Z1, front, side, roof, Y0=0):   # 앞면, 보이는 옆면, 지붕
    s = X1 if X1 < 0 else X0
    if X1 < 0 or X0 > 0: poly(z, nm + ' 옆', [P(s, Y0, Z0), P(s, Y0, Z1), P(s, H, Z1), P(s, H, Z0)], side)
    if H < 4.2: poly(z, nm + ' 지붕', [P(X0, H, Z0), P(X1, H, Z0), P(X1, H, Z1), P(X0, H, Z1)], roof)
    a, b = P(X0, H, Z0), P(X1, Y0, Z0); return shape(z, nm + ' 앞', S.RECTANGLE, a[0], a[1], b[0]-a[0], b[1]-a[1], front)
def car(z, X, Z, c, d):
    box3(z, '차 아래', X - .9, X + .9, .85, Z, Z + 4.2, c, d, c, .25); box3(z, '차 위', X - .75, X + .75, 1.5, Z + .7, Z + 3.4, '2B3A46', '22303A', c, .85)
    for s in (-1, 1):
        a = P(X + s*.65, .62, Z); r = 330 * .11 / Z; shape(z, '뒷등', S.OVAL, a[0] - r, a[1] - r, 2*r, 2*r, 'E0523C')
def bus(z, X, Z, L=11):
    box3(z, '버스', X - 1.25, X + 1.25, 3.1, Z, Z + L, 'F1EEE6', 'CFCBC0', 'FFFFFF', .35); a, b = P(X - 1.05, 2.75, Z), P(X + 1.05, 1.55, Z); shape(z, '버스 창', S.RECTANGLE, a[0], a[1], b[0]-a[0], b[1]-a[1], '2B3A46')
    a, b = P(X - 1.25, 1.2, Z), P(X + 1.25, .95, Z); shape(z, '버스 띠', S.RECTANGLE, a[0], a[1], b[0]-a[0], b[1]-a[1], 'a1')
def tree(z, X, Z, h=5.2):
    a, b = P(X, 0, Z), P(X, h, Z); w = F * .16 / Z; shape(z, '나무 줄기', S.RECTANGLE, a[0] - w/2, b[1], w, a[1] - b[1], '6B5545')
    for dx, dy, r, c in ((-.55, -.5, 1.15, '447A4C'), (.55, -.4, 1.1, '4E8B57'), (0, .45, 1.25, '5C9A64')): p = P(X + dx, h + dy, Z); q = F * r / Z; shape(z, '나무 잎', S.OVAL, p[0] - q, p[1] - q*.9, 2*q, 1.8*q, c)
def person(z, X, Z, c):
    a, h = P(X, 0, Z), F * 1.65 / Z; shape(z, '걷는 사람 몸', S.ROUNDED_RECTANGLE, a[0] - h*.13, a[1] - h*.8, h*.26, h*.8, c).adjustments[0] = .5; shape(z, '걷는 사람 머리', S.OVAL, a[0] - h*.1, a[1] - h, h*.2, h*.2, 'E3C2A0')
def street(z, new):
    shape(z, '하늘', S.RECTANGLE, 0, T, W, VY - T + 4, 'CFE2EE'); shape(z, '땅', S.RECTANGLE, 0, VY, W, 540 - VY, '6F777E')
    wk = 6.2 if new else 7.6                               # 찻길 절반 너비
    for s in (-1, 1):
        quad(z, '보도', s*wk, s*11, 4, 120, 'D9D2C5'); random.seed(4 if s < 0 else 9); Z = 78
        for Z1, Z0, h, c, d in ((120, 62, 9, 'B7A596', 'A5937F'), (62, 40, 13, 'C9B8A4', 'B09C86'), (40, 25, 10, 'A98872', '93735E'), (25, 14, 14, 'C2AE9A', 'AA947E'), (14, 5, 11, '9C7F6B', '866B58')):
            poly(z, '집', [P(s*11, 0, Z0), P(s*11, 0, Z1), P(s*11, h, Z1), P(s*11, h, Z0)], c if s < 0 else d)
            n = 5
            for i in range(n):                             # 창
                for y in range(4, int(h) - 1, 3):
                    za, zb = Z0 + (Z1-Z0)*(i+.25)/n, Z0 + (Z1-Z0)*(i+.7)/n
                    if za > 6: poly(z, '창', [P(s*11, y, za), P(s*11, y, zb), P(s*11, y+1.5, zb), P(s*11, y+1.5, za)], '5E7180')
    if new:
        quad(z, '버스 길', -3.1, 3.1, 4, 120, 'a1')
        for X in (-3.1, 0, 3.1): quad(z, '차선', X - .07, X + .07, 4, 110, 'FFFFFF')
        for i in range(7): quad(z, '건널목', -6 + i*1.75, -5.1 + i*1.75, 8.2, 10.2, 'FFFFFF')
    else:
        for X in (-3.7, 3.7):
            for i in range(11): quad(z, '차선', X - .07, X + .07, 5 + i*6, 8 + i*6, 'E9ECEE')
        quad(z, '가운데 줄', -.12, .12, 4, 110, 'E5C35A')
    if new:
        for Z in (52, 34, 22): 
            for s in (-1, 1): tree(z, s*8.2, Z)
        bus(z, 1.6, 27); bus(z, -1.6, 44); car(z, 4.7, 30, '7B93A8', '667D91'); car(z, -4.7, 24, 'A9B4BC', '8F9AA3')
        tree(z, -8.2, 14.5); tree(z, 8.2, 14.5)
        for X, Z, c in ((-7.3, 17, '33506B'), (-8.6, 13, '8A4F6A'), (7.2, 18, '3F6B55'), (-2.2, 9.3, '3A5A78'), (1.6, 9.0, '7A5A3A')): person(z, X, Z, c)
    else:
        for Z, c, d in ((46, '7B93A8', '667D91'), (30, 'A9B4BC', '8F9AA3'), (20, '8C6F60', '76594B')): car(z, 6.3, Z, c, d); car(z, -6.3, Z + 3, d, c)
        for X, Z, c, d in ((1.9, 48, 'A9B4BC', '8F9AA3'), (1.9, 34, '7B93A8', '667D91'), (-1.9, 40, '8C6F60', '76594B')): car(z, X, Z, c, d)
        bus(z, 5.1, 20.5, 10); car(z, 1.9, 15, 'B9B2A6', 'A09889'); car(z, -5.0, 17, '5F7285', '4E6072')
        person(z, 8.7, 16, '33506B'); person(z, 9.4, 17.5, '8A4F6A')
def page(t, new, notes, say):
    z = D.slide('거리와 줄', {0: t}, say, 'ink'); street(z, new)
    shape(z, '위 띠', S.RECTANGLE, 0, 0, 960, T, 'a3'); shape(z, '옆 칸', S.RECTANGLE, W, T, 960 - W, 540 - T, 'ink')
    z.shapes._spTree.append(z.shapes.title._element)        # 제목을 맨 위로
    for (px, py), y, head, body in notes:
        if abs(py - y) > 1: line(z, '꺾임', px, py, px, y, 'bg', 2)
        line(z, '이끄는 줄', px, y, 932, y, 'bg', 2); shape(z, '짚은 점', S.OVAL, px - 5, py - 5, 10, 10, 'bg')
        text(z, '줄 위의 말', W + 34, y - 62, 932 - W - 34, 58, [[(head, {'bold': True, 'size': 20})], [(body, {'size': 15, 'color': 'pale'})]], 16, 'bg', anchor=AN.BOTTOM, sp=1.12)
    text(z, '밝힘', W + 34, 510, 300, 18, '지어낸 거리(한빛시). 그림은 설명용', 12, 'soft')
page('구시장 앞 거리, 지금', 0, [(P(5.1, 2.6, 20.5), 190, '버스가 선 차를 비켜 간다', '갓길에 선 차 때문에 차로를 두 번 바꾼다'), (P(8.7, .2, 16), 330, '걷는 길이 좁다', '두 사람이 비켜서야 지나간다'), (P(0, 0, 13.5), 440, '건널목이 없다', '차로 넷을 한 번에 건너야 한다')], '줄 세 개를 위에서 아래로 읽는다. 다음 장에서 같은 자리를 다시 본다.')
page('구시장 앞 거리, 바꾼 뒤', 1, [(P(1.6, 2.6, 27), 190, '버스는 가운데로만 간다', '선 차를 만날 일이 없다'), (P(8.2, .2, 14.5), 330, '걷는 길에 나무가 선다', '찻길을 좁힌 만큼 넓어졌다'), (P(2.4, 0, 9.2), 440, '건널목이 생긴다', '차로 넷 가운데 둘은 버스 길이다')], '앞 장과 줄의 높이가 같다. 위에서부터 하나씩 답이 된다.')
D.save('demo.pptx')
