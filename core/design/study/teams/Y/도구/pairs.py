# 채널 안에서 유난히 잘된 것과 평범한 것을 짝짓는다
import json,glob,time,statistics as s,random,re,collections,os,sys
random.seed(7);now=time.time();sel={x['id']:x for x in json.load(open('sel.json'))}
def series(a,b):
    f=lambda t:set(re.findall(r'\w{2,}',t.lower()));A,B=f(a),f(b);return len(A&B)/max(1,min(len(A),len(B)))
P=[];st=collections.Counter();base={}
for i,x in sel.items():
    try:d=json.load(open(f'ch/{i}.json'))
    except Exception:continue
    y=[e for e in d if e['v'] and e['ts'] and 10*86400<now-e['ts']<400*86400 and (e['d'] or 0)>60]
    if len(y)<20 or s.median([e['v'] for e in y])<5000: st['제외']+=1;continue
    st[x['zone']]+=1
    for k,e in enumerate(y):
        nb=[q['v'] for q in y[max(0,k-8):k]+y[k+1:k+9]];e['r']=e['v']/s.median(nb)
    base[i]=dict(name=x['name'],zone=x['zone'],med=s.median([e['v'] for e in y]),n=len(y))
    hits=sorted([e for e in y if e['r']>=3],key=lambda e:-e['r'])[:5];used=set()
    for h in hits:
        c=[e for e in y if .5<=e['r']<=1.2 and e['id'] not in used and .4<(e['d']/h['d'])<2.5 and abs(e['ts']-h['ts'])<150*86400]
        if not c:continue
        c.sort(key=lambda e:(-round(series(e['t'],h['t']),1),abs(e['ts']-h['ts'])));p=c[0];used.add(p['id'])
        P.append(dict(ch=i,name=x['name'],zone=x['zone'],hit=h,plain=p,same=round(series(p['t'],h['t']),2)))
S=[]
for i,x in sel.items():
    try:d=[e for e in json.load(open(f'sh/{i}.json')) if e['v']]
    except Exception:continue
    if len(d)<20 or s.median([e['v'] for e in d])<5000:continue
    d=d[2:]
    for k,e in enumerate(d):
        e['r']=e['v']/s.median([q['v'] for q in d[max(0,k-8):k]+d[k+1:k+9]])
    used=set()
    for h in sorted([e for e in d if e['r']>=4],key=lambda e:-e['r'])[:3]:
        c=[(abs(d.index(e)-d.index(h)),e) for e in d if .5<=e['r']<=1.2 and e['id'] not in used]
        if not c:continue
        p=min(c,key=lambda z:z[0])[1];used.add(p['id']);S.append(dict(ch=i,name=x['name'],zone=x['zone'],hit=h,plain=p,same=round(series(p['t'],h['t']),2)))
json.dump(P,open('pairs.json','w'),ensure_ascii=False);json.dump(S,open('spairs.json','w'),ensure_ascii=False);json.dump(base,open('base.json','w'),ensure_ascii=False)
print(st);print('긴 영상 짝',len(P),collections.Counter(p['zone'] for p in P));print('쇼츠 짝',len(S),collections.Counter(p['zone'] for p in S))
print('영상 수',sum(b['n'] for b in base.values()),'비슷한 제목 짝',sum(p['same']>=.4 for p in P))
