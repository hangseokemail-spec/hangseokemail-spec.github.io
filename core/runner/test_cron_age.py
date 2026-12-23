#!/usr/bin/env python3
"""정시 칸 밀림 끌어올리기 시험(12/20 a-takeover) — python3 core/runner/test_cron_age.py → '통과 19' (네트워크 안 씀)"""
import os
import sys,datetime as dt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import runner as R
K=R.KST; now=dt.datetime(2026,12,20,10,0,tzinfo=K)
R.SERVER.clear()
assert not R.cron_aged({'late_ok_min':90}, now-dt.timedelta(minutes=80), now)  # 꺼져 있으면 예전대로
R.SERVER['cron_age_boost']={'frac':0.5,'min_min':10,'max_min':240}
assert R.cron_aged({'late_ok_min':90}, now-dt.timedelta(minutes=46), now)
assert not R.cron_aged({'late_ok_min':90}, now-dt.timedelta(minutes=40), now)
assert not R.cron_aged({'late_ok_min':4}, now-dt.timedelta(minutes=5), now)   # */2 작업은 10분 바닥
assert R.cron_aged({'late_ok_min':4}, now-dt.timedelta(minutes=11), now)
assert not R.cron_aged({'late_ok_min':720}, now-dt.timedelta(minutes=200), now)  # 상한 240
assert R.cron_aged({'late_ok_min':720}, now-dt.timedelta(minutes=241), now)
assert not R.cron_aged({}, None, now)
assert R.cron_aged({'late_ok_min':None}, now-dt.timedelta(minutes=46), now)  # null = 기본 90
assert not R.cron_aged({'late_ok_min':'x'}, now-dt.timedelta(minutes=500), now)  # 잘못된 값은 예외 없이 False
assert R.cron_aged({'late_ok_min':90}, (now-dt.timedelta(minutes=50)).replace(tzinfo=None), now)  # 시간대 없는 칸 = KST
R.SERVER['cron_age_boost']['frac']=None
assert not R.cron_aged({'late_ok_min':90}, now-dt.timedelta(minutes=80), now)
R.SERVER['cron_age_boost']['frac']=0.5
R.SERVER['cron_age_boost']['off']=True
assert not R.cron_aged({'late_ok_min':90}, now-dt.timedelta(minutes=80), now)
# 굶은 작업의 사라진 칸 줍기(12/23)
now=dt.datetime(2026,12,23,13,0,tzinfo=K); iso=lambda *t: dt.datetime(2026,12,*t,tzinfo=K).isoformat()
job={'name':'t','cron':['45 6 * * *'],'late_ok_min':180}
js={'last_end':iso(22,7,0),'last_slot':iso(22,6,45)}
assert R.cron_due(job, js, now) is None                                   # starve_min이 없으면 예전대로 사라짐
job['starve_min']=1500
r=R.cron_due(job, js, now); assert r and r[1].isoformat()==iso(23,6,45)   # 창(09:45)이 지났어도 줍는다
assert R.cron_due(job, dict(js,last_end=iso(23,7,0),last_slot=iso(23,6,45)), now) is None   # 돌았으면 끝
assert R.cron_due(job, dict(js,last_slot=iso(23,6,45)), now) is None      # 그 칸을 이미 시작했으면(죽었어도) 되풀이하지 않음
assert R.cron_due(dict(job,cron=['45 6 * * 1']), js, now) is None         # 그 사이에 칸이 없으면 만들지 않음
assert R.cron_due(job, {'init':iso(22,9,0),'last_slot':iso(22,9,0)}, now) and R.cron_due(job, dict(js,last_end='x'), now) is None
print('통과 19')
