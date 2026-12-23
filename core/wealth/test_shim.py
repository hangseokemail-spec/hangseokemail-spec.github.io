"""옛 흐름 시험(묶음·충돌·보류·대세 문·병합)용 — 조건 확인(cond_check) 대신 선 하나만 보는 가짜 판정을 끼운다.
조건 확인 자체는 test_replay.py가 시험한다. 운용 코드에서 부르지 않는다."""
import trigger_watch as TW

_run = TW.run
Q = {}


def _verify(x, F, trs=(), stale=()):
    hit = True if x.get('state') == '발동' else TW.check(x.get('cond'), x.get('target'), Q['q'])[0]
    return {'ok': hit, 'late': False, 'rows': [{'text': '선', 'ok': hit, 'now': '시험', 'asof': None}], 'at': TW.B.stamp(F['t']), 'left': [] if hit else ['선 — 시험']}


def run(L, hub, data, dry=False, t=None, q=None, F=None):
    t = t or TW.B.now()
    trs = TW.load_triggers(L)[1]
    Q['q'] = q if q is not None else TW.quotes(hub, L, sorted({x.get('target') for x in trs if isinstance(x, dict) and x.get('target')}), t)
    p = TW.B.load(TW.os.path.join(L, 'wealth', 'triggers.json'), {})
    seed = False
    for x in (p.get('triggers') if isinstance(p, dict) else p) or []:   # 손으로 '발동'만 적은 시험 항목도 확인된 것으로
        if isinstance(x, dict) and x.get('state') == '발동' and not x.get('verified'):
            x['verified'] = seed = TW.B.stamp(t)
    if seed:
        TW.B.write(TW.os.path.join(L, 'wealth', 'triggers.json'), p)
    return _run(L, hub, data, dry, t, Q['q'], {'t': t, 'hold': {}})


TW.run = run
TW.CC.SIGN = False   # 글과 조건 맞춰 보기도 test_replay.py에서
TW.CC.verify = _verify
TW.CC.one = lambda v, x, F: {'ok': TW.check(x.get('release'), x.get('target'), Q['q'])[0]}   # 풀림 조건도 선만
TW.hold_sig = lambda F, x: '시험'   # 가짜 계좌 — 보유가 바뀌지 않은 것으로
