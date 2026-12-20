# 버드 프레임: 보도자료 버드 그림을 오려 그대로 쓰고(모양·색 그대로), 기울기·눌림·눈·소품만 바꿈
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, math
SRC=Image.open('core/b/results/20261221/workroom-bird/logo_cut.png').convert('RGBA')   # 393×303, 눈 (332,110)·(366,105)
EYES=[(331,108),(366,103)]
def no_eyes(src):
    im=src.copy(); a=np.asarray(im).astype(np.float32)
    # 눈 자리를 둘레 색으로 메움(가로 방향 보간)
    for ex,ey in EYES:
        for y in range(ey-30,ey+30):
            x0,x1=ex-16,ex+16
            c0=a[y,x0-3,:3]; c1=a[y,x1+3,:3]
            for x in range(x0,x1):
                t=(x-x0)/(x1-x0); a[y,x,:3]=c0*(1-t)+c1*t
    out=Image.fromarray(a.astype(np.uint8),'RGBA')
    blur=out.filter(ImageFilter.GaussianBlur(4)); m=Image.new('L',out.size,0); d=ImageDraw.Draw(m)
    for ex,ey in EYES: d.ellipse([ex-18,ey-32,ex+18,ey+32],fill=255)
    m=m.filter(ImageFilter.GaussianBlur(3)); out.paste(blur,(0,0),m); out.putalpha(src.getchannel('A'))
    return out
BLANK=no_eyes(SRC)
def eyes_draw(im,mode):
    d=ImageDraw.Draw(im)
    for ex,ey in EYES:
        if mode=='closed': d.arc([ex-14,ey-8,ex+14,ey+14],200,340,fill=(20,20,30,255),width=6)
        elif mode=='happy': d.arc([ex-14,ey-2,ex+14,ey+22],200,340,fill=(20,20,30,255),width=7)
        elif mode=='half':
            d.ellipse([ex-11,ey-4,ex+11,ey+22],fill=(20,20,30,255))
    return im
def body(eyes='open'):
    if eyes=='open': return SRC.copy()
    return eyes_draw(BLANK.copy(),eyes)
SZ=160
def frame(eyes='open', rot=0, sx=1.0, sy=1.0, dx=0, dy=0, flip=False, props=None, width=128, shadow=True, blush=False):
    b=body(eyes)
    if blush:
        d=ImageDraw.Draw(b); 
        o=Image.new('RGBA',b.size,(0,0,0,0)); ImageDraw.Draw(o).ellipse([340,140,384,160],fill=(255,140,190,110)); b=Image.alpha_composite(b,o.filter(ImageFilter.GaussianBlur(3)))
    k=width/b.width; w,h=int(b.width*k*sx),int(b.height*k*sy)
    b=b.resize((w,h),Image.LANCZOS)
    if flip: b=b.transpose(Image.FLIP_LEFT_RIGHT)
    if rot: b=b.rotate(rot,resample=Image.BICUBIC,expand=True)
    S=Image.new('RGBA',(SZ,SZ),(0,0,0,0))
    if shadow:
        sh=Image.new('RGBA',(SZ,SZ),(0,0,0,0)); ImageDraw.Draw(sh).ellipse([SZ/2-40,SZ-20,SZ/2+40,SZ-10],fill=(50,35,25,70)); S.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
    x=int(SZ/2-b.width/2+dx); y=int(SZ*0.47-b.height/2+dy)
    S.alpha_composite(b,(x,y))
    if props:
        for p in props: p(S)
    return S
# ---- 소품(작게, 부드러운 음영) ----
def soft(draw_fn, blur=0):
    def f(S):
        L=Image.new('RGBA',S.size,(0,0,0,0)); draw_fn(ImageDraw.Draw(L)); S.alpha_composite(L)
    return f
def laptop(open_t=1, key=0):
    def d(D):
        D.polygon([(64,104),(114,104),(122,120),(56,120)],fill=(196,200,208,255),outline=(150,155,165,255))
        D.polygon([(70,72),(110,72),(114,104),(66,104)],fill=(170,176,186,255),outline=(140,145,155,255))
        D.polygon([(73,75),(107,75),(110,101),(70,101)],fill=(120,200,240,255) if key%2 else (110,185,235,255))
        D.ellipse([86,84,92,90],fill=(255,255,255,200))
    return soft(d)
def clipboard(tilt=0):
    def d(D):
        D.rounded_rectangle([86+tilt,84,116+tilt,124],4,fill=(170,120,70,255))
        D.rectangle([90+tilt,90,112+tilt,121],fill=(250,248,240,255))
        D.rounded_rectangle([95+tilt,81,107+tilt,88],2,fill=(150,155,165,255))
        for yy in (96,102,108,114): D.line([93+tilt,yy,109+tilt,yy],fill=(150,150,170,255),width=2)
    return soft(d)
def book(page=0):
    def d(D):
        D.polygon([(70,98),(92,104),(92,124),(70,118)],fill=(245,240,228,255),outline=(160,140,120,255))
        D.polygon([(92,104),(114,98),(114,118),(92,124)],fill=(250,246,236,255),outline=(160,140,120,255))
        D.line([92,104,92,124],fill=(130,110,90,255),width=2)
        if page: D.polygon([(92,104),(104,94),(104,114),(92,124)],fill=(255,252,245,255),outline=(170,150,130,255))
        for i in range(3): D.line([74,104+i*5,88,108+i*5],fill=(170,170,190,255),width=1); D.line([96,108+i*5,110,104+i*5],fill=(170,170,190,255),width=1)
    return soft(d)
def mug(steam=0):
    def d(D):
        D.rounded_rectangle([98,100,116,122],4,fill=(240,110,90,255)); D.arc([110,104,124,116],-90,90,fill=(240,110,90,255),width=4)
        D.ellipse([99,99,115,104],fill=(120,70,45,255))
        for i in range(2): D.arc([100+i*6,82-steam*3,108+i*6,98-steam*3],180,360,fill=(255,255,255,150),width=2)
    return soft(d)
def brush(t=0):
    def d(D):
        D.line([104,124-t*3,124,92-t*3],fill=(170,110,60,255),width=4); D.ellipse([120,86-t*3,130,96-t*3],fill=(200,80,140,255))
        D.rounded_rectangle([60,104,92,126],3,fill=(250,248,240,255),outline=(180,160,130,255)); D.ellipse([66,110,76,118],fill=(120,190,240,255)); D.ellipse([78,112,88,120],fill=(250,190,90,255))
    return soft(d)
def mic(t=0):
    def d(D):
        D.line([112,128,112,100],fill=(90,90,100,255),width=3); D.ellipse([105,86-t,119,102-t],fill=(70,70,80,255)); D.ellipse([108,89-t,116,97-t],fill=(130,130,140,255))
        for i in range(2+t): D.text((124+i*6,70-i*6),'♪',fill=(120,110,230,255))
    return soft(d)
def camera(t=0):
    def d(D):
        D.rounded_rectangle([96,96,126,118],4,fill=(60,62,70,255)); D.ellipse([104,99,120,115],fill=(30,30,40,255)); D.ellipse([108,103,116,111],fill=(90,140,220,255))
        if t: D.ellipse([122,92,128,98],fill=(255,80,80,255))
    return soft(d)
def note(n):
    def d(D):
        for i in range(n): D.text((116+i*10,52-i*8),'♪',fill=(120,110,230,255))
    return soft(d)
def zz():
    def d(D): D.text((112,44),'z',fill=(120,120,170,255)); D.text((122,34),'Z',fill=(120,120,170,255))
    return soft(d)
def spark():
    def d(D):
        for (x,y) in [(40,40),(124,46),(132,74)]: D.polygon([(x,y-6),(x+2,y-2),(x+6,y),(x+2,y+2),(x,y+6),(x-2,y+2),(x-6,y),(x-2,y-2)],fill=(255,215,90,255))
    return soft(d)
def box():
    def d(D):
        D.rectangle([84,96,120,124],fill=(205,160,105,255),outline=(160,120,75,255)); D.line([84,106,120,106],fill=(160,120,75,255),width=2)
    return soft(d)
def bubble():
    def d(D):
        D.ellipse([112,40,134,58],fill=(255,255,255,230)); D.text((119,42),'?',fill=(110,100,200,255))
    return soft(d)
def sheet(frames):
    out=Image.new('RGBA',(SZ*12,SZ),(0,0,0,0))
    for i,f in enumerate(frames): out.alpha_composite(f,(i*SZ,0))
    return out
def bob(i,n=4,a=4): return -a*math.sin(i/n*2*math.pi)
# 기본: 0~3 걷기 4~5 뛰기 6 서기 7 눈 감기 8~9 타자 10 잠 11 인사
base=[frame(dy=bob(i),rot=(i%2*2-1)*3) for i in range(4)]+[frame(dy=-6,rot=-8,sx=1.06,sy=.94),frame(dy=-2,rot=-4,sx=1.04,sy=.96)]+[frame(),frame(eyes='closed'),frame(eyes='half',props=[laptop(key=0)],dy=-6),frame(eyes='half',props=[laptop(key=1)],dy=-7),frame(eyes='closed',sy=.82,sx=1.06,dy=12,props=[zz()]),frame(eyes='happy',rot=6,props=[spark()],blush=True)]
# -b: 0~1 그리기 2~3 읽기 4~5 말하기 6~7 살피기 8~9 기쁨 10~11 생각
b=[frame(props=[brush(0)],dy=-4),frame(props=[brush(1)],dy=-5,rot=2),frame(eyes='half',props=[book(0)],dy=-6),frame(eyes='half',props=[book(1)],dy=-6),frame(rot=-3),frame(eyes='happy',rot=3),frame(eyes='half',rot=-6,dx=-2),frame(rot=6,dx=2),frame(eyes='happy',dy=-8,props=[spark()],blush=True),frame(eyes='happy',dy=-2,sx=1.05,sy=.95,blush=True),frame(rot=-8,props=[bubble()]),frame(eyes='closed',rot=-6,props=[bubble()])]
# -c: 0~1 노래 2~3 촬영 4 가르치기 5 채점 6~7 코코아 8 서류 9 나르기 10 기지개 11 춤
c=[frame(eyes='happy',props=[mic(0),note(1)]),frame(eyes='happy',rot=4,props=[mic(1),note(2)]),frame(props=[camera(0)],dy=-4),frame(props=[camera(1)],dy=-4),frame(rot=-6,props=[clipboard(4)]),frame(eyes='half',props=[clipboard(0)]),frame(eyes='closed',props=[mug(0)],dy=-3),frame(eyes='happy',props=[mug(1)],dy=-3),frame(props=[clipboard(0)],dy=-4),frame(props=[box()],dy=-6,rot=-3),frame(eyes='closed',sx=1.12,sy=.9,dy=4),frame(eyes='happy',rot=12,dy=-6,props=[note(2)])]
# -w: 0~7 옆으로 날기 8~11 빨리
w=[frame(dy=bob(i,8,4),rot=-3+math.sin(i/8*2*math.pi)*3) for i in range(8)]+[frame(dy=bob(i,4,5),rot=-9,sx=1.07,sy=.93) for i in range(4)]
import os, sys
od=sys.argv[1] if len(sys.argv)>1 else '/tmp/bird/gen/out'
os.makedirs(od,exist_ok=True)
for n,fr in [('bird',base),('bird-b',b),('bird-c',c),('bird-w',w)]:
    sheet(fr).save(f'{od}/{n}.webp',quality=92)
prev=Image.new('RGBA',(SZ*12,SZ*4),(239,232,220,255))
for i,fr in enumerate([base,b,c,w]): prev.alpha_composite(sheet(fr),(0,i*SZ))
prev.convert('RGB').save(f'{od}/preview.jpg',quality=88)
