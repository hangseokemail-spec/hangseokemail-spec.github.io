exec(open('/tmp/an/c.py').read().split("row('v2(지금)'")[0])
import numpy as np
cfg2=json.loads(json.dumps(cfg)); cfg2['rotation']['universe']=[t for t in FULL if t not in {'USO','DBC','SLV','HYG'}]
P.BEAR_IN,P.BEAR_OUT=-0.20,-0.10
m=P.Model(cfg2,closed=closed); WL={}
orig=m.check
def ck(i,h):
    r=orig(i,h); WL[i]=dict(r[4]); return r
m.check=ck; m.bear(); m.run()
row('v2에서 원자재·하이일드만 뺌', m)
ks=[i for i in WL if m.D[i]>=d(2007,1,3)]
ne=np.array([sum(w for t,w in WL[i].items() if t in NONEQ) for i in ks]); b=m.BEAR[ks]
print(f"비주식 평시 평균 {ne[~b].mean()*100:.1f}% · 평시 비주식 0인 주 {np.mean(ne[~b]<1e-9)*100:.0f}% · 하락기 평균 {ne[b].mean()*100:.0f}%")
