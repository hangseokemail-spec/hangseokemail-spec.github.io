"""세 앱의 결과(pb.signal/1)에서 한마디를 정하는 규칙. 모델을 부르지 않고, 같은 입력이면 늘 같은 답을 낸다.

세 앱은 같은 질문에 투표하는 것이 아니라 서로 다른 질문에 답한다.
    펀더멘털 = 무엇을  (가질 만한 회사인가)
    매크로   = 시장이  (새 돈을 넣어도 되는 장인가)
    기술적   = 언제    (지금이 그 자리인가)
그래서 평균을 내지 않는다. 앞의 문이 닫히면 뒤의 문은 열려 있어도 지나갈 수 없다.

아래 숫자(WEAK, SHRINK_N)는 아직 과거로 시험하지 않은 출발값이다. 세 앱이 --asof를 지원하면 재생해서 정한다.
"""
import datetime as dt

import contract

WEAK = 0.03       # 아무 때나 했을 때보다 이만큼도 낫지 않으면 '약한 신호'
SHRINK_N = 30     # 표본이 적을수록 우위를 줄여 잡는 정도
EVENT_DAYS = 3    # 이 안에 큰 발표가 있으면 표시

NAME = {'macro': '매크로', 'technical': '기술적 분석', 'fundamental': '펀더멘털'}
ORDER = ('fundamental', 'macro', 'technical')


def strength(sig):
    """아무 때나 했을 때보다 얼마나 나은가. 표본 밖에서 재지 않은 추정은 절반만 쳐 준다."""
    c = sig['confidence']
    edge = c['p'] - (0.5 if c.get('base_rate') is None else c['base_rate'])
    if c.get('n'):
        edge *= c['n'] / (c['n'] + SHRINK_N)
    return edge if c['kind'] == 'backtest' else edge / 2


def read(sig, now):
    """한 앱의 결과를 판단에 쓸 수 있는 꼴로. state: ok / old(자료가 늦음) / missing(답 없음)"""
    if sig is None:
        return {'state': 'missing', 'reason': '답이 오지 않았습니다'}
    errs = contract.check(sig)
    if errs:
        return {'state': 'missing', 'reason': '결과 형식이 맞지 않습니다', 'errors': errs}
    if sig['status'] in ('unsupported', 'error'):
        return {'state': 'missing', 'reason': sig['reason'], 'unsupported': sig['status'] == 'unsupported'}
    out = {'state': 'ok', 'entry': sig['verdict']['entry'], 'holder': sig['verdict']['holder'],
           'strength': round(strength(sig), 4), 'weak': strength(sig) < WEAK}
    late = [x['name'] for x in sig['inputs'] if x['stale']]
    if now > contract.parse_time(sig['valid_until']):
        out.update(state='old', reason='판정의 유효 기간이 지났습니다')
    elif late:
        out.update(state='old', reason='제때 들어오지 않은 자료가 있습니다: ' + ', '.join(late))
    return out


def _entry(r, needs_fund):
    """아직 없는 사람: (답, 따른 앱, 고를 수 있는 답, 까닭)"""
    f, m, t = r['fundamental'], r['macro'], r['technical']
    need = [k for k in ORDER if k != 'fundamental' or needs_fund]
    if needs_fund and f['state'] != 'missing':
        if f['entry'] == 'avoid':
            return 'avoid', 'fundamental', ['avoid'], '가질 만한 회사가 아니라면 시장과 차트가 좋아도 살 이유가 없습니다.'
        if f['entry'] == 'wait':
            return 'wait', 'fundamental', ['wait', 'avoid'], '회사를 살 근거가 아직 모자라 차트보다 이것이 먼저입니다.'
    gone = [k for k in need if r[k]['state'] == 'missing']
    if gone:
        return 'unknown', gone[0], ['unknown'], f'{NAME[gone[0]]} 쪽 답이 없어 사라고 말할 수 없습니다.'
    if m['entry'] == 'avoid':
        return 'wait', 'macro', ['wait', 'avoid'], '시장이 내려가는 동안에는 좋은 회사도 함께 빠지기 쉬워 시장을 먼저 봅니다.'
    if t['entry'] == 'avoid':
        return 'wait', 'technical', ['wait', 'avoid'], '살 회사는 맞지만 주가 흐름이 꺾여 있어 자리를 기다립니다.'
    if t['entry'] == 'wait':
        return 'wait', 'technical', ['wait'], '살 회사는 맞고, 언제 살지는 차트가 정합니다.'
    if m['entry'] == 'wait':
        ok = ['wait', 'buy'] if m['weak'] and not t['weak'] else ['wait']
        return 'wait', 'macro', ok, '차트는 살 자리라고 하지만 시장의 방향이 확인되지 않아 시장 쪽을 따릅니다.'
    # 시장은 막지만 않으면 된다. 오르는 장이 평소보다 특별히 유리하지 않은 것은 사지 않을 까닭이 아니다.
    weak = [k for k in need if k != 'macro' and r[k]['weak']]
    if weak:
        return 'wait', weak[0], ['wait', 'buy'], f'모두 사도 된다고 하지만 {NAME[weak[0]]}의 근거가 아무 때나 산 것보다 뚜렷이 낫지 않습니다.'
    return 'buy', 'technical', ['buy', 'wait'], '회사, 시장, 자리가 모두 맞습니다.'


def _holder(r, needs_fund):
    """이미 가진 사람"""
    f, m, t = r['fundamental'], r['macro'], r['technical']
    if needs_fund and f['state'] != 'missing' and f['holder'] in ('sell', 'trim'):
        ok = ['sell', 'trim'] if f['holder'] == 'sell' else ['trim', 'sell', 'hold']
        return f['holder'], 'fundamental', ok, '가진 이유가 약해졌다면 주가가 버티고 있어도 이것을 먼저 따릅니다.'
    tout, mout = (x['state'] != 'missing' and x['holder'] in ('sell', 'trim') for x in (t, m))
    tsell = tout and t['holder'] == 'sell'
    if tsell and mout:   # 매크로는 시장 이야기만 하므로 '줄일 때'가 낼 수 있는 가장 센 말일 수 있다
        return 'sell', 'technical', ['sell', 'trim'], '주가 흐름과 시장이 함께 꺾였습니다.'
    if tout and not t['weak']:
        ok = ['trim', 'sell', 'hold'] if tsell else ['trim', 'hold']
        return 'trim', 'technical', ok, '회사는 그대로인데 주가 흐름만 꺾여 모두가 아니라 일부만 줄입니다.'
    if mout and not m['weak']:
        return 'trim', 'macro', ['trim', 'hold'], '회사와 주가는 버티지만 시장이 내려가는 쪽이라 일부만 줄입니다.'
    gone = [k for k in ORDER if r[k]['state'] == 'missing' and (k != 'fundamental' or needs_fund)]
    if gone:
        return 'unknown', gone[0], ['unknown'], f'{NAME[gone[0]]} 쪽 답이 없어 계속 가져가도 된다고 말할 수 없습니다.'
    if tout or mout:
        k = 'technical' if tout else 'macro'
        return 'hold', k, ['hold', 'trim'], f'{NAME[k]} 쪽에서 줄이라는 신호가 나왔지만 근거가 약해 아직 따르지 않습니다.'
    return 'hold', 'fundamental' if needs_fund else 'technical', ['hold', 'trim'], '팔아야 할 신호가 없습니다.'


FLIP = {'wait': ('entry_buy', 'recheck'), 'avoid': ('entry_buy', 'recheck'), 'buy': ('entry_avoid', 'holder_sell'),
        'hold': ('holder_sell', 'holder_trim'), 'trim': ('holder_sell', 'recheck'), 'sell': ('entry_buy', 'recheck')}


def conditions(sig, answer, today):
    """이 답이 바뀌는 숫자 조건과 다시 볼 날짜."""
    if not sig or contract.check(sig) or sig['status'] in ('unsupported', 'error'):
        return [], None
    live = [t for t in sig.get('triggers', []) if t['effect'] in FLIP.get(answer, ())
            and (not t.get('expires') or contract.parse_date(t['expires']) >= today)]
    if any(t['effect'] != 'recheck' for t in live):   # 답이 정말 바뀌는 조건이 있으면 그것만 보인다
        live = [t for t in live if t['effect'] != 'recheck']
    dates = [contract.parse_date(x['date']) for x in sig.get('next_checks', [])]
    dates += [contract.parse_date(t['expires']) for t in live if t.get('expires')]
    dates = sorted(d for d in dates if d >= today)
    if dates:
        return live, dates[0]
    return live, max(today, contract.parse_time(sig['valid_until']).astimezone(dt.timezone(dt.timedelta(hours=9))).date())


def flips(signals, kind, answer, lead, used, today):
    """답이 바뀌는 조건을 관련된 앱 모두에서 모은다.

    기다리라는 답은 닫힌 문이 모두 열려야 바뀌므로 닫힌 문마다, 사거나 가져가라는 답은 하나만 깨져도
    바뀌므로 쓴 앱마다 조건을 모은다. → (조건, 가장 이른 날, 닫힌 문)"""
    def closed(k):
        s = signals.get(k)
        return bool(s) and not contract.check(s) and s['status'] in ('ok', 'partial') and s['verdict']['entry'] != 'buy'
    shut = [k for k in used if closed(k)] if kind == 'entry' and answer == 'wait' else []
    names = shut or ([lead] if answer in ('wait', 'avoid', 'sell') else used)
    names = sorted(names, key=lambda k: k != lead)
    conds, dates = [], []
    for k in names:
        c, d = conditions(signals.get(k), answer, today)
        conds += [{**x, 'engine': k} for x in c]
        dates += [d] if d else []
    return conds, min(dates) if dates else None, shut


def decide(signals, kind, now, subject_type='stock'):
    """signals: {engine: pb.signal/1 또는 None}, kind: 'entry' | 'holder'"""
    r = {k: read(signals.get(k), now) for k in ORDER}
    today = now.date()
    needs_fund = subject_type == 'stock'
    ans, lead, ok, why = (_entry if kind == 'entry' else _holder)(r, needs_fund)
    used = [k for k in ORDER if k != 'fundamental' or needs_fund]

    # 늦은 자료로는 사고팔라고 하지 않는다. 산다는 답은 세 문이 다 열려야 하므로 하나만 늦어도 멈춘다.
    basis = used if ans == 'buy' else [lead]
    old = [k for k in basis if r[k]['state'] == 'old']
    if ans in ('buy', 'sell', 'trim') and old:
        held, lead = ans, old[0]
        ans, ok = 'unknown', ['unknown']
        why = f'{NAME[lead]} 자료가 늦어 지금 행동을 권하지 않습니다. {r[lead]["reason"]}.'
    else:
        held = None

    conds, date, shut = flips(signals, kind, held or ans, lead, used, today)
    if len(shut) > 1 and lead != 'fundamental':
        why = '살 회사는 맞지만 시장의 방향과 살 자리가 모두 아직 확인되지 않았습니다.' if needs_fund else '시장의 방향과 살 자리가 모두 아직 확인되지 않았습니다.'
    good = {'entry': 'buy', 'holder': 'hold'}[kind]
    split = [k for k in used if r[k]['state'] != 'missing' and r[lead].get(kind) and r[k][kind] != r[lead][kind]]
    lead_ok = r[lead]['state'] == 'ok'
    if ans == 'unknown':
        level = '없음'
    elif not lead_ok or r[lead]['weak'] or any(r[k]['state'] != 'ok' for k in used):
        level = '낮음'
    elif split or subject_type == 'etf' or signals[lead]['confidence']['kind'] != 'backtest':
        level = '보통'
    else:
        level = '높음'
    soon = [x for k in used if r[k]['state'] != 'missing' for x in signals[k].get('next_checks', [])
            if 0 <= (contract.parse_date(x['date']) - today).days <= EVENT_DAYS]
    return {'kind': kind, 'answer': ans, 'lead': lead, 'allowed': ok, 'why': why, 'conditions': conds, 'shut': shut,
            'recheck': date.isoformat() if date else None, 'level': level, 'split': split, 'used': used,
            'withheld': held, 'event_soon': soon, 'engines': r, 'all_good': ans == good and not split}
