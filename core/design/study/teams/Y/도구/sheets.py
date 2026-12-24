# 성적을 가린 견줌판. 열쇠는 key.json에만
import json,random,sys,os,collections
from PIL import Image,ImageDraw,ImageFont
Z=sys.argv[1].split(',');N=int(sys.argv[2]);kind=sys.argv[3] if len(sys.argv)>3 else 'long'
random.seed('Y'+sys.argv[1]+kind);os.makedirs('sheet',exist_ok=True)
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
key=json.load(open('key.json')) if os.path.exists('key.json') else {}
D='th' if kind=='long' else 'ths'
for z in Z:
    P=[p for p in json.load(open('pairs.json' if kind=='long' else 'spairs.json')) if p['zone']==z and all(os.path.exists(f"{D}/{p[s]['id']}.jpg") for s in('hit','plain'))]
    random.shuffle(P);P.sort(key=lambda p:-p['same']>-.4);c=collections.Counter();Q=[]
    for p in P:
        if c[p['ch']]<3:c[p['ch']]+=1;Q.append(p)
    Q=Q[:N];random.shuffle(Q);tag=z+('' if kind=='long' else '-s')
    for n in range(0,len(Q),5):
        im=Image.new('RGB',(1010,5*284) if kind=='long' else (5*290,2*510),'#808080');d=ImageDraw.Draw(im)
        for k,p in enumerate(Q[n:n+5]):
            pid=f'{tag}-{n+k:03d}';fl=random.random()<.5;a,b=(p['hit'],p['plain']) if fl else (p['plain'],p['hit']);key[pid]=dict(hit='L' if fl else 'R',L=a['id'],R=b['id'],r=p['hit']['r'],rp=p['plain']['r'],ch=p['ch'],same=p['same'],zone=z)
            for s,e in enumerate((a,b)):
                t=Image.open(f"{D}/{e['id']}.jpg")
                if kind=='long':im.paste(t.resize((486,273)),(28+s*494,k*284+4))
                else:
                    t.thumbnail((280,495));im.paste(t,(k*290+5,s*510+8))
            if kind=='long':d.text((2,k*284+100),str(k),font=F,fill='white')
            else:d.text((k*290+8,488),str(k),font=F,fill='yellow',stroke_width=3,stroke_fill='black')
        im.save(f'sheet/{tag}-{n//5:02d}.jpg',quality=86)
    print(tag,len(Q),'짝')
json.dump(key,open('key.json','w'))
