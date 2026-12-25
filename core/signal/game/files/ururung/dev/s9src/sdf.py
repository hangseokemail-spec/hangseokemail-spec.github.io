import numpy as np, numba as nb
A=lambda *v:np.array(v,np.float32)
L=lambda v:np.sqrt((v*v).sum(-1))
def sph(p,c,r):return L(p-A(*c))-r
def ell(p,c,r,R=None):
    q=p-A(*c)
    if R is not None:q=q@R
    r=A(*r);k0=L(q/r);k1=L(q/(r*r));return k0*(k0-1)/np.maximum(k1,1e-6)
def cone(p,a,b,ra,rb):
    a=A(*a);b=A(*b);d=b-a;h=np.clip(((p-a)@d)/(d@d),0,1);return L(p-a-h[...,None]*d)-(ra+(rb-ra)*h)
def chain(p,pts,rs,k=.02):
    d=cone(p,pts[0],pts[1],rs[0],rs[1])
    for i in range(1,len(pts)-1):d=smin(d,cone(p,pts[i],pts[i+1],rs[i],rs[i+1]),k)
    return d
def smin(a,b,k):h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k):return -smin(-a,-b,k)
def box(p,c,h,r,R=None):
    q=p-A(*c)
    if R is not None:q=q@R
    q=np.abs(q)-A(*h)+r;return L(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
def tor(p,c,R,r,ry=None,M=None):
    q=p-A(*c)
    if M is not None:q=q@M
    a=np.sqrt(q[...,0]**2+q[...,2]**2)-R;return np.sqrt(a*a+(q[...,1]*(r/(ry or r)))**2)-r
def rot(ax,deg):
    t=np.radians(deg);c,s=np.cos(t),np.sin(t)
    return {'x':np.array([[1,0,0],[0,c,-s],[0,s,c]]),'y':np.array([[c,0,s],[0,1,0],[-s,0,c]]),'z':np.array([[c,-s,0],[s,c,0],[0,0,1]])}[ax].astype(np.float32)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
@nb.njit(fastmath=True,cache=True)
def _n(p,f,seed,o):
    out=np.zeros(p.shape[0],np.float32)
    for i in range(p.shape[0]):
        a=1.;s=0.;w=0.;x=p[i,0]*f;y=p[i,1]*f;z=p[i,2]*f
        for k in range(o):
            X=np.floor(x);Y=np.floor(y);Z=np.floor(z);u=x-X;v=y-Y;t=z-Z;u=u*u*(3-2*u);v=v*v*(3-2*v);t=t*t*(3-2*t);r=0.
            for q in range(8):
                e=q&1;g=(q>>1)&1;h=q>>2
                n=np.int64(X+e)*374761393+np.int64(Y+g)*668265263+np.int64(Z+h)*2147483647+seed*1274126177+k*977
                n=(n^(n>>13))*1274126177;n=n^(n>>16)
                r+=((n&0xffff)/65535.)*(u if e else 1-u)*(v if g else 1-v)*(t if h else 1-t)
            s+=a*r;w+=a;a*=.5;x*=2.03;y*=2.03;z*=2.03
        out[i]=s/w
    return out
def noise(p,f,seed=0,o=3):
    s=p.shape[:-1];return _n(np.ascontiguousarray(p.reshape(-1,3),np.float32),f,seed,o).reshape(s)
def grad(f,p,e=.0025):
    g=np.stack([f(p+A(*(e*np.eye(3)[i])))-f(p-A(*(e*np.eye(3)[i]))) for i in range(3)],-1);return g/np.maximum(L(g)[...,None],1e-9)
def mix(a,b,t):t=np.asarray(t)[...,None];return a*(1-t)+b*t
def hexc(h):return A(*[int(h[i:i+2],16)/255 for i in (1,3,5)])
