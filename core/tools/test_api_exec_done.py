#!/usr/bin/env python3
"""api_exec.py: B가 끝내고 PR 합치기만 남은 일감(선점 이름에 '· 끝남')은 이어받지 않는다. python3 core/tools/test_api_exec_done.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_exec as A  # noqa: E402

A.lean, A.b_recent, A.b_limited, A.is_first = lambda: {}, lambda *a: False, lambda: False, lambda *a: False
sys.modules['api_down'] = type(sys)('api_down')
sys.modules['api_down'].live = lambda: False
for by, take in (('B 실행기 12:00 x', True), ('B 실행기 12:00 x · 끝남, 허브 PR #9', False)):
    A.claim_rec = lambda key, by=by: {'by': by, 'until': '2027-01-01T13:00+09:00'}
    assert bool(A.why_take('20270101-1217-A한도-order-exec', '- 할 때: 바로\n')) is take, by
print('통과 2')
