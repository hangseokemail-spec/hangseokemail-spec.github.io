import os,sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools'))
from title_lib import *
rng=np.random.default_rng(11)
def bez(pts,n=60):
    P=np.array(pts,float);out=[]
    # 캣멀롬
    P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]])
    for i in range(1,len(P)-2):
        for t in np.linspace(0,1,n,endpoint=False):
            a,b,c,d=P[i-1:i+3];out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    out.append(P[-2]);out=np.array(out)
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(out,axis=0).T))];q=np.linspace(0,s[-1],max(12,int(s[-1]/14)))
    return np.c_[np.interp(q,s,out[:,0]),np.interp(q,s,out[:,1])],s[-1]
L={'a':[], 'b':[], 'c':[]}
def enc(p):
    q=[(int(round(x)),int(round(y))) for x,y in p]
    if len(q)<3:return ''
    o=f'M{q[0][0]} {q[0][1]}';px,py=q[0]
    for i in range(1,len(q)-1):
        c=q[i];e=(q[i+1] if i==len(q)-2 else ((q[i][0]+q[i+1][0])//2,(q[i][1]+q[i+1][1])//2))
        o+=f'q{c[0]-px} {c[1]-py} {e[0]-px} {e[1]-py}';px,py=e
    return o.replace(' -','-')
def hair(pts,w,nc,per,fall=0,fallp=0,prof=None,floor=None,late=.35):
    C,Ln=bez(pts);T=np.gradient(C,axis=0);T/=np.hypot(*T.T)[:,None];m=len(C);s=np.linspace(0,1,m)
    W=w*(np.interp(s,*prof) if prof else np.ones(m))
    for c in range(nc):
        uc=np.clip(rng.normal(0,.5),-1,1);a=int(rng.beta(1,6)*m*.5);b=max(a+5,m-int(rng.beta(1,5)*m*late))
        ph=rng.uniform(0,6.3);am=rng.uniform(.02,.13)
        N=np.c_[-T[:,1],T[:,0]];off=(uc+am*np.sin(ph+5*s))*W
        P=list((C+N*off[:,None])[a:b]);bk=min(38,rng.exponential(17));P=[P[0]-T[a]*bk+rng.normal(0,3,2)]+P;D=[w*.42*min(1,.12+.22*v) for v in range(len(P))]
        d=T[min(b-1,m-1)].copy();x,y=P[-1];falls=rng.random()<fallp
        L_=(fall*rng.uniform(.12,1) if falls else rng.uniform(8,60));k=rng.uniform(.14,.34) if falls else .05
        wv=rng.uniform(0,6.3);sw=rng.uniform(.03,.16);dr=rng.normal(0,.03);st=17;ns=max(2,int(L_/st));side=None
        for j in range(ns):
            g=np.array([sw*math.sin(wv+j*.21)+dr,1.]) if falls else d+rng.normal(0,.05,2)
            if floor and y>floor:
                side=side or (1 if uc+rng.normal(0,.6)>0 else -1);g=np.array([side*1.,.10*math.sin(wv+j*.4)]);k=.5
            d=d*(1-k)+g*k;d/=np.hypot(*d);x+=d[0]*st;y+=d[1]*st;P.append(np.array([x,y]))
            t=(j+1)/ns;D.append(w*.42*(1-t)**.8*(1+.5*t))
        P=np.array(P);D=np.array(D);TT=np.gradient(P,axis=0);TT/=np.maximum(np.hypot(*TT.T),1e-6)[:,None];NN=np.c_[-TT[:,1],TT[:,0]]
        for i in range(per):
            du=rng.normal(0,.55);i0=int(rng.beta(1,5)*len(P)*.5);i1=len(P)-int(rng.beta(1,4)*len(P)*.4)
            q=P+NN*(D*(du+.10*np.sin(rng.uniform(0,6.3)+np.arange(len(P))*rng.uniform(.12,.4))))[:,None]
            q=q[i0:max(i0+3,i1)][::3]
            key='a' if rng.random()<.72 else('b' if rng.random()<.86 else 'c')
            L[key].append(enc(q))
        # 엉킨 잔털
        if rng.random()<.5:
            i0=rng.integers(0,len(P)-2);x,y=P[i0];th=math.atan2(*TT[i0][::-1])+rng.normal(0,.45);q=[(x,y)]
            for j in range(rng.integers(4,11)):
                th+=rng.normal(0,.13);th+=.06*math.sin(math.pi/2-th);x+=22*math.cos(th);y+=22*math.sin(th);q.append((x,y))
            L['d'].append(enc(q))
L['d']=[]
P1=([0,.15,.5,1],[.35,1,.8,.4])
H=([0,.06,.5,.92,1],[.4,1.05,.7,1.1,.6])
hair([(418,84),(402,190),(346,290),(234,384)],26,17,17,190,.5,prof=P1)
hair([(406,176),(462,262),(516,316),(576,340)],25,15,16,70,.4,prof=P1)
hair([(162,470),(306,452),(486,458),(622,446)],23,30,17,170,.22,prof=H,late=.75)
hair([(412,450),(419,520),(411,590),(416,640)],33,46,14,560,1,prof=([0,.3,1],[.7,1.05,.95]),floor=962,late=.7)
hair([(872,58),(898,84),(920,122)],18,12,15,prof=P1)
hair([(772,206),(880,190),(1036,190)],18,20,16,40,.2,prof=H,late=.6)
hair([(912,196),(890,276),(836,338),(752,392)],24,16,16,60,.4,prof=P1)
hair([(906,246),(968,310),(1024,350),(1096,376)],22,14,16,60,.4,prof=P1)
hair([(912,424),(918,520),(914,640)],27,24,15,prof=P1)
hair([(690,668),(830,650),(1000,656),(1180,640)],30,52,17,150,.3,prof=H,floor=966,late=.6)
svg='<svg class="art" viewBox="0 0 1366 1024"><defs><radialGradient id="g" cx=".52" cy=".34" r=".85"><stop offset="0" stop-color="#dfe5d3"/><stop offset=".5" stop-color="#b9c4b1"/><stop offset="1" stop-color="#6f8078"/></radialGradient><linearGradient id="w" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#31423d" stop-opacity="0"/><stop offset="1" stop-color="#22312d" stop-opacity=".72"/></linearGradient><filter id="b"><feGaussianBlur stdDeviation="9"/></filter></defs><rect width="1366" height="1024" fill="url(#g)"/><rect y="800" width="1366" height="224" fill="url(#w)"/>'
al=''.join(L['a'][::4])
svg+=f'<path d="{al}" fill="none" stroke="#2d3b35" stroke-width="5" opacity=".10" filter="url(#b)" transform="translate(16 12)"/>'
for k,c,w in(('d','#14201b',.8),('a','#070d0b',1.25),('b','#15211d',1),('c','#54695f',.7)):
    svg+=f'<path d="{"".join(L[k])}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
svg+='</svg>'
t1='저수지에 물을 뺀 지 사흘, 풀이 아직 자란다';t2='11월 6일 전국 극장';t3='열두 살 아래는 보호자와 함께도 볼 수 없습니다'
css='''.t{position:absolute;font-family:"Gowun Batang";color:#16211d}
.t1{right:74px;top:92px;font-size:31px;line-height:1.6;letter-spacing:.02em;writing-mode:vertical-rl;height:380px}
.t2{right:74px;bottom:54px;font-size:32px;color:#eef2e6}.t3{right:74px;bottom:62px;font-size:16px;color:#dfe6d8}'''
body=svg+f'<p class="t t1">저수지에 물을 뺀 지 사흘,<br>풀이 아직 자란다</p><p class="t t2">{t2}</p>'
write('p-hair-strand-title',css,body,[face('Gowun Batang',400,t1+t2)])
p=S+'/elements/p-hair-strand-title/demo.html';h=open(p).read().replace('<title>견본','<title>수초');open(p,'w').write(h)
