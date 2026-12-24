#!/usr/bin/env python3
"""타점 — 차트만으로 '지금 사도 되나, 안 되면 언제·얼마에, 언제 파나'에 답한다.

  python3 ta/engine.py signal --ticker NVDA [--asof 2025-04-08]   통합 PB 공통 형식(pb.signal/1) JSON 하나
  python3 ta/engine.py ask NVDA                                    사람이 읽는 글
  python3 ta/engine.py list [--asof 2025-04-08]                    점수순 전체 목록(pb.list/1)
  python3 ta/engine.py build [--out ta/data] [--tickers A,B]       화면용 파일 만들기(매일)
"""
import argparse
import datetime as dt
import json
import os
import pickle
import re
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

START = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import carry          # noqa: E402
import data as D      # noqa: E402
import intraday       # noqa: E402
import rules as R     # noqa: E402
import score as P     # noqa: E402
import stage as G     # noqa: E402
from members import members, sp500  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
WAIT_DAYS = 20                                      # 다시 볼 기한(거래일)
RISK = json.load(open(os.path.join(HERE, 'risk.json'), encoding='utf-8'))
STATS = json.load(open(os.path.join(HERE, 'stats.json'), encoding='utf-8'))
KR = json.load(open(os.path.join(HERE, 'stats_kr.json'), encoding='utf-8'))['late']
URL = 'https://seoks.app/ta/#'


def money(v, cur='$'):
    if cur == '₩':
        return f'{v:,.0f}원'
    return f'${v:,.2f}' if v < 1000 else f'${v:,.0f}'


def prob(p):
    return f'{p * 100:.0f}%'


def pct(v, sign=True):
    s = f'{abs(v) * 100:.1f}%'
    return ('+' if v > 0 else '−' if v < 0 else '') + s if sign else s


def day_ko(s):
    y, m, d = s.split('-')
    return f'{int(m)}월 {int(d)}일'


def josa(word, a, b):
    """받침에 맞는 조사. 숫자·영문으로 끝나면 읽는 소리로 고른다."""
    ch = word.rstrip(')%').strip()[-1:]
    if '가' <= ch <= '힣':
        return word + (a if (ord(ch) - 0xAC00) % 28 else b)
    return word + (a if ch in '013678LMNR' else b)


def next_open(day, now=None):
    """다음에 주문할 수 있는 미국 정규장 시작(한국 시간). 시세가 밀렸으면 이미 지난 장은 건너뛴다."""
    while True:
        day = D.next_sessions(day, 1)
        t = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(9, 30), ZoneInfo('America/New_York')).astimezone(KST)
        if not now or t > now:
            return t


def analyze(b):
    """일봉 묶음 → 판정과 모든 숫자. 글은 쓰지 않는다(화면·텔레그램이 함께 쓴다)."""
    c, i = b['close'], len(b['close']) - 1
    st = R.states(c)
    s200, s50, hi = R.sma(c, 200), R.sma(c, 50), R.rolling_max(c, 252)
    lv = R.next_day_levels(c)
    k = i
    while k > R.MIN_BARS and st[k - 1] == st[i]:
        k -= 1
    checks = R.trend_checks(c, s200, hi, i)
    a = dict(state=st[i], since=b['date'][k], since_days=i - k + 1, since_more=k <= R.MIN_BARS - 1, close=c[i], chg=c[i] / c[i - 1] - 1,
             sma200=s200[i], sma50=s50[i], high252=hi[i], slope200=s200[i] / s200[i - 20] - 1,
             mom=c[i - 21] / c[i - 252] - 1, checks=checks,
             floor=lv['trend_floor'], sell=lv['sell'])
    if st[i] != R.BUY:
        a['need'] = max(lv['trend_floor'], c[i])               # 이 가격 위를 지켜야 상승세가 갖춰진다
        a['earliest'] = R.days_to_trend(c, a['need'] * 1.0005)
    return a


_market = {}


def market(asof=None):
    """시장 스위치. S&P 500 지수를 쓰고, 긴 지수 자료가 없는 곳에서는 SPY로 센다."""
    if asof not in _market:
        x = [(t, b) for t, b in ((t, D.bars(t, asof)) for t in ('^GSPC', 'SPY')) if b and len(b['close']) >= R.MIN_BARS]
        _market[asof] = dict(G.market_on(x[0][1]['close']), date=x[0][1]['date'][-1], src=x[0][0], s199=sum(x[0][1]['close'][-199:])) if x else None
    return _market[asof]


def trend(b, a, asof, m):
    """추세의 자리와, 어느 값을 넘거나 깨면 무엇을 하나"""
    k = market(asof)
    if not k or len(b['close']) <= R.MIN_BARS + 5:
        return None
    r = G.find(b, k['on'])
    r.update(name=G.NAME[r['stage']], market=k, say=G.say(r, k['on'], a['state'] == R.BUY), share=list(G.share(r, k['on'], a['state'] == R.BUY)), plan=G.plan(r, k['on'], a.get('need'), m))
    return {x: (round(v, 6) if isinstance(v, float) else v) for x, v in r.items()}


def label(a):
    return {R.BUY: '지금 사도 됩니다', R.WAIT: '기다리세요', R.EDGE: '기다리세요', R.AVOID: '사지 마세요'}[a['state']]


def own_label(a):
    return {R.AVOID: '파세요', R.EDGE: '팔 준비를 하세요'}.get(a['state'], '계속 보유하세요')


def lines(a, date, cur):
    """(없는 사람에게 한 문장, 가진 사람에게 한 문장)"""
    m = lambda v: money(v, cur)
    hold = f'종가가 {m(a["sell"])} 아래로 내려가기 전까지 보유하세요.'
    if a['state'] == R.BUY:
        return f'상승세가 유지되고 있습니다. 다음 장이 열릴 때 사고, 종가가 {m(a["sell"])} 아래로 내려가면 파세요.', hold
    if a['state'] == R.WAIT:
        return _wait(a, date, m), hold
    if a['state'] == R.AVOID:
        return f'상승세가 꺾였습니다. 종가가 {m(a["need"])} 위로 돌아오기 전에는 사지 마세요.', f'파는 선 아래로 마감한 지 {a["since_days"]}일째입니다. 다음 장이 열릴 때 파세요.'
    return f'200일 평균 아래로 내려왔습니다. 파는 선이 바로 아래라 지금 사면 곧 팔게 되기 쉽습니다. 종가가 {m(a["need"])} 위로 올라올 때까지 기다리세요.', f'파는 선 바로 위입니다. 종가가 {m(a["sell"])} 아래로 내려가면 파세요.'


def _wait(a, date, m):
    k, early = a['earliest'], a['earliest'] and day_ko(D.next_sessions(date, a['earliest']))
    up = a['need'] > a['close'] * 1.0001
    if k == 1:
        return f'종가가 {m(a["need"])} 위로 올라오면 상승세 조건이 갖춰집니다. 그다음 날 사세요.'
    why = '200일 평균이 아직 오르지 않고 있습니다' if not a['checks'][1] else '1년 흐름이 아직 하락세입니다' if not a['checks'][2] else '1년 최고가에서 멀리 내려와 있습니다'
    if not k:
        return f'평균선 위로 올라왔지만 {why}. 이 가격을 유지해도 반년 안에는 상승세 조건이 갖춰지지 않습니다.'
    return f'평균선 위로 올라왔지만 {why}. ' + (f'{m(a["need"])} 위로 올라와 유지하면' if up else '지금 가격을 유지하면') + f' 이르면 {early}에 매수 구간이 됩니다.'


def confidence_kr(a):
    """국내는 2018년 이후 급락을 가르는 힘이 확인되지 않았다. 잰 비율을 그대로 내되 추정으로 낮춘다."""
    s, base, buy = KR['states'][a['state']], KR['all'], a['state'] == R.BUY
    f = lambda x: round(1 - x['drop20'] if buy else x['drop20'], 3)
    return dict(p=f(s), kind='estimate', n=s['n'], base_rate=f(base), basis=f'{KR["start"][:4]}~{KR["end"][:4]}년 국내 큰 회사 {KR["stocks"]}곳, 이 상태에서 60거래일 안에 종가가 20% 넘게 {"빠지지 않은" if buy else "빠진"} 비율. 전체와 뚜렷한 차이가 없어 근거로 쓰기 어렵다.')


def confidence(a):
    """검증에서 확인된 강점(크게 빠질 자리를 가름)으로만 말한다. 학습에 쓰지 않은 기간의 실측(stats.json)."""
    s, base = STATS['states'][a['state']], STATS['all']
    buy = a['state'] == R.BUY
    p, b = (1 - s['drop20'], 1 - base['drop20']) if buy else (s['drop20'], base['drop20'])
    return dict(p=round(p, 3), kind='backtest' if STATS['sealed'] and STATS['passed']['drop'] else 'estimate', n=s['n'], base_rate=round(b, 3),
                basis=f'{STATS["period"]} 미국 {STATS["stocks"]:,}종목, 이 상태에서 60거래일 안에 종가가 20% 넘게 {"빠지지 않은" if buy else "빠진"} 비율. '
                      f'오를 확률이 아니다. {STATS["bias"]}')


def signal(ticker, asof=None, with_bars=False):
    now = dt.datetime.now(KST).replace(microsecond=0)
    t = D.norm(ticker)
    out = dict(schema='pb.signal/1', engine='technical', engine_version=R.VERSION, status='ok',
               subject=dict(type='stock', ticker=t, name=D.names().get(t, (t,))[0]), computed_at=now.isoformat())

    def no(reason, status='unsupported'):
        out.update(status=status, reason=reason)
        return out
    if not D.valid(t):
        out['subject']['ticker'] = 'UNKNOWN'
        return no('종목 코드를 알아볼 수 없습니다. 미국 티커(예: NVDA)나 국내 6자리 번호로 물어보세요.')
    b = D.bars(t, asof)
    if not b:
        return no('이 종목의 시세를 찾지 못했습니다.')
    if len(b['close']) < R.MIN_BARS:
        return no(f'상장 뒤 거래일이 {len(b["close"])}일뿐입니다. 1년치({R.MIN_BARS}일)가 쌓여야 판정합니다.')
    if len(set(b['close'][-60:])) < 10 or R.vol60(b['close']) < 0.003:
        return no('최근 석 달 동안 가격이 거의 움직이지 않아 차트로 판정하지 않습니다. 단기 채권 ETF이거나 인수 가격에 묶인 종목일 수 있습니다.')
    a, date = analyze(b), b['date'][-1]
    cur = '₩' if t.endswith(('.KS', '.KQ')) else '$'
    m = lambda v: money(v, cur)
    kr = cur == '₩'
    no_line, own_line = lines(a, date, cur)
    say, own_say = label(a), own_label(a)
    if kr:                                       # 근거가 없는 시장에는 사라·팔라고 하지 않고 차트의 모양만 말한다
        say = own_say = {R.BUY: '상승세입니다', R.WAIT: '상승세 조건이 덜 갖춰졌습니다', R.EDGE: '200일 평균 바로 아래입니다', R.AVOID: '상승세가 꺾인 상태입니다'}[a['state']]
        no_line = own_line = f'200일 평균은 {m(a["sma200"])}입니다. 국내에서는 이런 차트 모양으로 앞으로의 흐름을 가려낼 수 없어 매수·매도 의견을 내지 않습니다.'
    until = D.next_sessions(date, WAIT_DAYS)
    st, ev = a['state'], lambda text, value, unit: dict(text=text, value=round(value, 4), unit=unit, source='공동 시세 풀 일봉', as_of=date)
    trig = []

    def add(id_, effect, op, value, text, expires=None):
        trig.append(dict(id=id_, effect=effect, metric=f'price:{t}', op=op, value=round(value, 4), basis='close', days=1, expires=expires, text=text))
    if st == R.BUY:
        add('floor', 'entry_avoid', '<', a['floor'], f'종가가 {m(a["floor"])} 아래면 새로 사지 않습니다.', D.next_sessions(date, 1))
    elif a['earliest'] == 1:
        add('trend', 'entry_buy', '>', a['need'], f'종가가 {m(a["need"])} 위면 상승세 조건이 갖춰집니다. 다음 장이 열릴 때 사세요.', D.next_sessions(date, 1))
    else:
        add('trend', 'recheck', '>', a['need'], f'종가가 {m(a["need"])} 위로 올라오면 다시 봅니다.', until)
    if st != R.AVOID:
        add('sell', 'holder_sell', '<', a['sell'], f'종가가 {m(a["sell"])} 아래면 파세요.', D.next_sessions(date, 1))
    if kr:
        trig = [dict(x, effect='recheck', text=f'종가가 {m(x["value"])} {"아래로 내려가면" if x["op"] == "<" else "위로 올라오면"} 차트의 모양이 바뀝니다.') for x in trig]
    checks = []
    if a.get('earliest'):
        checks.append(dict(date=D.next_sessions(date, a['earliest']), what='지금 필요한 가격을 계속 유지한다고 가정할 때, 상승세 조건이 모두 갖춰지는 가장 이른 날입니다.'))
    evid = [ev(f'종가 {josa(m(a["close"]), "이", "가")} 200일 평균보다 {pct(abs(a["close"] / a["sma200"] - 1), False)} {"높습니다" if a["close"] > a["sma200"] else "낮습니다"}.', (a['close'] / a['sma200'] - 1) * 100, '%'),
            ev(f'200일 평균은 한 달 전보다 {pct(abs(a["slope200"]), False)} {"올랐습니다" if a["slope200"] > 0 else "내렸습니다"}.', a['slope200'] * 100, '%'),
            ev(f'1년 최고 종가까지 {pct(1 - a["close"] / a["high252"], False)} 남았습니다.' if a['close'] < a['high252'] else '1년 최고 종가를 새로 썼습니다.', (a['close'] / a['high252'] - 1) * 100, '%'),
            ev(f'한 달 전 가격은 1년 전보다 {pct(abs(a["mom"]), False)} {"높았습니다" if a["mom"] > 0 else "낮았습니다"}.', a['mom'] * 100, '%')]
    s, base = (KR['states'][st], KR['all']) if kr else (STATS['states'][st], STATS['all'])
    src, end = (f'국내 {KR["stocks"]}곳 {KR["start"][:4]}~{KR["end"][:4]}년', KR['end']) if kr else (f'검증 {STATS["period"]}', STATS['end'])
    lose = 1 - s['win60'] if st == R.BUY else s['win60']
    counter = [dict(text=f'과거 같은 상태에서도 60거래일 뒤 100번 중 {lose * 100:.0f}번은 {"내렸습니다" if st == R.BUY else "올랐습니다"}.', value=round(lose * 100, 1), unit='%', source=src, as_of=end)]
    if st == R.BUY and not kr:
        counter.append(dict(text=f'같은 상태의 종목도 60거래일 안에 100번 중 {s["drop20"] * 100:.0f}번은 20% 넘게 빠졌습니다. 곧 오른다는 뜻이 아니라 크게 빠질 위험이 낮다는 뜻입니다.', value=round(s['drop20'] * 100, 1), unit='%', source=src, as_of=end))
    entry = 'wait' if kr else 'buy' if st == R.BUY else 'avoid' if st == R.AVOID else 'wait'
    out.update(
        data_as_of=D.prices.us_close_kst(dt.date.fromisoformat(date)).isoformat() if cur == '$' else f'{date}T15:30:00+09:00',
        valid_until=D.prices.us_close_kst(dt.date.fromisoformat(D.next_sessions(date, 1))).isoformat(),
        verdict=dict(entry=entry, holder='sell' if st == R.AVOID and not kr else 'hold', label=say, line=no_line),
        confidence=(confidence_kr if kr else confidence)(a), horizon_days=[5, 60], triggers=trig, next_checks=checks, evidence=evid, counter=counter,
        inputs=[dict(name=b['src'], as_of=date, stale=b['stale'])])
    if not kr:
        out['scores'] = P.scores(a, R.vol60(b['close']))
    why = []
    if b['stale']:
        why.append(f'시세가 {day_ko(date)} 종가까지만 들어왔습니다.')
    if b.get('gaps'):
        why.append(f'{", ".join(day_ko(d) for d in b["gaps"])} 시세가 비어 있습니다.')
    if kr:
        why.append('국내 종목에서는 2018년 이후 이 신호가 급락을 가려내지 못했습니다.')
    if why:
        out.update(status='partial', reason=' '.join(why), **({} if b['stale'] else dict(critical_missing=False)))
    hist = R.trades(b['date'], b['open'], b['close']) if len(b['close']) > 750 else []
    now_px = None if asof else D.live(t)
    if now_px:
        s2 = analyze({k: (v + [now_px['price']] if k == 'close' else v + ['지금'] if k == 'date' else v) for k, v in b.items() if k in ('close', 'date')})
        now_px = dict(price=now_px['price'], time=now_px['time'], state=s2['state'], label=label(s2))
    plan = []
    if st == R.BUY and not kr:
        at = a['close']
        plan.append(f'지금 가격 {m(at)}, 파는 선 {m(a["sell"])}: 틀리면 손실 폭은 약 {pct(1 - a["sell"] / at, False)}입니다.')
    a['open'] = next_open(date, None if asof else now).isoformat() if cur == '$' else None
    out['detail'] = dict(
        url=URL + t, holder_label=own_say, holder_line=own_line, numbers={k: (round(v, 6) if isinstance(v, float) else v) for k, v in a.items()}, live=now_px, history=hist[-40:],
        sections=[dict(title='갖고 있다면: ' + own_say, lines=[own_line] + plan),
                  dict(title='왜 이렇게 봤나', lines=[e['text'] for e in evid]),
                  dict(title='얼마나 믿을 수 있나', lines=[
                      f'{src}에서 이 상태의 종목이 60거래일 안에 20% 넘게 빠진 비율은 {prob(s["drop20"])}, 전체는 {prob(base["drop20"])}였습니다.',
                      f'60거래일 뒤 오른 비율은 {prob(s["win60"])}, 전체는 {prob(base["win60"])}입니다. {"국내에서는 급락을 피하는 효과도, 오를 종목을 맞히는 능력도 확인되지 않았습니다" if kr else "오를 종목을 맞히는 능력은 작지만 있었습니다" if STATS["passed"]["gain"] else "오를 종목을 맞히는 능력은 확인되지 않았습니다"}.'])])
    if not kr:
        out['detail']['vol60'] = round(R.vol60(b['close']), 6)
        if not asof:
            place(out)
        g = trend(b, a, asof, m)
        if g:
            out['detail']['trend'] = g
            out['detail']['sections'].insert(1, dict(title=f'추세의 자리: {g["name"]}', lines=[g['say'][0], f'갖고 있다면: {g["say"][1]}'] + [f'종가가 {m(v)} {"위면" if w == "up" else "아래면"} {t}' for w, v, t in g['plan']]))
    if now_px and now_px['state'] != st:
        out['detail']['sections'].insert(0, dict(title='장중', lines=[f'지금 {josa(m(now_px["price"]), "으로", "로")} 장을 마치면 판정이 \'{now_px["label"]}\'로 바뀝니다.']))
    if kr:
        out['detail']['sections'].pop(0)
    if with_bars:
        out['_bars'] = b
    return out


def text(o):
    if 'verdict' not in o:
        return f'{o["subject"]["ticker"]}: {o["reason"]}'
    s = o['subject']
    t = [f'{s["name"]} ({s["ticker"]}) · {o["verdict"]["label"]}', o['verdict']['line']]
    for x in o['detail']['sections']:
        t += ['', x['title']] + ['· ' + v for v in x['lines']]
    if o.get('reason'):
        t += ['', o['reason']]
    return '\n'.join(t + ['', f'{day_ko(o["inputs"][0]["as_of"])} 종가 기준'])


SHOW = 340
ETF = re.compile(r'\b(ETF|ETN|Fund|SPDR|iShares|ProShares|Direxion|Vanguard|Invesco|Index|Shares|Strategy)\b', re.I)


WEEKS, MONTHS = 260, 120


def group(b, key):
    """날마다의 봉을 주나 달로 묶는다. 날짜는 그 기간의 마지막 거래일."""
    g = {}
    for d, o, h, l, c, v in zip(*(b[k] for k in ('date', 'open', 'high', 'low', 'close', 'volume'))):
        q = g.setdefault(key(d), [d, o, h, l, c, 0])
        q[0], q[2], q[3], q[4], q[5] = d, max(q[2], h), min(q[3], l), c, q[5] + v
    return g


def longer(b, old, n, key, r):
    """주봉·월봉. 서버에는 긴 시세가 있어 그대로 묶고, 320일만 있는 곳에서는 앞서 만든 봉에 새 봉을 잇는다."""
    g = group(b, key)
    first = key(b['date'][0])
    prev = {key(t): [t, *x] for t, *x in zip(*(old[k] for k in 'tohlcv'))} if old else {}
    k = next((g[q][4] / prev[q][4] for q in sorted(g) if q > first and q in prev and prev[q][4]), None)
    if k:                                        # 배당과 분할로 지난 값이 통째로 바뀌었을 수 있어 겹치는 봉에 맞춘다
        g.pop(first, None)
        g = {**{q: [x[0], *(y * k for y in x[1:5]), x[5]] for q, x in prev.items() if q <= first}, **g}
    y = [g[q] for q in sorted(g)]
    x = y[-n:]
    z = carry.seed(*([q[i] for q in y] for i in (2, 3, 4)), n, old, x[0][0])
    return dict(**({'z': z} if z else {}), t=[q[0] for q in x], **{c: [r(q[i]) for q in x] for i, c in enumerate('ohlc', 1)}, v=[int(q[5]) for q in x])


def week(d):
    return dt.date.fromisoformat(d).isocalendar()[:2]


def compact(o):
    """화면 한 종목 파일: 판정 + 최근 봉. 200일선은 화면에서 못 만드는 앞부분이 있어 함께 싣는다."""
    b = o.pop('_bars')
    r = lambda x: None if x is None else float(f'{x:.5g}') if x < 10 else round(x, 2)
    st, s200, s120 = R.states(b['close']), R.sma(b['close'], 200), R.sma(b['close'], 120)
    try:
        with open(os.path.join(HERE, 'data', 't', o['subject']['ticker'] + '.json'), encoding='utf-8') as f:
            was = json.load(f)['chart']
    except (OSError, ValueError, KeyError):
        was = {}
    z = carry.seed(b['high'], b['low'], b['close'], SHOW, was, b['date'][-SHOW:][0])
    o['chart'] = dict(**({'z': z} if z else {}), t=b['date'][-SHOW:], **{k: [r(v) for v in b[n][-SHOW:]] for k, n in zip('ohlc', ('open', 'high', 'low', 'close'))},
                      v=[int(v) for v in b['volume'][-SHOW:]], m=[r(v) for v in s200[-SHOW:]], q=[r(v) for v in s120[-SHOW:]],
                      w=longer(b, was.get('w'), WEEKS, week, r), mo=longer(b, was.get('mo'), MONTHS, lambda d: d[:7], r),
                      s=''.join({None: '-', R.BUY: 'B', R.WAIT: 'W', R.EDGE: 'E', R.AVOID: 'A'}[x] for x in st[-SHOW:]))
    return o


def build(out, tickers):
    os.makedirs(os.path.join(out, 't'), exist_ok=True)
    D.POOL_ONLY, D.KEEP, t0 = True, {}, time.time()
    done, bad = {}, {}
    for t in tickers:
        try:
            o = signal(t, with_bars=True)
        except Exception as e:                    # 한 종목 때문에 전체를 멈추지 않되, 숨기지도 않는다
            bad[t] = f'{type(e).__name__}: {e}'
            continue
        if 'verdict' not in o:
            bad[t] = o['reason']
            continue
        done[o['subject']['ticker']] = compact(o)
    if not done:
        raise SystemExit('만든 종목이 없습니다: ' + str(list(bad.items())[:3]))
    asof, co, mem = max(o['inputs'][0]['as_of'] for o in done.values()), companies(), members()
    rank(done, co, asof)
    rank_trend(done, co)
    cuts = cuts_of(done, set(mem['sp500']))
    for t in done:
        if cuts and t in co and 'scores' in done[t]:
            risk(done[t], cuts)
    tag = lambda t: ('' if t in co else 'e') + ''.join(k for k, g in (('n', 'ndx100'), ('s', 'sp500'), ('t', 'top50')) if t in mem[g])
    idx = []
    for t, o in done.items():
        a, s = o['detail']['numbers'], o.get('scores')
        idx.append([t, o['subject']['name'], D.names().get(t, ('', ''))[1], a['state'], round(a['close'], 2), round(a['chg'] * 100, 2),
                    round(a['need'], 2) if 'need' in a else None, a.get('earliest'), round(a['sell'], 2), a['since_days'], o['inputs'][0]['as_of'],
                    *([s[k]['value'] for k in ('buy', 'sell')] if s else (None, None)), tag(t), spark(o['chart']['c'], a['sell']), *((lambda g: (g['stage'], g['score'], g['days'], round(g['p'], 3) if 'p' in g else None, bool(g.get('back')), round(g['cut'], 2), round(g['peak'], 2), g['more']) if g else (None,) * 8)(o['detail'].get('trend'))), o['detail'].get('risk', {}).get('rate'), round(o['detail']['vol60'], 4) if 'vol60' in o['detail'] else None])
        with open(os.path.join(out, 't', t + '.json'), 'w', encoding='utf-8') as f:
            json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(out, 'members.json'), 'w', encoding='utf-8') as f:
        json.dump(mem, f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(version=R.VERSION, score_version=P.VERSION, asof=asof, made=dt.datetime.now(KST).isoformat(timespec='minutes'), members=mem['source'], stats=STATS, proof=RISK['proof'], risk=dict(cuts=cuts, rates=RISK['rates'], base=RISK['base'], low_year=RISK['low_year'], high_year=RISK['high_year'], what=RISK['what'], start=RISK['start'], end=RISK['end'], text='급락 위험은 사는 점수나 신호등 색이 아니라 이 비율로 말한다'),
                       cols=['t', 'name', 'en', 'state', 'close', 'chg', 'need', 'early', 'sell', 'days', 'asof', 'buy', 'hold', 'tag', 'spark', 'stage', 'trend', 'tdays', 'p', 'back', 'cut', 'peak', 'more', 'risk', 'vol'], market=market(), rows=idx, failed=bad), f, ensure_ascii=False, separators=(',', ':'))
    try:
        intraday.build(out, D.next_sessions(asof, 1))
    except Exception as e:                        # 장중 재료가 없으면 화면은 종가 그대로 보인다
        print(f'장중 재료 실패: {e!r}', file=sys.stderr)
    keep_log(asof, idx)
    print(f'판정 {time.time() - t0:.0f}초', file=sys.stderr)
    challengers(out, asof)
    print(f'{len(idx)}종목 저장, {len(bad)}종목 제외, 기준일 {asof}', file=sys.stderr)


def spark(c, sell):
    """목록의 작은 선 그림: [파는 선, 최근 석 달 종가 22점]을 0~99로."""
    c = c[-65:]
    x = [sell] + [c[round(i * (len(c) - 1) / 21)] for i in range(22)]
    lo, hi = min(x), max(x)
    return [round((v - lo) / (hi - lo or 1) * 99) for v in x]


def rank(done, co, asof):
    """같은 날 시세가 있는 회사끼리 순위를 매긴다. ETF는 여러 회사를 묶어 덜 흔들리므로 ETF끼리 따로 센다."""
    for group in (True, False):
        for k in ('buy', 'sell'):
            v = sorted((o for t, o in done.items() if 'scores' in o and (t in co) == group and o['inputs'][0]['as_of'] == asof), key=lambda o: (-o['scores'][k]['value'], o['subject']['ticker']))
            for i, o in enumerate(v):
                o['scores'][k].update(rank=i + 1, of=len(v))


def rank_trend(done, co):
    """추세 점수: 회사는 회사끼리, ETF는 ETF끼리 힘과 곧음의 순위로 매긴다."""
    for group in (True, False):
        g = [o['detail']['trend'] for t, o in done.items() if o['detail'].get('trend') and (t in co) == group]
        for k, name in (('mom', 'pm'), ('fit', 'pf')):
            for i, r in enumerate(sorted(g, key=lambda r: r[k] * (r['slope'] if k == 'fit' else 1))):
                r[name] = round(i / max(len(g) - 1, 1), 4)
        for r in g:
            r['score'] = G.score(r, r['pm'], r['pf'])


def risk(o, cuts):
    """급락 비율 하나: 오늘 S&P 500 안에서 60일 출렁임이 몇째 열 단계인가로 말한다. 불빛이나 점수로는 이만큼 갈리지 않았다(risk.json compare)."""
    k = 1 + sum(o['detail']['vol60'] > c for c in cuts)
    rate, base, was = RISK['rates'][k - 1], RISK['base'], f'S&P 500 확인 {RISK["start"][:7]}~{RISK["end"][:7]}'
    text = f'변동성이 이 종목과 비슷한 회사는 석 달 안에 100번 중 {rate * 100:.0f}번 20% 넘게 빠졌습니다. S&P 500 전체는 {base * 100:.0f}번입니다.'
    o['detail']['risk'] = dict(rate=rate, base=base, step=k, steps=10, low_year=RISK['low_year'][k - 1], high_year=RISK['high_year'][k - 1], text=text, source=was)
    o['counter'] = [c for c in o['counter'] if '20% 넘게' not in c['text']] + [dict(text=text, value=round(rate * 100, 1), unit='%', source=was, as_of=RISK['end'])]


def cuts_of(done, names):
    v = sorted(o['detail']['vol60'] for t, o in done.items() if t in names and 'scores' in o)
    return [v[len(v) * i // 10] for i in range(1, 10)] if len(v) >= 400 else []


def place(o):
    """한 종목만 물었을 때의 순위: 매일 만들어 둔 목록에 같은 날 것이 있으면 붙인다."""
    try:
        with open(os.path.join(HERE, 'data', 't', o['subject']['ticker'] + '.json'), encoding='utf-8') as f:
            x = json.load(f)
    except (OSError, ValueError):
        return
    if x.get('data_as_of') == o['data_as_of']:
        for k, v in x.get('scores', {}).items():
            o['scores'][k].update(rank=v['rank'], of=v['of'])
        if x['detail'].get('risk'):
            with open(os.path.join(HERE, 'data', 'index.json'), encoding='utf-8') as f:
                risk(o, json.load(f)['risk']['cuts'])


def proof():
    q = RISK['proof']
    g, s, f = q['buy'], q['sell'], lambda x: f'{x * 100:.0f}%'
    return dict(passed=q['passed'], text=f'{q["start"][:7]}~{q["end"][:7]} 그날의 S&P 500 회사 중 점수표를 만들 때 쓰지 않은 절반에서, 60거래일 안에 20% 넘게 빠진 비율은 사는 점수 90점 이상 {f(g[0]["drop"])}, '
                f'70점대 {f(g[2]["drop"])}, 전체 {f(q["base_drop"])}였습니다. 파는 점수는 90점 이상 {f(s[0]["drop"])}, 70점대 {f(s[2]["drop"])}입니다. 점수가 높다고 더 오르지는 않았습니다. 살아남은 종목만의 기록입니다.')


def listing(asof=None):
    """점수순 전체 목록. 기준일이 없으면 매일 만들어 둔 파일에서 바로 답한다."""
    with open(os.path.join(HERE, 'data', 'index.json'), encoding='utf-8') as f:
        ix = json.load(f)
    if asof:
        D.POOL_ONLY, done = True, {}
        for r in ix['rows']:
            o = signal(r[0], asof)
            done[o['subject']['ticker']] = o
        ok = {t: o for t, o in done.items() if 'scores' in o}
        if ok:
            rank(ok, companies(), max(o['inputs'][0]['as_of'] for o in ok.values()))
        bad = {t: o.get('reason') or '점수를 매기지 않는 종목입니다.' for t, o in done.items() if t not in ok}
    else:
        ok, bad = {}, dict(ix['failed'])
        for r in ix['rows']:
            with open(os.path.join(HERE, 'data', 't', r[0] + '.json'), encoding='utf-8') as f:
                o = json.load(f)
            if 'scores' in o:
                ok[r[0]] = o
            else:
                bad[r[0]] = o.get('reason') or '점수를 매기지 않는 종목입니다.'
    if not ok:
        raise SystemExit('그날의 목록을 만들 수 없습니다. 판정에는 그 전 1년치 일봉이 필요합니다(서버 밖에서는 최근 320일만 있습니다).')
    top = max(ok.values(), key=lambda o: o['data_as_of'])
    rows = [dict(ticker=t, name=o['subject']['name'], status='ok', entry=o['verdict']['entry'], holder=o['verdict']['holder'], label=o['verdict']['label'], line=o['verdict']['line'],
                 price=round(o['detail']['numbers']['close'], 2), scores=o['scores'], risk=o['detail'].get('risk')) for t, o in sorted(ok.items(), key=lambda x: -x[1]['scores']['buy']['value'])]
    return dict(schema='pb.list/1', engine='technical', engine_version=R.VERSION, score_version=P.VERSION, computed_at=dt.datetime.now(KST).isoformat(timespec='seconds'),
                data_as_of=top['data_as_of'], valid_until=top['valid_until'], proof=proof(), rows=rows + [dict(ticker=t, status='error', reason=v) for t, v in bad.items()])


def companies():
    """ETF를 뺀 회사 티커. 업종이 있으면 회사이고, 업종이 비어 있으면 이름으로 가린다."""
    with open(os.path.join(D.HUB, 'chart', 'db', 'universe.json'), encoding='utf-8') as f:
        rows = json.load(f)['list']
    out = {r['t'] for r in rows if r.get('sector')} | sp500()[0]
    for r in rows:
        if not r.get('sector'):
            try:
                with open(os.path.join(D.HUB, 'chart', 'data', 't', r['t'] + '.json'), encoding='utf-8') as f:
                    name = json.load(f).get('name') or ''
            except (OSError, ValueError):
                continue
            if name and name != r['t'] and not ETF.search(name):
                out.add(r['t'])
    return out


def keep_log(asof, idx):
    """날마다 낸 판정을 한 줄씩 남긴다. 지난 자료로는 더 시험할 수 없으니, 앞으로의 성적은 이 기록으로만 잰다."""
    p = os.path.join(HERE, 'log', asof[:4] + '.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    old = [x for x in open(p, encoding='utf-8') if json.loads(x)['d'] != asof] if os.path.exists(p) else []
    row = dict(d=asof, v=R.VERSION, score=dict(v=P.VERSION, buy={r[0]: r[11] for r in idx if r[11] is not None and r[10] == asof}), **{s: [r[0] for r in idx if r[3] == s and r[10] == asof] for s in (R.BUY, R.WAIT, R.EDGE, R.AVOID)})
    with open(p, 'w', encoding='utf-8') as f:
        f.writelines(sorted(old + [json.dumps(row, separators=(',', ':')) + '\n'], key=lambda x: json.loads(x)['d']))


def challengers(out, asof):
    """떨어진 도전자도 날마다 점수를 남겨 앞날의 기록으로 다시 겨룬다(evo/live.py). numpy가 필요해 따로 돌리고, 실패해도 본 판정은 그대로 나간다."""
    kept = tempfile.NamedTemporaryFile(suffix='.pickle')
    pickle.dump(D.KEEP, kept, protocol=5)
    kept.flush()
    D.KEEP = None
    end = START + 27 * 60                                    # 서버 작업 한도 30분 안에서 끝나야 판정까지 올라간다
    for name, cmd, log in (('열 규칙', ['trend', 'live.py'], 'team'), ('도전자', ['evo', 'live.py'], 'challenger')):   # 화면에 나오는 것 먼저
        try:
            with open(os.path.join(HERE, 'log', f'{log}-{asof[:4]}.jsonl'), encoding='utf-8') as f:
                if any(json.loads(x)['d'] == asof for x in f):   # 하루 두 번 도니 그날 것이 있으면 다시 돌지 않는다
                    continue
        except (OSError, ValueError, KeyError):
            pass
        t0 = time.time()
        left = min(600, end - t0)                             # 서버가 느린 아침에는 numba 컴파일만 4분을 넘긴다
        if left < 60:
            print(f'{name} 건너뜀: 남은 시간 {left:.0f}초', file=sys.stderr)
            continue
        try:
            r = subprocess.run([sys.executable, os.path.join(HERE, *cmd), *(['--out', out] if cmd[0] == 'trend' else [])], capture_output=True, text=True, timeout=left, env={**os.environ, 'TA_BARS': kept.name})
            if r.returncode:
                print(f'{name} 기록 실패: ' + r.stderr.strip()[-300:], file=sys.stderr)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f'{name} 기록 실패: {e!r}', file=sys.stderr)
        print(f'{name} {time.time() - t0:.0f}초', file=sys.stderr)


def universe():
    with open(os.path.join(D.HUB, 'chart', 'db', 'universe.json'), encoding='utf-8') as f:
        L = [r['t'] for r in json.load(f)['list']]
    return L + sorted(sp500()[0] - set(L))       # 명부보다 먼저 지수에 새로 든 회사


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='cmd', required=True)
    q = s.add_parser('signal'); q.add_argument('--ticker', required=True); q.add_argument('--asof')
    q = s.add_parser('ask'); q.add_argument('ticker'); q.add_argument('--asof')
    q = s.add_parser('list'); q.add_argument('--asof')
    q = s.add_parser('build'); q.add_argument('--out', default=os.path.join(HERE, 'data')); q.add_argument('--tickers')
    x = p.parse_args()
    if x.cmd == 'signal':
        try:
            o = signal(x.ticker, x.asof)
        except Exception as e:
            print(repr(e), file=sys.stderr)
            o = dict(schema='pb.signal/1', engine='technical', engine_version=R.VERSION, status='error', reason='계산하다 오류가 났습니다.',
                     subject=dict(type='stock', ticker=D.norm(x.ticker) if D.valid(D.norm(x.ticker)) else 'UNKNOWN', name=x.ticker), computed_at=dt.datetime.now(KST).isoformat(timespec='seconds'))
        print(json.dumps(o, ensure_ascii=False))
    elif x.cmd == 'ask':
        print(text(signal(x.ticker, x.asof)))
    elif x.cmd == 'list':
        print(json.dumps(listing(x.asof), ensure_ascii=False))
    else:
        build(x.out, x.tickers.split(',') if x.tickers else universe())
