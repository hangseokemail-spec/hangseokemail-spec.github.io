#!/usr/bin/env python3
"""python3 core/ops/test_brief_days.py — 미국장이 쉰 다음 날의 브리프를 늦음, 빠짐으로 세지 않는다(12/26 헛경보). 해가 바뀌어도 판을 찾는다."""
import datetime as dt
import json
import os
import sys
import tempfile

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(HUB, 'core', 'ops'), os.path.join(HUB, 'core', 'tools')]
import depth_check as D  # noqa: E402
import fresh_map as F  # noqa: E402

for now, want in (((2026, 12, 26, 21, 33), '2026-12-25'), ((2026, 12, 29, 9, 0), '2026-12-29'), ((2026, 12, 29, 8, 0), '2026-12-25'),
                  ((2027, 1, 2, 9, 0), '2027-01-01'), ((2027, 1, 5, 9, 0), '2027-01-05')):
    assert str(F.brief_expected(dt.datetime(*now, tzinfo=F.KST))) == want, (now, want, F.brief_expected(dt.datetime(*now, tzinfo=F.KST)))

H = tempfile.mkdtemp()
os.makedirs(os.path.join(H, 'core/brief/editions'))
for d in ('2026-12-24', '2026-12-25', '2026-12-29', '2026-12-30', '2027-01-01'):          # 12/31이 빠짐. 12/26과 1/2는 휴장 다음 날
    json.dump({}, open(os.path.join(H, 'core/brief/editions', d + '.json'), 'w'))
out = []
try:
    D.stack(H, H, dt.datetime(2027, 1, 2, 18, 0, tzinfo=D.KST), out, {})
except Exception as e:  # 뒤쪽 점검은 이 시험의 몫이 아니다
    print('뒤쪽 점검은 자료가 없어 멈춤:', type(e).__name__)
got = [str(x) for x in out if 'stack:brief' in str(x)]
assert len(got) == 1 and '2026-12-31' in got[0] and '2026-12-26' not in got[0] and '2027-01-02' not in got[0], got
print('통과')
