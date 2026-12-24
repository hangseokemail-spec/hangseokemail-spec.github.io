import sys; sys.argv=['x']
exec(open('/tmp/an/c.py').read().split("row('v2(지금)'")[0])
import itertools
BO={'TLT','IEF','LQD','TIP'}
res=[]
for safe_n,safe in [('채권만',BO),('채권·금',SAFE)]:
  for bi,lag in itertools.product((-0.20,-0.22,-0.25),(0,10,20)):
    m=mk(lag,bi,-0.10,safe); a,b=st(m,d(2007,1,3)); res.append((safe_n,bi,lag,a,b)); print(safe_n,bi,lag,f"{a:.1f}/{b:.1f}",flush=True)
