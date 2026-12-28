#!/usr/bin/env python3
"""금융 자료가 정상인지 날짜·칸 이름·건수·값의 범위까지 보는 검사(읽기만 함, 표준 라이브러리만).

  python3 core/ops/normal/check.py run --hub <허브> --ledger <장부> --out <폴더>
        [--prices <시세 창고>] [--repo top100=<폴더>] [--detail <파일>|--no-detail] [--now 2026-12-25T11:00+09:00]

쓰는 것
  <out>/normal.json   공개해도 되는 것만: rows[] = id·state·why·at. 종목·수량·비중·계좌·금액은 쓰지 않는다
  <out>/last.json     다음 회차가 견줄 숫자만(건수·차례 번호·지문의 숫자). 지우면 견주기를 처음부터 다시 한다
  <장부>/finance-map/health/detail.json   상세(비공개). 자리를 바꾸려면 --detail

상태  고장 = 값이나 칸이 틀렸거나 엔진이 멈출 일 · 늦음 = 내용은 맞는데 묵음 · 모름 = 볼 수 없음 · 정상
      한 id에서 가장 나쁜 것 하나를 상태로 쓴다(고장 > 늦음 > 모름 > 정상). 검사하다 멈춘 것도 고장으로 친다.
기준  추천 길(id acct.*)은 이 파일의 함수, 나머지 노선은 criteria.json(칸의 뜻은 README.md)
"""
import argparse
import ast
import csv
import datetime as dt
import glob
import hashlib
import json
import os
import re
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
OK, LATE, BAD, UNK = '정상', '늦음', '고장', '모름'
RANK = {OK: 0, UNK: 1, LATE: 2, BAD: 3}
DAY = 86400
MISS = object()
STALE = {'calendar': 40, 'radar': 30, 'press': 30, 'macro': 30, 'fed': 30, 'close': 30}      # facts.py에서 읽지 못할 때만


class Broken(Exception):
    """파일이 열리지 않거나 모양이 다름"""


# ───────────── 읽기 ─────────────
def text_of(p):
    try:
        with open(p, encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        raise Broken('파일이 없음')
    except (OSError, UnicodeDecodeError) as e:
        raise Broken(f'파일을 읽지 못함({type(e).__name__})')


def load(p):
    try:
        return json.loads(text_of(p))
    except ValueError:
        raise Broken('JSON이 깨짐')


def load_lines(p):
    out = []
    for i, x in enumerate(text_of(p).split('\n')):
        if x.strip():
            try:
                out.append(json.loads(x))
            except ValueError:
                raise Broken(f'{i + 1}번째 줄이 깨짐')
    return out


def when(s):
    """ISO 시각 → KST. 시간대가 없으면 KST로 본다. 읽지 못하면 None"""
    if not isinstance(s, str):
        return None
    s = re.sub(r'\s*KST$', '', s.strip()).replace('Z', '+00:00')
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return (t if t.tzinfo else t.replace(tzinfo=KST)).astimezone(KST)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


def pick(o, path):
    """점 경로의 값들. a[].b = 목록의 항목마다, m.*.b = 사전의 값마다. 없는 자리는 MISS"""
    now = [o]
    for tok in path.split('.') if path else []:
        if re.fullmatch(r'\[-?\d+\]', tok):      # [0].b = 목록의 첫 항목
            i = int(tok[1:-1])
            now = [x[i] if isinstance(x, list) and -len(x) <= i < len(x) else MISS for x in now]
            continue
        many = tok.endswith('[]')
        key, nxt = tok[:-2] if many else tok, []
        for x in now:
            if key == '*':
                nxt += list(x.values()) if isinstance(x, dict) else x if isinstance(x, list) else [MISS]
                continue
            v = x if key == '' else x.get(key, MISS) if isinstance(x, dict) else MISS
            if many:
                nxt += v if isinstance(v, list) else [MISS]
            else:
                nxt.append(v)
        now = nxt
    return now


# ───────────── 달력 ─────────────
class Cal:
    def __init__(self, hub):
        self.c = load(os.path.join(hub, 'core', 'calendar.json'))

    def open(self, d, mk):
        return d.weekday() < 5 and d.isoformat() not in self.c[mk]['closed']

    def close(self, d, mk):
        c = self.c[mk]
        h, m = map(int, (c['half_close'] if d.isoformat() in (c.get('half_days') or ()) else c['close']).split(':'))
        if mk == 'kr':
            return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=KST)
        a, b = dt.date(d.year, 3, 8), dt.date(d.year, 11, 1)
        a, b = a + dt.timedelta(days=(6 - a.weekday()) % 7), b + dt.timedelta(days=(6 - b.weekday()) % 7)
        return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=dt.timezone(dt.timedelta(hours=-4 if a <= d < b else -5))).astimezone(KST)

    def last(self, mk, now, hours=0):
        """마감 뒤 hours시간이 지난 마지막 거래일"""
        d = now.date() + dt.timedelta(days=1)
        while not (self.open(d, mk) and self.close(d, mk) + dt.timedelta(hours=hours) <= now):
            d -= dt.timedelta(days=1)
        return d

    def back(self, d, mk, n):
        while n > 0:
            d -= dt.timedelta(days=1)
            n -= self.open(d, mk)
        return d

    def days(self, a, b, mk):
        out = []
        while a <= b:
            if self.open(a, mk):
                out.append(a.isoformat())
            a += dt.timedelta(days=1)
        return out


def field(s, lo, hi):
    out = set()
    for part in s.split(','):
        r, _, step = part.partition('/')
        a, b = (lo, hi) if r == '*' else (map(int, r.split('-')) if '-' in r else (int(r), hi if step else int(r)))
        out |= set(range(a, b + 1, int(step or 1)))
    return out


def last_fire(crons, now, runs=lambda d: True):
    """now까지 가장 늦은 예정 시각(cron 5칸, KST, 요일 0·7 = 일). runs(날)이 거짓인 날은 쉰 것으로 본다. 60일 안에 없으면 None"""
    best = None
    for c in [crons] if isinstance(crons, str) else crons or []:
        mi, h, dom, mon, dow = c.split()
        M, H, D, N, W = field(mi, 0, 59), field(h, 0, 23), field(dom, 1, 31), field(mon, 1, 12), {x % 7 for x in field(dow, 0, 7)}
        for i in range(61):
            d = (now - dt.timedelta(days=i)).date()
            a, b = d.day in D, (d.weekday() + 1) % 7 in W
            if d.month not in N or not runs(d) or not (a or b if dom != '*' and dow != '*' else a and b):
                continue
            t = [x for x in (dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=KST) for hh in H for mm in M) if x <= now]
            if t:
                best = max([max(t)] + ([best] if best else []))
                break
    return best


# ───────────── 앞 회차와 견주기 ─────────────
class Past:
    """last.json: {"at": 초, "n": {이름: [[초, 값], …]}} — 값이 바뀐 때만 한 점. 숫자만 담는다."""

    def __init__(self, path, now):
        self.path, self.t, self.d, self.bad = path, int(now.timestamp()), {}, False
        if os.path.exists(path):
            try:
                self.d = {k: [[int(t), v] for t, v in pts] for k, pts in load(path)['n'].items()}
            except (Broken, KeyError, TypeError, ValueError, AttributeError):
                self.bad = True

    def points(self, key):
        return [p for p in self.d.get(key, []) if p[0] < self.t]

    def put(self, key, v):
        pts = self.points(key)
        if not pts or pts[-1][1] != v:
            pts.append([self.t, v])
        keep = [p for p in pts if p[0] >= self.t - 10 * DAY]
        self.d[key] = pts[-max(len(keep) + 1, 1):][-2000:]

    def top_day(self, key):
        """지난 하루 사이에 쓰이던 값 가운데 가장 큰 것(없으면 None)"""
        pts, cut = self.points(key), self.t - DAY
        inside = [v for t, v in pts if t >= cut]
        before = [v for t, v in pts if t < cut][-1:]
        return max(inside + before, default=None)

    def shrunk(self, key, n, pct):
        """하루 사이 pct% 넘게 줄었으면 그 앞 값. pct 0이면 하나라도 줄면"""
        top = self.top_day(key)
        self.put(key, n)
        return top if top and n < top * (1 - pct / 100) - 1e-9 else None

    def fell(self, key, n):
        """커지기만 해야 하는 수가 이제까지의 가장 큰 값보다 작으면 그 값. 되돌아올 때까지 계속 알린다"""
        top = max([v for _, v in self.points(key)], default=None)
        self.d[key] = [[self.t, max(n, top if top is not None else n)]]
        return top if top is not None and n < top else None

    def since(self, key, on):
        """on인 채로 지난 시간(초)"""
        if not on:
            self.d.pop(key, None)
            return 0
        self.d[key] = self.d.get(key, [])[:1] or [[self.t, 1]]
        return self.t - self.d[key][0][0]

    def save(self):
        if self.bad and os.path.exists(self.path):
            os.replace(self.path, self.path + '.bad')
        write(self.path, {'at': self.t, 'n': self.d}, None)


def write(p, o, indent=1):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = f'{p}.{os.getpid()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=indent)
        f.write('\n')
    os.replace(tmp, p)


# ───────────── 결과 한 칸 ─────────────
class Item:
    def __init__(self, id, name=''):
        self.id, self.name, self.at, self.found, self.saw = id, name, None, [], []

    def add(self, state, pub, detail=None):
        """pub = 공개해도 되는 한 줄, detail = 장부에만 남길 것"""
        self.found.append((state, pub, detail or pub))

    def bad(self, pub, detail=None):
        self.add(BAD, pub, detail)

    def late(self, pub, detail=None):
        self.add(LATE, pub, detail)

    def unk(self, pub, detail=None):
        self.add(UNK, pub, detail)

    def stamp(self, t):
        t = t.isoformat(timespec='minutes') if isinstance(t, dt.datetime) else t
        if t and (self.at is None or t < self.at):
            self.at = t

    def row(self):
        f = sorted(self.found, key=lambda x: -RANK[x[0]])
        more = f' 외 {len(f) - 1}건' if len(f) > 1 else ''
        return {'id': self.id, 'state': f[0][0] if f else OK, 'why': f[0][1] + more if f else '', 'at': self.at}

    def full(self):
        return {**self.row(), 'name': self.name, 'found': [{'state': s, 'why': d} for s, _, d in self.found], 'saw': self.saw}


class Ctx:
    def __init__(self, hub, ledger, now, past, prices=None, repos=None):
        self.hub, self.L, self.now, self.past, self.cal = hub, ledger, now, past, Cal(hub)
        self.prices, self.repos = prices, {'hub': hub, 'ledger': ledger, **(repos or {})}
        self.jobs = None

    def h(self, *a):
        return os.path.join(self.hub, *a)

    def l(self, *a):
        return os.path.join(self.L, *a)

    def job(self, name):
        if self.jobs is None:
            self.jobs = {j['name']: j for j in load(self.h('core', 'runner', 'jobs.json'))['jobs']}
        return self.jobs.get(name)


def need(it, o, paths, where=''):
    """칸이 모두 있나. 하나라도 빠지면 고장. 목록의 일부 항목에만 빠져도 알린다"""
    good = True
    for p in paths:
        v = pick(o, p)
        n = sum(x is MISS for x in v)
        if n:
            good = False
            it.bad(f'{where}칸 {p}이(가) 없음' + (f'({len(v)}개 가운데 {n}개)' if len(v) > 1 else ''))
    return good


def fresh(it, now, s, hours, what, dead=None, ahead=0):
    """만든 시각이 hours시간 안인가. 앞날의 시각도 틀린 것으로 본다. dead시간을 넘기면 고장. ahead는 미리 적어도 되는 시간(다음 날 호를 전날 만드는 자료)"""
    t = when(s)
    if t is None:
        it.bad(f'{what} 시각을 읽을 수 없음')
        return None
    it.stamp(t)
    old = (now - t).total_seconds() / 3600
    if old < -0.25 - ahead:
        it.bad(f'{what} 시각이 앞날로 적혀 있음')
    elif hours is not None and old > hours:
        it.add(BAD if dead and old > dead else LATE, f'{what} {old:.0f}시간 동안 새로 만들어지지 않음(기준 {hours:g}시간)')
    return t


def crc(s):
    return zlib.crc32(s.encode())


# ───────────── 추천 길 ─────────────
def stale_hours(hub):
    """허브 facts.py의 STALE을 그대로 따른다 — 그쪽이 바뀌면 여기도 바뀐다"""
    try:
        m = re.search(r'^STALE = (\{.*?\})', text_of(os.path.join(hub, 'core', 'share', 'facts.py')), re.M | re.S)
        return ast.literal_eval(m[1])
    except (Broken, TypeError, ValueError, SyntaxError):
        return STALE


def c_facts(c, it):
    d = load(c.h('core', 'share', 'facts.json'))
    if not need(it, d, ['made', 'feeds', 'facts[].kind', 'facts[].on', 'facts[].day', 'facts[].state']):
        return
    fresh(it, c.now, d['made'], None, '사실 파일')
    closes = [f for f in d['facts'] if f['kind'] == 'close']
    last = max((f['day'] for f in closes), default='')
    for k, h in stale_hours(c.hub).items():
        f = d['feeds'].get(k)
        if not isinstance(f, dict) or 'ok' not in f or 'at' not in f:
            it.bad(f'원천 {k}의 ok·at 칸이 없음')
        elif f['ok'] is not True:
            it.bad(f'원천 {k}을(를) 읽지 못함')
        elif k == 'close' and last >= c.cal.last('us', c.now, 3).isoformat():
            continue      # 쉬는 날에는 새 종가가 없어 시각이 묵어도 맞다(facts.py fresh_close)
        else:
            fresh(it, c.now, f['at'], h, f'원천 {k}이(가)')
    n = sum(f['state'] == '발표됨' and not f.get('in_at') for f in d['facts'])
    if n:
        it.bad(f'발표된 사실 {n}건에 받은 시각(in_at)이 없음')
    if not closes:
        it.bad('지수 종가 줄이 하나도 없음')
    for f in closes:
        v = f.get('v')
        if not isinstance(v, dict) or not all(num(v.get(k)) and v[k] > 0 for k in ('close', 'ma50', 'ma200')):
            it.bad(f"지수 종가가 양수가 아니거나 비었음({f['on']} {f['day']})")
            break
    top = c.past.shrunk('facts.n', len(d['facts']), 20)
    if top:
        it.bad(f"사실이 하루 사이 {top}건에서 {len(d['facts'])}건으로 줄어듦(기준 20%)")
    it.saw.append(f"사실 {len(d['facts'])}건, 마지막 종가 {last}")


def c_board(c, it):
    d = load(c.h('core', 'share', 'board.json'))
    if not need(it, d, ['made', 'apps', 'notes[].app', 'notes[].on', 'notes[].d', 'notes[].k', 'notes[].at']):
        return
    fresh(it, c.now, d['made'], 26, '게시판이')
    for a in ('pb', 'ta', 'fund', 'radar', 'stance'):
        x = d['apps'].get(a)
        if not isinstance(x, dict) or not x.get('asof') or not x.get('state'):
            it.bad(f'앱 {a}의 asof·state 칸이 비었음')
        elif x['state'] != OK:
            it.late(f'앱 {a}의 답이 정상이 아님({x["state"]})')
        mine = [n for n in d['notes'] if n['app'] == a]
        top = c.past.shrunk(f'board.{a}', len(mine), 10)
        if top:
            it.bad(f'앱 {a}의 답이 하루 사이 {top}개에서 {len(mine)}개로 줄어듦(기준 10%)')
        elif not mine:
            it.bad(f'앱 {a}의 답이 하나도 없음')
        ways = [n['d'] for n in mine if n['d'] is not None]
        if a in ('pb', 'ta', 'fund') and mine and not ways:
            it.bad(f'앱 {a}의 답에 방향이 하나도 없음')
        for w in ('up', 'mid', 'down'):
            if len(ways) >= 20 and ways.count(w) > 0.9 * len(ways):
                it.bad(f'앱 {a}의 답이 한쪽({w})으로 {ways.count(w) / len(ways):.0%} 쏠림(기준 90%)')
    odd = sum(n['d'] not in ('up', 'mid', 'down', None) for n in d['notes'])
    if odd:
        it.bad(f'방향 칸에 정해지지 않은 말이 {odd}건 있음')
    if not any(n['app'] == 'stance' and n['on'] == 'MARKET' and n['k'] for n in d['notes']):
        it.bad('대세 협의체의 답이 없음')
    it.saw.append(f"답 {len(d['notes'])}개")


def c_moves(c, it):
    d = load(c.h('core', 'share', 'moves.json'))
    if not need(it, d, ['made', 'seq', 'moves[].n', 'moves[].app', 'moves[].on', 'moves[].turn', 'moves[].at']):
        return
    a, b = fresh(it, c.now, d['made'], None, '바뀐 답 줄이'), None
    try:
        b = when(load(c.h('core', 'share', 'board.json')).get('made'))
    except (Broken, AttributeError):
        pass      # 게시판이 깨진 것은 그 칸이 알린다
    if a and b and a != b:
        it.add(LATE if a < b else BAD, f'만든 시각이 게시판과 다름(바뀐 답 {a:%m-%d %H:%M}, 게시판 {b:%m-%d %H:%M})')
    n = [m['n'] for m in d['moves']]
    if not num(d['seq']) or not all(map(num, n)):
        return it.bad('차례 번호가 숫자가 아님')
    if any(y <= x for x, y in zip(n, n[1:])):
        it.bad('차례 번호가 커지기만 해야 하는데 거꾸로 되었거나 겹침')
    if n and max(n) > d['seq']:
        it.bad('마지막 차례 번호가 seq보다 큼')
    top = c.past.fell('moves.seq', d['seq'])
    if top is not None:
        it.bad(f"seq가 {top}에서 {d['seq']}(으)로 줄어듦")
    # rule은 계산법이 바뀐 줄에만 붙는 칸. 있던 것이 하루 사이 모두 사라지면 칸 이름이 바뀐 것으로 본다
    r = sum(bool(m.get('rule')) for m in d['moves'])
    was = c.past.top_day('moves.rule')
    c.past.put('moves.rule', r)
    if was and was >= 10 and not r:
        it.bad(f'계산법이 바뀐 표시(rule)가 하루 사이 {was}줄에서 0줄이 됨')
    it.saw.append(f"seq {d['seq']}, {len(n)}줄, rule {r}줄")


def c_news(c, it):
    d = load(c.l('share', 'news.json'))
    # 기준표의 items[]는 실제 파일에서 stories[]다(items는 그 안에서 원문 번호를 담는 칸)
    keys = 'id rev on big sure checked line first_at at src'.split()
    if not need(it, d, ['made', 'feeds.*.ok', *(f'stories[].{k}' for k in keys)]):
        return
    fresh(it, c.now, d['made'], 26, '글 소식이')
    for k, f in d['feeds'].items():
        if f['ok'] is not True:
            it.late(f"원천 '{f.get('name') or k}'을(를) 다 읽지 못함", f"원천 {k}: {f.get('bad')}")
    if not d['feeds']:
        it.bad('원천이 하나도 적혀 있지 않음')
    ago = c.now - dt.timedelta(days=3)
    new = sum((when(s['first_at']) or ago) > ago for s in d['stories'])
    read = sum(f['n'] for k, f in d['feeds'].items() if k != 'judge' and f['ok'] is True and num(f.get('n')))
    if not new and read:
        it.bad('글은 들어왔는데 사흘 동안 새 이야기가 0건')
    it.saw.append(f"이야기 {len(d['stories'])}건, 사흘 안 새것 {new}건")


def bars(c, t):
    """→ {날짜: {c, a, o, lo, hi, split}}, 원천. 엔진(duel.load_bars)처럼 시세 창고 먼저, 없으면 허브 stock/data/px"""
    p = c.prices and os.path.join(c.prices, 'bars', t.replace('^', '_').replace('/', '-').replace('=', '~') + '.csv')
    if p and os.path.exists(p):
        out = {}
        for r in csv.DictReader(text_of(p).splitlines()):
            try:
                v = {k: float(r[n]) if r[n] not in ('', None) else None for k, n in (('c', 'close'), ('a', 'adjclose'), ('o', 'open'), ('lo', 'low'), ('hi', 'high'), ('split', 'split'))}
                dt.date.fromisoformat(r['date'])
            except KeyError as e:
                raise Broken(f'시세 창고에 칸 {e.args[0]}이(가) 없음')
            except (TypeError, ValueError):
                raise Broken('시세 창고에 숫자나 날짜가 아닌 값이 있음')
            out[r['date']] = v
        return out, '창고'
    p = c.h('stock', 'data', 'px', {'^GSPC': 'IDX_GSPC', 'KRW=X': 'FX_USDKRW'}.get(t, t) + '.json')
    if not os.path.exists(p):
        return {}, None
    o = load(p)
    try:
        d = dt.datetime.strptime(str(o['d0']).replace('-', ''), '%Y%m%d').date()
        out, days = {}, [0, *o['dd']]
        if len(days) != len(o['c']):
            raise Broken('날짜와 종가의 수가 다름')
        for x, v in zip(days, o['c']):
            d += dt.timedelta(days=x)
            out[d.isoformat()] = {'c': v, 'a': v}
    except (KeyError, TypeError, ValueError):
        raise Broken('종가 파일의 칸(d0·dd·c)이 다름')
    return out, '허브'


def picks(c):
    """지금 추천(계좌마다 마지막 줄)의 종목들"""
    now = {}
    for r in load_lines(c.l('wealth', 'acct', 'log.jsonl')):
        now[r['account']] = [x['t'] for x in r['rows']]
    return sorted({t for v in now.values() for t in v})


def market(t):
    return 'kr' if re.fullmatch(r'\d[0-9A-Z]{5}(\.K[SQ])?', t) else 'us'


def c_px(c, it):
    names, seen, ends = ['^GSPC', 'SPY', *(t for t in picks(c) if t != 'SPY')], 0, []
    probs = {}      # 까닭 → 종목들. 공개 쪽에는 몇 종목인지만
    for t in names:
        mk, say = market(t), lambda s, k: probs.setdefault((s, k), []).append(t)      # noqa: E731
        try:
            b, src = bars(c, t)
        except Broken as e:
            say(BAD, str(e))
            continue
        want = c.cal.last(mk, c.now, 12).isoformat()
        days = sorted(d for d in b if d <= c.now.date().isoformat())
        if not days:
            say(BAD if c.prices else UNK, '종가가 없음' if c.prices else '시세 창고를 볼 수 없음')
            continue
        seen += 1
        ends.append(days[-1])
        if days[-1] < want:
            say(LATE, f'마지막 종가가 {want}보다 앞섬')
        near = days[-200:]
        keys = ('c', 'a', 'o', 'lo', 'hi') if src == '창고' else ('c',)
        if any(not num(b[d].get(k)) for d in near[-20:] for k in keys):
            say(BAD, '종가·배당 반영 종가·시가·저가·고가 가운데 빈 칸이 있음')
        if any(num(b[d].get(k)) and b[d][k] <= 0 for d in near for k in keys):
            say(BAD, '값이 0 이하임')
            continue
        if any(num(b[d].get('lo')) and num(b[d].get('hi')) and b[d]['lo'] > b[d]['hi'] for d in near):
            say(BAD, '저가가 고가보다 높음')
        for x, y in zip(near[-11:], near[-10:]):
            r = [b[y][k] / b[x][k] - 1 for k in ('c', 'a') if num(b[x].get(k)) and num(b[y].get(k))]
            if any(abs(v) > 0.4 for v in r):
                say(BAD, '하루에 40% 넘게 움직임. 액면분할부터 확인')
                break
        # 200일선: 빠진 거래일이 없어야 한다. 갓 상장한 종목은 상장한 날부터
        end = dt.date.fromisoformat(days[-1])
        start = max(c.cal.back(end, mk, 199).isoformat(), days[0])
        gone = [d for d in c.cal.days(dt.date.fromisoformat(start), end, mk) if d not in b] if start[:4] >= min(c.cal.c[mk]['closed'])[:4] else []
        if gone:
            say(BAD, '최근 200거래일 안에 빠진 날이 있음')
        elif t in ('^GSPC', 'SPY') and len(days) < 200:
            say(BAD, '200거래일이 되지 않아 200일선을 셀 수 없음')
    for (s, k), ts in probs.items():
        idx = [t for t in ts if t in ('^GSPC', 'SPY')]
        who = '·'.join(idx + ([f'추천 종목 {len(ts) - len(idx)}개'] if len(ts) > len(idx) else []))
        it.add(s, f'{who}: {k}', f"{', '.join(ts)}: {k}")
    it.stamp(min(ends, default=None))
    it.saw.append(f'{seen}/{len(names)}종목, 자료는 {"시세 창고" if c.prices else "허브 stock/data/px(종가만)"}')


def c_fx(c, it):
    b, src = bars(c, 'KRW=X')
    days = sorted(b)
    if not days:
        return it.bad('환율이 비었음') if c.prices else it.unk('환율을 볼 수 없음')
    it.stamp(days[-1])
    want = c.cal.last('us', c.now, 12).isoformat()
    if days[-1] < want:
        it.late(f'마지막 환율이 {days[-1]}. {want} 것이 있어야 함')
    v = [b[d]['c'] for d in days[-6:]]
    if not all(num(x) and x > 0 for x in v):
        return it.bad('환율에 빈 칸이나 0 이하 값이 있음')
    if not all(1000 <= x <= 1800 for x in v):
        it.bad('환율이 1,000~1,800원 밖임')
    if any(abs(y / x - 1) > 0.03 for x, y in zip(v, v[1:])):
        it.bad('환율이 하루에 3% 넘게 움직임')
    it.saw.append(f'{days[-1]} {v[-1]:,.2f}원({src})')


def c_sp500(c, it):
    d, x = load(c.h('core', 'data', 'index_members.json')), load(c.h('core', 'pb', 'sp500.json'))
    if not need(it, d, ['sp500', 'sp500_asof']) or not need(it, x, ['checked', 'changes[].date', 'changes[].in', 'changes[].out'], '덧붙인 명단: '):
        return
    t, names = max(d['sp500_asof'], x['checked']), set(d['sp500'])
    for ch in x['changes']:
        if ch['date'] >= d['sp500_asof']:
            names = names - set(ch['out']) | set(ch['in'])
    it.stamp(t)
    if (when(t) or c.now) + dt.timedelta(days=8) <= c.now:
        it.late(f'명단을 확인한 날이 {t}. 일주일을 넘김')
    if not 480 <= len(names) <= 520:
        it.bad(f'명단이 {len(names)}개(기준 480~520개)')
    odd = [n for n in names if not isinstance(n, str) or not re.fullmatch(r'[A-Z]{1,5}(-[A-Z])?', n)]
    if odd:
        it.bad(f'티커 표기가 다른 것이 {len(odd)}개(하이픈 표기여야 함)')
    now = sorted(crc(str(n)) for n in names)
    old = [v for s, v in c.past.points('sp500.set') if s >= c.past.t - DAY] or [v for _, v in c.past.points('sp500.set')][-1:]
    before = [v for s, v in c.past.points('sp500.set') if s < c.past.t - DAY][-1:]
    gap = max((len(set(o) ^ set(now)) / 2 for o in old + before), default=0)
    c.past.put('sp500.set', now)
    if gap > 5:
        it.bad(f'명단이 하루에 {gap:.0f}개 바뀜(기준 5개)')
    it.saw.append(f'{len(names)}개, 확인한 날 {t}')


def c_holdings(c, it):
    d = load(c.l('wealth', 'db', 'holdings.json'))
    if not need(it, d, ['accounts', 'accounts.*.holdings', 'accounts.*.cash', 'accounts.*.updated']):
        return
    acc = d['accounts']
    if len(acc) != 9:
        it.bad('계좌 수가 9개가 아님', f'계좌 {len(acc)}개')
    if not need(it, d, ['accounts.*.holdings[].ticker', 'accounts.*.holdings[].qty']):
        return
    q = [(a, h) for a, x in acc.items() for h in x['holdings']]
    if any(not num(h['qty']) or h['qty'] < 0 for _, h in q):
        it.bad('수량이 음수이거나 숫자가 아닌 줄이 있음', '; '.join(f"{a} {h['ticker']} {h['qty']}" for a, h in q if not num(h['qty']) or h['qty'] < 0))
    if any(not isinstance(x['cash'], dict) or any(not num(v) for v in x['cash'].values()) for x in acc.values()):
        it.bad('현금 칸이 숫자가 아님')
    void = [a for a, x in acc.items() if not x['holdings'] and not x['cash']]
    if len(void) > 3:
        it.bad('종목도 현금도 없는 계좌가 셋을 넘음', f"빈 계좌 {', '.join(void)}")
    it.stamp(max((when(x['updated']) for x in acc.values() if when(x['updated'])), default=None))


def c_pledge(c, it):
    d = load(c.l('wealth', 'turn', 'pledge_state.json'))
    if not need(it, d, ['v', 'at', 'rows[].id', 'rows[].ticker', 'rows[].accounts', 'rows[].ok', 'bad', 'hits']):
        return
    if d['v'] != 2:
        it.bad('판 번호가 2가 아니라 엔진이 읽지 않음')
    fresh(it, c.now, d['at'], 3, '약정을 잰 결과가')
    if not isinstance(d['bad'], list):
        it.bad('bad 칸이 목록이 아님')
    top = c.past.shrunk('pledge.rows', len(d['rows']), 0)
    if top:
        it.bad('재는 약정의 수가 앞 회차보다 줄어듦', f"약정 {top}개 → {len(d['rows'])}개")
    if not d['rows']:
        it.bad('재는 약정이 하나도 없음')


def c_hits(c, it):
    p, want = c.l('wealth', 'turn', 'pledge_hits.jsonl'), 0
    try:
        want = load(c.l('wealth', 'turn', 'pledge_state.json')).get('hits') or 0
    except (Broken, AttributeError):
        pass      # 상태 파일이 깨진 것은 그 칸이 알린다
    rows = load_lines(p) if os.path.exists(p) else []
    need(it, rows, [f'[].{k}' for k in ('hit', 'id', 'at', 'ticker', 'accounts')])
    top = max(c.past.fell('pledge.hits', len(rows)) or 0, want if num(want) else 0)
    if len(rows) < top:
        it.bad('닿은 기록의 줄이 줄어듦. 덧붙이기만 해야 하는 파일', f'{top}줄 → {len(rows)}줄')
    if rows:
        it.stamp(when(rows[-1].get('at')) if isinstance(rows[-1], dict) else None)
    it.saw.append(f'{len(rows)}줄' + ('' if os.path.exists(p) else '(닿은 일이 없어 파일이 아직 없음)'))


def c_purpose(c, it):
    d, g = load(c.l('wealth', 'acct', 'purpose.json')), load(c.l('wealth', 'acct', 'goals.json'))
    need(it, d, ['accounts', 'accounts.*.kind', 'accounts.*.line', 'accounts.*.items'], '목적: ')
    if isinstance(d, dict) and isinstance(d.get('accounts'), dict) and len(d['accounts']) != 9:
        it.bad('목적이 적힌 계좌가 9개가 아님')
    need(it, g, ['made', 'plan'], '목표: ')


def digest(o):
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]


def c_log(c, it):
    rows, prev = load_lines(c.l('wealth', 'acct', 'log.jsonl')), ''
    if not need(it, rows, [f'[].{k}' for k in ('n', 'id', 'account', 'logged', 'rows', 'prev', 'sha', 'jsha')]):
        return
    for i, r in enumerate(rows):
        if r['prev'] != prev or r['n'] != i + 1 or r['sha'] != digest({k: v for k, v in r.items() if k != 'sha'}):
            it.bad('추천 기록의 지문이 맞지 않음. 고쳐졌거나 빠진 줄이 있음', f'{i + 1}번째 줄부터 지문이 어긋남')
            break
        prev = r['sha']
    lost = []
    for r in rows:
        try:
            ok = digest(load(c.l('wealth', 'acct', 'judged', r['id'] + '.json'))) == r['jsha']
        except Broken:
            ok = False
        if not ok:
            lost.append(r['id'])
    if lost:
        it.bad('추천에 붙은 판단 파일이 없거나 지문이 다름', ', '.join(lost))
    top = c.past.fell('acct.log', len(rows))
    if top is not None:
        it.bad('추천 기록의 줄이 줄어듦. 덧붙이기만 해야 하는 파일', f'{top}줄 → {len(rows)}줄')
    it.stamp(when(rows[-1]['logged']) if rows else None)


def c_engine(c, it):
    s, v = load(c.l('wealth', 'acct', 'status.json')), load(c.l('wealth', 'acct', 'view.json'))
    if need(it, s, ['at', 'bad', 'ran'], '상태: '):
        fresh(it, c.now, s['at'], 2, '엔진이', dead=5)
        if not isinstance(s['bad'], list):
            return it.bad('상태의 bad 칸이 목록이 아님')
        # 숫자(건수·날짜)만 다른 글은 같은 글로 본다
        now = {f"bad.{crc(re.sub(r'[0-9]+', '#', str(b)))}": str(b) for b in s['bad']}
        old = [b for k, b in now.items() if c.past.since(k, True) > DAY]
        for k in [k for k in c.past.d if k.startswith('bad.') and k not in now]:
            c.past.since(k, False)
        if old:
            it.bad(f'엔진이 같은 문제를 하루 넘게 알리고 있음({len(old)}건). 사람이 볼 일', '; '.join(old))
        it.saw.append(f"엔진이 적은 문제 {len(s['bad'])}건")
    if need(it, v, ['made', 'accounts', 'accounts.*.rec', 'accounts.*.gap'], '화면: '):
        fresh(it, c.now, v['made'], 2, '화면 자료가', dead=5)
        if len(v['accounts']) != 9:
            it.bad('화면의 계좌가 9개가 아님')


def answer_of(j):
    """답 파일에서 {sha, accounts}. 통로에 따라 result·data 안에 글로 들어 있기도 하다(엔진 acct_watch.answer와 같음)"""
    for box in ('result', 'data'):
        if isinstance(j, dict) and box in j and not j.get('accounts'):
            x = j[box]
            if isinstance(x, str):
                m = re.search(r'\{.*\}', x, re.S)
                try:
                    x = json.loads(m[0]) if m else None
                except ValueError:
                    x = None
            j = x if isinstance(x, dict) else j
    return j if isinstance(j, dict) else {}


def c_council(c, it):
    n = 0
    for p in sorted(glob.glob(c.l('wealth', 'acct', 'meet', '*', 'ask.json'))):
        if os.path.exists(os.path.join(os.path.dirname(p), 'applied.json')):
            continue
        n += 1
        m = load(p)
        if not need(it, m, ['key', 'at', 'sha', 'ids', 'asked', 'accounts'], '열린 회의: '):
            continue
        for who, rid in m['ids'].items():
            t, q = when(m['asked'].get(who)), c.l('wealth', 'council-out', f'{rid}.{who}.json')
            if t is None:
                it.bad('물은 시각을 읽을 수 없음')
            elif not os.path.exists(q):
                h = (c.now - t).total_seconds() / 3600
                if h > 8:
                    it.bad(f'물은 지 {h:.0f}시간이 지나도 답이 없음(기준 8시간)', f"{m['key']} {who}: {h:.0f}시간")
                elif h > 4:
                    it.late(f'물은 지 {h:.0f}시간째 답을 기다림(4시간이면 다시 물음)')
            else:
                a = answer_of(load(q))
                if a.get('sha') != m['sha'] or not isinstance(a.get('accounts'), list):
                    it.bad('답의 지문이 보낸 것과 다르거나 답의 모양이 다름', f"{m['key']} {who}")
    it.saw.append(f'열린 회의 {n}개')


ACCT = [
    ('acct.facts', '사실(실적·발표·종가)', c_facts), ('acct.board', '앱끼리 나누는 게시판', c_board), ('acct.moves', '바뀐 답', c_moves),
    ('acct.news', '글에서 나온 소식', c_news), ('acct.px', '추천 종목과 지수의 종가', c_px), ('acct.fx', '원·달러 환율', c_fx),
    ('acct.sp500', 'S&P 500 명단', c_sp500), ('acct.holdings', '보유 장부', c_holdings), ('acct.pledge', '산 이유를 잰 결과', c_pledge),
    ('acct.hits', '산 이유가 깨진 기록', c_hits), ('acct.purpose', '계좌 목적과 목표', c_purpose), ('acct.log', '추천 기록', c_log),
    ('acct.engine', '추천 엔진', c_engine), ('acct.council', '회의에 물은 것과 답', c_council),
]


# ───────────── 나머지 노선(criteria.json) ─────────────
def c_file(c, it, f, key):
    base, secret = f['path'], f['repo'] == 'ledger'
    root = c.repos.get(f['repo'])
    if not root or not os.path.isdir(root):
        return it.unk(f"{f['repo']} 저장소를 볼 수 없음({base})")
    hits = sorted(glob.glob(os.path.join(root, base)))
    if not hits:
        return it.unk(f'{base}이(가) 이 기기에 없음') if f['repo'] == 'server' else it.bad(f'{base}: 파일이 없음')
    p, sub = hits[-1], Item(it.id)
    try:
        file_rules(c, sub, f, key, p)
    except Broken as e:
        sub.bad(str(e))
    for s, pub, det in sub.found:
        it.add(s, f'{base}: ' + (re.sub(r'\([^()]*\)|\d[\d,.]*(?=개|건|줄)', '', pub) if secret else pub), f'{base}: {det}')
    it.stamp(sub.at)
    it.saw += [f'{base}: {x}' for x in sub.saw]


def file_rules(c, it, f, key, p):
    how = f.get('how', 'json')
    if how == 'jsonl':
        o = load_lines(p)
        head = o[-1] if o else {}
        if not o:
            it.bad('줄이 하나도 없음')
    elif how == 'json' or p.endswith('.json'):      # 확장자가 달라도 how가 json이면 JSON으로 읽는다(clean.done)
        o = head = load(p)
    elif os.path.isdir(p):
        o = head = {}
    else:
        o = head = text_of(p)
        if not o.strip():
            it.bad('빈 파일임')
    each = '[].' if how == 'jsonl' else ''      # 줄 파일의 칸은 줄마다 있어야 한다
    need(it, o, [each + x for x in f.get('fields') or []])
    # 시각
    s = None
    if f.get('time') == '@name':
        m = re.findall(r'(20\d\d)-?(\d\d)-?(\d\d)', os.path.basename(p))
        s = '-'.join(m[-1]) if m else None
    elif f.get('time'):
        v = [x for x in pick(head, f['time']) if x is not MISS and x is not None]
        s = max(map(str, v)) if v else None
        s = f'{s[:4]}-{s[4:6]}-{s[6:]}' if s and re.fullmatch(r'20\d{6}', s) else s
    if f.get('time') and s is None:
        it.bad(f"시각 칸 {f['time']}이(가) 없음")
    elif f.get('time'):
        clock(c, it, f, s)
    # 건수
    n = f.get('count')
    if n:
        v = o if n['path'] == '@lines' else pick(o, n['path'])[0] if '[]' not in n['path'] else [x for x in pick(o, n['path']) if x is not MISS]
        if v is MISS or not isinstance(v, (list, dict, str)):
            it.bad(f"건수를 셀 칸 {n['path']}이(가) 없음")
        else:
            k = len(v)
            what = {'@lines': '줄 수', '': '항목'}.get(n['path'], n['path'])
            if n.get('min') is not None and k < n['min']:
                it.bad(f"{what}이(가) {k}개(적어도 {n['min']}개)")
            if n.get('max') is not None and k > n['max']:
                it.bad(f"{what}이(가) {k}개(많아도 {n['max']}개)")
            if n.get('drop_pct') is not None:
                name = f"{key}#{n['path']}"
                top = c.past.fell(f'{name}#{os.path.basename(p)}', k) if n['path'] == '@lines' and not n['drop_pct'] else c.past.shrunk(name, k, n['drop_pct'])
                if top:
                    it.bad(f"{what}이(가) {top}개에서 {k}개로 줄어듦(기준 {n['drop_pct']}%)")
            it.saw.append(f"{what} {k}개")
    # 값
    for r in f.get('ranges') or []:
        v = [x for x in pick(o, each + r['path']) if x is not MISS and x is not None]
        lo, hi = r.get('min', float('-inf')), r.get('max', float('inf'))
        out = [x for x in v if not num(x) or not lo <= x <= hi]
        if out:
            it.bad(f"{r['path']} 값 {len(out)}개가 {r.get('min', '')}~{r.get('max', '')} 밖임", f"{r['path']} 범위 밖: {str(out[:5])[:120]}")
    # 정해진 말만 있어야 하는 칸
    for r in f.get('values') or []:
        v = pick(o, each + r['path'])
        odd = [x for x in v if x is MISS or ('in' in r and x not in r['in']) or ('not_start' in r and str(x).startswith(tuple(r['not_start'])))]
        if odd:
            it.add(r.get('state', BAD), f"{r.get('why') or r['path'] + '에 정해지지 않은 값이 있음'}({len(odd)}개)", f"{r['path']}: {[None if x is MISS else x for x in odd[:5]]}")


def clock(c, it, f, s):
    kind = f.get('time_kind', 'at')
    if kind in ('asof_us', 'asof_kr'):
        mk = kind[-2:]
        if when(s) is None:
            return it.bad(f"자료 날짜 {f['time']}을(를) 읽을 수 없음")
        it.stamp(s[:10])
        want = c.cal.back(c.cal.last(mk, c.now, 12), mk, f.get('late_days') or 0).isoformat()
        if s[:10] < want:
            it.late(f'자료 날짜가 {s[:10]}. {want} 뒤의 것이어야 함')
        elif s[:10] > c.now.date().isoformat():
            it.bad(f'자료 날짜가 앞날({s[:10]})')
        return
    hours = f.get('max_h')
    if hours is None and f.get('job'):
        j = c.job(f['job'])
        if not j:
            return it.unk(f"작업표에 {f['job']}이(가) 없어 늦었는지 모름")
        if j.get('enabled') is False:
            return it.unk(f"작업 {f['job']}이(가) 꺼져 있음")
        t, due = when(s), last_fire(j.get('cron'), c.now - dt.timedelta(minutes=f.get('grace_min') or 120),
                                      (lambda d: c.cal.open(d - dt.timedelta(days=1), 'us')) if f.get('after_us') else lambda d: True)
        fresh(it, c.now, s, None, '자료')
        if due is None:
            it.unk(f"작업 {f['job']}의 예정 시각을 셀 수 없음")
        elif t and (t.date() < due.date() if kind == 'date' else t < due):
            it.late(f"{f['job']}이(가) {due:%m-%d %H:%M}에 돌았어야 하는데 자료는 {t:%m-%d %H:%M} 것임")
        return
    if kind == 'date' and hours is not None:
        hours += 24      # 날짜만 있으면 그날이 끝난 때부터 센다
    fresh(it, c.now, s, hours, '자료가', ahead=f.get('ahead_h') or 0)


# ───────────── 한 회차 ─────────────
def guard(it, fn, *a):
    try:
        fn(*a)
    except Broken as e:
        it.bad(str(e))
    except Exception as e:      # 모양이 달라 검사가 멈춘 것도 알려야 할 고장이다
        it.bad(f'모양이 달라 검사하다 멈춤({type(e).__name__})', f'{type(e).__name__}: {e}')


def secrets(c):
    """공개 줄에 나오면 안 되는 말: 보유·추천·약정 종목과 계좌 이름"""
    out = set()
    try:
        for a, x in load(c.l('wealth', 'db', 'holdings.json'))['accounts'].items():
            out |= {a} | {str(h.get(k)) for h in x['holdings'] for k in ('ticker', 'name') if h.get(k)}
    except Exception:
        pass
    try:
        out |= set(picks(c))
    except Exception:
        pass
    return out - {'SPY'}


def scrub(row, words):
    if any(re.search(rf'(?<![A-Za-z0-9&]){re.escape(w)}(?![A-Za-z0-9&])', row['why']) for w in words):
        row['why'] = '공개하지 않을 말이 섞여 가림. 까닭은 장부의 상세에 있음'
    return row


def run(hub, ledger, out, now=None, prices=None, repos=None, criteria=None, detail=None):
    now = now or dt.datetime.now(KST)
    t0, past, items = time.time(), Past(os.path.join(out, 'last.json'), now), []
    me = Item('check', '이 검사')
    if past.bad:
        me.bad('앞 회차 숫자(last.json)가 깨져 처음부터 다시 견줌')
    c = Ctx(hub, ledger, now, past, prices, repos)
    for id, name, fn in ACCT:
        it = Item(id, name)
        guard(it, fn, c, it)
        items.append(it)
    whole = Item('acct', '계좌별 추천')
    for it in items:
        r = it.row()
        if r['state'] != OK:
            whole.add(r['state'], f"{it.name}: {r['why']}")
    whole.stamp(next(i for i in items if i.id == 'acct.engine').at)
    items.append(whole)
    try:
        crit = load(criteria or os.path.join(HERE, 'criteria.json'))['items']
    except (Broken, KeyError, TypeError) as e:
        crit = []
        me.bad(f'criteria.json을 읽지 못함({e})')
    for x in crit:
        it = Item(x['id'], x.get('name', ''))
        for i, f in enumerate(x.get('files') or []):
            guard(it, c_file, c, it, f, f"{x['id']}.{f.get('path')}")
        if not x.get('files'):
            it.unk('정상 기준을 아직 정하지 못함')
        it.saw += [f'기준 없음: {u}' for u in x.get('unknown') or []]
        items.append(it)
    items.append(me)
    words = secrets(c)
    rows = [scrub(i.row(), words) for i in items]
    count = {s: sum(r['state'] == s for r in rows) for s in (BAD, LATE, UNK, OK)}
    stamp = now.isoformat(timespec='seconds')
    past.save()
    write(os.path.join(out, 'normal.json'), {'v': 1, 'made': stamp, 'count': count, 'rows': rows})
    if detail:
        write(detail, {'v': 1, 'made': stamp, 'took_s': round(time.time() - t0, 1), 'count': count, 'rows': [i.full() for i in items]})
    return rows


def main():
    ap = argparse.ArgumentParser(description='금융 자료 정상 검사(읽기만)')
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--hub', required=True)
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--prices', help='시세 창고. 없으면 PRICE_POOL_DIR → $RUNNER_ROOT/data/prices → /srv/seoks/data/prices')
    ap.add_argument('--repo', action='append', default=[], metavar='이름=폴더', help='top100·seoks·guru13f·server')
    ap.add_argument('--criteria')
    ap.add_argument('--detail')
    ap.add_argument('--no-detail', action='store_true')
    ap.add_argument('--now', help='시험용 시각')
    a = ap.parse_args()
    root = os.environ.get('RUNNER_ROOT')
    prices = next((p for p in (a.prices, os.environ.get('PRICE_POOL_DIR'), root and os.path.join(root, 'data', 'prices'), '/srv/seoks/data/prices') if p and os.path.isdir(p)), None)
    now = when(a.now) if a.now else None
    if a.now and not now:
        ap.error('--now를 읽을 수 없음')
    repos = dict(r.split('=', 1) for r in a.repo)
    detail = None if a.no_detail else a.detail or os.path.join(a.ledger, 'finance-map', 'health', 'detail.json')
    rows = run(a.hub, a.ledger, a.out, now, prices, repos, a.criteria, detail)
    for r in rows:
        if r['state'] != OK:
            print(f"{r['state']}  {r['id']}  {r['why']}")
    print(', '.join(f'{s} {sum(r["state"] == s for r in rows)}' for s in (BAD, LATE, UNK, OK)))


if __name__ == '__main__':
    sys.exit(main())
