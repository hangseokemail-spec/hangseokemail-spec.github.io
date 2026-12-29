import comp as C,subprocess
from PIL import Image,ImageDraw
import os
N=62;KS=['walk','think','sleepy','hello'];T=['옆으로 걷기','고민','졸림','반가움'];os.makedirs('vid2',exist_ok=True)
for f in range(N):
    B=Image.new('RGB',(C.W,820),(244,236,224));d=ImageDraw.Draw(B)
    for k in range(4):
        x=C.GAP+k*(C.CW+C.GAP);d.rounded_rectangle([x,16,x+C.CW,560],18,fill=C.BG);C.tx(d,x+20,30,T[k],C.F(26,1));im=Image.open(f'v2/v/{KS[k]}{f:02d}.png')
        d.ellipse([x+C.CW/2-105,476,x+C.CW/2+105,512],fill=(226,217,202));B.paste(im,(x+C.CW//2-240,62),im)
        m=C.mapcrop(*C.SP,C.CW,228);s=im.resize((100,100),Image.LANCZOS);dx=round((31-f)*2.6) if k==0 else 0;ImageDraw.Draw(m,'RGBA').ellipse([C.CW/2+dx-17,143,C.CW/2+dx+17,154],fill=(70,45,25,70));m.paste(s,(C.CW//2-50+dx,61),s);B.paste(m,(x,576))
    B.save(f'vid2/{f:02d}.png')
subprocess.run('ffmpeg -y -loglevel error -stream_loop 2 -framerate 24 -i vid2/%02d.png -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart 고양이-움직임.mp4',shell=True)
