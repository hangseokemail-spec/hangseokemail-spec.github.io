import sys,base64,io
from PIL import Image
q=int(sys.argv[1])
def b(i,q,**k):
    f=io.BytesIO();i.save(f,'WEBP',quality=q,method=6,**k);print(len(f.getvalue()));return 'data:image/webp;base64,'+base64.b64encode(f.getvalue()).decode()
import numpy as np
def fade(im): # 깊이 내려갈수록 물빛에 잠긴다
    a=np.asarray(im).astype(float);y=np.clip((np.arange(a.shape[0])/a.shape[0]*1024-560)/430,0,1)[:,None,None]*.42
    a[...,:3]=a[...,:3]*(1-y)+np.array([16,74,76])*y;return Image.fromarray(a.astype('uint8'))
t=open('/tmp/mk/t2.html').read().replace('@BG@',b(Image.open('/tmp/mk/tbg.png').convert('RGB'),84))
for f,a,p in(('f1.png','@FI@','@FP@'),('k1.png','@KF@','@KP@')):
    im=Image.open('/tmp/mk/'+f).convert('RGBA');z=im.size[0]/1366;im=fade(im) if f=='f1.png' else im;x0,y0,x1,y1=im.getchannel('A').getbbox();x0-=x0%2;y0-=y0%2
    im=im.crop((x0,y0,x1,y1));t=t.replace(a,b(im,q,alpha_quality=92)).replace(p,f'left:{x0/z:g}px;top:{y0/z:g}px;width:{(x1-x0)/z:g}px')
open('/tmp/mk/t.html','w').write(t);print('html',len(t))
