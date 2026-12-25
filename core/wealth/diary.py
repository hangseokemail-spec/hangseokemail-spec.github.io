#!/usr/bin/env python3
"""매매 일기 — 사고판(또는 참은) 까닭 한 줄을 남기고, 정한 기간 뒤에 그 판단을 채점한다(2026-12-22 석스님).

공개 허브라 코드만 있다. 기록은 비공개 장부 seoks-ledger `wealth/diary/`에만 남고, 출력에는 건수만 찍는다.

길은 자산관리사 장부(book.py)와 같다.
  화면 wealth/diary/ → POST /api/wealth/book {op:'diary'} ─┐
  텔레그램 봇 core/pb → record()                           ─┴→ 자료 폴더 작업 줄 + 거울 wealth/diary.json
  서버 작업 wealth-book(5분) → 장부 wealth/diary/log.jsonl(덧붙이기만) → 거울 다시
  서버 작업 wealth-diary(매일) → 장부 wealth/diary/scores.json (이 파일의 score)
  화면 GET /api/wealth/diary → view()

  python3 core/wealth/diary.py score --ledger <L>

채점 규칙 diary/1 (첫 기록 전에 적음. 고치면 이름을 올린다)
- 시작 값: 적은 뒤 처음 끝나는 정규장의 종가. 지난 장에서 한 매매면 그날 종가. 끝 값: 그로부터 20거래일, 60거래일 뒤 종가. 배당과 분할을 반영하고 세금과 수수료는 빼지 않는다.
- 결과 = 그 종목 수익 − 시장 수익(미국 SPY, 국내 KODEX 200. 채권·금처럼 따로 움직이는 상품은 0과 비교).
  샀다·안 팔았다는 시장보다 나으면, 팔았다·안 샀다는 시장보다 못하면 플러스다.
- 운: 결과를 그 종목이 같은 기간에 시장과 흔히 벌어지는 폭(시작 전 250거래일의 하루 차이 표준편차 × √기간)으로 나눈다.
  이 값이 −1과 +1 사이면 운과 가릴 수 없다고 적는다. 바깥이라도 아무 실력 없이 셋 중 하나는 나온다.
- 판단의 질: 결과를 보지 않고 적은 때의 사실만으로 매긴다. 해당하는 항목의 4분의 3 이상을 갖추면 '갖춘 판단'이다.
  ① 확인할 수 있는 까닭인가(느낌이나 남의 말뿐이면 아님) ② 틀렸다고 볼 조건을 적었나
  ③ 급히 움직인 뒤에 따라가지 않았나(직전 5거래일이 평소 폭의 1.5배 넘게 오른 뒤 사거나, 그만큼 빠진 뒤 팔면 아님)
  ④ 큰 경고가 없는 자리였나(살 때와 들고 갈 때만. 차트 앱의 급락 위험이나 매크로 앱의 '사지 않을 장')
  펀더멘털 앱과 종합의 답은 붙여만 둔다. 종목을 고르는 힘이 봉인 시험을 통과하지 못해 판단의 잣대로 쓰지 않는다.
- 습관은 미리 정한 여섯 물음만 본다. 물음마다 20건과 서로 다른 12주가 모이기 전에는 말하지 않는다.
  그 뒤에도 주 단위로 다시 뽑아 만든 98% 구간이 0을 벗어날 때만 습관으로 부른다(여섯을 한꺼번에 봐도 틀릴 확률이 10% 안팎).
- 같은 종목에 같은 판단을 20거래일 안에 또 적으면 습관에는 처음 것만, 나흘 넘게 지나 적은 것은 습관에 넣지 않는다(결과를 알고 쓴 까닭일 수 있다).
"""
import argparse
import datetime as dt
import importlib.util
import json
import math
import os
import random
import re
import statistics
import sys
import uuid
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = ZoneInfo('Asia/Seoul')
RULES = 'diary/1'
SIDES = {'buy': '샀어요', 'sell': '팔았어요', 'skip': '안 샀어요', 'keep': '안 팔았어요'}
SIGN = {'buy': 1, 'keep': 1, 'sell': -1, 'skip': -1}
TAGS = {'earn': '실적', 'value': '값', 'chart': '차트', 'macro': '시장', 'news': '소식', 'size': '비중', 'gut': '느낌', 'heard': '남의 말'}
SOFT = {'gut', 'heard'}
HORIZONS = (20, 60)
EDIT_H, LATE_DAYS, BACK_DAYS = 24, 4, 30
FILL_DAYS = 14
NEED, NEED_WEEKS = 20, 12
TICKER = re.compile(r'^[A-Z0-9^][A-Z0-9.\-]{0,14}$')
ID = re.compile(r'^[a-z0-9]{8,40}$')


class Reject(Exception):
    pass


def now():
    return dt.datetime.now(KST)


# ───────────── 한 줄 읽기 ─────────────
SIDE_RX = [   # 앞의 것이 이긴다. '안 팔았어'가 '팔았어'보다 먼저
    ('keep', r'안 ?팔(?:았|기로|래|고 ?버)|팔지 ?(?:않|말기로)|들고 ?가기로|계속 ?(?:들고|가져)'),
    ('skip', r'안 ?(?:샀|사기로|사고 ?(?:넘|참)|들어갔)|사지 ?(?:않|말기로)|사려다|살까 ?하다|참았|넘겼|패스(?:했|함)'),
    ('sell', r'팔았|팔고|매도(?:했|함|완료|$)|정리(?:했|함)|익절(?:했|함)?|손절(?:했|함)|줄였|덜어 ?냈|던졌'),
    ('buy', r'샀|매수(?:했|함|완료|$)|담았|들어갔|진입(?:했|함)|추가(?:했|함)|더 ?담')]
SIDE_RX = [(s, re.compile(r)) for s, r in SIDE_RX]
ASK = re.compile(r'\?|까요?(?:$|[ ,.])|말아|어때|할지|괜찮|뭐 ?사|될까')
TAG_RX = {'earn': r'실적|매출|이익|어닝|가이던스|수주|성장', 'value': r'싸|비싸|저평가|고평가|PER|PBR|밸류|(?:^|[^가-힣])값',
          'chart': r'차트|이평|일선|돌파|추세|지지|저항|눌림|고점|저점|신고가|거래량', 'macro': r'금리|연준|FOMC|매크로|환율|시장|장이|증시|침체|관세',
          'news': r'뉴스|소식|발표|출시|계약|승인|인수|기사|규제', 'size': r'비중|리밸런|현금|쏠림|분산|갈아',
          'gut': r'느낌|감으로|그냥|왠지|불안|무서|조급|겁|놓칠|아까', 'heard': r'추천|유튜브|누가|친구|카톡|들었|텔레|트위터|리딩'}
TAG_RX = {k: re.compile(v, re.I) for k, v in TAG_RX.items()}
STOP_RX = re.compile(r'[^,.!\n]*(?:면|경우|때는?|까지)[^,.!\n]*(?:팔|판다|파는|손절|정리|줄이|줄인|다시|접|산다|사겠|살 ?거)[^,.!\n]*')


def read_side(text):
    """지난 일로 적은 판단이면 그 갈래, 물음이거나 모르면 None."""
    if ASK.search(text) and not re.search(r'살까 ?하다|팔까 ?하다', text):
        return None
    if re.search(r'팔까 ?하다', text):
        return 'keep'
    return next((s for s, rx in SIDE_RX if rx.search(text)), None)


def side_at(text, side):
    m = next(rx for s, rx in SIDE_RX if s == side).search(text)
    return m.start() if m else len(text)


def read_tags(text):
    return [k for k, rx in TAG_RX.items() if rx.search(text)]


def read_stop(text):
    m = STOP_RX.search(text)
    return m.group().strip() if m else ''


# ───────────── 받기 ─────────────
def _clean(v, n):
    return re.sub(r'\s+', ' ', re.sub(r'[\x00-\x1f\x7f]', ' ', str(v or ''))).strip()[:n]


def last_session(ticker, t):
    """t에 이미 끝난 마지막 정규장 날짜(휴장일은 채점할 때 다음 거래일로 맞춘다)."""
    kr = ticker.endswith(('.KS', '.KQ'))
    x = t.astimezone(KST if kr else ZoneInfo('America/New_York'))
    d = x.date() if (x.hour, x.minute) >= ((15, 30) if kr else (16, 0)) else x.date() - dt.timedelta(days=1)
    while d.weekday() > 4:
        d -= dt.timedelta(days=1)
    return d


def check(body, t=None):
    """보낸 것 → 장부에 남을 작업 한 줄. 틀리면 Reject."""
    t = t or now()
    act = body.get('act') or 'add'
    if act == 'pass':       # '이 거래는 적지 않을래요'
        return {'op': 'diary', 'act': 'pass', 'ref': _clean(body.get('ref'), 80), 'at': t.isoformat(timespec='seconds')}
    nid = str(body.get('id') or uuid.uuid4().hex[:16])
    if not ID.match(nid):
        raise Reject('기록 이름표가 틀림')
    op = {'op': 'diary', 'act': act, 'id': nid, 'at': t.isoformat(timespec='seconds')}
    if act == 'del':
        return op
    if act not in ('add', 'edit'):
        raise Reject('할 일이 틀림')
    line, stop = _clean(body.get('line'), 400), _clean(body.get('stop'), 160)
    tags = [k for k in body['tags'] if k in TAGS] if isinstance(body.get('tags'), list) else read_tags(line)
    op.update(line=line, tags=tags, stop=stop or read_stop(line))
    if act == 'edit':
        return op
    side, ticker = body.get('side'), str(body.get('ticker') or '').strip().upper()
    if side not in SIDES:
        raise Reject('샀는지 팔았는지 골라 주세요')
    if not TICKER.match(ticker):
        raise Reject('종목을 골라 주세요')
    on = body.get('on')
    if on == 'last':
        on = last_session(ticker, t).isoformat()
    if on:
        try:
            d = dt.date.fromisoformat(str(on))
        except ValueError:
            raise Reject('날짜가 틀림') from None
        if not dt.timedelta(0) <= t.date() - d <= dt.timedelta(days=BACK_DAYS):
            raise Reject(f'{BACK_DAYS}일 안의 날짜만 적을 수 있어요')
        op['on'] = d.isoformat()
        op['late'] = (t.date() - d).days > LATE_DAYS
    op.update(side=side, ticker=ticker, name=_clean(body.get('name'), 40) or ticker,
              via=body.get('via') if body.get('via') in ('app', 'telegram') else 'app')
    if body.get('ref'):
        op['ref'] = _clean(body['ref'], 80)
    return op


# ───────────── 그날의 네 판정 ─────────────
def _read(*p):
    try:
        with open(os.path.join(*p), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def snapshot(ticker, side, on=None, hub=HUB, t=None):
    """→ {asof, total, fund, chart, macro}. 앱마다 {a: 답, l: 한마디}. 답이 없으면 그 칸이 없다.
    지난 날의 매매면 그날 저장된 점수판에서 읽는다. 그날 것이 없으면 비워 둔다(지금 답으로 채우면 뒤에 안 답이 섞인다)."""
    t, kind = t or now(), 'entry' if side in ('buy', 'skip') else 'holder'
    if on and (t.date() - dt.date.fromisoformat(on)).days > 1:
        return _past(ticker, kind, on, hub)
    out = {}
    kr = ticker.endswith(('.KS', '.KQ'))
    m = _read(hub, 'regime', 'verdict.json') or {}
    if m.get('stance') and not kr:
        out['macro'] = {'a': m['stance'][kind], 'l': m.get('label', '')}
        out['asof'] = m.get('asof')
    f = next((r for r in (_read(hub, 'fund', 'list.json') or {}).get('rows', []) if r['ticker'] == ticker), None)
    if f and f.get(kind):
        out['fund'] = {'a': f[kind], 'l': f.get('label', '')}
    c = _read(hub, 'ta', 'data', 't', ticker + '.json')
    if c and c.get('verdict') and not kr:
        d = c.get('detail') or {}
        out['chart'] = {'a': c['verdict'][kind], 'l': (d.get('holder_label') if kind == 'holder' else None) or c['verdict'].get('label', '')}
    b = _read(hub, 'pb', 'board.json') or {}
    r = next((r for r in b.get('rows', []) if r['t'] == ticker), None)
    if r:
        x = r['buy' if kind == 'entry' else 'sell']
        out['total'] = {'a': x['a'], 'v': x['v'], 'rank': x.get('rank')}
        out['asof'] = b.get('asof') or out.get('asof')
    return out


def _past(ticker, kind, on, hub):
    if kind != 'entry':     # 날마다의 기록에는 살 때의 답만 있다
        return {}
    try:
        with open(os.path.join(hub, 'core', 'pb', 'evo', 'log', on[:7] + '.jsonl'), encoding='utf-8') as f:
            day = next((x for x in map(json.loads, f) if x['date'] == on), None)
    except (OSError, ValueError):
        day = None
    if not day:
        return {}
    out = {'asof': on, 'macro': {'a': day['m'], 'l': ''}}
    r = next((dict(zip(day['cols'], r)) for r in day['rows'] if r[0] == ticker), None)
    if r:
        out.update(fund={'a': r['fv'], 'l': ''}, chart={'a': r['cv'], 'l': ''}, total={'a': r['a'], 'v': r['v'], 'rank': None})
    return out


# ───────────── 거울과 장부 ─────────────
def _book():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import book
    return book


def _mirror(data):
    return os.path.join(data, 'wealth', 'diary.json')


def record(data, body, hub=HUB, t=None):
    """화면과 텔레그램이 부른다. 작업 줄을 먼저 남기고 거울을 고친다 → 바뀐 기록(add·edit) 또는 None"""
    B = _book()
    op = check(body, t)
    with B.LOCK:
        d = B._load(_mirror(data)) or {'ops': [], 'scores': None, 'changes': []}
        old = next((n for n in fold(d['ops'])['notes'] if n['id'] == op.get('id')), None)
        if op['act'] in ('edit', 'del') and not old:
            raise Reject('그 기록을 찾지 못했어요')
        if op['act'] == 'edit' and (dt.datetime.fromisoformat(op['at']) - dt.datetime.fromisoformat(old['at'])).total_seconds() > EDIT_H * 3600:
            raise Reject('하루가 지난 기록은 고칠 수 없어요. 결과를 보고 까닭을 바꾸면 채점이 뜻을 잃어요')
        if op['act'] == 'add':
            if old:         # 신호가 끊겨 같은 기록이 두 번 온 것
                return old
            op['snap'] = snapshot(op['ticker'], op['side'], op.get('on'), hub, t)
        B._append(B._paths(data)['ops'], op)
        d['ops'].append(op)
        B._write(_mirror(data), d)
    return next((n for n in fold(d['ops'])['notes'] if n['id'] == op.get('id')), None)


def to_ledger(L, op):
    p = os.path.join(L, 'wealth', 'diary', 'log.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps({k: v for k, v in op.items() if k not in ('op', 'oid')}, ensure_ascii=False) + '\n')


def sync_mirror(L, data):
    """장부로 거울을 다시 만든다. 그 사이 들어온 작업 줄은 뒤에 얹는다. book.sync가 LOCK 안에서 부른다."""
    B = _book()
    base = os.path.join(L, 'wealth')
    late = [o for o in B._jsonl(B._paths(data)['ops']) if o.get('op') == 'diary']
    B._write(_mirror(data), {'ops': B._jsonl(os.path.join(base, 'diary', 'log.jsonl')) + late,
                             'scores': B._load(os.path.join(base, 'diary', 'scores.json')),
                             'changes': [{k: c.get(k) for k in ('ts', 'account', 'source', 'fp_before', 'diff')} for c in B._jsonl(os.path.join(base, 'db', 'changes.jsonl'), tail=40)]})


def fold(ops):
    """작업 줄 → 지금 보일 기록(새것 먼저), 적지 않기로 한 거래, 지운 수"""
    notes, passed, gone = {}, set(), 0
    for o in ops:
        act = o.get('act')
        if act == 'add' and o['id'] not in notes:
            notes[o['id']] = {k: v for k, v in o.items() if k not in ('op', 'act', 'oid')}
        elif act == 'edit' and notes.get(o['id']):
            notes[o['id']].update({k: o[k] for k in ('line', 'tags', 'stop')}, edited=o['at'])
        elif act == 'del' and notes.get(o['id']):
            notes[o['id']] = None      # 이름표는 남겨 두 번 온 기록이 되살아나지 않게
            gone += 1
        elif act == 'pass':
            passed.add(o['ref'])
    return {'notes': sorted((n for n in reversed(notes.values()) if n), key=lambda n: n['at'], reverse=True), 'passed': passed, 'deleted': gone}


def fills(changes, notes, passed, t):
    """장부에 들어온 매매 가운데 까닭이 아직 없는 것."""
    out = []
    for c in reversed(changes):
        ts = dt.datetime.fromisoformat(c['ts'])
        ts = ts if ts.tzinfo else ts.replace(tzinfo=KST)
        if c.get('source') == 'app-vault' or not c.get('fp_before') or (t - ts).days >= FILL_DAYS:
            continue        # 계좌를 처음 옮긴 것은 매매가 아니다
        for d in c.get('diff') or []:
            side, tk = 'buy' if d['after'] > d['before'] else 'sell', d['ticker']
            ref = f'{c["ts"]}|{c["account"]}|{tk}'
            done = ref in passed or any(n.get('ref') == ref or (n['ticker'] == tk and n['side'] == side and abs((dt.datetime.fromisoformat(n['at']) - ts).days) <= LATE_DAYS)
                                        for n in notes)
            if not done:
                out.append({'ref': ref, 'ticker': tk, 'side': side, 'at': c['ts'], 'on': last_session(tk, ts).isoformat()})
    return out[:20]


def view(data, t=None):
    """GET /api/wealth/diary"""
    t = t or now()
    d = _book()._load(_mirror(data)) or {'ops': [], 'scores': None, 'changes': []}
    return show(d, t)


def show(d, t):
    f, s = fold(d['ops']), d.get('scores') or {}
    for n in f['notes']:
        n['s'] = (s.get('notes') or {}).get(n['id'])
        n['checks'], n['good'] = quality(n, (n['s'] or {}).get('rush'))
        n['open'] = (t - dt.datetime.fromisoformat(n['at'])).total_seconds() < EDIT_H * 3600
    return {'rules': RULES, 'made': s.get('made'), 'notes': f['notes'], 'deleted': f['deleted'], 'habits': s.get('habits') or habits([], {}),
            'rx': {'side': [[k, rx.pattern] for k, rx in SIDE_RX], 'ask': ASK.pattern, 'tag': {k: rx.pattern for k, rx in TAG_RX.items()}, 'stop': STOP_RX.pattern},   # 화면도 같은 규칙으로 읽는다
            'fills': fills(d.get('changes') or [], f['notes'], f['passed'], t)}


# ───────────── 판단의 질 ─────────────
def quality(n, rush=None):
    """→ ([{k, t, ok}], 갖춘 판단인가). ok가 None이면 아직 모름. 결과는 보지 않는다. rush: 직전 5거래일 움직임 ÷ 평소 폭"""
    tags, side, out = set(n.get('tags') or []), n['side'], []
    out.append({'k': 'why', 't': '확인할 수 있는 이유', 'ok': bool(tags - SOFT)})
    out.append({'k': 'stop', 't': '틀렸다고 볼 조건', 'ok': bool(n.get('stop'))})
    if side in ('buy', 'sell'):
        out.append({'k': 'rush', 't': '급히 따라가지 않음', 'ok': None if rush is None else rush < 1.5 if side == 'buy' else rush > -1.5})
    if side in ('buy', 'keep'):
        sn = n.get('snap') or {}
        seen = [sn[k]['a'] for k in ('chart', 'macro') if sn.get(k)]
        if seen:
            out.append({'k': 'warn', 't': '큰 경고가 없는 시점', 'ok': not {'avoid', 'sell'} & set(seen)})
    known = [c['ok'] for c in out if c['ok'] is not None]
    return out, sum(known) / len(known) >= .75


# ───────────── 채점 ─────────────
def _load_mod(name, *p):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HUB, *p))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def closes_at(ticker, date):
    d, kr = dt.date.fromisoformat(date), ticker.endswith(('.KS', '.KQ'))
    return dt.datetime(d.year, d.month, d.day, *((15, 30) if kr else (16, 0)), tzinfo=KST if kr else ZoneInfo('America/New_York'))


def grade(n, bars, base):
    """기록 하나. bars·base: [(날짜, 조정 종가)] 날짜순. base가 None이면 0과 비교 → 채점 칸 또는 None(시세 없음)"""
    b = dict(base) if base is not None else None
    days = [(d, p, b[d] if b else 1.0) for d, p in bars if p and (b is None or b.get(d))]
    at = dt.datetime.fromisoformat(n['at'])
    i = next((i for i, x in enumerate(days) if (x[0] >= n['on'] if n.get('on') else closes_at(n['ticker'], x[0]) > at)), None)
    known = days[:i] if i is not None else days       # 판단할 때 이미 끝나 있던 장까지
    if len(known) < 61:
        return {'why': '상장한 지 얼마 안 돼 평소 변동 폭을 알 수 없습니다.'} if days else None
    own = [math.log(y[1] / x[1]) for x, y in zip(known[-251:], known[-250:])]
    gap = [a - math.log(y[2] / x[2]) for a, x, y in zip(own, known[-251:], known[-250:])]
    sd = statistics.stdev(gap)
    out = {'rush': round(math.log(known[-1][1] / known[-6][1]) / (statistics.stdev(own) * 5 ** .5), 2)}
    if i is None:
        return out
    out['start'] = days[i][0]

    def ex(j):
        return days[j][1] / days[i][1] - days[j][2] / days[i][2]
    out['days'] = len(days) - 1 - i
    if 0 < out['days'] < HORIZONS[-1]:
        out['now'] = round(SIGN[n['side']] * ex(len(days) - 1), 4)
    for h in HORIZONS:
        if out['days'] >= h:
            e, width = SIGN[n['side']] * ex(i + h), sd * h ** .5
            out[str(h)] = {'ex': round(e, 4), 'own': round(days[i + h][1] / days[i][1] - 1, 4), 'mkt': round(days[i + h][2] / days[i][2] - 1, 4) if b else None,
                           'width': round(width, 4), 'z': round(e / width, 2), 'end': days[i + h][0]}
    return out


# (열쇠, 물음, 플러스일 때 한마디, 마이너스일 때 한마디, 고르는 규칙, 견줄 쪽)
ASKS = [
    ('rush', '급등한 뒤 따라 사면?', '따라 산 것이 시장보다 나았습니다', '따라 산 것이 시장보다 못했습니다', lambda n, s: n['side'] == 'buy' and s['rush'] >= 1.5, None),
    ('soft', '느낌이나 남의 말로 하면?', '느낌으로 한 판단이 시장보다 나았습니다', '느낌으로 한 판단이 시장보다 못했습니다', lambda n, s: not set(n['tags']) - SOFT, None),
    ('early', '너무 일찍 파는가?', '팔고 난 뒤 시장보다 못했으니 잘 판 편입니다', '팔고 난 뒤 시장보다 더 올랐습니다. 일찍 파는 편입니다', lambda n, s: n['side'] == 'sell', None),
    ('skip', '참은 것이 더 올랐나?', '참기를 잘한 편입니다', '참은 종목이 시장보다 더 올랐습니다', lambda n, s: n['side'] == 'skip', None),
    ('against', '석스 콜과 반대로 하면?', '반대로 한 판단이 나았습니다', '반대로 한 판단이 더 나빴습니다', lambda n, s: against(n), None),
    ('stop', '조건을 적으면 더 나은가?', '조건을 적은 판단이 더 나았습니다', '조건을 적은 판단이 더 나빴습니다', lambda n, s: bool(n.get('stop')), lambda n, s: not n.get('stop'))]


def against(n):
    a = ((n.get('snap') or {}).get('total') or {}).get('a')
    return a in {'buy': ('avoid', 'wait'), 'skip': ('buy',), 'sell': ('hold',), 'keep': ('sell', 'trim')}[n['side']]


def _weeks(rows):
    by = {}
    for start, v in rows:
        by.setdefault(dt.date.fromisoformat(start).isocalendar()[:2], []).append(v)
    return list(by.values())


def _spread(a, b=None, reps=4000):
    """주 단위로 다시 뽑은 평균(또는 두 평균의 차)의 98% 구간"""
    r = random.Random(20261222)

    def draw(w):
        x = [v for _ in w for v in r.choice(w)]
        return sum(x) / len(x)
    xs = sorted(draw(a) - (draw(b) if b else 0) for _ in range(reps))
    return xs[int(reps * .01)], xs[int(reps * .99) - 1]


def habits(notes, scores):
    """notes: 오래된 것 먼저."""
    rows, last = [], {}
    for n in sorted(notes, key=lambda n: n['at']):
        s = scores.get(n['id']) or {}
        if n.get('late') or '20' not in s:
            continue
        k = (n['ticker'], n['side'])
        if last.get(k, '') >= s['start']:
            continue
        last[k] = s['20']['end']
        rows.append((n, s))
    out = []
    for key, ask, up, down, pick, other in ASKS:
        a = [(s['start'], s['20']['ex']) for n, s in rows if pick(n, s)]
        b = [(s['start'], s['20']['ex']) for n, s in rows if other(n, s)] if other else None
        groups = [_weeks(g) for g in (a, b) if g is not None]
        n, w = min(len(g) for g in (a, b) if g is not None), min(len(g) for g in groups)
        h = {'k': key, 'ask': ask, 'n': n, 'need': NEED, 'weeks': w, 'need_weeks': NEED_WEEKS, 'pair': bool(other)}
        if n >= NEED and w >= NEED_WEEKS:
            lo, hi = _spread(*groups)
            h.update(mean=round(statistics.mean(v for _, v in a) - (statistics.mean(v for _, v in b) if b else 0), 4), lo=round(lo, 4), hi=round(hi, 4),
                     say=up if lo > 0 else down if hi < 0 else None)
        out.append(h)
    return out


def score(L, prices, subject, benchmark, t=None):
    """장부의 모든 기록을 처음부터 다시 채점해 통째로 쓴다. prices(종목들) → {종목: [(날짜, 조정 종가)]}"""
    B, t = _book(), t or now()
    base = os.path.join(L, 'wealth', 'diary')
    notes = fold(B._jsonl(os.path.join(base, 'log.jsonl')))['notes']
    if not notes:
        return 0, 0
    bench = {n['ticker']: benchmark(subject(n['ticker'])) for n in notes}
    px = prices(sorted(set(bench) | {b for b in bench.values() if b}))
    got = {}
    for n in notes:
        b = bench[n['ticker']]
        g = grade(n, px.get(n['ticker']) or [], None if b is None else px.get(b) or [])
        if g:
            got[n['id']] = g
    doc = {'rules': RULES, 'made': t.isoformat(timespec='seconds'), 'notes': got, 'habits': habits(notes, got)}
    p = os.path.join(base, 'scores.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
    return len(notes), sum('20' in g for g in got.values())


def pool(tickers):
    P = _load_mod('pool_prices', 'core', 'data', 'prices.py')
    since = (now().date() - dt.timedelta(days=1100)).isoformat()
    got = P.get_daily(tickers, since=since, app='wealth')
    return {t: [(r['date'], r['adjclose']) for r in rows] for t, rows in got.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['score'])
    ap.add_argument('--ledger', required=True)
    o = ap.parse_args()
    uni = _load_mod('pb_resolve', 'core', 'pb', 'resolve.py').Universe.load()
    n, done = score(os.path.realpath(o.ledger), pool, uni.subject, _load_mod('pb_score', 'core', 'pb', 'score.py').benchmark)
    print(f'매매 일기 채점: 기록 {n}건 가운데 20거래일이 지난 것 {done}건')


if __name__ == '__main__':
    main()
