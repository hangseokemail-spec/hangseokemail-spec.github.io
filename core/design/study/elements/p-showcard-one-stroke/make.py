import sys,os,random;H=os.path.dirname(os.path.abspath(__file__));T=H+'/../../teams/P/tools';sys.path.insert(0,T)
from letter import *
# 납작붓 한 획: 각 18도로 쥔 붓이라 세로는 굵고 가로는 가늘다. 획 끝은 붓 폭 그대로 잘린다
def fb(p,w=40,ang=22,th=.42,sig=9):
    s=spline([(x,y,1) for x,y in p],30);L=np.r_[0,np.cumsum(np.hypot(*np.diff(s[:,:2],axis=0).T))];k=np.r_[True,np.diff(L)>1e-6];s,L=s[k],L[k]
    t=np.linspace(0,L[-1],max(6,int(L[-1]/5)));q=[(np.interp(v,L,s[:,0]),np.interp(v,L,s[:,1])) for v in t]
    return nib(q,ang,w,w*th).buffer(w*.07).buffer(-w*.03)
def ring(x,y,a,b,w):
    P=[(x+a*math.cos(t),y+b*math.sin(t)) for t in np.linspace(-1.9,-1.9-2*math.pi-.12,40)];return fb(P,w)
random.seed(7);W=66
# 방 어 회
bang=[fb([(118,250),(112,330),(118,418)],W),fb([(262,232),(258,320),(262,410)],W),fb([(128,330),(254,318)],W),fb([(120,412),(262,398)],W),
      fb([(362,186),(360,330),(352,470)],W),fb([(372,312),(420,301)],W),ring(250,556,112,70,W-6)]
eo=[ring(578,372,80,96,W),fb([(664,360),(742,344)],W),fb([(770,196),(774,380),(764,640)],W)]
hoe=[fb([(978,176),(1052,184)],W-6),fb([(876,266),(1000,252),(1128,240)],W),ring(1002,372,82,64,W-4),fb([(1004,448),(1002,516)],W),fb([(850,536),(1000,526),(1146,498)],W),fb([(1206,168),(1212,400),(1202,606)],W)]
G1=U(bang+eo+hoe)
def hand(t,S,w=12.5,ang=22,th=.5,adv=119,H=106):
    """딸린 줄도 같은 붓으로: 자동 뼈대에 손떨림을 조금 넣고 납작붓을 입힌다"""
    x=0;o=[];j=lambda:random.uniform(-2.2,2.2)
    for c in t:
        if c==' ':x+=40;continue
        r=random.uniform(-2,2);g=[]
        for k,s in syl(c,w,H,58 if split(c)[1] not in 'ㅗㅛㅜㅠㅡ' else 62):
            if s[0]=='o':g.append(ring(s[1],s[2],s[3]*.94,s[4]*1.02,w))
            else:
                g+=[fb([(p[0]+j(),p[1]+j()+(3 if abs(p[1]-q[1])<1 else 0)),(q[0]+j(),q[1]+j()-(3 if abs(p[1]-q[1])<1 else 0))],w,ang,th,2) for p,q in zip(s,s[1:])]
        o.append(A.translate(A.rotate(U(g),r),x,j()));x+=adv
    return A.scale(U(o),S,S,origin=(0,0)),x*S
svg='''<defs><filter id="air" x="-.2" y="-.2" width="1.4" height="1.4"><feGaussianBlur stdDeviation="46"/></filter><filter id="air2" x="-.2" y="-.2" width="1.4" height="1.4"><feGaussianBlur stdDeviation="16"/></filter>
<filter id="dry" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".2 .005" numOctaves="2" seed="5"/><feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 5 -3.25"/><feComposite in2="SourceGraphic" operator="in"/></filter></defs>
<rect width="1366" height="1024" fill="#fdfdf8"/>
<g filter="url(#air)"><rect x="-60" y="-60" width="1486" height="120" fill="#13a6e0"/><rect x="-60" y="964" width="1486" height="120" fill="#13a6e0"/><rect x="-60" y="0" width="110" height="1024" fill="#35c0ea"/><rect x="1316" y="0" width="110" height="1024" fill="#35c0ea"/><ellipse cx="1040" cy="800" rx="330" ry="250" fill="#ffe23a"/><ellipse cx="420" cy="430" rx="330" ry="200" fill="#ffd9e6"/></g>'''
def A_(g,k,x,y,r=0,sk=0):return A.translate(A.rotate(A.skew(A.scale(g,k,k,origin=(0,0)),sk,0,origin=(0,0)),r,origin=(0,0)),x,y)
blue,red,blk='#1230b8','#d9121f','#111216'
t,w=hand('새벽 배로 들어온',.58);svg+=path(A_(t,1,92,64,-2),blk,.12)
main=A_(G1,.98,46,16,-3,-6);svg+=path(main,blue,.2)+path(main,'#fff',.3,filter='url(#dry)',opacity='.38')
# 밑줄 한 번: 마른 붓
u=fb([(104,690),(420,672),(700,664)],30,22,.4,20);svg+=path(u,blue,.2)
# 값: 가장 굵은 붓으로 숫자 하나, 단위는 쌓아서 옆에
def fat(p,w,h):return nib(spline(p,16),0,w,h).buffer(9).buffer(-5)
three=U([fat([(800,700),(850,664),(930,668),(944,738),(880,784)],86,40),fat([(870,786),(958,806),(972,890),(890,940),(806,930),(768,890)],96,42)])
three=A.translate(three,30,14)
man,_=hand('만',1.5,16,22,.6);won,_=hand('원',1.6,14.5,22,.5)
P=U([three,A.translate(man,1080,632),A.translate(won,1070,830)])
P=A.scale(A.rotate(P,-3),.89,.89,origin=(1010,1000));svg+=path(A.translate(P,0,-2),red,.2)
for i,(l,x) in enumerate((('두 사람 한 접시',96),('매운탕은 그냥',118))):
    t,w=hand(l,.7 if i==0 else .54);svg+=path(A_(t,1,x,752+i*112,-2),blk,.12)
open(H+'/demo.html','w').write(page(svg,title='방어회',bg='#fdfdf8'))
