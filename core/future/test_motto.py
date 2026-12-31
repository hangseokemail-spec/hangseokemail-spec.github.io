"""모토가 실제로 나가는 지시문에 들어가는지 확인한다 — python3 core/future/test_motto.py (AI를 부르지 않음)."""
import contextlib
import importlib
import io
import os
import re
import sys
import unittest
from unittest import mock

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
for d in ('tools', 'wealth', 'stance', 'radar', 'reports', 'seokonomy/tools'):
    sys.path.insert(0, os.path.join(HUB, 'core', d))
import motto  # noqa: E402


def text(p):
    with open(os.path.join(HUB, p), encoding='utf-8') as f:
        return f.read()


class Guide(unittest.TestCase):
    def test_each_app_has_its_own_question(self):
        self.assertEqual(len(set(motto.APPS.values())), len(motto.APPS))
        for a in motto.APPS:
            self.assertIn(motto.MARK, motto.guide(a))
            self.assertIn(motto.APPS[a], motto.guide(a))

    def test_unknown_app_changes_nothing(self):
        self.assertEqual(motto.guide('없는앱'), '')


class Prompts(unittest.TestCase):
    """지시문을 만드는 함수를 그대로 불러 나가는 글을 본다."""

    def has(self, app, s):
        self.assertIn(motto.guide(app).strip(), s)

    def test_stance_seats(self):
        S = importlib.import_module('stance')
        with mock.patch.object(S, 'material', return_value='재료'):
            for who in S.ROLE:
                self.has('stance', S.seat_prompt(who, {}))

    def test_ports_seats(self):
        P = importlib.import_module('ports_council')
        with mock.patch.object(P, 'compact', return_value={}):
            for who in P.SEAT_ROLE:
                self.has('ports', P.seat_prompt(who, {}))

    def test_wealth_members_and_merge(self):
        A = importlib.import_module('ask_api')
        self.has('wealth', A.motto_guide('wealth'))
        # 자체 시험이 가짜 AI로 위원 둘과 의장을 부른다 — 부를 때마다 모토를 읽어야 한다
        with mock.patch.object(A, 'motto_guide', side_effect=motto.guide) as g, contextlib.redirect_stdout(io.StringIO()):
            A.selftest()
        self.assertGreaterEqual(len(g.call_args_list), 7)      # 구독 셋과 의장, API 둘과 의장
        self.assertEqual({c.args for c in g.call_args_list}, {('wealth',)})
        src = text('core/wealth/ask_api.py')
        self.assertIn("\" + motto_guide('wealth') + '\\n\\n' + MEMBER_OUT", src)
        self.assertIn("MERGE_SYS + motto_guide('wealth')", src)

    def test_radar_week_and_month(self):
        src = text('core/radar/monthly.py')
        asks = re.findall(r"ask\(tier\('judge'\), (.*?SYS_(?:WEEK|MONTH))", src)
        self.assertEqual(len(asks), 4)
        self.assertTrue(all("motto.guide('radar')" in a for a in asks))
        self.has('radar', motto.guide('radar').strip() + importlib.import_module('monthly').SYS_WEEK)

    def test_reports_and_seokonomy(self):
        L, R = text('core/reports/lens.py'), text('core/seokonomy/tools/review_v3.py')
        self.assertEqual(L.count("motto.guide('reports')"), L.count('CA.call('))
        self.assertEqual(R.count("motto.guide('seokonomy')"), R.count('CA.call('))
        self.assertEqual(L.count('import claude_api as CA, motto'), 2)


class Docs(unittest.TestCase):
    def test_docs_point_to_motto_near_top(self):
        for name, p in motto.DOCS.items():
            head = '\n'.join(text(p).split('\n')[:40])
            self.assertIn('core/future/MOTTO.md', head, f'{name}: {p} 앞쪽에 모토 줄이 없음')

    def test_council_tasks_point_to_motto(self):
        for p in ('core/stance/stance.py', 'core/wealth/ports_council.py'):
            self.assertIn('먼저 `core/future/MOTTO.md`', text(p))


if __name__ == '__main__':
    unittest.main(verbosity=1)
