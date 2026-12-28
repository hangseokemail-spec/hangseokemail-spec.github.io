"""python3 core/design/desk/test_desk.py"""
import datetime as dt, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk


class Desk(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)

    def run_(self, *a):
        return desk.main([*a, '--box', self.t.name])

    def test_normal_needs_two(self):
        self.run_('open', 'x', '--app', '시험', '--size', '보통')
        self.assertEqual(self.run_('check', 'x'), 1)
        self.run_('judge', 'x', '--seat', '아스트라', '--result', '통과')
        self.assertEqual(self.run_('check', 'x'), 1)
        self.run_('judge', 'x', '--seat', '네온', '--result', '통과')
        self.assertEqual(self.run_('check', 'x'), 1)
        self.run_('team', 'x', '--result', '통과', '--by', '디자인팀 답장')
        self.assertEqual(self.run_('check', 'x'), 0)

    def test_team_needed_again_after_fix(self):
        self.run_('open', 'x', '--app', '시험', '--size', '작음')
        self.run_('judge', 'x', '--seat', '네온', '--result', '통과')
        self.run_('team', 'x', '--result', '반려', '--by', '디자인팀 답장', '--note', '제목이 약함')
        self.assertEqual(self.run_('check', 'x'), 1)
        self.run_('fixed', 'x')
        self.run_('judge', 'x', '--seat', '네온', '--result', '통과')
        self.assertEqual(self.run_('check', 'x'), 1)
        self.run_('team', 'x', '--result', '통과', '--by', '디자인팀 답장')
        self.assertEqual(self.run_('check', 'x'), 0)

    def test_reject_then_fix_needs_new_judgement(self):
        self.run_('open', 'x', '--app', '시험', '--size', '작음')
        self.run_('judge', 'x', '--seat', '아스트라', '--result', '반려', '--note', '글자 잘림')
        self.run_('judge', 'x', '--seat', '네온', '--result', '통과')
        self.assertEqual(self.run_('check', 'x'), 1)
        self.run_('fixed', 'x')
        self.assertEqual(self.run_('check', 'x'), 1)
        self.run_('judge', 'x', '--seat', '아스트라', '--result', '통과')
        self.run_('team', 'x', '--result', '통과', '--by', '디자인팀 답장')
        self.assertEqual(self.run_('check', 'x'), 0)

    def test_late_seats_get_different_next(self):
        self.run_('open', 'x', '--app', '시험', '--size', '큼')
        self.run_('ask', 'x', '--seat', '아스트라')
        self.run_('ask', 'x', '--seat', '뮤즈')
        d = desk.load(self.t.name, 'x')
        self.assertEqual(desk.late(d, desk.now()), [])
        got = desk.late(d, desk.now() + dt.timedelta(minutes=45))
        self.assertEqual([g[2] for g in got], ['네온', '오퍼스'])


if __name__ == '__main__':
    unittest.main()
