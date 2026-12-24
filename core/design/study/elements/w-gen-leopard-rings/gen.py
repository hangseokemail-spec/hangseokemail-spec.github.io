# 다시 만들기: python3 gen.py → 네 칸(점·고리·장미꽃·속색 덩이)을 세로로 쌓은 leo.webp
import numpy as np,io
from PIL import Image
from scipy.ndimage import zoom,gaussian_filter as G
def L(a):
    p=np.pad(a,1,mode='edge')
    return (4*(p[1:-1,2:]+p[1:-1,:-2]+p[2:,1:-1]+p[:-2,1:-1])+p[2:,2:]+p[2:,:-2]+p[:-2,2:]+p[:-2,:-2]-20*a)/6
def step(u,v,D,d,r2,T,dt,a=.899,b=-.91,r3=3.5):
    for i in range(int(round(T/dt))):
        w=r2*u*v+a*r3*u*v*v
        u,v=u+dt*(D*d*L(u)+a*u+v-w),v+dt*(d*L(v)-a*u+b*v+w)
    return u,v
np.random.seed(11);N=190;c=slice(20,170);u,v=np.random.rand(2,N,N);u0,v0=step(u,v,.45,6,2,350,.04)
B,vb=step(u0,v0,.45,6,7,5,.02)
u,v=step(u0,v0,.45,6,7,8.5,.02);u,v=step(u,v,.45,3.8,7,3.5,.02);r,_=step(u,v,.15,3.8,7,1.5,.02)
u,v=step(u0,v0,.45,6,7,10,.02);u,v=step(u,v,.45,3.8,7,10,.02);a,_=step(u,v,.15,3.8,7,2,.02)
def q(f,lo,hi,s=.8):
    f=G(np.clip(f,lo,hi),s)[c,c];return (np.clip((zoom(f,2,order=3)-lo)/(hi-lo),0,1)*255).astype('u1')
ims=[q(u0,-.5,1),q(r,-1.8,1.8),q(a,-1.8,1.8,.75),q(B,-1.2,1.2,1.4)]
Image.fromarray(np.vstack(ims)).save('leo.webp',quality=82)
