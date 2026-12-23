# 가려 놓고 적은 것을 성적과 맞춘다. 짝 안의 차이, 채널 단위로 묶은 되뽑기
import json,glob,collections,numpy as np,sys
K=json.load(open('key.json'));G=collections.defaultdict(dict);P={}
BAD=set(json.load(open('leak.json')))if glob.glob('leak.json') else set()
C='subj num size face look tn trole dev bg light style beauty prov clear'.split()
for f in glob.glob('code/*.csv'):
    if 're-' in f:continue
    for l in open(f,encoding='utf8'):
        q=[x.strip() for x in l.strip().split('|')]
        if len(q)<6 or q[0] not in K:continue
        if q[1]=='P':P[q[0]]=dict(g=q[2],c=q[3],pr=q[4],note='|'.join(q[5:]))
        elif len(q)>=16:G[q[0]][q[1]]=dict(zip(C,q[2:16]))
def attrs(c):
    o={};D=set(c['dev'].split('+'))
    for v in '사람 동물 물건 음식 캐릭터 풍경 건물 글자 도해 화면'.split():o['주인공='+v]=c['subj']==v
    o['주인공 하나']=c['num']=='1';o['주인공 셋 넘음']=c['num']=='3';o['주인공 큼']=c['size']=='큼';o['주인공 작음']=c['size']=='작음'
    o['얼굴 있음']=c['face']!='없음'
    for v in '담담 웃음 놀람 화남 슬픔 무서움 찡그림'.split():o['표정='+v]=c['face']==v
    for v in '카메라 물건 상대 다른곳'.split():o['눈길='+v]=c['look']==v
    o['글자 없음']=c['tn']=='0';o['글자 1~3낱말']=c['tn']=='1';o['글자 4~7낱말']=c['tn']=='2';o['글자 8낱말 넘음']=c['tn']=='3'
    for v in '이름표 숫자 물음 외침 제목 대사'.split():o['글자몫='+v]=v in c['trole']
    o['장치 없음']=D=={'없음'}
    for v in '반반나눔 전후 크기차 화살표 동그라미 가림 무더기 차례 내눈 위험 단면 낯선짝 테두리빛 줄맞춤'.split():o['장치='+v]=v in D
    for v in '단색 흐림 장면 복잡'.split():o['바탕='+v]=c['bg']==v
    for v in '밝음 보통 어두움 네온'.split():o['빛='+v]=c['light']==v
    for v in '사진 합성 입체 그림 화면'.split():o['그림꼴='+v]=c['style']==v
    return o
def num(x):
    try:return float(x)
    except:return np.nan
def table(ids,B=1000):
    X=[];Y=[];ch=[];zs=[]
    for i in ids:
        h=K[i]['hit'];p='R' if h=='L' else 'L'
        if h not in G[i] or p not in G[i]:continue
        a,b=attrs(G[i][h]),attrs(G[i][p]);nm=list(a)+['점수:아름다움','점수:자극','점수:한눈']
        X.append([*a.values()]+[num(G[i][h][k]) for k in('beauty','prov','clear')]);Y.append([*b.values()]+[num(G[i][p][k]) for k in('beauty','prov','clear')]);ch.append(K[i]['ch']);zs.append(K[i]['zone'])
    X=np.array(X,float);Y=np.array(Y,float);d=np.nan_to_num(X-Y);ch=np.array(ch);zs=np.array(zs)
    u,ix=np.unique(ch,return_inverse=True);S=np.zeros((len(u),d.shape[1]));np.add.at(S,ix,d);n=np.bincount(ix);rng=np.random.default_rng(1)
    bs=[];
    for _ in range(B):
        w=rng.multinomial(len(u),np.ones(len(u))/len(u));bs.append((w@S)/(w@n))
    bs=np.array(bs);lo,hi=np.percentile(bs,[2.5,97.5],0);se=bs.std(0);out=[]
    for j,k in enumerate(nm):
        zc=[d[zs==z,j].mean() for z in np.unique(zs)];up=int((d[:,j]>0).sum());dn=int((d[:,j]<0).sum())
        out.append(dict(k=k,hit=float(np.nanmean(X[:,j])),plain=float(np.nanmean(Y[:,j])),d=float(d[:,j].mean()),lo=float(lo[j]),hi=float(hi[j]),z=float(d[:,j].mean()/(se[j]+1e-9)),up=up,dn=dn,zup=int(sum(x>0 for x in zc)),zn=len(zc)))
    return out,len(X),len(u)
def show(t,lim=1.7):
    for r in sorted(t,key=lambda r:-r['z']):
        if abs(r['z'])>=lim:print(f"{r['k']:<12} 잘된 {r['hit']:.3f} 평범 {r['plain']:.3f} 차 {r['d']:+.3f} [{r['lo']:+.3f},{r['hi']:+.3f}] z{r['z']:+.1f} 갈린 짝 {r['up']}:{r['dn']} 지역 {r['zup']}/{r['zn']}")
if __name__=='__main__':
    ok=[i for i in G if i in P and i not in BAD and len(G[i])==2]
    out={}
    for nm,ids in [('긴 영상',[i for i in ok if '-s-' not in i]),('쇼츠',[i for i in ok if '-s-' in i]),('어린이 긴 영상',[i for i in ok if '-s-' not in i and 'kids' in i]),('비슷한 제목 짝',[i for i in ok if '-s-' not in i and K[i]['same']>=.4]),('여섯 배 넘게',[i for i in ok if '-s-' not in i and K[i]['r']>=6])]:
        t,n,c=table(ids);out[nm]=dict(n=n,ch=c,t=t);print(f'\n== {nm} 짝 {n} 채널 {c}');show(t)
        g=[P[i]['g']==K[i]['hit'] for i in ids];g3=[P[i]['g']==K[i]['hit'] for i in ids if P[i]['c'] in '3'];pr=[P[i]['pr']==K[i]['hit'] for i in ids if P[i]['pr'] in('L','R')]
        out[nm]['guess']=[float(np.mean(g)),len(g)];out[nm]['pretty']=[float(np.mean(pr)),len(pr)]
        print('짐작 맞힘',np.mean(g).round(3),'확신3',np.mean(g3).round(3),len(g3),'더 아름다운 쪽이 잘된 비율',np.mean(pr).round(3),len(pr))
    json.dump(out,open('ana.json','w'),ensure_ascii=False)
