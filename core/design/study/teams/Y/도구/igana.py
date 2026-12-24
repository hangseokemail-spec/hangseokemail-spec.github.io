import ana,json,collections,numpy as np
IK=json.load(open('igkey.json'));ana.K.update(IK)
for l in open('code/ig.csv',encoding='utf8'):
    q=[x.strip() for x in l.strip().split('|')]
    if q[1]=='P':ana.P[q[0]]=dict(g=q[2],c=q[3],pr=q[4],note='|'.join(q[5:]))
    elif len(q)>=16:ana.G[q[0]][q[1]]=dict(zip(ana.C,q[2:16]))
ids=[i for i in IK if len(ana.G[i])==2 and i in ana.P]
t,n,c=ana.table(ids);print(n,c);ana.show(t,1.6)
print('짐작',np.mean([ana.P[i]['g']==IK[i]['hit'] for i in ids]),'예쁜쪽',np.mean([ana.P[i]['pr']==IK[i]['hit'] for i in ids if ana.P[i]['pr'] in 'LR']),sum(ana.P[i]['pr'] in 'LR' for i in ids))
def side(i,k):h=IK[i]['hit'];p='R' if h=='L' else 'L';return IK[i][h+k],IK[i][p+k]
print('여러 장',sum(bool(side(i,'m')[0]) for i in ids),sum(bool(side(i,'m')[1]) for i in ids),'릴스',sum(side(i,'k')[0]=='reel' for i in ids),sum(side(i,'k')[1]=='reel' for i in ids),'자리',np.mean([side(i,'pos')[0] for i in ids]),np.mean([side(i,'pos')[1] for i in ids]))
for i in sorted(ids,key=lambda i:-IK[i]['r'])[:12]:print(i,IK[i]['ch'],round(IK[i]['r'],1),IK[i]['hit'],ana.P[i]['note'])
json.dump(dict(t=t,n=n,c=c),open('igres.json','w'),ensure_ascii=False)
B=[(i,IK[i]['hit']) for i in ids if ana.G[i][IK[i]['hit']]['beauty'] in '45' and ana.G[i][IK[i]['hit']]['clear'] in '45' and '[뺌]' not in ana.P[i]['note']]
B.sort(key=lambda x:-IK[x[0]]['r']);from PIL import Image,ImageDraw
im=Image.new('RGB',(8*200,4*260));d=ImageDraw.Draw(im)
for n,(i,h) in enumerate(B[:32]):
    t=Image.open(f"ig/img/{IK[i][h]}.jpg").convert('RGB');t.thumbnail((198,248));im.paste(t,(n%8*200,n//8*260+10));d.text((n%8*200+2,n//8*260),f"{i} {IK[i]['r']:.1f}x {IK[i]['ch']}",fill='yellow')
im.save('best_ig.jpg',quality=85)
