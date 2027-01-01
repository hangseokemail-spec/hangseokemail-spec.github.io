"""python3 core/daily/test_settle.py: 날짜가 오면 묻고, 답을 받아 적고, 늦음과 고침이 이어진다."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settle as S, ask as A
WAY = {'facts': [{'s': 'a', 'k': '확정', 'src': 'https://a'}, {'s': 'b', 'k': '보도', 'src': 'https://b'}, {'s': 'c', 'k': '말', 'src': 'https://c'}],
       'links': ['a라서 b'], 'weak': 'b', 'dir': '방향', 'alt': '다른 설명', 'signs': [{'by': '2027-02-28', 'watch': '매출', 'keep': '10 이상', 'cut': '5 아래'}]}


def put(d, name, rs):
    with open(f'{d}/daily/{name}', 'w', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rs)


def ans(d, key, k, got, src=('https://x',), num='7'):
    with open(f'{d}/daily/ask/견줌-{key}-{k}.답.md', 'w', encoding='utf-8') as f:
        f.write('설명\n' + json.dumps({'got': got, 'num': num, 'why': 'w', 'src': list(src)}, ensure_ascii=False) + '\n')


with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/daily/ask')
    assert S.due(d, '2027-03-01') == [] and S.check(d) == []           # 빈 장부
    put(d, '글.jsonl', [{'no': 'n1', 'ed': '2027-01-02', 'title': '글', 'way': WAY}, {'no': 'n2', 'ed': '2027-01-02', 'check': None}])
    put(d, '예측.jsonl', [{'id': 'p1', 'say': 's', 'watch': 'w', 'due': '2027-03-10', 'wrong_if': 'x'}])
    assert S.check(d) == []
    assert S.ask(d, '2027-02-28') == []                                 # 그날은 아직
    assert S.ask(d, '2027-03-01') == ['n1-1'] and S.ask(d, '2027-03-01') == []
    assert S.take(d, '2027-03-01') == 0                                 # 답이 오기 전
    ans(d, 'n1-1', 1, '맞음', src=())                                    # 근거 주소 없는 답은 안 받음
    assert S.take(d, '2027-03-01') == 0 and S.ask(d, '2027-03-05') == []
    assert S.ask(d, '2027-03-08') == ['n1-1']
    ans(d, 'n1-1', 2, '늦음')
    assert S.take(d, '2027-03-08') == 1 and S.take(d, '2027-03-08') == 0
    assert [r['key'] for r, _ in S.todo(d)] == ['n1-1']
    S.add(d, {'t': '늦춤', 'key': 'n1-1', 'at': '2027-03-08', 'by': '2027-05-01', 'why': ''})
    assert S.todo(d) == []
    assert S.ask(d, '2027-05-02') == ['p1', 'n1-1-늦춤']
    ans(d, 'n1-1-늦춤', 1, '늦음')
    S.take(d, '2027-05-02')
    assert S.log(d)[-1]['got'] == '끊어짐'                               # 두 번째 늦음
    S.add(d, {'t': '고침', 'key': 'n1-1-늦춤', 'no': 'n1', 'at': '2027-05-02', 'why': '', 'way': dict(WAY, signs=[dict(WAY['signs'][0], by='2027-08-01')])})
    assert S.todo(d) == [] and S.check(d) == []
    new = S.ask(d, '2027-08-02'); assert len(new) == 1 and '고침' in new[0], new
    for k, day in ((1, '2027-05-09'), (2, '2027-05-16'), (3, '')):        # 못함 두 줄이면 다시, 세 번이면 자료 없음으로 닫음
        open(f'{d}/daily/ask/견줌-p1-{k}.못함.txt', 'w').write('a\nb\n')
        S.take(d, '2027-06-01')
        if day: assert 'p1' in S.ask(d, day)
    assert S.log(d)[-1]['key'] == 'p1' and S.log(d)[-1]['got'] == '자료 없음'
    bad = dict(WAY, weak='', facts=WAY['facts'][:2], signs=[dict(WAY['signs'][0], by='2028-02-01')])
    put(d, '글.jsonl', [{'no': 'n3', 'ed': '2027-01-02', 'way': bad}])
    assert len(S.check(d)) == 3, S.check(d)

with tempfile.TemporaryDirectory() as d:                                 # 서버 회차 하나: 묻고, 답 받고, 적는다
    os.makedirs(d + '/daily/ask')
    put(d, '예측.jsonl', [{'id': 'p1', 'say': 's', 'watch': 'w', 'due': '2026-01-01', 'wrong_if': 'x'}])
    A.tell = lambda b='': None
    A.asked = lambda led, b: 0
    assert A.main(d, todo=True) == 1

    class P:
        def __init__(s, b, flip): ans(d, 'p1', 1, '맞음')
        def poll(s): return 0
    A.main(d, run=P, nap=lambda n: None)
    assert S.log(d)[0]['got'] == '맞음' and A.main(d, todo=True) == 0
    # 잘못 적은 줄은 건너뛰고 나머지는 견준다. check는 그 줄을 알린다
    put(d, '글.jsonl', [{'no': 'n', 'way': {'signs': [{}]}}, {'no': 'm', 'check': {'by': '2월 중순', 'words': 'w'}}, {'no': 'k', 'view': '산다', 'check': {'by': '2026-01-01', 'words': 'w'}}])
    assert [x['key'] for x, _ in S.due(d)] == ['k'] and len(S.check(d)) == 4, S.check(d)
print('통과')
