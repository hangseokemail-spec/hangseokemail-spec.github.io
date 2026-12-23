import json,math,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
C=json.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'proportions.json')))
def draw(c,S,body=None,color=False,sym=True):
    b=body or c; W=int(6*S*1.0); H=int(6*S); im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im); cx=W/2; g=H-0.4*S
    P=c['palette']; K='#000'
    col=(lambda k:P[k]) if color else (lambda k:K)
    X=lambda x:cx+x*S; Y=lambda y:g-y*S
    def ell(x,y,w,h,k): d.ellipse([X(x-w/2),Y(y+h/2),X(x+w/2),Y(y-h/2)],fill=col(k))
    def poly(ps,k): d.polygon([(X(x),Y(y)) for x,y in ps],fill=col(k))
    def line(ps,w,k):
        d.line([(X(x),Y(y)) for x,y in ps],fill=col(k),width=max(1,int(w*S)),joint='curve')
        for x,y in ps: ell(x,y,w,w,k)
    def rr(x0,y0,x1,y1,r,k): d.rounded_rectangle([X(x0),Y(y1),X(x1),Y(y0)],r*S,fill=col(k))
    i=c['id'] ; B=b['id']; t=b['torso'];h=b['headH'];hw=b['headW'];sh=b['shoulder'];hp=b['hip'];top=1+t+h
    lw={'nari':.2,'bawoo':.42,'seokyeok':.12,'mongto':.6,'kettle':.14,'songhwa':.2}[B]; aw={'nari':.17,'bawoo':.42,'seokyeok':.1,'mongto':.4,'kettle':.14,'songhwa':.22}[B]
    # 상징(뒤)
    if sym:
        if i=='nari': line([(-sh/2-.32,1+t+.42),(sh/2+.42,.62)],.24,'accent')
        if i=='mongto':
            q=1 if b is c else .52
            pts=[(1.2+0.0,.5),(2.0,.9),(2.05,1.7)]; pts=[(x,y) for x,y in pts]
            arc=[(1.95+.62*math.cos(a),2.75+.62*math.sin(a)) for a in np.linspace(-1.5,3.5,24)]
            line([(x*q,y*q) for x,y in pts+arc],.7*q,'sub')
    for s in(-1,1):
        x=s*max(hp/2-lw/2,lw/2+.02); line([(x*.9,1),(x*1.05,.12)],lw,'dark' if B!='kettle' else 'dark')
        fw=b['foot']; rr(x*1.05-fw*(.35 if s>0 else .65),0,x*1.05+fw*(.65 if s>0 else .35),.16 if B not in('mongto','kettle') else .24,.08,'dark')
    ang={'nari':.42,'bawoo':.2,'seokyeok':.13,'mongto':.6,'kettle':.45,'songhwa':.42}[B]
    for s in(-1,1):
        a=b['arm']; x0=s*(sh/2-aw*.3); y0=1+t-aw*.5-.05; x1=x0+s*a*math.sin(ang); y1=y0-a*math.cos(ang)
        line([(x0,y0),(x1,y1)],aw,'sub'); ell(x1,y1,b['hand'],b['hand'],'skin')
        if i=='kettle' and s>0 and sym:
            poly([(x1+dx*1.3,y1+dy*1.4) for dx,dy in [(-.2,.15),(.32,.15),(.46,-.1),(.4,-.55),(.18,-.42),(.14,-.12),(.0,-.12),(-.05,-.42),(-.3,-.55),(-.36,-.1)]],'sub')
    if B=='songhwa': poly([(-sh/2,1+t),(sh/2,1+t),(.625,.12),(-.625,.12)],'main')
    elif B=='seokyeok': poly([(-sh/2,1+t),(sh/2,1+t),(hp/2,1),(.34,.42),(.06,.95),(-.3,.3),(-hp/2,1)],'main')
    elif B=='mongto': ell(0,1.35,hp*1.05,1.75,'main')
    else:
        r={'nari':.12,'bawoo':.3,'kettle':.1}[B]; poly([(-sh/2,1+t-r),(-sh/2+r,1+t),(sh/2-r,1+t),(sh/2,1+t-r),(hp/2+.04,.95),(-hp/2-.04,.95)],'main')
        if B=='nari': poly([(-.27,1.5),(.27,1.5),(.42,.82),(-.42,.82)],'main')
    by=1+t; 
    if B=='bawoo': by-=.15
    if B=='kettle':
        d.pieslice([X(-hw/2),Y(by+h),X(hw/2),Y(by-h*.2)],180,360,fill=col('main')); rr(-hw/2,by,hw/2,by+h*.5,.08,'main'); ell(0,by+h+.02,.24,.2,'sub')
    else: ell(0,by+h/2,hw,h,'skin' if B not in('mongto',) else 'main')
    if B=='nari': 
        ell(0,by+h*.66,hw*1.06,h*.78,'dark'); ell(0,by+h*.4,hw*.8,h*.66,'skin')
    if B=='seokyeok': poly([(-hw*.55,by+h*.6),(-.02,by+h*1.12),(hw*.6,by+h*.75),(hw*.3,by+h*.62)],'dark')
    if B=='mongto':
        poly([(.55,by+h*.86),(1.0,by+h*1.25),(1.3,by+h*.7)],'sub'); poly([(-.55,by+h*.9),(-1.3,by+h*1.02),(-1.35,by+h*.66)],'sub')
    if sym:
        if i=='bawoo': 
            sx=-b['shoulder']/2+.2; ell(sx,1+b['torso']+.12,.75,.42,'sub'); ell(sx,1+b['torso']+.27,.24,.26,'accent')
        if i=='seokyeok': poly([(.02,1+b['torso']-.05),(b['shoulder']/2+.02,1+b['torso']),(b['shoulder']/2+.06,1+b['torso']+b['headH']+.12)],'accent')
        if i=='songhwa':
            y=1+b['torso']+b['headH']*.72; w=.775 if b is c else max(.775,b['headW']*.75); poly([(w,y),(0,y+.42),(-w*.62,y+.17),(-w*.5,y+.02),(-w*.72,y)],'sub')
    return im
def mask(im,N=64):
    a=np.array(im.convert('L'))<250; ys,xs=np.where(a); a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]
    h,w=a.shape; s=N/h; m=Image.fromarray((a*255).astype('uint8')).resize((max(1,round(w*s)),N),Image.LANCZOS); W=2*N; o=np.zeros((N,W)); x=(W-m.width)//2; o[:,x:x+m.width]=np.array(m)[:, :W]/255; return o>.5
def iou(a,b): return (a&b).sum()/(a|b).sum()
if __name__=='__main__':
    S=90; sil=[draw(c,S) for c in C]; M=[mask(s) for s in sil]
    nari=C[0]; ctrl=[mask(draw(c,S,body=nari)) for c in C]
    f=lambda M:[iou(M[i],M[j]) for i in range(6) for j in range(i)]
    pr=[(round(iou(M[i],M[j]),2),C[i]['id'],C[j]['id']) for i in range(6) for j in range(i)]
    print('몸이 다름 평균/최대',round(np.mean(f(M)),2),max(pr)); print(sorted(pr)[-4:]); g=f(ctrl); print('24px 평균/최대',round(np.mean(f([mask(s,24) for s in sil])),2),round(max(f([mask(s,24) for s in sil])),2)); print('몸 같고 상징만 평균/최대',round(np.mean(g),2),round(max(g),2))
    for m,c in zip(M,C): xs=np.where(m.any(0))[0]; print(c['id'],c['heads'],'폭/키',round((np.ptp(xs)+1)/64,2),'채움',round(m.sum()/(64*(np.ptp(xs)+1)),2))
    def Lab(h):
        r=[int(h[i:i+2],16)/255 for i in(1,3,5)]; r=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in r]; y=.2126*r[0]+.7152*r[1]+.0722*r[2]; return round(116*y**(1/3)-16)
    for c in C: print(c['id'],{k:Lab(v) for k,v in c['palette'].items()})
    # 그림: 같은 눈높이 줄 세우기 + 색 + 검정 + 대조 + 작은 크기
    base=120
    def crop(im): 
        a=np.array(im.convert('L'))<250; ys,xs=np.where(a); return im.crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
    out=Image.new('RGB',(1500,900),'white')
    rows=[(lambda c:draw(c,S,color=True),190,240,True),(lambda c:draw(c,S),190,480,True),(lambda c:draw(c,S,body=nari),150,680,False),(lambda c:draw(c,S),48,760,False),(lambda c:draw(c,S),24,810,False)]
    for fn,h,y,sc in rows:
        x=20
        for c in C:
            im=crop(fn(c)); hh=int(h*c['scale']/1.3) if sc else h
            im=im.resize((max(1,int(im.width*hh/im.height)),hh),Image.LANCZOS); out.paste(im,(x,y-hh)); x+=max(240 if h>60 else 90,im.width+20)
    out.save('/tmp/lineup.png')
