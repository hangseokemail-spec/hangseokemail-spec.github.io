"""deep.py 시험 — 가짜 장부로 넘기기 → 읽기 → 닫기, 빠진 날 메우기, 채점. python3 core/reports/test_deep.py"""
import datetime as dt, json, os, sys, tempfile, types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card as C, daily10 as P, deep as D  # noqa: E402

root = tempfile.mkdtemp()
L, hub = root + '/L', root + '/hub'
D.HUB = hub
D.STORE = root
C.RUNS = root + '/runs'
T = dt.datetime(2026, 12, 25, 17, 15, tzinfo=D.KST)
clock = [T]
D.now = lambda: clock[0]
BODY = '첫 쪽 요약. 매출 38.5% 증가\f' + '전력 수요 1,250MW, 비중 12.4%, 단가 77달러. ' * 80
P.pdf_text = lambda p, last=None: BODY
C.jsave(L + '/reports/global/index.json', {'items': {str(i) * 32: {'date': '2026-12-24', 'broker': '스티펠', 'title': f'리포트-{i}', 'pages': i + 2, 'kind': 'note' if i == 3 else 'macro',
        'tickers': ['NVDA'] if i == 3 else [], 'at': '2026-12-24T17:00+09:00', 'server_pdf': 'x.pdf'} for i in range(5)}})
open(root + '/x.pdf', 'w').close()
A = lambda **k: types.SimpleNamespace(**{'ledger': L, 'force': False, 'date': '', 'read': '', 'tokens': '', 'note': '', 'ids': [], **k})
reads = []
C.make_card = lambda m, t, r: (reads.append(m['id']), (mk(m['id'], deep=False), 'gemini-cli'))[1]
C.put_doc = lambda c: None
C.own_take, C.own_end = (lambda c: (True, None)), (lambda *a: None)
C.claude_read = lambda m, t, w: (mk(m['id'], deep=False), 'claude-work')
C.budget_ok = lambda e=1: True


def mk(cid, deep=True):
    c = {'id': cid, 'reader': 'claude-b', 'thesis': 't', 'flow': [], 'us_take': [], 'assumptions': [], 'counter': 'c', 'tickers': ['NVDA'], 'tags': [], 'stance': {}, 'vs_consensus': '',
         'nums': [{'id': 'n1', 'value': '38.5'}, {'id': 'n2', 'value': '1,250'}, {'id': 'n3', 'value': '12.4'}]}
    if deep:
        c['deep'] = {'baseline': '첫 쪽에는 매출이 크게 늘었다는 말만 있고 어디서 늘었는지는 나와 있지 않다. 비중도 없다.', 'new': [{'what': '비중', 'nums': ['n3']}], 'missed': [], 'against': [{'what': 'x'}],
                     'delta': [{'app': 'radar', 'target': 'NVDA', 'before': 'a', 'after': 'b'}],
                     'predict': [{'id': 'p1', 'by': 'b', 'what': 'w', 'measure': 'm', 'yes_if': 'y', 'p': 80, 'base': 50, 'due': '2027-01-10'}], 'none': {'missed': '없음'}}
    return c


# ① 넘기기: 하루 한 장, 공개 일감에 제목이 없음
assert D.due(L, T) and not D.due(L, T.replace(hour=16))
D.tick(A()); D.tick(A())
inbox = os.listdir(hub + '/core/b/inbox')
assert len(inbox) == 1 and '리포트-' not in open(hub + '/core/b/inbox/' + inbox[0]).read()
q = D.queue(L); c = q['days']['2026-12-25']['cands']
assert len(c) == 5 and D.active(L)
# ② 읽고 닫기
bad = mk(c[0]); bad['nums'][0]['value'] = '999'; bad['deep']['delta'][0]['after'] = '지금 사야 한다'
e = ' '.join(D.problems(bad, D.src_text(L, c[0])))
assert '못 찾은 숫자' in e and '협의체' in e
for x in c[:2]:
    C.jsave(C.card_path(L, x), mk(x)); assert D.problems(mk(x), D.src_text(L, x)) == []
assert D.cmd_close(A(read=c[0])) == 1                       # 토큰 없이는 못 닫음
tk = json.dumps({x: {'total': 50000, 'how': '문맥차'} for x in c[:2]})
assert D.cmd_close(A(read=','.join(c[:2]), tokens=tk)) == 0
C.cmd_import(types.SimpleNamespace(ledger=L))               # 서버 검사·색인: 원문 글은 남고 숫자는 확인됨
assert C.jload(C.card_path(L, c[0]), {})['check']['ok'] and D.src_text(L, c[0])
C.cmd_import(types.SimpleNamespace(ledger=L))
D.tick(A())
assert len(os.listdir(L + '/reports/deep/pair')) == 2 and not reads
# ③ 다음 날 B가 빠짐 → 6시간 전에는 기다리고, 지나면 서버가 두 편, 읽은 것은 후보에서 빠짐
clock[0] = T + dt.timedelta(days=1); D.tick(A())
q = D.queue(L); c2 = q['days']['2026-12-26']['cands']
assert len(c2) == 3 and not set(c2) & set(c[:2])
clock[0] += dt.timedelta(hours=5); D.tick(A()); assert not reads
clock[0] += dt.timedelta(hours=2); D.tick(A()); assert len(reads) == 2
d = D.day_file(L, '2026-12-26'); assert d['missed'] and d['by'] == 'server'
assert not D.due(L, clock[0].replace(hour=9, day=27))
# ④ 일요일 되짚기·채점
clock[0] = dt.datetime(2026, 12, 27, 10, 30, tzinfo=D.KST); D.tick(A()); D.tick(A())
assert sum('되짚기' in f for f in os.listdir(hub + '/core/b/inbox')) == 1
C.jsave(L + '/reports/deep/review/2026-W52.json', {'reports': [{'id': c[0], 'new_ok': 1, 'changed_ok': True, 'predict': [{'id': 'p1', 'result': '맞음'}]}]})
C.jsave(L + '/reports/deep/review/2026-W53.json', {'reports': [{'id': c[0], 'better_than_server': True}]})
s = D.score(L, clock[0])
assert s['n_read'] == 2 and s['days'] == {'all': 2, 'b': 1, 'missed': ['2026-12-26']}
assert s['new'] == {'judged': 1, 'ok': 1} and s['use']['changed'] == 1 and s['tokens']['b_per_report'] == 50000
assert s['predict']['brier'] == 0.04 and s['predict']['brier_base'] == 0.25
assert D.cmd_find(A(ids=['NVDA'])) == 0
clock[0] = dt.datetime(2027, 1, 22, 17, 30, tzinfo=D.KST); D.tick(A()); D.tick(A())
assert sum('판정' in f for f in os.listdir(hub + '/core/b/inbox')) == 1
# 밀린 것 한꺼번에: 매일 몫은 남기고 겹치지 않게 나누며, 한 번만 넘기고 다음 날 후보에서 빠진다
L = root + '/L2'
inb = hub + '/core/b/inbox'
C.jsave(L + '/reports/global/index.json', {'items': {f'{i:032d}'[::-1]: {'date': '2026-12-24', 'broker': '스티펠', 'title': f'리포트-{i}', 'pages': i + 2, 'kind': 'macro', 'tickers': [], 'at': clock[0].isoformat(), 'server_pdf': 'x.pdf'} for i in range(40)}})
q, before = D.queue(L), set(os.listdir(inb))
os.makedirs(hub + '/core/runner/kick', exist_ok=True)
open(hub + '/core/runner/kick/report-deep.txt', 'w').write('다시 돌리기\nbulk 1225\n')
assert D.bulk_asked(q) == '1225'
D.bulk(L, q, clock[0], '1225')
new = [open(f'{inb}/{x}').read() for x in set(os.listdir(inb)) - before]
got = [k for k, r in q['items'].items() if r.get('bulk')]
assert len(new) == 3 and len(got) == 26 and all('- 바로 B: 예' in x and '리포트-' not in x.replace('밀린리포트-', '') for x in new) and D.bulk_asked(q) is None
assert len(D.candidates(L, q, clock[0])) == 14 and not {r['id'] for r in D.candidates(L, q, clock[0])} & set(got)
assert D.problems(mk(got[0], deep=False), D.src_text(L, got[0]), True) == [] and D.problems(mk(got[0]), D.src_text(L, got[0]), True)
print('통과')
