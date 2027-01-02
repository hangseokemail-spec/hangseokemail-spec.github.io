# 땅의 금: fxtex.py가 만든 x_crack.webp를 흙빛 틈으로 다시 칠한다(디자인팀 본보기)
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter as G, shift
im=np.asarray(Image.open('/tmp/u3/app/assets/x_crack.webp').convert('RGBA')).astype(float)/255
L=im[...,:3].mean(-1);A=im[...,3]
core=A*np.clip((.42-L)/.34,0,1)            # 검은 틈
core=np.clip((G(core,1.6)-.38)/.34,0,1)     # 가늘게
deep=np.clip((G(core,4)-.45)/.45,0,1)       # 가운데로 갈수록 깊게
rng=np.random.default_rng(7);n=G(rng.random(A.shape),2.2);n=(n-n.min())/(n.max()-n.min())
lit=np.clip(shift(G(core,2.2),(5,3))-core,0,1)*(.45+.9*n)   # 빛 받는 아래쪽 턱
shd=np.clip(shift(G(core,3.5),(-5,-3))-core,0,1)            # 그늘진 위쪽 턱
rub=np.clip(G(core,13)*2.2,0,1)*np.clip((n-.55)*7,0,1)*(1-core) # 들뜬 흙
c0=np.array([.24,.145,.085]);c1=np.array([.075,.04,.03]);cl=np.array([.80,.62,.42]);cs=np.array([.17,.10,.06]);cr=np.array([.50,.36,.23])
out=np.zeros(im.shape);a=np.zeros(A.shape);rgb=np.zeros(im.shape[:2]+(3,))
def over(c,al):
    global rgb,a
    al=np.clip(al,0,1)[...,None] if np.ndim(c)==1 else al[...,None]
    na=al+a[...,None]*(1-al);rgb=np.where(na>0,(c*al+rgb*a[...,None]*(1-al))/np.maximum(na,1e-5),c);a=na[...,0]
over(cs,shd*.7);over(cr,rub*.75);over(cl,lit*.95);over(c0*(1-deep[...,None])+c1*deep[...,None],core)
Image.fromarray((np.dstack([rgb,a]).clip(0,1)*255).astype('uint8')).save('/tmp/u3/app/assets/x_crack.webp',quality=90)
