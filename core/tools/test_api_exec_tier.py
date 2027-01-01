#!/usr/bin/env python3
"""유료 실행기는 가장 비싼 등급(top)을 쓰지 않고, 사용량 표는 그 달 상한을 보인다. python3 core/tools/test_api_exec_tier.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_exec as E  # noqa: E402
import ask_usage as U  # noqa: E402

assert [E.tier_of(f'# 일감\n- 모델: {t}\n') for t in ('top', 'judge', 'work')] == ['judge', 'judge', 'work']
assert E.tier_of('# 일감') == 'judge'


class CA:
    budget = staticmethod(lambda: {'buckets_usd': {'agent_exec': {'cap': 120, 'cap_month': {'2027-01': 60}}}})
    bucket_spent = staticmethod(lambda k, m: 30.0)
    rows = staticmethod(lambda m: [])


assert '$60 | 50%' in U.bucket_table(CA, '2027-01') and '$120 | 25%' in U.bucket_table(CA, '2027-02')
print('통과')
