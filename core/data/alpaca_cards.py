#!/usr/bin/env python3
"""알파카 '보도 급증 종목' 카드 — 측정 견본(12/15~12/19 브리프 다섯 판, 대행 H4 · D-hq-2026-12-13-W50마무리 ⑥).

측정용으로만 만든다. 브리프 지면 규칙·글감 순위(동결 1~3위)·importance.py는 건드리지 않는다.
카드를 쓰라고 어디에도 넣지 않고, 쓰였는지 세는 기록만 남긴다. 판정(12/20 일요 안건): 5판 동안 브리프에 2번 미만 쓰이면
카드는 끄고 시계 숫자만.

거르개 셋(알파카 대조 결과 core/b/results/20261213/알파카-대조.md '막힌 것' 2):
  ① 제목 첫 주어가 그 종목인 기사만 센다 — 제목 맨 앞이 그 회사 이름 첫 낱말이거나 티커("AAPL:", "(AAPL)"·"NASDAQ:AAPL"이 앞 40자 안)
  ② 보도자료 배포처(globenewswire·prnewswire·businesswire·newsfilecorp·newswire.ca)는 같은 회사면 한 뿌리
  ③ 증권사 이름으로 걸린 기사는 등급 변경·목표가만 — 증권사가 앞에 선 기사는 등급·목표가 낱말이 있을 때만 대상 종목에 세고,
     증권사 자신(GS·MS 등)의 기사로는 세지 않는다
급증 문턱은 importance.t_crowd와 같은 숫자(기사 5건↑ · 서로 다른 뿌리 3곳↑ · 기준선 중앙값의 3배↑)를 거른 기사에 적용. 하루 5장 안.

  python3 core/data/alpaca_cards.py run --hub .          # 오늘 판 카드(06:40, 화~토 12/15~12/19) + 쓰임 세기
  python3 core/data/alpaca_cards.py make --edition 2026-12-15 --hub .
  python3 core/data/alpaca_cards.py tally --hub .

두는 곳: 허브 core/data/alpaca/cards/<판 날짜>.json(종목·건수·뿌리 수·기사 제목·주소 — 공개 보도라 공개 허브에 둠)
         core/data/alpaca/cards/usage.json(판마다 카드 몇 장이 브리프 핫이슈에 쓰였나)
사건 장부(서버 풀)를 읽으므로 서버에서만 돈다. 클라우드 세션에서는 '풀 없음'으로 끝(실패 아님).
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
MAX_CARDS = 5
CROWD_X, CROWD_MIN, CROWD_ROOTS = 3, 5, 3          # importance.t_crowd와 같은 문턱(바꾸지 않음)
CROWD_START = '2026-12-08'                          # 알파카 보도 수집 시작 — 기준선은 이 날 뒤 날만
WINDOW = ('2026-12-15', '2026-12-19')               # 측정 판(브리프 화~토 다섯 판)
PR_WIRES = ('globenewswire.com', 'prnewswire.com', 'businesswire.com', 'newsfilecorp.com', 'newswire.ca')
BROKERS = {   # 이름(소문자) → 자기 티커(없으면 None)
    'goldman sachs': 'GS', 'goldman': 'GS', 'morgan stanley': 'MS', 'jpmorgan': 'JPM', 'j.p. morgan': 'JPM', 'jp morgan': 'JPM',
    'bank of america': 'BAC', 'bofa': 'BAC', 'citi': 'C', 'citigroup': 'C', 'wells fargo': 'WFC', 'ubs': 'UBS', 'barclays': 'BCS',
    'deutsche bank': 'DB', 'jefferies': 'JEF', 'bernstein': None, 'evercore': 'EVR', 'evercore isi': 'EVR', 'piper sandler': 'PIPR',
    'raymond james': 'RJF', 'rbc': 'RY', 'rbc capital': 'RY', 'mizuho': 'MFG', 'bmo': 'BMO', 'keybanc': 'KEY', 'truist': 'TFC',
    'oppenheimer': 'OPY', 'needham': None, 'wedbush': None, 'baird': None, 'stifel': 'SF', 'td cowen': 'TD', 'cowen': 'TD',
    'loop capital': None, 'rosenblatt': None, 'benchmark': None, 'cantor fitzgerald': None, 'cantor': None, 'susquehanna': None,
    'hsbc': 'HSBC', 'macquarie': None, 'guggenheim': None, 'argus': None, 'wolfe research': None, 'melius': None, 'redburn': None,
    'da davidson': None, 'd.a. davidson': None, 'citizens jmp': 'CFG', 'canaccord': None, 'btig': None, 'northland': None,
    'craig-hallum': None, 'roth': None, 'b. riley': 'RILY', 'b riley': 'RILY', 'h.c. wainwright': None, 'hc wainwright': None,
    'lake street': None, 'telsey': None, 'seaport': None, 'nomura': 'NMR', 'daiwa': None, 'bnp paribas': None, 'scotiabank': 'BNS',
}
BROKER_TICKERS = {v for v in BROKERS.values() if v}
RATING = re.compile(r'\b(upgrade[sd]?|downgrade[sd]?|price target|pt\b|target price|initiat\w*|reiterat\w*|maintain\w*|raises?|lowers?|cuts?|boosts?|'
                    r'overweight|underweight|outperform|underperform|buy rating|sell rating|neutral|equal[- ]weight|hold rating)', re.I)
SUFFIX = re.compile(r'\b(inc|corp|corporation|co|company|ltd|plc|holdings?|group|the|class [abc]|n\.?v|s\.?a|ag|se|lp|llc|limited|'
                    r'technologies|technology|international|incorporated)\b\.?', re.I)


def now_kst():
    return dt.datetime.now(KST)


def jload(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return default


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def out_dir(hub):
    return os.path.join(hub, 'core', 'data', 'alpaca', 'cards')


def domain(url):
    m = re.match(r'https?://([^/]+)', str(url or ''))
    if not m:
        return ''
    d = m.group(1).lower()
    return d[4:] if d.startswith('www.') else d


def pub_of(e):
    m = e.get('metrics') if isinstance(e.get('metrics'), dict) else {}
    return m.get('pub') or domain(e.get('url'))


def kday(e):
    s = str(e.get('known_at') or '')
    try:
        x = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
        if x.tzinfo:
            return x.astimezone(KST).date().isoformat()
    except ValueError:
        pass
    return s[:10]


def names_map():
    t = jload(os.path.join(HERE, 'companies', 'us_profile.json'), {}) or {}
    cols = t.get('cols') or []
    rows = {r[0]: dict(zip(cols, r)) for r in t.get('rows') or []} if cols else {}
    out = {}
    for k, v in (rows or {}).items():
        nm = (v or {}).get('name') if isinstance(v, dict) else None
        if not nm:
            continue
        core = SUFFIX.sub(' ', re.sub(r'[,.()&\'’]', ' ', nm)).split()
        if core and len(core[0]) >= 3:
            out[k] = core[0].lower()
    return out


def clean_title(t):
    t = str(t or '').strip()
    return re.sub(r'^(update\s*\d*|brief|exclusive|breaking|correction|watch|video)\s*[-:—]\s*', '', t, flags=re.I)


def broker_lead(title_l):
    for b in sorted(BROKERS, key=len, reverse=True):
        if title_l.startswith(b + ' ') or title_l.startswith(b + "'s ") or title_l.startswith(b + ':'):
            return b
    return None


def counts_for(sym, e, names):
    """이 기사를 sym의 보도로 셀까 — 거르개 ①·③."""
    t = clean_title(e.get('title'))
    tl = t.lower()
    b = broker_lead(tl)
    if b:
        if BROKERS.get(b) == sym:            # ③ 증권사 자신의 기사로는 세지 않음(남의 등급·목표가 기사)
            return bool(not RATING.search(t))  # 증권사 자기 소식(실적 등)이면 ①로 넘어가 셈
        return bool(RATING.search(t))        # ③ 증권사가 앞에 선 기사는 등급 변경·목표가만
    head = t[:40]
    if re.search(r'(\(|\b(nasdaq|nyse|amex|otc)\s*:\s*)' + re.escape(sym) + r'\b', head, re.I):
        return True
    if re.match(re.escape(sym) + r'\b[:\s]', t):
        return True
    nm = names.get(sym)
    return bool(nm and tl.startswith(nm))   # ① 제목 맨 앞이 그 회사 이름 첫 낱말


def root_of(sym, e):
    p = pub_of(e)
    if any(p == w or p.endswith('.' + w) for w in PR_WIRES):
        return 'pr:' + sym                   # ② 보도자료 배포처는 같은 회사면 한 뿌리
    return p or str(e.get('id'))


def load_events(since, until):
    sys.path.insert(0, HERE)
    import ledger as L
    if not os.path.isdir(os.path.join(L.root(), 'events')):
        return None
    return L.get_events(kinds='alpaca_news', since=since, until=until)


def make(hub, edition, end=None):
    """판(edition, KST 날짜) 카드 — 판 전 24시간 기사(end 기본 지금)로. 기준선은 그 전 날들(CROWD_START 뒤)."""
    end = end or now_kst()
    start = end - dt.timedelta(hours=24)
    d0 = dt.date.fromisoformat(edition)
    since = max(CROWD_START, (d0 - dt.timedelta(days=31)).isoformat())
    ev = load_events(since, end.date().isoformat())
    if ev is None:
        print('풀 없음(서버에서만) — 건너뜀')
        return None
    names = names_map()
    by_day, win = {}, {}
    for e in ev:
        try:
            ts = dt.datetime.fromisoformat(str(e.get('known_at')).replace('Z', '+00:00'))
        except ValueError:
            continue
        for s in (e.get('syms') or [])[:20]:
            if not isinstance(s, str) or not counts_for(s, e, names):
                continue
            if start <= ts <= end:
                win.setdefault(s, []).append(e)
            elif ts < start:
                by_day.setdefault(s, {}).setdefault(kday(e), 0)
                by_day[s][kday(e)] += 1
    days = []
    d = dt.date.fromisoformat(CROWD_START)
    while d < start.astimezone(KST).date():
        days.append(d.isoformat())
        d += dt.timedelta(days=1)
    days = days[-30:]
    cards = []
    for s, arts in win.items():
        roots = {root_of(s, e) for e in arts}
        base = [by_day.get(s, {}).get(x, 0) for x in days]
        m = statistics.median(base) if base else 0
        if len(arts) >= max(CROWD_MIN, CROWD_X * m) and len(roots) >= CROWD_ROOTS:
            arts.sort(key=lambda e: str(e.get('known_at')))
            cards.append({'sym': s, 'n': len(arts), 'roots': len(roots), 'base_median': m,
                          'pr_share': round(sum(1 for e in arts if root_of(s, e) == 'pr:' + s) / len(arts), 2),
                          'first_at': arts[0].get('known_at'), 'last_at': arts[-1].get('known_at'),
                          'arts': [{'t': clean_title(e.get('title'))[:200], 'url': e.get('url'), 'pub': pub_of(e), 'at': e.get('known_at')}
                                   for e in arts[:8]]})
    cards.sort(key=lambda c: (-c['roots'], -c['n'], c['sym']))
    surge_all = len(cards)
    cards = cards[:MAX_CARDS]
    for i, c in enumerate(cards, 1):
        c['id'] = f'alpaca-card-{edition}-{i}'
    obj = {'edition': edition, 'made_at': now_kst().isoformat(timespec='minutes'),
           'window': [start.isoformat(timespec='minutes'), end.isoformat(timespec='minutes')],
           'mode': '측정 견본(대행 H4) — 브리프 지면·순위에 넣지 않음, 쓰였는지만 셈',
           'rules': {'max': MAX_CARDS, 'crowd': [CROWD_X, CROWD_MIN, CROWD_ROOTS], 'filters': ['첫 주어', '보도자료 한 뿌리', '증권사는 등급·목표가만']},
           'surge_all': surge_all, 'cards': cards}
    jsave(os.path.join(out_dir(hub), f'{edition}.json'), obj)
    print(f'{edition}: 급증 {surge_all} → 카드 {len(cards)}장')
    return obj


def used_in(card, ed):
    """브리프 판 핫이슈에 이 카드가 쓰였나 — 기사 주소가 핫이슈 출처에 있거나, 카드 id가 cards에 있거나, 티커가 본문에 있음."""
    urls = {a.get('url') for a in card.get('arts') or [] if a.get('url')}
    sym = card['sym']
    pat = re.compile(r'(?<![A-Za-z])' + re.escape(sym) + r'(?![A-Za-z])') if len(sym) >= 3 else None
    for h in ((ed.get('front') or {}).get('hot') or []):
        if card.get('id') in (h.get('cards') or []):
            return 'card'
        if urls & {s.get('url') for s in (h.get('src') or []) if isinstance(s, dict)}:
            return 'url'
        if pat:
            txt = json.dumps({k: h.get(k) for k in ('title', 'fact', 'meaning', 'short', 'lead')}, ensure_ascii=False)
            if pat.search(txt):
                return 'ticker'
    return None


def tally(hub):
    od = out_dir(hub)
    rows = []
    for ed_day in sorted(f[:10] for f in os.listdir(od) if re.match(r'\d{4}-\d{2}-\d{2}\.json$', f)) if os.path.isdir(od) else []:
        c = jload(os.path.join(od, f'{ed_day}.json'), {}) or {}
        ed = jload(os.path.join(hub, 'core', 'brief', 'editions', f'{ed_day}.json'))
        if not ed or not (ed.get('published_at') or ed.get('state') == 'published'):
            rows.append({'edition': ed_day, 'cards': len(c.get('cards') or []), 'used': None, 'why': '판 없음·아직 발행 전'})
            continue
        hits = [{'id': k.get('id'), 'sym': k.get('sym'), 'by': used_in(k, ed)} for k in c.get('cards') or []]
        rows.append({'edition': ed_day, 'cards': len(hits), 'used': sum(1 for h in hits if h['by']), 'hits': [h for h in hits if h['by']]})
    done = [r for r in rows if r.get('used') is not None and WINDOW[0] <= r['edition'] <= WINDOW[1]]
    total = sum(r['used'] for r in done)
    verdict = None
    if len(done) >= 5:
        verdict = '카드 끄고 시계 숫자만' if total < 2 else '카드 유지 — 일요 안건에서 정식 여부'
    obj = {'at': now_kst().isoformat(timespec='minutes'), 'window': list(WINDOW), 'rule': '5판 동안 브리프에 2번 미만 쓰이면 카드 끄고 시계 숫자만(12/20 일요 안건)',
           'editions_counted': len(done), 'used_total': total, 'verdict': verdict, 'rows': rows}
    jsave(os.path.join(od, 'usage.json'), obj)
    print(f'쓰임: {len(done)}판 중 {total}번 — {verdict or "측정 중"}')
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['run', 'make', 'tally'])
    ap.add_argument('--hub', default=os.getcwd() if os.path.isdir(os.path.join(os.getcwd(), 'core', 'data')) else os.path.abspath(os.path.join(HERE, '..', '..')))
    ap.add_argument('--edition')
    a = ap.parse_args()
    today = now_kst().date().isoformat()
    if a.what in ('run', 'make'):
        ed = a.edition or today
        if a.what == 'make' or (WINDOW[0] <= ed <= WINDOW[1] and dt.date.fromisoformat(ed).weekday() in (1, 2, 3, 4, 5)):
            make(a.hub, ed)
        else:
            print(f'{ed}: 측정 판 밖 — 카드 안 만듦')
    if a.what in ('run', 'tally'):
        tally(a.hub)
    return 0


if __name__ == '__main__':
    sys.exit(main())
