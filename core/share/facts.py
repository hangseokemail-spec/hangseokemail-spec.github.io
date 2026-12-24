#!/usr/bin/env python3
"""모든 앱이 같은 자리에서 같은 값으로 읽는 사실 파일(facts.json). 실적 발표·매크로 발표·지수 종가만 담고 의견은 담지 않는다. 규칙은 README.md.

  facts.py collect [--ledger L]     원천마다 새로 모은다. 한 원천이 막혀도 나머지는 모으고, 막힌 원천은 feeds에 남는다
  facts.py due                      지금 모을 일이 없으면 끝 코드 0(서버 skip_if용), 있으면 1
  facts.py show [이름 앞부분…]
  facts.py tell [티커…]             글이나 판단을 쓰기 전에 볼 사실과 일정(의견 없음)

사실 하나 = id(바뀌지 않는 이름) · kind · on · day(현지 날짜) · at(예정 시각, 한국) · state · v(값) · prev(직전 값) · est(예상, 없으면 null)
          · known_at(어느 원천이든 우리가 처음 안 시각) · in_at(이 파일에 들어온 시각) · srcs(원천마다 안 시각) · got(앱마다 그 사실이 들어간 것을 처음 본 시각) · differs(원천끼리 어긋난 값)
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
from givers import GIVERS, KST, NY, load, until  # noqa: E402

ACTUAL, WAIT, LATE = '발표됨', '예정', '늦음'
MACRO = {'cpi': 'CPI', 'pce': 'PCE', 'jobs': '고용', 'fomc': 'FOMC'}
MACRO_LATE = 2                                # 발표 예정 시각 뒤 이만큼(시간) 지나도 값이 없으면 늦음
NEAR = 45                                     # 같은 회사의 발표가 이 날 수 안에 둘 있으면 같은 발표로 본다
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
    m = re.search(r'\$?\s*(-?[\d,]*\.?\d+)\s*(billion|million)?', str(s or ''))
    return float(m[1].replace(',', '')) * {'billion': 1000, 'million': 1}.get(m[2], 1) if m else None


# ── 실적 ──
def universe(hub):
    """다루는 회사. 공개된 앱 화면에 이미 있는 회사만이고, 누가 무엇을 가졌는지와는 상관없다"""
    out = {n['on'] for n in (load(hub, 'core/share/board.json') or {}).get('notes', []) if n['app'] in ('fund', 'chart', 'ta', 'radar')}
    return {t for t in out | {r['t'] for r in (load(hub, 'radar/latest.json') or {}).get('items', [])} if re.fullmatch(r'[A-Z][A-Z0-9.\-]{0,6}', t)}


RANK = ('press', 'radar', 'finnhub')          # 값이 갈리면 회사 보도자료, 레이더, 공용 실적표 차례로 쓴다


def learn(f, src, at, v):
    """한 원천에서 배운 값을 원천별로 적어 둔다. 그 원천이 뒤에 고치면 새 값으로 바뀐다"""
    v = {k: x for k, x in v.items() if x is not None}
    if v or src == 'press':                                          # 보도자료는 숫자를 못 뽑았어도 나온 것 자체가 사실이다
        f.setdefault('srcs', {}).setdefault(src, at)
        f.setdefault('by', {})[src] = v
        f['state'] = ACTUAL


def settle(f):
    """원천별 값을 하나로 모은다. 1% 넘게 다른 값은 지우지 않고 어긋남으로 남긴다"""
    f['v'], f['differs'] = {}, []
    for src in RANK:
        for k, x in (f.get('by') or {}).get(src, {}).items():
            a = f['v'].setdefault(k, x)
            if isinstance(a, (int, float)) and abs(a - x) > max(.01 * abs(a), .011):
                f['differs'].append({'k': k, 'src': src, 'v': x, 'kept': a})
    f['known_at'] = min(f['srcs'].values(), key=when)


def earnings(hub, had, ledger, now, fh=None):
    """{id: 사실}, {원천: 상태}. had는 앞서 모은 실적 사실"""
    uni, feeds = universe(hub), {}
    out = {k: json.loads(json.dumps(f)) for k, f in had.items()}
    seen = set()

    def same(t, day):
        near = [f for f in out.values() if f['on'] == t and abs(gap(f['day'], day)) <= NEAR]
        return min(near, key=lambda f: abs(gap(f['day'], day)), default=None)

    files = [load(hub, 'core/data', n) for n in ('earnings_season.json', 'earnings_cal_ahead.json', 'earnings_cal.json')]
    cal = files[2]
    feeds['calendar'] = {'ok': bool(cal), 'at': iso(when(cal['at'])) if cal else None, 'why': '' if cal else 'earnings_cal.json을 못 읽음'}
    for d in files + [fh]:
        for r in (d or {}).get('rows') or []:
            r = dict(zip(d['cols'], r))
            t = r['symbol']
            if t not in uni or not r['date'] or gap(r['date'], now) > KEEP['earn']:
                continue
            f = same(t, r['date'])
            if not f:
                q = f"{r['year']}Q{r['quarter']}" if r.get('year') and r.get('quarter') else r['date'][:7]
                f = out.setdefault(f'earn:{t}:{q}', {'id': f'earn:{t}:{q}', 'kind': 'earn', 'on': t, 'day': r['date'], 'state': WAIT, 'v': None})
            seen.add(f['id'])
            if f['day'] != r['date'] and f['state'] == WAIT:
                f['moved'] = f['day']                                # 발표일이 옮겨져도 이름은 그대로 둔다
                f['day'] = r['date']
            if r.get('hour') or 'hour' not in f:
                f['hour'] = {'bmo': '장 전', 'amc': '장 뒤', 'dmh': '장중'}.get(r.get('hour'), '')
            est = {'eps_adj': r.get('epsEstimate'), 'revenue': round(r['revenueEstimate'] / 1e6, 1) if r.get('revenueEstimate') else None}
            if f['state'] != ACTUAL and any(x is not None for x in est.values()):
                f['est'] = est
            if r.get('epsActual') is not None or r.get('revenueActual'):
                learn(f, 'finnhub', iso(when(d['at'])), {'eps_adj': r.get('epsActual'), 'revenue': round(r['revenueActual'] / 1e6, 1) if r.get('revenueActual') else None})
    for p in glob.glob(os.path.join(ledger, 'digest/calls/live/20*-*/press.json')) if ledger else []:
        m = re.fullmatch(r'(\d{4}-\d\d-\d\d)-([A-Z][A-Z0-9.\-]*)', os.path.basename(os.path.dirname(p)))      # 연습(-rehearsal)은 소문자라 걸러진다
        d = load(p) if m and m[2] in uni and gap(m[1], now) <= KEEP['earn'] else None
        if d:
            k, eps = d.get('key') or {}, (d.get('key') or {}).get('eps') or {}
            f = same(m[2], m[1]) or out.setdefault(f'earn:{m[2]}:{m[1][:7]}', {'id': f'earn:{m[2]}:{m[1][:7]}', 'kind': 'earn', 'on': m[2], 'day': m[1], 'state': WAIT, 'v': None})
            eps = eps if isinstance(eps, dict) else {}
            learn(f, 'press', iso(when(d['got_at'])), {'revenue': num(k.get('revenue')), 'eps_gaap': eps.get('gaap'), 'eps_adj': eps.get('non_gaap'), 'rev_yoy': k.get('revenue_yoy_pct')})
            f['url'] = d.get('url')
            seen.add(f['id'])
    rad = load(hub, 'radar/latest.json')
    feeds['radar'] = {'ok': bool(rad), 'at': iso(when(rad['built'])) if rad else None, 'why': '' if rad else 'radar/latest.json을 못 읽음'}
    for r in (rad or {}).get('items', []):
        if r['t'] not in uni or gap(r['call_date'], now) > KEEP['earn']:
            continue
        f = same(r['t'], r['call_date'])
        if not f or abs(gap(f['day'], r['call_date'])) > 5 and f['state'] != WAIT or gap(r['call_date'], f['day']) > 5:
            q = (r.get('fq') or '').replace('FY', '') or r['call_date'][:7]
            f = out.setdefault(f"earn:{r['t']}:{q}", {'id': f"earn:{r['t']}:{q}", 'kind': 'earn', 'on': r['t'], 'day': r['call_date'], 'state': WAIT, 'v': None})
        n = r.get('numbers') or {}
        learn(f, 'radar', iso(when(r['made_at'])) if r.get('made_at') else now, {'revenue': n.get('revenue'), 'eps_gaap': n.get('eps'), 'rev_yoy': n.get('rev_yoy'), 'gm': n.get('gm'), 'op_margin': n.get('op_margin')})
        f['guide'] = [{'item': g['item'], 'value': g.get('value'), 'vs_prev': g.get('vs_prev')} for g in r.get('guide') or [] if g.get('item')][:4]
        seen.add(f['id'])
    for k in list(out):
        f = out[k]
        if f['state'] == ACTUAL:
            settle(f)
            if k not in had and gap(f['day'], now) > 3 or (had.get(k) or {}).get('first'):
                f['first'] = True                                    # 이 파일이 생기기 전에 나온 것. 얼마나 걸렸는지 셀 때 뺀다
        else:
            if cal and k not in seen:                                # 달력에서 사라진 예정은 거둔다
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
    lack = [f['day'] for f in facts.values() if f['kind'] == 'earn' and f['state'] != ACTUAL and 0 <= gap(f['day'], today) <= 4]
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
    return round((s[a] / s[b] - 1) * 100, 2) if s.get(a) and s.get(b) else None


def reckon(kind, ref, s):
    """s = {지표: {달: 값}}. 앞달 대비는 계절 조정, 1년 전 대비 CPI는 발표 기준대로 조정 전 값으로 센다"""
    a = back(ref, 1)
    if any(ref not in s[x] for x in SERIES[kind]):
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
            f = {'id': i, 'kind': 'macro', 'on': MACRO[kind], 'ref': ref, 'day': day, 'at': at, 'state': WAIT, 'v': None, **{k: x for k, x in (had.get(i) or {}).items() if k in ('state', 'v', 'prev', 'est', 'known_at', 'srcs', 'got', 'url', 'first')}}
            if kind == 'fomc' and f['state'] == WAIT and odds.get('meeting') == ref:
                f['est'] = {'시장이 보는 확률': (odds.get('kalshi') or {}).get('p'), 'at': (load(hub, 'core/series/event_odds.json') or {}).get('made')}
            if f['state'] != ACTUAL and when(now) >= when(at):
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
                    if v:
                        f.update(v=v, prev=prev, state=ACTUAL, known_at=now, srcs={'연준' if kind == 'fomc' else 'FRED': now})
                        if i not in had:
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
                while j - d >= n and (c[j - d] > ma(j - d, n)) == up:
                    d += 1
                v.update({f'ma{n}': round(ma(j, n), 2), f'side{n}': '위' if up else '아래', f'days{n}': d})
            out[i] = {'id': i, 'kind': 'close', 'on': k, 'day': rows[j][0], 'state': ACTUAL, 'v': v, 'known_at': now, 'srcs': {'공동 시세 풀': now}, **{x: y for x, y in (had.get(i) or {}).items() if x in ('known_at', 'srcs', 'got')}}
            if gap(rows[j][0], out[i]['known_at']) > 1:
                out[i]['first'] = True                              # 며칠 지나서야 채운 종가. 새 소식으로도, 걸린 시간으로도 세지 않는다
    out = {**{k: f for k, f in had.items() if gap(f['day'], now) <= KEEP['close']}, **out}
    return out, {'close': {'ok': not lack, 'at': now, 'why': f"일봉이 모자람: {', '.join(lack)}" if lack else ''}}


# ── 어느 앱까지 들어갔나 ──
def reached(hub, facts, now):
    """앱이 낸 파일에서 그 사실이 들어간 것을 처음 본 시각. 읽는 앱(AI)은 board.py read가 넘겨준 사실의 이름을 남긴다"""
    apps = (load(hub, 'core/share/board.json') or {}).get('apps') or {}
    fund = {}
    for p in glob.glob(os.path.join(hub, 'fund/g*.json')):
        fund.update(load(p) or {})
    seen = {}
    for p in glob.glob(os.path.join(hub, 'core/share/seen/*.jsonl')):
        for x in open(p, encoding='utf-8'):
            try:
                r = json.loads(x)
            except ValueError:
                continue
            for i in r.get('facts') or []:
                seen.setdefault(i, {}).setdefault(os.path.basename(p)[:-6], r['at'])
    for f in facts.values():
        if f['state'] != ACTUAL:
            continue
        got = {**(f.get('got') or {})}
        for a, at in seen.get(f['id'], {}).items():
            got.setdefault(a, at)
        if f['kind'] == 'close':
            for k, a in apps.items():
                if GIVERS.get(k, {}).get('us') and (a.get('asof') or '') >= f['day']:
                    got.setdefault(k, now)
        if f['kind'] == 'earn':
            if 'radar' in f['srcs']:
                got.setdefault('radar', f['srcs']['radar'])
            g = fund.get(f['on']) or {}
            if max(g.get('filed') or '', (g.get('said') or {}).get('date') or '') >= f['day']:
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
           f"주당순이익 조정 기준 {v['eps_adj']:g}달러" + (f"(예상 {e['eps_adj']:g}달러)" if e.get('eps_adj') is not None else '') if v.get('eps_adj') is not None else '', f"회계 기준 {v['eps_gaap']:g}달러" if v.get('eps_gaap') is not None else '']
    return f"{f['on']} {f['day']} 실적: " + (', '.join(s for s in say if s) or '발표됨, 숫자는 원문에서 확인')


def stale(d, now):
    """못 읽었거나 묵은 원천. 비어 있어야 '새 소식 없음'을 믿을 수 있다"""
    out = [f'{k}: 아직 한 번도 못 읽음' for k in STALE if k not in (d.get('feeds') or {})]
    for k, x in (d.get('feeds') or {}).items():
        if not x['ok']:
            out.append(f"{k}: 못 읽음({x['why']})")
        elif not x.get('at') or when(now) - when(x['at']) > dt.timedelta(hours=STALE.get(k, 30)) and not (k == 'close' and fresh_close(d, now)):
            out.append(f"{k}: {(x.get('at') or '')[:16]} 뒤로 새로 읽지 못함")
    return out


def fresh_close(d, now):
    last = max((f['day'] for f in d['facts'] if f['kind'] == 'close'), default=None)
    return bool(last) and when(now) < when(until(HUB, last)) + dt.timedelta(hours=3)


def brief(d, now, since=None, on=()):
    """읽는 앱에 넘길 글과 넘긴 사실의 이름. 지난번에 읽은 뒤에 안 것 전부와 앞으로 이레의 일정"""
    since = since or iso(when(now) - dt.timedelta(days=3))
    new = [f for f in d['facts'] if f['state'] == ACTUAL and when(f['known_at' if f.get('first') else 'in_at']) > when(since) and not (f['kind'] == 'earn' and gap(f['day'], now) > 14)]
    last = {k: max((f for f in d['facts'] if f['kind'] == 'close' and f['on'] == k), key=lambda f: f['day'], default=None) for k in INDEX}
    new = [f for f in new if f['kind'] != 'close'] + [f for f in last.values() if f]
    new.sort(key=lambda f: (('macro', 'close', 'earn').index(f['kind']), f['on'] not in on, f['day'], f['on']))
    soon = [f for f in d['facts'] if f['state'] != ACTUAL and (late(f, now) or f['state'] == WAIT and 0 <= gap(now, f['day']) <= 7 and (f['kind'] == 'macro' or f['on'] in on))]
    out = ['## 사실: 실적, 매크로 발표, 지수 종가', '의견이 아니다. 모든 앱이 같은 값을 받는다. 내 답을 바꿀지는 내 방식대로 정한다.'] + [f'- {words(f)}' + (f" (원천끼리 다름: {', '.join('{k} {kept:g}와 {src} {v:g}'.format(**x) for x in f['differs'])})" if f.get('differs') else '') for f in new[:60]]
    if len(new) > 60:
        out.append(f'- 그 밖에 {len(new) - 60}개: python3 core/share/facts.py show')
    if soon:
        out += ['', '## 앞으로 이레의 일정'] + [f'- {words(f)}' for f in sorted(soon, key=lambda f: f['day'])[:40]]
    bad = stale(d, now)
    if bad:
        out += ['', '## 못 읽은 원천(새 소식이 없는 것으로 보지 말 것)'] + [f'- {b}' for b in bad]
    return out, [f['id'] for f in new[:60]]


def late(f, now):
    """알릴 만한 늦음. 실적 예정일은 원천이 어림한 날이 많아 사흘이 지나면 날짜가 틀린 것으로 보고 더 알리지 않는다"""
    return f['state'] == LATE and (f['kind'] == 'macro' or gap(f['day'], now) <= 3)


def problems(d, now):
    """점검에 남길 것"""
    if not d:
        return [{'kind': '사실', 'app': 'facts', 'why': '사실 파일이 없음'}]
    out = [{'kind': '사실 원천', 'app': 'facts', 'product': b.split(':')[0], 'why': f'사실 파일의 원천 {b}'} for b in stale(d, now)]
    return out + [{'kind': '사실 늦음', 'app': 'facts', 'product': f['id'], 'why': f"{words(f)}"} for f in d['facts'] if late(f, now)]


# ── 모으기 ──
def write(path, d):
    """사실 하나에 한 줄. 바뀐 줄만 깃에 남는다"""
    head = json.dumps({k: v for k, v in d.items() if k != 'facts'}, ensure_ascii=False, indent=1)[:-2]
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(head + ',\n "facts": [\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in d['facts']) + '\n]}\n')
    os.replace(path + '.tmp', path)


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
        fh, st = ask_finnhub(facts, now)
        if st:
            feeds['finnhub'] = st
        if fh:
            step('earn', 'calendar', lambda: earnings(hub, {k: f for k, f in facts.items() if f['kind'] == 'earn'}, ledger, now, fh))
        step('macro', 'macro', lambda: macro(hub, part('macro'), now))
        step('close', 'close', lambda: closes(part('close'), now))
    else:
        facts.update({**part('macro'), **part('close')})
    if ledger:
        feeds['press'] = {'ok': os.path.isdir(os.path.join(ledger, 'digest/calls/live')), 'at': now, 'why': ''}
    for f in facts.values():
        if f['state'] == ACTUAL:                                     # 읽는 앱에는 이 시각을 기준으로 새것을 준다. 원천은 먼저 알았어도 여기 늦게 들어올 수 있다
            f['in_at'] = (part(f['kind']).get(f['id']) or {}).get('in_at') or now
    reached(hub, facts, now)
    d = {'rules': 'facts/1', 'made': now, 'about': '실적·매크로 발표·지수 종가. 모든 앱이 같은 자리에서 읽는 사실이며 의견은 없다', 'feeds': feeds,
         'facts': sorted(facts.values(), key=lambda f: (f['kind'], f['day'], f['id']))}
    if not quiet(old, d):
        write(path, d)
    return d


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
        if f['state'] == ACTUAL:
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
    for k in ('hub', 'ledger', 'now'):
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
        print('\n'.join(brief(load(hub, 'core/share/facts.json'), now, on=set(x.which))[0]))
    else:
        d = load(hub, 'core/share/facts.json')
        for f in d['facts']:
            if not x.which or any(f['id'].startswith(w) for w in x.which):
                print(f['id'], '|', words(f), '|', f.get('known_at') or '', '|', f.get('got') or '')


if __name__ == '__main__':
    main()
