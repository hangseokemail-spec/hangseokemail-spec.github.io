# 도면(house.json)과 그림(whole, season 여섯)을 한 번에 새 집으로. 가구는 fur.js로 구운 조각(/tmp/w/fur/out)
import json,sys
import numpy as np
from PIL import Image
import house
from house import im,put,R,O
H=R+'../house1/house.json';h=json.load(open('/tmp/w/house-old.json'))
C=['green','clay','gray','mustard','blue'];SX=[167,207,247,287]
Yp=lambda y,z=0:432+.85*(y-432)-.527*z
seats=[];block=[];own={}
def B(id,room,z,*r):block.append([id,*r]);own[id]=[room,z]
def seat(id,room,x,y,back,kind,c,auto=None,table=True):
  s={'id':id,'room':room,'foot':[x,y],'approach':[x,y+20] if back else [x,y-(18 if y<500 else 22 if room=='waitroom' else 21)],'face':'B' if back else ('F' if int(id[-1])%2 else 'FR'),'kind':kind,'look':'북' if back else '남','lift':3 if back else 5}
  if back:t,b=Yp(y+8.2,29.5),Yp(y+10,14.6);s['front']=[[[x-8.4,t+.8],[x-7.6,t],[x+7.6,t],[x+8.4,t+.8],[x+8.4,b-.6],[x+7.6,b],[x-7.6,b],[x-8.4,b-.6]]];s['front']=[[[round(a,1),round(e,1)] for a,e in s['front'][0]]]
  if auto:s['auto']=auto
  seats.append(s);B(id,room,16,x-8,y-8,x+8,y+8);return s
D=[]
def chair(x,y,back,c):D.append((y,f'chair-{c}-{"b" if back else "f"}',x-13,y-13))
B('컴퓨터 책상','dev',24,176,192,304,236);B('서랍장 왼쪽','dev',34,139,180,173,196);B('서랍장 오른쪽','dev',36,318,186,342,226)
B('서류 책상 위','dev',25,146,306,314,342);B('서류 책상 아래','dev',25,146,418,314,454)
D+=[(190,'cab',139,180),(342,'long0',146,306),(454,'long1',146,418)]
for i,(x,k) in enumerate(((204,'집 컴퓨터'),(241,'노트북'),(278,'학교 컴퓨터'))):seat(f'dev{i+1}','dev',x,258,1,k,'gray');chair(x,258,1,'gray')
n=4
for y,b in((360,1),(300,0),(412,0),(472,1)):
  for x in SX:c=C[(n-4)%5];seat(f'dev{n}','dev',x,y,b,'의자',c);chair(x,y,b,c);n+=1
for x,c in zip((162,202,242,282),('clay','green','blue','mustard')):seat(f'dev{n}','dev',x,514,0,'의자',c,auto=c);n+=1
for i,(x,c) in enumerate(((864,'cream'),(960,'blue'),(816,'green'),(912,'pink'))):
  D.append((400,f'bed-{c}',x,398));B(f'침대 {c} 머리','waitroom',33,x,398,x+42,422);seats.append({'id':f'waitroom{i+1}','room':'waitroom','foot':[x+21,439],'approach':[x+21,439],'face':'S','kind':'침대','look':'남','cut':13})
for i,x in enumerate((870,908,946,984)):seat(f'waitroom{i+5}','waitroom',x,506,0,'의자',C[i]);chair(x,506,0,C[i])
for _,k,x,y in sorted(D,key=lambda t:t[0]):put(im,k,x,y)
# 도면
h['version']='house-2';h['rooms'].pop('lead');h['rooms']['dev'].update(rect=[136,176,352,528],use='개발·검토. 컴퓨터 세 대(집, 노트북, 학교)와 서류 책상 둘');h['rooms']['waitroom']['use']='연산 제한에 걸리면 침대, 그냥 기다리면 의자'
h['doors']['D1']={'owner':'dev','wall':'E','zone':'hall','rect':[344,340,352,380],'slide':'N','inside':[330,360],'outside':[366,360]}
h['doors']['D7'].update(rect=[800,480,808,520],inside=[822,500],outside=[786,500])
for w in h['windows']:
  if w['room']=='lead':w['room']='dev'
F={'dev':[136,176,344,528],'hall':[352,336,1016,384],'door_D1':[344,340,352,380],'door_D7':[800,480,808,520]}
h['floor']=[[f[0],*F.get(f[0],f[1:])] for f in h['floor'] if f[0]!='lead']
gone=lambda b:h['blockOwnerHeight'].get(b,[''])[0] in('lead','dev','waitroom') or b.startswith(('수면실','개발','신발장'))
h['block']=[b for b in h['block'] if not gone(b[0])]+block
h['blockOwnerHeight']={k:v for k,v in h['blockOwnerHeight'].items() if v[0] not in('lead','dev','waitroom')}|own
S=[s for s in h['seats'] if s['room'] not in('lead','dev','waitroom')]
MV={'lounge1':514,'lounge2':552,'lounge3':590}   # 소파 자리를 몸 너비보다 넓게
for s in S:
  if s['id'] in MV:s['foot'][0]=s['approach'][0]=MV[s['id']]
h['seats']=seats+[s for s in S if s['id'] not in('lounge4','lounge5')]
if '--write' in sys.argv:
  json.dump(h,open(H,'w'),ensure_ascii=False,indent=2);open(H,'a').write('\n')
  if '--map' in sys.argv:sys.exit()
  N=np.asarray(im).astype(int);m=np.abs(N-O).max(2)>1;m=np.asarray(Image.fromarray((m*255).astype('uint8')).filter(house.ImageFilter.MaxFilter(5)))>0
  m[:200]=m[:200]&False;m[886:]=False
  for f in['whole']+['season/'+s for s in('early','spring','summer','late','autumn','winter')]:
    p=R+f'house1/{f}.webp';i=np.asarray(Image.open(p).convert('RGB')).copy();i[m]=N[m].astype('uint8');Image.fromarray(i).save(p,quality=88,method=6);print(f)
  for c in('clay','green','blue','mustard'):
    a,b=(Image.open(f'/tmp/w/fur/out/chair-{c}-f.{q}.png') for q in('sh','obj'));z=(a.width//2,a.height//2);Image.alpha_composite(a,b).resize(z,Image.LANCZOS).save(R+f'chair-{c}.webp',quality=90)
  print(z, (13+16),(16*.85+32*.527))
