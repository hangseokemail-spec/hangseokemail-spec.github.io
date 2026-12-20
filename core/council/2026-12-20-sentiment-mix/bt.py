# 12/20 석스님 "공포탐욕지수랑 개인투자자 심리 지표를 적절하게 섞어서 백테스트 … 예측력이 더 좋은 걸 쓰자"
# 자료(D 폴더에 받아 둠): fg_gh.csv = github.com/whit3rabbit/fear-greed-data fear-greed.csv(CNN 공포탐욕 2011~, 2020 이전은 그 저장소가 모은 기록)
#   aaii.csv = github.com/nigelcc-bit/useless-data …/aaii_sentiment_weekly_1987_now.csv(AAII 공식 sentiment.xls 사본 — 공식 파일은 자동 요청을 막음)
#   spx.json = Yahoo 차트 ^GSPC 일봉(수정 종가). 결과는 출력.txt, 요약은 결과.md · 화면이 읽는 값은 core/series/sent_mix.json
import json, numpy as np, pandas as pd, sys
D='/tmp/bt/'
fg=pd.read_csv(D+'fg_gh.csv',parse_dates=['Date']).set_index('Date')['Fear Greed'].astype(float)
aa=pd.read_csv(D+'aaii.csv',parse_dates=['date']).set_index('date')
aa=(aa['bullish']-aa['bearish'])*100
r=json.load(open(D+'spx.json'))['chart']['result'][0]
px=pd.Series(r['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna()
px=px[~px.index.duplicated()]
fg5=fg.rolling(5,min_periods=3).mean()
rows=[]
pi=px.index
for d,a in aa.items():
    if d<pd.Timestamp('2011-01-10'): continue
    f=fg5[:d]
    if not len(f) or (d-f.index[-1]).days>5: continue
    k=pi.searchsorted(d,side='right')  # 다음 거래일 종가 진입
    if k+63>=len(pi): fw4=fw13=np.nan
    else:
        fw4=px.iloc[k+20]/px.iloc[k]-1; fw13=px.iloc[k+63]/px.iloc[k]-1
    dd= (px.iloc[k:k+21].min()/px.iloc[k]-1) if k+20<len(pi) else np.nan
    rows.append((d,f.iloc[-1],a,fw4,fw13,dd))
W=pd.DataFrame(rows,columns=['d','fg','aa','f4','f13','dd']).set_index('d')
def rz(s,n=156,m=52): 
    mu=s.rolling(n,min_periods=m).mean(); sd=s.rolling(n,min_periods=m).std(); return (s-mu)/sd
W['zf']=rz(W.fg); W['za']=rz(W.aa)
W=W.dropna(subset=['zf','za'])
print('주 수',len(W),W.index[0].date(),W.index[-1].date(), '두 지표 상관', round(W.zf.corr(W.za),2))
def ic(s,y):
    m=s.notna()&y.notna(); return s[m].rank().corr(y[m].rank())
def qspread(s,y):
    m=s.notna()&y.notna(); s,y=s[m],y[m]; lo=s<=s.quantile(.2); hi=s>=s.quantile(.8); return (y[lo].mean()-y[hi].mean())*100
def nonov(s,y,step):
    m=(s.notna()&y.notna()); s,y=s[m],y[m]; out=[]
    for o in range(step): out.append(ic(s.iloc[o::step],y.iloc[o::step]))
    n=len(s)//step; v=np.mean(out); return v, v*np.sqrt(n-1)
TR=W[:'2019-12-31']; TE=W['2020-01-01':]
ws=np.round(np.arange(0,1.01,.1),1)
res={}
for h,st in (('f4',4),('f13',13)):
    print(f'\n=== 앞으로 {"4주" if h=="f4" else "13주"} S&P500 수익률 ===')
    best=None
    for w in ws:
        s=w*W.zf+(1-w)*W.za
        a=ic(s[TR.index],TR[h]); b=ic(s[TE.index],TE[h])
        print(f'공포탐욕 {int(w*100):3d}% : 학습(2012~19) IC {a:+.3f} | 검증(2020~) IC {b:+.3f} | 검증 극단 5분위 차 {qspread(s[TE.index],TE[h]):+.2f}%p')
        if best is None or a<best[1]: best=(w,a)
    print('학습 구간이 고른 비율 = 공포탐욕',best[0])
    # 걷는 검증: 해마다 그 전 자료로 비율을 고르고 그해에 적용
    oos=[]; picks={}
    for y in range(2015,2027):
        past=W[:f'{y-1}-12-31']; cur=W[f'{y}-01-01':f'{y}-12-31']
        if len(cur)==0: continue
        # 과거 자료의 미래수익은 그해 시작 전에 끝난 것만
        past=past[past.index<=pd.Timestamp(f'{y}-01-01')-pd.Timedelta(weeks=st)]
        wb=min(ws,key=lambda w: ic(w*past.zf+(1-w)*past.za,past[h]))
        picks[y]=wb; oos.append(wb*cur.zf+(1-wb)*cur.za)
    oos=pd.concat(oos); Y=W.loc[oos.index,h]
    sel={'공포탐욕만':W.zf,'AAII만':W.za,'반반':.5*W.zf+.5*W.za}
    print('걷는 검증(2015~): 해마다 고른 공포탐욕 비율',picks)
    for nm,s in list(sel.items())+[('걷는 검증 섞기',oos)]:
        s=s[oos.index]; v,t=nonov(s,Y,st)
        print(f'  {nm:10s} IC {ic(s,Y):+.3f} (겹침 없는 표본 IC {v:+.3f}, t {t:+.2f}) 극단 5분위 차 {qspread(s,Y):+.2f}%p')
    res[h]=dict(best=best[0],picks=picks)
# 둘 다 공포일 때(각각 보기 규칙): 둘 다 z<-1
for nm,m in (('둘 다 공포(z<-1)',(W.zf<-1)&(W.za<-1)),('공포탐욕만 공포',(W.zf<-1)&~(W.za<-1)),('AAII만 공포',~(W.zf<-1)&(W.za<-1)),('둘 다 탐욕(z>1)',(W.zf>1)&(W.za>1)),('전체',W.zf==W.zf)):
    x=W[m]; print(f'{nm:14s} {len(x):4d}주  4주 평균 {x.f4.mean()*100:+.2f}% 오름 {(x.f4>0).mean()*100:.0f}% | 13주 {x.f13.mean()*100:+.2f}% | 한 달 안 -5% 넘게 빠짐 {(x.dd<-.05).mean()*100:.0f}%')
W.to_csv('/tmp/bt/weekly.csv')
