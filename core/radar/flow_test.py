#!/usr/bin/env python3
"""실적 레이더 P0 고침(2026-12-20) 재발 시험 — 표준 라이브러리만, 임시 폴더만 씀(공개 파일·원장을 건드리지 않음).

  python3 core/radar/flow_test.py

다섯 가지가 다시 깨지면 여기서 먼저 걸린다:
  1 분기 오결합      2 숫자 확정 뒤 판정      3 근거 없는 '넘김'      4 공개 판정 차단      5 주가 반응(장 전 발표)
"""
import copy, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build, coverage, crosscheck, events, flow_check, stage0, v2_build as V  # noqa: E402
from rules import QWIN, svd_kind  # noqa: E402


def co_call(**kw):
    n = {'revenue': 100.0, 'rev_yoy': 20.0, 'rev_yoy_prev': 10.0, 'gm': 50.0, 'gm_chg_bp': 0, 'src': 'SEC XBRL', 'period_end': '2026-09-30'}
    c = {'ticker': 'AAA', 'ko': '가나다', 'status': 'reported', 'fq': 'FY2026Q3', 'call_date': '2026-10-28', 'chain': 'ai_infra', 'node': 'memory',
         'numbers': n, '_tone': {}, 'changed': [], 'guide': [], 'said_vs_done': [], 'reaction': {'d1': 3.0}}
    c.update(kw)
    return c


class Quarter(unittest.TestCase):
    def test_window(self):
        self.assertLessEqual(QWIN, 80)

    def test_prev_quarter_not_matched(self):   # ADBE: 12/09 콜, 야후에는 8/31 분기까지만 → 비움
        yf = {'q': [{'end': '2026-08-31', 'revenue': 1}, {'end': '2026-05-31', 'revenue': 1}]}
        self.assertIsNone(coverage.yf_quarter(yf, None, '2026-12-09'))
        yf['q'].insert(0, {'end': '2026-11-27', 'revenue': 2})
        self.assertEqual(coverage.yf_quarter(yf, None, '2026-12-09')['end'], '2026-11-27')

    def test_period_end_wins(self):
        yf = {'q': [{'end': '2026-11-30', 'revenue': 2}, {'end': '2026-08-31', 'revenue': 1}]}
        self.assertEqual(coverage.yf_quarter(yf, '2026-08-28', '2026-12-09')['end'], '2026-08-31')

    def test_sec_quarter(self):
        nums = {'X': {'quarters': [{'end': '2026-05-31'}, {'end': '2026-08-30'}]}}
        self.assertEqual(V.sec_quarter(nums, 'X', '2026-09-25')[0], 1)
        self.assertIsNone(V.sec_quarter(nums, 'X', '2026-12-10')[0])   # 102일 앞 분기는 이번 콜의 분기가 아님

    def test_coverage_writes_only_where_told(self):
        hub = tempfile.mkdtemp()
        os.makedirs(os.path.join(hub, 'core', 'radar')); os.makedirs(os.path.join(hub, 'radar'))
        out = {'companies': {'AAA': co_call()}}
        cov = os.path.join(tempfile.mkdtemp(), 'c.json')
        coverage.apply(out, hub, cov)
        self.assertTrue(os.path.exists(cov))
        self.assertFalse(os.path.exists(os.path.join(hub, 'radar', 'coverage.json')))


class Order(unittest.TestCase):
    def test_finalize_uses_final_numbers(self):
        c = co_call()
        c['verdict'] = V.verdict_of(c['numbers'], {}, [], [])           # 옛 순서: 판정 먼저
        c['signal'] = V.signal_of(c['numbers'], {}, 'memory')
        c['warnings'] = []
        c['numbers'].update(rev_yoy=5.0, inv_yoy=40.0)                   # 그 뒤 숫자가 바뀜(성장 둔화 + 재고 경고)
        out = {'companies': {'AAA': c}}
        self.assertTrue(V.consistency(out))                              # 어긋남을 잡아야 함
        sig = V.finalize(out, HERE + '/../..')
        self.assertEqual(V.consistency(out), [])
        self.assertIn('성장 느려짐', ' '.join(c['verdict']['why']))
        self.assertTrue(c['warnings'])
        self.assertEqual(c['signal']['state'], 'slow')
        self.assertEqual(sig['AAA']['q'], 'FY2026Q3')
        self.assertEqual(out['counts']['reported'], 1)
        self.assertEqual(c['reaction']['read'], V.reaction_read(c['verdict']['tag'], 3.0))

    def test_finalize_idempotent(self):
        out = {'companies': {'AAA': co_call(), 'BBB': co_call(ticker='BBB', card='code', verdict={'note': 'AI 0'})}}
        V.finalize(out, HERE + '/../..')
        a = json.dumps(out, ensure_ascii=False, sort_keys=True)
        V.finalize(out, HERE + '/../..')
        self.assertEqual(a, json.dumps(out, ensure_ascii=False, sort_keys=True))
        self.assertEqual(out['companies']['BBB']['verdict']['note'], 'AI 0')

    def test_consistency_catches_text_and_tag(self):   # 문장 속 숫자·태그·개수만 살짝 바뀌어도 잡아야 함
        out = {'companies': {'AAA': co_call()}}
        V.finalize(out, HERE + '/../..')
        self.assertEqual(V.consistency(out), [])
        c = out['companies']['AAA']
        keep = copy.deepcopy(c['verdict'])
        c['verdict']['line'] = c['verdict']['line'].replace('+20', '+41'); self.assertTrue(V.consistency(out)); c['verdict'] = copy.deepcopy(keep)
        c['verdict']['tag'] = 'bad'; self.assertTrue(V.consistency(out)); c['verdict'] = copy.deepcopy(keep)
        c['verdict']['why'] = list(keep['why']) + ['약속보다 잘함 1']; self.assertTrue(V.consistency(out)); c['verdict'] = copy.deepcopy(keep)
        out['counts']['bad'] = 9; self.assertTrue(V.consistency(out))

    def test_late_consensus_not_in_line(self):   # 발표 뒤에 받은 예상치는 문장에 쓰지 않는다(공개판에서 beat 칸은 지워지므로)
        import advanced
        b = {'rev': {'pct': 5.0}, 'eps': {'pct': 3.0}}
        on_time = co_call(beat=dict(b, cons_date='2026-10-27')); late = co_call(beat=dict(b, cons_date='2026-11-05'))
        v0 = V.judge_one('AAA', co_call())[0]
        self.assertIn('시장 예상', V.judge_one('AAA', on_time, advanced, None)[0]['line'])
        self.assertEqual(V.judge_one('AAA', late, advanced, None)[0]['line'], v0['line'])

    def test_updates_line_follows_current(self):   # 이미 기록된 '새로 들어온 분석' 줄도 지금 문장으로
        import datetime as D
        p = os.path.join(tempfile.mkdtemp(), 'u.json')
        c = co_call(verdict={'line': '옛 문장 — 지난 전망을 넘김'}, api_card={'made_at': '2026-10-29T08:00+09:00'})
        at = D.datetime(2026, 10, 29, 9, 0, tzinfo=D.timezone(D.timedelta(hours=9)))
        events.log_updates({'companies': {}}, {'companies': {'AAA': c}}, p, at)
        events.log_updates({'companies': {}}, {'companies': {'AAA': dict(c, ticker='AAA')}}, p, at)
        c2 = copy.deepcopy(c); c2['verdict']['line'] = '새 문장'
        events.log_updates({'companies': {'AAA': c}}, {'companies': {'AAA': c2}}, p, at + D.timedelta(days=1))
        ev = [e for e in json.load(open(p))['events'] if e['t'] == 'AAA' and e['kind'] == 'call']
        self.assertTrue(ev); self.assertEqual({e['line'] for e in ev}, {'새 문장'})
        c3 = copy.deepcopy(c2); c3.update(fq='FY2026Q4', call_date='2027-01-28'); c3['verdict']['line'] = '다음 분기 문장'
        events.log_updates({'companies': {'AAA': c2}}, {'companies': {'AAA': c3}}, p, at + D.timedelta(days=91))
        ev = {e['fq']: e['line'] for e in json.load(open(p))['events'] if e['t'] == 'AAA' and e['kind'] == 'call'}
        self.assertEqual(ev.get('FY2026Q3', '새 문장'), '새 문장'); self.assertEqual(ev['FY2026Q4'], '다음 분기 문장')   # 옛 분기 줄을 새 분기 문장으로 덮지 않음

    def test_legacy_without_tone_untouched(self):
        c = co_call(verdict={'tag': 'good', 'label': '좋아짐', 'line': '옛 문장', 'why': []})
        c.pop('_tone')
        V.finalize({'companies': {'AAA': c}}, HERE + '/../..')
        self.assertEqual(c['verdict']['line'], '옛 문장')

    def test_public_has_no_private_keys(self):
        pub = V.make_public({'companies': {'AAA': co_call()}})
        self.assertNotIn('_tone', pub['companies']['AAA'])


class Promise(unittest.TestCase):
    said = {'item': '3분기 매출', 'verdict': 'beat', 'src': 'model'}
    num = {'item': '3분기 매출', 'guided': '19', 'actual': 22, 'verdict': 'beat', 'src': 'code'}

    def test_kind(self):
        self.assertEqual(svd_kind(self.said), 'said')
        self.assertEqual(svd_kind(self.num), 'num')
        self.assertEqual(svd_kind(dict(self.num, actual=0)), 'num')       # 0은 정상값
        self.assertEqual(svd_kind(dict(self.num, guided='')), 'said')
        self.assertEqual(svd_kind(dict(self.num, src='model')), 'said')

    def test_verdict_ignores_said(self):
        v0 = {'tag': 'mixed', 'label': '섞임', 'line': '매출 +5%, 뚜렷하게 달라진 신호 없음', 'why': []}
        v = V.api_verdict(dict(v0), {'said_vs_done': [self.said], 'guide': [], 'changed': []})
        self.assertNotIn('넘김', v['line']); self.assertFalse(any('약속' in w for w in v['why']))
        v = V.api_verdict(dict(v0), {'said_vs_done': [self.num], 'guide': [], 'changed': []})
        self.assertIn('지난 전망을 넘김', v['line']); self.assertEqual(v['tag'], 'good')

    def test_handoff_only_num(self):
        c = co_call(said_vs_done=[self.said, self.num], verdict={'tag': 'good', 'label': '좋아짐', 'line': 'x', 'why': []})
        p = os.path.join(tempfile.mkdtemp(), 'h.json')
        events.handoff({'companies': {'AAA': c}}, p, days=99999)
        rows = json.load(open(p))['items'][0]['said_vs_done']
        self.assertEqual(len(rows), 1); self.assertEqual(rows[0]['actual'], 22)


class Leak(unittest.TestCase):
    def R(self):
        c = co_call(verdict={'tag': 'good', 'label': '좋아짐', 'line': '전망을 올림', 'why': ['전망 올림']}, reaction={'d1': 2.0, 'd5': 2.0, 'd5_partial': True, 'read': '좋게 받음'})
        return {'companies': {'AAA': c}, 'season_line': '1곳 중 …', 'counts': {'good': 1, 'bad': 0, 'reported': 1}}

    def test_strip_and_leaks(self):
        R = self.R()
        self.assertTrue(stage0.leaks(R))
        stage0.strip(R)
        self.assertEqual(stage0.leaks(R), [])

    def test_handoff_never_carries_verdict(self):   # 지우지 않은 자료가 들어와도 공개 묶음에는 판정이 없어야 함
        p = os.path.join(tempfile.mkdtemp(), 'h.json')
        events.handoff(self.R(), p, days=99999)
        h = json.load(open(p))
        self.assertEqual(stage0.leaks(h), []); self.assertEqual(flow_check._labels(h['items']), [])
        rx = h['items'][0]['reaction']
        self.assertNotIn('read', rx); self.assertNotIn('d5', rx); self.assertTrue(rx['d5_partial'])   # 덜 찬 5일 값은 싣지 않음
        self.assertEqual(h['items'][0]['verdict']['line'], '전망을 올림')

    def test_crosscheck_brief_no_label(self):
        b = crosscheck.brief(self.R()['companies']['AAA'], '2026-12-20')
        self.assertNotIn('label', b)

    def test_render_fails_closed(self):
        src = open(os.path.join(HERE, 'v2', 'render.py'), encoding='utf-8').read()
        self.assertIn('stage0.leaks(data)', src); self.assertIn('raise SystemExit', src)
        self.assertNotIn("print('stage0 실패", src)
        rb = open(os.path.join(HERE, 'rebuild.py'), encoding='utf-8').read()
        self.assertLess(rb.index('stage0.strip(new)'), rb.index('events.handoff(new'))
        self.assertLess(rb.index('stage0.strip(new)'), rb.index("'v2', 'render.py'"))


class Reaction(unittest.TestCase):
    def hub(self):
        hub = tempfile.mkdtemp()
        os.makedirs(os.path.join(hub, 'chart', 'data', 't'))
        days = ['2026-11-02', '2026-11-03', '2026-11-04', '2026-11-05', '2026-11-06', '2026-11-09', '2026-11-10', '2026-11-11']
        json.dump({'chart': {'t': days, 'c': [100, 100, 88, 90, 91, 92, 93, 94]}}, open(os.path.join(hub, 'chart', 'data', 't', 'CVS.json'), 'w'))
        return hub

    def test_bmo_uses_prev_close(self):
        hub = self.hub()
        amc = build.reaction(hub, 'CVS', '2026-11-04', {}, 'amc')
        bmo = build.reaction(hub, 'CVS', '2026-11-04', {}, 'bmo')
        self.assertEqual(amc['base_date'], '2026-11-04'); self.assertEqual(amc['d1'], 2.3)
        self.assertEqual(bmo['base_date'], '2026-11-03'); self.assertEqual(bmo['d1'], -12.0); self.assertEqual(bmo['d1_date'], '2026-11-04')
        self.assertEqual(bmo['session'], 'bmo')
        self.assertNotIn('d1', build.reaction(hub, 'CVS', '2026-11-04', {}))   # 발표 시각을 모르면 반응을 쓰지 않는다

    def test_holiday_and_edges(self):
        hub = self.hub()
        r = build.reaction(hub, 'CVS', '2026-11-08', {}, 'bmo')          # 주말 발표 — 발표일 봉이 없으면 직전 종가 그대로
        self.assertEqual(r['base_date'], '2026-11-06')
        self.assertIsNone(build.reaction(hub, 'CVS', '2026-10-01', {}))   # 주가 자료 시작 전
        last = build.reaction(hub, 'CVS', '2026-11-10', {}, 'amc')
        self.assertTrue(last['d5_partial']); self.assertEqual(last['d1'], last['d5'])

    def test_sec_time(self):
        d = tempfile.mkdtemp(); led = os.path.join(d, 'l'); os.makedirs(os.path.join(led, 'filings')); os.makedirs(os.path.join(led, 'digest', 'calls'))
        F = lambda t, filed='2026-10-28': [{'form': '8-K', 'items': '2.02,9.01', 'filed': filed, 'accepted': t}]
        json.dump({'AA': F('2026-10-28T10:31:05.000Z'), 'BB': F('2026-10-28T20:05:00.000Z'), 'CC': F('2026-10-27T22:10:00.000Z'), 'DD': F('2026-10-28T15:00:00.000Z'), 'EE': F('2026-10-28T20:05:00.000Z')},
                  open(os.path.join(led, 'filings', 'index.json'), 'w'))
        json.dump({'sections': 'Good morning'}, open(os.path.join(led, 'digest', 'calls', '2026-10-28-EE.json'), 'w'))
        self.assertEqual([build.session_of(d, led, t, '2026-10-28')[0] for t in ('AA', 'BB', 'CC', 'DD', 'EE', 'FF')], ['bmo', 'amc', 'bmo', None, None, None])

    def test_session_of(self):
        hub, led = tempfile.mkdtemp(), tempfile.mkdtemp()
        os.makedirs(os.path.join(hub, 'core', 'data')); os.makedirs(os.path.join(led, 'digest', 'calls'))
        json.dump({'cols': ['date', 'symbol', 'hour'], 'rows': [['2026-12-17', 'MU', 'amc'], ['2026-12-18', 'XX', 'bmo']]}, open(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), 'w'))
        def dg(tk, d, call):
            json.dump({'eq_meta': {'callDate': call}}, open(os.path.join(led, 'digest', 'calls', f'{d}-{tk}.json'), 'w'))
        dg('CVS', '2026-11-04', '2026-11-04T13:00:00+00:00')   # 08:00 ET 당일 → 장 전 발표
        dg('CB', '2026-10-20', '2026-10-21T12:30:00+00:00')    # 다음 날 아침 콜 → 발표는 전날 장 마감 뒤
        dg('NOW', '2026-10-28', '2026-10-28T21:00:00+00:00')   # 17:00 ET → 장 마감 뒤
        dg('ETN', '2026-11-03', '2026-11-03T00:00:00+00:00')   # 시각 없음
        dg('PGR', '2026-10-14', '2026-11-03T14:30:00+00:00')   # 동떨어진 날짜
        dg('XX', '2026-12-18', '2026-12-18T22:00:00+00:00')    # 일정표(bmo)와 콜 시각(amc)이 다름 → 모름
        S = lambda t, d: build.session_of(hub, led, t, d)[0]
        self.assertEqual([S('MU', '2026-12-17'), S('CVS', '2026-11-04'), S('CB', '2026-10-20'), S('NOW', '2026-10-28')], ['amc', 'bmo', 'amc', 'amc'])
        self.assertEqual([S('ETN', '2026-11-03'), S('PGR', '2026-10-14'), S('XX', '2026-12-18'), S('ZZ', '2026-12-18')], [None, None, None, None])

    def test_session_sources(self):   # 발표된 줄(earnings_season)이 일정표를 덮고, 콜이 장 마감 전에 실제로 열렸으면 그쪽이 이긴다
        hub, led = tempfile.mkdtemp(), tempfile.mkdtemp()
        os.makedirs(os.path.join(hub, 'core', 'data')); os.makedirs(os.path.join(led, 'digest', 'calls'))
        W = lambda name, rows: json.dump({'cols': ['date', 'symbol', 'hour'], 'rows': rows}, open(os.path.join(hub, 'core', 'data', name), 'w'))
        W('earnings_cal_ahead.json', [['2026-11-17', 'WMT', 'amc'], ['2026-11-04', 'CVS', 'amc'], ['2026-11-18', 'TJX', 'amc']])
        W('earnings_season.json', [['2026-11-17', 'WMT', 'bmo'], ['2026-11-19', 'DE', 'bmo']])
        json.dump({'eq_meta': {'callDate': '2026-11-04T13:00:00+00:00'}}, open(os.path.join(led, 'digest', 'calls', '2026-11-04-CVS.json'), 'w'))
        S = lambda t, d: build.session_of(hub, led, t, d)
        self.assertEqual(S('WMT', '2026-11-17')[0], 'bmo')       # 발표된 줄이 앞날 일정표를 덮음
        self.assertEqual(S('DE', '2026-11-19'), ('bmo', '발표 일정 자료'))
        self.assertEqual(S('CVS', '2026-11-04')[0], 'bmo')       # 일정표는 amc라 적었지만 콜이 당일 아침에 열림
        self.assertEqual(S('TJX', '2026-11-18')[0], 'amc')       # 콜 자료가 없으면 일정표 그대로
        self.assertEqual(build.session_of(hub, None, 'DE', '2026-11-19')[0], 'bmo')   # 장부 없이도(서버 길)

    def test_eastern_time(self):       # 시간대 자료 없이 계산 — 서머타임 경계
        import datetime as D
        U = lambda *a: D.datetime(*a, tzinfo=D.timezone.utc)
        self.assertEqual(build._et(U(2026, 3, 8, 6, 59)).hour, 1)    # 3/8 둘째 일요일 02:00 전 — 겨울 시간(−5)
        self.assertEqual(build._et(U(2026, 3, 8, 7, 0)).hour, 3)     # 그 뒤 — 여름 시간(−4)
        self.assertEqual(build._et(U(2026, 11, 1, 5, 59)).hour, 1)   # 11/1 첫째 일요일 — 아직 여름 시간
        self.assertEqual(build._et(U(2026, 11, 1, 6, 0)).hour, 1)    # 겨울 시간으로
        self.assertEqual(build._et(U(2026, 12, 17, 21, 30)).hour, 16)


class EarnDrift(unittest.TestCase):   # 12/20 결정 C — 집필 뒤 바뀐 어닝콜 숫자를 찾음(기사는 고치지 않음)
    def test_drift(self):
        sys.path.insert(0, os.path.join(HERE, '..', 'seokonomy', 'tools'))
        import earn_drift
        pack = {'earnings': {'new': [{'t': 'MU', 'ko': '마이크론', 'call_date': '2026-12-17', 'numbers': {'revenue': 63600.0, 'rev_yoy': 379.0}, 'verdict': '옛 문장'}],
                             'recent_20d': [{'t': 'RY', 'call_date': '2026-12-03', 'verdict': '같음'}]}}
        ho = {'items': [{'t': 'MU', 'call_date': '2026-12-17', 'numbers': {'revenue': 63613.0, 'rev_yoy': 379.0}, 'verdict': {'line': '새 문장'}},
                        {'t': 'RY', 'call_date': '2026-12-03', 'numbers': {}, 'verdict': {'line': '같음'}}]}
        r = earn_drift.drift(pack, ho, '마이크론 매출은 … CRY')
        self.assertEqual([x['t'] for x in r], ['MU']); self.assertTrue(r[0]['in_article'])
        self.assertEqual({d['k'] for d in r[0]['diffs']}, {'revenue', 'line'})
        self.assertFalse(earn_drift.drift(pack, ho, 'CRY')[0]['in_article'])   # 다른 낱말 속 글자는 안 셈
        self.assertEqual(earn_drift.last_saturday(__import__('datetime').date(2026, 12, 20)).isoformat(), '2026-12-19')


class Flow(unittest.TestCase):
    def test_flow_check_catches_regressions(self):
        hub = tempfile.mkdtemp()
        os.makedirs(os.path.join(hub, 'radar', 'v3'))
        c = co_call(verdict={'tag': None, 'label': None, 'line': '매출 +20%', 'why': []}, reaction={'d1': 1.0, 'session': 'bmo', 'base_date': '2026-10-27'})
        R = {'companies': {'AAA': c}, 'rebuilt_at': '2026-12-20T10:00+09:00', 'consistency': {'ok': True, 'bad': []}, 'stage0': '2026-12-15'}
        def write(R):
            open(os.path.join(hub, 'radar', 'index.html'), 'w', encoding='utf-8').write('<script>const R = ' + json.dumps(R, ensure_ascii=False) + ';</script>')
            events.handoff(R, os.path.join(hub, 'radar', 'handoff.json'), days=99999)
        write(R)
        cd = json.load(open(os.path.join(hub, 'radar', 'handoff.json')))['items'][0]['call_date']
        pages = lambda d: json.dump({'pages': {'AAA': {'call_date': d}}}, open(os.path.join(hub, 'radar', 'v3', 'pages.json'), 'w'))
        pages(cd)
        st = lambda: {r['key']: r['state'] for r in flow_check.check(hub)['checks']}
        self.assertEqual({v for k, v in st().items() if k != 'briefs'}, {'ok'})
        pages('2026-01-01'); self.assertEqual(st()['v3'], 'warn'); pages(cd)   # 회사 화면만 옛 콜에 멈춤
        bad = copy.deepcopy(R); bad['companies']['AAA']['verdict']['label'] = '좋아짐'; write(bad)
        self.assertEqual(st()['leak'], 'bad')
        bad = copy.deepcopy(R); bad['companies']['AAA']['numbers']['period_end'] = '2026-06-30'; write(bad)
        self.assertEqual(st()['quarter'], 'bad')
        bad = copy.deepcopy(R); bad['companies']['AAA']['reaction']['base_date'] = '2026-10-28'; write(bad)
        self.assertEqual(st()['reaction'], 'bad')
        bad = copy.deepcopy(R); bad['companies']['AAA']['verdict']['why'] = ['약속보다 잘함 1']; write(bad)
        self.assertEqual(st()['promise'], 'bad')
        bad = copy.deepcopy(R); bad['consistency'] = {'ok': False, 'bad': ['AAA: 신호가 최종 숫자와 다름']}; write(bad)
        self.assertEqual(st()['order'], 'bad')
        write(R)
        h = json.load(open(os.path.join(hub, 'radar', 'handoff.json'))); h['items'][0]['numbers']['revenue'] = 1.0
        json.dump(h, open(os.path.join(hub, 'radar', 'handoff.json'), 'w'))
        self.assertEqual(st()['handoff'], 'bad')


if __name__ == '__main__':
    unittest.main(verbosity=1)
