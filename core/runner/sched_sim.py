#!/usr/bin/env python3
"""실행기 차례 모의(12/24 금융 신선도): 그날 실행 기록의 감시·뒤잇기 도착과 작업표 정시 칸으로 큰 자리·작은 자리 두 개를 1분씩 돌려
옛 규칙(old)과 새 규칙(new — 고를 수 있음 owed,boost,boost2,rsv,rsv2)을 비교한다. 근사(아침 순서·잠금·중앙 걸린 시간만).
  python3 core/runner/sched_sim.py 2026-12-23 old
  python3 core/runner/sched_sim.py 2026-12-23 new owed,rsv2
"""
import json, sys, datetime as dt, statistics, collections, os
HUB=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, HUB+'/core/runner'); import runner as R
K=R.KST
day=dt.date.fromisoformat(sys.argv[1]); mode=sys.argv[2]   # old|new
OPT=set(sys.argv[3].split(',')) if len(sys.argv)>3 else {'owed','boost','rsv'}
J=json.load(open(HUB+'/core/runner/jobs.json')); R.SERVER.clear(); R.SERVER.update(J.get('server') or {})
if 'boost2' in OPT: R.SERVER['wait_boost']={'step_min':30,'cap':4}
jobs={a['name']:a for a in J['jobs'] if a.get('enabled',True) and a.get('where','server')!='cloud' and a.get('cmd')}
log=[json.loads(l) for l in open(HUB+'/core/ops/runner_log.jsonl') if l.strip()]
dur=collections.defaultdict(list)
for r in log:
    if r.get('status') in ('ok','skip','fail') and r.get('sec') is not None: dur[r['job']].append(r['sec'])
D={n:max(5,statistics.median(v)) for n,v in dur.items()}
t0=dt.datetime.combine(day,dt.time(),K); t1=t0+dt.timedelta(days=1)
arr=[]  # (time, job, why, slot)
for r in log:
    if r['why']!='cron' and r.get('status')!='missed':
        st=dt.datetime.fromisoformat(r['start'])
        if t0<=st<t1 and r['job'] in jobs: arr.append((st.replace(second=0,microsecond=0), r['job'], r['why']))
cs={n:[R.cron_parse(e) for e in a.get('cron') or []] for n,a in jobs.items() if not a.get('once')}
pend={}   # job -> dict(why, slot, at)
last_end={n:t0-dt.timedelta(hours=6) for n in jobs}
seat={'big':None,'light':None}  # (job, end, keys)
held=set(); rsv=None
lost=collections.Counter(); coal=collections.Counter(); delay=collections.defaultdict(list); wdelay=[]; slots_n=collections.Counter(); owed_n=collections.Counter()
ai=0; arr.sort()
def keys(n): return set(R.repo_keys(jobs[n]))
t=t0
while t<t1:
    for s,v in list(seat.items()):
        if v and v[1]<=t:
            held-=v[2]; last_end[v[0]]=t; seat[s]=None
    while ai<len(arr) and arr[ai][0]<=t:
        _,n,w=arr[ai]; ai+=1
        if n not in pend: pend[n]={'why':w,'slot':None,'at':t}
    for n,c in cs.items():
        if any(R.cron_match(x,t) for x in c):
            slots_n[n]+=1
            p=pend.get(n)
            if p and p['why']=='cron':
                coal[n]+=1   # 앞 칸이 아직 못 돎 → 새 칸이 덮음(옛 칸 사라짐)
            pend[n]={'why':'cron','slot':t,'at':t}
    # 창 지난 cron
    for n,p in list(pend.items()):
        if p['why']!='cron': continue
        a=jobs[n]; lim=a.get('late_ok_min',90)
        if a.get('daily'): exp = dt.datetime.combine(p['slot'].date()+dt.timedelta(days=1),dt.time(),K)
        else: exp = p['slot']+dt.timedelta(minutes=lim)
        if mode=='new' and 'owed' in OPT and not a.get('late_never'): exp=max(exp,p['slot']+dt.timedelta(hours=8))
        st_=a.get('starve_min')
        if st_ and (t-last_end[n]).total_seconds()>st_*60: exp=max(exp,p['slot']+dt.timedelta(hours=48))
        if t>exp: lost[n]+=1; del pend[n]
    for sname in ('big','light'):
        if seat[sname]: continue
        cands=[]
        for n,p in pend.items():
            a=jobs[n]
            if sname=='light' and not R.is_light(a): continue
            mr=R.morning_rank(t,n)
            sv=-1 if (a.get('starve_min') and (t-last_end[n]).total_seconds()>a['starve_min']*60) else (0 if p['why']!='cron' or R.cron_aged(a,p['slot'],t) else 1)
            pr=a.get('priority',0)
            if mode=='new' and ('boost' in OPT or 'boost2' in OPT): pr+=R.wait_boost((p['why'],p['slot'],[]),{'pending':{'at':p['at'].isoformat()}},t)
            cands.append((mr,sv,-pr,p['slot'].isoformat() if p['slot'] else '',n))
        cands.sort()
        if mode=='new' and rsv and (rsv[0] not in pend or (t-rsv[2]).total_seconds()>1800): rsv=None
        for c in cands:
            n=c[4]; k=keys(n)
            if mode=='new' and rsv and rsv[0]!=n and k&rsv[1]: continue
            running={v[0] for v in seat.values() if v}
            if n in running: continue
            if k&held:
                if mode=='new' and ('rsv' in OPT or 'rsv2' in OPT) and not rsv:
                    p=pend[n]; w=(t-p['slot']).total_seconds()/60 if p['slot'] else 0
                    if c[1]<0 or ('rsv' in OPT and w>=20) or ('rsv2' in OPT and w>=90): rsv=(n,k,t)
                continue
            p=pend.pop(n)
            if rsv and rsv[0]==n: rsv=None
            if p['why']=='cron': delay[n].append((t-p['slot']).total_seconds()/60)
            else: wdelay.append((t-p['at']).total_seconds()/60)
            seat[sname]=(n,t+dt.timedelta(seconds=D.get(n,30)+15),k); held|=k
            break
    t+=dt.timedelta(minutes=1)
for n,p in pend.items():
    if p['why']=='cron': owed_n[n]+=1
tl=sum(lost.values()); ts=sum(slots_n.values())
dl=[x for v in delay.values() for x in v]
print(f"{day} {mode} {sorted(OPT) if mode=='new' else ''}: 정시 칸 {ts} · 창 지나 사라짐 {tl} · 다음 칸에 덮임 {sum(coal.values())} · 하루 끝 못 돎 {sum(owed_n.values())} · 정시 지연 중앙 {statistics.median(dl):.0f}분 90%={sorted(dl)[int(len(dl)*.9)]:.0f}분 · 감시 지연 중앙 {statistics.median(wdelay):.0f}분 90%={sorted(wdelay)[int(len(wdelay)*.9)]:.0f}분 최대 {max(wdelay):.0f}")
bad=sorted(((max(v),n) for n,v in delay.items() if v and max(v)>180),reverse=True); print('  3시간 넘게 밀린 작업',len(bad),[f'{n}:{x:.0f}' for x,n in bad[:8]])
for n in ['brain-use-check','brain-pack-research','research-hub','wealth-port-evidence','top100-earn-watch','fresh-ready','tg-getfeed-pdf','report-pick','core-reports','flow-check','prices-daily','brief-lock']:
    if n in jobs: print(f"  {n}: 칸 {slots_n[n]} 사라짐 {lost[n]} 지연 {[round(x) for x in delay[n]][:6]}")
