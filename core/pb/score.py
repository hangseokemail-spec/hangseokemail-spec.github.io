#!/usr/bin/env python3
"""낸 답을 나중에 채점한다. 채점 규칙은 첫 답이 나가기 전에 여기 적어 두고, 고치면 RULES 이름을 올린다.

    python3 core/pb/score.py --state 폴더 [--json]

규칙 pb.score/1
- 답은 텔레그램으로 나가기 전에 장부(answers.jsonl)에 먼저 적힌다. 장부는 고치지 않고 덧붙이기만 한다.
- 시작 값: 답을 낸 뒤 처음 열리는 정규장의 시가. 끝 값: 그날부터 세어 20번째, 60번째 거래일의 종가. 배당과 분할을 반영한다.
- 비교: 같은 날 산 시장(미국 SPY, 국내 KODEX 200). 시장 자체나 이 두 상품을 물은 답은 0과 비교한다.
- 맞음: 사세요·들고 가세요는 시장보다 나았을 때, 사지 마세요·줄이세요·파세요는 시장보다 못했을 때.
- 기다리세요는 맞고 틀림을 매기지 않는다. 그때 바로 샀다면 얼마였는지만 적어 "사세요"와 견준다.
- 같은 종목에 같은 답을 기간 안에 또 냈으면 처음 것만 센다. 겹친 기간을 여러 번 세면 표본이 부풀기 때문이다.
- 규칙만 따랐을 때(rule), 실제로 나간 답(sent), 세 앱 각각을 같은 자로 잰다. 협의체가 규칙보다 나은지, 어느 앱이 도움이 되는지 보려는 것이다.
- 표본이 30개보다 적으면 적중률을 결론으로 쓰지 않는다.
"""
import argparse
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = 'pb.score/1'
HORIZONS = (20, 60)
MIN_N = 30
UP, DOWN = {'buy', 'hold'}, {'avoid', 'trim', 'sell'}
NAMES = {'sent': '실제로 드린 답', 'rule': '규칙만 따랐을 때', 'macro': '매크로 앱', 'technical': '기술적 앱', 'fundamental': '펀더멘털 앱'}
PICKS = {'buy': '사세요', 'wait': '기다리세요', 'avoid': '사지 마세요', 'hold': '들고 가세요', 'trim': '줄이세요', 'sell': '파세요'}


def is_kr(ticker):
    return ticker.endswith(('.KS', '.KQ')) or ticker in ('^KS11', '^KQ11')


def benchmark(subject):
    b = '069500.KS' if is_kr(subject['ticker']) else 'SPY'
    return None if subject['type'] == 'market' or subject['ticker'] == b else b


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
    """장부 한 줄 → [(누가, 답)]"""
    out = []
    if 'pick' in row:
        out += [('sent', row['pick']), ('rule', row['decision']['answer'])]
    for kind in [row['kind']] if 'kind' in row else row['kinds']:
        out += [(n, s['verdict'][kind]) for n, s in row['signals'].items() if s and s.get('verdict')]
    return [(w, p) for w, p in out if p in PICKS]


def grade(rows, prices, horizons=HORIZONS):
    """→ 채점한 줄 목록. prices(종목) → 일봉 목록(날짜순)"""
    out, last, cache = [], {}, {}

    def bars(t):
        if t not in cache:
            cache[t] = prices(t) or []
        return cache[t]
    for row in sorted(rows, key=lambda r: dt.datetime.fromisoformat(r['at'])):
        s, at = row['subject'], dt.datetime.fromisoformat(row['at'])
        for h in horizons:
            sp = span(s['ticker'], bars(s['ticker']), at, h)
            if not sp:
                continue
            g, b = gain(bars(s['ticker']), *sp), benchmark(s)
            base = gain(bars(b), *sp) if b else 0.0
            if g is None or base is None:
                continue
            for who, pick in claims(row):
                # 매크로 앱의 판정은 종목이 아니라 시장에 대한 말이므로 시장 수익으로 잰다
                on_market = who == 'macro' and b
                key = (who, b if on_market else s['ticker'], pick, h)
                if last.get(key, '') >= sp[0]:
                    continue
                last[key] = sp[1]
                val, ref = (base, 0.0) if on_market else (g, base)
                hit = None if pick == 'wait' else val > ref if pick in UP else val < ref
                out.append({'rules': RULES, 'id': row['id'], 'who': who, 'ticker': key[1], 'pick': pick, 'days': h,
                            'start': sp[0], 'end': sp[1], 'gain': round(val, 4), 'excess': round(val - ref, 4), 'hit': hit})
    return out


def table(graded):
    """→ {기간: {누가: {답: {n, gain, excess, hit}}}}"""
    out = {}
    for g in graded:
        out.setdefault(g['days'], {}).setdefault(g['who'], {}).setdefault(g['pick'], []).append(g)
    for per in out.values():
        for who in per.values():
            for pick, gs in who.items():
                hits = [g['hit'] for g in gs if g['hit'] is not None]
                who[pick] = {'n': len(gs), 'gain': sum(g['gain'] for g in gs) / len(gs), 'excess': sum(g['excess'] for g in gs) / len(gs),
                             'hit': sum(hits) / len(hits) if hits else None}
    return out


def report(graded):
    if not graded:
        return '아직 채점할 때가 된 답이 없습니다. 답을 드린 뒤 20거래일이 지나야 첫 채점이 나옵니다.'
    out = []
    for days, per in sorted(table(graded).items()):
        out.append(f'{days}거래일 뒤')
        for who in [w for w in NAMES if w in per]:
            out.append(f'  {NAMES[who]}')
            for pick in [p for p in PICKS if p in per[who]]:
                t = per[who][pick]
                line = f'    {PICKS[pick]} {t["n"]}번, 평균 {t["gain"]:+.1%}, 비교 대상보다 {t["excess"] * 100:+.1f}%p'
                if t['hit'] is not None and t['n'] >= MIN_N:
                    line += f', 맞은 비율 {t["hit"]:.0%}'
                elif t['n'] < MIN_N:
                    line += ' (아직 적어 결론 내기 이릅니다)'
                out.append(line)
    return '\n'.join(out)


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
    graded = grade(rows, pool_prices((dt.date.fromisoformat(since) - dt.timedelta(days=10)).isoformat())) if rows else []
    print(json.dumps(graded, ensure_ascii=False, indent=1) if o.json else report(graded))


if __name__ == '__main__':
    main()
