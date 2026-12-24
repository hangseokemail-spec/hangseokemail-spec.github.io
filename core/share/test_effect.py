#!/usr/bin/env python3
"""python3 core/share/test_effect.py — 지어낸 소식과 답으로 잇기, 올리지 못하게 막기, 거두기, 멈춤 표시를 확인한다. AI는 부르지 않는다"""
import json
import os
import tempfile

import effect as E

NOW = '2026-12-24T09:00:00+09:00'


def put(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, 'w'), ensure_ascii=False)


def story(i, on, **k):
    return {'id': f's{i}', 'n': i, 'rev': 1, 'on': on, 'line': '올해 매출 전망을 100억 달러에서 80억 달러로 낮췄다.', 'kind': '전망', 'big': '바로', 'sure': '확인', 'dir': '나쁨', 'fact_day': '2026-12-22', 'first_at': NOW, 'at': NOW,
            'why': '성장 추정이 맞는지 봐야 한다', 'origins': ['회사 발표'], 'rooms': ['비밀방'], 'checked': True, 'open': True, 'src': [{'name': '비밀방', 'url': 'https://t.me/hidden/1'}, {'name': '한경', 'url': 'https://www.hankyung.com/1'}, {'name': 'SEC', 'url': 'https://www.sec.gov/1'}], **k}


def setup(stories, ok=True, a='buy', end='2026-09-30'):
    d = tempfile.mkdtemp()
    hub, L = f'{d}/hub', f'{d}/ledger'
    os.makedirs(f'{L}/wealth')
    put(f'{hub}/pb/board.json', {'rows': [{'t': t, 'n': t + '사', 'px': 50, 'buy': {'a': a, 'line': '해마다 9.6%를 기대합니다.', 'why': ['가격이 적당합니다.']}} for t in ('AAA', 'BBB')]})
    put(f'{hub}/fund/index.json', {'rows': [{'t': t, 'n': t + '사', 'st': 'ok', 'entry': a, 'end': end, 'price': 50, 'er': .096, 'g5': .05, 'm': .2, 'label': '싼 편'} for t in ('AAA', 'BBB')]})
    put(f'{L}/share/news.json', {'made': NOW, 'feeds': {'judge': {'name': 'AI 판단', 'ok': ok}}, 'stories': stories})
    return hub, L


class AI:
    def __init__(self, pb, fund):
        self.a, self.q = {'석스 콜의 마지막': pb, '펀더멘털 저울의': fund}, []

    def __call__(self, step, system, user):
        self.q.append(user)
        x = next(v for k, v in self.a.items() if k in system)
        return json.dumps([{'id': str(i + 1), 'line': '매출 전망을 80억 달러로 낮춰 성장 추정이 흔들린다.', 'settle': '다음 분기 매출', **x} for i in range(user.count('지금: '))])


def go(hub, L, ai, now=NOW):
    return E.run(L, hub, now, ai), {k: json.load(open(f'{hub}/{k}/news.json')) for k in E.ASK}


LOW, SHAKE = {'check': '낮추기'}, {'shake': True, 'part': '매출 성장', 'dir': '낮춤'}


def test_attach_and_private():
    hub, L = setup([story(1, ['AAA'])])
    (seen, n, bad), out = go(hub, L, AI(LOW, SHAKE))
    assert n == 2 and not bad and out['pb']['ok']
    assert out['pb']['rows']['AAA'][0]['check'] == '낮추기' and out['fund']['rows']['AAA'][0]['part'] == '매출 성장'
    text = json.dumps(out, ensure_ascii=False)
    assert not any(w in text for w in ('비밀방', 't.me', '한경', '봐야 한다')) and out['pb']['rows']['AAA'][0]['src'] == [{'name': 'SEC', 'url': 'https://www.sec.gov/1'}]
    assert json.load(open(f'{hub}/pb/board.json'))['rows'][0]['buy']['a'] == 'buy'      # 답은 그대로


def test_never_up_and_only_confirmed():
    hub, L = setup([story(1, ['AAA'], sure='보도'), story(2, ['BBB'], dir='좋음')])
    _, out = go(hub, L, AI(LOW, SHAKE))
    assert {out['pb']['rows'][t][0]['check'] for t in ('AAA', 'BBB')} == {'다시 보기'}
    hub, L = setup([story(1, ['AAA'], sure='소문'), story(2, ['AAA'], checked=False), story(3, ['AAA'], big='참고'), story(4, ['ZZZ'])])
    ai = AI(LOW, SHAKE)
    _, out = go(hub, L, ai)
    assert not ai.q and not out['pb']['rows']
    hub, L = setup([story(1, ['AAA'])], a='avoid')
    assert not go(hub, L, AI(LOW, SHAKE))[1]['pb']['rows']


def test_ask_once_then_again_when_changed():
    s = story(1, ['AAA'])
    hub, L = setup([s])
    ai = AI(LOW, SHAKE)
    go(hub, L, ai), go(hub, L, ai)
    assert len(ai.q) == 2
    d = json.load(open(f'{L}/share/news.json'))
    d['stories'][0]['rev'] = 2
    put(f'{L}/share/news.json', d)
    _, out = go(hub, L, ai)
    assert len(ai.q) == 4 and len(out['pb']['rows']['AAA']) == 1


def test_leave_when_filed_or_old():
    hub, L = setup([story(1, ['AAA'])])
    ai = AI(LOW, SHAKE)
    go(hub, L, ai)
    d = json.load(open(f'{hub}/fund/index.json'))
    d['rows'][0]['end'] = '2026-12-31'
    put(f'{hub}/fund/index.json', d)
    _, out = go(hub, L, ai)
    assert not out['fund']['rows'] and not out['pb']['rows']


def test_open_cancel_missing():
    hub, L = setup([story(1, ['AAA'], open=False), story(2, ['BBB'])])
    ai = AI(LOW, SHAKE)
    (seen, _, _), out = go(hub, L, ai)
    assert set(out['pb']['rows']) == {'BBB'} and {x['t'] for x in seen.values()} == {'AAA', 'BBB'}     # 공개할 수 없는 이야기는 비공개 기록에만
    d = json.load(open(f'{L}/share/news.json'))
    d['stories'][1].update(cancel=True, rev=2)
    put(f'{L}/share/news.json', d)
    assert not go(hub, L, ai)[1]['pb']['rows']
    os.remove(f'{L}/share/news.json')
    (_, n, bad), out = go(hub, L, ai)
    assert n == 0 and '소식 모으기' in bad and not out['pb']['ok']


def test_made_up_number_and_stopped():
    hub, L = setup([story(1, ['AAA'])], ok=False)
    (seen, _, bad), out = go(hub, L, AI({**LOW, 'line': '이익이 77% 준다'}, {**SHAKE, 'shake': '예'}))
    assert '77' not in out['pb']['rows']['AAA'][0]['line']
    assert bad and not out['pb']['ok'] and not out['fund']['rows']                     # 멈춘 자료와 틀린 답은 '소식 없음'으로 보이지 않는다

    def broken(*a):
        raise RuntimeError('한도')
    hub, L = setup([story(1, ['AAA'])])
    assert '한도' in go(hub, L, broken)[0][2]


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
