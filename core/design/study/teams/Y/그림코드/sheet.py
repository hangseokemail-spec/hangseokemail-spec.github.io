import json,sys,os,datetime
from PIL import Image,ImageDraw
K=json.load(open('/tmp/yt/key.json'));P=json.load(open('/tmp/yt/pairs.json'))
B={}
for p in P: B[p['hit']['id']]=p
out=sys.argv[1]; ids=sys.argv[2:]
rows=[]
for k in ids:
    k0=k
    d=K.get(k)
    if not d: print('none',k); continue
    h=d['hit']; o='R' if h=='L' else 'L'
    p=B.get(d[h],{})
    ts=p.get('hit',{}).get('ts'); 
    print(k,'hit',h,d[h],'r=%.1f rp=%.2f'%(d['r'],d['rp']),p.get('name'),p.get('zone'),p.get('hit',{}).get('v'),datetime.datetime.utcfromtimestamp(ts).strftime('%Y-%m') if ts else None,'|',p.get('hit',{}).get('t'),'|| 평범:',d[o],p.get('plain',{}).get('t'),p.get('plain',{}).get('v'))
    ims=[]
    for x in (d[h],d[o]):
        f=[q for q in (f'/tmp/yt/ths/{x}.jpg',f'/tmp/yt/th/{x}.jpg') if os.path.exists(q)]
        if '-s-' not in k: f=f[::-1]
        if f: 
            im=Image.open(f[0]).convert('RGB'); im.thumbnail((640,360)); ims.append(im)
        else: ims.append(Image.new('RGB',(640,360),'red'))
    rows.append((k,ims))
W=1300;H=sum(370 for r in rows)
c=Image.new('RGB',(W,H),'white');y=0
for k,ims in rows:
    x=0
    for im in ims: c.paste(im,(x,y)); x+=650
    ImageDraw.Draw(c).text((5,y+5),k+' HIT left',fill='red'); y+=370
c.save(out,quality=85)
