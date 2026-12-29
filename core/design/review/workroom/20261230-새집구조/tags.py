from PIL import Image,ImageDraw,ImageFont
import json
SC=[(173+9,148,196,167),(233,151,251,167),(300/1,0,0,0)]
F='/tmp/q/h2/'
# 컴퓨터 화면(지도 칸): 1.jpg에서 잼. x=(230+px/2)/2, y=(180+py/2)/2
s=lambda a,b,c,d:((230+a/2)/2,(180+b/2)/2,(230+c/2)/2,(180+d/2)/2)
SC=[s(296,235,414,302),s(457,258,550,312),s(595,233,709,312)]
def foot(x,y):return x,(432+.85*(y-432))-64.8
def run(m,n,k,W):   # k: 화면 px/칸 (2배 그림)
  im=Image.open(F+f'{m}{n}.png').convert('RGB');T=json.load(open(F+f'{m}{n}.json'));g=im.resize((round(1152*k*2),round(im.height/2*k*2)),Image.LANCZOS);d=ImageDraw.Draw(g);R=[]
  for x,y,w in T:
    if w=='w':continue
    fx,fy=foot(x,y);b=fy-34;tw,th=W;R.append((x-tw/k/2,b-th/k,x+tw/k/2,b,fy))
  ov=lambda a,b:max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
  tt=sum(ov(a,b)>.3 for i,a in enumerate(R) for b in R[i+1:]);sc=[round(max(ov(r,q)/((q[2]-q[0])*(q[3]-q[1])) for r in R)*100) for q in SC]
  face=sum(max([ov(r,(T[j][0]-12,foot(*T[j][:2])[1]-34,T[j][0]+12,foot(*T[j][:2])[1]-12)) for j in range(len(R)) if j!=i]+[0])>.25*24*22 for i,r in enumerate(R))
  for r in R:d.rounded_rectangle([v*k*2 for v in r[:4]],8,fill=(255,253,248),outline=(224,162,58),width=2);cx=(r[0]+r[2])*k;cy=(r[1]+r[3])*k;d.ellipse([cx-7,cy-7,cx+7,cy+7],fill=(60,120,160))
  print(m,n,'k',k,'표시끼리',tt,'화면 가림%',sc,'얼굴 가림',face,'/',len(R));return g
for k,W,nm in((.3212,(17,16),'ph'),(.6545,(16,15),'pad')):
  G=[[run(m,n,k,W) for n in(2,6,99)] for m in('old','new')]
  c=(0,30,int(1152*k*2*(.34)),int(470*k*2)) if nm=='pad' else (0,0,740,472);w,h=c[2]-c[0],c[3]-c[1];o=Image.new('RGB',(w*3+20,h*2+10),'white')
  for r in(0,1):
    for j in(0,1,2):o.paste(G[r][j].crop(c),(j*(w+10),r*(h+10)))
  o.save(F+nm+'.png');print(o.size)
