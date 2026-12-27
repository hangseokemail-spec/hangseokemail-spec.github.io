import sys,json,math,datetime as dt
sys.path.insert(0,'core/factors/scout'); import fasttrack_20261225_2 as F
r=json.load(open('core/agents/tasks/out/20261227-gpt-건설지출-값.gpt.json'))['result']['pwr_first']['v']
S={s['id']:s for s in json.load(open('core/agents/tasks/out/20261226-gpt-새지표-과거값.gpt.json'))['result']['series']}
F.PX={t:F.px(t) for t in('GEV','ETN','PWR','VST','NRG')}
ms=sorted(r); now=dict(S['TLPWRCONS']['values'])
rel=[dt.date.fromisoformat(r[m]['released'])+dt.timedelta(days=1) for m in ms]
import inspect; print(inspect.signature(F.run))
f=lambda v:(F.diff_k(v,3),F.diff_k(v,1))
a=F.run([math.log(r[m]['value']) for m in ms],rel,f,F.TARGETS['TLPWRCONS'],F.LAGS,True)
b=F.run([math.log(now[m]) for m in ms],rel,f,F.TARGETS['TLPWRCONS'],F.LAGS,True)
for n,x in(('첫',a),('고친',b)): print(n,x['p'],x['top']); print({k:(str(v)[:900]) for k,v in x.items() if k not in('p','top')})
import numpy as np
A=[math.log(r[ms[i]]['value']/r[ms[i-3]]['value']) for i in range(3,29)];B=[math.log(now[ms[i]]/now[ms[i-3]]) for i in range(3,29)]; print('석달변화 상관',np.corrcoef(A,B)[0,1], [round(100*(now[m]/r[m]['value']-1),1) for m in ms])
