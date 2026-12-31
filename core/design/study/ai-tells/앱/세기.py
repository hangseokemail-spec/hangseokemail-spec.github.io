"""잰 값과 눈으로 센 값을 모아 tells.json을 쓴다. python3 세기.py <작업 폴더>  문턱은 규칙.md 2·4절과 같다."""
import json,sys,os
from math import comb
R=sys.argv[1];H=os.path.dirname(os.path.abspath(__file__));sel=json.load(open(R+'/sel.json'));V={};C={}
for s in ('human','other','now','claude','astra','game'):
    p=f'{R}/shots/{s}/'
    if os.path.exists(p+'재기.json'):V.update({x['id']:x for x in json.load(open(p+'재기.json'))});C.update(json.load(open(p+'색.json')))
FONT=('inter','geist','space grotesk','poppins','outfit','dm sans','plus jakarta sans','pretendard','noto sans kr')
T=[('card-round','둥근 카드',lambda v,c:v['cards']>=4),('card-share','카드로 덮인 화면',lambda v,c:v['share']>=.4),('card-nest','상자 속 상자',lambda v,c:v['nest']>=2),('equal-row','똑같은 상자 한 줄',lambda v,c:v['row']>=3),
('purple','보라와 남색',lambda v,c:c['purple']),('gradient','번지는 색',lambda v,c:v['grad']>=.01),('dark-neon','어두운 바탕에 형광',lambda v,c:c['neon']),('cream','크림색 바탕',lambda v,c:c['cream']),
('emoji','그림 글자',lambda v,c:v['emo']>=3),('pill','알약 이름표',lambda v,c:v['pill']>=3),('side-stripe','왼쪽 색 띠',lambda v,c:v['stripe']>=1),('soft-shadow','옅은 그림자',lambda v,c:v['soft']>=3),
('eyebrow','벌린 작은 이름표',lambda v,c:v['eyebrow']>=2),('font-default','늘 고르는 글꼴',lambda v,c:v['font'].lower().replace(' variable','') in FONT),('mono-label','고정폭 이름표',lambda v,c:v['mono']>=3),('tiny-gray','작은 회색 글',lambda v,c:v['tiny']>=.4),
('icon-tile','옅은 네모 속 아이콘',lambda v,c:v['tile']>=3),('glow','번진 빛',lambda v,c:v['glow']>=1)]
EYE=[('greeting','인사하는 머리글'),('slogan','구호 제목'),('explain','뻔한 설명 줄'),('same-recipe','같은 조리법'),('stack-order','늘 같은 차례'),('delta-chip','증감 꼬리표'),('live-dot','뜻 없는 상태 점'),('even-weight','주인공 없음')]
COLOR={'purple','dark-neon','cream'}
eye=[json.load(open(f'{R}/눈{i}.json')) for i in (1,2)] if os.path.exists(R+'/눈2.json') else None
def fisher(a,n,b,m):
    k,N=a+b,n+m;P=lambda x:comb(n,x)*comb(m,k-x)/comb(N,k);p=P(a);return round(sum(P(x) for x in range(max(0,k-m),min(n,k)+1) if P(x)<=p*(1+1e-9)),5)
G={'공개AI':sel['other_ai'],'아스트라':sel['astra'],'잘만든_옛':sel['human_good_가'],'잘만든_지금':sel['human_good_나'],'평범한':sel['human_plain'],'클로드_알고만듦':sel['claude']}
def hit(t,f,i):
    if f is None:
        a,b=(t in e.get(i,[]) for e in eye);return a and b
    v=V[i]
    if v['canvas']>.5 and t not in COLOR:return None
    return bool(f(v,C[i]))
out=[]
for t,n,*f in T+(EYE if eye else []):
    f=f[0] if f else None;r={g:[(i,hit(t,f,i)) for i in L] for g,L in G.items()};num=lambda *gs:(sum(h is True for g in gs for _,h in r[g]),sum(h is not None for g in gs for _,h in r[g]))
    ai,gd,pl=num('공개AI','아스트라'),num('잘만든_옛','잘만든_지금'),num('평범한');q=lambda x:x[0]/max(x[1],1);A,Q,P=q(ai),q(gd),q(pl)
    j='둬도 된다' if Q>=.4 else '모른다' if A<.5 else '빼기' if Q<=.2 and P<=.2 else '줄이기'
    sv=[(i,h) for i,h in r['공개AI'] if not i.startswith('lt')]+r['아스트라'];one=[g for g in ('공개AI','아스트라') if q(num(g))>=.5]
    out.append(dict(id=t,이름=n,수={**{g:num(g) for g in G},'AI합계':ai,'사람_잘만든':gd,'사람_평범한':pl,'AI_러버블본보기뺌':[sum(h is True for _,h in sv),sum(h is not None for _,h in sv)]},비율=dict(AI=round(A,2),잘만든=round(Q,2),평범한=round(P,2)),p=fisher(ai[0],ai[1],gd[0]+pl[0],gd[1]+pl[1]),판정=j,덧=(one[0]+'만의 버릇') if j=='모른다' and len(one)==1 and Q<=.2 and P<=.2 else '',걸린화면={g:[i for i,h in x if h] for g,x in r.items()},**({'갈린수':sum((t in eye[0].get(i,[]))!=(t in eye[1].get(i,[])) for L in G.values() for i in L)} if f is None else {})))
out.sort(key=lambda d:d['비율']['잘만든']/2+d['비율']['평범한']/2-d['비율']['AI']);json.dump(out,open(H+'/tells.json','w'),ensure_ascii=False,indent=1)
for d in out:s=d['수'];print(f"{d['판정']:5} {d['이름']:12} AI {s['AI합계']} (공개 {s['공개AI']} 아 {s['아스트라']}) 잘 {s['사람_잘만든']} 평 {s['사람_평범한']} 클 {s['클로드_알고만듦']} p{d['p']} {d['덧']} {d.get('갈린수','')}")
