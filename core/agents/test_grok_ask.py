import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'notify')]
import grok_ask as K, union_listen as U

YES = {'그록한테 물어봐 오늘 스페이스X 발사 어떻게 됐어?': '오늘 스페이스X 발사 어떻게 됐어?', '그록봇에게 물어봐줘: X 반응': 'X 반응',
       '오늘 X에서 제일 뜨거운 과학 소식은? 그록한테 물어봐': '오늘 X에서 제일 뜨거운 과학 소식은?', '그록한테 오늘 날씨 좀 물어봐줘': '오늘 날씨',
       '@그록 지금 몇 시야': '지금 몇 시야', '그록아 안녕 잘 지내?': '안녕 잘 지내?'}
NO = ['그록 로그인 했음', '그록한테 물어봐', '그록한테 물어봐도 돼?', '텔레그램 통해서 그록도 직접 연락되는거야?', '그록한테 물어봤어?', '오늘 할 일 알려줘', '그록에게 맡긴 일 끝났어?', '']
for t, q in YES.items():
    assert K.question(t) == q, (t, K.question(t))
for t in NO:
    assert K.question(t) is None, t

m = lambda i, t: {'id': i, 'text': t, 'media': False, 'mine': True, 'fwd': False, 'via_bot': False, 'date': '2026-12-29T23:10:00+09:00'}
with tempfile.TemporaryDirectory() as d:
    acks = []
    st = {'last_id': 1, 'started_at': '2026-12-01T00:00:00+09:00', 'rooms': {}}
    os.makedirs(d + '/state'); json.dump(st, open(d + '/state/union_listen.json', 'w'))
    U.get_new = lambda a, s: (7, [m(2, '그록한테 물어봐 달까지 거리'), m(3, '내일 일정 알려줘')])
    U.extra_new = lambda a, s: []
    U.push = lambda *x: None
    U.try_fire = lambda a, s, rels, metas: 'fired-tg' if rels else 'none'
    U.ack = lambda cid, ms, how, pre='': acks.append((how, len(ms))) or True
    A = type('A', (), dict(state=d + '/state', ledger=d, hub='.', nd='.', out=None, dry=False))
    K.ready = lambda: True
    U.cmd_run(A)
    assert acks == [('grok', 1), ('fired-tg', 1)], acks
    assert len(K.waiting(d)) == 1 and len(os.listdir(d + '/dispatch/hq')) == 1
    K.run(d, call=lambda q: ('약 38만 km입니다. ' + q, None))
    out = os.listdir(d + '/command/union/room_out')
    t = open(d + '/command/union/room_out/' + out[0], encoding='utf-8').read()
    assert t.startswith('방: union\n# 답 · 그록에게 물은 것: 달까지 거리\n약 38만') and not K.waiting(d)
    K.ready = lambda: False                       # 로그인 전에는 전처럼 클로드가 받는다
    assert U.grok_q(m(4, '그록한테 물어봐 달까지 거리')) is None
    K.put(d, 'ai-물음', '시험'); K.run(d, call=lambda q: (None, '그록 사용량이 다 찼어요.'))
    assert '다 찼어요' in open(d + '/command/grok/out/ai-물음.md', encoding='utf-8').read()
    K.put(d, 'brief-x', '긴 물음', box=K.LONG); assert not K.waiting(d) and K.waiting(d, K.LONG) == ['brief-x.json']
    K.run_long(d, call=lambda q, t, l: ('{"a":1}' if (q, t, l) == ('긴 물음', 600, True) else None, None))
    assert open(d + '/command/grok/out/brief-x.md', encoding='utf-8').read() == '{"a":1}\n' and not K.waiting(d, K.LONG)
    K.put(d, 'brief-x', '긴 물음', box=K.LONG); K.run_long(d, call=lambda q, t, l: (None, '늦음'))
    assert os.path.exists(d + '/command/grok/out/brief-x.err.md') and not os.path.exists(d + '/command/grok/out/brief-x.md')
assert K.final('찾는 중입니다.\n=====답=====\n결론.') == '결론.' and K.final('결론만') == '결론만'
print('그록 묻기 시험 통과')
