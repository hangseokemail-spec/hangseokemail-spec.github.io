# 캐릭터 cfg가 함께 쓰는 셈과 입 모양
import numpy as np
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def joints(hip,body,head,ear,arm,fore,hand,leg,foot,gl,tail):
    s=lambda p,k:[p[0],p[1]*k,p[2]];J=dict(hip=(None,hip),body=('hip',body),head=('body',head))
    for k,l in((-1,'L'),(1,'R')): J['ear'+l]=('head',s(ear,k))
    for k,l in((-1,'L'),(1,'R')): J['arm'+l]=('body',s(arm,k));J['fore'+l]=('arm'+l,s(fore,k));J['hand'+l]=('fore'+l,s(hand,k))
    for k,l in((-1,'L'),(1,'R')): J['leg'+l]=('hip',s(leg,k));J['foot'+l]=('leg'+l,s(foot,k))
    J['glasses']=('head',gl);p='hip'
    for i in range(4): J[f'tail{i}']=(p,[tail[0]-.02*i,tail[1],tail[2]]);p=f'tail{i}'
    return J
def none(X,Y,Z): return np.zeros((len(X),4))
def simple(w,BK,RD,TG,lw=12,h0=30,nose=None):   # 한 줄 웃음, 크게, 하품, 뾰로통. nose: 코 밑에서 입까지 줄의 길이
    def st(line,d,p,q,y):
        if nose: line(d,[(p,q-nose),(p,q-nose/2),(p,q+y)],lw*.95,BK)
    def mouths(line,el,a):
        K=4
        def lip(d,p,q):
            if nose: st(line,d,p,q,-4);[line(d,[(p+k*w,q-10),(p+k*w*.52,q+h0),(p,q-6)],lw,BK) for k in(-1,1)]
            else: line(d,[(p-w,q-h0*.4),(p,q+h0),(p+w,q-h0*.4)],lw,BK)
        def shape(P,d,p,y,h,ww,q):
            d.polygon([(x*K,z*K) for x,z in P],fill=RD);el(d,p,y+h*.74,ww*.5,h*.22,TG)
            for x,z in P: el(d,x,z,lw*.36,lw*.36,BK)
            st(line,d,p,q,-4)
        def big(d,p,q):
            t=np.linspace(0,1,90);y=q-10;ww,h=w*.82,w*.98;shape([(p-ww+2*ww*u,y+5*np.sin(np.pi*u)) for u in t]+[(p+ww*np.cos(np.pi*u),y+h*np.sin(np.pi*u)) for u in t],d,p,y,h,ww,q)
        def yawn(d,p,q): t=np.linspace(0,2*np.pi,150);a_,b_=w*.5,w*.62;o=b_*.75;shape([(p+a_*np.cos(u),q+o+b_*np.sin(u)) for u in t],d,p,q+o-b_,2*b_,a_*.95,q)
        def sad(d,p,q): st(line,d,p,q,0);line(d,[(p-w*.62,q+16),(p,q-22),(p+w*.62,q+16)],lw,BK)
        return [lip,big,yawn,sad]
    return mouths
def polish(v,z0,z1,x1,k=5):   # 뒤통수의 눈 자국처럼 잔 굴곡을 다항식 면으로 폄 (z0~z1 높이, x1보다 뒤)
    X,Y,Z=v.T;s=(X<x1+.02)&(Z>z0)&(Z<z1);u=lambda Y,Z:np.stack([(Y/.25)**i*((Z-(z0+z1)/2)/.2)**j for i in range(k+1) for j in range(k+1-i)],1)
    c=np.linalg.lstsq(u(Y[s],Z[s]),X[s],rcond=None)[0];r=u(Y[s],Z[s])@c;w=ss(x1,x1-.06,X[s])*ss(z0,z0+.04,Z[s])*ss(z1,z1-.04,Z[s]);v[s,0]=X[s]+w*(r-X[s]);return v
def chop(v,z0,z1,r,out=.0):   # 엉덩이에서 막대처럼 잘못 뻗은 것을 둘레 등선까지 누름
    X,Y,Z=v.T.copy();zs=np.linspace(z0,z1,14);R=(np.abs(Y)>r)&(np.abs(Y)<r*1.35);e=[]
    for z in zs: s=R&(np.abs(Z-z)<.012);e.append(np.percentile(X[s],3))
    e=np.poly1d(np.polyfit(zs,e,3));w=(np.abs(Y)<r*1.15)&(Z>z0)&(Z<z1);b=e(Z)-(.012+out)*np.sqrt((1-(Y/(r*1.15))**2).clip(0));v[w,0]=np.maximum(X,b)[w];return v
def dent(v,y0,z0,r,k=4):   # 앞면의 밝은 빛을 움푹한 자리로 잘못 읽은 곳을 둘레 면까지 메움 (가운데 y0, z0, 반지름 r)
    X,Y,Z=v.T;q=np.hypot(Y-y0,Z-z0)/r;s=(X>.1)&(q<1.35);u=lambda Y,Z:np.stack([((Y-y0)/r)**i*((Z-z0)/r)**j for i in range(k+1) for j in range(k+1-i)],1);A=u(Y[s],Z[s]);x=X[s];g=q[s]>.95
    for _ in range(12): c=np.linalg.lstsq(A[g],x[g],rcond=None)[0];e=x-A@c;g=(q[s]>.95)&(e>-1.5*np.abs(e[g]).mean()-.002)
    w=ss(1.05,.85,q[s])*(e<.004);v[s,0]=x+w*(A@c-x);return v
