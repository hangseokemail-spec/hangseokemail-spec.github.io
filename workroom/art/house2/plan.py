# 도면(house.json)과 그림(whole, season 여섯)을 한 번에 새 집으로. 가구는 fur.js로 구운 조각(/tmp/w/fur/out)
import json,sys
import numpy as np
from PIL import Image
import house
from house import im,put,R,O   # O: 옛 집 그림(수면실 침대를 여기서 뜸)
H=R+'../house1/house.json';h=json.load(open('/tmp/w/house-old.json'))
Yp=lambda y,z=0:432+.85*(y-432)-.527*z
seats=[];block=[];own={}
def B(id,room,z,*r):block.append([id,*r]);own[id]=[room,z]
def seat(id,room,x,y,back,kind,c,auto=None,table=True):
  s={'id':id,'room':room,'foot':[x,y],'approach':[x,y+(18 if room=='lounge' else 20)] if back else [x,y-(18 if y<500 else 22 if room=='waitroom' else 21)],'face':'B' if back else ('F' if int(id[-1])%2 else 'FR'),'kind':kind,'look':'북' if back else '남','lift':3 if back else 5}
  if back:t,b=Yp(y+8.2,29.5),Yp(y+10,14.6);s['front']=[[[x-8.4,t+.8],[x-7.6,t],[x+7.6,t],[x+8.4,t+.8],[x+8.4,b-.6],[x+7.6,b],[x-7.6,b],[x-8.4,b-.6]]];s['front']=[[[round(a,1),round(e,1)] for a,e in s['front'][0]]]
  if auto:s['auto']=auto
  seats.append(s);B(id,room,16,x-8,y-8,x+8,y+8);return s
D=[]
def chair(x,y,back,c):D.append((y,f'chair-{c}-{"b" if back else "f"}',x-13,y-13))
B('컴퓨터 책상','dev',24,176,192,304,236);B('서랍장 왼쪽','dev',34,139,180,173,196);B('서랍장 오른쪽','dev',36,318,186,342,226)
B('서류 책상 위','dev',25,143,330,315,366);B('서류 책상 아래','dev',25,143,442,315,478)
D+=[(190,'cab',139,180),(366,'t30',143,330),(478,'t31',143,442)]
for i,(x,k) in enumerate(((204,'집 컴퓨터'),(241,'노트북'),(278,'학교 컴퓨터'))):seat(f'dev{i+1}','dev',x,266,1,k,'gray');chair(x,266,1,'gray')
Q=[(x,y,b) for y,b in((384,1),(324,0),(436,0),(496,1)) for x in(172,229,286)]
for n,j in enumerate([1,9,5,6,2,8,0,10,4,7,3,11]):x,y,b=Q[j];seat(f'dev{n+4}','dev',x,y,b,'의자','gray');chair(x,y,b,'gray')   # 멀리 떨어진 자리부터(디자인팀 12/30)
def desk(id,room,x,y):   # 자리가 모자랄 때만 나오는 서류 책상과 의자. x, y = 앉는 곳
  B(f'저절로 {id} 책상',room,23,x-19,y-34,x+19,y-12);seat(id,room,x,y,1,'서류 책상','gray',auto='desk')
desk('dev16','dev',157,264);desk('dev17','dev',323,270);desk('lounge21','lounge',690,738);desk('lounge22','lounge',600,738)
# 대기실: 수면실의 원래 침대를 84%로(디자인팀 v.py), 네 칸 긴 의자
def bed(x0,tint=None):
  s=Image.fromarray(O[291:440,x0:x0+91].astype('uint8')).convert('RGBA');w,hh=s.size;m=Image.new('L',(w*4,hh*4),0);house.ImageDraw.Draw(m).polygon([v*4 for v in(7,1,84,1,84,30,80,52,90,54,90,128,84,134,84,147,78,147,78,140,12,140,12,147,6,147,6,134,1,128,1,54,11,50,7,30)],fill=255);s.putalpha(m.resize((w,hh),Image.LANCZOS))
  if tint:a=np.asarray(s).astype(float).copy();y=np.arange(hh)[:,None]*np.ones((1,w));k=((y>46)&(y<118))[...,None]*1.;a[...,:3]=a[...,:3]*(1-k)+a[...,:3].mean(2,keepdims=True)*np.array(tint)*k;s=Image.fromarray(a.clip(0,255).astype('uint8'))
  return s.resize((round(w*.84),round(hh*.84)),Image.LANCZOS)
for i,(x,b) in enumerate(((880,bed(445)),(980,bed(445,(.80,.90,1.0))),(830,bed(298)),(930,bed(593)))):
  sh=Image.new('RGBA',(b.width+24,b.height+20));sh.paste((25,18,14,255),(14,14),b.getchannel('A').point(lambda v:v*.34));sh=sh.filter(house.ImageFilter.GaussianBlur(5));px=x*2-b.width//2;im.paste(sh,(px-6,638),sh);im.paste(b,(px,640),b)
  B(f'침대 {x} 머리','waitroom',30,x-17,392,x+17,408);seats.append({'id':f'waitroom{i+1}','room':'waitroom','foot':[x,421],'approach':[x,421],'face':'S','kind':'침대','look':'남','cut':13})
D.append((500,'bench',830,480));B('긴 의자','waitroom',12,830,480,1014,500)
for i,x in enumerate((900,991,854,946)):seats.append({'id':f'waitroom{i+5}','room':'waitroom','foot':[x,503],'approach':[x,514],'face':'F' if i%2 else 'FR','kind':'긴 의자','look':'남','lift':5})
for _,k,x,y in sorted(D,key=lambda t:t[0]):put(im,k,x,y)
# 도면
h['version']='house-2';h['rooms'].pop('lead');h['rooms']['dev'].update(rect=[136,176,352,528],use='개발·검토. 컴퓨터 세 대(집, 노트북, 학교)와 서류 책상 둘');h['rooms']['waitroom']['use']='연산 제한에 걸리면 침대, 그냥 기다리면 의자'
h['doors']['D1']={'owner':'dev','wall':'E','zone':'hall','rect':[344,340,352,380],'slide':'N','inside':[330,360],'outside':[366,360]}
h['doors']['D7'].update(rect=[800,480,808,520],inside=[818,500],outside=[786,500])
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
  # 저절로 나오는 책상과 의자 한 벌(지도 1칸 = 4px). 왼쪽 위가 (x-35, 화면 Y)
  g=Image.new('RGBA',(72*4,72*4))
  for k,dx,dy in(('side',-19,-34),('chair-gray-b',-13,-13)):
    m=json.load(open(f'/tmp/w/fur/out/{k}.json'))
    for q in('sh','obj'):
      i=Image.open(f'/tmp/w/fur/out/{k}.{q}.png');i=i.resize((i.width//2,i.height//2),Image.LANCZOS);t=Image.new('RGBA',g.size);t.paste(i,(round((36+dx-m['pad'])*4),round((52+.85*dy-m['pad']*.85-m['H']*.527)*4)));g=Image.alpha_composite(g,t)
  g.save(R+'desk-auto.webp',quality=90)
