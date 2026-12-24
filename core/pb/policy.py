"""세 앱의 결과(pb.signal/1)에서 한마디를 정하는 규칙. 모델을 부르지 않고, 같은 입력이면 늘 같은 답을 낸다.

세 앱은 같은 질문에 투표하는 것이 아니라 서로 다른 질문에 답한다.
    펀더멘털 = 무엇을  (가질 만한 회사이고 값이 맞는가)
    매크로   = 시장이  (새 돈을 넣어도 되는 장인가)
    기술적   = 위험    (지금 사면 크게 빠질 위험이 큰 흐름인가)
살 까닭은 펀더멘털이 대고, 매크로와 기술적은 막는 일만 한다. 펀더멘털의 '사세요'도 아직은 '오를 종목'이 아니라
'값이 맞는 종목'이다(처음 보는 286곳 봉인 시험에서 3년 뒤 중간 회사보다 나았던 비율 50.5%, 90% 구간 45.7~55.3%. 고르는 힘은 탈락). 기술적 앱은 2018~2026년 시험에서 급락할 종목을
거르는 데는 통했지만(60일 안 20% 넘게 빠진 비율 14.2% 대 21.6%) 더 오를 종목을 고르지는 못했다.
그래서 평균을 내지 않는다. 앞의 문이 닫히면 뒤의 문은 열려 있어도 지나갈 수 없다.

아래 숫자(WEAK, SHRINK_N)는 아직 과거로 시험하지 않은 출발값이다. 세 앱이 --asof를 지원하면 재생해서 정한다.
"""
import datetime as dt

import contract

WEAK = 0.03       # 아무 때나 했을 때보다 이만큼도 낫지 않으면 '약한 신호'
SHRINK_N = 30     # 표본이 적을수록 우위를 줄여 잡는 정도
EVENT_DAYS = 3    # 이 안에 큰 발표가 있으면 표시하고, 회사 발표면 새로 사지 않는다
SHORT_DAYS = 10   # 차트의 판정 기간이 이보다 짧으면 오래 볼 회사를 모두 팔 까닭으로는 쓰지 않는다

CHART_BLOCKS = False   # 값이 맞는 회사도 차트가 나쁘면 기다리게 할까. 끄면 막지 않고 위험만 알린다(README '과거로 돌려 본 결과')
VERSION = 'pb.policy/7'   # 규칙이나 숫자를 고치면 올린다. 채점은 판마다 따로 한다
NAME = {'macro': '시장 상황', 'technical': '주가 흐름', 'fundamental': '회사 가치'}      # 화면과 텔레그램에 보이는 이름. 처음 보는 사람도 알아듣는 말로(12/22 석스님)
ORDER = ('fundamental', 'macro', 'technical')
INPUT = {'sec_quarterly': 'SEC 분기 실적', 'price_close': '종가', '^GSPC': 'S&P 500 종가', 'HYG/IEF': '회사채 시세', 'fred:ICSA': '실업수당 청구', 'fred:T10Y3M': '금리차', 'earnings_call_cards': '실적 발표 때 회사가 한 말'}


def strength(sig):
    """아무 때나 했을 때보다 얼마나 나은가. 표본 밖에서 재지 않은 추정은 절반만 쳐 준다."""
    c = sig['confidence']
    edge = c['p'] - (0.5 if c.get('base_rate') is None else c['base_rate'])
    if c.get('n'):
        edge *= c['n'] / (c['n'] + SHRINK_N)
    return edge if c['kind'] == 'backtest' else edge / 2


def shape_only(sig):
    """차트 앱이 국내 종목에 대해 낸 결과인가. 국내에서는 2018년 이후 급락을 가려내지 못해, 차트의 모양만 전하고 판단에는 쓰지 않는다."""
    return sig['engine'] == 'technical' and sig['subject'].get('ticker', '').endswith(('.KS', '.KQ'))


def read(sig, now):
    """한 앱의 결과를 판단에 쓸 수 있는 꼴로. state: ok / old(자료가 늦거나 모자람) / missing(답 없음)"""
    if sig is None:
        return {'state': 'missing', 'reason': '답이 오지 않았습니다'}
    errs = contract.check(sig)
    if errs:
        return {'state': 'missing', 'reason': '결과 형식이 맞지 않습니다', 'errors': errs}
    if sig['status'] in ('unsupported', 'error'):
        return {'state': 'missing', 'reason': sig['reason'], 'unsupported': sig['status'] == 'unsupported'}
    if shape_only(sig):
        return {'state': 'missing', 'shape': True, 'reason': '국내 종목에서는 급락을 가려내지 못해 판단에 쓰지 않습니다'}
    out = {'state': 'ok', 'entry': sig['verdict']['entry'], 'holder': sig['verdict']['holder'],
           'strength': round(strength(sig), 4), 'weak': strength(sig) < WEAK}
    if sig['engine'] == 'fundamental' and sig['verdict']['entry'] == 'wait' and any(x.get('id') == 'moat' for x in (sig.get('detail') or {}).get('when') or []):
        out['moat'] = True                                 # 가격은 맞고 두 AI의 어닝콜 확인만 남았다. 답은 그대로 기다리세요이고 이유를 말할 때만 쓴다
    late = [INPUT.get(x['name'], x['name']) for x in sig['inputs'] if x['stale']]
    if now > contract.parse_time(sig['valid_until']):
        out.update(state='old', reason='판정의 유효 기간이 지났습니다')
    elif late:
        out.update(state='old', reason='제때 들어오지 않은 자료가 있습니다: ' + ', '.join(late))
    elif sig['status'] == 'partial':
        # 빠진 자료가 판정을 바꿀 수 없다고 앱이 밝힌 때만 그대로 쓴다
        out.update({'gap': sig['reason']} if sig.get('critical_missing') is False else {'state': 'old', 'short': True, 'reason': sig['reason'].rstrip('.')})
    return out


def shut_by(engine, x, company):
    """이 앱이 새로 사는 것을 막는가. company: 펀더멘털 앱이 답하는 회사인가"""
    if engine == 'technical' and company and not CHART_BLOCKS:
        return False
    return x['entry'] == 'avoid' if engine == 'macro' else x['entry'] != 'buy'


def _entry(r, used):
    """아직 없는 사람: (답, 따른 앱, 까닭)"""
    f, m, t = r['fundamental'], r['macro'], r['technical']
    company = 'fundamental' in used
    if company and f['state'] != 'missing':
        if f['entry'] == 'avoid':
            return 'avoid', 'fundamental', '회사 실적이나 지금 주가가 기준에 맞지 않습니다. 이럴 때는 시장과 주가 흐름이 좋아도 사지 않습니다.'
        if f['entry'] == 'wait' and f['state'] == 'old':   # 판정하지 못한 것이다. 기다린다고 답이 나오는 것이 아니다
            return 'unknown', 'fundamental', f'회사의 적정 가격을 지금 계산할 수 없어 사라고도 기다리라고도 말할 수 없습니다. {f["reason"]}.'
        if f.get('moat'):
            return 'wait', 'fundamental', '가격은 맞지만 두 AI가 어닝콜을 읽고 모두 탄탄하다고 볼 때까지 기다립니다. 주가가 더 내려도 이 확인이 먼저입니다.'
        if f['entry'] == 'wait':
            return 'wait', 'fundamental', '이 회사를 지금 가격에 살 이유가 아직 부족합니다. 주가 흐름과 상관없이 회사부터 봅니다.'
    gone = [k for k in used if r[k]['state'] == 'missing']
    if gone:
        return 'unknown', gone[0], f'{NAME[gone[0]]} 자료가 없어 사라고 말할 수 없습니다.'
    good = '살 회사는 맞지만 ' if company else ''
    # 매크로는 '사지 않을 장'일 때만 막는다. 그보다 가벼운 '기다릴 장'에는 기다렸다 사도 값이 싸지지 않았다(README).
    mshut, tshut = 'macro' in used and shut_by('macro', m, company), shut_by('technical', t, company)
    if mshut and tshut:
        return 'wait', 'macro', f'{good}시장과 주가 흐름이 모두 불안해 둘 다 좋아지기를 기다립니다.'
    if mshut:
        return 'wait', 'macro', ('좋은 회사도 ' if company else '') + '시장이 크게 하락하는 동안에는 함께 떨어지기 쉬워 시장을 먼저 봅니다.'
    if tshut:
        return 'wait', 'technical', good + ('주가가 내려가는 흐름이라' if t['entry'] == 'avoid' else '주가가 아직 상승 흐름이 아니어서') + \
            ' 기다립니다. 더 싸게 사려는 것이 아니라 크게 떨어질 위험을 피하려는 것입니다.'
    if company and t['entry'] != 'buy':
        flow = '주가가 내려가는 흐름이라' if t['entry'] == 'avoid' else '주가가 아직 상승 흐름은 아니어서'
        return 'buy', 'fundamental', f'실적에 비해 지금 주가가 적당합니다. {flow} 더 떨어질 수 있지만, 과거를 보면 상승세로 돌아서길 기다렸다가는 대체로 더 비싸게 사거나 아예 못 샀습니다.'
    if 'macro' in used and m['entry'] == 'wait':
        return 'buy', 'fundamental' if company else 'technical', '시장만 보면 기다릴 때지만, 과거에는 이럴 때 기다렸다가 사도 더 싸게 사지는 못했습니다.'
    if company:
        return 'buy', 'fundamental', '실적에 비해 지금 주가가 적당하고, 시장과 주가 흐름을 봐도 말릴 이유가 없습니다.'
    return 'buy', 'technical', ('시장과 ' if 'macro' in used else '') + '주가 흐름에는 말릴 이유가 없습니다. 더 오른다는 뜻은 아닙니다.'


def _holder(r, used, short):
    """이미 가진 사람: (답, 따른 앱, 까닭, 이 답을 받친 앱). short: 차트의 말이 회사의 말보다 훨씬 짧은 기간의 것인가"""
    f, m, t = r['fundamental'], r['macro'], r['technical']
    if 'fundamental' in used and f['state'] != 'missing' and f['holder'] in ('sell', 'trim'):
        if f['holder'] == 'sell' and f['weak']:
            return 'trim', 'fundamental', '이 회사를 갖고 있을 이유가 약해졌다는 신호가 나왔습니다. 아직 뚜렷하지 않아 전부가 아니라 일부만 팝니다.', ['fundamental']
        return f['holder'], 'fundamental', '이 회사를 갖고 있을 이유가 약해졌습니다. 주가가 버티고 있어도 이것을 먼저 봅니다.', ['fundamental']
    # 매크로는 시장 이야기만 하므로 '줄일 때'가 낼 수 있는 가장 센 말일 수 있다
    out = {k: k in used and r[k]['state'] != 'missing' and r[k]['holder'] in ('sell', 'trim') for k in ('technical', 'macro')}
    strong = [k for k in out if out[k] and not r[k]['weak']]
    company = 'fundamental' in used
    if strong == ['technical'] and company and not CHART_BLOCKS and f['state'] != 'missing':
        return 'hold', 'fundamental', '주가는 하락 흐름이지만 회사와 시장에는 팔 이유가 없습니다. 주가가 더 떨어질 수는 있습니다.', used
    if len(strong) == 2 and t['holder'] == 'sell' and not short and (CHART_BLOCKS or not company):
        return 'sell', 'technical', '주가 흐름과 시장이 함께 하락세로 바뀌었습니다.', strong
    if len(strong) == 2:
        return 'trim', 'technical', '주가 흐름과 시장 모두 비중을 줄이라는 신호입니다.', strong
    if strong:
        why = '주가 흐름만 하락세로 바뀌었습니다. 더 크게 떨어질 위험을 줄이려고 전부가 아니라 일부만 줄입니다.' if strong[0] == 'technical' else '주가는 버티지만 시장이 하락세라 일부만 줄입니다.'
        return 'trim', strong[0], why, strong
    gone = [k for k in used if r[k]['state'] == 'missing']
    if gone:
        return 'unknown', gone[0], f'{NAME[gone[0]]} 자료가 없어 계속 보유해도 된다고 말할 수 없습니다.', gone
    if any(out.values()):
        k = 'technical' if out['technical'] else 'macro'
        return 'hold', k, f'{NAME[k]} 쪽에서 일부를 팔라는 신호가 나왔지만 과거에 뚜렷하게 맞았던 신호가 아니어서 아직 따르지 않습니다.', used
    return 'hold', used[0], '팔아야 할 신호가 없습니다.', used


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
        return bool(s) and not contract.check(s) and s['status'] in ('ok', 'partial') and shut_by(k, s['verdict'], 'fundamental' in used)
    shut = [k for k in used if closed(k)] if kind == 'entry' and answer == 'wait' else []
    names = shut or ([lead] if answer in ('wait', 'avoid', 'sell') else used)
    names = sorted(names, key=lambda k: k != lead)
    conds, dates = [], []
    for k in names:
        c, d = conditions(signals.get(k), answer, today)
        conds += [{**x, 'engine': k} for x in c]
        dates += [d] if d else []
    return conds, min(dates) if dates else None, shut


def gates(subject_type, stock_market=True):
    """물어볼 앱. 회사가 아니면 펀더멘털을, 주식시장과 따로 움직이는 상품(국채, 금, 인버스)이면 매크로를 뺀다."""
    return [k for k in ORDER if not (k == 'fundamental' and subject_type != 'stock') and not (k == 'macro' and not stock_market)]


def decide(signals, kind, now, subject_type='stock', stock_market=True):
    """signals: {engine: pb.signal/1 또는 None}, kind: 'entry' | 'holder'. 답은 이 규칙만 정한다."""
    r = {k: read(signals.get(k), now) for k in ORDER}
    today, used = now.date(), gates(subject_type, stock_market)
    live = [k for k in used if r[k]['state'] != 'missing']
    span = {k: signals[k]['horizon_days'] for k in live}
    # 차트의 '다시 볼 날'은 규칙이 정한 날이지 발표가 아니다
    soon = [{**x, 'engine': k} for k in live if k != 'technical' for x in signals[k].get('next_checks', [])
            if 0 <= (contract.parse_date(x['date']) - today).days <= EVENT_DAYS]
    if kind == 'entry':
        ans, lead, why = _entry(r, used)
        company = [x for x in soon if x['engine'] == 'fundamental']
        if ans == 'buy' and company:
            ans, lead, why = 'wait', 'fundamental', f'지금은 말릴 이유가 없지만 곧 {company[0]["what"]}이 있어 그 결과를 보고 정합니다.'
        basis = used if ans == 'buy' else [lead]
    else:
        short = 'technical' in span and 'fundamental' in span and span['technical'][1] <= SHORT_DAYS < span['fundamental'][0]
        ans, lead, why, basis = _holder(r, used, short)

    # 늦거나 빠진 자료로는 사라, 팔라, 계속 가져가라고 하지 않는다. 그 답을 받친 앱이 하나라도 늦으면 멈춘다.
    old = [k for k in basis if r[k]['state'] == 'old']
    held = ans if ans in ('buy', 'hold', 'trim', 'sell') and old else None
    if held:
        ans, lead = 'unknown', old[0]
        why = f'{NAME[lead]} 자료가 온전하지 않아 지금은 어떻게 하라고 권하지 않습니다. {r[lead]["reason"]}.'

    # 펀더멘털이 '팔라'의 근거를 다시 확인하는 회사(hc)는 그 근거로 팔라고 하지 않는다
    hc = (signals.get('fundamental') or {}).get('hc')
    if kind == 'holder' and hc and lead == 'fundamental' and ans in ('sell', 'trim'):
        held, ans, why = ans, 'unknown', f'팔아야 한다는 근거를 다시 확인하고 있어 지금은 팔라고 하지 않습니다. {hc}'

    conds, date, shut = flips(signals, kind, held or ans, lead, used, today)
    if date:
        date = max(date, today + dt.timedelta(days=1))      # '오늘까지 기다리세요'는 답이 아니다
    split = [k for k in live if r[lead].get(kind) and r[k][kind] != r[lead][kind]]
    weak = [k for k in used if k != 'macro' and r[k].get('weak')]      # 시장은 막지만 않으면 된다
    # 세 앱을 합친 답이 과거에 맞았는지 아직 재지 않았으므로 '높음'은 없다
    if ans == 'unknown':
        level = '없음'
    elif weak or any(r[k]['state'] != 'ok' or r[k].get('gap') for k in used):
        level = '낮음'
    else:
        level = '보통'
    return {'policy': VERSION, 'kind': kind, 'answer': ans, 'lead': lead, 'why': why, 'conditions': conds, 'shut': shut,
            'recheck': date.isoformat() if date else None, 'level': level, 'weak': weak, 'split': split, 'used': used,
            'withheld': held, 'event_soon': soon, 'engines': r}
