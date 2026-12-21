import numpy as np, numba as nb
from numba import njit,prange
F=np.float32
@njit(cache=True)
def roll_mean(x,n):
    o=np.full(len(x),np.nan); s=0.
    for i in range(len(x)):
        s+=x[i]
        if i>=n: s-=x[i-n]
        if i>=n-1:o[i]=s/n
    return o
@njit(cache=True)
def roll_ext(x,n,mx):
    o=np.full(len(x),np.nan); q=np.empty(len(x),np.int64); h=0;t=0
    for i in range(len(x)):
        while t>h and ((x[q[t-1]]<=x[i]) if mx else (x[q[t-1]]>=x[i])): t-=1
        q[t]=i;t+=1
        if q[h]<=i-n:h+=1
        if i>=n-1:o[i]=x[q[h]]
    return o
@njit(cache=True)
def wilder(x,n):
    o=np.full(len(x),np.nan)
    if len(x)<n: return o
    s=0.
    for i in range(n): s+=x[i]
    s/=n;o[n-1]=s
    for i in range(n,len(x)): s=(s*(n-1)+x[i])/n;o[i]=s
    return o
@njit(cache=True)
def ema(x,n):
    o=x.copy();a=2/(n+1)
    for i in range(1,len(x)):o[i]=a*x[i]+(1-a)*o[i-1]
    return o
@njit(cache=True)
def tr(h,l,c):
    o=h-l
    for i in range(1,len(c)): o[i]=max(h[i],c[i-1])-min(l[i],c[i-1])
    return o
@njit(cache=True)
def rsi(c,n):
    u=np.zeros(len(c));d=np.zeros(len(c))
    for i in range(1,len(c)):
        x=c[i]-c[i-1]
        if x>0:u[i]=x
        else:d[i]=-x
    a=wilder(u,n);b=wilder(d,n)
    return 100*a/(a+b+1e-12)
@njit(cache=True)
def lag(x,n):
    o=np.full(len(x),np.nan)
    o[n:]=x[:len(x)-n]
    return o
ENTRY=['any','gate','brk252','brk252_gate','pull_rsi2','pull_sma50','gate_near','golden','macd','rsi30','boll','brk20','brk252_vol','brk252_noext','pull_near','sma200x']
@njit(cache=True)
def entries(o,h,l,c,v):
    n=len(c);E=np.zeros((16,n),np.bool_)
    s200=roll_mean(c,200);s50=roll_mean(c,50);s20=roll_mean(c,20);s200l=lag(s200,20)
    hi=roll_ext(c,252,True);hi20=lag(roll_ext(c,20,True),1);hil=lag(hi,1)
    r2=rsi(c,2);r14=rsi(c,14);a=wilder(tr(h,l,c),14)
    mom=lag(c,21)/lag(c,252)-1;v50=roll_mean(v,50)
    m=ema(c,12)-ema(c,26);sg=ema(m,9);s=roll_mean(c*c,20)-s20*s20
    for i in range(253,n):
        g=c[i]>s200[i] and s200[i]>s200l[i] and mom[i]>0
        near=c[i]>=.85*hi[i];b=c[i]>=hil[i]
        E[0,i]=1;E[1,i]=g;E[2,i]=b;E[3,i]=b and g;E[4,i]=g and r2[i]<10
        E[5,i]=g and c[i]<=s50[i] and c[i-1]>s50[i-1]
        E[6,i]=g and near
        E[7,i]=s50[i]>s200[i] and s50[i-1]<=s200[i-1]
        E[8,i]=m[i]>sg[i] and m[i-1]<=sg[i-1]
        E[9,i]=r14[i]>30 and r14[i-1]<=30
        E[10,i]=c[i]<s20[i]-2*np.sqrt(max(s[i],0))
        E[11,i]=c[i]>=hi20[i]
        E[12,i]=b and g and v[i]>1.5*v50[i]
        E[13,i]=b and g and c[i]<s50[i]+4*a[i]
        E[14,i]=g and near and r2[i]<10
        E[15,i]=c[i]>s200[i] and c[i-1]<=s200[i-1]
    return E
EXIT=['tr3','tr5','tr10','sma200','sma50','t20','t60','t120','rsi_up','tr10|200','20low','pct25']
@njit(cache=True)
def exits(o,h,l,c,start,cost):
    """for signal at close i: enter o[i+1]; returns net return & days for each exit rule"""
    n=len(c);R=np.full((12,n),np.nan,F);D=np.zeros((12,n),np.int16)
    a=wilder(tr(h,l,c),42);s200=roll_mean(c,200);s50=roll_mean(c,50);r2=rsi(c,2);lo=lag(roll_ext(c,20,False),1)
    for i in range(max(start,253),n-1):
        e=o[i+1]
        for k in range(12):
            hh=max(e,c[i]);x=n-1;px=c[n-1]
            for j in range(i+1,n-1):
                if c[j]>hh:hh=c[j]
                if k==0:z=c[j]<hh-3*a[j]
                elif k==1:z=c[j]<hh-5*a[j]
                elif k==2:z=c[j]<hh-10*a[j]
                elif k==3:z=c[j]<s200[j]*.97
                elif k==4:z=c[j]<s50[j]*.98
                elif k==5:z=j-i>=20
                elif k==6:z=j-i>=60
                elif k==7:z=j-i>=120
                elif k==8:z=r2[j]>70 or j-i>=10
                elif k==9:z=c[j]<hh-10*a[j] or c[j]<s200[j]*.97
                elif k==10:z=c[j]<lo[j]
                else:z=c[j]<hh*.75
                if z:
                    x=j+1;px=o[j+1];break
            R[k,i]=px*(1-cost)/(e*(1+cost))-1;D[k,i]=x-i
    return R,D
