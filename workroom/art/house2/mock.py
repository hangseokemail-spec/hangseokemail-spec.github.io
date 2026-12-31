import sys;from house import im,put,Image,R
import random
P=lambda x,y,z=0:(x*2,((432+.85*(y-432)-.527*z)-64.8)*2)
N=int(sys.argv[1]);lim=int(sys.argv[2]);wait=int(sys.argv[3]);out=sys.argv[4]
def ch(who,sheet,fr,x,y,flip=0,clip=None):
  i=Image.open(R+f'ch/{who}{sheet}.webp').convert('RGBA');k=i.height;s=i.crop((fr*k,0,fr*k+k,k)).resize((88,88),Image.LANCZOS)
  if flip:s=s.transpose(0)
  if clip:s=s.crop((0,0,88,clip))
  a,b=P(x,y);im.paste(s,(round(a-44),round(b-80)),s)
W=['claude_a','claude_b','astra','claude_a','claude_a','claude_b','astra','claude_a','claude_b','claude_a','astra','claude_b','claude_a','astra','claude_b','claude_a','claude_b','astra','claude_a','claude_a']
C=['green','clay','gray','mustard','blue'];SX=[167,207,247,287];D=[]
def seat(i,x,y,back,who):
  c=C[i%5]
  if back:
    D.append((y-3,lambda:put(im,f'chair-{c}-b',x-13,y-13)))
    if who:D.append((y-2,lambda:ch(who,'-i',i%4,x,y-1)))
    if who:D.append((y-1,lambda:backrest(c,x,y)))
  else:
    D.append((y-3,lambda:put(im,f'chair-{c}-f',x-13,y-13)))
    if who:D.append((y-2,lambda:ch(who,'-i',8+i%4,x,y+1)))
def backrest(c,x,y):   # 등받이만 다시 위에
  import json;m=json.load(open(f'/tmp/w/fur/out/chair-{c}-b.json'));o=Image.open(f'/tmp/w/fur/out/chair-{c}-b.obj.png').resize((m['w']//4,m['h']//4),Image.LANCZOS);X,Y=(x-13-16)*2,P(0,y-13)[1]-(16*.85+32*.527)*2;t=int((16*.85+32*.527+21.6*.85-31*.527)*2);o.paste((0,0,0,0),(0,0,o.width,t));im.paste(o,(round(X),round(Y)),o)
q=[(x,y,b) for y,b in((360,1),(300,0),(412,0),(472,1)) for x in SX];pcw=min(3,N//3);who=W[:N]
for j,x in enumerate((204,241,278)):seat([2,2,2][j],x,258,1,who.pop(0) if j<pcw else None)
for j,(x,y,b) in enumerate(q):seat(j,x,y,b,who.pop(0) if who else None)
D+= [(342,lambda:put(im,'long0',146,306)),(454,lambda:put(im,'long1',146,418))]
beds=[(816,'green'),(864,'cream'),(912,'pink'),(960,'blue')];LW=['claude_b','astra','gem','grok']
for j,(x,c) in enumerate(beds):D.append((400,lambda x=x,c=c:put(im,f'bed-{c}',x,398)))
for j in range(4):
  x=[870,908,946,984][j];D.append((505,lambda x=x,j=j:put(im,f'chair-{C[j]}-f',x-13,493)))
  if j<wait:D.append((506,lambda x=x,j=j:ch(['muse','pickle','dot','vooy'][j],'-i',8+j%3,x,508)))
D.append((190,lambda:put(im,'cab',139,180)))
for _,f in sorted(D,key=lambda t:t[0]):f()
for j in range(lim):bedch=ch(LW[j],'',0,beds[j][0]+21,427,0,45)
im.save(out)
im.crop((230,180,800,900)).resize((1140,1440)).save('/tmp/w/z1.png');im.crop((1560,560,2090,920)).resize((1590,1080)).save('/tmp/w/z2.png')
