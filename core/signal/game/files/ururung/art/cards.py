# 오려 붙이는 풀과 잎 그림
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as nd
import glob
A='/tmp/v7/core/signal/game/files/ururung/app/assets/'
def bleed(im):
    a=np.asarray(im).astype('f4');m=a[...,3]>40;i=nd.distance_transform_edt(~m,return_distances=False,return_indices=True);a[...,:3]=a[i[0],i[1]][...,:3];return Image.fromarray(a.astype('uint8'))
im=Image.open('/tmp/claude-tool-results/2192f54a-251d-586f-aa53-1ae8fe579a47/mcp-claude-artifacts-blob-1798575089284-d55b94-b427911e.png').convert('RGBA');bleed(im).save(A+'n_leaf.webp',quality=86,alpha_quality=90,method=5,exact=True)
Image.open('/tmp/claude-tool-results/2192f54a-251d-586f-aa53-1ae8fe579a47/mcp-claude-artifacts-blob-1798575089284-lu53fw-8cb89675.png').convert('RGB').save(A+'t_bark.webp',quality=82,method=5)
Image.open('/tmp/claude-tool-results/2192f54a-251d-586f-aa53-1ae8fe579a47/mcp-claude-artifacts-blob-1798575089335-87qbbl-cf89db47.png').convert('RGB').resize((512,512)).save(A+'t_bark_n.webp',quality=84,method=5)
# 풀 그림판: 왼위 가는 풀, 오른위 넓은 풀과 들꽃, 왼아래 고사리, 오른아래 낙엽 더미
S=2048;W=Image.new('RGBA',(S,S),(0,0,0,0));r=np.random.default_rng(5);H=S//2
def lerp(a,b,t):return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def blade(d,x,y,L,w,ang,bend,c0,c1):
    p=[];px,py=x,y;n=14
    for i in range(n+1):
        t=i/n;a=ang+bend*t*t;p.append((px,py,w*(1-t)**.7*(.55+.9*min(1,t*3))));px+=np.sin(a)*L/n;py-=np.cos(a)*L/n
    for i in range(n):
        t=i/n;(x0,y0,w0),(x1,y1,w1)=p[i],p[i+1];c=lerp(c0,c1,t);d.polygon([(x0-w0,y0),(x0,y0),(x1,y1),(x1-w1,y1)],fill=c+(255,));d.polygon([(x0,y0),(x0+w0,y0),(x1+w1,y1),(x1,y1)],fill=lerp(c,(255,255,190),.17)+(255,))
def cell(ox,oy,f):
    c=Image.new('RGBA',(H,H),(0,0,0,0));f(ImageDraw.Draw(c),c);W.paste(c,(ox,oy))
G0=[(38,66,26),(50,84,30),(44,74,34)];G1=[(120,160,52),(150,182,66),(96,140,46),(186,190,84),(206,176,84)]
def thin(d,c):
    for i in range(64):
        k=i/64;x=H/2+r.normal(0,H*.13);L=H*r.uniform(.45,.93);lean=(x-H/2)/H*1.2+r.normal(0,.10);a=lerp(G0[r.integers(3)],(80,120,44),k*.6);blade(d,x,H-2,L,r.uniform(6,11),lean,r.normal(lean*1.4,.35),a,lerp(G1[r.integers(5)],a,.35*(1-k)))
def wide(d,c):
    for i in range(30):
        k=i/30;x=H/2+r.normal(0,H*.11);lean=(x-H/2)/H*2.2+r.normal(0,.16);a=lerp(G0[r.integers(3)],(74,118,44),k*.6);blade(d,x,H-2,H*r.uniform(.35,.72),r.uniform(16,27),lean,r.normal(lean*1.8,.4),a,G1[r.integers(3)])
    for i in range(9):
        x=H/2+r.normal(0,H*.2);y=H*r.uniform(.12,.5);d.line([(H/2+(x-H/2)*.5,H),(x,y)],fill=(86,122,50,255),width=6);R=r.uniform(20,30);col=[(255,246,226),(255,206,92),(236,150,196)][i%3]
        for q in range(6):
            a=q*1.047+i;d.ellipse([x+np.cos(a)*R*.8-R*.55,y+np.sin(a)*R*.8-R*.55,x+np.cos(a)*R*.8+R*.55,y+np.sin(a)*R*.8+R*.55],fill=lerp(col,(190,140,120),.12*(q%2))+(255,))
        d.ellipse([x-R*.42,y-R*.42,x+R*.42,y+R*.42],fill=(226,150,46,255))
def fern(d,c):
    for i in range(9):
        k=i/9;lean=(-1.15+2.3*((i*4)%9)/8);px,py=H/2,H-4;L=H*r.uniform(.72,.93);n=26;c0=lerp((36,74,34),(70,118,44),k);c1=lerp((92,146,56),(170,190,80),k)
        for j in range(n):
            t=j/n;a=lean*(.45+.75*t)
            q=(px+np.sin(a)*L/n,py-np.cos(a)*L/n);d.line([(px,py),q],fill=lerp(c0,(110,90,50),.4)+(255,),width=7);px,py=q
            if j>3:
                w=H*.17*np.sin(np.pi*(t**.75))+6
                for s in(-1,1):blade(d,px,py,w,8.5,a+s*1.15,-s*.35,c0,lerp(c0,c1,.4+t*.6))
def heap(d,c):
    from tex import leaf,AUT,BRN
    cv=np.zeros((H,H,4),'f4')
    for i in range(330):
        k=i/330;rad=H*.40*np.sqrt(r.random())*(1-.35*k);a=r.random()*6.283;x=int(H/2+np.cos(a)*rad);y=int(H/2+np.sin(a)*rad);s,h=leaf(r.uniform(130,190),BRN if r.random()<.55-.45*k else AUT,r);q=s.shape[0];x0,y0=x-q//2,y-q//2;ax,ay=max(0,-x0),max(0,-y0);bx,by=min(q,H-x0),min(q,H-y0);s=s[ay:by,ax:bx];z=cv[y0+ay:y0+by,x0+ax:x0+bx];al=s[...,3:4]
        sh=nd.shift(s[...,3],(9,7),order=0)*.45;z[...,:3]*=(1-sh*(1-s[...,3]))[...,None];z[...,:3]=z[...,:3]*(1-al)+s[...,:3]*(.66+.42*k)*al;z[...,3:]=np.maximum(z[...,3:],al)
    c.paste(Image.fromarray((np.clip(cv,0,1)*255).astype('uint8')))
cell(0,0,thin);cell(H,0,wide);cell(0,H,fern);cell(H,H,heap)
W=bleed(W.resize((1024,1024),Image.LANCZOS));W.save(A+'n_grass.webp',quality=86,alpha_quality=92,method=5,exact=True)
B=Image.new('RGB',W.size,(90,70,50));B.paste(W,mask=W.split()[3]);B.save('g.jpg')
