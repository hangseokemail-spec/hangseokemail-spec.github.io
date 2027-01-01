"""python3 core/magazine/test_research.py : AI와 인터넷 없이 흐름만 본다."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research as R

GOOD = {k: '글' for k in R.TEXT} | {'slot': '긴 글', 'worth': '약함', 'companies': [], 'unsure': [],
        'sources': [{'title': 'a', 'url': 'https://a.org/1', 'kind': '논문'}, {'title': 'b', 'url': 'https://dead.org/', 'kind': '기사'}, {'title': 'x', 'url': 'javascript:alert(1)'}]}
seen = []


def call(t, flip):
    seen.append((flip, t))
    return '```json\n' + json.dumps(GOOD) + '\n```', '아스트라 A' if flip else '아스트라2'


def opens(u): return 'dead' not in u


with tempfile.TemporaryDirectory() as d:
    put = lambda *its: R.save(d + '/magazine/in/items.json', {'items': list(its)})
    assert R.main(d, True) == 0                                   # 폴더가 아직 없어도 조용히
    a = {'id': 1, 'version': 1, 'at': '2', 'thought': '생각', 'parts': [{'role': 'source', 'text': '본문'}]}
    b = {'id': 2, 'version': 1, 'at': '1', 'parts': [{'role': 'file', 'text': 'p.png', 'body': '글자'}]}
    put(a, b)
    assert R.main(d, True) == 1 and [x['id'] for x in R.waiting(d)] == [2, 1]
    R.main(d, study=lambda it: R.study(it, call, opens))
    o = R.load(d + '/magazine/out/1.json')
    assert o['status'] == '조사 끝' and [s['url'] for s in o['sources']] == ['https://a.org/1']
    assert [f for f, _ in seen] == [False, True] * 2 and 'https://dead.org/' in seen[1][1] and '본문' in seen[2][1]
    assert R.main(d, True) == 0
    put(a | {'version': 2}, b)                                    # 「추가」로 덧붙이시면 다시
    assert [x['id'] for x in R.waiting(d)] == [1]

    def bad(it): raise ValueError('막힘')
    for n in range(R.MAX_FAIL):
        assert R.main(d, True) == 1
        R.main(d, study=bad)
        f = d + '/magazine/out/1.fail.json'
        if n < R.MAX_FAIL - 1:
            assert R.main(d, True) == 0 and R.load(d + '/magazine/out/1.json')['version'] == 1   # 쉬는 동안 앞 답은 그대로
            R.save(f, R.load(f) | {'ts': 0})
    assert R.load(d + '/magazine/out/1.json')['status'] == '조사 못 함' and R.main(d, True) == 0 and not os.path.exists(f)
for t in ('없음', '{"title": "a"}', json.dumps(GOOD | {'slot': '광고'})):
    try:
        R.parse(t)
    except ValueError:
        continue
    raise AssertionError(t)
try:
    R.path('/x', '../a'); raise AssertionError
except ValueError:
    pass
print('통과')
