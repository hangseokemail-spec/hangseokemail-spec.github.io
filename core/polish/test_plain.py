#!/usr/bin/env python3
"""말투 규칙·API 연결 시험 — python3 core/polish/test_plain.py (네트워크 없음)"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(HUB, 'core', 'tools')]
import claude_api as CA  # noqa: E402
import plain  # noqa: E402

n = 0


def ok(c, what):
    global n
    assert c, what
    n += 1


def lv(t):
    return [r['lv'] for r, _, _ in plain.scan_text(t)]


# 잡아야 할 글 · 잡으면 안 되는 글
for t in ('주가가 많이 움직이는 까닭을 봅니다', '파는 힘이 세다', '지금 값에 사도 된다', '업종 중간보다 낮다', '꼭대기에서 산 사람', '가장 많이 삼'):
    ok('막음' in lv(t), t)
for t in ('삼성전자 주가가 올랐다', '하원 문턱을 넘었다', '값을 입력하세요', '삼 분기 실적', '아직 매수하지 않음', '가격이 적당하다', '원천징수 세율은 15%다',
          '젠슨 황은 “Demand is off the charts” 까닭 없이'):
    ok('막음' not in lv(t) or '까닭' in t, t)
ok(not plain.scan_text("이유(까닭 ✗)를 쓴다. '까닭' 대신 '이유'"), '나쁜 예를 적은 지시문은 잡지 않는다')
ok(not plain.scan_text('버핏은 “그 값에 들어가 있는 까닭을 묻지 않는다”고 했다'), '큰따옴표 인용은 보지 않는다')

# API: 지시문에 기준이 붙고, 걸린 문장만 같은 모델이 고친다
os.environ.pop('PLAIN_OFF', None)
b = CA.build('m', ['너는 기자다. 한국어로 쓴다.'], ['x'])
ok('[말투 기준]' in b['system'][0]['text'] and len(b['system']) == 1, '기준 붙음')
ok('[말투 기준]' not in CA.build('m', ['Extract numbers.'], ['x'])['system'][0]['text'], '한국어 글이 아니면 안 붙음')
src = json.dumps({'a': '엔비디아가 3% 오른 까닭은 실적이다', 'b': '매수할 만하다'}, ensure_ascii=False)
S = ['한국어로 쓴다']
t, d = CA._plain_fix(src, S, lambda q: '[{"n":0,"after":"엔비디아가 3% 오른 이유는 실적이다"}]')
ok(json.loads(t) == {'a': '엔비디아가 3% 오른 이유는 실적이다', 'b': '매수할 만하다'} and len(d) == 1, '고침')
for bad in ('[{"n":0,"after":"엔비디아가 5% 오른 이유는 실적이다"}]', '[{"n":0,"after":"그 "이유"는"}]', '[{"n":9,"after":"x"}]', '모름', '', None):
    t, d = CA._plain_fix(src, S, lambda q, bad=bad: bad)
    ok(t == src and not d, f'잘못된 고침은 버린다: {bad}')


def boom(q):
    raise RuntimeError('끊김')


ok(CA._plain_fix(src, S, boom) == (src, []), '고침이 실패해도 원래 답')
CA._PLAIN = False
ok(CA._plain_fix(src, S, boom) == (src, []) and CA.build('m', ['한국어로'], ['x'])['system'][0]['text'] == '한국어로', '규칙 파일이 없어도 원래대로')
CA._PLAIN = None

# 목록 전체로 잰 잘못 잡는 비율 1% 아래
r = subprocess.run([sys.executable, os.path.join(HERE, 'learn.py'), 'test'], capture_output=True, text=True)
ok(r.returncode == 0, r.stdout + r.stderr)
print(f'통과 {n}')
