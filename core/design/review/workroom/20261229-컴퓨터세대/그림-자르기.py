from PIL import Image,ImageDraw,ImageFilter,ImageEnhance
import numpy as np
from scipy import ndimage as N
im=Image.open('/tmp/q/bat/pc3.png').convert('RGBA');A=np.array(im);a=A[...,3]
print(im.size)
lab,n=N.label(a>40);sl=N.find_objects(lab);big=sorted([s for i,s in enumerate(sl) if (lab[s]==i+1).sum()>50000],key=lambda s:s[1].start)
print([(s[1].start,s[0].start,s[1].stop,s[0].stop) for s in big])
W,H=360,360;out='/tmp/q/bat/pcart/';import os;os.makedirs(out,exist_ok=True)
S=max(max(s[1].stop-s[1].start for s in big),max(s[0].stop-s[0].start for s in big))
sheet=Image.new('RGBA',(W*4,H*3))
for k,s in enumerate(big):
    y0,y1,x0,x1=s[0].start,s[0].stop,s[1].start,s[1].stop
    c=np.array(im.crop((x0,y0,x1,y1))).astype(float)
    r,g,b=c[...,0],c[...,1],c[...,2];m=(g>r+30)&(g>=b-2)&(g>140)&(c[...,3]>200)
    l2,n2=N.label(m);big1=1+np.argmax(N.sum(m,l2,range(1,n2+1)));m=N.binary_fill_holes(l2==big1);m=N.binary_dilation(m,iterations=2)
    ys,xs=np.where(m);bx=(xs.min(),ys.min(),xs.max()+1,ys.max()+1);print(k,bx,m.sum()/((bx[2]-bx[0])*(bx[3]-bx[1])))
    bw,bh=bx[2]-bx[0],bx[3]-bx[1]
    def scr(st):
        w,h=bw,bh;yy,xx=np.mgrid[0:h,0:w]/np.array([h,w]).reshape(2,1,1)
        def grad(p,q):return np.array(p)*(1-yy[...,None])+np.array(q)*yy[...,None]
        o={'on':grad([176,247,214],[92,214,160]),'off':grad([46,50,56],[24,26,30]),'lost':grad([238,92,82],[206,52,46]),'none':grad([226,224,219],[208,205,199])}[st].copy()
        if st=='off':
            o+= (((xx+yy*.55)>.62)&((xx+yy*.55)<.82))[...,None]*16
        p=Image.fromarray(o.clip(0,255).astype('uint8')).convert('RGBA');d=ImageDraw.Draw(p);u=h/10
        if st=='on':
            d.rounded_rectangle((w*.1,h*.16,w*.44,h*.84),u*.7,fill=(255,255,255,255))
            for i,q in enumerate((.9,.78,.86)):d.rounded_rectangle((w*.52,h*(.2+.24*i),w*q,h*(.32+.24*i)),u*.6,fill=(255,255,255,255))
        if st=='lost':
            d.rounded_rectangle((w*.5-u*.85,h*.14,w*.5+u*.85,h*.62),u*.8,fill='white');d.ellipse((w*.5-u,h*.70,w*.5+u,h*.70+2*u),fill='white')
        return np.array(p)[...,:3].astype(float)
    soft=N.gaussian_filter(m.astype(float),1)[...,None]
    for j,st in enumerate(('on','off','lost','none')):
        q=c.copy();full=q[...,:3].copy();full[bx[1]:bx[3],bx[0]:bx[2]]=scr(st);q[...,:3]=q[...,:3]*(1-soft)+full*soft
        if st=='none':
            gy=q[...,:3].mean(-1,keepdims=True);q[...,:3]=(gy*.35+150);q[...,3]*=.8
        p=Image.fromarray(q.clip(0,255).astype('uint8'),'RGBA')
        f=(W-8)/S;p=p.resize((round(p.width*f),round(p.height*f)),Image.LANCZOS)
        sheet.alpha_composite(p,(W*j+(W-p.width)//2,H*k+H-4-p.height))
sheet.save(out+'sheet.png');sheet.resize((W*2,H*3//2)).save(out+'half.png')
sheet.resize((960,720),Image.LANCZOS).save('/tmp/q/bat/pcart/pcs.webp',quality=88)
print(os.path.getsize(out+'pcs.webp'))
bg=Image.new('RGBA',sheet.size,(150,125,95,255));bg.alpha_composite(sheet);bg.convert('RGB').resize((1080,810)).save(out+'see.png')
