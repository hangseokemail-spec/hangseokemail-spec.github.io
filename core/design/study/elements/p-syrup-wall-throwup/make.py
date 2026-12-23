import sys,os,random;H=os.path.dirname(os.path.abspath(__file__));T=H+'/../../teams/P/tools';sys.path.insert(0,T)
from letter import *
random.seed(11)
K=104
# 놀자: 뼈대만 휘갈겨 긋고, 굵힌 뒤, 사이를 메워 시럽처럼 붙인다
no=[silk([(250,150,K-6),(236,240,K),(300,300,K-8),(450,286,K-26),(520,246,50)],18),
    silk([(376,318,K-30),(368,400,K-20)],10),
    silk([(112,474,54),(220,428,K-16),(400,442,K-8),(580,414,K-26),(664,370,46)],20),
    silk([(196,622,54),(280,580,K-24),(430,566,K-20),(568,560,K-16),(588,640,K-22),(540,706,K-28),(400,716,K-30),(268,726,K-22),(236,800,K-14),(300,868,K-14),(460,878,K-16),(620,846,K-28),(700,790,44)],12)]
ja=[silk([(690,250,56),(800,232,K-8),(960,214,K-14),(1046,190,50)],16),
    silk([(884,262,K-10),(846,400,K),(770,500,K-14),(716,546,54)],20),
    silk([(850,392,K-20),(930,470,K),(1010,540,K-6),(1060,560,50)],16),
    silk([(1150,120,K-14),(1160,280,K+6),(1148,480,K+8),(1160,680,K),(1130,800,K-12),(1050,868,40)],20),
    silk([(1170,392,K-16),(1250,366,K-14),(1296,306,48)],14)]
def syrup(P,r=14):
    g=U(P);return g.buffer(r).buffer(-2*r+4).buffer(r-4)
A1,A2=syrup(no),syrup(ja)
A2=A.translate(A2,30,10)
F=lambda g:A.affine_transform(g,[.95,0,0,.95,4,22])
A1,A2=F(A1),F(A2)
cut=A1.buffer(9)
both=A1.union(A2)
sh=sweep(both.buffer(15),22,26)
svg='''<defs>
<linearGradient id="f1" gradientUnits="userSpaceOnUse" x1="0" y1="150" x2="0" y2="900"><stop offset="0" stop-color="#fff7d6"/><stop offset=".38" stop-color="#ffd23f"/><stop offset=".72" stop-color="#ff7a2f"/><stop offset="1" stop-color="#ef3f5c"/></linearGradient>
<pattern id="rib" width="1366" height="46" patternUnits="userSpaceOnUse"><rect width="1366" height="46" fill="#8fb4b0"/><rect width="1366" height="5" fill="#c4dbd6"/><rect y="5" width="1366" height="16" fill="#a5c5c0"/><rect y="33" width="1366" height="8" fill="#769b98"/><rect y="41" width="1366" height="5" fill="#4b6a6a"/></pattern>
<linearGradient id="lit" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#10292c" stop-opacity=".5"/></linearGradient>
<filter id="fog" x="-.2" y="-.2" width="1.4" height="1.4"><feGaussianBlur stdDeviation="26" result="b"/><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="3"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -3 2.35"/><feComposite in="b" operator="in"/></filter>
<filter id="grit" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".5" numOctaves="3" seed="6"/><feColorMatrix values="0 0 0 0 .1 0 0 0 0 .16 0 0 0 0 .17 0 0 0 1.2 -.62"/></filter>
<filter id="soft" x="-.05" width="1.1" y="-.05" height="1.1"><feGaussianBlur stdDeviation="1.1"/></filter>
<clipPath id="c"><path d="%s"/></clipPath></defs>
<rect width="1366" height="1024" fill="url(#rib)"/><rect width="1366" height="1024" fill="url(#lit)"/>'''%d(both.buffer(-7),.3)
# 뒤에 뿌린 안개
svg+=path(both.buffer(44),'#f7f0ff',1,filter='url(#fog)',opacity='.85')
# 흘러내린 물감
dr=[]
for x,y,l,w in((262,900,60,11),(470,900,44,9),(930,600,96,10),(1130,870,80,12),(150,480,66,9)):
    dr.append(silk([(x,y-30,w+4),(x,y+l*.5,w),(x+1,y+l,w+3)],8))
ink='#2a1050'
svg+=path(sh.buffer(1),ink,.25,filter='url(#soft)')
def fill(g,mask=None):
    return path(g,'url(#f1)',.2)
svg+=fill(A2.difference(cut))+path(A1.buffer(9),ink,.2)+fill(A1)
# 아래쪽 어두운 살, 위쪽 빛줄
def hi(g):
    r=g.buffer(-13);e=r.difference(A.translate(r,7,9)).buffer(-1.6).buffer(1.6);return U([p for p in polys(e) if p.area>170])
low=both.difference(A.translate(both,-12,-15))
svg+=path(low.difference(cut.difference(A1)).buffer(-.6),'#c4234f',.25,opacity='.55')
svg+=path(hi(A1).union(hi(A2).difference(cut.buffer(4))),'#fffdf2',.2)
# 물방울 무늬 몇 개
dots=[(300,880,14),(336,890,7),(1150,700,16),(1146,744,9),(1158,650,8),(560,560,11),(530,566,6),(905,240,9),(930,236,5)]
dots=[((x+(44 if x>690 else 0))*.95+4,y*.95+22,r) for x,y,r in dots]
svg+=''.join(f'<circle cx="{x:.1f}" cy="{y}" r="{r}" fill="#fffdf2"/>' for x,y,r in dots)
# 바깥 흰 겹선
o=sh.buffer(13).difference(sh.buffer(6.5));svg+=path(o.intersection(Polygon([(0,0),(1366,0),(1366,1024),(0,1024)])),'#fbf7ff',.3,filter='url(#soft)')
svg+=path(U(dr).difference(sh.buffer(-2)),ink,.2,filter='url(#soft)')
svg+='<rect width="1366" height="1024" filter="url(#grit)" opacity=".4"/>'
open(H+'/demo.html','w').write(page(svg,title='놀자',bg='#8fb4b0'))
