#!/usr/bin/env python3
"""모든 앱이 같은 자리에서 같은 값으로 읽는 사실 파일(facts.json). 실적 발표·매크로 발표·지수 종가만 담고 의견은 담지 않는다. 규칙은 README.md.

  facts.py collect [--ledger L]     원천마다 새로 모은다. 한 원천이 막혀도 나머지는 모으고, 막힌 원천은 feeds에 남는다
  facts.py due                      지금 모을 일이 없으면 끝 코드 0(서버 skip_if용), 있으면 1
  facts.py show [이름 앞부분…]
  facts.py tell [티커…] [--as 앱]   글이나 판단을 쓰기 전에 볼 사실과 일정(의견 없음). --as를 주면 받은 기록이 남는다

사실 하나 = id(바뀌지 않는 이름) · kind · on · day(현지 날짜) · at(예정 시각, 한국) · state · v(값) · prev(직전 값) · est(예상, 없으면 null)
          · known_at(어느 원천이든 우리가 처음 안 시각) · in_at(이 파일에 들어온 시각) · srcs(원천마다 안 시각) · got(앱마다 받은 증거를 처음 본 시각) · differs(원천끼리 어긋난 값)
          · n(차례 번호, 새로 들어오거나 고쳐질 때마다 커짐) · rev(몇 번째 판) · in_first(처음 들어온 시각) · eps_basis(eps_adj가 회사 발표인지 실적표 값인지)
state = 예정 · 발표됨 · 늦음(나왔어야 하는데 값이 없음). 못 읽은 것은 feeds[원천].ok=false로 따로 남겨 '일이 없음'과 섞이지 않게 한다."""
import argparse
import datetime as dt
import glob
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(HUB, 'core/data')]
from givers import KST, NY, READERS, TAKERS, load, until  # noqa: E402

ACTUAL, WAIT, LATE = '발표됨', '예정', '늦음'
MACRO = {'cpi': 'CPI', 'pce': 'PCE', 'jobs': '고용', 'fomc': 'FOMC'}
MACRO_LATE = 2                                # 발표 예정 시각 뒤 이만큼(시간) 지나도 값이 없으면 늦음
SAME, NEAR = 10, 45                            # 같은 회사의 발표가 열흘 안에 둘 있으면 같은 발표로 본다. 분기 이름까지 같으면 45일까지
SLOW = {'macro': 2, 'earn': 2}                # 발표(매크로)나 보도자료를 받은 때(실적)부터 이 파일에 들어오기까지 이만큼(시간)을 넘기면 늦은 것으로 남긴다
BATCH = 150                                   # 한 번에 넘기는 사실 수. 넘는 몫은 다음에 이어서 준다
BORN = '2026-12-24T14:00:00+09:00'            # 이보다 앞선 사실에는 늦음과 안 받음을 묻지 않는다
KEEP = {'earn': 100, 'macro': 100, 'close': 14}          # 지난 사실을 남기는 날 수
INDEX = {'SPX': '^GSPC', 'NDX': '^NDX'}
# 원천이 이만큼(시간) 새로 읽히지 않으면 묵은 것으로 본다. 금요일 저녁에서 일요일 저녁까지 쉬는 원천이 있다
STALE = {'calendar': 40, 'radar': 30, 'press': 30, 'macro': 30, 'fed': 30, 'close': 30}


def kst(day, hm):
    return dt.datetime.fromisoformat(f'{day}T{hm}').replace(tzinfo=NY).astimezone(KST).isoformat(timespec='minutes')


def when(s):
    t = dt.datetime.fromisoformat(str(s).replace(' KST', '+09:00').replace(' ', 'T').replace('Z', '+00:00'))
    return t if t.tzinfo else t.replace(tzinfo=KST)


def iso(t):
    return t.astimezone(KST).isoformat(timespec='seconds')


def gap(a, b):
    return (dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days


def num(s):
    """'$63.61 billion' → 63610(백만 달러). 달러 표시에 바로 붙은 금액만 읽는다. 단위나 돈의 종류를 모르면 어림하지 않고 비운다"""
    n, u = r'(-?[\d,]*\.?\d+)', r'\s*(trillion|billion|million|bn|mn|[bBmM])\b'
    for how in (r'(?<![A-Za-z])(?:US)?\$\s*' + n + u, r'\bUSD\s*' + n + u, n + u + r'\s*(?:USD|U\.?S\.? dollars?)'):
        m = re.search(how, str(s or ''), re.I)
        if m:
            return round(float(m[1].replace(',', '')) * {'t': 1e6, 'b': 1000, 'm': 1}[m[2][0].lower()], 3)
    return None


# ── 실적 ──
def universe(hub):
    """다루는 회사. 공개된 앱 화면에 있는 회사 전부이고, 앱이 그 회사를 좋게 보는지, 누가 가졌는지와는 상관없다"""
    ta = load(hub, 'ta/data/index.json') or {'cols': ['t'], 'rows': []}
    out = {n['on'] for n in (load(hub, 'core/share/board.json') or {}).get('notes', [])} | {r[ta['cols'].index('t')] for r in ta['rows']}
    for path, key, col in (('radar/latest.json', 'items', 't'), ('chart/data/index.json', 'list', 't'), ('fund/list.json', 'rows', 'ticker'), ('pb/board.json', 'rows', 't')):
        out |= {r.get(col) for r in (load(hub, path) or {}).get(key) or []}
    return {t for t in out if re.fullmatch(r'[A-Z][A-Z0-9.\-]{0,6}', t or '')} - {'MARKET'}


RANK = ('press', 'radar', 'finnhub')          # 값이 갈리면 회사 보도자료, 레이더, 공용 실적표 차례로 쓴다


def real(x):
    """진짜 숫자만 받는다. '-' 같은 글자가 섞이면 그 줄을 버리게 멈춘다"""
    if x is None or isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e15:
        return x
    raise ValueError(f'숫자가 아님: {str(x)[:20]}')


def soft(x):
    """보도자료 칸은 글에서 뽑은 것이라 숫자로 읽히는 것만 쓰고 아니면 비운다"""
    try:
        return real(float(x) if isinstance(x, str) else x)
    except ValueError:
        return None


def learn(f, src, at, v):
    """한 원천에서 배운 값을 원천별로 적어 둔다. 그 원천이 뒤에 고치면 새 값으로 바뀐다"""
    v = {k: real(x) for k, x in v.items() if x is not None}
    had = (f.get('by') or {}).get(src)
    v = {**(had or {}), **v}                                         # 나중 자료에 없는 칸은 앞서 받은 값을 둔다
    if had is not None and had != v:
        if when(at) < when((f.get('ats') or {}).get(src) or f['srcs'][src]):
            return                                                   # 직접 물어 받은 새 값을, 아직 안 바뀐 옛 표로 되돌리지 않는다
        f.setdefault('ats', {})[src] = at
    if v or src != 'finnhub':                                        # 보도자료나 어닝콜은 숫자를 못 뽑았어도 나온 것 자체가 사실이다
        f.setdefault('srcs', {}).setdefault(src, at)
        f.setdefault('by', {})[src] = v
        f['state'] = ACTUAL


def settle(f):
    """원천별 값을 하나로 모은다. 1% 넘게 다른 값은 지우지 않고 어긋남으로 남긴다.
    실적표의 주당순이익은 대개 조정 기준이지만 회사마다 확인된 것은 아니라, 보도자료와 달라도 어긋남으로 세지 않고 기준을 적어 둔다"""
    f['v'], f['differs'] = {}, []
    for src in RANK:
        for k, x in (f.get('by') or {}).get(src, {}).items():
            if k not in f['v']:
                f['v'][k] = x
                if k == 'eps_adj':
                    f['eps_basis'] = '회사 발표' if src == 'press' else '실적표'
            elif isinstance(x, (int, float)) and (k, src) != ('eps_adj', 'finnhub') and abs(f['v'][k] - x) > max(.01 * abs(f['v'][k]), .0051 if k.startswith('eps') else .051):
                f['differs'].append({'k': k, 'src': src, 'v': x, 'kept': f['v'][k]})
    f['known_at'] = min(f['srcs'].values(), key=when)


def bare(f):
    """나온 것은 알지만 매출도 주당순이익도 아직 없는 실적"""
    v = f.get('v') or {}
    return not any(v.get(k) is not None for k in ('revenue', 'eps_adj', 'eps_gaap'))


def find(out, t, day, q=None, src=None, told=False):
    """같은 발표를 찾는다. 열흘 안이면 분기 이름이 달라도 같은 발표(원천마다 회계 연도를 다르게 센다), 열흘 밖이면 분기가 같을 때만.
    한 원천이 두 분기를 따로 적었고 앞의 것이 이미 나왔으면 날짜가 가까워도 합치지 않는다"""
    mine, away = [f for f in out.values() if f['on'] == t], lambda f: abs(gap(f['day'], day))
    same = [f for f in mine if q and f.get('q') == q and (away(f) <= NEAR or f.get('q_src') == src and f['state'] != ACTUAL)]
    close = [f for f in mine if away(f) <= SAME and not (q and f.get('q') and f['q'] != q and f.get('q_src') == src and f['state'] == ACTUAL and told)]
    return min(same or close, key=away, default=None)


def add(out, t, day, q=None):
    """새 사건. 이름은 분기로 짓고, 분기를 모르거나 그 이름을 다른 발표가 쓰고 있으면 날짜로 짓는다"""
    i = next(i for i in (f'earn:{t}:{x}' for x in (q, day[:7], day) if x) if i not in out)
    out[i] = {'id': i, 'kind': 'earn', 'on': t, 'day': day, 'state': WAIT, 'v': None}
    return out[i]


def earnings(hub, had, ledger, now, fh=None):
    """{id: 사실}, {원천: 상태}. had는 앞서 모은 실적 사실"""
    uni, feeds, seen, skip = universe(hub), {}, set(), []
    out = {k: json.loads(json.dumps(f)) for k, f in had.items()}
    for f in out.values():
        m = re.fullmatch(r'\d{4}Q\d', f['id'].rsplit(':', 1)[-1])
        if m and not f.get('q'):
            f.update(q=m[0], q_src='finnhub' if f['state'] != ACTUAL or 'finnhub' in f.get('srcs', {}) else 'radar')

    def mark(f, q, src):
        if q and not f.get('q'):
            f.update(q=q, q_src=src)
        seen.add(f['id'])

    def table(d, r):
        t = r['symbol']
        if t not in uni or not r['date'] or gap(r['date'], now) > KEEP['earn']:
            return
        q, told = f"{r['year']}Q{r['quarter']}" if r.get('year') and r.get('quarter') else None, r.get('epsActual') is not None or bool(r.get('revenueActual'))
        f = find(out, t, r['date'], q, 'finnhub', told) or add(out, t, r['date'], q)
        mark(f, q, 'finnhub')
        if told and 'press' not in f.get('srcs', {}):
            f['day'] = r['date']                                     # 나온 날이 예정일과 다르면 나온 날로 적는다. 보도자료가 있으면 그 날짜가 먼저다
        if f['day'] != r['date'] and f['state'] != ACTUAL:
            f['moved'], f['day'] = f['day'], r['date']               # 발표일이 옮겨져도 이름은 그대로 둔다
        if r.get('hour') or 'hour' not in f:
            f['hour'] = {'bmo': '장 전', 'amc': '장 뒤', 'dmh': '장중'}.get(r.get('hour'), '')
        est = {'eps_adj': real(r.get('epsEstimate')), 'revenue': round(real(r['revenueEstimate']) / 1e6, 1) if r.get('revenueEstimate') else None}
        if f['state'] != ACTUAL and any(x is not None for x in est.values()):
            f['est'] = est
        if told:
            learn(f, 'finnhub', iso(when(d['at'])), {'eps_adj': r.get('epsActual'), 'revenue': round(real(r['revenueActual']) / 1e6, 1) if r.get('revenueActual') else None})

    def paper(t, day, d):
        k = d.get('key') or {}
        eps = k.get('eps') if isinstance(k.get('eps'), dict) else {}
        f = find(out, t, day) or add(out, t, day)
        learn(f, 'press', iso(when(d['got_at'])), {'revenue': num(k.get('revenue')), 'eps_gaap': soft(eps.get('gaap')), 'eps_adj': soft(eps.get('non_gaap')), 'rev_yoy': soft(k.get('revenue_yoy_pct'))})
        f['url'], f['day'] = d.get('url'), day
        mark(f, None, 'press')

    def call(r):
        if r['t'] not in uni or gap(r['call_date'], now) > KEEP['earn']:
            return
        q = (r.get('fq') or '').replace('FY', '')
        q = q if re.fullmatch(r'\d{4}Q\d', q) else None
        f, n = find(out, r['t'], r['call_date'], q, 'radar', True) or add(out, r['t'], r['call_date'], q), r.get('numbers') or {}
        if f['state'] != ACTUAL:
            f['day'] = r['call_date']
        if n.get('period_end'):
            f['period'] = n['period_end']
        learn(f, 'radar', iso(when(r['made_at'])) if r.get('made_at') else (f.get('srcs') or {}).get('radar') or now, {'revenue': n.get('revenue'), 'eps_gaap': n.get('eps'), 'rev_yoy': n.get('rev_yoy'), 'gm': n.get('gm'), 'op_margin': n.get('op_margin')})
        f['guide'] = [{'item': g['item'], 'value': g.get('value'), 'vs_prev': g.get('vs_prev')} for g in r.get('guide') or [] if g.get('item')][:4]
        mark(f, q, 'radar')

    def safe(do, *a):
        keep = json.dumps(out)
        try:
            do(*a)
        except (KeyError, TypeError, ValueError, AttributeError) as e:      # 한 줄이 깨져도 그 줄만 버린다
            out.clear()
            out.update(json.loads(keep))
            skip.append(f'{do.__name__} {type(e).__name__}')
    files = [load(hub, 'core/data', n) for n in ('earnings_season.json', 'earnings_cal_ahead.json', 'earnings_cal.json')]
    cal = files[2]
    need, done = {'symbol', 'date', 'quarter', 'year'}, {'epsActual', 'revenueActual'}
    shaped = lambda d: bool(d) and bool(d.get('at')) and need | (set() if d is files[1] else done) <= set(d.get('cols') or ()) and isinstance(d.get('rows'), list)  # noqa: E731 앞날 표(files[1])에는 나온 값 칸이 없다
    for d in sorted((d for d in files + [fh] if shaped(d)), key=lambda d: when(d['at'])):
        for r in d['rows']:
            safe(table, d, dict(zip(d['cols'], r)) if len(r) == len(d['cols']) else {})
    lines = len(skip)
    good = shaped(cal) and bool(cal['rows']) and all(shaped(d) for d in files if d)
    due_had = [k for k, f in had.items() if f['state'] != ACTUAL]
    fell = len(due_had) >= 20 and sum(k in seen for k in due_had) < len(due_had) / 2      # 예정이 한꺼번에 절반 넘게 사라지면 표가 잘린 것으로 본다
    feeds['calendar'] = {'ok': good and lines < 5 and not fell, 'at': iso(when(cal['at'])) if good else None, 'why': '실적표가 비었거나 모양이 달라짐' if not good else '예정된 발표가 절반 넘게 한꺼번에 사라짐' if fell else f'실적표 {lines}줄을 못 읽음' if lines >= 5 else ''}
    if ledger:
        root = os.path.join(ledger, 'digest/calls/live')
        lost = [] if os.path.isdir(root) else ['폴더 없음']
        for p in glob.glob(os.path.join(root, '20*-*/press.json')):
            m = re.fullmatch(r'(\d{4}-\d\d-\d\d)-([A-Z][A-Z0-9.\-]*)', os.path.basename(os.path.dirname(p)))      # 연습(-rehearsal)은 소문자라 걸러진다
            if not m or m[2] not in uni or gap(m[1], now) > KEEP['earn']:
                continue
            d, was = load(p), len(skip)
            if d:
                safe(paper, m[2], m[1], d)
            if not d or len(skip) > was:
                lost.append(f'{m[2]} {m[1]}')
        feeds['press'] = {'ok': not lost, 'at': now, 'why': f"보도자료를 못 읽음: {', '.join(lost[:5])}" if lost else ''}
    rad, was = load(hub, 'radar/latest.json'), len(skip)
    for r in (rad or {}).get('items') or []:
        safe(call, r)
    good, was = bool(rad and rad.get('items') and rad.get('built')), len(skip) - was
    feeds['radar'] = {'ok': good and not was, 'at': iso(when(rad['built'])) if good else None, 'why': 'radar/latest.json이 비었거나 못 읽음' if not good else f'어닝콜 {was}개를 못 읽음' if was else ''}
    known = {f['on'] for f in had.values()}
    for k in list(out):
        f = out[k]
        if f['state'] == ACTUAL:
            settle(f)
            if k not in had and f['on'] not in known and gap(f['day'], now) > 3 or (had.get(k) or {}).get('first'):
                f['first'] = True                                    # 이 회사를 다루기 전에 나온 것. 얼마나 걸렸는지 셀 때 뺀다. 늘 다루던 회사를 늦게 안 것은 늦은 것이다
        else:
            if feeds['calendar']['ok'] and k not in seen and not -1 <= gap(f['day'], now) <= 5:      # 달력에서 사라진 예정은 거둔다. 오늘 전후로 나올 것은 직접 물어볼 때까지 두고, 달력을 제대로 못 읽었으면 모두 그대로 둔다
                del out[k]
                continue
            f['state'] = LATE if when(now) >= due_earn(f) else WAIT
        if gap(f['day'], now) > KEEP['earn']:
            del out[k]
    return out, feeds


def due_earn(f):
    """발표 다음 날 아침 9시(한국). 장 뒤 발표는 한국 새벽이라 같은 날 아침이 된다"""
    return dt.datetime.fromisoformat(f['day'] + 'T09:00').replace(tzinfo=KST) + dt.timedelta(days=1)


def ask_finnhub(facts, now):
    """어제오늘 발표 예정인데 값이 없는 회사가 있을 때만 한 번 묻는다(열쇠는 서버에만)"""
    today = when(now).astimezone(NY).date().isoformat()
    lack = [f['day'] for f in facts.values() if f['kind'] == 'earn' and (f['state'] != ACTUAL or bare(f)) and 0 <= gap(f['day'], today) <= 4]
    if not lack:
        return None, None
    import finnhub
    if not finnhub.key():
        return None, None
    j, err = finnhub.call('/calendar/earnings', {'from': min(lack), 'to': today}, finnhub.key())
    if j is None:
        return None, {'ok': False, 'at': now, 'why': f'Finnhub {err}'}
    cols = ['date', 'symbol', 'hour', 'epsEstimate', 'revenueEstimate', 'epsActual', 'revenueActual', 'quarter', 'year']
    return {'at': now, 'cols': cols, 'rows': [[r.get(c) for c in cols] for r in j.get('earningsCalendar') or []]}, {'ok': True, 'at': now, 'why': ''}


# ── 매크로 ──
SERIES = {'cpi': ('CPIAUCSL', 'CPILFESL', 'CPIAUCNS', 'CPILFENS'), 'pce': ('PCEPI', 'PCEPILFE'), 'jobs': ('PAYEMS', 'UNRATE', 'CES0500000003')}


def back(ref, n):
    y, m = map(int, ref.split('-'))
    k = y * 12 + m - 1 - n
    return f'{k // 12}-{k % 12 + 1:02d}'


def pct(s, a, b):
    return round((s[a] / s[b] - 1) * 100, 4) if s.get(a) and s.get(b) else None


def reckon(kind, ref, s):
    """s = {지표: {달: 값}}. 앞달 대비는 계절 조정, 1년 전 대비 CPI는 발표 기준대로 조정 전 값으로 센다"""
    a = back(ref, 1)
    if any(ref not in s[x] for x in SERIES[kind]) or not s[SERIES[kind][0]].get(a):
        return None                                                  # 한 지표라도 새 달이 안 왔으면 기다린다
    if kind == 'jobs':
        p, w = s['PAYEMS'], s['CES0500000003']
        return {'jobs_k': round(p[ref] - p[a]) if p.get(a) else None, 'unemp': s['UNRATE'][ref], 'wage_yoy': pct(w, ref, back(ref, 12))}
    sa, core = SERIES[kind][:2]
    y, cy = SERIES[kind][2:] or (sa, core)
    return {'mom': pct(s[sa], ref, a), 'yoy': pct(s[y], ref, back(ref, 12)), 'core_mom': pct(s[core], ref, a), 'core_yoy': pct(s[cy], ref, back(ref, 12))}


def fred(sid, start):
    from feed_macro import fred as ask
    return {o['date'][:7]: float(o['value']) for o in ask('series/observations', series_id=sid, observation_start=start).get('observations', []) if o.get('value') not in ('.', '', None)}


def frac(s):
    m = re.fullmatch(r'(\d+)?(?:[-\s]?(\d)/(\d))?', s.strip())
    return (int(m[1] or 0) + (int(m[2]) / int(m[3]) if m[2] else 0)) if m and (m[1] or m[2]) else None


def target(text):
    """연준 성명에서 목표 금리 범위와 결정을 읽는다"""
    text = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', text)).replace('‑', '-').replace('–', '-'))
    m = re.search(r'target range for the federal funds rate[^.]{0,80}?\b(?:at|to) ([\d\-/ ]{1,7}?) to ([\d\-/ ]{1,7}?) percent', text)
    lo, hi = (frac(m[1]), frac(m[2])) if m else (None, None)
    return {'lo': lo, 'hi': hi} if lo is not None and hi is not None and 0 < hi - lo <= .5 else None


def fed_statement(day):
    import feed
    rss = feed.get('https://www.federalreserve.gov/feeds/press_monetary.xml', raw=True).decode('utf-8', 'replace')
    for it in re.findall(r'<item>.*?</item>', rss, re.S):
        link = re.search(r'(https://www\.federalreserve\.gov/newsevents/pressreleases/monetary(\d{8})a\.htm)', it)
        if link and link[2] == day.replace('-', '') and 'FOMC statement' in it:
            v = target(feed.get(link[1], raw=True).decode('utf-8', 'replace'))
            if not v:
                raise ValueError('성명은 나왔으나 금리 범위를 못 읽음')
            return {**v, 'url': link[1]}
    return None


def macro(hub, had, now, ask=fred, ask_fed=fed_statement):
    days, out, feeds = load(hub, 'core/share/macro_days.json') or load(HERE, 'macro_days.json'), {}, {'macro': {'ok': True, 'at': now, 'why': ''}, 'fed': {'ok': True, 'at': now, 'why': ''}}
    odds = ((load(hub, 'core/series/event_odds.json') or {}).get('events') or {}).get('fomc_next') or {}
    for kind in MACRO:
        for ref, day in days[kind]['days'].items():
            i, at = f'macro:{kind}:{ref}', kst(day, days[kind]['time'])
            if gap(day, now) > KEEP['macro'] or gap(now, day) > 45:
                continue
            f = {'id': i, 'kind': 'macro', 'on': MACRO[kind], 'ref': ref, 'day': day, 'at': at, 'state': WAIT, 'v': None, **{k: x for k, x in (had.get(i) or {}).items() if k in ('state', 'v', 'prev', 'est', 'known_at', 'srcs', 'got', 'url', 'first', 'n', 'rev', 'in_at')}}
            if kind == 'fomc' and f['state'] == WAIT and odds.get('meeting') == ref:
                f['est'] = {'시장이 보는 확률': (odds.get('kalshi') or {}).get('p'), 'at': (load(hub, 'core/series/event_odds.json') or {}).get('made')}
            if when(now) >= when(at) and (f['state'] != ACTUAL or kind != 'fomc' and gap(day, now) <= 3):      # 나온 뒤 사흘은 다시 읽어 빠진 칸과 고쳐진 값을 받는다
                src = 'fed' if kind == 'fomc' else 'macro'
                try:
                    if kind == 'fomc':
                        v, prev = ask_fed(day), None
                        if v:
                            f['url'] = v.pop('url', None)
                            prev = next((x['v'] for x in sorted(had.values(), key=lambda x: x['day'], reverse=True) if x['kind'] == 'macro' and x['on'] == 'FOMC' and x['day'] < day and x.get('v')), None)
                    else:
                        s = {x: ask(x, back(ref, 14) + '-01') for x in SERIES[kind]}
                        v = reckon(kind, ref, s)
                        prev = reckon(kind, back(ref, 1), s) if v else None
                    if v and f['state'] == ACTUAL:
                        f.update(v={**f['v'], **{k: x for k, x in v.items() if x is not None}}, prev=prev)
                    elif v:
                        f.update(v=v, prev=prev, state=ACTUAL, known_at=now, srcs={'연준' if kind == 'fomc' else 'FRED': now})
                        if not had:
                            f['first'] = True                        # 이 파일이 생기기 전에 이미 나온 것. 늦게 안 것으로 세지 않는다
                except Exception as e:  # noqa: BLE001 한 발표를 못 읽어도 나머지는 모은다
                    feeds[src] = {'ok': False, 'at': now, 'why': f'{i}: {type(e).__name__} {str(e)[:80]}'}
                if f['state'] != ACTUAL:
                    f['state'] = LATE if when(now) - when(at) > dt.timedelta(hours=MACRO_LATE) else WAIT
            out[i] = f
    return out, feeds


# ── 지수 종가 ──
def closes(had, now, bars=None):
    if bars is None:
        import prices
        got = prices.get_daily(list(INDEX.values()), app='share', allow_fetch=False)
        bars = {k: [(r['date'], float(r['close'])) for r in got[s] if r.get('close')] for k, s in INDEX.items() if s in got}
    out, lack = {}, [k for k in INDEX if len(bars.get(k) or []) < 210]
    for k, rows in bars.items():
        if k in lack:
            continue
        c = [x for _, x in rows]
        ma = lambda j, n: sum(c[j - n + 1:j + 1]) / n  # noqa: E731
        for j in range(len(rows) - 5, len(rows)):
            i, v = f'close:{k}:{rows[j][0]}', {'close': round(c[j], 2), 'chg': round((c[j] / c[j - 1] - 1) * 100, 2)}
            for n in (50, 200):
                up, d = c[j] > ma(j, n), 1
                while j - d >= n - 1 and (c[j - d] > ma(j - d, n)) == up:
                    d += 1
                v.update({f'ma{n}': round(ma(j, n), 2), f'side{n}': '위' if up else '아래', f'days{n}': d})
            out[i] = {'id': i, 'kind': 'close', 'on': k, 'day': rows[j][0], 'state': ACTUAL, 'v': v, 'known_at': now, 'srcs': {'공동 시세 풀': now}, **{x: y for x, y in (had.get(i) or {}).items() if x in ('known_at', 'srcs', 'got', 'first', 'n', 'rev', 'in_at')}}
            if not had and j < len(rows) - 1:
                out[i]['first'] = True                              # 처음 모을 때 함께 채운 지난 종가
    out = {**{k: f for k, f in had.items() if gap(f['day'], now) <= KEEP['close']}, **out}
    old = [k for k, rows in bars.items() if k not in lack and when(now) > when(until(HUB, rows[-1][0])) + dt.timedelta(hours=4)]
    return out, {'close': {'ok': not lack + old, 'at': now, 'why': f"일봉이 모자람: {', '.join(lack)}" if lack else f"새 종가가 안 들어옴: {', '.join(old)}" if old else ''}}


# ── 어느 앱까지 들어갔나 ──
def got_by(folder, told=True):
    """읽는 앱이 받았다고 남긴 기록 {앱: [{at, facts, upto}]}"""
    out = {}
    for p in glob.glob(os.path.join(folder, 'seen/*.jsonl')) + (glob.glob(os.path.join(folder, 'seen/told/*.jsonl')) if told else []):
        for x in open(p, encoding='utf-8'):
            try:
                out.setdefault(os.path.basename(p)[:-6], []).append(json.loads(x))
            except ValueError:
                pass
    return out


def reached(hub, facts, now):
    """앱마다 그 사실을 받은 때. 받았다는 증거가 있는 것만 적는다: 읽는 앱은 스스로 남긴 기록(이름과 몇 번째 판), 계산하는 앱은 그 값이 앱 파일에 실제로 있는 것.
    자료 날짜가 같다는 것만으로는 받은 것으로 치지 않는다. 비공개 앱이 무엇을 읽었는지는 장부에만 두고 여기 옮기지 않는다"""
    fund, seen = {}, {}
    for p in glob.glob(os.path.join(hub, 'fund/g*.json')):
        fund.update(load(p) or {})
    for app, rs in got_by(os.path.join(hub, 'core/share')).items():
        for r in rs if app not in TAKERS else ():
            for i in r.get('facts') or []:
                i, _, rev = i.partition('#')
                seen.setdefault((i, int(rev or 1)), {}).setdefault(app, r['at'])
    regime = load(hub, 'regime/verdict.json') or {}
    px = regime.get('price') or {}
    for f in facts.values():
        if f['state'] != ACTUAL:
            continue
        got = {**(f.get('got') or {}), **seen.get((f['id'], f.get('rev', 1)), {})}
        if f['kind'] == 'close' and f['on'] == 'SPX' and regime.get('asof') == f['day'] and px.get('close') and abs(px['close'] - f['v']['close']) < .006:
            got.setdefault('regime', now)
        if f['kind'] == 'earn':
            g = fund.get(f['on']) or {}
            end = g.get('end') or '2000-01-01'                       # 앞 분기는 끝난 지 아흔 날이 넘는다
            if (g.get('filed') or '') >= f['day'] and (abs(gap(end, f['period'])) <= 7 if f.get('period') else 0 <= gap(end, f['day']) <= 85):
                got.setdefault('fund', now)
        f['got'] = got


# ── 읽기 ──
def words(f):
    v, p = f.get('v') or {}, f.get('prev') or {}
    x = lambda k, u='%': f"{round(v[k], 1):g}{u}" + (f"(앞달 {round(p[k], 1):g}{u})" if p.get(k) is not None else '') if v.get(k) is not None else '모름'  # noqa: E731
    if f['kind'] == 'macro':
        ref = f"{int(f['ref'][5:])}월"
        if f['state'] != ACTUAL:
            s = f"{ref} {f['on']} 발표 {'예정' if f['state'] == WAIT else '시각이 지났는데 값을 아직 못 받음'} {f['at'][5:16].replace('T', ' ')}"
            return s
        if f['on'] == 'FOMC':
            return f"FOMC 금리 {v['lo']:g}~{v['hi']:g}%" + (f"(앞 회의 {p['lo']:g}~{p['hi']:g}%)" if p else '')
        if f['on'] == '고용':
            return f"{ref} 고용: 일자리 {x('jobs_k', '천 명')}, 실업률 {x('unemp')}, 시간당 임금 1년 전보다 {x('wage_yoy')}"
        return f"{ref} {f['on']}: 1년 전보다 {x('yoy')}, 전월보다 {x('mom')}, 근원은 1년 전보다 {x('core_yoy')}, 전월보다 {x('core_mom')}"
    if f['kind'] == 'close':
        return f"{f['on']} {f['day']} 종가 {v['close']:,.2f}({v['chg']:+g}%), 50일선 {v['ma50']:,.0f} {v['side50']} {v['days50']}일째, 200일선 {v['ma200']:,.0f} {v['side200']} {v['days200']}일째"
    if f['state'] != ACTUAL:
        return f"{f['on']} 실적 발표 {'예정' if f['state'] == WAIT else '예정일이 지났는데 값을 아직 못 받음'} {f['day']} {f.get('hour') or ''}".strip() + (f"(앞서 알려진 날짜 {f['moved']})" if f.get('moved') else '')
    e = f.get('est') or {}
    say = [f"매출 {v['revenue'] / 100:,.1f}억 달러" + (f"(예상 {e['revenue'] / 100:,.1f}억 달러)" if e.get('revenue') and not any(d['k'] == 'revenue' for d in f.get('differs') or []) else '') if v.get('revenue') else '', f"1년 전보다 {v['rev_yoy']:+g}%" if v.get('rev_yoy') is not None else '',
           f"주당순이익 {'조정 기준 ' if f.get('eps_basis') != '실적표' else ''}{v['eps_adj']:g}달러{'(실적표 값, 대개 조정 기준)' if f.get('eps_basis') == '실적표' else ''}" + (f"(예상 {e['eps_adj']:g}달러)" if e.get('eps_adj') is not None else '') if v.get('eps_adj') is not None else '', f"{'' if v.get('eps_adj') is not None else '주당순이익 '}회계 기준 {v['eps_gaap']:g}달러" if v.get('eps_gaap') is not None else '']
    return f"{f['on']} {f['day']} 실적: " + (', '.join(s for s in say if s) or '발표됨, 숫자는 원문에서 확인')


def stale(d, now):
    """못 읽었거나 묵은 원천. 비어 있어야 '새 소식 없음'을 믿을 수 있다"""
    out = [f'{k}: 아직 한 번도 못 읽음' for k in STALE if k not in (d.get('feeds') or {})]
    for k, x in (d.get('feeds') or {}).items():
        if not x['ok']:
            out.append(f"{k}: 못 읽음({x['why']}" + (f", 마지막으로 읽은 때 {x['ok_at'][:16]}" if x.get('ok_at') else '') + ')')
        elif not x.get('at') or when(now) - when(x['at']) > dt.timedelta(hours=STALE.get(k, 30)) and not (k == 'close' and fresh_close(d, now)):
            out.append(f"{k}: {(x.get('at') or '')[:16]} 뒤로 새로 읽지 못함")
    return out


def fresh_close(d, now):
    last = max((f['day'] for f in d['facts'] if f['kind'] == 'close'), default=None)
    return bool(last) and when(now) < when(until(HUB, last)) + dt.timedelta(hours=3)


def live(f, now):
    """아직 전할 만한 사실. 발표한 지, 고쳐진 것은 고쳐진 지 두 주 안"""
    return gap(f['in_at'] if f.get('rev', 1) > 1 else f['day'], now) <= 14


def say(f):
    """값 하나가 이상해도 나머지 글은 나가게 한다"""
    try:
        return words(f)
    except (KeyError, TypeError, ValueError):
        return f"{f['id']}: 값을 읽지 못함. 원자료를 볼 것"


def news(d, now, upto=None, since=None):
    """그 앱이 아직 못 받은 사실, 들어온 차례대로. upto는 지난번에 받은 마지막 번호"""
    since = since or iso(when(now) - dt.timedelta(days=3))
    out = [f for f in d['facts'] if f['state'] == ACTUAL and (f.get('n', 0) > upto if upto is not None else when(f['in_at']) > when(since))
           and not (f.get('first') and f.get('rev', 1) == 1 and when(f['known_at']) <= when(since)) and live(f, now)]
    return sorted(out, key=lambda f: f.get('n', 0))


def brief(d, now, since=None, on=(), upto=None, batch=BATCH):
    """읽는 앱에 넘길 글, 넘긴 사실의 이름과 판, 마지막 번호. 많으면 BATCH만큼 넘기고 나머지는 다음에 이어서 준다"""
    new = news(d, now, upto, since)
    left, new = new[batch:], new[:batch]
    end = new[-1].get('n', 0) if left else max(top(d), upto or 0)
    ids = [f['id'] + (f"#{f['rev']}" if f.get('rev', 1) > 1 else '') for f in new]
    last = {k: max((f for f in d['facts'] if f['kind'] == 'close' and f['on'] == k), key=lambda f: f['day'], default=None) for k in INDEX}
    new += [f for f in last.values() if f and f not in new]          # 가장 새 종가는 받았어도 늘 함께 보여 준다
    new.sort(key=lambda f: (('macro', 'close', 'earn').index(f['kind']), f['on'] not in on, f['day'], f['on']))
    today = when(now).astimezone(NY).date().isoformat()              # 발표일은 미국 날짜다
    soon = [f for f in d['facts'] if f['state'] != ACTUAL and (late(f, now) or f['state'] == WAIT and gap(today, f['day']) <= 7 and (f['kind'] == 'macro' or f['on'] in on))]
    out = ['## 사실: 실적, 매크로 발표, 지수 종가', '의견이 아니다. 모든 앱이 같은 값을 받는다. 내 답을 바꿀지는 내 방식대로 정한다.'] + [f'- {say(f)}' + (' [앞서 준 값이 고쳐지거나 더해짐]' if f.get('rev', 1) > 1 else '') + (f" (원천끼리 다름: {', '.join('{k} {kept:g}와 {src} {v:g}'.format(**x) for x in f['differs'])})" if f.get('differs') else '') for f in new]
    if left:
        out.append(f'- 아직 {len(left)}개 더 있음. 같은 명령을 한 번 더 부르면 이어서 나온다')
    if soon:
        out += ['', '## 앞으로 이레의 일정'] + [f'- {say(f)}' for f in sorted(soon, key=lambda f: f['day'])]
    bad = stale(d, now)
    if bad:
        out += ['', '## 못 읽은 원천(새 소식이 없는 것으로 보지 말 것)'] + [f'- {b}' for b in bad]
    return out, ids, end


def slow(f):
    """발표나 원천에서 이 파일까지 걸린 시간. 넘기면 안 되는 것만 센다. 못 세는 것은 None"""
    t = f['at'] if f['kind'] == 'macro' else (f.get('srcs') or {}).get('press') if f['kind'] == 'earn' else None
    at = f.get('in_first') or f.get('in_at')
    return None if not t or not at or f.get('first') or f['state'] != ACTUAL or when(at) < when(BORN) else (when(at) - when(t)).total_seconds() / 3600


def late(f, now):
    """알릴 만한 늦음. 실적 예정일은 원천이 어림한 날이 많아 사흘이 지나면 날짜가 틀린 것으로 보고 더 알리지 않는다"""
    return f['state'] == LATE and (f['kind'] == 'macro' or gap(f['day'], now) <= 3)


def problems(d, now):
    """점검에 남길 것"""
    if not d:
        return [{'kind': '사실', 'app': 'facts', 'why': '사실 파일이 없음'}]
    out = [{'kind': '사실 원천', 'app': 'facts', 'product': b.split(':')[0], 'why': f'사실 파일의 원천 {b}'} for b in stale(d, now)]
    return out + [{'kind': '사실 늦음', 'app': 'facts', 'product': f['id'], 'why': f"{words(f)}"} for f in d['facts'] if late(f, now)] + [
        {'kind': '사실 늦게 들어옴', 'app': 'facts', 'product': f['id'], 'why': f"{words(f)}: 나온 뒤 {slow(f):.1f}시간 만에 들어옴(기준 {SLOW[f['kind']]}시간)"} for f in d['facts'] if (slow(f) or 0) > SLOW.get(f['kind'], 99) and gap(f['day'], now) <= 7]


# ── 모으기 ──
def write(path, d):
    """사실 하나에 한 줄. 바뀐 줄만 깃에 남는다"""
    head = json.dumps({k: v for k, v in d.items() if k != 'facts'}, ensure_ascii=False, indent=1)[:-2]
    tmp = f'{path}.{os.getpid()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(head + ',\n "facts": [\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in d['facts']) + '\n]}\n')
    os.replace(tmp, path)


def collect(hub, ledger, now, out=None, server=None):
    path = out or os.path.join(hub, 'core/share/facts.json')
    server = bool(os.environ.get('RUNNER_ROOT')) if server is None else server
    old = load(path) or {'facts': [], 'feeds': {}}
    part = lambda k: {f['id']: f for f in old['facts'] if f['kind'] == k}  # noqa: E731
    facts, feeds = {}, dict(old['feeds'])

    def step(kind, name, do):
        try:
            got, fs = do()
        except Exception as e:  # noqa: BLE001 한 갈래가 깨져도 나머지는 모은다. 앞 사실은 그대로 둔다
            got, fs = part(kind), {name: {'ok': False, 'at': now, 'why': f'{type(e).__name__} {str(e)[:100]}'}}
        facts.update(got)
        feeds.update(fs)
    step('earn', 'calendar', lambda: earnings(hub, part('earn'), ledger, now))
    if server:                                                       # 열쇠와 시세 풀은 서버에만 있다. 다른 자리에서는 앞서 모은 것을 둔다
        try:
            fh, st = ask_finnhub(facts, now)
        except Exception as e:  # noqa: BLE001
            fh, st = None, {'ok': False, 'at': now, 'why': f'{type(e).__name__} {str(e)[:80]}'}
        if st:
            feeds['finnhub'] = st
        if fh:
            step('earn', 'calendar', lambda: earnings(hub, {k: f for k, f in facts.items() if f['kind'] == 'earn'}, ledger, now, fh))
        step('macro', 'macro', lambda: macro(hub, part('macro'), now))
        step('close', 'close', lambda: closes(part('close'), now))
    else:
        facts.update({**part('macro'), **part('close')})
    for k, x in feeds.items():
        x['ok_at'] = x.get('at') if x['ok'] else (old['feeds'].get(k) or {}).get('ok_at')
    seq = number(old, facts, now)
    try:
        reached(hub, facts, now)
    except Exception as e:  # noqa: BLE001 받은 기록을 못 세어도 사실은 내보낸다
        print('받은 기록을 못 셈:', type(e).__name__, e)
    d = {'rules': 'facts/1', 'made': now, 'about': '실적·매크로 발표·지수 종가. 모든 앱이 같은 자리에서 읽는 사실이며 의견은 없다', 'seq': seq, 'feeds': feeds,
         'facts': sorted(facts.values(), key=lambda f: (f['kind'], f['day'], f['id']))}
    if not quiet(old, d):
        write(path, d)
    return d


def top(d):
    """지금까지 준 가장 큰 번호. 오래된 사실이 지워져도 번호는 거꾸로 가지 않는다"""
    return max([d.get('seq') or 0] + [f.get('n', 0) for f in d['facts']])


def number(old, facts, now):
    """새로 들어온 사실과 값이 고쳐진 사실에 차례 번호 n을 준다. 읽는 앱은 받은 마지막 번호만 기억하면 빠뜨리지 않는다.
    값이 고쳐지면 이름은 그대로 두고 판(rev)을 올려 모두에게 다시 전한다. in_at은 이 판이 들어온 때, in_first는 처음 들어온 때"""
    was, n = {f['id']: f for f in old['facts']}, top(old)
    mean = lambda f: json.dumps([f['day'], *({k: round(x, 2) if isinstance(x, float) else x for k, x in (f.get(c) or {}).items()} for c in ('v', 'prev')), f.get('eps_basis'), f.get('differs') or []], sort_keys=True)  # noqa: E731  글이 달라지는 칸만
    for f in sorted(facts.values(), key=lambda f: (f.get('known_at') or '', f['id'])):
        if f['state'] != ACTUAL:
            continue
        p = was.get(f['id']) or {}
        fixed = p.get('state') == ACTUAL and mean(p) != mean(f)
        f['in_at'] = now if fixed else p.get('in_at') or now
        f['in_first'] = p.get('in_first') or p.get('in_at') or now
        f['rev'] = p.get('rev', 1) + fixed
        if fixed or not p.get('n'):                                  # 옛 판을 받은 기록은 새 판을 받은 것이 아니다
            f['got'] = {}
        if fixed or not p.get('n'):
            n += 1
        f['n'] = n if fixed or not p.get('n') else p['n']
    return n


def quiet(old, d):
    """새로 안 것이 없고 앞서 쓴 지 한 시간이 안 됐으면 파일을 그대로 둔다(10분마다 같은 내용이 올라가지 않게)"""
    core = lambda x: ([{k: v for k, v in f.items() if k != 'est'} for f in x['facts']], {k: v['ok'] for k, v in x['feeds'].items()})  # noqa: E731
    return bool(old.get('made')) and when(d['made']) - when(old['made']) < dt.timedelta(minutes=55) and core(old) == core(d)


def due(d, now):
    """모을 일이 있나: 발표 시각이 지났는데 값이 없거나, 실적이 나오는 때이거나, 세 시간 넘게 안 모았거나"""
    if not d or when(now) - when(d['made']) > dt.timedelta(hours=3):
        return True
    today = when(now).astimezone(NY).date().isoformat()
    for f in d['facts']:
        if f['state'] == ACTUAL and not (f['kind'] == 'earn' and bare(f)):
            continue
        if f['kind'] == 'macro' and dt.timedelta(0) <= when(now) - when(f['at']) <= dt.timedelta(hours=30):
            return True
        if f['kind'] == 'earn' and 0 <= gap(f['day'], today) <= 1:
            return True
    return False


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=['collect', 'due', 'show', 'tell'])
    a.add_argument('which', nargs='*')
    for k in ('hub', 'ledger', 'now', 'as'):
        a.add_argument(f'--{k}')
    x = a.parse_args()
    hub, now = x.hub or HUB, x.now or dt.datetime.now(KST).isoformat(timespec='seconds')
    if x.do == 'collect':
        d = collect(hub, x.ledger, now)
        n = {}
        for f in d['facts']:
            n[f['kind'], f['state']] = n.get((f['kind'], f['state']), 0) + 1
        print(' · '.join(f'{k} {s} {c}' for (k, s), c in sorted(n.items())), '\n'.join([''] + stale(d, now)))
    elif x.do == 'due':
        sys.exit(1 if due(load(hub, 'core/share/facts.json'), now) else 0)
    elif x.do == 'tell':
        me, d = getattr(x, 'as'), load(hub, 'core/share/facts.json')
        if me in TAKERS and x.ledger:
            import board
            board.place(x.ledger)                                    # 진짜 비공개 장부가 아니면 멈춘다
        box = os.path.join(x.ledger, 'share') if me in TAKERS and x.ledger else os.path.join(hub, 'core/share')
        last = [r for r in got_by(box, told=False).get(me, []) if r.get('at')] if me else []      # 이 앱이 마지막으로 다 읽은 뒤에 들어온 것부터. 처음이면 두 주 치
        text, ids, end = brief(d, now, (last[-1]['at'] if last else iso(when(now) - dt.timedelta(days=14))) if me else None, set(x.which), last[-1].get('upto') if last else None, 10 ** 6)
        print('\n'.join(text), flush=True)
        if me:                                                       # 쓰기 전에 받은 기록. 비공개 앱은 장부에만 남긴다
            if me not in READERS or me in TAKERS and not x.ledger:
                raise SystemExit(f'--as는 {", ".join(READERS)} 가운데 하나이고, 자산관리사는 --ledger가 있어야 합니다')
            os.makedirs(os.path.join(box, 'seen/told'), exist_ok=True)
            with open(os.path.join(box, 'seen/told', f'{me}.jsonl'), 'a', encoding='utf-8') as o:
                o.write(json.dumps({'at': now, 'facts': ids, 'upto': end}, ensure_ascii=False) + '\n')
    else:
        d = load(hub, 'core/share/facts.json')
        for f in d['facts']:
            if not x.which or any(f['id'].startswith(w) for w in x.which):
                print(f['id'], '|', words(f), '|', f.get('known_at') or '', '|', f.get('got') or '')


if __name__ == '__main__':
    main()
