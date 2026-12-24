# 그린 물건을 바탕색에서 떼어 내고 색 그림자를 붙여 icons/tile/g-<id>.webp로 만든다
import os,re
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'glass.py')).read(); BG=eval('dict('+re.search(r"BG=dict\((.*?)\)\n",src).group(1)+')'); ids=re.search(r"ids='(.*?)'",src).group(1).split()
from PIL import Image,ImageFilter,ImageChops
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../icons/tile/')
import sys
for i in (sys.argv[1:] or ids):
    a=Image.open(f'/tmp/glass/{i}.png').convert('RGB'); m=Image.open(f'/tmp/glass/{i}_m.png').split()[3]; S=a.width; P=int(S*.12); W=S+2*P
    bg=tuple(int(BG[i][k:k+2],16) for k in(1,3,5)); A=Image.new('RGB',(W,W),bg); A.paste(a,(P,P)); M=Image.new('L',(W,W)); M.paste(m,(P,P))
    x0,y0,x1,y1=M.getbbox(); hgt=y1-y0; fl=int(hgt*.2); at=(int(S*.03),y1-int(fl*.62)); sq=M.crop((0,y0,W,y1)).resize((W,fl)); col=A.crop((0,y0,W,y1)).resize((W,fl))
    sh=Image.new('L',(W,W)); sh.paste(sq,at); sc=Image.new('RGB',(W,W),bg); sc.paste(ImageChops.multiply(col,col),at,sq); b=S*.028
    sh=sh.filter(ImageFilter.GaussianBlur(b)).point(lambda v:int(v*.5)); sc=sc.filter(ImageFilter.GaussianBlur(b))
    rgb=sc.copy(); rgb.paste(A,(0,0),M); al=ImageChops.screen(M,sh); im=rgb.copy(); im.putalpha(al)
    bx=al.point(lambda v:255 if v>3 else 0).getbbox(); im=im.crop((min(bx[0],x0-2),y0-2,max(bx[2],x1+2),min(W,bx[3]))); k=(1500 if i=='bioinfo' else 1200 if i=='bioinfo_v' else 420)/max(im.size); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); im.save(OUT+'g-'+i+'.webp',quality=88,method=6); print(i,im.size)
