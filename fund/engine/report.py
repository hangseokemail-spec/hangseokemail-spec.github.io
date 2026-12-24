#!/usr/bin/env python3
"""엔진 결과 → 사람이 읽는 문장과 통합 PB 공통 형식(pb.signal/1). 숫자는 모두 엔진에서 오고 여기서는 문장으로 옮기기만 한다."""
import datetime as dt, json, os, statistics as st
import engine, score, when
from engine import pc, won, josa
KST = dt.timezone(dt.timedelta(hours=9)); D = dt.date.fromisoformat
NAME = {'buy': '사세요', 'wait': '기다리세요', 'avoid': '비쌉니다'}; HOLD = {'hold': '그대로 두세요', 'trim': '일부 줄이세요', 'sell': '파세요'}
# 과거 재생 성적은 replay.py가 record.json에 적은 값만 쓴다. 맞음 = 3년 총수익이 같은 날 이 회사들의 중간보다 나았는가(비쌉니다·기다리세요는 못했는가)
REC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sealed.json')))   # 처음 보는 회사로 한 번만 한 시험. 이미 본 회사의 재생은 record.json
px = lambda x: f'{x:,.0f}달러' if x >= 100 else f'{x:,.1f}달러'
WHY = {'growth': '매출이 줄고 있습니다', 'peak': '이익률이 이 회사의 5년 평균보다 훨씬 높아 고점일 수 있습니다', 'margin': '이익률이 1년 전보다 크게 떨어졌습니다', 'cash': '장부상 이익만큼 현금이 들어오지 않습니다',
       'fcf': '투자가 많아 남는 현금이 없습니다', 'oneoff': '일회성 큰 손익이 섞여 있어 다음 분기를 봐야 합니다', 'short': '이익을 낸 기간이 짧아 평소 수준을 알 수 없습니다', 'late': '최근 분기 공시가 아직 자료에 들어오지 않았습니다'}


def label(o):
    if o['status'] == 'partial' or 'entry' not in o: return '판정 보류'
    w = o['why']; g = o.get('g5', 0); own = (o['own'].get('pe') or {}).get('pct')
    if o['entry'] == 'buy': return '싸게 거래되는 성장주' if g >= .10 else '기대가 낮은 값' if o.get('g_need', 1) < .04 else '제값보다 싼 편'
    if w == 'moat': return '가격은 맞지만 더 확인'
    if o['entry'] == 'wait' and w == 'quality': return '값은 되는데 확인이 필요' if o['er'] >= engine.BUY else '값도 실적도 애매'
    if o['entry'] == 'wait' and w == 'range': return '가격은 적당한데 범위가 넓음'
    if o['entry'] == 'wait': return '좋지만 아직 비쌈' if g >= .08 else '제값에 가까움'
    return '기대가 너무 앞선 값' if o.get('g_need', 0) > .25 else '버는 것보다 비싼 값'


def line(o):
    if o['status'] == 'partial': return f"{o['reason'].rstrip('.')}. 그래서 사라거나 팔라는 판정을 하지 않습니다." if 'reason' in o else ''
    e = f"지금 주가 {px(o['price'])}에 사면 매년 약 {pc(o['er'], 1)}의 수익을 기대할 수 있다고 추정합니다."
    if o['edge'] and o['entry'] == 'buy': e += f" 기준인 연 9%를 겨우 넘어, 종가가 {o['buy_px']:,.2f}달러를 넘으면 답이 '기다리세요'로 바뀝니다."
    elif o['edge'] and o['why'] != 'quality': e += ' 기준선에 바짝 붙어 있어 작은 변화에도 판정이 바뀔 수 있습니다.'
    if o['entry'] == 'buy': return e + (' 기준인 연 9%를 넘고, ' if not o['edge'] else ' ') + ('두 AI(클로드, 아스트라)가 어닝콜을 따로 읽고 모두 탄탄하다고 봤습니다.' if o.get('moat') else '확인 항목에서 크게 걸리는 것이 없습니다.')
    if o['why'] == 'moat':
        r = o['read']; return e + ' 가격은 맞지만 ' + (dict(none='아직 두 AI가 어닝콜을 읽지 않아, 해자를 확인할 때까지 사라고 하지 않습니다.', old='새 분기 어닝콜을 다시 읽을 때까지 사라고 하지 않습니다.').get(r['a']) or ('클로드와 아스트라의 답이 갈렸습니다. ' if r['a'] == 'split' else '두 AI 모두 더 확인해야 한다고 봅니다. ') + r['line'])
    if o['why'] == 'quality':
        b = [WHY[x] for x in o['bad']]; return e + (' 값은 되지만 ' if o['er'] >= engine.BUY else ' ') + b[0] + '.'
    if o['why'] == 'range': return e + f" 다만 낮게 잡으면 연 {pc(o['er_lo'])}라 추정 범위가 넓습니다."
    # 계산한 값이 지금 주가의 3분의 1도 안 되면 그 숫자는 기다릴 가격이 아니다. 지금 주가가 무엇을 기대하는지로 말한다(석스님 2026-12-24 팔로알토 화면)
    if o['buy_px'] < o['price'] / 3 and (o.get('g_need') or 0) > .05: return e + f" 연 9%를 벌려면 매출이 5년 동안 매년 {pc(o['g_need'])}씩 늘어야 하는데, 추정은 {pc(o['g5'])}입니다."
    return e + f" 연 9%를 기대하려면 {px(o['buy_px'])} 아래여야 합니다."


def reasons(o):
    """(근거, 반대 근거). 각각 text, value, unit, source, as_of"""
    src = f"{o['end']} 분기 SEC 공시"; E, C = [], []
    a = lambda L, t, v, u, s=src, d=o['filed']: L.append(dict(text=t, value=round(v, 2) if v is not None else None, unit=u, source=s, as_of=d))
    good = o.get('entry') == 'buy'; est = '이 앱의 추정(과거 비슷한 사례와 회사 전망)'
    if o['kind'] == 'normal' and 'er' in o:
        if o.get('gsrc'): g = o['gsrc']; a(E, f"회사가 말한 전망: {g['item']} {g['value']}", None, '', f"{g['call']} 어닝콜", g['call'])
        a(E, f"최근 분기 매출은 1년 전보다 {o['y0'] * 100:+.0f}%, 앞으로 5년은 매년 {pc(o['g5'])}로 추정합니다(범위 {pc(o['g5lo'])}~{pc(o['g5hi'])}).", o['g5'] * 100, '%', est)
        a(E, f"지금 주가에서 연 9%를 벌려면 매출이 5년 동안 매년 {pc(abs(o['g_need']))}{' 늘어야 합니다' if o['g_need'] > .005 else '씩 줄어도 됩니다'}.", o['g_need'] * 100, '%', '지금 주가를 거꾸로 계산')
        a(E, f"지난 4분기 이익률은 {pc(o['m'], 1)}이고, 5년 평균은 {pc(o['mb'], 1)}입니다. 5년 뒤 {pc(o['ms'][4], 1)}로 추정합니다.", o['m'] * 100, '%')
    elif o['kind'] == 'bank' and 'er' in o:
        a(E, f"지난 4분기 자기자본이익률은 {pc(o['roe'], 1)}이고, 5년 평균은 {pc(o['roe_avg'], 1)}입니다.", o['roe'] * 100, '%')
        a(E, f"지금 PBR은 {o['own']['pb']['now']:.2f}배입니다.", o['own']['pb']['now'], '배')
        a(E, f"최근 분기 매출은 1년 전보다 {o['y0'] * 100:+.0f}%입니다.", o['y0'] * 100, '%')
    else:
        a(E, f"최근 분기 매출은 1년 전보다 {o['y0'] * 100:+.0f}%입니다.", o['y0'] * 100, '%'); a(E, f"최근 4분기 이익률은 {pc(o['m'], 1)}입니다.", o['m'] * 100, '%'); a(E, o['reason'] + '.', None, '')
    k = 'pb' if o['kind'] == 'bank' else 'pe'; w = o['own'].get(k) or {}; nm = {'pe': 'PER', 'pb': 'PBR'}[k]; cheap = None
    if w.get('pct') is not None:
        p = w['pct']; t = f"{nm} {w['now']:.1f}배는 이 회사의 과거({w['since'][:4]}년부터) 중간값 {w['med']:.1f}배와 비교해 {'가장 비싼 쪽 ' + pc(1 - p) if p >= .5 else '가장 싼 쪽 ' + pc(p)} 안에 듭니다." if .02 < p < .98 else f"{nm} {w['now']:.1f}배는 이 회사의 과거({w['since'][:4]}년부터)에서 거의 가장 {'비싼' if p > .5 else '싼'} 수준입니다. 중간값은 {w['med']:.1f}배였습니다."
        cheap = p < .5; a(E if (cheap == good) else C, t, w['now'], '배', '공시 실적과 종가로 계산', o['price_d'])
    if 'er' in o:
        if good:
            if o.get('moat'): a(C, '가장 걱정되는 점: ' + (o['read'].get('brief') or o['read']['against']), None, '', f"{o['read']['call']} 어닝콜과 그 뒤의 소식", o['read']['call']); C.insert(0, C.pop())   # 맨 앞에
            for c in [c for c in (o.get('said') or {}).get('changed', []) if c['kind'] == 'risk'][:2]: a(C, f"계산에 넣지 않은 위험: {c['text']}", None, '', f"{c['after']} 공시" if c.get('after') else f"{o['said']['date']} 어닝콜", c.get('after') or o['said']['date'])
            for x in o['bad']: a(C, WHY[x] + '.', None, '')
            if pc(o['er_lo']) != pc(o['er']): a(C, f"성장률과 이익률이 낮게 나오면 기대수익률은 연 {pc(o['er_lo'])}로 내려갑니다.", o['er_lo'] * 100, '%', est)
            if o['kind'] == 'normal' and o['g_need'] < .02: a(C, '주가가 이렇게 낮다는 것은 시장이 매출이 거의 늘지 않거나 줄 것으로 본다는 뜻이기도 합니다.', o['g_need'] * 100, '%', '지금 주가를 거꾸로 계산')
        else:
            for x in o['bad']: a(E, WHY[x] + '.', None, '')
            if pc(o['er_hi']) != pc(o['er']): a(C, f"성장률과 이익률이 높게 나오면 기대수익률은 연 {pc(o['er_hi'])}까지 올라갑니다.", o['er_hi'] * 100, '%', est)
    if 'er' in o and o.get('oldq'): a(C, f"사업 분리 등으로 매출 기준이 바뀌어, {o['newfrom'][:4]}년 {int(o['newfrom'][5:7])}월 분기부터만 같은 기준으로 비교합니다. 이익률의 5년 평균에는 그 전 숫자가 섞여 있습니다.", None, '', 'SEC에 처음 낸 숫자와 다시 낸 숫자를 대조')
    if not C: a(C, '이 회사는 이익 외의 다른 요인(자산, 기술, 부동산)이 주가를 좌우할 수 있어 실적만 보면 틀릴 수 있습니다.', None, '', '방법의 한계')
    if o['kind'] == 'normal' and o.get('p') and max(o['ms']) and o.get('sector') == '기술' and len(C) < 3: a(C, '비슷한 과거 사례는 지금까지 살아남은 회사들의 기록이라, 뒤처져 사라진 회사의 사례는 빠져 있습니다.', None, '', '방법의 한계')
    return E[:5], C[:5]


def nextcheck(o, today):
    if o.get('next'): return dict(date=o['next'], what=f"{o['name']} 다음 실적 발표"), False
    base = D(o['said']['date']) if o.get('said') else D(o['end']) + dt.timedelta(days=35); d = base + dt.timedelta(days=91)
    while d.isoformat() < today: d += dt.timedelta(days=91)
    return dict(date=d.isoformat(), what=f"{o['name']} 다음 실적 발표(날짜 미정, 지난 발표에서 석 달 뒤로 추정)"), True


def trust(e):
    r = REC['entry'][e]; p = r['beat'] if e == 'buy' else 1 - r['beat']; lo, hi = r['ci'] if e == 'buy' else [1 - r['ci'][1], 1 - r['ci'][0]]
    return f"규칙을 만들 때 보지 않은 회사 {REC['cos']}곳으로 시험했습니다. '{NAME[e]}'가 나온 {r['n']:,}번 가운데, 3년 뒤 다른 회사들의 중간값보다 {'나았던' if e == 'buy' else '못했던'} 비율은 {pc(p)}입니다(오차 범위 {pc(lo)}~{pc(hi)}). 오를 종목을 고르는 데는 도움이 되지 않았습니다. 주가가 기대에 맞는지 따져 보고, 크게 손실 보기 쉬운 가격대를 피하는 데 쓰세요."


def sections(o):
    S = []; w = o['own']
    if 'er' in o:
        S.append(dict(title=f"{NAME[o['entry']]} · {label(o)}", lines=[line(o), f"성장과 이익률을 낮게 잡으면 연 {pc(o['er_lo'])}, 높게 잡으면 연 {pc(o['er_hi'])}입니다. 이미 갖고 있다면 {HOLD[o['holder']]}."]))
        S.append(dict(title='값의 기준', lines=[f"{px(o['buy_px'])} 아래: 연 9%를 기대할 수 있는 가격" + (f" (추정 범위 {px(o['buy_lo'])}~{px(o['buy_hi'])})"), f"{px(o['avoid_px'])} 위: 연 6.5%도 어려운 값"]))
    else: S.append(dict(title='판정 보류', lines=[line(o)]))
    if o['kind'] == 'normal' and 'g5' in o:
        L = [f"매출: 지난 5년 연 {pc(o['g5past'])} → 앞으로 5년 연 {pc(o['g5'])} 추정({pc(o['g5lo'])}~{pc(o['g5hi'])})" if o.get('g5past') is not None else f"매출: 앞으로 5년 연 {pc(o['g5'])} 추정({pc(o['g5lo'])}~{pc(o['g5hi'])})", f"이익률: 지금 {pc(o['m'], 1)} → 5년 뒤 {pc(o['ms'][4], 1)} 추정"]
        if 'g_need' in o: L.append(f"연 9%를 벌려면 필요한 성장: 매년 {pc(o['g_need'])}")
        S.append(dict(title='성장과 이익률', lines=L))
    L = [f"{n} {w[k]['now']:.1f}배 · 과거 중간값 {w[k]['med']:.1f}배 · 평소 범위 {w[k]['p20']:.1f}~{w[k]['p80']:.1f}배" for k, n in (('pe', 'PER(지난 4분기)'), ('pb', 'PBR(지난 분기 말)'), ('ps', 'PSR(지난 4분기)')) if w[k].get('med') and w[k]['now']]
    if L: S.append(dict(title='자기 과거와 비교', lines=L))
    s = o.get('said')
    if s:
        if s['guide']: S.append(dict(title=f"회사가 말한 전망 ({s['date']} 어닝콜)", lines=[f"{g['item']}: {g['value']}" + (f" ({g['prev']})" if g.get('prev') else '') for g in s['guide'][:4]]))
        if s['changed']: S.append(dict(title='지난 분기와 달라진 말', lines=[('▲ ' if c['kind'] == 'up' else '▼ ' if c['kind'] == 'dn' else '· ') + c['text'] for c in s['changed'][:4]]))
    if len(o['track']) >= 2:
        v = [x['gap'] for x in o['track']]; S.append(dict(title='약속을 지켰나', lines=[f"실제 매출은 전망 중간값을 최근 {len(v)}번 중 {sum(x > 0 for x in v)}번 웃돌았고, 차이는 보통 {st.median(v) * 100:+.1f}%였습니다."]))
    if 'er' in o and o['why'] != 'moat': S.append(dict(title='이 판정을 얼마나 믿을까', lines=[trust(o['entry'])]))
    return S


def signal(o, url=None, L=None):
    now = dt.datetime.now(KST).replace(microsecond=0); base = dict(schema='pb.signal/1', engine='fundamental', engine_version=f"{o['model']}/{o['rules']}", status=o['status'], subject=dict(type='etf' if 'ETF' in o.get('reason', '') else 'stock', ticker=o['t'], name=o['name']), computed_at=now.isoformat())
    if o['status'] == 'unsupported': return base | dict(reason=o['reason'])
    nc, guess = nextcheck(o, o['asof']); E, C = reasons(o); t = o['t']; r = REC['entry'].get(o.get('entry')); T = []
    close_t = dt.datetime.combine(D(o['price_d']), dt.time(16, 0), dt.timezone(dt.timedelta(hours=-5))).astimezone(KST); until = dt.datetime.combine(D(nc['date']), dt.time(6, 0), KST)
    if o['asof'] >= dt.date.today().isoformat(): close_t = min(close_t, now)
    until = max(until, close_t + dt.timedelta(days=1)); out = base
    if o['status'] == 'partial' or 'er' not in o: out |= dict(status='partial', reason=o['reason'], verdict=dict(entry='wait', holder='hold', label='판정 보류', line=line(o)), confidence=dict(p=.5, kind='estimate', basis='가치를 평가할 수 없어 판정하지 않았습니다. 0.5는 확률을 계산한 값이 아니라 빈칸을 채운 값입니다.', n=None, base_rate=None))
    else:
        p = r['beat'] if o['entry'] == 'buy' else 1 - r['beat']
        out |= dict(verdict=dict(entry=o['entry'], holder=o['holder'], label=label(o), line=line(o)), confidence=dict(p=round(p, 3), kind='estimate', n=r['n'], base_rate=.5,
                    basis=f"맞을 확률은 같은 기간의 3년 수익이 이 앱이 보는 회사들의 중간값보다 {'나을' if o['entry'] == 'buy' else '못할'} 확률입니다. {REC['since']}~{REC['until']} 공시일 기준으로, 규칙을 만들 때 보지 않은 회사 {REC['cos']}곳의 {r['n']:,}건에서 계산한 수치입니다. 살아남은 회사만 포함돼 있어 추정치로 적습니다. 종목을 고르는 능력은 이 시험을 통과하지 못했습니다." + (' 두 AI가 모두 탄탄하다고 본 회사만 고르는 지금 규칙의 성적은 아직 없습니다.' if o.get('moat') else '')))
        if o['entry'] != 'buy' and o['why'] == 'price': T.append(dict(id='f-buy', effect='recheck' if o.get('moat') is False else 'entry_buy', metric=f'price:{t}', op='<=', value=round(o['buy_px'], 2), basis='close', days=1, expires=nc['date'], text=f"{px(o['buy_px'])} 아래로 내려오면 연 9%를 기대할 수 있는 가격입니다." + (' 두 AI가 어닝콜을 읽고 모두 탄탄하다고 봐야 사라고 합니다.' if o.get('moat') is False else '')))
        if o['entry'] != 'avoid': T.append(dict(id='f-avoid', effect='entry_avoid', metric=f'price:{t}', op='>', value=round(o['avoid_px'], 2), basis='close', days=1, expires=nc['date'], text=f"{px(o['avoid_px'])} 위로 올라가면 연 6.5% 수익도 기대하기 어려운 가격입니다."))
        if o['holder'] == 'hold': T.append(dict(id='f-trim', effect='holder_trim', metric=f'price:{t}', op='>', value=round(o['rf_px'], 2), basis='close', days=1, expires=nc['date'], text=f"{px(o['rf_px'])} 위면 기대수익률이 국채 이자 수준이라 일부 줄일 가격입니다."))
        if o['kind'] == 'normal':
            lim = round((o['m'] - max(.03, .2 * abs(o['m']))) * 100, 1); T.append(dict(id='f-margin', effect='recheck', metric=f"fund:{t}:{'op_margin' if o['use'] == 'oi_a' else 'net_margin'}", op='<', value=lim, basis='release', days=1, expires=nc['date'], text=f"다음 실적에서 최근 4분기 이익률이 {lim}% 아래로 떨어지면 추정을 다시 해야 합니다."))
        if o['why'] == 'moat': out['confidence'] = dict(p=.5, kind='estimate', n=None, base_rate=None, basis='두 AI가 어닝콜을 읽는 조건을 넣은 뒤의 성적은 아직 없습니다. 0.5는 확률을 계산한 값이 아니라 빈칸을 채운 값입니다.')
    late = o['late']; s = o.get('said'); sc = score.scores(o)
    if sc: out |= dict(scores=score.public(score.place(sc, t, L) if L else sc))
    return out | dict(data_as_of=close_t.isoformat(), valid_until=until.isoformat(), horizon_days=[365, 1095], triggers=T, next_checks=[nc], evidence=E, counter=C,
                      inputs=[dict(name='sec_quarterly', as_of=o['filed'], stale=late), dict(name='price_close', as_of=o['price_d'], stale=(D(o['asof']) - D(o['price_d'])).days > 5)] + ([dict(name='earnings_call_cards', as_of=s['date'], stale=(D(o['asof']) - D(s['date'])).days > 130)] if s else []),
                      detail=dict(sections=sections(o)) | (dict(url=f'{url}#{t.lower()}') if url else {}) | {k: o.get(k) for k in ('er', 'er_lo', 'er_hi', 'g5', 'g5lo', 'g5hi', 'g5past', 'g_need', 'm', 'ms', 'buy_px', 'avoid_px', 'price', 'bad', 'edge', 'own', 'track')} | dict(when=when.conditions(o)))
