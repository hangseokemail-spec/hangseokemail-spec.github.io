import json,glob,statistics as s,random,os
from PIL import Image,ImageDraw,ImageFont
def n(x):
    if not x:return None
    x=x.replace(',','');m={'K':1e3,'M':1e6}.get(x[-1],1);return float(x.rstrip('KM'))*m
random.seed(3);P=[]
for f in sorted(glob.glob('ig/*.json')):
    d=json.load(open(f));q=[dict(p,l=n(p.get('likes')),k=i) for i,p in enumerate(d['posts']) if n(p.get('likes')) and os.path.exists(f"ig/img/{p['c']}.jpg")]
    if len(q)<4:continue
    for p in q:p['r']=p['l']/s.median([o['l'] for o in q if o is not p])
    h=max(q,key=lambda p:p['r'])
    if h['r']<2:continue
    c=[p for p in q if p is not h and p['r']<=1.3 and p['r']>.3]
    if c:P.append(dict(a=d['a'],z=d['z'],hit=h,plain=min(c,key=lambda p:abs(p['r']-1))))
random.shuffle(P);key={};F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
for i in range(0,len(P),4):
    im=Image.new('RGB',(4*390,2*500),'#808080');dr=ImageDraw.Draw(im)
    for k,p in enumerate(P[i:i+4]):
        fl=random.random()<.5;a,b=(p['hit'],p['plain']) if fl else (p['plain'],p['hit']);key[f'ig-{i+k:03d}']=dict(hit='L' if fl else 'R',L=a['c'],R=b['c'],r=p['hit']['r'],rp=p['plain']['r'],ch=p['a'],same=0,zone='ig_'+p['z'],Lm=a.get('multi'),Rm=b.get('multi'),Lk=a['kind'],Rk=b['kind'],Lpos=a['k'],Rpos=b['k'])
        for s_,e in enumerate((a,b)):
            t=Image.open(f"ig/img/{e['c']}.jpg").convert('RGB');t.thumbnail((380,480));im.paste(t,(k*390+5,s_*500+8))
        dr.text((k*390+8,470),str(k),font=F,fill='yellow',stroke_width=3,stroke_fill='black')
    im.save(f'sheet/ig-{i//4:02d}.jpg',quality=88)
json.dump(key,open('igkey.json','w'));json.dump(P,open('igpairs.json','w'),ensure_ascii=False);print(len(P),'짝')
