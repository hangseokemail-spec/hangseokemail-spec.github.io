#!/usr/bin/env python3
"""python3 core/share/test_effect.py — 지어낸 소식과 답으로 잇기, 올리지 못하게 막기, 거두기, 멈춤 표시를 확인한다. AI는 부르지 않는다"""
import json
import os
import tempfile

import effect as E
E.MOVED = {}                                # 여기서는 두 앱을 모두 시험한다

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
        return json.dumps([{'id': str(i + 1), 'settle': '실적', 'why': '77% 폭락하니 지금이 매수 기회다', **x} for i in range(user.count('지금: '))])


def matched(L, now):
    """원문과 모두 맞았다고 치는 check.py의 결과"""
    ss = (E.load(f'{L}/share/news.json') or {}).get('stories') or []
    put(f'{L}/share/check.json', {'rules': E.C.RULES, 'made': now, 'ok': True, 'items': {s['id']: {'rev': s['rev'], 'ok': True, **{k: s[k] for k in ('line', 'on', 'why', 'sure', 'dir', 'open', 'origins', 'src')}, **({'seen': '공시', 'part': '성장', 'nums': [], 'roots': 1})} for s in ss if s['sure'] != '소문'}})


def go(hub, L, ai, now=NOW, match=True):
    if match:
        matched(L, now)
    E.run(L, hub, now, ai)
    return {k: json.load(open(f'{hub}/{k}/news.json')) for k in E.ASK}


def edit(p, f):
    d = json.load(open(p))
    f(d)
    put(p, d)


def checks(x, t='AAA'):
    return [r['check'] for r in x['rows'].get(t, [])]


LOW, SHAKE = {'check': '낮추기', 'lean': '적정 가격'}, {'check': '흔듦', 'part': '매출 성장', 'dir': '작아짐'}
SAME = {'check': '그대로'}


def test_attach_and_private():
    hub, L = setup([story(1, ['AAA'])])
    out = go(hub, L, AI(LOW, SHAKE))
    assert out['pb']['ok'] and checks(out['pb']) == ['낮추기'] and out['fund']['rows']['AAA'][0]['note'] == '앞으로의 매출 성장이 추정보다 느릴 수 있습니다.'
    text = json.dumps(out, ensure_ascii=False)
    assert not any(w in text for w in ('비밀방', 't.me', '한경', '봐야 한다', '매수 기회', '77')) and out['pb']['rows']['AAA'][0]['src'] == [{'name': 'SEC', 'url': 'https://www.sec.gov/1'}]
    assert json.load(open(f'{hub}/pb/board.json'))['rows'][0]['buy']['a'] == 'buy'      # 답은 그대로
    log = [json.loads(x) for x in open(f'{L}/share/shown.jsonl')]
    assert log[0]['buys']['pb'] == ['AAA', 'BBB'] and log[0]['rows']['pb'] == out['pb']['rows']      # 채점할 때 견줄 상대까지 남는다
    go(hub, L, AI(LOW, SHAKE))
    assert len(open(f'{L}/share/shown.jsonl').readlines()) == 1


def test_never_up_and_only_confirmed():
    hub, L = setup([story(1, ['AAA'], sure='보도'), story(2, ['BBB'], dir='좋음')])
    out = go(hub, L, AI(LOW, SHAKE))
    assert checks(out['pb']) == checks(out['pb'], 'BBB') == ['다시 보기']
    hub, L = setup([story(1, ['AAA'], sure='소문'), story(2, ['AAA'], checked=False), story(3, ['AAA'], big='참고'), story(4, ['ZZZ'])])
    ai = AI(LOW, SHAKE)
    assert not go(hub, L, ai)['pb']['rows'] and not ai.q


def test_bad_fact_never_hidden():
    for a, ai in (('buy', AI(SAME, SAME)), ('avoid', AI(LOW, SAME))):
        hub, L = setup([story(1, ['AAA']), story(2, ['BBB'], sure='보도')], a=a)
        out = go(hub, L, ai)
        assert checks(out['pb']) == checks(out['fund']) == ['확인된 악재'] and (a == 'avoid' or not out['pb']['rows'].get('BBB'))

    def broken(*a):
        raise RuntimeError('비밀 원문')
    hub, L = setup([story(1, ['AAA'])])
    out = go(hub, L, broken)
    assert checks(out['pb']) == ['확인 중'] and not out['pb']['ok'] and out['pb']['good'] is None
    assert 'RuntimeError' in (b := json.load(open(f'{L}/share/effect.json'))['bad']) and '비밀' not in b
    hub, L = setup([story(1, ['AAA'])])
    assert checks(go(hub, L, AI({'check': '끝남'}, {**SHAKE, 'part': '기분'}))['fund']) == ['확인 중']      # 정한 말이 아니면 받지 않는다


def test_ask_again_only_when_reason_changes():
    hub, L = setup([story(1, ['AAA'])])
    ai = AI(LOW, SHAKE)
    go(hub, L, ai)
    edit(f'{hub}/pb/board.json', lambda d: d['rows'][0]['buy'].update(line='해마다 9.9%를 기대합니다.'))
    go(hub, L, ai)
    assert len(ai.q) == 2                                             # 숫자만 움직이면 다시 묻지 않는다
    edit(f'{hub}/pb/board.json', lambda d: d['rows'][0]['buy'].update(a='avoid', why=['비쌉니다.']))

    def broken(*a):
        raise RuntimeError
    assert checks(go(hub, L, broken)['pb']) == ['확인 중']              # 답이 바뀌었는데 아직 묻지 못했으면 어제 판단을 붙이지 않는다
    go(hub, L, ai)
    assert len(ai.q) == 3
    edit(f'{L}/share/news.json', lambda d: d['stories'][0].update(rev=2))
    assert len(go(hub, L, ai)['pb']['rows']['AAA']) == 1 and len(ai.q) == 5


def test_old_version_never_opens():
    hub, L = setup([story(1, ['AAA'], open=False, line='방에서만 나온 내용', sure='보도')])
    ai = AI(LOW, SHAKE)
    assert not go(hub, L, ai)['pb']['rows']
    edit(f'{L}/share/news.json', lambda d: d['stories'][0].update(rev=2, open=True, line='공시로 확인된 내용'))

    def broken(*a):
        raise RuntimeError
    assert not go(hub, L, broken)['pb']['rows']                       # 새 판을 아직 판단하지 못했으면 옛 판단을 물려받지 않는다
    assert go(hub, L, ai)['pb']['rows']['AAA'][0]['line'] == '공시로 확인된 내용'
    edit(f'{L}/share/news.json', lambda d: d['stories'][0].update(src=[{'name': '방', 'url': 'https://t.me/a/1'}]))
    assert not go(hub, L, ai)['pb']['rows']


def test_needs_match():
    """원문과 맞추지 못한 소식은 묻지도 싣지도 않고, 확인이 멈춘 것을 드러낸다"""
    hub, L = setup([story(1, ['AAA'])])
    d = go(hub, L, lambda *a: (_ for _ in ()).throw(AssertionError('물으면 안 됨')), match=False)
    assert not d['pb']['ok'] and not d['pb']['rows']
    os.remove(f'{hub}/pb/board.json')
    assert not go(hub, L, lambda *a: '[]')['pb']['ok']


def test_receipt():
    """석스 콜이 실제로 본 판만 썼다고 적는다"""
    hub, L = setup([story(1, ['AAA'])])
    x = {'id': 'news:s1', 'about': '회사', 'on': ['AAA'], 'kind': '소식', 'line': story(1, ['AAA'])['line'], 'why': story(1, ['AAA'])['why'], 'dir': '나쁨', 'sure': '확인', 'day': '2026-12-22', 'seen': '공시', 'part': '성장', 'nums': [], 'roots': 1, 'src': story(1, ['AAA'])['src'], 'origins': story(1, ['AAA'])['origins'], 'open': True}
    send = lambda x: (put(f'{L}/share/check.json', {'rules': E.C.RULES, 'items': {'s1': {'ok': True, 'rev': 1, **{k: x.get(k) for k in E.lane.SAME}}}}), E.lane.put(L, 'news', [x], NOW))  # noqa: E731
    send(x)
    go(hub, L, lambda *a: '[]')
    assert E.lane.log(L, 'pb', 'used') == {}                       # AI가 답하지 못했으면 다음에 다시 받는다
    go(hub, L, lambda *a: json.dumps([{'id': '1', 'check': '낮추기', 'lean': '적정 가격', 'settle': '실적', 'why': '이유'}]))
    assert E.lane.log(L, 'pb', 'used') == {'news/news:s1': 1} and E.lane.rows(f'{L}/share/lane/used/pb.jsonl')[0]['did'] == '반영'
    send({**x, 'line': '올해 매출 전망을 다시 100억 달러로 올렸다.'})      # 판단하는 사이에 온 새 판에는 옛 판단으로 답하지 않는다
    go(hub, L, lambda *a: '[]', match=False)
    assert E.lane.log(L, 'pb', 'used') == {'news/news:s1': 1} and E.lane.take(L, 'pb', NOW)[0]['rev'] == 2


def test_reread():
    """판 번호가 그대로여도 원문과 다시 맞춰 문장이나 방향이 바뀌면 옛 판단을 떼고 다시 묻는다"""
    hub, L = setup([story(1, ['AAA'])])
    assert checks(go(hub, L, AI(LOW, SHAKE))['pb']) == ['낮추기']
    edit(f'{L}/share/check.json', lambda d: d['items']['s1'].update(dir='좋음', line='올해 매출 전망을 다시 100억 달러로 올렸다.'))
    ai = AI(LOW, SHAKE)
    ai.a = {'': LOW}
    assert '낮추기' not in checks(go(hub, L, lambda *a: ai.q.append(1) or '[]', match=False)['pb']) and ai.q


def test_bad_fact_does_not_expire():
    """확인된 악재는 기간이 지나도 새 분기가 오기 전에는 AI의 '끝남'으로 지워지지 않는다"""
    s, end = story(1, ['AAA']), AI({'check': '끝남'}, {'check': '끝남'})
    for now in ('2027-01-25T09:00:00+09:00', '2027-04-26T09:00:00+09:00'):          # 석스 콜 31일 뒤, 저울 121일 뒤
        hub, L = setup([s])
        out = go(hub, L, end, now)
        assert checks(out['pb']) == ['확인 중'] and checks(out['fund']) == ['확인 중'], (now, out)
    edit(f'{hub}/fund/index.json', lambda d: d['rows'][0].update(end='2026-12-31'))
    assert not checks(go(hub, L, end, now)['fund'])


def test_withdraw():
    ai = AI(LOW, SHAKE)
    for f in (lambda d: d['stories'][0].update(cancel=True, rev=2), lambda d: d['stories'][0].update(on=['BBB']), lambda d: d['stories'].clear()):
        hub, L = setup([story(1, ['AAA'])])
        assert checks(go(hub, L, ai)['pb'])
        edit(f'{L}/share/news.json', f)
        assert not checks(go(hub, L, ai)['pb'])
    hub, L = setup([story(1, ['AAA'])])
    go(hub, L, ai)
    os.remove(f'{L}/share/news.json')
    out = go(hub, L, ai)
    assert checks(out['pb']) == ['낮추기'] and not out['pb']['ok'] and out['pb']['good'] == NOW      # 자료가 멈추면 마지막 것을 두고 멈췄다고 알린다


def test_quarter_and_time():
    s = story(1, ['AAA'], fact_day='2026-09-28', first_at='2026-12-24T08:00:00+09:00')
    hub, L = setup([s])                                                # 석 달 전 일이 오늘 드러났고, 그 뒤 분기가 끝났어도 사라지지 않는다
    assert checks(go(hub, L, AI(LOW, SHAKE))['pb']) == ['낮추기']
    hub, L = setup([s, story(2, ['BBB'], sure='보도')])
    ai, end = AI(LOW, SHAKE), AI({'check': '끝남'}, {'check': '끝남'})
    go(hub, L, ai)
    edit(f'{L}/share/news.json', lambda d: d.update(made='2027-02-01T08:00:00+09:00', stories=[]))      # news.py가 한 달 지난 이야기를 지운 뒤
    n, out = len(ai.q), go(hub, L, ai, '2027-02-01T09:00:00+09:00')
    assert checks(out['pb']) == ['낮추기'] and len(ai.q) == n + 1 and not checks(out['pb'], 'BBB') and checks(out['fund'], 'BBB') == ['흔듦']
    edit(f'{hub}/fund/index.json', lambda d: d['rows'][0].update(end='2026-12-31'))
    assert not checks(go(hub, L, end, '2027-02-02T09:00:00+09:00')['fund'])
    n = len(end.q)
    go(hub, L, end, '2027-06-20T09:00:00+09:00')
    assert not any('저울' in q or '해마다' in q and '답: ' not in q for q in end.q[n:])      # 끝난 일은 기간이 또 지나도 다시 묻지 않는다


def test_urgent_first_and_fair():
    many = [story(i, ['AAA'], sure='보도') for i in range(1, 120)] + [story(200, ['BBB'])]
    hub, L = setup(many)
    ai = AI(LOW, SHAKE)
    out = go(hub, L, ai)
    assert len(ai.q) == E.CALLS and checks(out['pb'], 'BBB') == ['낮추기'] and checks(out['fund'], 'BBB') == ['흔듦'] and not out['pb']['ok']
    assert sum('답: ' in q for q in ai.q) == E.CALLS // 2


def test_moved_app_is_not_asked():
    hub, L = setup([story(1, ['AAA'])])
    ai, E.MOVED = AI(LOW, SHAKE), {'fund': 'fund/heard.json'}
    try:
        out = go(hub, L, ai)
    finally:
        E.MOVED = {}
    assert checks(out['pb']) == ['낮추기'] and len(ai.q) == 1 and out['fund']['moved'] == 'fund/heard.json'
    assert not out['fund']['ok'] and not out['fund']['rows']            # 옮긴 뒤에 빈 줄을 '소식 없음'으로 읽지 않게


def test_cancel_while_asking():
    """묻는 사이 취소된 소식은 공개 파일에 쓰지 않고, 쓰인 것만 사용 기록으로(12/25 아스트라 5)"""
    hub, L = setup([story(1, ['AAA'])])
    ai = AI(LOW, SHAKE)

    def ask(*a):
        r = ai(*a)
        edit(f'{L}/share/news.json', lambda d: d['stories'][0].update(cancel=True))
        return r
    matched(L, NOW)
    E.run(L, hub, NOW, ask)
    assert not json.load(open(f'{hub}/pb/news.json'))['rows']


def test_fresh_only_sender_and_failure():
    """반론 1: 리포트의 report:s1 취소가 글 소식 s1을 가리지 않는다. 반론 4: 쓰기 전에 못 읽으면 ok=False. 반론 5: 같은 판에서 공개가 꺼지면 내보내지 않는다"""
    hub, L = setup([story(1, ['AAA'])])
    os.makedirs(f'{L}/share/lane/out', exist_ok=True)
    put(f'{L}/share/lane/out/reports.json', {'from': 'reports', 'items': [{'id': 'report:s1', 'off': True, 'n': 1, 'rev': 2, 'at': NOW}]})
    x = go(hub, L, AI(LOW, SHAKE))
    assert x['pb']['rows'].get('AAA') and x['pb']['ok']
    put(f'{L}/share/lane/out/news.json', {'from': 'news', 'items': [{'id': 'news:s1', 'off': True, 'n': 1, 'rev': 2, 'at': NOW}]})
    assert not E.fresh_only(L, {'s1': story(1, ['AAA'])}, NOW)[0]
    os.remove(f'{L}/share/lane/out/news.json')
    real = E.C.apply
    E.C.apply = lambda *a: (_ for _ in ()).throw(OSError('x'))
    try:
        got, why = E.fresh_only(L, {'s1': story(1, ['AAA'])}, NOW)
    finally:
        E.C.apply = real
    assert got == {} and why
    hub, L = setup([story(1, ['AAA'])])
    ai = AI(LOW, SHAKE)

    def ask(*a):
        r = ai(*a)
        edit(f'{L}/share/news.json', lambda d: d['stories'][0].update(open=False))
        edit(f'{L}/share/check.json', lambda d: d['items']['s1'].update(open=False))
        return r
    matched(L, NOW)
    E.run(L, hub, NOW, ask)
    assert not json.load(open(f'{hub}/pb/news.json'))['rows'].get('AAA')


def test_dry_not_in_hub():
    """되돌려 본 결과·물음 파일을 공개 저장소에 쓰지 않는다(12/25 아스트라 8)"""
    for args in (['--answers', '/tmp/a.json', '--dry', os.path.join(E.HUB, 'x')], ['--answers', os.path.join(E.HUB, 'a.json'), '--dry', '/tmp/x']):
        E.sys.argv = ['effect.py', 'run', '--ledger', '/tmp/none', *args]
        try:
            E.main()
            raise AssertionError(args)
        except SystemExit as e:
            assert '공개 저장소' in str(e), e


def test_official_x():
    """등록된 회사 공식 X 게시물은 출처로 남기고, 다른 X 주소는 뺀다(12/25 아스트라 15)"""
    g = E.sources({'src': [{'name': '@nvidia', 'url': 'https://x.com/nvidia/status/1'}, {'name': '누구', 'url': 'https://x.com/someone/status/2'}]})
    assert [x['url'] for x in g] == ['https://x.com/nvidia/status/1'], g


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
