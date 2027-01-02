"""close_overdue의 wait_min: 적은 만큼 기다리고, 없으면 예전대로 시한+10분에 닫고, 하루 넘으면 늘 닫는다.
    python3 core/agents/tasks/test_wait_min.py"""
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R  # noqa: E402

NOW = dt.datetime(2027, 1, 1, 20, 30, tzinfo=dt.timezone(dt.timedelta(hours=9)))


def closed(hours, **kw):
    with tempfile.TemporaryDirectory() as d:
        R.REQ, R.OUT = os.path.join(d, 'req'), os.path.join(d, 'out')
        os.makedirs(R.REQ), os.makedirs(R.OUT)
        R.now, R.push_now = (lambda: NOW), (lambda m: None)
        r = {'id': 'x', 'to': ['gpt'], 'timeout_min': 25, 'made': (NOW - dt.timedelta(hours=hours)).isoformat(), **kw}
        with open(os.path.join(R.REQ, 'x.json'), 'w', encoding='utf-8') as f:
            json.dump(r, f)
        return R.close_overdue()


assert closed(1) == ['x.gpt']
assert closed(1, wait_min=1380) == []
assert closed(1, wait_min='글자') == ['x.gpt']
assert closed(25, wait_min=5000) == ['x.gpt']
print('통과 4')
