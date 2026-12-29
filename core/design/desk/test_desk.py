"""python3 core/design/desk/test_desk.py"""
import datetime as dt, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk, rules


class Desk(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)

        self.none = os.path.join(self.t.name, 'none.txt')     # 자리와 시한만 보는 시험은 빈 장부로
        rules.save({'rules': []}, self.none)

    def run_(self, *a, book=None):
        more = ['--field', '금융', '--say', '오늘 살 것이 없다'] if a[0] == 'open' else []
        return desk.main([*a, *more, '--box', self.t.name, '--rules', book or self.none])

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


BAD, OK = [{'k': '큰 빈칸', 'lv': '알림', 'a': '탭 성장'}], []


class Rules(Desk):
    """지적 장부. 진짜 rules.json으로 본다."""
    def gate(self, found, rid='빈칸', drop=0, **more):
        r = next(r for r in rules.load()['rules'] if r['id'] == rid)
        out = tempfile.mkdtemp(dir=self.t.name)
        for s in r['sizes'][drop:]:
            open(os.path.join(out, f'fund-chromium-{s}-' + ('탭0.jpg' if r['part'] == 'tabs' else '0003.jpg')), 'w').close()
        f = os.path.join(out, 'result.json')
        with open(f, 'w', encoding='utf-8') as h:
            json.dump({'infra': False, 'broken': 0, 'screens': 9, 'list': found, 'apps': {'fund': {}}, **more}, h)
        return f

    def start(self):
        self.run_('open', 'x', '--app', '저울', '--size', '작음', book=rules.FILE)
        self.run_('judge', 'x', '--seat', '네온', '--result', '통과')

    def mark(self, *a):
        return self.run_('mark', 'x', *a, book=rules.FILE)

    def test_seats_pass_but_rules_left(self):
        self.start()
        self.run_('team', 'x', '--result', '통과', '--by', '답장')
        self.assertIn('지적 장부 대조가 남음', desk.verdict(desk.load(self.t.name, 'x'))[1])
        self.assertEqual(self.run_('check', 'x'), 1)

    def test_all_rules_then_pass_and_blank_blocks(self):
        self.start()
        self.run_('team', 'x', '--result', '통과', '--by', '답장')
        self.mark('--rule', '빈칸', '--gate', self.gate(BAD))
        self.assertIn('걸림: 빈칸', desk.verdict(desk.load(self.t.name, 'x'))[1])
        for k in ('빈칸', '잘림'):
            self.mark('--rule', k, '--gate', self.gate(OK, k))
        for k in ('쉬운말', '전후', '심플함', '간결함', '설득'):
            self.mark('--rule', k, '--seat', '아스트라', '--answer', '예', '--proof', '본 자리')
        self.assertEqual(self.run_('check', 'x'), 0)
        self.run_('fixed', 'x', book=rules.FILE)              # 고치면 처음부터 다시
        self.assertEqual(self.run_('check', 'x'), 1)

    def test_off_switch(self):
        self.start()
        self.run_('team', 'x', '--result', '통과', '--by', '답장')
        self.assertEqual(self.run_('check', 'x'), 1)
        old, desk.OFF = desk.OFF, self.none
        self.addCleanup(setattr, desk, 'OFF', old)
        self.assertEqual(self.run_('check', 'x'), 0)

    def test_weak_proof_refused(self):
        self.start()
        old = self.gate(OK)
        os.utime(old, (1, 1))
        for a in (['--rule', '빈칸', '--gate', old], ['--rule', '빈칸', '--gate', self.gate(OK, drop=1)],
                  ['--rule', '빈칸', '--gate', self.gate(OK, broken=1)], ['--rule', '쉬운말', '--seat', '오퍼스', '--answer', '예', '--proof', '본 자리'],
                  ['--rule', '쉬운말', '--seat', '네온', '--answer', '예'], ['--rule', '빈칸', '--seat', '네온', '--answer', '예', '--proof', '눈으로 봄']):
            with self.assertRaises(SystemExit) as e:
                self.mark(*a)
            self.assertNotEqual(e.exception.code, 0, a)

    def test_again_needs_new_check(self):
        f = os.path.join(self.t.name, 'book.txt')
        rules.save(rules.load(), f)
        said = ['--said', '또 비었네', '--at', '2026-12-29 09:00', '--where', '브리프', '--why', '작은 창을 안 쟀음', '--file', f]
        with self.assertRaises(SystemExit):
            rules.main(['again', '빈칸', *said, '--check', next(r for r in rules.load(f)['rules'] if r['id'] == '빈칸')['check']])
        rules.main(['again', '빈칸', *said, '--check', '작은 창도 잰다'])
        self.assertEqual(rules.back(next(r for r in rules.load(f)['rules'] if r['id'] == '빈칸')), 1)

    def test_book_is_whole(self):
        for r in rules.load()['rules']:
            self.assertTrue(r['said'] and r['why'] and r['rule'] and r['check'], r['id'])
            self.assertIn(r['field'], rules.FIELDS)
            self.assertEqual(r['how'] == '기계', bool(r.get('kinds') and r.get('sizes') and r.get('part')), r['id'])


if __name__ == '__main__':
    unittest.main()
