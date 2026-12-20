#!/usr/bin/env python3
"""정시 칸 밀림 끌어올리기 시험(12/20 a-takeover) — python3 core/runner/test_cron_age.py → '통과 9' (네트워크 안 씀)"""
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
R.SERVER['cron_age_boost']['off']=True
assert not R.cron_aged({'late_ok_min':90}, now-dt.timedelta(minutes=80), now)
print('통과 9')
