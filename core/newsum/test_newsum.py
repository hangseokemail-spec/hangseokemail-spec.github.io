"""python3 core/newsum/test_newsum.py: 임시 폴더에서 재료 모으기, 막기, 대조, 장부와 대기판, 다음 날까지 돌려 본다."""
import copy, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import newsum as N

T = tempfile.mkdtemp()
N.INBOX, N.HOLD, N.ORDERS, N.CHAT = T + '/in', T + '/hold', T + '/ORDERS.md', T + '/chat'
nd, led = T + '/nd', T + '/led'
RAW = '금융위원회가 해약환급금준비금 규제를 완화해 약 39조원이 6년에 걸쳐 이익잉여금으로 환입된다.'
hk = lambda i, t, **k: {'time': t, 'title': f'제목 {i}', 'url': f'https://www.hankyung.com/article/{i}', 'summary': RAW, 'by': 'pickle', **k}
N.jsave(nd + '/data/raw/2026-12-29/hankyung_evening.json', {'articles': [hk(1, '2026-12-29 17:00'), hk(2, '2026-12-29 18:00'), hk(3, '2026-12-29 18:00', by='pc'), hk(4, '2026-12-20 09:00')]})
g = lambda i, **k: {'url': f'https://x.com/aa/status/{i}', 'author': '@aa', 'posted': '2026-12-29T16:00:00.000Z', 'text': 'we saw 39', 'ko': '', 'view': 2, **k}
N.jsave(N.INBOX + '/2026-12-30.json', {'items': [g(1), g(1), g(2), g(3, watch=True, view=0)]})
N.jsave(led + '/reports/global/index.json', {'items': [{'title': '금리-전망'}]})
N.jsave(led + '/reports/cards/2026-12/a.json', {'title': '금리 전망', 'broker': '가나증권', 'made_at': '2026-12-29T18:10+09:00', 'date': '2026-12-29', 'thesis': '논지', 'counter': '반대'})
open(N.ORDERS, 'w').write('판: **옛날**\n<!-- NEXT -->\n- 옛 글\n<!-- /NEXT -->\n끝')
b = N.Box('2026-12-30', nd, led)
assert [r['id'] for r in b.rows] == ['p1', 'p2', 'p3', 'g1', 'g2'], b.rows
assert b.by['g1']['time'] == '2026-12-30 01:00'
S = '보험사가 따로 쌓아 두던 돈 39조 원을 여섯 해에 나눠 이익으로 되돌릴 수 있게 규정이 바뀐다.'
I = lambda **k: {'topic': '시장과 금리', 'title': '보험사 준비금 39조 원 풀린다', 'sum': S, 'level': '사실', 'refs': ['p1'], 'proof': [], **k}
pg = {'line': '보험사에 묶여 있던 돈 39조 원이 풀린다', 'items': [I(refs=['p1', 'g1'], rel='보탬', sides={'p': '규정이 1월에 바뀐다고 기사가 전했다', 'g': '39라는 숫자를 직접 봤다고 적었다'}), I(refs=['p2']), I(refs=['g2'])], 'to_grok': ['현장 글을 더 찾는다']}
bad = lambda f: (lambda q: (f(q), N.errors(q, b))[1])(copy.deepcopy(pg))
assert not N.errors(copy.deepcopy(pg), b), N.errors(copy.deepcopy(pg), b)
assert bad(lambda q: q['items'][0].update(refs=['p9']))
assert bad(lambda q: q['items'][1].update(refs=['p1']))
assert bad(lambda q: q['items'][0].update(rel=''))
assert any('옮김' in x for x in bad(lambda q: q['items'][1].update(sum=RAW)))
assert bad(lambda q: q['items'][1].update(proof=[{'name': '엑스', 'url': 'https://x.com/aa/status/1'}]))
assert not N.put_write(b, copy.deepcopy(pg), '아스트라')
assert N.jload(led + '/newsum/days/2026-12-30.json')['verified'] is None and not os.path.exists(led + '/newsum/latest.json') and not N.done('2026-12-30')
assert '현장 글을 더' in open(N.ORDERS).read() and '옛 글' not in open(N.ORDERS).read()
pub = N.ask(b, 'verify', public=True)
assert RAW not in pub and 'hankyung.com/article/1' in pub and RAW in N.ask(b, 'verify')
assert N.put_verify(b, {'rows': []}, '아스트라') and N.put_verify(b, {'rows': [{'n': 1}]}, '네온')
assert not N.put_verify(b, {'line': '보험사 돈 39조 원이 여섯 해에 걸쳐 풀린다', 'rows': [{'n': 1, 'ok': True, 'level': '주장', 'fix': {'p': '규정이 내년 1월에 바뀐다고 기사가 전했다'}}, {'n': 2, 'block': '틀림'}, {'n': 3, 'block': '제목이 셈', 'fix': {'title': '보험사 준비금 39조 원 풀릴 듯'}}]}, '네온')
x = N.jload(N.HOLD + '/2026-12-30/x.json')
assert N.done('2026-12-30') and [i['id'] for i in x['items']] == ['2026-12-30-01', '2026-12-30-02'] and x['items'][0]['level'] == '주장' and x['items'][0]['sides']['p'].startswith('규정이 내년')
assert x['line'].endswith('걸쳐 풀린다')
assert RAW not in json.dumps(x, ensure_ascii=False) and x['read'] == {'피클': 3, '그록봇': 2}
# 다음 날: 어제 읽은 것은 다시 나오지 않는다
N.jsave(N.INBOX + '/2026-12-31.json', {'items': [g(1), g(7)]})
c = N.Box('2026-12-31', nd, led)
assert [r['url'][-1] for r in c.rows] == ['7'], c.rows
# 네온이 막히면 채팅에 맡기고 기다린다
N.put_write(b, copy.deepcopy(pg), '아스트라')
def stop(*_):
    raise RuntimeError('한도')
N.neon, N.now = stop, lambda: N.dt.datetime(2026, 12, 30, 5, 10, tzinfo=N.KST)
assert N.second(b) == (None, '') and RAW not in open(N.CHAT + '/req/newsum-2026-12-30.md').read()
os.makedirs(N.CHAT + '/out')
open(N.CHAT + '/out/newsum-2026-12-30.md', 'w').write('답\n```json\n{"rows":[]}\n```')
assert N.second(b) == ({'rows': []}, '제미나이 채팅')
print('통과')
