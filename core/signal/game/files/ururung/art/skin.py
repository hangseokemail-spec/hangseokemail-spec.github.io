import sys,numpy as np
from PIL import Image,ImageFilter
from scipy import ndimage as nd
k,src,S=sys.argv[1],sys.argv[2],int(sys.argv[3]);A=np.asarray(Image.open(src).convert('RGB').resize((S,S),Image.LANCZOS)).astype('f4')/255
rd=lambda t:np.asarray(Image.fromarray(np.asarray(Image.open(f'{sys.argv[4]}_{t}.png')).astype('f4')/65535).resize((S,S),Image.BICUBIC))
ao=np.clip(rd('ao'),0,1);pt=rd('pt');st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
mx=A.max(2);mn=A.min(2);sat=(mx-mn)/np.maximum(mx,.01);r,g,b=A[...,0],A[...,1],A[...,2];lum=A@np.array([.3,.59,.11],'f4')
B=lambda m,s=2:nd.gaussian_filter(m.astype('f4'),s)
skinm=B((r>.72)&(sat>.22)&(sat<.55)&(r>b*1.25)&(g>.45)&(g<r));dark=B((lum<.13));y,x=np.mgrid[0:S,0:S].astype('f4');rng=np.random.default_rng(3)
def noise(f):return nd.zoom(rng.random((f,f)).astype('f4'),S/f,order=1)[:S,:S]
fine=noise(S//6);mid=noise(S//28);big=noise(14)
h=nd.gaussian_filter(lum,1.2)-nd.gaussian_filter(lum,7);h=np.clip(h*5,-1,1)*.5
if k in('gaon','woong','cho'):
    hair=dark if k!='woong' else B((lum<.17)&(sat>.45)&(r>b*1.5))
    if k=='gaon':
        med=np.stack([nd.median_filter(A[...,c],13) for c in range(3)],-1);H=st(.2,.7,B(lum<.2,5));cl=med*(np.minimum(1,.16/np.maximum(med@np.array([.3,.59,.11],'f4'),.01)))[...,None];wt=(H*(lum<.42)*(sat<.6))[...,None];A=A*(1-wt)+cl*wt
        A=A+dark[...,None]*np.array([.045,.055,.10],'f4')
    else:A=A+dark[...,None]*np.array([.05,.04,.045],'f4')
    lea=B((sat<.18)&(lum>.13)&(lum<.38)) if k!='woong' else B((r>.38)&(r<.62)&(g<.36)&(sat>.55))
    boot=B((sat<.12)&(lum>.38)&(lum<.68)) if k=='woong' else 0*lum
    cloth=np.clip(1-skinm-hair-lea-boot,0,1);wv=.5+.25*np.sin((x+y)*.62)+.25*np.sin((x-y)*.62)
    A*=(1+cloth*((wv-.5)*.09+(mid-.5)*.10)+lea*((mid-.5)*.30+(fine-.5)*.14)+boot*((mid-.5)*.22+(fine-.5)*.12))[...,None]
    h=h+cloth*(wv-.5)*.22+lea*(mid-.5)*.9+boot*(mid-.5)*.7
    gl=.10+hair*.62+lea*.42+boot*.30+skinm*.20
elif k=='mob':gl=.62+0*lum;h=h*.8;A=np.clip(A*1.06,0,1)
else:
    cr=B((b>r*1.05)&(b>.45)&(sat>.35));gl=.12+cr*.8;h=h*1.3+(fine-.5)*.25;A*=(1+(mid-.5)*.12)[...,None]
# 구운 그늘: 검정이 아니라 붉은 갈색 쪽으로 깊어진다
d=1-st(.12,.92,ao);d=d*(1-.45*skinm);A=A*(1-d[...,None]*np.array([.42,.56,.52],'f4'))
e=st(.525,.60,pt)*(1-skinm)*(1-.6*dark);A=A+(1-A)*(e*.22)[...,None]*np.array([1,.95,.85],'f4');A*=(.97+.06*big)[...,None]
Image.fromarray((np.clip(A,0,1)*255).astype('uint8')).save(f'sk_{k}.webp',quality=84,method=5)
h=nd.gaussian_filter(h,.8);n=np.dstack([-(np.roll(h,-1,1)-np.roll(h,1,1)),(np.roll(h,-1,0)-np.roll(h,1,0))])*1.1
N=np.dstack([np.clip(n*.5+.5,0,1),np.clip(gl*(.6+.4*ao),0,1)]);Image.fromarray((N*255).astype('uint8')).resize((S//2,S//2),Image.BOX).save(f'sk_{k}_n.webp',quality=86,method=5);print(k)
