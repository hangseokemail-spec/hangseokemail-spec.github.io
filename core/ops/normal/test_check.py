#!/usr/bin/env python3
"""python3 core/ops/normal/test_check.py — 지어낸 자료를 하나씩 일부러 고장 내고 검사가 그것을 잡는지 본다(진짜 장부는 읽지 않음).

정상 사본은 모두 '정상'이어야 하고, 고장 낸 사본은 그 칸만 정해진 상태가 되어야 한다(다른 칸까지 함께 울리면 실패).
"""
import copy
import csv
import datetime as dt
import json
import os
import re
import sys
import tempfile
import unittest
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C  # noqa: E402

NOW = C.when('2026-12-23T11:00+09:00')      # 수요일. 마지막 미국 거래일은 12/22, 마감 뒤 다섯 시간
T = '2026-12-23T10:30:00+09:00'
CAL = {'us': {'close': '16:00', 'half_close': '13:00', 'half_days': ['2026-12-24'], 'closed': {f'2026-{x}': '' for x in ('01-01', '01-19', '02-16', '04-03', '05-25', '06-19', '07-03', '09-07', '11-26', '12-25')} | {'2027-01-01': ''}},
       'kr': {'close': '15:30', 'closed': {'2026-01-01': '', '2026-12-25': '', '2027-01-01': ''}}}
WAYS = ['up', 'mid', 'down']


def put(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False))


def ago(h):
    return (NOW - dt.timedelta(hours=h)).isoformat(timespec='seconds')


def chain(rows):
    prev = ''
    for i, r in enumerate(rows):
        r.update(n=i + 1, prev=prev)
        prev = r['sha'] = C.digest({k: v for k, v in r.items() if k != 'sha'})
    return rows


class World:
    """허브·장부·시세 창고 한 벌. h·l = {자리: 내용}, px = {종목: [일봉]}"""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        at = lambda *a: os.path.join(self.tmp.name, *a)      # noqa: E731
        self.hub, self.ledger, self.prices, self.out = at('hub'), at('ledger'), at('px'), at('out')
        feeds = {k: {'ok': True, 'at': T, 'why': ''} for k in C.STALE}
        close = [{'kind': 'close', 'on': x, 'day': '2026-12-22', 'state': '발표됨', 'in_at': T, 'v': {'close': 100.0, 'ma50': 99.0, 'ma200': 90.0}} for x in ('SPX', 'NDX')]
        earn = [{'kind': 'earn', 'on': f'ZZ{i}', 'day': '2027-01-20', 'state': '기다림', 'v': None} for i in range(98)]
        notes = [{'app': a, 'on': f'ZZ{i}', 'd': None if a == 'radar' else WAYS[i % 3], 'k': '답', 'at': T} for a in ('pb', 'ta', 'fund', 'radar') for i in range(100)]
        notes.append({'app': 'stance', 'on': 'MARKET', 'd': 'mid', 'k': '중간', 'at': T})
        judged = {'id': 'a1-1', 'why': '지어낸 판단'}
        log = [{'id': 'a1-1', 'account': 'a1', 'logged': T, 'rows': [{'t': 'ZZTOP', 'w': 60}, {'t': '379810', 'w': 40}], 'jsha': C.digest(judged)}]
        story = lambda i: {'id': f's{i}', 'rev': 1, 'on': ['ZZ1'], 'big': '토요일', 'sure': '보도', 'checked': True, 'line': '소식', 'first_at': ago(10), 'at': T, 'src': []}      # noqa: E731
        ask = {'key': 'k', 'at': ago(1), 'sha': 'S', 'ids': {'gpt': 'r1'}, 'asked': {'gpt': ago(1)}, 'accounts': ['a1']}
        self.h = {
            'core/calendar.json': CAL,
            'core/share/facts.py': 'STALE = ' + repr(C.STALE) + '\n',
            'core/share/facts.json': {'made': T, 'feeds': feeds, 'facts': close + earn},
            'core/share/board.json': {'made': T, 'apps': {a: {'asof': '2026-12-22', 'state': '정상'} for a in ('pb', 'ta', 'fund', 'radar', 'stance')}, 'notes': notes},
            'core/share/moves.json': {'made': T, 'seq': 40, 'moves': [{'n': i + 1, 'app': 'ta', 'on': f'ZZ{i}', 'turn': True, 'at': T, **({'rule': '계산법'} if i % 2 else {})} for i in range(40)]},
            'core/data/index_members.json': {'sp500': [f'{a}{b}' for a in 'ABCDEFGHIJKLMNOPQRST' for b in 'ABCDEFGHIJKLMNOPQRSTUVWXY'] + ['BRK-B'], 'sp500_asof': '2026-12-20'},
            'core/pb/sp500.json': {'checked': '2026-12-21', 'changes': []},
        }
        self.l = {
            'share/news.json': {'made': T, 'feeds': {k: {'name': k, 'ok': True, 'n': 5} for k in ('am', 'tg', 'judge')}, 'stories': [story(i) for i in range(20)]},
            'wealth/db/holdings.json': {'accounts': {f'a{i}': {'holdings': [{'ticker': 'ZZTOP', 'name': '지어낸회사', 'qty': 3}], 'cash': {}, 'updated': T} for i in range(1, 10)}},
            'wealth/turn/pledge_state.json': {'v': 2, 'at': T, 'hits': 3, 'bad': [], 'rows': [{'id': str(i), 'ticker': 'ZZTOP', 'accounts': ['a1'], 'ok': False} for i in range(10)]},
            'wealth/turn/pledge_hits.jsonl': [{'hit': str(i), 'id': '1', 'at': T, 'ticker': 'ZZTOP', 'accounts': ['a1']} for i in range(3)],
            'wealth/acct/purpose.json': {'accounts': {f'a{i}': {'kind': 'us', 'line': '목적', 'items': []} for i in range(1, 10)}},
            'wealth/acct/goals.json': {'made': T, 'plan': {}},
            'wealth/acct/log.jsonl': chain(log),
            'wealth/acct/judged/a1-1.json': judged,
            'wealth/acct/status.json': {'at': T, 'bad': [], 'ran': True},
            'wealth/acct/view.json': {'made': T, 'accounts': {f'a{i}': {'rec': {}, 'gap': {}} for i in range(1, 10)}},
            'wealth/acct/meet/k/ask.json': ask,
            'wealth/council-out/r1.gpt.json': {'id': 'r1', 'result': json.dumps({'sha': 'S', 'accounts': [{'account': 'a1'}]})},
        }
        self.px, cal = {}, None
        put(os.path.join(self.hub, 'core/calendar.json'), CAL)
        cal = C.Cal(self.hub)
        for t, mk, p in (('^GSPC', 'us', 7000), ('SPY', 'us', 700), ('ZZTOP', 'us', 50), ('KRW=X', 'us', 1333), ('379810', 'kr', 20000)):
            end = dt.date(2026, 12, 22)
            days = cal.days(cal.back(end, mk, 205), end, mk)
            self.px[t] = [{'date': d, 'open': p, 'high': p * 1.01, 'low': p * .99, 'close': p * (1 + .001 * (i % 3)), 'adjclose': p * (1 + .001 * (i % 3)), 'volume': 1, 'div': '', 'split': ''} for i, d in enumerate(days)]
        self.crit = {'items': [
            {'id': 'one', 'files': [{'repo': 'hub', 'path': 'app/index.json', 'time': 'made', 'job': 'one-daily', 'grace_min': 60, 'fields': ['rows[].t', 'by.*.v'], 'count': {'path': 'rows', 'min': 50, 'max': 200, 'drop_pct': 10},
                                    'ranges': [{'path': 'rows[].s', 'min': 0, 'max': 100}], 'values': [{'path': 'ok', 'in': [True]}]}]},
            {'id': 'two', 'files': [{'repo': 'ledger', 'path': 'app/hist.jsonl', 'how': 'jsonl', 'time': 'day', 'time_kind': 'asof_us', 'fields': ['day'], 'count': {'path': '@lines', 'min': 1, 'drop_pct': 0}}]},
            {'id': 'three', 'files': [{'repo': 'hub', 'path': 'app/day/2*.html', 'how': 'glob', 'time': '@name', 'time_kind': 'date', 'max_h': 30}]},
        ]}
        self.h['core/runner/jobs.json'] = {'jobs': [{'name': 'one-daily', 'cron': ['0 9 * * 2-6']}]}
        self.h['app/index.json'] = {'made': ago(1.5), 'ok': True, 'by': {'x': {'v': 1}}, 'rows': [{'t': i, 's': 50} for i in range(100)]}
        self.h['app/day/2026-12-23.html'] = '<p>글'
        self.l['app/hist.jsonl'] = [{'day': f'2026-12-{d}'} for d in (18, 21, 22)]

    def save(self):
        for root, files in ((self.hub, self.h), (self.ledger, self.l)):
            for p, o in files.items():
                q = os.path.join(root, p)
                if o is None:
                    os.path.exists(q) and os.remove(q)
                else:
                    put(q, '\n'.join(json.dumps(x, ensure_ascii=False) for x in o) + '\n' if p.endswith('.jsonl') and not isinstance(o, str) else o)
        for t, rows in self.px.items():
            q = os.path.join(self.prices, 'bars', t.replace('^', '_').replace('=', '~') + '.csv')
            os.makedirs(os.path.dirname(q), exist_ok=True)
            with open(q, 'w', encoding='utf-8', newline='') as f:
                w = csv.DictWriter(f, list(rows[0]) if rows else ['date'])
                w.writeheader()
                w.writerows(rows)
        put(os.path.join(self.tmp.name, 'crit.json'), self.crit)

    def run(self, minutes=0, **k):
        self.save()
        rows = C.run(self.hub, self.ledger, self.out, NOW + dt.timedelta(minutes=minutes), k.get('prices', self.prices), None, os.path.join(self.tmp.name, 'crit.json'), os.path.join(self.tmp.name, 'detail.json'))
        return {r['id']: r for r in rows}


def rename(o, a, b):
    o[b] = o.pop(a)


def last(w, t, **k):
    w.px[t][-1].update(k)


F, B, M, N = 'core/share/facts.json', 'core/share/board.json', 'core/share/moves.json', 'share/news.json'
HO, PS, PH, LG = 'wealth/db/holdings.json', 'wealth/turn/pledge_state.json', 'wealth/turn/pledge_hits.jsonl', 'wealth/acct/log.jsonl'
ST, VW, ASK, ANS = 'wealth/acct/status.json', 'wealth/acct/view.json', 'wealth/acct/meet/k/ask.json', 'wealth/council-out/r1.gpt.json'
IM = 'core/data/index_members.json'


def notes(w, app, keep):
    w.h[B]['notes'] = [n for i, n in enumerate(x for x in w.h[B]['notes'] if x['app'] == app) if i < keep] + [n for n in w.h[B]['notes'] if n['app'] != app]


def lean(w, app, share):
    for i, n in enumerate(x for x in w.h[B]['notes'] if x['app'] == app):
        n['d'] = 'up' if i < share else 'down'


def swap(w, n):
    s = w.h[IM]['sp500']
    w.h[IM]['sp500'] = s[n:] + [f'ZZ{chr(65 + i)}' for i in range(n)]


# (이름, 울려야 할 칸, 상태, 고장 내기). ★ = 기준표에서 엔진이 스스로 보지 않는다고 적은 것
CASES = [
    ('★ 사실이 하루에 25% 줄어듦', 'acct.facts', '고장', lambda w: w.h[F].update(facts=w.h[F]['facts'][:75])),
    ('사실의 칸 이름이 바뀜', 'acct.facts', '고장', lambda w: [rename(f, 'kind', 'type') for f in w.h[F]['facts']]),
    ('사실 한 줄에서만 칸이 빠짐', 'acct.facts', '고장', lambda w: w.h[F]['facts'][50].pop('state')),
    ('원천 시각이 묵음', 'acct.facts', '늦음', lambda w: w.h[F]['feeds']['radar'].update(at=ago(31))),
    ('원천을 읽지 못함', 'acct.facts', '고장', lambda w: w.h[F]['feeds']['press'].update(ok=False)),
    ('원천이 통째로 빠짐', 'acct.facts', '고장', lambda w: w.h[F]['feeds'].pop('calendar')),
    ('종가가 음수', 'acct.facts', '고장', lambda w: w.h[F]['facts'][0]['v'].update(close=-1)),
    ('발표된 사실에 받은 시각이 없음', 'acct.facts', '고장', lambda w: w.h[F]['facts'][0].pop('in_at')),
    ('사실 파일의 JSON이 깨짐', 'acct.facts', '고장', lambda w: w.h.update({F: '{"made": '})),
    ('★ pb 답이 하루에 11% 줄어듦', 'acct.board', '고장', lambda w: notes(w, 'pb', 89)),
    ('★ ta 답이 하루에 11% 줄어듦', 'acct.board', '고장', lambda w: notes(w, 'ta', 89)),
    ('★ fund 답이 하루에 11% 줄어듦', 'acct.board', '고장', lambda w: notes(w, 'fund', 89)),
    ('★ radar 답이 하루에 11% 줄어듦', 'acct.board', '고장', lambda w: notes(w, 'radar', 89)),
    ('★ 한 방향이 91%', 'acct.board', '고장', lambda w: lean(w, 'fund', 91)),
    ('방향에 모르는 말', 'acct.board', '고장', lambda w: w.h[B]['notes'][0].update(d='buy')),
    ('답의 칸 이름이 바뀜', 'acct.board', '고장', lambda w: [rename(n, 'd', 'dir') for n in w.h[B]['notes']]),
    ('방향이 모두 빔', 'acct.board', '고장', lambda w: [n.update(d=None) for n in w.h[B]['notes'] if n['app'] == 'ta']),
    ('게시판이 묵음', 'acct.board', '늦음', lambda w: [w.h[x].update(made=ago(27)) for x in (B, M)]),
    ('대세 협의체의 답이 없음', 'acct.board', '고장', lambda w: w.h[B].update(notes=[n for n in w.h[B]['notes'] if n['app'] != 'stance'])),
    ('★ seq가 줄어듦', 'acct.moves', '고장', lambda w: w.h[M].update(seq=39, moves=w.h[M]['moves'][:39])),
    ('★ n이 거꾸로 감', 'acct.moves', '고장', lambda w: w.h[M]['moves'][20].update(n=5)),
    ('계산법 표시(rule)의 이름이 바뀜', 'acct.moves', '고장', lambda w: [rename(m, 'rule', 'why_rule') for m in w.h[M]['moves'] if 'rule' in m]),
    ('게시판보다 앞서 만들어진 바뀐 답', 'acct.moves', '늦음', lambda w: w.h[M].update(made=ago(5))),
    ('★ 글은 있는데 사흘 동안 새 소식 0건', 'acct.news', '고장', lambda w: [s.update(first_at=ago(73)) for s in w.l[N]['stories']]),
    ('★ 소식 목록이 빔', 'acct.news', '고장', lambda w: w.l[N].update(stories=[])),
    ('소식 목록의 이름이 바뀜', 'acct.news', '고장', lambda w: rename(w.l[N], 'stories', 'items')),
    ('소식 원천이 멈춤', 'acct.news', '늦음', lambda w: w.l[N]['feeds']['tg'].update(ok=False)),
    ('소식 파일이 묵음', 'acct.news', '늦음', lambda w: w.l[N].update(made=ago(27))),
    ('★ 종가가 하루에 41% 떨어짐', 'acct.px', '고장', lambda w: last(w, 'ZZTOP', close=29.5, adjclose=29.5, low=29)),
    ('★ 지수의 200거래일 가운데 하루가 빠짐', 'acct.px', '고장', lambda w: w.px['^GSPC'].pop(-100)),
    ('지수가 200거래일이 안 됨', 'acct.px', '고장', lambda w: w.px.update({'^GSPC': w.px['^GSPC'][-150:]})),
    ('종가가 0', 'acct.px', '고장', lambda w: last(w, 'ZZTOP', close=0)),
    ('종가의 칸 이름이 바뀜', 'acct.px', '고장', lambda w: [rename(r, 'adjclose', 'adj') for r in w.px['ZZTOP']]),
    ('종가가 이틀 묵음', 'acct.px', '늦음', lambda w: w.px.update(ZZTOP=w.px['ZZTOP'][:-2])),
    ('국내 종가가 묵음', 'acct.px', '늦음', lambda w: w.px.update({'379810': w.px['379810'][:-1]})),
    ('★ 환율이 1,800원을 넘음', 'acct.fx', '고장', lambda w: [r.update(close=1801) for r in w.px['KRW=X']]),
    ('★ 환율이 1,000원 아래', 'acct.fx', '고장', lambda w: [r.update(close=999) for r in w.px['KRW=X']]),
    ('★ 환율이 하루에 4% 움직임', 'acct.fx', '고장', lambda w: last(w, 'KRW=X', close=1333 * 1.04)),
    ('환율이 묵음', 'acct.fx', '늦음', lambda w: w.px.update({'KRW=X': w.px['KRW=X'][:-2]})),
    ('★ 명단이 일주일 넘게 묵음', 'acct.sp500', '늦음', lambda w: (w.h[IM].update(sp500_asof='2026-12-14'), w.h['core/pb/sp500.json'].update(checked='2026-12-14'))),
    ('★ 명단이 하루에 6개 바뀜', 'acct.sp500', '고장', lambda w: swap(w, 6)),
    ('명단이 479개', 'acct.sp500', '고장', lambda w: w.h[IM].update(sp500=w.h[IM]['sp500'][:479])),
    ('티커가 점 표기', 'acct.sp500', '고장', lambda w: w.h[IM]['sp500'].__setitem__(-1, 'BRK.B')),
    ('★ 계좌가 8개', 'acct.holdings', '고장', lambda w: w.l[HO]['accounts'].pop('a9')),
    ('★ 수량이 음수', 'acct.holdings', '고장', lambda w: w.l[HO]['accounts']['a2']['holdings'][0].update(qty=-1)),
    ('★ 계좌 넷이 한꺼번에 빔', 'acct.holdings', '고장', lambda w: [w.l[HO]['accounts'][f'a{i}'].update(holdings=[]) for i in range(1, 5)]),
    ('보유의 칸 이름이 바뀜', 'acct.holdings', '고장', lambda w: [rename(x['holdings'][0], 'qty', 'shares') for x in w.l[HO]['accounts'].values()]),
    ('보유 장부의 JSON이 깨짐', 'acct.holdings', '고장', lambda w: w.l.update({HO: '{]'})),
    ('★ 약정 줄이 하나 줄어듦', 'acct.pledge', '고장', lambda w: w.l[PS]['rows'].pop()),
    ('약정 결과가 묵음', 'acct.pledge', '늦음', lambda w: w.l[PS].update(at=ago(3.5))),
    ('약정 결과의 판이 다름', 'acct.pledge', '고장', lambda w: w.l[PS].update(v=3)),
    ('약정 줄의 칸 이름이 바뀜', 'acct.pledge', '고장', lambda w: [rename(r, 'ticker', 'sym') for r in w.l[PS]['rows']]),
    ('★ 닿은 기록이 한 줄 줄어듦', 'acct.hits', '고장', lambda w: w.l[PH].pop()),
    ('★ 닿은 기록 파일이 사라짐', 'acct.hits', '고장', lambda w: w.l.update({PH: None})),
    ('닿은 기록의 줄이 깨짐', 'acct.hits', '고장', lambda w: w.l.update({PH: '{"hit": 1}\n{"hi'})),
    ('목적 파일이 깨짐', 'acct.purpose', '고장', lambda w: w.l.update({'wealth/acct/purpose.json': '{'})),
    ('목표 파일의 plan이 빠짐', 'acct.purpose', '고장', lambda w: w.l['wealth/acct/goals.json'].pop('plan')),
    ('추천 기록을 나중에 고침', 'acct.log', '고장', lambda w: w.l[LG][0]['rows'][0].update(w=61)),
    ('판단 파일을 나중에 고침', 'acct.log', '고장', lambda w: w.l['wealth/acct/judged/a1-1.json'].update(why='고침')),
    ('엔진이 세 시간 멈춤', 'acct.engine', '늦음', lambda w: w.l[ST].update(at=ago(3))),
    ('화면이 여섯 시간 묵음', 'acct.engine', '고장', lambda w: w.l[VW].update(made=ago(6))),
    ('만든 시각이 앞날', 'acct.engine', '고장', lambda w: w.l[ST].update(at=ago(-2))),
    ('★ 물은 지 아홉 시간이 지나도 답이 없음', 'acct.council', '고장', lambda w: (w.l[ASK]['asked'].update(gpt=ago(9)), w.l.update({ANS: None}))),
    ('물은 지 다섯 시간', 'acct.council', '늦음', lambda w: (w.l[ASK]['asked'].update(gpt=ago(5)), w.l.update({ANS: None}))),
    ('답의 지문이 다름', 'acct.council', '고장', lambda w: w.l[ANS].update(result='{"sha": "X", "accounts": []}')),
    ('노선: 칸 이름이 바뀜', 'one', '고장', lambda w: [rename(r, 't', 'ticker') for r in w.h['app/index.json']['rows']]),
    ('노선: 건수가 20% 줄어듦', 'one', '고장', lambda w: w.h['app/index.json'].update(rows=w.h['app/index.json']['rows'][:80])),
    ('노선: 범위 밖 값', 'one', '고장', lambda w: w.h['app/index.json']['rows'][3].update(s=101)),
    ('노선: 정해진 말이 아님', 'one', '고장', lambda w: w.h['app/index.json'].update(ok=False)),
    ('노선: 예정 시각에 돌지 않음', 'one', '늦음', lambda w: w.h['app/index.json'].update(made=ago(26))),
    ('노선: 시각 칸이 사라짐', 'one', '고장', lambda w: w.h['app/index.json'].pop('made')),
    ('노선: 파일이 사라짐', 'one', '고장', lambda w: w.h.update({'app/index.json': None})),
    ('노선: 작업 이름이 바뀜', 'one', '모름', lambda w: w.h['core/runner/jobs.json']['jobs'][0].update(name='x')),
    ('노선: 덧붙이기 파일이 한 줄 줄어듦', 'two', '고장', lambda w: w.l['app/hist.jsonl'].pop(0)),
    ('노선: 자료 날짜가 하루 묵음', 'two', '늦음', lambda w: w.l['app/hist.jsonl'][-1].update(day='2026-12-18')),
    ('노선: 날짜 이름 파일이 나오지 않음', 'three', '늦음', lambda w: w.h.update({'app/day/2026-12-23.html': None, 'app/day/2026-12-21.html': '<p>'})),
]


class Break(unittest.TestCase):
    pass


def one(name, id, state, fn):
    def test(self):
        w = World()
        first = w.run()
        self.assertEqual({}, {k: v for k, v in first.items() if v['state'] != '정상'}, '고장 내기 전에 정상이 아님')
        fn(w)
        got = {k: v['state'] for k, v in w.run(10).items() if v['state'] != '정상'}
        want = {id: state} | ({'acct': state} if id.startswith('acct.') else {})
        self.assertEqual(want, got, name)
    test.__doc__ = f'{name} → {id} {state}'
    return test


for i, x in enumerate(CASES):
    setattr(Break, f'test_{i:02d}', one(*x))


class Rest(unittest.TestCase):
    def test_same_twice(self):
        """고치지 않고 여러 번 돌려도 정상"""
        w = World()
        for m in (0, 10, 20):
            self.assertEqual({'정상'}, {r['state'] for r in w.run(m).values()})

    def test_edges(self):
        """기준에 딱 걸친 값은 정상(20%·10%·90%·5개·3개·3%)"""
        w = World()
        w.run()
        w.h[F]['facts'] = w.h[F]['facts'][:80]
        notes(w, 'pb', 90)
        lean(w, 'fund', 90)
        swap(w, 5)
        for i in (1, 2, 3):
            w.l[HO]['accounts'][f'a{i}']['holdings'] = []
        last(w, 'KRW=X', close=w.px['KRW=X'][-2]['close'] * 1.029)
        self.assertEqual({}, {k: v for k, v in w.run(10).items() if v['state'] != '정상'})

    def test_slow_leak(self):
        """10분마다 조금씩 줄어도 하루치를 모아 잡는다"""
        w = World()
        w.run()
        for i in range(1, 6):
            w.h[F]['facts'] = w.h[F]['facts'][:100 - 5 * i]
            got = w.run(10 * i)['acct.facts']['state']
        self.assertEqual('고장', got)

    def test_append_only_stays(self):
        """덧붙이기 파일이 줄면 되돌아올 때까지 계속 알린다(다음 회차에 조용해지지 않음)"""
        w = World()
        w.run()
        kept = w.l['app/hist.jsonl'].pop(0)
        self.assertEqual(['고장'] * 3, [w.run(m)['two']['state'] for m in (10, 20, 30)])
        w.l['app/hist.jsonl'].insert(0, kept)
        self.assertEqual('정상', w.run(40)['two']['state'])

    def test_engine_bad_for_a_day(self):
        """★ 엔진이 같은 글을 하루 넘게 알리면 사람이 볼 일. 숫자만 바뀐 글은 같은 글이다"""
        w = World()
        fresh = lambda m: (NOW + dt.timedelta(minutes=m)).isoformat()      # noqa: E731
        def go(m, bad):      # noqa: E306
            w.l[ST].update(at=fresh(m), bad=bad)
            w.l[VW].update(made=fresh(m))
            return w.run(m)['acct.engine']['state']
        self.assertEqual('정상', go(0, ['시세가 빠진 종목 3개']))
        self.assertEqual('정상', go(23 * 60, ['시세가 빠진 종목 4개']))
        self.assertEqual('고장', go(25 * 60, ['시세가 빠진 종목 5개']))
        self.assertEqual('정상', go(26 * 60, []))
        self.assertEqual('정상', go(27 * 60, ['시세가 빠진 종목 5개']))

    def test_split(self):
        """배당 반영 값만 멀쩡한 액면분할도 알린다"""
        w = World()
        last(w, 'ZZTOP', close=25, low=24)
        self.assertIn('액면분할', w.run()['acct.px']['why'])

    def test_new_listing(self):
        """갓 상장한 종목은 상장한 날부터만 본다"""
        w = World()
        w.px['ZZTOP'] = w.px['ZZTOP'][-15:]
        self.assertEqual('정상', w.run()['acct.px']['state'])

    def test_holiday(self):
        """미국 휴장(12/25)과 주말에는 앞 거래일 종가가 정상, 새 종가가 나올 때가 지나면 늦음"""
        d = World()
        d.save()
        c = C.Cal(d.hub)
        self.assertEqual('2026-12-24', str(c.last('us', C.when('2026-12-28T20:00+09:00'), 12)))
        self.assertEqual('2026-12-28', str(c.last('us', C.when('2026-12-29T18:30+09:00'), 12)))
        self.assertEqual('2026-12-25T03:00:00+09:00', c.close(dt.date(2026, 12, 24), 'us').isoformat())
        self.assertEqual('2026-07-02T05:00:00+09:00', c.close(dt.date(2026, 7, 1), 'us').isoformat())

    def test_cron(self):
        f = lambda c, t, **k: str(C.last_fire(c, C.when(t), **k))[:16]      # noqa: E731
        self.assertEqual('2026-12-19 09:05', f('5 9 * * 2-6', '2026-12-21T10:00'))      # 월요일 → 앞 토요일
        self.assertEqual('2026-12-20 06:57', f(['57 6 * * 0'], '2026-12-23T10:00'))
        self.assertEqual('2026-12-20 06:57', f(['57 6 * * 7'], '2026-12-23T10:00'))
        self.assertEqual('2026-12-23 09:40', f('*/20 9 * * *', '2026-12-23T09:59'))
        self.assertEqual('2026-12-22 20:20', f('20 9-20/11 * * *', '2026-12-23T09:00'))
        self.assertEqual('2026-12-25 08:27', f('27 8 * * 2-6', '2026-12-26T10:00', runs=lambda d: d.day != 26))
        self.assertEqual('None', str(C.last_fire([], NOW)))

    def test_public_is_clean(self):
        """공개 결과에 종목·수량·계좌가 없고, last.json에는 숫자만 있다"""
        w = World()
        w.run()
        w.l[HO]['accounts']['a2']['holdings'][0]['qty'] = -77
        w.l[HO]['accounts'].pop('a9')
        w.l[PH].pop()
        w.l[LG][0]['rows'][0]['w'] = 61
        last(w, 'ZZTOP', close=1, adjclose=1)
        w.run(10)
        with open(os.path.join(w.out, 'normal.json'), encoding='utf-8') as f:
            pub = f.read()
        for x in ('ZZTOP', '379810', '지어낸회사', '-77', 'a1-1', 'a2'):
            self.assertNotIn(x, pub)
        self.assertEqual({'id', 'state', 'why', 'at'}, set().union(*(r.keys() for r in json.loads(pub)['rows'])))
        with open(os.path.join(w.out, 'last.json'), encoding='utf-8') as f:
            box = f.read()
        flat = lambda v: all(map(flat, v)) if isinstance(v, list) else isinstance(v, (int, float))      # noqa: E731
        self.assertTrue(all(flat(v) for v in json.loads(box)['n'].values()))
        self.assertNotIn('ZZTOP', box)
        with open(os.path.join(w.tmp.name, 'detail.json'), encoding='utf-8') as f:
            self.assertIn('ZZTOP', f.read())

    def test_scrub(self):
        r = C.scrub({'why': '앱 MU의 답'}, {'MU'})
        self.assertNotIn('MU', r['why'])
        self.assertEqual('S&P 500', C.scrub({'why': 'S&P 500'}, {'P', 'S'})['why'])

    def test_no_prices(self):
        """시세 창고도 허브 종가도 볼 수 없으면 정상이 아니라 모름"""
        r = World().run(prices=None)
        self.assertEqual(('모름', '모름'), (r['acct.px']['state'], r['acct.fx']['state']))

    def test_last_broken(self):
        w = World()
        w.run()
        put(os.path.join(w.out, 'last.json'), '{')
        self.assertEqual('고장', w.run(10)['check']['state'])
        self.assertEqual('정상', w.run(20)['check']['state'])

    def test_strange_shape(self):
        """모양이 통째로 달라도 검사가 멈추지 않고 그 칸만 고장"""
        for p in (F, B, M, IM):
            for o in ([], {}, 'null', '3'):
                w = World()
                w.h[p] = copy.deepcopy(o)
                r = w.run()
                self.assertEqual('고장', r[{F: 'acct.facts', B: 'acct.board', M: 'acct.moves', IM: 'acct.sp500'}[p]]['state'], (p, o))
        for p, k in ((N, 'news'), (HO, 'holdings'), (PS, 'pledge'), (ST, 'engine'), (LG, 'log')):
            w = World()
            w.l[p] = 'null'
            self.assertEqual('고장', w.run()[f'acct.{k}']['state'], p)

    def test_ahead(self):
        """전날 만든 다음 날 장은 ahead_h 안이면 정상, 넘으면 고장"""
        now = C.dt.datetime(2026, 12, 28, 22, 50, tzinfo=C.KST)
        for day, h, ok in (('2026-12-29', 24, True), ('2026-12-29', 0, False), ('2026-12-30', 24, False)):
            it = C.Item('x', '')
            C.fresh(it, now, day, 57, '자료가', ahead=h)
            self.assertEqual(it.row()['state'] == C.OK, ok, (day, h))

    def test_criteria(self):
        """진짜 criteria.json이 틀에 맞고 노선 27개가 다 있으며 근거 줄이 적혀 있다"""
        with open(os.path.join(C.HERE, 'criteria.json'), encoding='utf-8') as f:
            items = json.load(f)['items']
        ids = 's_text s_rep s_earn s_px s_mac s_big brief seoko research future radar fund ta chart top100 etf guru regime stance criteria wind pb ports alert score evo mem'.split()
        self.assertEqual(sorted(ids), sorted(i['id'] for i in items))
        known = {'repo', 'path', 'how', 'time', 'time_kind', 'job', 'grace_min', 'max_h', 'ahead_h', 'late_days', 'after_us', 'fresh', 'fields', 'count', 'ranges', 'values', 'evidence', 'note'}
        for i in items:
            self.assertTrue(i['files'] or i['unknown'], i['id'])
            for x in i['files']:
                at = (i['id'], x['path'])
                self.assertLessEqual(set(x), known, at)
                self.assertTrue(x['evidence'] and any(re.search(r'\.\w+:\d+|jobs.json|코드 줄은 없음', e) for e in x['evidence']), at)
                self.assertIn(x['repo'], ('hub', 'ledger', 'server', 'top100', 'seoks', 'guru13f'), at)
                self.assertIn(x.get('time_kind', 'at'), ('at', 'date', 'asof_us', 'asof_kr'), at)
                dated = str(x.get('time_kind')).startswith('asof')
                self.assertTrue(not x.get('time') or x.get('fresh') == 'none' or dated or x.get('job') or x.get('max_h'), at)


warnings.simplefilter('ignore', ResourceWarning)      # 임시 폴더는 저절로 지워진다
if __name__ == '__main__':
    unittest.main(warnings='ignore')
