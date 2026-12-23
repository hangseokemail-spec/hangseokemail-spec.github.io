import sys,json
import numpy as np
from PIL import Image
from sheet import cut
def lab(c):
    c=np.asarray(c,float)/255; c=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92)
    M=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]); x=c@M.T/np.array([.9505,1,1.089])
    f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def colors(im,box=None,th=20):
    if box: w,h=im.size; im=im.crop((int(box[0]*w),int(box[1]*h),int(box[2]*w),int(box[3]*h)))
    a=np.array(im.convert("RGBA")); px=a[a[...,3]>200][:,:3]
    if len(px)>60000: px=px[np.random.RandomState(0).choice(len(px),60000,False)]
    q=(px//8); u,inv,n=np.unique(q,axis=0,return_inverse=True,return_counts=True); inv=inv.ravel()
    mean=np.stack([np.bincount(inv,px[:,i])/n for i in range(3)],1); L=lab(mean); left=np.ones(len(u),bool); out=[]
    # 가장 많은 색부터 가까운 색(Lab 거리)을 묶는다
    cnt=n.astype(float)
    while left.any() and len(out)<7:
        dens=np.array([cnt[left][(np.linalg.norm(L[left]-L[i],axis=1)<8)].sum() for i in np.where(left)[0][np.argsort(-cnt[left])[:60]]])
        i=np.where(left)[0][np.argsort(-cnt[left])[:60]][dens.argmax()]
        m=left&(np.linalg.norm(L-L[i],axis=1)<th); core=left&(np.linalg.norm(L-L[i],axis=1)<8)
        c=(mean[core]*cnt[core,None]).sum(0)/cnt[core].sum(); out.append(("#%02X%02X%02X"%tuple(int(round(v)) for v in c),round(100*cnt[m].sum()/cnt.sum()))); left&=~m
    return [o for o in out if o[1]>=2]
if __name__=="__main__":
    raw="pororo loopy crong jessie lilypad mabel george glordon will derpy".split()
    B={"chiikawa":(0,.12,1,.9),"hachiware":(0,.1,1,.9),"usagi":(0,.08,1,.9),"momonga":(0,.1,1,.9),"pororo":(.12,.05,.95,.8),"loopy":(.1,.15,.9,.8),"crong":(.15,.05,.85,.7),"jessie":(.1,.03,.88,.98),"lilypad":(.09,.12,.92,.93),"mabel":(.3,.28,.72,.98),"george":(.2,.22,.85,.9),"glordon":(.1,.1,.65,.9),"will":(.3,.2,.75,.98),"derpy":(.2,.28,.6,.85)}
    for k in sys.argv[1:]:
        im=Image.open(f"/tmp/char-toons/img/{k}.png").convert("RGBA") if k in raw else cut(k)
        print(k," ".join(f"{c} {p}%" for c,p in colors(im,B.get(k))))
