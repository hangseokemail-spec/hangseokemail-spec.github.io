#!/usr/bin/env python3
"""누구나 여는 앱의 하루 상한(qa_api.OpenMeter) 시험 — 키·네트워크 없음.  python3 core/radar/open_meter_check.py"""
import os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qa_api as Q

bad = []


def ok(name, cond):
    print(('  ✓ ' if cond else '  ✗ ') + name)
    if not cond:
        bad.append(name)


with tempfile.TemporaryDirectory() as d:
    m = Q.OpenMeter(d)
    n = sum(1 for _ in range(35) if not m.take('stock', '1.1.1.1'))
    ok('Stock은 한 주소 30회에서 멈춤', n == 30)
    ok('같은 주소의 다른 앱도 함께 셈', '기기 몫' in m.take('chart', '1.1.1.1'))
    n = sum(1 for _ in range(110) if not m.take('bioinfo', '1.1.1.1'))
    ok('바이오인포는 다른 앱 몫과 따로, 한 주소에서 하루 몫 100회까지', n == 100)
    ok('다른 주소에서도 앱 하루 몫을 넘지 못함', '앱 공용 몫' in m.take('bioinfo', '2.2.2.2'))
    ok('Stock은 다른 주소에서 그대로 됨', m.take('stock', '2.2.2.2') == '')
    ok('다시 켜도 센 것이 남음', '앱 공용 몫' in Q.OpenMeter(d).take('bioinfo', '3.3.3.3'))
    ok('등록 안 된 앱은 받지 않음', m.take('nope', '9.9.9.9') != '')
LIMIT = '{"error":{"type":"invalid_request_error","message":"You have reached your specified API usage limits. You will regain access on 2027-01-01"}}'
ok('첫 키가 달 사용 한도에 닿으면 예비 키로 넘김', Q._switch_key(400, LIMIT))
ok('물음 모양이 틀린 400은 넘기지 않음', not Q._switch_key(400, '{"error":{"message":"max_tokens: required"}}'))
print('통과' if not bad else f'실패 {bad}')
sys.exit(1 if bad else 0)
