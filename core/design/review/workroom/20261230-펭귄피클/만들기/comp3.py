import sys,os,subprocess;sys.path.insert(0,'/tmp/q/joy');os.chdir('/tmp/q/joy');import comp as C;os.chdir('/tmp/q/two')
from PIL import Image,ImageDraw
O='web/o/';NS=[('astra','펭귄'),('pickle','피클')];CH='/home/user/hangseokemail-spec.github.io/workroom/img/ch/'
def sh(d,cx,y,w): d.ellipse([cx-w,y-w*.17,cx+w,y+w*.17],fill=(226,217,202))
def spr(n,i,s,suf=''): return Image.open(f'{CH}{n}{suf}.webp').convert('RGBA').crop((i*160,0,i*160+160,160)).resize((s,s),Image.LANCZOS)
def board():
    LB=['지금 그림','3D 앞','옆으로 걷기','뒤에서 본 걷기','고민','졸림','반가움','하품','앉기','눕기'];cw=196;W=16+cw*10+16;B=Image.new('RGB',(W,1000),(244,236,224));d=ImageDraw.Draw(B)
    for r,(n,t) in enumerate(NS):
        y=16+r*318;d.rounded_rectangle([16,y,W-16,y+302],18,fill=C.BG)
        for k in range(10):
            cx=16+cw*k+cw//2;C.tx(d,cx-d.textlength(LB[k],C.F(22,1))/2,y+14,LB[k],C.F(22,1))
            if k==0: sh(d,cx,y+266,62);im=spr(n,6,226);B.paste(im,(cx-113,y+44),im)
            else:
                im=Image.open(f'{O}{n}{k-1}.png');z=im.resize((345,345),Image.LANCZOS)
                if k!=9: sh(d,cx,y+266,62)
                bb=z.getbbox();z=z.crop(bb);B.paste(z,(cx-z.width//2,y+(272 if k!=9 else 250)-z.height),z)
    y=652;d.rounded_rectangle([16,y,W-16,984],18,fill=C.BG);C.tx(d,36,y+14,'아이패드에서 보이는 크기',C.F(22,1))
    m=C.mapcrop(1152,1085,1480,260);md=ImageDraw.Draw(m,'RGBA');c0=740
    L=[spr('astra',6,62),spr('pickle',6,62)];G=[('/tmp/q/joy/v2/v/hello20.png'),(O+'astra-hello20.png'),(O+'pickle-hello20.png')]
    for i,im in enumerate(L+[Image.open(g).resize((96,96),Image.LANCZOS) for g in G]):
        z=im.crop(im.getbbox());cx=c0-230+i*78+(70 if i>1 else 0);md.ellipse([cx-17,146,cx+17,157],fill=(70,45,25,70));m.paste(z,(cx-z.width//2,154-z.height),z)
    B.paste(m,(36,y+56));TXT=['지금 그림: 펭귄, 피클','3D: 고양이, 펭귄, 피클'];[C.tx(d,1546,y+70+i*40,s,C.F(22)) for i,s in enumerate(['왼쪽 둘은 지금 그림','오른쪽 셋은 3D','(고양이, 펭귄, 피클)'])];B.save('두캐릭터.jpg',quality=91)
def vid():
    KS=['walk','think','sleepy','hello'];T=['옆으로 걷기','고민','졸림','반가움'];os.makedirs('vid',exist_ok=True);cw=330;W=16+4*(cw+12)+4
    for f in range(62):
        B=Image.new('RGB',(W,760),(244,236,224));d=ImageDraw.Draw(B)
        for r,(n,_) in enumerate(NS):
            for k in range(4):
                x=16+k*(cw+12);y=16+r*372;d.rounded_rectangle([x,y,x+cw,y+360],16,fill=C.BG);C.tx(d,x+16,y+12,T[k],C.F(22,1));im=Image.open(f'{O}{n}-{KS[k]}{f:02d}.png').resize((400,400),Image.LANCZOS);sh(d,x+cw/2,y+338,86);B.paste(im.crop((35,20,365,380)),(x,y+0),im.crop((35,20,365,380)))
        B.save(f'vid/{f:02d}.png')
    subprocess.run('ffmpeg -y -loglevel error -stream_loop 2 -framerate 24 -i vid/%02d.png -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart 두캐릭터-움직임.mp4',shell=True)
board();vid()
