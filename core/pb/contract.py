"""세 앱(매크로·기술적·펀더멘털)이 통합 PB에 내놓는 결과의 공통 형식 pb.signal/1 과 검사기.

표준 라이브러리만 쓴다.
    python3 contract.py check result.json        # 문제가 없으면 끝 코드 0
    some_app signal --ticker NVDA | python3 contract.py check -
"""
import datetime as dt
import json
import math
import re
import sys

SCHEMA = 'pb.signal/1'
LIST = 'pb.list/1'
ENGINES = ('macro', 'technical', 'fundamental')
STATUS = ('ok', 'partial', 'unsupported', 'error')
ENTRY = ('buy', 'wait', 'avoid')        # 아직 없는 사람에게
HOLDER = ('hold', 'trim', 'sell')       # 이미 가진 사람에게
CONF_KIND = ('backtest', 'estimate')
EFFECT = ('entry_buy', 'entry_avoid', 'holder_trim', 'holder_sell', 'recheck')
OPS = ('>', '>=', '<', '<=')
BASIS = ('close', 'intraday', 'release')
SUBJECT = ('market', 'stock', 'etf')
TICKER = re.compile(r'^[A-Z0-9^][A-Z0-9.\-^=]{0,14}$')


def parse_time(v):
    """시간대가 붙은 ISO 시각만 받는다. 아니면 None."""
    if not isinstance(v, str):
        return None
    try:
        t = dt.datetime.fromisoformat(v)
    except ValueError:
        return None
    return t if t.tzinfo else None


def parse_date(v):
    if not isinstance(v, str) or not re.match(r'^\d{4}-\d{2}-\d{2}$', v):
        return None
    try:
        return dt.date.fromisoformat(v)
    except ValueError:
        return None


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _text(v):
    return isinstance(v, str) and bool(v.strip())


def _list(d, key, errs):
    v = d.get(key, [])
    if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
        errs.append(f'{key}: 객체의 목록이어야 함')
        return []
    return v


BANDS = {'buy': ('entry', {'buy': (70, 100), 'wait': (40, 70), 'avoid': (0, 40)}),       # 지금 살 만한 정도
         'sell': ('holder', {'sell': (70, 100), 'trim': (40, 70), 'hold': (0, 40)})}     # 지금 팔 까닭의 정도


def check_scores(scores, verdict, where='scores'):
    """점수와 판정이 어긋나지 않는지, 항목을 더하면 점수가 되는지."""
    if not isinstance(scores, dict) or not scores or set(scores) - set(BANDS):
        return [f'{where}: buy와 sell 가운데 하나 이상']
    e = []
    for side, x in scores.items():
        p, (key, bands) = f'{where}.{side}', BANDS[side]
        if not isinstance(x, dict) or not _num(x.get('value')):
            e.append(f'{p}.value: 0~100 숫자')
            continue
        lo, hi = bands.get(verdict.get(key), (0, 100))
        if not (lo <= x['value'] < hi or x['value'] == hi == 100):
            e.append(f'{p}.value: {key}가 {verdict.get(key)}이면 {lo} 이상 {hi} {"이하" if hi == 100 else "미만"}이어야 함')
        parts = _list(x, 'parts', e)
        if not parts or any(not _text(q.get('name')) or not _num(q.get('points')) or not _text(q.get('text')) for q in parts):
            e.append(f'{p}.parts: name, points, text가 있는 항목 하나 이상')
        elif abs(sum(q['points'] for q in parts) - x['value']) > .5:
            e.append(f'{p}.parts: points의 합이 value와 같아야 함')
        for k in ('rank', 'of'):
            if x.get(k) is not None and not (isinstance(x[k], int) and not isinstance(x[k], bool) and x[k] >= 1):
                e.append(f'{p}.{k}: 1 이상의 정수')
        if x.get('rank') and x.get('of') and x['rank'] > x['of']:
            e.append(f'{p}.rank: of보다 클 수 없음')
    return e


def check_list(s):
    """종목 전체 목록 pb.list/1. 문제 목록을 돌려준다."""
    if not isinstance(s, dict):
        return ['최상위가 객체가 아님']
    e = []
    if s.get('schema') != LIST:
        e.append(f'schema: {LIST} 이어야 함')
    if s.get('engine') not in ENGINES[1:]:
        e.append('engine: technical/fundamental 중 하나')
    for k in ('engine_version', 'score_version'):
        if not _text(s.get(k)):
            e.append(f'{k}: 비었음')
    for k in ('computed_at', 'data_as_of', 'valid_until'):
        if not parse_time(s.get(k)):
            e.append(f'{k}: 시간대가 붙은 ISO 시각')
    pr = s.get('proof')
    if not isinstance(pr, dict) or not isinstance(pr.get('passed'), bool) or not _text(pr.get('text')):
        e.append('proof: 점수가 높은 쪽이 과거에 정말 나았는지 passed(true/false)와 text')
    rows, seen = _list(s, 'rows', e), set()
    if not rows:
        e.append('rows: 하나 이상')
    for i, r in enumerate(rows):
        p, t = f'rows[{i}]', r.get('ticker')
        if not (isinstance(t, str) and TICKER.match(t)) or t in seen:
            e.append(f'{p}.ticker: 겹치지 않는 대문자 티커')
        seen.add(t if isinstance(t, str) else None)
        if r.get('status') != 'ok':
            if not _text(r.get('reason')):
                e.append(f'{p}.reason: 판정하지 못한 까닭')
            continue
        if r.get('entry') not in ENTRY or r.get('holder') not in HOLDER:
            e.append(f'{p}: entry와 holder')
        if not _text(r.get('name')) or not _text(r.get('label')) or not _text(r.get('line')):
            e.append(f'{p}: name, label, line')
        e += check_scores(r.get('scores'), r, f'{p}.scores')
    return e


def check(s):
    """문제 목록을 돌려준다. 빈 목록이면 통과."""
    if not isinstance(s, dict):
        return ['최상위가 객체가 아님']
    e = []
    if s.get('schema') != SCHEMA:
        e.append(f'schema: {SCHEMA} 이어야 함')
    if s.get('engine') not in ENGINES:
        e.append(f'engine: {"/".join(ENGINES)} 중 하나')
    if not _text(s.get('engine_version')):
        e.append('engine_version: 비었음')
    if s.get('status') not in STATUS:
        e.append(f'status: {"/".join(STATUS)} 중 하나')

    sub = s.get('subject')
    if not isinstance(sub, dict) or sub.get('type') not in SUBJECT:
        e.append('subject.type: market/stock/etf 중 하나')
    elif sub['type'] != 'market' and not (isinstance(sub.get('ticker'), str) and TICKER.match(sub['ticker'])):
        e.append('subject.ticker: 대문자 티커가 필요함')
    computed = parse_time(s.get('computed_at'))
    if not computed:
        e.append('computed_at: 시간대가 붙은 ISO 시각')

    if s.get('status') in ('unsupported', 'error'):
        if not _text(s.get('reason')):
            e.append('reason: 답하지 못한 까닭이 필요함')
        return e

    as_of, until = parse_time(s.get('data_as_of')), parse_time(s.get('valid_until'))
    if not as_of:
        e.append('data_as_of: 시간대가 붙은 ISO 시각')
    if not until:
        e.append('valid_until: 시간대가 붙은 ISO 시각')
    if as_of and computed and as_of > computed:
        e.append('data_as_of: computed_at보다 뒤일 수 없음')
    if as_of and until and until <= as_of:
        e.append('valid_until: data_as_of보다 뒤여야 함')

    v = s.get('verdict')
    if not isinstance(v, dict):
        e.append('verdict: 비었음')
        v = {}
    if v.get('entry') not in ENTRY:
        e.append(f'verdict.entry: {"/".join(ENTRY)} 중 하나')
    if v.get('holder') not in HOLDER:
        e.append(f'verdict.holder: {"/".join(HOLDER)} 중 하나')
    for k in ('label', 'line'):
        if not _text(v.get(k)):
            e.append(f'verdict.{k}: 비었음')
    if v.get('entry') == 'buy' and v.get('holder') == 'sell':
        e.append('verdict: 새로 사라면서 가진 사람은 팔라는 답은 서로 어긋남')

    c = s.get('confidence')
    if not isinstance(c, dict):
        e.append('confidence: 비었음')
        c = {}
    if not (_num(c.get('p')) and 0 <= c['p'] <= 1):
        e.append('confidence.p: 0~1')
    if c.get('kind') not in CONF_KIND:
        e.append(f'confidence.kind: {"/".join(CONF_KIND)} 중 하나')
    if not _text(c.get('basis')):
        e.append('confidence.basis: 이 숫자가 어디서 나왔는지 한 문장')
    if c.get('kind') == 'backtest':
        if not (isinstance(c.get('n'), int) and not isinstance(c.get('n'), bool) and c['n'] > 0):
            e.append('confidence.n: backtest면 표본 수가 필요함')
        if not (_num(c.get('base_rate')) and 0 <= c['base_rate'] <= 1):
            e.append('confidence.base_rate: backtest면 같은 기간 아무 때나 했을 때의 비율(0~1)이 필요함')
    elif c.get('base_rate') is not None and not (_num(c['base_rate']) and 0 <= c['base_rate'] <= 1):
        e.append('confidence.base_rate: 0~1 또는 null')
    elif c.get('n') is not None and not (_num(c['n']) and c['n'] >= 0):
        e.append('confidence.n: 0 이상 또는 null')

    h = s.get('horizon_days')
    if not (isinstance(h, list) and len(h) == 2 and all(_num(x) and x > 0 for x in h) and h[0] <= h[1]):
        e.append('horizon_days: [최소, 최대] 날 수')

    for i, t in enumerate(_list(s, 'triggers', e)):
        p = f'triggers[{i}]'
        if not _text(t.get('id')):
            e.append(f'{p}.id: 비었음')
        if t.get('effect') not in EFFECT:
            e.append(f'{p}.effect: {"/".join(EFFECT)} 중 하나')
        if not _text(t.get('metric')):
            e.append(f'{p}.metric: 비었음')
        if t.get('op') not in OPS:
            e.append(f'{p}.op: {" ".join(OPS)} 중 하나')
        if not _num(t.get('value')):
            e.append(f'{p}.value: 숫자')
        if t.get('basis') not in BASIS:
            e.append(f'{p}.basis: {"/".join(BASIS)} 중 하나')
        if t.get('days') is not None and not (isinstance(t['days'], int) and t['days'] >= 1):
            e.append(f'{p}.days: 1 이상의 정수')
        if t.get('expires') is not None and not parse_date(t['expires']):
            e.append(f'{p}.expires: YYYY-MM-DD')
        if not _text(t.get('text')):
            e.append(f'{p}.text: 비었음')
    for i, x in enumerate(_list(s, 'next_checks', e)):
        if not parse_date(x.get('date')) or not _text(x.get('what')):
            e.append(f'next_checks[{i}]: date(YYYY-MM-DD)와 what이 필요함')
    if v.get('entry') == 'wait' and not s.get('triggers') and not s.get('next_checks'):
        e.append('기다리라는 답에는 triggers나 next_checks가 하나 이상 필요함')

    ev = _list(s, 'evidence', e)
    if not ev:
        e.append('evidence: 하나 이상')
    for i, x in enumerate(ev + _list(s, 'counter', e)):
        name = f'evidence[{i}]' if i < len(ev) else f'counter[{i - len(ev)}]'
        if not _text(x.get('text')):
            e.append(f'{name}.text: 비었음')
        if x.get('value') is not None and not _num(x['value']):
            e.append(f'{name}.value: 숫자 또는 null')
        if not _text(x.get('source')) or not parse_date(x.get('as_of')):
            e.append(f'{name}: source와 as_of(YYYY-MM-DD)가 필요함')
    if not s.get('counter'):
        e.append('counter: 이 판정이 틀릴 수 있는 가장 강한 근거 하나 이상')

    inputs = _list(s, 'inputs', e)
    if not inputs:
        e.append('inputs: 쓴 자료와 기준일 하나 이상')
    for i, x in enumerate(inputs):
        if not _text(x.get('name')) or not parse_date(x.get('as_of')) or not isinstance(x.get('stale'), bool):
            e.append(f'inputs[{i}]: name, as_of(YYYY-MM-DD), stale(true/false)이 필요함')
    detail = s.get('detail')
    if detail is not None and not isinstance(detail, dict):
        e.append('detail: 객체여야 함')
    elif detail:
        for i, x in enumerate(_list(detail, 'sections', e)):
            if not _text(x.get('title')) or not isinstance(x.get('lines'), list) or not all(_text(y) for y in x['lines']):
                e.append(f'detail.sections[{i}]: title과 글 목록 lines가 필요함')
        if detail.get('url') is not None and not str(detail['url']).startswith('https://'):
            e.append('detail.url: https 주소')
    if 'scores' in s:
        e += check_scores(s['scores'], v)
    if s.get('status') == 'partial' and not _text(s.get('reason')):
        e.append('reason: partial이면 무엇이 빠졌는지 필요함')
    if 'critical_missing' in s and not isinstance(s['critical_missing'], bool):
        e.append('critical_missing: true 또는 false')
    return e


def main(argv):
    if len(argv) != 3 or argv[1] != 'check':
        print(__doc__)
        return 2
    try:
        if argv[2] == '-':
            s = json.load(sys.stdin)
        else:
            with open(argv[2], encoding='utf-8') as f:
                s = json.load(f)
    except (OSError, ValueError) as x:
        print('읽지 못함:', x)
        return 1
    errs = (check_list if isinstance(s, dict) and s.get('schema') == LIST else check)(s)
    print('\n'.join(errs) if errs else '통과')
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
