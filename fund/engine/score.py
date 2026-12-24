"""점수와 순위(fs-1). 판정은 engine.decide가 정하고, 점수는 같은 판정 안에서의 순서만 가른다.

살 점수: 사세요 70~100, 기다리세요 40~70, 비쌉니다 0~40.  팔 점수: 파세요 70~100, 일부 줄이세요 40~70, 그대로 0~40.
판정 구간의 절반은 '값'(지금 값에서 기대되는 연 수익률), 나머지 절반은 네 영역이 나눠 갖는다.
영역마다 먼저 100점 만점으로 재고, 그 점수에 몫을 곱해 더한다. 몫은 시험으로 고른 것이 아니라 정해 둔 출발값이다.
점수는 확률이 아니다. 봉인 시험에서 이 앱의 판정은 오를 종목을 고르지 못했다(SEALED_TEST.md)."""
import json, os
from engine import BUY, AVOID, RF

VERSION = 'fs-1'
W = dict(growth=.30, margin=.20, own=.25, risk=.25)
NAME = dict(value='값', growth='성장', margin='이익률', own='자기 과거 대비 값', risk='위험')
BAND = dict(buy=dict(buy=(70, 100), wait=(40, 70), avoid=(0, 40)), sell=dict(sell=(70, 100), trim=(40, 70), hold=(0, 40)))
SPAN = dict(buy=(BUY, .15), wait=(AVOID, BUY), avoid=(.02, AVOID)), dict(hold=(.12, RF), trim=(RF, .02), sell=(RF, .02))  # 구간 안에서 0점과 만점이 되는 기대수익률
PROOF = '이 점수로 순위를 매긴 성적은 아직 시험하지 않았습니다. 바탕이 되는 판정은 처음 보는 회사 286곳에서 오를 종목을 고르지 못했고(\'사세요\'였던 회사의 3년 수익이 다른 회사들의 중간값보다 나은 비율 50.5%, 오차 범위 45.7~55.3%), 크게 손실 보기 쉬운 가격대를 가려내는 시험만 통과했습니다.'

clip = lambda x: max(0., min(1., x))
pc = lambda x, n=0: f'{x * 100:.{n}f}%'


def areas(o):
    """네 영역을 100점 만점으로. {이름: (점수, 까닭)}"""
    bank = o['kind'] == 'bank'; g = o['bg'] if bank else o['g5']; A = {}
    A['growth'] = (100 * clip((g + .02) / .20), f"{'자기자본이' if bank else '매출이'} 앞으로 5년 매년 {pc(g)}쯤 늘 것으로 추정" if g >= 0 else f'매출이 앞으로 5년 매년 {pc(-g)}쯤 줄 것으로 추정')
    if bank: A['margin'] = (60 * clip(o['roe'] / .18) + 40 * clip((o['roe'] - o['roe_avg'] + .03) / .06), f"지난 4분기 자기자본이익률 {pc(o['roe'], 1)}, 5년 평균 {pc(o['roe_avg'], 1)}")
    else:
        d = o.get('dm'); A['margin'] = (60 * clip(o['m'] / .30) + 40 * (clip((d + .03) / .06) if d is not None else .5), f"지난 4분기 이익률 {pc(o['m'], 1)}" + (f", 1년 전보다 {d * 100:+.1f}%p".replace('-', '−') if d is not None else ''))
    k = next((k for k in (('pb',) if bank else ('pe', 'pb', 'ps')) if o['own'][k].get('pct') is not None and o['own'][k].get('now')), None)
    if k: x = o['own'][k]; A['own'] = (100 * (1 - x['pct']), f"{dict(pe='PER', pb='PBR', ps='PSR')[k]} {x['now']:.1f}배({dict(pe='지난 4분기 이익', pb='지난 분기 말 자본', ps='지난 4분기 매출')[k]} 기준), 이 회사의 과거에서 {'싼 쪽 ' + pc(max(x['pct'], .01)) if x['pct'] < .5 else '비싼 쪽 ' + pc(max(1 - x['pct'], .01))}")
    else: A['own'] = (50., '비교할 과거 기록이 3년보다 짧아 중간 점수를 줌')
    bad = [c for c in o['checks'] if c['ok'] is False]; un = [c for c in o['checks'] if c['ok'] is None]; w = max(0, o['er'] - o['er_lo'])
    A['risk'] = (max(0., 100 - 25 * len(bad) - 8 * len(un) - (15 if o.get('late') else 0) - 30 * clip((w - .01) / .04)), (f"확인 항목 {len(o['checks'])}개 중 {len(bad)}개 탈락" if bad else '확인 항목에서 탈락 없음') + (f", {len(un)}개는 자료 없음" if un else '') + f", 추정이 빗나가면 연 {pc(o['er_lo'], 1)}")
    return A


def scores(o):
    """판정이 있는 회사만. 순위는 rank()가 붙인다."""
    if 'er' not in o or not o.get('entry') or o['status'] == 'unsupported': return None
    A = areas(o); out = {}; e = o['er']
    for side, v, sp in (('buy', o['entry'], SPAN[0]), ('sell', o['holder'], SPAN[1])):
        lo, hi = BAND[side][v]; half = (hi - lo) / 2; a, b = sp[v]; P = [('value', lo + half * clip((e - a) / (b - a)), lo + half, f'지금 주가에 사면 매년 {pc(e, 1)}를 기대할 수 있음')]
        P += [(k, half * w * (A[k][0] if side == 'buy' else 100 - A[k][0]) / 100, half * w, A[k][1]) for k, w in W.items()]
        P = [dict(name=NAME[k], points=round(p, 1), max=round(m, 1), text=t) for k, p, m, t in P]; tot = round(sum(p['points'] for p in P), 1)
        if v in ('wait', 'trim', 'avoid', 'hold') and tot >= hi: P[0]['points'] = round(P[0]['points'] - (tot - hi + .1), 1); tot = round(hi - .1, 1)
        out[side] = dict(value=tot, parts=P)
    out['areas'] = {k: round(x[0]) for k, x in A.items()}
    return out


def rank(S):
    """{티커: scores} 전체에 순위를 붙인다. 같은 점수는 같은 순위."""
    for side in ('buy', 'sell'):
        V = sorted((s[side]['value'] for s in S.values()), reverse=True)
        for s in S.values(): s[side] |= dict(rank=V.index(s[side]['value']) + 1, of=len(V))
    return S


def public(s): return {k: s[k] for k in ('buy', 'sell')}


def prebuilt(root):
    p = os.environ.get('FUND_LIST') or os.path.join(root, 'list.json')
    return json.load(open(p)) if os.path.exists(p) else None


def place(s, t, L):
    """미리 만든 목록 속에서 이 종목의 순위."""
    for side in ('buy', 'sell'):
        V = [r['scores'][side]['value'] for r in L['rows'] if r.get('scores') and r['ticker'] != t]
        s[side] |= dict(rank=1 + sum(v > s[side]['value'] for v in V), of=len(V) + 1)
    return s


def listing(rows, o_until, data_as_of, computed_at, engine_version):
    return dict(schema='pb.list/1', engine='fundamental', engine_version=engine_version, score_version=VERSION, computed_at=computed_at, data_as_of=data_as_of, valid_until=o_until, proof=dict(passed=False, text=PROOF), rows=rows)
