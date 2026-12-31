"""공개 원천 읽기 시험(망을 쓰지 않음). python3 core/future/test_public.py"""
import datetime as dt
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import public_sources as P  # noqa: E402
import trace_future as T  # noqa: E402

RSS = '''<?xml version="1.0"?><rss><channel>
<item><title>Manage agentic checkout for ChatGPT</title><link>https://x/1?a=1&b=2</link><pubDate>Mon, 21 Dec 2026 16:00:00 +0000</pubDate><description>&lt;p&gt;Buy &amp;amp; ship&lt;/p&gt;</description></item>
<item><title>Agentic commerce, old</title><link>https://x/2</link><pubDate>Mon, 02 Nov 2026 16:00:00 +0000</pubDate></item>
<item><title>Agentic commerce, no day</title><link>https://x/3</link></item></channel></rss>'''.encode()


def run(src, body, since='2026-12-01'):
    return P.read(since, get=lambda u: body if isinstance(body, bytes) else body(u), c={'find': P.conf()['find'], 'sources': src})


class Public(unittest.TestCase):
    def test_conf(self):
        c, ids = P.conf(), {p['id'] for p in T.pieces()}
        self.assertEqual(len({s['id'] for s in c['sources']}), len(c['sources']))
        for s in c['sources']:
            self.assertIn(s['kind'], P.KINDS)
            self.assertTrue(s['cycle'] and s['terms'] and s.get('url', s.get('q')))
            self.assertLessEqual(set(s['pieces']), ids)
            self.assertTrue(s.get('direct') or s['kind'] == 'eurostat' or set(s['pieces']) <= set(c['find']))
        for v in c['find'].values():
            re.compile(v)
        for p in ('ai-ads', 'ai-shop', 'ocs', 'crc-blood', 'ai-pay', 'gene-exvivo'):     # 12/25에 흔적이 없던 여섯
            self.assertTrue(any(p in s['pieces'] for s in c['sources']), p)

    def test_rss(self):
        s = {'id': 'a', 'name': '가', 'kind': 'rss', 'url': 'https://x/f', 'pieces': ['ai-pay', 'ai-shop']}
        got, st = run([s], RSS)
        self.assertEqual([(r['piece'], r['day'], r['url']) for r in got], [('ai-pay', '2026-12-21', 'https://x/1?a=1&b=2'), ('ai-shop', '2026-12-21', 'https://x/1?a=1&b=2')])
        self.assertEqual(st['a'], {'ok': True, 'read': 3, 'hit': 2, 'undated': 1})      # 날짜 없는 글은 오늘 것으로 치지 않는다
        self.assertEqual(got[0]['text'], 'Manage agentic checkout for ChatGPT. Buy & ship')
        self.assertEqual(len(run([s, {**s, 'id': 'b', 'url': 'https://y/f'}], RSS)[0]), 2)     # 두 곳에 실린 같은 글은 한 번

    def test_one_down(self):
        s = {'id': 'a', 'name': '가', 'kind': 'rss', 'url': 'https://x/f', 'pieces': ['ai-pay']}

        def get(u):
            if 'bad' in u:
                raise RuntimeError('HTTP 403')
            return RSS
        got, st = run([s, {**s, 'id': 'b', 'url': 'https://bad/f'}], get)
        self.assertEqual((len(got), st['a']['ok'], st['b']['ok']), (1, True, False))
        self.assertIn('403', st['b']['why'])

    def test_quiet(self):
        """막히거나 모양이 바뀐 답은 '0건'이 아니라 고장이다."""
        def ok(kind, body):
            s = {'id': 'a', 'name': '가', 'kind': kind, 'url': 'https://x/f', 'q': 'q', 'pieces': ['ai-pay']}
            return run([s], body.encode())[1]['a']
        for kind, body in (('rss', '<html><body>Access denied</body></html>'), ('rss', '<rss><channel/></rss>'), ('arxiv', '<feed/>'), ('fedreg', '{"errors":"x"}'), ('ctgov', '{"items":[]}'),
                           ('pma', '{"error":{"code":"x"}}'), ('pubmed', '{"esearchresult":{"idlist":[],"ERROR":"rate"}}'),
                           ('rss', RSS.decode().replace('pubDate', 'when'))):
            self.assertFalse(ok(kind, body)['ok'], (kind, body))
        for kind, body in (('fedreg', '{"count":0}'), ('ctgov', '{"studies":[]}'), ('pubmed', '{"esearchresult":{"idlist":[]}}')):     # 정말 0건
            self.assertEqual(ok(kind, body), {'ok': True, 'read': 0, 'hit': 0}, kind)

    def test_dirty(self):
        item = '<item><title>Agentic checkout %s</title><link>%s</link><pubDate>%s</pubDate></item>'
        good = 'Mon, 21 Dec 2026 16:00:00 +0000'
        body = '<rss><channel>' + ''.join(item % x for x in (
            ('one &lt;img src=x onerror=a', 'https://x/1?utm_source=a', good), ('one', 'http://x/1/', good), ('one', 'https://x/1', good),     # 같은 글 셋
            ('js', 'javascript:alert(1)', good), ('ahead', 'https://x/2', 'Mon, 21 Dec 2037 16:00:00 +0000'), ('no such day', 'https://x/3', '2026-13-45'))) + '</channel></rss>'
        got, st = run([{'id': 'a', 'name': '가', 'kind': 'rss', 'url': 'https://x/f', 'pieces': ['ai-pay']}], body.encode())
        self.assertEqual((len(got), st['a'].get('ahead'), st['a'].get('undated')), (1, 1, 1))
        self.assertNotIn('<', got[0]['text'])
        self.assertEqual((P.day_of('20261399'), P.day_of('2026-12-32'), P.day_of('20261221')), (None, None, '2026-12-21'))

    def test_share_waits(self):
        """공개 원천이 없으면 하루 몫을 두지 않고, 칸 빠진 줄이 있어도 멈추지 않는다."""
        pid = T.pieces()[0]['id']
        with tempfile.TemporaryDirectory() as L:
            os.makedirs(os.path.join(L, 'future'))
            r = {'piece': pid, 'day': '2026-12-21', 'root': '리포트', 'nums': [], 'added': '2026-12-22', 'text': 'x'}
            T.append(os.path.join(L, 'future/traces.jsonl'), [{**r, 'key': f'k{i}'} for i in range(5)])
            one = lambda: next(p for p in T.week(L, dt.date(2026, 12, 23))['pieces'] if p['id'] == pid)  # noqa: E731
            self.assertEqual((one()['n'], one()['cut']), (5, 0))
            T.append(os.path.join(L, 'future/public.jsonl'), [{'key': 'broken'}, {**r, 'key': 'p', 'root': '공개 원천'}])
            self.assertEqual((one()['n'], one()['cut']), (3, 3))

    def test_odd_input(self):
        self.assertEqual((P.clean('adoption &gt; 20%'), P.clean('Fee &lt; 1% for <b>agentic</b> checkout <a href="x')), ('adoption > 20%', 'Fee < 1% for agentic checkout'))
        self.assertNotEqual(P.same('https://x/#/a/17'), P.same('https://x/#/a/18'))
        self.assertEqual(P.same('https://x/a#comments'), P.same('https://x/a'))
        with self.assertRaises(ValueError):     # 오류와 빈 목록이 함께 온 답은 0건이 아니다
            P.jget('u', lambda u: b'{"error": "maintenance", "studies": []}')
        s = {'id': 't', 'name': 't', 'kind': 'rss', 'url': 'https://x', 'pieces': ['mrd'], 'direct': True}
        items = ''.join(f'<item><title>t{i}</title><link>{u}</link><pubDate>2026-12-20</pubDate></item>' for i, u in enumerate(('https://x/1', 'HTTPS://x/2', 'https://[bad')))
        self.assertEqual(len(run([s], f'<rss>{items}</rss>'.encode())[0]), 2)

    def test_eurostat(self):
        s = {'id': 'e', 'name': '공장', 'kind': 'eurostat', 'url': 'https://e', 'pieces': ['factory-eye']}
        d = {'id': ['geo', 'time'], 'size': [1, 2], 'updated': '2026-12-10T23:00:00+0100', 'value': {'0': 2.74, '1': 3.14}, 'dimension': {'time': {'category': {'index': {'2024': 0, '2025': 1}}}}}
        a = run([s], json.dumps(d).encode())[0]
        self.assertEqual((a[0]['day'], a[0]['nums']), ('2026-12-10', ['2024년 2.74%, 2025년 3.14%']))
        d['updated'] = '2026-12-20T23:00:00+0100'
        self.assertEqual(run([s], json.dumps(d).encode())[0][0]['key'], a[0]['key'])      # 다시 올리기만 한 것은 새 흔적이 아니다
        d['value']['1'] = 3.2
        self.assertNotEqual(run([s], json.dumps(d).encode())[0][0]['key'], a[0]['key'])
        d['size'] = [2, 2]
        self.assertFalse(run([s], json.dumps(d).encode())[1]['e']['ok'])

    def test_find(self):
        f = {k: re.compile(v, re.I | re.S) for k, v in P.conf()['find'].items()}
        yes = {'ocs': 'Optical circuit switches cut power', 'crc-blood': 'Blood-based screening for colorectal cancer', 'ai-ads': 'Testing ads in ChatGPT',
               'gene-exvivo': 'Exagamglogene autotemcel in sickle cell disease', 'stable-shop': 'Managed stablecoin card program', 'heart-ct': 'Coronary CT angiography first'}
        no = {'ocs': 'Ethernet switch', 'crc-blood': 'Colonoscopy screening for colorectal cancer', 'ai-ads': 'ChatGPT adds memory', 'gene-exvivo': 'CRISPR in wheat',
              'stable-shop': 'Stablecoin reserves report', 'ai-pay': 'Agency payment rule', 'mrd': 'ctDNA for diagnosis', 'heart-ct': 'Cardiac MRI'}
        for k, t in yes.items():
            self.assertTrue(f[k].search(t), (k, t))
        for k, t in no.items():
            self.assertFalse(f[k].search(t), (k, t))


if __name__ == '__main__':
    unittest.main(verbosity=1)
