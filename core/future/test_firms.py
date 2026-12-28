"""변화와 회사 잇기 시험 — python3 core/future/test_firms.py"""
import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import firms as F  # noqa: E402

SEAT = {'seat': '발전 설비', 'how': '터빈을 판다', 'keep': '주문이 밀려 있다', 'firms': [
    {'t': 'GEV', 'name': 'GE버노바', 'role': '주인', 'share': 40, 'share_at': '2026-09', 'src': ['https://www.gevernova.com/x'], 'against': '주문이 꺾일 수 있다'},
    {'t': 'XYZ', 'name': '옛 회사', 'role': '밀려남', 'share': None, 'src': ['https://x.com/y'], 'against': '버틸 수도 있다'}]}


class T(unittest.TestCase):
    def test_check(self):
        d = {'pieces': {'self-power': {'seats': [SEAT]}, 'humanoid': {'none': '아직 번 회사가 없다'}}}
        self.assertEqual(F.check(d, draft=True), [])
        self.assertEqual(len(F.check(d)), len(F.pieces()) - 2)
        for k, v in (('t', 'gev'), ('role', '좋음'), ('share', 140), ('share_at', None), ('src', []), ('against', '')):
            e = copy.deepcopy(d); e['pieces']['self-power']['seats'][0]['firms'][0][k] = v
            self.assertEqual(len(F.check(e, draft=True)), 1, k)
        self.assertTrue(F.check({'pieces': {'없는것': {'none': 'x'}, 'mrd': {}}}, draft=True))

    def test_of(self):
        L = tempfile.mkdtemp(); os.makedirs(f'{L}/future')
        self.assertEqual((F.of(L, 'GEV'), F.names(L)), ([], {}))
        json.dump({'pieces': {'self-power': {'seats': [SEAT]}, 'humanoid': {'seats': [SEAT]}}}, open(f'{L}/future/firms.json', 'w'))
        self.assertEqual({r['id'] for r in F.of(L, 'GEV')}, {'self-power', 'humanoid'})
        self.assertEqual({t: [r['id'] for r in v] for t, v in F.names(L).items()}, {'GEV': ['self-power']})   # 관심 없는 변화와 밀려나는 자리는 후보가 아니다


if __name__ == '__main__':
    unittest.main()
