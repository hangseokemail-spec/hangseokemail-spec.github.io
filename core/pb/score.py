#!/usr/bin/env python3
"""낸 답을 나중에 채점한다. 채점 규칙은 첫 답이 나가기 전에 여기 적어 두고, 고치면 RULES 이름을 올린다.

    python3 core/pb/score.py --state 폴더 [--json]

규칙 pb.score/2
- 답은 텔레그램으로 나가기 전에 장부(answers.jsonl)에 먼저 적힌다. 장부는 고치지 않고 덧붙이기만 한다.
- 시작 값: 답을 낸 뒤 처음 열리는 정규장의 시가. 끝 값: 그날부터 세어 20번째, 60번째 거래일의 종가. 배당과 분할을 반영하고 수수료와 세금은 빼지 않는다.
- 가장 중요한 숫자는 "답대로 했을 때와 묻자마자 샀을 때(가진 사람은 그대로 가져갔을 때)의 차이"다. 기다리다 놓친 상승과 피한 하락이 여기에 함께 들어간다.
  사세요·들고 가세요 = 끝 값까지 보유, 줄이세요 = 절반 보유, 사지 마세요·파세요·답을 미룸 = 현금(수익 0),
  기다리세요 = 그 뒤 같은 종목에 사라는 답이 나가면 그다음 시가에 사서 같은 끝 값까지, 끝내 안 나오면 현금.
- 맞은 비율: 사세요·들고 가세요는 시장보다 나았을 때, 사지 마세요·줄이세요·파세요는 시장보다 못했을 때. 옆에 "늘 같은 쪽이라고 했다면"의 비율을 함께 적는다.
  시장은 미국 SPY, 국내 KODEX 200, 국내에 상장된 미국 지수 상품은 TIGER 미국S&P500. 시장 자체와, 주식시장과 따로 움직이는 상품(국채, 금, 인버스)은 0과 비교한다.
- 기다리세요와 답을 미룸은 맞고 틀림을 매기지 않지만, 위의 차이와 전체 물음 수에는 들어간다. 확실할 때만 답해 비율을 높여 보이는 일을 막는다.
- 같은 종목에 같은 답을 기간 안에 또 냈으면 처음 것만 센다. 규칙(rule), AI의 의견(council), 세 앱은 모두 같은 물음에서 잰다.
- 같은 주에 시작한 답들은 거의 같은 장세를 탄다. 서로 다른 주가 12번보다 적으면 적중률을 결론으로 쓰지 않는다. 12번도 넉넉한 수가 아니라 보기 시작하는 선이다.
- 시세가 끊긴 종목(상장폐지, 거래정지)은 조용히 빼지 않고 따로 적는다.
- 규칙의 판(policy)이 다르면 섞지 않고 따로 채점한다.
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = 'pb.score/2'
HORIZONS = (20, 60)
MIN_WEEKS = 12
CUT_DAYS = 10     # 시장 시세보다 이만큼 먼저 끝났으면 시세가 끊긴 것으로 본다
HELD = {'buy': 1.0, 'hold': 1.0, 'trim': 0.5, 'avoid': 0.0, 'sell': 0.0, 'unknown': 0.0}
UP, DOWN = {'buy', 'hold'}, {'avoid', 'trim', 'sell'}
NAMES = {'rule': '드린 답', 'council': 'AI 의견대로 했다면', 'macro': '매크로 앱', 'technical': '기술적 앱', 'fundamental': '펀더멘털 앱'}
PICKS = {'buy': '사세요', 'wait': '기다리세요', 'avoid': '사지 마세요', 'hold': '들고 가세요', 'trim': '줄이세요', 'sell': '파세요', 'unknown': '답을 미룸'}


def is_kr(ticker):
    return ticker.endswith(('.KS', '.KQ')) or ticker in ('^KS11', '^KQ11')


def market_of(ticker):
    return '069500.KS' if is_kr(ticker) else 'SPY'


def benchmark(subject):
    """견줄 시장. None이면 0과 비교한다."""
    t = subject['ticker']
    b = market_of(t)
    if is_kr(t) and subject['type'] == 'etf' and re.search(r'미국|나스닥|S&P', subject['name']):
        b = '360750.KS'
    return None if subject['type'] == 'market' or t == b or subject.get('stock_market') is False else b


def opens_at(ticker, date):
    d = dt.date.fromisoformat(date)
    if is_kr(ticker):
        return dt.datetime(d.year, d.month, d.day, 9, 0, tzinfo=ZoneInfo('Asia/Seoul'))
    return dt.datetime(d.year, d.month, d.day, 9, 30, tzinfo=ZoneInfo('America/New_York'))


def span(ticker, rows, at, days):
    """답을 낸 뒤 첫 시가부터 days번째 거래일 종가까지 → (시작일, 끝일). 아직 안 찼으면 None"""
    i = next((i for i, r in enumerate(rows) if opens_at(ticker, r['date']) > at), None)
    if i is None or i + days > len(rows):
        return None
    return rows[i]['date'], rows[i + days - 1]['date']


def gain(rows, start, end):
    by = {r['date']: r for r in rows}
    a, b = by.get(start), by.get(end)
    if not a or not b or not all((a['open'], a['close'], a['adjclose'], b['adjclose'])):
        return None
    return b['adjclose'] / (a['open'] * a['adjclose'] / a['close']) - 1


def claims(row):
    """장부 한 줄 → [(누가, 살까/팔까, 답)]"""
    out = []
    if 'kind' in row:
        out.append(('rule', row['kind'], row['decision']['answer']))
        if row['council'].get('opinion'):
            out.append(('council', row['kind'], row['council']['opinion']))
    for kind in [row['kind']] if 'kind' in row else row['kinds']:
        out += [(n, kind, s['verdict'][kind]) for n, s in row['signals'].items() if s and s.get('verdict')]
    return out


def grade(rows, prices, horizons=HORIZONS):
    """→ (채점한 줄, 시세가 끊긴 물음). prices(종목) → 일봉 목록(날짜순)"""
    out, cut, last, cache = [], [], {}, {}

    def bars(t):
        if t not in cache:
            cache[t] = prices(t) or []
        return cache[t]
    rows = sorted(rows, key=lambda r: dt.datetime.fromisoformat(r['at']))
    buys = {}      # (종목, 누가) → 사라고 한 시각들
    for r in rows:
        for who, kind, pick in claims(r):
            if pick == 'buy':
                buys.setdefault((r['subject']['ticker'], who), []).append(dt.datetime.fromisoformat(r['at']))
    for row in rows:
        s, at = row['subject'], dt.datetime.fromisoformat(row['at'])
        t, b, mkt = s['ticker'], benchmark(s), market_of(s['ticker'])
        for h in horizons:
            sp = span(t, bars(t), at, h)
            if not sp:
                full = span(mkt, bars(mkt), at, h)      # 시장은 기간이 찼는데 종목만 못 채웠으면 끊긴 것
                end = bars(t)[-1]['date'] if bars(t) else '0001-01-01'
                if full and (dt.date.fromisoformat(full[1]) - dt.date.fromisoformat(end)).days > CUT_DAYS:
                    cut.append({'id': row['id'], 'ticker': t, 'days': h, 'last': end, 'pick': row['decision']['answer'] if 'decision' in row else None})
                continue
            g, base = gain(bars(t), *sp), gain(bars(b), *sp) if b else 0.0
            if g is None or base is None:
                cut.append({'id': row['id'], 'ticker': t, 'days': h, 'last': None, 'pick': row['decision']['answer'] if 'decision' in row else None})
                continue
            for who, kind, pick in claims(row):
                # 매크로 앱의 판정은 종목이 아니라 시장에 대한 말이므로 시장 수익으로 잰다
                on_market = who == 'macro' and b
                tick = b if on_market else t
                policy = row['decision'].get('policy') if 'decision' in row else None
                key = (who, kind, tick, pick, h, policy)
                if last.get(key, '') >= sp[0]:
                    continue
                last[key] = sp[1]
                val, ref = (base, 0.0) if on_market else (g, base)
                if pick == 'wait':
                    did = 0.0
                    for w in buys.get((t, who), []) if not on_market else []:
                        later = span(t, bars(t), w, 1) if w > at else None
                        if later and later[0] <= sp[1]:
                            did = gain(bars(t), later[0], sp[1]) or 0.0
                            break
                else:
                    did = HELD[pick] * val
                hit = val > ref if pick in UP else val < ref if pick in DOWN else None
                out.append({'rules': RULES, 'policy': policy, 'id': row['id'], 'who': who, 'version': (row['signals'].get(who) or {}).get('engine_version'),
                            'kind': kind, 'ticker': tick, 'pick': pick, 'days': h, 'start': sp[0], 'end': sp[1], 'gain': round(val, 4),
                            'excess': round(val - ref, 4), 'did': round(did, 4), 'saved': round(did - val, 4), 'up': val > ref, 'hit': hit})
    return out, cut


def weeks(gs):
    return len({dt.date.fromisoformat(g['start']).isocalendar()[:2] for g in gs})


def report(graded, cut=()):
    if not graded and not cut:
        return '아직 채점할 때가 된 답이 없습니다. 답을 드린 뒤 20거래일이 지나야 첫 채점이 나옵니다.'
    out = []
    for policy, days, kind in sorted({(g['policy'] or '', g['days'], g['kind']) for g in graded}):
        gs = [g for g in graded if ((g['policy'] or ''), g['days'], g['kind']) == (policy, days, kind)]
        out += ['', f'{"새로 산다면" if kind == "entry" else "갖고 있다면"} · {days}거래일 뒤' + (f' · {policy}' if policy else ' · 한 앱만 물은 답')]
        for who in [w for w in NAMES if any(g['who'] == w for g in gs)]:
            mine = [g for g in gs if g['who'] == who]
            acted, k = [g for g in mine if g['hit'] is not None], weeks(mine)
            plain = '바로 샀을 때' if kind == 'entry' else '그대로 보유했을 때'
            line = f'  {NAMES[who]}: {len(mine)}번(서로 다른 주 {k}번), 답대로 {statistics.mean(g["did"] for g in mine):+.1%}, {plain} {statistics.mean(g["gain"] for g in mine):+.1%}'
            if k < MIN_WEEKS:
                line += ' (아직 표본이 적어 결론을 내기 이릅니다)'
            elif acted:
                always = statistics.mean(g['up'] for g in mine)
                line += f', 맞은 비율 {statistics.mean(g["hit"] for g in acted):.0%}(늘 오른다고 했다면 {always:.0%})'
            out.append(line)
            for pick in [p for p in PICKS if any(g['pick'] == p for g in mine)]:
                ps = [g['gain'] for g in mine if g['pick'] == pick]
                out.append(f'    {PICKS[pick]} {len(ps)}번: 그 뒤 중간값 {statistics.median(ps):+.1%}, 가장 나빴던 때 {min(ps):+.1%}')
        rule = {g['id']: g for g in gs if g['who'] == 'rule'}
        diff = [g['did'] - rule[g['id']]['did'] for g in gs if g['who'] == 'council' and g['id'] in rule and g['pick'] != rule[g['id']]['pick']]
        if diff:
            out.append(f'  AI 의견이 달랐던 {len(diff)}번: 의견대로 했다면 {statistics.mean(diff) * 100:+.1f}%p')
    if cut:
        out += ['', f'시세가 끊겨 채점하지 못한 질문 {len({c["id"] for c in cut})}개: ' + ', '.join(sorted({c['ticker'] for c in cut}))]
    return '\n'.join(out).strip()


def pool_prices(since):
    """공동 시세 풀(core/data/prices.py). 묵은 시세여도 지난 날짜의 값은 그대로 쓸 수 있다."""
    sys.path.insert(0, os.path.join(HERE, '..', 'data'))
    import prices
    return lambda t: prices.get_daily([t], since=since, app='pb').get(t)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--state', default=os.environ.get('PB_STATE', os.path.expanduser('~/.pb')))
    ap.add_argument('--json', action='store_true')
    o = ap.parse_args()
    try:
        with open(os.path.join(o.state, 'answers.jsonl'), encoding='utf-8') as f:
            rows = [json.loads(x) for x in f]
    except FileNotFoundError:
        rows = []
    since = min((r['at'][:10] for r in rows), default=None)
    graded, cut = grade(rows, pool_prices((dt.date.fromisoformat(since) - dt.timedelta(days=10)).isoformat())) if rows else ([], [])
    print(json.dumps({'graded': graded, 'cut': cut}, ensure_ascii=False, indent=1) if o.json else report(graded, cut))


if __name__ == '__main__':
    main()
