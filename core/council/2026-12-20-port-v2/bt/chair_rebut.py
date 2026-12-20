# 의장 시험 6: 반론 반영 — (가) 대세 하락 사전 정의(SPY 총수익 252일 고점 −20% 이하 → 대세, −10% 안 회복 → 해제)로 낙폭 한도 위반 판정
# (나) 네온 ② 회전 점수 ÷ 60일 변동성  (다) 네온 ③ 엄격 원장 + 축 복귀 때 가장 큰 회전 자리 절반 보충 (chair_ledger 'fill' 판)
import chair_verify as c, numpy as np, json, datetime as dt
OUT={}
spy=c.TR['SPY']; hi=np.array([np.nanmax(spy[max(0,i-251):i+1]) for i in range(c.N)])
BEAR=np.zeros(c.N,bool); on=False
for i in range(c.N):
    dd=spy[i]/hi[i]-1
    if not on and dd<=-.20: on=True
    elif on and dd>=-.10: on=False
    BEAR[i]=on
BEARn=np.r_[False,BEAR[:-1]]   # 다음 거래일부터
def breach(r,a='2007-01-03'):
    i0=next(i for i,d in enumerate(c.DATES) if d>=dt.date.fromisoformat(a)); eq=np.cumprod(1+r[i0:]); pk=np.maximum.accumulate(eq); dd=eq/pk-1
    b=BEARn[i0:]; norm=dd[~b].min(); bear=dd[b].min() if b.any() else 0
    first=[c.DATES[i0+k].isoformat() for k in np.where((dd<-.30)&~b)[0][:1]]
    return round(float(norm)*100,1),round(float(bear)*100,1),first
spans=[];st=None
for i in range(c.N):
    if BEARn[i] and st is None: st=i
    if not BEARn[i] and st is not None: spans.append((c.DATES[st].isoformat(),c.DATES[i-1].isoformat())); st=None
OUT['대세하락_사전정의_구간']=spans; print('대세 하락 구간',spans)
for nm,K,hr in (('추천',3,6),('예비',4,8)):
    r,n,h=c.run(K=K,hold_rank=hr,axw=.8,drift=True,fri=True,only_change=True)
    OUT[nm+' 한도판정(평시 최악, 대세 최악, 평시 −30% 첫 위반일)']=breach(r); print(nm,breach(r))
# (나) 변동성 나눈 점수
orig={n:dict(c.M[n]) for n in c.M}
R={t:c.S[t][1] for t in c.ALL}
from numpy.lib.stride_tricks import sliding_window_view as sw
V={t:np.r_[np.full(59,np.nan),sw(R[t],60).std(1)*np.sqrt(252)] for t in c.ALL}
for t in c.ROT:
    for n in (63,126,252): c.M[n][t]=orig[n][t]/np.maximum(V[t],.05)
for nm,K,hr in (('추천',3,6),('예비',4,8)):
    r,n,h=c.run(K=K,hold_rank=hr,axw=.8,drift=True,fri=True,only_change=True)
    o={p:[float(x) for x in c.st(r,a,z)] for p,a,z in c.PER[:6]}; o['밖07~20']=[float(x) for x in c.st(r,'2007-01-03','2020-12-31')]
    OUT[nm+' 변동성나눈점수']=o; print(nm,'변동성점수',o, h[-1])
for n in orig: c.M[n].update(orig[n])
json.dump(OUT,open('chair_rebut.json','w'),ensure_ascii=False,indent=1)
