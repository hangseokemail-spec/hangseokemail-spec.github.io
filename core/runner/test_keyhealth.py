#!/usr/bin/env python3
"""python3 core/runner/test_keyhealth.py — 콘솔 월 상한은 ok가 아니라 blocked(다음 달 1일까지), 노선도에 '서버 AI 키 막힘' 한 줄"""
import datetime as dt
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'ops')]
import keyhealth as K  # noqa: E402
import fresh_map as F  # noqa: E402


def test_cap():
    msg = 'you have reached your specified api usage limits. you will regain access on 2027-01-01'
    assert K.month_cap(400, msg) and K.month_cap(429, 'spend limit reached') and not K.month_cap(400, 'bad request') and not K.month_cap(401, msg)
    assert K.next_month(dt.datetime(2026, 12, 25, 20, 0, tzinfo=K.KST)) == '2027-01-01T09:00+09:00'
    assert K.next_month(dt.datetime(2027, 1, 1, 5, 0, tzinfo=K.KST)) == '2027-01-01T09:00+09:00'
    assert K.next_month(dt.datetime(2027, 3, 31, 23, 0, tzinfo=K.KST)) == '2027-04-01T09:00+09:00'


def test_map():
    hub = tempfile.mkdtemp()
    os.makedirs(f'{hub}/core/ops')
    os.makedirs(f'{hub}/core/agents')
    t = dt.datetime(2026, 12, 25, 20, 0, tzinfo=F.KST) if hasattr(F, 'KST') else dt.datetime(2026, 12, 25, 20, 0, tzinfo=dt.timezone(dt.timedelta(hours=9)))
    kh = lambda a, b: json.dump({'keys': {'ANTHROPIC_API_KEY': {'status': a, 'until': '2027-01-01T00:00+09:00'}, 'ANTHROPIC_API_KEY_B': {'status': b, 'until': '2027-01-01T00:00+09:00'}}}, open(f'{hub}/core/ops/keyhealth.json', 'w'))  # noqa: E731
    kh('blocked', 'ok')
    assert F.key_down(hub, t) == []                                    # 하나만 막히면 다른 키가 받는다
    kh('blocked', 'blocked')
    r = F.key_down(hub, t)
    assert len(r) == 1 and r[0]['lv'] == '오늘' and r[0]['what'].startswith('서버 AI 키 막힘')
    kh('ok', 'ok')
    json.dump({'api_down': {'until': '2027-01-01T00:00+09:00', 'why': 't'}}, open(f'{hub}/core/agents/api_budget.json', 'w'))
    assert len(F.key_down(hub, t)) == 1 and F.key_down(hub, t.replace(year=2027, month=1, day=2)) == []


def test_gate():
    no = lambda w, r=None: [{'id': 'google', 'usable': False, 'note': w, 'resets': r}]  # noqa: E731
    assert K.gate_says(200, '', no('x'))['status'] == 'ok'
    r = K.gate_says(402, b'{}', no('회사에 걸어 둔 이달 한도를 다 썼다고 함', '2027-01-01'))
    assert (r['status'], r['until']) == ('blocked', '2027-01-01T09:00+09:00')
    assert K.gate_says(402, '', no('키가 무효라고 함'))['status'] == 'bad' and K.gate_says(402, '', no('통로 한도에 닿음'))['status'] == 'err' and K.gate_says(504, '', [])['status'] == 'err'


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
