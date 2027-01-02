from PIL import Image,ImageDraw,ImageFont
import numpy as np,os,subprocess,glob
FD=glob.glob('/mnt/attach/project-files/ppt/kimbap-20261224/글꼴/')[0]
F=lambda s,b=0:ImageFont.truetype(FD+('Pretendard-Bold.otf' if b else 'Pretendard-Regular.otf'),s)
BG=(255,252,246);N=42
def alpha_bg(im):  # 지금 3D 녹화의 바탕은 같은 크림색이라 지도에 놓을 때만 뺌
    a=np.asarray(im.convert('RGB')).astype(float);d=np.abs(a-np.array(BG)).max(2);A=np.clip((d-6)/26,0,1);sh=(a.max(2)-a.min(2)<34)&(a.min(2)>120);A[sh]*=.0;return Image.fromarray(np.dstack([a,A*255]).astype(np.uint8),'RGBA')
sheet=Image.open('claude_a-b.webp').convert('RGBA')
def src(k,f):
    """그림, 땅 줄(y), 서 있는 키, 뜬 높이"""
    if k==0: im=sheet.crop(((8+(f//6)%2)*160,0,(9+(f//6)%2)*160,160));return im.resize((480,480),Image.LANCZOS),478,430,0
    if k==1: return Image.open(f'/tmp/q/now/f/{min(35,int(f/24*30)):02d}.png').convert('RGB'),428,300,0
    if k==2: return Image.open(f'w/f3/{f:02d}.png').convert('RGBA'),428,306,float(open(f"w/f3/{f:02d}.txt").read())*250
    return Image.open(f'f2/{f:02d}.png').convert('RGBA'),478,430,float(open(f'f2/{f:02d}.txt').read())*3
def put(B,k,f,cx,gy,H,shadow=True):
    im,g,h,up=src(k,f);s=H/h
    if k==1 and not shadow: im=alpha_bg(im)
    im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS);u=up*s
    if k!=1 or not shadow:
        q=min(.45,up*s/H) if k!=0 else 0;w=H*.36*(1-q);o=Image.new('RGBA',B.size,(0,0,0,0));ImageDraw.Draw(o).ellipse([cx-w,gy-w*.18,cx+w,gy+w*.18],fill=(90,60,35,int(62*(1-q))));
        from PIL import ImageFilter;box=(int(cx-w*1.4),int(gy-w*.5),int(cx+w*1.4),int(gy+w*.5));c=o.crop(box).filter(ImageFilter.GaussianBlur(H*.02));B.paste(c.convert('RGB'),box[:2],c.split()[3])
    x=round(cx-im.width/2);y=round(gy-g*s-(u if k==3 else 0));
    if k==1 and shadow: B.paste(im,(x,y))
    else: B.paste(im,(x,y),im)
T=['지금 그림','지금의 3D','가. 그림에서 뽑은 3D','나. 지금 그림을 움직임']
house=Image.open('/home/user/hangseokemail-spec.github.io/workroom/img/house1/whole.webp').convert('RGB');print(house.size)
def mapcrop(cx,cy,W,Hh,z=.6545): # 아이패드 2배 화면에서 보이는 그대로
    w,h=W/z,Hh/z;return house.crop((int(cx-w/2),int(cy-h/2),int(cx+w/2),int(cy+h/2))).resize((W,Hh),Image.LANCZOS)
CW,GAP=440,16;W=CW*4+GAP*5
def tx(d,x,y,s,f,c=(59,49,40)): d.text((x,y),s,font=f,fill=c)
SP=(1330,1140)
def video(f):
    B=Image.new('RGB',(W,820),(244,236,224));d=ImageDraw.Draw(B)
    for k in range(4):
        x=GAP+k*(CW+GAP);d.rounded_rectangle([x,16,x+CW,560],18,fill=BG);tx(d,x+20,30,T[k],F(26,1))
        c=B.crop((x+4,76,x+CW-4,540));put(c,k,f,CW/2-4,430,286);B.paste(c,(x+4,76))
        m=mapcrop(*SP,CW,228);put(m,k,f,CW/2,150,54,False);B.paste(m,(x,576))
    return B
def board():
    B=Image.new('RGB',(W,1290),(244,236,224));d=ImageDraw.Draw(B)
    P=[[0,6],[0,6,10,16,26],[0,5,10,14,22],[0,5,10,14,22]];P[0]=[0,6]
    S=[["두 장을 번갈아 보임(초당 4장)","뜬 높이와 내려앉는 무게가 없음","한 캐릭터의 동작 12칸 90KB"],
       ["뼈대로 움직여 무게가 있음","손발이 뭉툭하고 발바닥이 없음","몸 자료 755KB(동작은 코드)"],
       ["무게가 있고 앞뒤와 옆이 다 있음","발바닥, 안경, 배의 털이 그림대로","몸 자료 661KB(동작은 코드)"],
       ["무게가 있고 그림이 그대로임","옆이나 뒤로 돌지 못함","'기쁨' 하나에 105KB"]]
    for k in range(4):
        x=GAP+k*(CW+GAP);d.rounded_rectangle([x,16,x+CW,1274],18,fill=BG);tx(d,x+20,32,T[k],F(28,1))
        c=B.crop((x+4,84,x+CW-4,560));put(c,k,[0,10,14,14][k],CW/2-4,436,300);B.paste(c,(x+4,84))
        pp=P[k]
        for i,f in enumerate(pp):
            w=(CW-16)//len(pp) if len(pp)>2 else (CW-16)//5;x0=x+8+i*w
            c=Image.new('RGB',(150,190),BG);put(c,k,f,75,165,78);B.paste(c.crop((75-w//2,0,75+w//2,190)),(x0,580))
        m=mapcrop(*SP,CW-24,230);put(m,k,[0,10,14,14][k],(CW-24)/2,150,54,False);B.paste(m,(x+12,800));tx(d,x+20,1040,'아이패드에서 보이는 크기',F(20),(95,81,69))
        for i,s in enumerate(S[k]): tx(d,x+20,1090+i*52,s,F(23,i==2))
    return B
if __name__=='__main__':
    board().save('비교.jpg',quality=90);os.makedirs('vid',exist_ok=True)
    for f in range(N): video(f).save(f'vid/{f:02d}.png')
    subprocess.run('ffmpeg -y -loglevel error -stream_loop 3 -framerate 24 -i vid/%02d.png -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart 비교.mp4',shell=True);print(os.path.getsize('비교.mp4')//1024,'KB')
