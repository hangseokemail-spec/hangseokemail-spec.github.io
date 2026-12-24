import sys,os,subprocess;H=os.path.dirname(os.path.abspath(__file__));T=H+'/../../teams/P/tools';sys.path.insert(0,T)
from letter import *
ANG,W=40,13.2
def vert(x,a,b,f=5):return [(x-f,a+f*.9),(x,a+f*1.7),(x,b-f*1.7),(x+f,b-f*.9)]
def hori(a,b,y,f=5):
    f=min(f,(b-a)*.25);return [(a-1,y+2.5),(a+f,y-1.5),(b-f,y+1.5),(b+1,y-2.5)]
def stroke(s,g,touch=0):
    n=lambda p:nib(p,ANG,W)
    if s[0]=='o':
        _,x,y,a,b=s;l,r,t,u=x-a,x+a,y-b,y+b;k=min(b*.55,13)
        return U([n([(x,t),(l,t+k),(l,u-k),(x,u)]),n([(x,t),(r,t+k),(r,u-k),(x,u)])])
    o=[]
    if len(s)==2 and abs(s[0][1]-s[1][1])<1 and touch:s=[(s[0][0]+(5 if touch&1 else 0),s[0][1]),(s[1][0]-(5 if touch&2 else 0),s[1][1])]
    for i,(p,q) in enumerate(zip(s,s[1:])):
        if abs(p[0]-q[0])<1:o.append(n(vert(p[0],min(p[1],q[1])-(3 if i==0 else 1),max(p[1],q[1])+(2 if g!='v' else 4))))
        elif abs(p[1]-q[1])<1:o.append(n(hori(min(p[0],q[0]),max(p[0],q[0]),p[1])))
        elif q[0]<p[0]:o.append(n([(p[0]-3,p[1]-3),(p[0]+1,p[1]+3),(p[0]-1,p[1]+(q[1]-p[1])*.45),(q[0],q[1]-3),(q[0]+5,q[1])]))
        else:o.append(n([p,(q[0]-6,q[1]-6),(q[0]+3,q[1]-1)]))
    return U(o)
def tie(g,s):
    '''회: ㅎ을 아래로 늘이고 ㅗ를 끌어올려 한 덩어리로 묶는다'''
    if g=='c':return ('o',s[1],s[2]*1.055,s[3]*1.04,s[4]*1.30) if s[0]=='o' else [(x,y*1.05) for x,y in s]
    return s if s[0][0]==s[1][0]>60 else [(x,y-(7 if s[0][0]==s[1][0] and i==0 else 1.5)) for i,(x,y) in enumerate(s)]
def word(t,sx,sy,adv,w=11):
    G=[]
    for i,c in enumerate(t):
        sk=[];Q=syl(c,w,128,74);V=[(s[0][0],min(s[0][1],s[1][1]),max(s[0][1],s[1][1])) for g,s in Q if s[0]!='o' and len(s)==2 and s[0][0]==s[1][0]]
        if c=='회':Q=[(g,tie(g,s)) for g,s in Q]
        for g,s in Q:
            tc=sum(b for k,b in((0,1),(1,2)) if s[0]!='o' and any(abs(s[k][0]-x)<1 and a-1<=s[k][1]<=z+1 for x,a,z in V)) if len(s)==2 else 0
            f=lambda p:(p[0]*sx+i*adv,p[1]*sy)
            sk.append(stroke(('o',*f(s[1:3]),s[3]*sx,s[4]*sy) if s[0]=='o' else [f(p) for p in s],g,tc))
        G.append(U(sk).buffer(.9,join_style=2).buffer(-.9,join_style=2))
    return G
S=3.42
L=[]
for t,y in(('겨울밤',62),('합창회',540)):
    for i,g in enumerate(word(t,.9,1,103)):
        L.append((t[i],A.translate(A.scale(g,S,S,origin=(0,0)),78,y)))
ink='#14161c';red='#b3202c'
svg='<rect width="1366" height="1024" fill="#d3d8da"/>'
# 받침 미음은 예배당 창: 같은 펜으로 찍은 별 하나
def star(x,y,r):
    o=[nib([(x,y-r),(x,y+r)],40,10,1.6),nib([(x-r,y+1.5),(x+r,y-1.5)],40,10,1.6),nib([(x-r*.55,y-r*.55),(x+r*.55,y+r*.55)],40,5,1.6),nib([(x-r*.62,y+r*.55),(x+r*.62,y-r*.55)],40,1,2)]
    return U(o)
svg+=path(star(945,410,38),red,.1)
for c,g in L:svg+=path(g,red if c=='밤' else ink,.25)
fnt=subprocess.run([sys.executable,T+'/gf.py','Gowun Batang','700','십이월 스무여드레 저녁 일곱 시 돌담성당 지하 예배실 반주 없이 부르는 노래 열두 곡 입장은 무료 난로 있음'],capture_output=True,text=True).stdout
T_=['십이월 스무여드레','저녁 일곱 시','돌담성당 지하 예배실']
svg+=f'<g font-family="GB" font-weight="700" font-size="25" fill="{ink}">'+''.join(f'<text x="1150" y="{96+i*38}">{t}</text>' for i,t in enumerate(['십이월','스무여드레','저녁 일곱 시']))
svg+=f'<g fill="{red}">'+''.join(f'<text x="1150" y="{574+i*38}">{t}</text>' for i,t in enumerate(['돌담성당','지하 예배실']))+'</g>'
svg+=''.join(f'<text x="1150" y="{870+i*38}">{t}</text>' for i,t in enumerate(['반주 없이','부르는 노래','열두 곡']))+'</g>'
open(H+'/demo.html','w').write(page(svg,fnt.replace('Gowun Batang','GB'),title='겨울밤 합창회',bg='#d3d8da'))
