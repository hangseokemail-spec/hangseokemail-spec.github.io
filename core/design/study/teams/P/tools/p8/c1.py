from lib import *
W,H=1366,1024;w=92
S=[]
def pane(x0,y0,x1,y1,bg,fg,g):
    S.append(P(box(x0,y0,x1,y1),bg));S.append(P(g.intersection(box(x0,y0,x1,y1)),fg))
def siot(x0,y0,x1,y1,arch,w=w,r=88):
    m=(x0+x1)/2
    legs=st([(x0+w/2,y1),(x0+w/2,arch+w/2),(x1-w/2,arch+w/2),(x1-w/2,y1)],w,r)
    return unary_union([legs,box(m-w/2,y0,m+w/2,arch+w)])
red='#ff3d2e';nav='#1d1760';pk='#ff2f92';gr='#00856f';bl='#1f6bff';ye='#ffe100';og='#ff7a00';gy='#a9b4b0';br='#7a4a1e';wh='#fff7e6';sky='#8fd3ff'
X=700;Y=520   # 가운데 이음매 (반듯한 반이 아니게)
# 새 = ㅅ | ㅐ
a=430
pane(0,0,a,Y,gr,pk,siot(36,0,a-28,Y,150))
pane(a,0,X,Y,og,nav,unary_union([box(a+22,0,a+22+w,Y),box(X-w-22,0,X-22,Y),box(a+30,214,X-30,214+w)]))
# 벽 = ㅂ | ㅕ / ㄱ
b1=X+330;b2=318
ub=box(X+34,0,b1-34,b2).difference(unary_union([box(X+34+w,-9,b1-34-w,62),box(X+34+w,144,b1-34-w,b2-82)]))
ub=ub.intersection(rr(X+34,-200,b1-34,b2,64))
pane(X,0,b1,b2,bl,wh,ub)
pane(b1,0,W,b2,ye,red,unary_union([box(W-w-58,0,W-58,b2),box(b1,44,W-70,44+w-12),box(b1,186,W-70,186+w-12)]))
pane(X,b2,W,Y+30,nav,sky,st([(X+44,b2+30+w/2),(W-58-w/2,b2+30+w/2),(W-58-w/2,Y+30)],w,86))
# 시 = ㅅ | ㅣ
c=520
pane(0,Y,c,H,red,bl,siot(30,Y,c-24,H,Y+138,w=104,r=150))
S.append(P(Point((30+c-24)/2,H).buffer(96),ye))
pane(c,Y,X,H,ye,'#0b0b12',box(c+52,Y,c+52+w,H))
# 장 = ㅈ | ㅏ / ㅇ
e=Y+30;f=X+398;q=e+262
zj=unary_union([box(X,e+26,f-20,e+26+w-10),siot(X+34,e+40,f-54,q,e+134,w=84,r=70)])
pane(X,e,f,q,pk,wh,zj)
pane(f,e,W,q,gr,ye,unary_union([box(f+46,e,f+46+w,q),box(f+60,e+92,W,e+92+w)]))
pane(X,q,W,H,og,nav,rr(X+58,q+24,W-58,H-24,81).difference(rr(X+58+80,q+80,W-58-80,H-80,24)))
S.append(P(rr(X+58+80,q+80,W-58-80,H-80,24),pk))
# 다리 사이에 끼운 작은 글씨: 네 시 반 (같은 테이프, 굵기 24)
t=26
def small(cx,y):
    o=[];s=132;x0=cx-s/2
    # 네: ㄴ + ㅔ
    o+=[st([(x0+t/2,y),(x0+t/2,y+s-14-t/2),(x0+62,y+s-14-t/2)],t,14),box(x0+44,y+44,x0+80,y+44+t-4),box(x0+68,y,x0+68+t-3,y+s),box(x0+s-t,y,x0+s,y+s)]
    y+=s+22
    o+=[siot(x0,y,x0+84,y+s,y+44,w=t,r=20),box(x0+s-t,y,x0+s,y+s)]
    y+=s+22
    # 반: ㅂ ㅏ / ㄴ
    k=84
    o+=[box(x0,y,x0+t,y+k),box(x0+58,y,x0+58+t,y+k),box(x0,y+26,x0+80,y+26+t-6),box(x0,y+k-t+2,x0+84,y+k),box(x0+96,y,x0+96+t-2,y+k+4),box(x0+100,y+32,x0+s+6,y+32+t-4),
        st([(x0+t/2,y+k+14),(x0+t/2,y+s+10-t/2),(x0+s+4,y+s+10-t/2)],t,14)]
    return unary_union(o)
lx0=30+104;lx1=c-24-104;ly=Y+138+104
g=small(0,0);b=g.bounds;gw=b[2]-b[0];gh=b[3]-b[1]
S.append(P(box(lx0,ly+150,lx1,H),'#0b0b12')) if 0 else None
m1=siot(36,0,a-28,Y,150);# 새의 다리 사이
ix0,ix1,iy0=36+w,a-28-w,150+w
sc=(Y-iy0-26)/gh
g2=affinity.scale(affinity.translate(g,-b[0],-b[1]),sc,sc,origin=(0,0))
ww=gw*sc;cx=(ix0+ix1)/2
S.append(P(box(cx-ww/2-16,iy0,cx+ww/2+16,Y),ye));S.append(P(affinity.translate(g2,cx-ww/2,iy0+13),'#0b0b12'))
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="새벽시장 네 시 반">'+''.join(S)+'</svg>'
open('c1.html','w').write(f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>새벽시장 네 시 반</title><style>html,body{{margin:0;background:#1d1760}}svg{{display:block;width:100vw;height:100vh}}</style>{svg}</html>')
