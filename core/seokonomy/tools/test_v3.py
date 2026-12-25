#!/usr/bin/env python3
"""석코노미 v3 코드 시험 — gate_v3(관문)·week_pack(재료 묶음)·judge_v3(판정 일감)·weekly.py v3 잠금 길.

    python3 core/seokonomy/tools/test_v3.py          (표준 라이브러리 unittest — 허브 파일은 읽기만, 쓰는 것은 임시 폴더)
본보기 1호(core/seokonomy/issues/2026-12-12.json)가 관문을 통과해야 하고, 일부러 망가뜨린 사본은 그 칸에서 걸려야 한다.
"""
import copy
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'core', 'brief', 'tools'))

import gate_v3 as G      # noqa: E402
import judge_v3 as J     # noqa: E402
import week_pack as W    # noqa: E402

ISSUE = os.path.join(ROOT, 'core', 'seokonomy', 'issues', '2026-12-12.json')
SAT = dt.date(2026, 12, 12)
_ONE = None


def one():
    global _ONE
    if _ONE is None:
        with open(ISSUE, encoding='utf-8') as f:
            _ONE = json.load(f)
    return copy.deepcopy(_ONE)


def rules(res, level='fails'):
    return {x['rule'] for x in res[level]}


def tab(doc, tid):
    return next(t for t in doc['tabs'] if t['id'] == tid)


class GateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = G.check(one(), SAT)

    def test_issue1_passes(self):
        r = self.base
        self.assertTrue(r['ok'], [f"{x['rule']} {x['where']} {x['why']}" for x in r['fails']])
        self.assertEqual(r['stats']['mode'], 'regular')
        self.assertEqual(r['stats']['numbers']['undefined'], 0)
        self.assertEqual(r['stats']['numbers']['numlink_fail'], 0)

    def test_issue1_known_warnings(self):
        w = {(x['rule'], x['where']) for x in self.base['warns']}
        self.assertIn(('④keep', 'keep.checks'), w)          # 확인 거리 넷
        self.assertIn(('⑧탭 사이', 'wk_n213'), w)           # 범용 낸드 — 한 주·깊이에 함께(결정문 11절이 남긴 넷 가운데 하나)

    def test_structure(self):
        d = one()
        d['v'] = 2
        self.assertIn('①구조', rules(G.check(d, SAT)))
        d = one()
        d['tabs'][0], d['tabs'][1] = d['tabs'][1], d['tabs'][0]
        r = G.check(d, SAT)
        self.assertTrue(any(x['where'] == 'tabs[0]' for x in r['fails']))
        d = one()
        tab(d, 'depth')['blocks'].append({'t': 'chart', 'text': 'x'})
        self.assertTrue(any('모르는 블록' in x['why'] for x in G.check(d, SAT)['fails']))
        d = one()
        tab(d, 'depth')['blocks'].append({'t': 'table', 'cols': ['a', 'b', 'c', 'd', 'e'], 'rows': [['1', '2', '3', '4', '5']]})
        self.assertTrue(any('네 칸까지' in x['why'] for x in G.check(d, SAT)['fails']))
        d = one()
        d['summary'] = '값이 올랐다. 손님은 다른 길을 찾는다…'
        self.assertTrue(any(x['where'] == 'summary' for x in G.check(d, SAT)['fails']))
        d = one()
        d['title'] = '짧은 제목'
        self.assertTrue(any(x['where'] == 'title' for x in G.check(d, SAT)['fails']))
        d = one()
        tab(d, 'core')['title'] = ''
        self.assertTrue(any(x['where'] == 'core.title' for x in G.check(d, SAT)['fails']))

    def test_style_and_holdings(self):
        d = one()
        tab(d, 'week')['blocks'].append({'t': 'p', 'text': '이 업종이 다음 대장이 될 것이다.'})
        self.assertIn('②문장', rules(G.check(d, SAT)))
        d = one()
        tab(d, 'week')['blocks'].append({'t': 'p', 'text': '지금은 비중 확대 할 때다.'})
        self.assertTrue(any('매매' in x['why'] for x in G.check(d, SAT)['fails']))

    def test_numbers(self):
        d = one()
        tab(d, 'week')['blocks'].append({'t': 'p', 'text': '어떤 값은 {{zz_n999}} 움직였다.'})
        r = G.check(d, SAT)
        self.assertTrue(any(x['where'] == 'zz_n999' for x in r['fails']))
        d = one()
        tab(d, 'week')['blocks'].append({'t': 'p', 'text': '10년물은 ⟦us10y|d5|bp⟧ 움직였다.'})
        self.assertTrue(any('⟦' in x['why'] for x in G.check(d, SAT)['fails']))

    def test_keep(self):
        for k in ('q', 'q_also', 'fix', 'checks', 'new'):
            d = one()
            d['keep'].pop(k)
            self.assertTrue(any(x['where'].startswith(f'keep.{k}') for x in G.check(d, SAT)['fails']), k)
        d = one()
        d['keep']['new'] = d['keep']['new'][:2]
        self.assertTrue(any(x['where'] == 'keep.new' for x in G.check(d, SAT)['fails']))
        d = one()   # 다른 이름(changed·watch)도 받는다
        d['keep']['changed'] = d['keep'].pop('fix')
        d['keep']['watch'] = d['keep'].pop('checks')[:3]
        r = G.check(d, SAT)
        self.assertFalse(any(x['rule'] == '④keep' for x in r['fails']), r['fails'])

    def test_length_and_watch(self):
        d = one()
        w = tab(d, 'week')['blocks']
        h = next(i for i, b in enumerate(w) if b['t'] == 'h')
        tab(d, 'week')['blocks'] = w[:h + 1] + [{'t': 'p', 'text': '짧은 칼럼이다.'}] + [b for b in w[h + 1:] if b['t'] not in ('p', 'est')]
        self.assertTrue(any(x['where'] == 'week.칼럼' for x in G.check(d, SAT)['fails']))
        d = one()
        wb = next(b for b in tab(d, 'week')['blocks'] if b['t'] == 'watch')
        wb['rows'][0]['when'] = ''
        self.assertTrue(any('날짜(when)' in x['why'] for x in G.check(d, SAT)['fails']))
        # 앞으로 볼 것은 한 주·길목에만(12/13 15:22)
        d = one()
        tab(d, 'depth')['blocks'].append(copy.deepcopy(next(b for b in tab(d, 'week')['blocks'] if b['t'] == 'watch')))
        self.assertTrue(any('한 주·길목에만' in x['why'] for x in G.check(d, SAT)['fails']))

    def test_thin_issue(self):
        d = one()
        d['tabs'] = [tab(d, 'week'), tab(d, 'next')]
        r = G.check(d, SAT)
        self.assertEqual(r['stats']['mode'], 'thin')
        self.assertFalse(any('빠진 탭' in x['why'] for x in r['warns']))
        self.assertFalse(any(x['rule'] == '①구조' for x in r['fails']), r['fails'])

    def test_time_check(self):
        d = one()
        tab(d, 'depth')['blocks'].insert(0, {'t': 'p', 'text': '이번 주 11/20 발표에서 넷앱은 전망을 올렸다.'})
        r = G.check(d, SAT)
        self.assertTrue(any(x['rule'] == '⑦시점' and '11/20' in x['why'] for x in r['warns']))
        d = one()
        tab(d, 'depth')['blocks'].insert(0, {'t': 'p', 'text': '넷앱은 이번 주 실적에서 이익률이 내렸다고 밝혔다.'})
        r = G.check(d, SAT)
        self.assertTrue(any(x['rule'] == '⑦시점' and '넷앱' in x['why'] for x in r['warns']))   # 넷앱 발표일 12/1 — 그 주 밖

    def test_overlap_reuses_overlap_check(self):
        ov = self.base['stats']['overlap']
        self.assertEqual(len(ov['editions']), 5)
        d = one()   # 깊이를 일간지 문장으로만 채우면 재탕으로 걸린다
        import overlap_check as OC
        _, bs = OC._brief(OC.week_editions('2026-12-12'))
        sents = [s for _, s, _, _ in bs if len(s) > 30][:20]
        dep = tab(d, 'depth')
        dep['blocks'] = [b for b in dep['blocks'] if b['t'] not in ('p', 'est')] + [{'t': 'p', 'text': ' '.join(sents)}]
        r = G.check(d, SAT)
        self.assertTrue(any(x['rule'] == '⑥일간지' and x['where'] == 'depth' for x in r['fails']), r['stats']['overlap']['tabs'].get('depth'))


class WeekPackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack, cls.priv = W.build(SAT, None, dt.datetime(2026, 12, 11, 23, 0, tzinfo=W.KST))

    def test_shape(self):
        p = self.pack
        self.assertEqual(p['sat'], '2026-12-12')
        self.assertEqual(p['range'], '12/6~12/12')
        for k in ('bundles', 'brief', 'lens', 'reports', 'earnings', 'tables', 'due', 'questions', 'global', 'research', 'brain', 'private'):
            self.assertIn(k, p)
        self.assertIn('private', p['missing'])   # --ledger 없이도 돈다
        self.assertEqual(p['global']['doc_name'], '주간정리_20261211')
        self.assertNotIn('text', json.dumps(p['global'], ensure_ascii=False).lower().replace('json_copy', ''))

    def test_brief_groups(self):
        b = self.pack['brief']
        self.assertEqual(len(b['editions']), 5)
        self.assertTrue(all(g['items'] for g in b['groups']))
        self.assertNotIn('{{', json.dumps(b['groups'][0]['items'][0]['fact'], ensure_ascii=False))   # 토큰을 값으로 풀었다

    def test_bundles(self):
        bs = self.pack['bundles']
        self.assertTrue(0 < len(bs) <= 8)
        self.assertEqual([b['score'] for b in bs], sorted((b['score'] for b in bs), reverse=True))
        for b in bs:
            self.assertGreaterEqual(len(b['industries']), 3)
            self.assertGreaterEqual(len(b['days']), 2)
            self.assertGreaterEqual(len({(f['date'], f['ind']) for f in b['facts']}), 3)
        again, _ = W.build(SAT, None, dt.datetime(2026, 12, 11, 23, 0, tzinfo=W.KST))   # 같은 입력 = 같은 결과
        self.assertEqual([(b['topic'], b['score']) for b in again['bundles']], [(b['topic'], b['score']) for b in bs])

    def test_earnings_new_only_in_week(self):
        for c in self.pack['earnings']['new']:
            self.assertTrue('2026-12-06' <= c['call_date'] <= '2026-12-12', c)
        self.assertTrue(all(c['call_date'] < '2026-12-06' for c in self.pack['earnings']['recent_20d']))

    def test_parse_when(self):
        b = dt.date(2026, 12, 12)
        self.assertEqual(W.parse_when('미국 12/17 장 마감 뒤(한국 12/18 아침)', b), dt.date(2026, 12, 17))
        self.assertEqual(W.parse_when('2027-01-29', b), dt.date(2027, 1, 29))
        self.assertEqual(W.parse_when('1월 말~2월 초', b), dt.date(2027, 1, 28))
        self.assertEqual(W.parse_when('2027-01 말~02 초', b), dt.date(2027, 1, 28))
        self.assertIsNone(W.parse_when('다음 실적 발표', b))

    def test_due_next_week(self):
        p, _ = W.build(dt.date(2026, 12, 19), None)
        due = p['due']['due']
        self.assertTrue(any('마이크론' in str(r['what']) and r['due'] == '2026-12-17' for r in due))
        self.assertTrue(p['questions'] and p['questions'][0]['q'])

    def test_real_card_shape(self):   # 12/22 — 실제 장부 칸 이름(event_id·syms·claim·axis, imp.json cards[id].I)
        import week_pool as WP
        tmp = tempfile.mkdtemp()
        try:
            day = os.path.join(tmp, 'digest', 'day', '2026-12-10')
            os.makedirs(day)
            def put(p, o):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'w', encoding='utf-8') as f:
                    json.dump(o, f, ensure_ascii=False)
            cs = [{'event_id': 'cl:x:a', 'syms': ['AAA'], 'claim': '첫째 카드의 긴 주장 문장이다', 'axis': ['ai']},
                  {'event_id': 'cl:x:b', 'syms': ['BBB'], 'claim': '둘째 카드의 긴 주장 문장이다', 'axis': ['semi']},
                  {'event_id': 'cl:x:c', 'syms': ['AAA'], 'claim': '셋째 카드는 중요도가 없다', 'axis': []}]
            put(os.path.join(day, 'am.json'), {'cards': cs})
            put(os.path.join(day, 'pm.json'), {'cards': cs[:1]})
            self.assertIn('missing', WP.unseen_cards(tmp, '2026-12-12', ''))   # 중요도가 하나도 없으면 조용히 내지 않음
            put(os.path.join(day, 'imp.json'), {'cards': {'cl:x:a': {'I': 40.0}, 'cl:x:b': {'I': 90.0}}})
            r = WP.unseen_cards(tmp, '2026-12-12', 'AAA 이야기')
            self.assertEqual([(x['tickers'], x['topic'], x['score']) for x in r['unseen']], [(['BBB'], 'semi', 90.0), (['AAA'], 'ai', 40.0), (['AAA'], None, None)])
            self.assertEqual(len(WP.unseen_cards(tmp, '2026-12-12', '"cl:x:b"')['unseen']), 2)   # 브리프에 실린 카드는 뺌
            put(os.path.join(tmp, 'reports', 'global', 'index.json'), {'items': {'g1': {'date': '2026-12-10', 'broker': '가', 'kind': '주식', 'tickers': ['AAA']}}})
            self.assertEqual(WP.global_tags(tmp, '2026-12-12')['houses'], [('가', 1)])
            put(os.path.join(tmp, 'reports', 'lens', 'day', '2026-12-10.json'), {'changes': [{'ref': 't1', 'line': '강해졌다'}]})
            self.assertEqual(WP.lens_week(tmp, '2026-12-12')['theses'], {'t1': {'other': 1}})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_review_keeps_opinion(self):   # 12/22 — 다시 돌아도 석스님 의견을 지우지 않는다
        import review_v3 as RV
        b = RV.opinion_block('### 1. 가\n### 2. 나\n')
        self.assertIs(RV.opinion_filled(b), False)
        self.assertIs(RV.opinion_filled(b.replace('- 2. ', '- 2. 받음')), True)
        self.assertIs(RV.opinion_filled(b.replace('- 그 밖에: ', '- 그 밖에: 표를 줄여 줘')), True)
        self.assertIsNone(RV.opinion_filled('칸이 없는 글'))

    def test_ledger_private(self):
        tmp = tempfile.mkdtemp()
        try:
            p, priv = W.build(SAT, tmp)
            self.assertIn('path', p['private'])
            self.assertEqual(sorted(priv), ['calls_tone', 'global_tags', 'lens_week', 'research_week', 'unseen_cards'])
            self.assertTrue(all(isinstance(v, dict) for v in priv.values()))
            self.assertIn('missing', priv['research_week'])   # 장 없으면 빠짐으로
            sh = os.path.join(tmp, 'research', 'www', 'sheets')
            os.makedirs(sh)
            with open(os.path.join(sh, '20261210.html'), 'w', encoding='utf-8') as f:
                f.write('<html><!-- <h1>옛</h1> --><title>t</title><h1>AI가 <b>값</b>을\n흔든다 &amp; 끝</h1></html>')
            with open(os.path.join(sh, '20261213.html'), 'w', encoding='utf-8') as f:   # 다음 주(일) — 빠져야 함
                f.write('<h1>x</h1>')
            rw = W.research_week(tmp, SAT)
            self.assertEqual(rw['sheets'], [{'date': '2026-12-10', 'title': 'AI가 값을 흔든다 & 끝', 'url': 'https://research.seoks.app/#d20261210'}])
            self.assertNotIn('sheets', p['research'])   # 공개 묶음엔 내용 없음
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_saturday_of(self):
        self.assertEqual(W.saturday_of(dt.date(2026, 12, 11)), SAT)   # 금 23:00
        self.assertEqual(W.saturday_of(dt.date(2026, 12, 13)), SAT)   # 일
        self.assertEqual(W.saturday_of(SAT), SAT)


class WeekPoolShadowTest(unittest.TestCase):
    """12/22 다12 — 깊이 주제 비교를 켠 판과 실패시킨 판의 공식 묶음이 같고, 편집장 재료에 비교가 안 들어간다."""

    def test_isolated(self):
        import contextlib
        import io
        import week_pool as WP
        sat, got = '2026-12-19', []
        keep = {k: getattr(WP, k) for k in ('ROOT', 'calls_tone', 'lead_vs_est', 'etf_week', 'analyst_diverge', 'depth_topics')}
        rows = [['2026-12-14', 'DUP', .5, .6, 2e9, False], ['2026-12-17', 'DUP', .05, .02, 2e9, False]]
        try:
            for boom in (False, True):
                r = tempfile.mkdtemp()
                self.addCleanup(shutil.rmtree, r)
                for d in ('core/data/companies', 'core/radar', 'core/seokonomy/week'):
                    os.makedirs(os.path.join(r, d))
                w = lambda p, o: json.dump(o, open(os.path.join(r, p), 'w'))   # noqa: E731,B023
                w('core/data/earnings_season.json', {'cols': ['date', 'symbol', 'epsEstimate', 'epsActual', 'revenueEstimate', 'top100'], 'rows': rows})
                w('core/radar/universe.json', {'entries': []})
                w('core/data/companies/us_profile.json', {'cols': ['t', 'name', 'industry_ko'], 'rows': [['DUP', 'DUP', '은행']]})
                WP.ROOT, n = r, [0]
                WP.calls_tone = WP.lead_vs_est = lambda *a: ({'missing': 'x'}, {'DUP': 1})
                WP.etf_week = WP.analyst_diverge = lambda *a: ({'missing': 'x'}, {})

                def dtp(*a, **k):
                    n[0] += 1   # noqa: B023
                    if boom and n[0] == 2:   # noqa: B023
                        raise RuntimeError('일부러')
                    return keep['depth_topics'](*a, **k)
                WP.depth_topics = dtp
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertFalse(WP.main(['--sat', sat, '--out', os.path.join(r, 'core/seokonomy/week', f'{sat}-pool.json')]))
                p = json.load(open(os.path.join(r, 'core/seokonomy/week', f'{sat}-pool.json')))
                p.pop('made', None)
                got.append(p)
                self.assertEqual(os.path.exists(os.path.join(r, 'core/seokonomy/shadow', f'{sat}-depth.json')), not boom)
                self.assertNotIn('DUP', WP.surprise_week(sat)[2])   # 뒤 줄이 문턱 아래면 앞 줄 신호도 없음
        finally:
            for k, v in keep.items():
                setattr(WP, k, v)
        self.assertEqual(got[0], got[1])
        self.assertNotIn('depth_topics_shadow', got[0])

    def test_guard(self):
        """12/22 다4 재검증 — --shadow가 공식 묶음과 같은 파일이어도 안 덮어씀 · 비교 기록 직렬화가 깨져도 비공개 몫까지 씀 · 정정 줄은 표에서도 한 번."""
        import contextlib
        import io
        import week_pool as WP
        sat = '2026-12-19'
        keep = {k: getattr(WP, k) for k in ('ROOT', 'calls_tone', 'lead_vs_est', 'etf_week', 'analyst_diverge', 'depth_topics', 'unseen_cards')}
        rows = [['2026-12-14', 'DUP', .5, .6, 2e9, True], ['2026-12-17', 'DUP', .5, .4, 2e9, True], ['2026-12-15', 'ONE', .5, .6, 2e9, True],
                ['2026-12-14', 'OUT', .5, .6, 2e9, False], ['2026-12-17', 'OUT', .05, .02, 2e9, False]]
        r = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, r)
        for d in ('core/data/companies', 'core/radar', 'core/seokonomy/week'):
            os.makedirs(os.path.join(r, d))
        w = lambda p, o: json.dump(o, open(os.path.join(r, p), 'w'))   # noqa: E731
        w('core/data/earnings_season.json', {'cols': ['date', 'symbol', 'epsEstimate', 'epsActual', 'revenueEstimate', 'top100'], 'rows': rows})
        w('core/radar/universe.json', {'entries': []})
        w('core/data/companies/us_profile.json', {'cols': ['t', 'name', 'industry_ko'], 'rows': [['DUP', 'DUP', '은행']]})
        out, priv = os.path.join(r, 'core/seokonomy/week', f'{sat}-pool.json'), os.path.join(r, 'priv.json')
        try:
            WP.ROOT = r
            t, s1, _ = WP.surprise_week(sat)
            self.assertEqual((t['n'], [(x['t'], x['date'], x['surprise']) for x in t['big']], t['outside'], s1['DUP']),
                             (3, [('DUP', '2026-12-17', -20.0), ('ONE', '2026-12-15', 20.0)], [], -1))   # 표·건수·신호가 같은 줄(뒤 줄)을 봄
            # 뒤 정정 줄의 실제·추정이 비었거나 추정이 0이면 앞 줄로 되돌아가지 않고 그 종목을 뺀다(12/22 다12)
            for bad in ([.5, None], [None, .4], [0, .4]):
                w('core/data/earnings_season.json', {'cols': ['date', 'symbol', 'epsEstimate', 'epsActual', 'revenueEstimate', 'top100'], 'rows': rows[:1] + [['2026-12-17', 'DUP', *bad, 2e9, True]] + rows[2:3]})
                t, s1, s2 = WP.surprise_week(sat)
                self.assertEqual((t['n'], [x['t'] for x in t['big']], s1, s2), (1, ['ONE'], {'ONE': 1}, {'ONE': 1}), bad)
            w('core/data/earnings_season.json', {'cols': ['date', 'symbol', 'epsEstimate', 'epsActual', 'revenueEstimate', 'top100'], 'rows': rows})
            WP.calls_tone = WP.lead_vs_est = lambda *a: ({'missing': 'x'}, {'DUP': 1})
            WP.etf_week = WP.analyst_diverge = lambda *a: ({'missing': 'x'}, {})
            WP.unseen_cards = lambda *a: {'n_cards': 1, 'unseen': []}
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(WP.main(['--sat', sat, '--out', out, '--shadow', os.path.join(os.path.dirname(out), '.', f'{sat}-pool.json')]))
            self.assertIn('depth_topics', json.load(open(out)))   # 공식 묶음이 그대로
            n = [0]

            def dtp(*a, **k):
                n[0] += 1
                return keep['depth_topics'](*a, **k) if n[0] == 1 else [{'industry': '은행', 'bad': {1}}]   # 두 번째(비교)만 json으로 못 쓰는 값
            WP.depth_topics = dtp
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(WP.main(['--sat', sat, '--out', out, '--private', priv]))
            self.assertTrue(os.path.exists(priv))   # 비교 기록이 깨져도 뒤 저장까지
            self.assertFalse(os.path.exists(os.path.join(r, 'core/seokonomy/shadow', f'{sat}-depth.json')))   # 반쯤 쓴 파일 없음
        finally:
            for k, v in keep.items():
                setattr(WP, k, v)

    def test_surprise_table(self):
        """12/23 다12 — 1/21까지 공식 묶음의 서프라이즈 표는 옛 표 그대로(명부 밖 초소형주·겹친 줄 포함), 새 표는 shadow에만. 비교를 못 써도 공식은 같다."""
        import contextlib
        import io
        import week_pool as WP
        sat, got = '2026-12-19', []
        keep = {k: getattr(WP, k) for k in ('ROOT', 'calls_tone', 'lead_vs_est', 'etf_week', 'analyst_diverge')}
        rows = [['2026-12-14', 'BIG', .5, .6, 2e9, True], ['2026-12-15', 'TINY', .02, .12, 1e6, False], ['2026-12-17', 'BIG', .5, .4, 2e9, True],
                ['2026-12-11', 'OLD', .5, .9, 2e9, True], ['2026-12-16', 'NIL', 0, .4, 2e9, True]]
        old = {'n': 3, 'big': [{'t': 'TINY', 'date': '2026-12-15', 'surprise': 500.0}, {'t': 'BIG', 'date': '2026-12-14', 'surprise': 20.0},
                               {'t': 'BIG', 'date': '2026-12-17', 'surprise': -20.0}]}
        self.assertEqual(WP.SURPRISE_TABLE, 'v1')
        try:
            WP.calls_tone = WP.lead_vs_est = WP.etf_week = lambda *a: ({'missing': 'x'}, {})
            WP.analyst_diverge = lambda *a: ({'missing': 'x'}, {})
            for blocked in (False, True):
                r = tempfile.mkdtemp()
                self.addCleanup(shutil.rmtree, r)
                for d in ('core/data/companies', 'core/radar', 'core/seokonomy/week'):
                    os.makedirs(os.path.join(r, d))
                for f, o in (('core/data/earnings_season.json', {'cols': ['date', 'symbol', 'epsEstimate', 'epsActual', 'revenueEstimate', 'top100'], 'rows': rows}),
                             ('core/radar/universe.json', {'entries': []}), ('core/data/companies/us_profile.json', {'cols': ['t'], 'rows': []})):
                    with open(os.path.join(r, f), 'w', encoding='utf-8') as fp:
                        json.dump(o, fp)
                if blocked:   # shadow 폴더 자리에 파일 — 비교 기록 쓰기 실패
                    open(os.path.join(r, 'core/seokonomy/shadow'), 'w').close()
                WP.ROOT = r
                out = os.path.join(r, 'core/seokonomy/week', f'{sat}-pool.json')
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertFalse(WP.main(['--sat', sat, '--out', out]))
                with open(out, encoding='utf-8') as fp:
                    got.append(json.load(fp)['surprise_week'])
                if not blocked:
                    with open(os.path.join(r, 'core/seokonomy/shadow', f'{sat}-surprise.json'), encoding='utf-8') as fp:
                        sh = json.load(fp)
                    self.assertEqual((sh['official'], sh['v1'], [x['t'] for x in sh['v2']['big']]), ('v1', old, ['BIG']))
        finally:
            for k, v in keep.items():
                setattr(WP, k, v)
        self.assertEqual(got, [old, old])


class JudgeTest(unittest.TestCase):
    def test_ask_and_read(self):
        tmp = tempfile.mkdtemp()
        old = (J.ROOT, J.OUT)
        try:
            d = one()
            d['date'] = '2026-12-19'   # 1호가 아닌 원고 → 본보기 발췌가 붙는다
            src = os.path.join(tmp, 'x.json')
            with open(src, 'w', encoding='utf-8') as f:
                json.dump(d, f, ensure_ascii=False)
            out = os.path.join(tmp, 'req.json')
            self.assertEqual(J.cmd_ask([src, '--out', out]), 0)
            with open(out, encoding='utf-8') as f:
                req = json.load(f)
            self.assertEqual(req['id'], '20261219-gem-석코노미판정')
            self.assertEqual((req['to'], req.get('kind'), req.get('api_fallback'), req['rules'], req['want']), ('gemini', 'reason', True, 'review', 'json'))
            self.assertLess(len(req['prompt'].encode('utf-8')), 110_000)
            self.assertIn('본보기 1호', req['prompt'])
            self.assertIn('셀렉션 평가 틀', req['prompt'])
            self.assertIn('여덟 물음', req['prompt'])
            J.ROOT, J.OUT = tmp, os.path.join(tmp, 'out')
            self.assertEqual(J.cmd_read(['--sat', '2026-12-19']), 1)   # 아직 결과 없음
            os.makedirs(J.OUT)
            with open(os.path.join(J.OUT, f"{req['id']}.gemini.json"), 'w', encoding='utf-8') as f:
                json.dump({'id': req['id'], 'model': 'agy:gemini', 'route': 'cli', 'finished': '2026-12-19T13:00+09:00',
                           'result': {'score': 77.4, 'verdict': 'REVISE', 'items': [{'tab': 'depth', 'what': '장면 없음', 'fix': '병원 장면'}]}}, f, ensure_ascii=False)
            self.assertEqual(J.cmd_read(['--sat', '2026-12-19']), 0)
            with open(os.path.join(tmp, 'core', 'seokonomy', 'check', 'judge-agy-2026-12-19.json'), encoding='utf-8') as f:
                got = json.load(f)
            self.assertEqual((got['score'], got['verdict'], got['by_tab'], got['who']), (77, 'revise', {'depth': 1}, 'antigravity'))
            # 페이블 자리와 합치기: 77 < 80 → 1회차 revise, 2회차 thin, 둘 다 80↑면 pass
            with open(os.path.join(tmp, 'core', 'seokonomy', 'check', 'judge-fable-2026-12-19.json'), 'w', encoding='utf-8') as f:
                json.dump({'who': 'fable', 'score': 85, 'verdict': 'pass', 'items': []}, f)
            self.assertEqual(J.cmd_combine(['--sat', '2026-12-19']), 0)
            with open(os.path.join(tmp, 'core', 'seokonomy', 'check', 'judge-2026-12-19.json'), encoding='utf-8') as f:
                self.assertEqual(json.load(f)['verdict'], 'revise')
            self.assertEqual(J.cmd_combine(['--sat', '2026-12-19', '--round', '2']), 0)
            with open(os.path.join(tmp, 'core', 'seokonomy', 'check', 'judge-2026-12-19.json'), encoding='utf-8') as f:
                self.assertEqual(json.load(f)['verdict'], 'thin')
        finally:
            J.ROOT, J.OUT = old
            shutil.rmtree(tmp, ignore_errors=True)


class WeeklyLockV3Test(unittest.TestCase):
    """weekly.py(= lock.py --weekly) v3 길: 검사 → 잠금(v 3 그대로) → 공개(index에 title·v) — 임시 폴더에서."""

    def test_lock_release(self):
        import weekly as WK
        tmp = tempfile.mkdtemp()
        old = WK.ROOT
        try:
            shutil.copy(os.path.join(ROOT, 'projects.json'), os.path.join(tmp, 'projects.json'))
            os.makedirs(os.path.join(tmp, 'core', 'fusion'))
            WK.ROOT = tmp
            WK.jsave(os.path.join(tmp, 'core', 'publish', 'gate.json'), {'on': ['seokonomy']})
            d = one()
            for k in ('state', 'locked_at', 'published_at'):
                d.pop(k, None)
            WK.jsave(os.path.join(tmp, 'core', 'seokonomy', 'hold', '2026-12-12', 'seokonomy.json'), d)
            A = ['--date', '2026-12-12', '--now', '2026-12-13T06:40']
            self.assertEqual(WK.cmd_pre(['--pre'] + A), 0)
            self.assertEqual(WK.cmd_lock(['--lock', '--date', '2026-12-12', '--now', '2026-12-13T06:50']), 0)
            lk = WK.jload(os.path.join(tmp, 'core', 'seokonomy', 'locked', '2026-12-12.json'))
            self.assertEqual(lk['v'], 3)
            self.assertTrue(lk['checks']['ok'])
            self.assertEqual(lk['nums'], d['nums'])   # v3는 numfill을 건너뛴다 — 숫자 그대로
            rel = ['--date', '2026-12-12', '--now', '2026-12-13T06:57']
            self.assertEqual(WK.cmd_release(rel), 3)   # 전략실 허락이 없으면 막힌다(12/20)
            WK.jsave(os.path.join(tmp, 'core', 'publish', 'ok', 'seokonomy-2026-12-12.json'), {'ok': True, 'by': '전략실 승인기', 'sha': lk['checks']['hold_sha']})
            self.assertEqual(WK.cmd_release(rel), 0)
            ix = WK.jload(os.path.join(tmp, 'core', 'seokonomy', 'issues', 'index.json'))
            row = ix['issues'][0]
            self.assertEqual((row['headline'], row['v']), (d['title'], 3))
            # keep이 비면 잠금이 막힌다(HARD '잠금 기준: v3 …')
            bad = copy.deepcopy(d)
            bad['keep'] = {}
            WK.jsave(os.path.join(tmp, 'core', 'seokonomy', 'hold', '2026-12-19', 'seokonomy.json'), dict(bad, date='2026-12-19'))
            self.assertEqual(WK.cmd_lock(['--lock', '--date', '2026-12-19', '--now', '2026-12-20T06:50']), 1)
        finally:
            WK.ROOT = old
            shutil.rmtree(tmp, ignore_errors=True)



class RefsAutoTest(unittest.TestCase):
    def test_tags(self):
        import refs_auto as RA
        pool = [{'broker': '하나증권', 'date': '2026-11-23', 'title': '극대화된 공포심리', 'url': 'https://a/1'},
                {'broker': '하나증권', 'date': '2026-11-23', 'title': '의미있는 변화 누적', 'url': 'https://a/2'}]
        fx = {'brief': 'https://seoks.app/brief/#brief/{date}', 'keys': {'FRED DGS10': {'broker': 'FRED', 'title': '10년물', 'url': 'https://f/1'}}}
        d = {'date': '2026-12-12', 'tabs': [{'id': 'x', 'refs': [{'n': 1, 'broker': '옛', 'title': '잠긴 것', 'has': True}],
             'blocks': [{'t': 'p', 'text': '가[@하나증권 11/23 공포]. 나[@FRED DGS10]. 다[@브리프 12/10]. 라[@하나증권 11/23 공포; FRED DGS10]. 마[@없는곳 1/1].'}]}]}
        rep = RA.run(d, pool, fx)
        self.assertEqual(d['tabs'][0]['blocks'][0]['text'], '가[2]. 나[3]. 다[4]. 라[2,3]. 마.')
        self.assertEqual(d['tabs'][0]['refs'][1]['url'], 'https://a/1')
        self.assertEqual(rep['missing'], ['x: [@없는곳 1/1]'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
