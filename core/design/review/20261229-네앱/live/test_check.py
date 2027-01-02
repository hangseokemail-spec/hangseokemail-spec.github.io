import json, unittest
from copy import deepcopy
from pathlib import Path
from check import look

D = {i['t']: i for i in json.loads((Path(__file__).parent / 'data.json').read_text())['items']}


def broken(t, f):
    it = deepcopy(D[t])
    f(it)
    return look(it)


class T(unittest.TestCase):
    def test_now(self):
        self.assertEqual([look(i) for i in D.values()], [[]] * 5)

    def test_examples(self):
        for f in Path(__file__).parent.glob('예시-*.json'):
            for i in json.loads(f.read_text())['items']:
                self.assertEqual(look(i), [], f'{f.name} {i["name"]}')

    def test_broken(self):
        for t, f in [
            ('MU', lambda i: i.update(chart=[i['chart'], i['chart']])),                       # 그림이 둘
            ('RY', lambda i: i['chart'].update(proves=['연간 최대 이익'])),                    # 다른 마디를 그림
            ('RY', lambda i: i.update(stat=None)),                                             # 받치지 않은 마디
            ('MU', lambda i: i['chart']['values'].__setitem__(-1, 500)),                       # 말은 최대, 그림은 줄어듦
            ('AVGO', lambda i: i['chart']['values'].__setitem__(2, None)),                     # 빈 분기
            ('AVGO', lambda i: (i['chart']['values'].pop(3), i['chart']['months'].pop(3))),    # 빠진 분기
            ('MU', lambda i: i['stat'].update(arrow=False)),                                   # 부호 없는 내림
            ('COST', lambda i: i['next'].update(what='지금 매수할지')),                         # 투자 의견
            ('COST', lambda i: i['chart']['rows'].reverse()),
            ('ORCL', lambda i: i.update(numbers=[])),
            ('MU', lambda i: i['numbers'].pop(0)),                                             # 큰 숫자의 출처가 없음
            ('MU', lambda i: i['numbers'][0].update(value='3% 넘게')),                          # 창의 말이 카드와 다름
            ('RY', lambda i: i['numbers'][0].update(what='_한 해 순이익')),                     # 밑줄 글자
            ('ORCL', lambda i: i['chart']['down'].__setitem__(0, 0.7)),                        # 이름만 있고 막대가 없는 분기
        ]:
            self.assertTrue(broken(t, f), t)
        self.assertTrue(look({**X, 'chart': {**X['chart'], 'to': 1}}))
        for gone in ('3상 통과', '27년 상반기', '−2억 달러', '3월 확인'):
            self.assertTrue(look({**X, 'numbers': [n for n in X['numbers'] if n['value'] != gone]}), gone)


X = json.loads((Path(__file__).parent / '예시-3곳-임상.json').read_text())['items'][0]


if __name__ == '__main__':
    unittest.main()
