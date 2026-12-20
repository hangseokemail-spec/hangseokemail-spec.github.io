# 의장 시험 2: 점검일 위상(어느 요일·어느 날에 점검하나)에 따른 운 — 시작일을 F가지로 밀어 중앙값·최악으로 본다
import chair_verify as c, datetime as dt, numpy as np, json, sys
base=c.DATES.index(dt.date(2006,6,1)); i7=c.DATES.index(dt.date(2007,1,3)); OUT={}
def sweep(F,K,hr,axw=.6,cost=.0005):
  rows=[]
  for k in range(F):
    r,n,h=c.run(K=K,F=F,hold_rank=hr,axw=axw,start=c.DATES[base+k].isoformat(),drift=True,cost=cost)
    rows.append([c.st(r,a,z) for _,a,z in c.PER]+[(round(n[i7:].sum()/((c.N-i7)/252),1),0)])
  a=np.array(rows); key=f'F{F}·K{K}·유지{hr}·축{int(axw*100)}·비용{cost*100:.2f}%'
  o={nm:{'CAGR중앙':float(np.median(a[:,j,0])),'CAGR최소':float(a[:,j,0].min()),'낙폭중앙':float(np.median(a[:,j,1])),'낙폭최악':float(a[:,j,1].min())} for j,(nm,_,_) in enumerate(c.PER)}
  o['연바꿈']=float(np.median(a[:,-1,0])); OUT[key]=o
  print(key,' | '.join(f"{nm} {o[nm]['CAGR중앙']:.1f}({o[nm]['CAGR최소']:.1f})/{o[nm]['낙폭중앙']:.1f}({o[nm]['낙폭최악']:.1f})" for nm,_,_ in c.PER[:6]),'바꿈',o['연바꿈'])
for axw in (.5,.6,.7,.8,1.0): sweep(5,4,8,axw)
sweep(5,4,8,.6,.0015); sweep(5,4,8,.7,.0015)
sweep(10,4,8,.6); sweep(1,4,8,.6); sweep(5,6,12,.6); sweep(5,6,12,.7)
json.dump(OUT,open('chair_sweep.json','w'),ensure_ascii=False,indent=1)
