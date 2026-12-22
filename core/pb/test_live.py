"""장중 계산(pb/live.js)이 원래의 파이썬 규칙과 같은 답을 내는지 S&P 500 회사 모두에 여러 값을 넣어 견준다. python3 core/pb/test_live.py"""
import json
import os
import subprocess
import unittest

import live
import rules as R
import score as S
import watch

STEP = (.8, .93, .97, .99, 1, 1.004, 1.02, 1.06, 1.2)
RUN = """const L = require(process.argv[1]), I = JSON.parse(require('fs').readFileSync(0));
console.log(JSON.stringify(I.map(([J, q, p]) => { const t = L.tech(q[0], p, J), f = L.fund(q[1], p); return [t.state, t.buy, t.sell, t.line, f.entry, f.holder, f.buy, f.sell, f.er] })))"""


def js(code, data):
    return json.loads(subprocess.run(['node', '-e', code, os.path.join(live.HUB, 'pb', 'live.js')], input=json.dumps(data), capture_output=True, text=True, check=True).stdout)


def whole(c, p, state0, days0):
    """오늘 값을 붙인 일봉 전체로 ta 앱의 규칙을 처음부터 다시 돌린 답"""
    x = c + [p]
    st = R.states(x)[-1]
    st = 'wait' if st == R.EDGE else st
    line, vol = R.next_day_levels(x)['sell'], R.vol60(x)
    b, s = S.parts(st, p / line - 1, vol, (days0 if state0 == 'avoid' else 0) + 1 if st == 'avoid' else 0)
    return st, S.total(b), S.total(s), line


class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.J, cls.odd = live.make()

    def test_board(self):
        self.assertEqual(self.odd, [], '점수판의 종가 답을 되살리지 못한 회사가 있다')

    def test_same_as_python(self):
        C = {t: live.read('ta', 'data', 't', t + '.json')['chart']['c'] for t in self.J['q']}
        asks = [(t, round(C[t][-1] * k, 4)) for t in C for k in STEP]
        got = js(RUN, [[self.J['ta'], self.J['q'][t], p] for t, p in asks])
        for (t, p), g in zip(asks, got):
            st, b, s, line = whole(C[t], p, *self.J['q'][t][0][1:3])
            self.assertEqual(g[0], st, (t, p))
            self.assertAlmostEqual(g[1], b, delta=.11, msg=(t, p))
            self.assertAlmostEqual(g[2], s, delta=.11, msg=(t, p))
            self.assertAlmostEqual(g[3] / line, 1, places=6)

    def test_fund_at_close(self):
        G = {r['t']: r for r in live.read('fund', 'index.json')['rows']}
        T = list(self.J['q'])
        for t, g in zip(T, js(RUN, [[self.J['ta'], self.J['q'][t], self.J['q'][t][1][0][0][0] and G[t]['price']] for t in T])):
            self.assertEqual((g[4], g[5]), (G[t]['entry'], G[t]['holder']), t)
            self.assertAlmostEqual(g[6], G[t]['sb'], delta=.5, msg=t)
            self.assertAlmostEqual(g[7], G[t]['ss'], delta=.5, msg=t)
            self.assertAlmostEqual(g[8], G[t]['er'], delta=1e-4, msg=t)

    def test_reach(self):
        A = [(g, v) for g in (-.3, -.05, -.001, .001, .02, .1, .6) for v in (.01, .02, .05)]
        got = js("const L=require(process.argv[1]),[J,A]=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(A.map(([g,v])=>L.reach(J,g,v))))", [self.J, A])
        for (g, v), x in zip(A, got):
            self.assertAlmostEqual(x, watch.reach(g, v), places=9)

    def test_kind(self):
        J = {'asof': '2026-12-21', 'next': '2026-12-22'}
        ask = [[101, 1, 1797949200, 100], [101, 1, 1797859800, 100], [101, 1, 1798122600, 100], [50, 1, 1797949200, 50], None]      # 뉴욕 12/22, 12/21, 12/24, 분할, 없음
        got = js("const L=require(process.argv[1]),[J,A]=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(A.map(v=>L.kind(J,[100],v))))", [J, ask])
        self.assertEqual(got, ['today', 'close', 'stale', 'odd', None])


if __name__ == '__main__':
    unittest.main()
