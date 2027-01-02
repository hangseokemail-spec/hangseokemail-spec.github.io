"""지난 글을 고르고, 옛 숫자가 지금 값으로 새지 않는지 작은 자료로 확인한다. python3 core/radar/call_key_test.py"""
import json
import os
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import call_key as K

sys.path.append(os.path.join(os.path.dirname(K.HERE), 'search'))


def row(doc, day, body, part=0):
    return NS(doc=doc, part=part, day=day, title=doc, tickers='AAA', body=body, text=lambda: body)


rows = [row('card:q1', '2026-03-01', '총마진 40%'), row('card:q2', '2026-06-01', '데이터센터 매출 $5.0B'), row('card:q2', '2026-06-01', '설비투자 $900M', 1),
        row('card:q3', '2026-09-01', '이번 카드'), row('brief:x', '2026-09-02', '나중 글'), row('brief:y', '2026-05-01', '총마진 전망 이야기')]
rows += [row(f'brief:z{i}', '2026-04-01', '날씨 이야기') for i in range(9)] + [row('brief:m', '2026-04-02', '총마진 전망이 핵심이다')]
c = {'call_date': '2026-09-01', 'guide': [{'item': '총마진 전망'}], 'changed': []}
got = K.past(rows, 'AAA', c).split('\n')
assert got[1].startswith('- 2026-06-01 card:q2(바로 앞 카드)') and '$5.0B' in got[1] and '$900M' in got[1]      # 바로 앞 카드는 조각을 모두
assert not any(w in x for x in got for w in ('이번 카드', '나중 글', '날씨'))                                  # 이 콜, 그 뒤 글, 겹치는 말이 없는 글은 넣지 않는다
many = rows + [row(f'brief:k{i}', '2026-04-03', '총마진 전망') for i in range(9)]
assert len(K.past(many, 'AAA', c).split('\n')) == 1 + K.PAST                                               # 많아도 다섯 편까지
assert 'brief:m' in '\n'.join(got) and 'card:q1' in '\n'.join(got)
assert K.past([], 'AAA', c) == '' and K.past(rows[3:5], 'AAA', c) == ''

now, old = '매출 $7.0B, 다음 분기 매출 $8.0B, 총마진 45%', '- 앞 카드: 매출 $5.0B'
d = {'head': '회사 A의 매출이 $7.0B로 늘었다', 'points': [
    {'t': '매출', 'n': {'lab': '분기 매출', 'was': '$5.0B', 'was_at': '6월 분기', 'now': '$7.0B', 'now_at': '9월 분기'},
     'x': '매출은 직전 분기 $5.0B에서 $7.0B로 늘었다', 'so': '이익이 늘어난다', 'tone': 'up'}] * 4,
    'ask': [{'who': '', 'q': '수요가 이어지는가를 물었다', 'a': '이어진다고 본다', 'dodge': False}] * 3, 'changed': ['매출이 앞 분기 $5.0B보다 늘었다'], 'watch': ['다음 분기 매출 $8.0B']}
assert K.faults(d, now, old) == [], K.faults(d, now, old)
assert any('$5.0B' in w or '없는 숫자' in w for _, w in K.faults(d, now))                                    # 지난 글이 없으면 예전처럼 막는다


def broken(f):
    x = json.loads(json.dumps(d))
    f(x)
    return {at for at, w in K.faults(x, now, old) if '없는' in w and '숫자' in w}


assert broken(lambda x: x['points'][0]['n'].update(now='$5.0B')) == {'points.0.n'}                            # 옛 값을 지금 값 칸에 쓰면 막는다
assert broken(lambda x: x['watch'].__setitem__(0, '다음 분기 매출 $5.0B')) == {'watch.0'}
assert broken(lambda x: x['points'][1].update(so='이익이 $5.0B로 늘어난다')) == {'points.1.so'}
assert broken(lambda x: x['points'][1].update(x='매출은 $5.0B를 기록했다')) == {'points.1.x'}                    # 견주는 말이 없으면 문장에서도 막는다
print('통과')
