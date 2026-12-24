# 아스트라 반론에 답하는 셈: 비슷한 제목만, 지역별, 여러 번 본 몫 보정, 한눈을 뺀 아름다움
import ana,numpy as np,math
ok=[i for i in ana.G if i in ana.P and i not in ana.BAD and len(ana.G[i])==2 and '[샘]' not in ana.P[i]['note'] and '-s-' not in i and not i.startswith('ig')]
def r(ids,ks=('점수:한눈','점수:아름다움','표정=찡그림')):
    t,n,c=ana.table(ids);print(n,c,[(x['k'],round(x['d'],3),round(x['lo'],3),round(x['hi'],3)) for x in t if x['k'] in ks]);return t
print('모두');t=r(ok);print('제목 낱말 40% 넘게 겹침');r([i for i in ok if ana.K[i]['same']>=.4]);print('60%');r([i for i in ok if ana.K[i]['same']>=.6])
p=sorted((math.erfc(abs(x['z'])/2**.5),x['k'],x['d']) for x in t if x['up']+x['dn']>10);m=len(p);print('살핀 특징',m)
for j,(q,k,d) in enumerate(p[:8]):print(k,round(d,3),'p',round(q,4),'보정',round(min(p[l][0]*m/(l+1) for l in range(j,m)),3))
D=[];Z=[]
for i in ok:
    h=ana.K[i]['hit'];o='R' if h=='L' else 'L'
    try:D.append([float(ana.G[i][h][k])-float(ana.G[i][o][k]) for k in('beauty','clear')]);Z.append(ana.K[i]['zone'])
    except:pass
D=np.array(D);Z=np.array(Z)
for j,n in enumerate(('아름다움','한눈')):
    e=[(z,D[Z==z,j].mean(),D[Z==z,j].std()/np.sqrt((Z==z).sum())) for z in sorted(set(Z))];w=np.array([1/s**2 for _,_,s in e]);x=np.array([a for _,a,_ in e]);mu=(w*x).sum()/w.sum();print(n,[(z,round(a,2)) for z,a,_ in e],'지역 차 Q',round((w*(x-mu)**2).sum(),1),'자유도',len(e)-1)
# 승자 맞히기(부호 뒤집기 없는 로지스틱)
b=np.zeros(2)
for _ in range(50):
    q=1/(1+np.exp(-D@b));H=(D*(q*(1-q))[:,None]).T@D;b+=np.linalg.solve(H,D.T@(1-q))
print('함께 넣은 로짓 아름다움,한눈',b.round(3),'z',(b/np.sqrt(np.diag(np.linalg.inv(H)))).round(2),'상관',np.corrcoef(D.T)[0,1].round(2))
