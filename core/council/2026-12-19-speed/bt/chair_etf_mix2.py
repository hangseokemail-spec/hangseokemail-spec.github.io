import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'chair_etf_mix.py')).read().split("rb0=np.nan_to_num")[0])
from res_sig import staged, sc, PICK5
rb0=np.nan_to_num(rets(BASKET)); rq0=np.nan_to_num(rets(QQQ)); rs0=np.nan_to_num(rets(SMH))
s200=sma(SMH,200); g200=np.where(np.isnan(s200),1,(SMH>=s200).astype(float))
w3=staged(sc(PICK5))
ws=trig(SMH); wq=trig(QQQ); wb=trig(BASKET)
for x in (.3,.5):
    for nm,wsm in (('출구만',ws),('출구×200선',ws*g200)):
        for nq,wqq in (('출구만',wq),('출구×3단',np.minimum(wq,w3))):
            r1,t1=run(SMH,wsm); r2,t2=run(QQQ,wqq)
            show(f'SMH{int(x*100)}[{nm}]+QQQ{int(100-x*100)}[{nq}]',x*r1+(1-x)*r2,x*t1+(1-x)*t2,x*rs0+(1-x)*rq0)
r1,t1=run(QQQ,w3); show('QQQ 3단 단독',r1,t1,rq0)
r1,t1=run(QQQ,wq); show('QQQ 출구 단독',r1,t1,rq0)
for k,a,w in (('SMH',SMH,ws),('QQQ',QQQ,wq),('바구니',BASKET,wb)):
    ch=np.where(np.diff(w)!=0)[0]; print(k,'지금','들기' if w[-1] else '덜어 둠','마지막 바뀜',DATES[ch[-1]+1],'다시 들 값(20일 최고 종가)',round(float(rmax(a,20)[-1]),2),'종가',round(float(a[-1]),2),'10일',round(float(mom(a,10)[-1])*100,1))
print('3단 지금',w3[-5:])
