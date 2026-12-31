"""찍은 그림에서 색 특징 셋을 잰다. python3 색재기.py 폴더 → 폴더/색.json (규칙.md 2절)"""
import sys,glob,os,json,numpy as np
from PIL import Image
out={}
for f in sorted(glob.glob(sys.argv[1]+'/*.png')):
    a=np.asarray(Image.open(f).convert('RGB').resize((683,512),0)).reshape(-1,3).astype(int);M,m=a.max(1),a.min(1);d=M-m;L=(M+m)/510;S=np.where(d>0,d/255/np.maximum(1-abs(2*L-1),1e-6),0)
    r,g,b=a.T;D=np.maximum(d,1);h=np.where(M==r,((g-b)/D)%6,np.where(M==g,(b-r)/D+2,(r-g)/D+4))*60
    k,n=np.unique((a//4)@[4096,64,1],return_counts=True);t=k[n.argmax()];bg=np.array([t//4096,t//64%64,t%64])*4+2;bl=(bg.max()+bg.min())/510
    c=(S>=.25)&(L>.08)&(L<.95);pv=c&(h>=235)&(h<=290);v=(S>=.6)&(L>=.45)&(L<=.75);hues=sum(((h[v]//30)==i).sum()/len(a)>=.0015 for i in range(12))
    out[os.path.basename(f)[:-4]]=dict(bg=[int(x) for x in bg],purple=bool(pv.sum()>=.3*max(c.sum(),1) and pv.mean()>=.015),neon=bool(bl<.16 and hues>=2),cream=bool(bl>=.88 and 6<=bg[0]-bg[2]<=60))
json.dump(out,open(sys.argv[1]+'/색.json','w'),ensure_ascii=False,indent=0);print(len(out))
