#!/usr/bin/env python3
"""석코노미 week 묶음 (서버 작업 seokonomy-week, 2026-12-08 B 실행기 — core/seokonomy/PLAN.md 2절·S2 1-2 `out/<토>-week.json`).

한 주 재료를 코드로만 묶는다(AI 0). 편집장(계정 B 예약 「석코노미 ④ 제작」)은 이 묶음과 허브 공개 표만 읽는다.

    python3 core/brief/tools/week.py build --ledger <seoks-ledger> [--sat 2026-12-12] [--mode main|pre|mid] [--drive] [--out-hub <허브>]
    python3 core/brief/tools/week.py selftest

mode
  main  토 08:32 본판 — 월~토 재료, digest/out/<토>-week.json
  pre   금 18:35 예비판 — 같은 파일(토 본판이 덮음). 토 서버가 멈춰도 B가 읽을 것이 있게
  mid   목 20:50 중간판 — 화~목 리포트 카드만, digest/out/<토>-mid.json (목 21:03 증권가 중간 종합 예약용)

쓰는 곳
  비공개  seoks-ledger digest/out/<토>-week.json(또는 -mid.json) — 원문 요약·리포트 카드 포함
          --drive 면 같은 파일을 rclone으로 드라이브 seoks-drive:AI/석코노미/week/<토>/ (계정 B는 seoks-ledger를 못 읽음)
  공개    seoks-ledger digest/out/<토>-tables.json → 서버 작업 seokonomy-week-pub가 허브 core/seokonomy/week/<토>-tables.json으로
          (숫자 표만 — 리포트 인용·증권사별 의견·보유 없음. --out-hub를 주면 바로 그 허브에 씀)

week.json 칸(S2 2절 + PLAN 2절)
  gists[≤6]        그 주 발행일마다 gist.json(lines·fringe·new_threads)
  thread_draft     threads/ledger.json의 week_draft(금 18:50 A 주간 실 초안)
  top_threads[8]   n7 많은 실 8 {id,status,n7,first,last,cards(최근 6)}
  why_tally        core/data/why/<미국날짜>.json 원인 카드 수(날짜별)
  reports          그 주 리포트 카드(pm.json type report) 전부 — 비공개
  lens             reports/lens/ledger.json(이번 주 바뀐 줄) + reports/lens/day/<날짜>.json — 인뎁스 재료
  score            core/fusion/scorecard.json(없으면 trust.json 요약)
  thesis           그 주 브리프 판의 meaning.line·regime·ifthen(판단 흐름)
  balance          core/brief/balance.json(있으면)
  miss             core/brief/miss/<날짜>.json(있으면) — 놓친 것
  f13              2·5·8·11월 접수 뒤 첫 토요일만 표시(자료는 guru13f — 여기선 표시만)
  numbers          숫자 성적표 — 계열마다 {key,label,last,d5,unit,asof} + 이번 주 실적 예상 대비 실제 + 예측시장 확률 1주 전→지금
  report_tally     증권가 집계 — 편수·분류·증권사 수·산업별 상향/유지/하향·지난주 대비·목표가 올린 곳−내린 곳(숫자만)
  delta            지난 호 대비 — 축 판정·실 목록(새로·사라짐)
  ifthen_fired     그 주 브리프 조건판 줄마다 지금 값·발동 여부
  wrong_preds      그 주 예측 중 채점에서 틀린 것(채점 줄이 있을 때)
  frames           면 장부(seoks-ledger frames/) 살아 있는 면마다 {id,rev,name,claim,rival,state,born,updated,next_check,
                   scenarios[{s,p,rule,looks_like,would_break}], official{rev,ref,next_check}(그 면의 최초 정식 보관본)} — 비공개(12/13 GPT 검토 석코노미 fix 1: 토 B가 장부를
                   못 읽어 기존 주장·rev와 충돌하던 문제). B는 이걸 보고 수정안(base_rev 붙임)을 드라이브 frames-patch.json에 둠
  indepth_first    인뎁스 후보 1순위(뇌 로직 9절 3 — 지금 알려도 의미 있는 놓침, core/seokonomy/indepth_candidates/<토>.json,
                   memory.py miss_review). 석코노미 적용일(12/12) 전·비상 전환 중엔 빈 목록. 새 칸 없이 기존 인뎁스 글 안에서 다룬다
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
DRIVE = 'seoks-drive:AI/석코노미/week'

# 숫자 성적표 계열(PLAN 2절 1) — (키, 토큰 계열, 이름). 토큰은 numfill 별칭·원천 그대로.
NUMBERS = [('spx', 'spx', 'S&P 500'), ('ndx', 'ndx', '나스닥 100'), ('sox', 'sox', '필라델피아 반도체'),
           ('igv', 'px:IGV', '소프트웨어(IGV)'), ('cibr', 'px:CIBR', '사이버보안(CIBR)'),
           ('us2y', 'us2y', '미 2년물'), ('us10y', 'us10y', '미 10년물'), ('hy', 'hy_oas', '하이일드 스프레드'),
           ('dxy', 'dxy', '달러 지수'), ('wti', 'wti', 'WTI'), ('gold', 'gold', '금'),
           ('breadth', 'rsp', '시장 폭(동일가중 RSP)')]
# 조건판 계열 → numfill 별칭(계약 2판 4절 ifthen.series)
IF_ALIAS = {'spx': 'spx', 'ndx': 'ndx', 'vix': 'vix', 'us10y': 'us10y', 'hy': 'hy_oas', 'dxy': 'dxy', 'wti': 'wti', 'gold': 'gold', 'kospi': 'kospi'}
ODDS_KEYS = ('fomc_next', 'recession_2026', 'recession_2027', 'cpi_mom_next', 'cpi_yoy_next')
BROKER_TAIL = re.compile(r'\s*(금융투자|투자증권|증권|리서치센터|리서치)$')
BROKER_SKIP = {'', '증권사미상', '미상', '?', '알수없음'}
IND_NAME = {'semi': '반도체', 'semiconductor': '반도체', 'semiconductors': '반도체', 'memory': '메모리',
            'ai-infrastructure': 'AI인프라', 'ai-infra': 'AI인프라', 'power-equipment': '전력', 'power': '전력',
            'credit': '신용', 'bond': '채권', 'korea-bond': '한국금리', 'us-equity': '미국증시', 'korea-equity': '한국증시',
            'taiwan-equity': '대만증시', 'defense': '방산', 'fiscal': '재정', 'insurance': '보험', 'software': '소프트웨어',
            'cyber': '사이버보안', 'cybersecurity': '사이버보안', 'ev': '전기차', 'battery': '2차전지', 'fx': '환율',
            'commodities': '원자재', 'crypto': '디지털자산', '전력·유틸리티': '전력'}


def broker_name(b):
    b = re.sub(r'\s+', '', str(b or ''))
    return None if b in BROKER_SKIP else (BROKER_TAIL.sub('', b) or b)


def ind_name(i):
    i = str(i or '').strip()
    return IND_NAME.get(i.lower(), IND_NAME.get(i, i)) or '기타'


VIEWDIR = {'up': 'up', 'keep': 'keep', 'hold': 'keep', 'down': 'down', 'new': 'new', 'none': None}


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def sat_of(now):
    """이번(또는 오늘) 토요일 날짜(KST)."""
    d = now.date()
    return d + dt.timedelta(days=(5 - d.weekday()) % 7)


def days(sat, mode):
    """재료 날짜(KST 발행일 기준). main·pre: 그 주 일~토, mid: 화~목."""
    if mode == 'mid':
        return [sat - dt.timedelta(days=k) for k in (4, 3, 2)]
    return [sat - dt.timedelta(days=k) for k in range(6, -1, -1)]


def asof_for(sat, mode, now):
    import today as T
    if mode == 'main':
        return T.last_us_before(sat).isoformat()
    return T.last_closed_us(now).isoformat()


# ── 비공개 재료(seoks-ledger) ──
def cards_of(ledger, ds, kind=None):
    out = []
    for d in ds:
        for name in ('am.json', 'pm.json'):
            doc = jload(os.path.join(ledger, 'digest', 'day', d.isoformat(), name)) or {}
            for c in (doc.get('cards') or []) if isinstance(doc, dict) else []:
                if isinstance(c, dict) and (kind is None or c.get('type') == kind or (kind == 'report' and c.get('kind') == 'report')):
                    out.append(dict(c, _day=d.isoformat()))
    return out


_PRE_BAD = re.compile(r'[0-9A-Za-z조만억천/.]$')


def num_ok(x):
    """카드 숫자가 설명 글(what)의 같은 숫자와 단위로 맞는지. 앞에 조·만·억·영문·'/'가 붙은 자리에서 잘린 숫자(예: 1조4,148 → 4148,
    GB300 대비 → 300 '대')는 False. 글에서 숫자를 못 찾으면 판단하지 않는다(True)."""
    if not isinstance(x, dict) or x.get('v') in (None, ''):
        return True
    v, u, what = str(x.get('v')), str(x.get('u') or ''), str(x.get('what') or '')
    try:
        f = float(v)
    except ValueError:
        return True
    ip, _, dp = v.partition('.')
    forms = {v, f'{int(ip):,}' + ('.' + dp if dp else '') if ip.lstrip('-').isdigit() else v, f'{f:,.0f}' if f == int(f) else f'{f:,}'}
    hit = False
    for fm in forms:
        for m in re.finditer(re.escape(fm), what):
            hit = True
            pre, post = what[:m.start()], what[m.end():]
            if (not pre or not _PRE_BAD.search(pre)) and (not post or not post[0].isdigit()) and (not u or post.lstrip().startswith(u)):
                return True
    return not hit


def clean_nums(c):
    bad = 0
    for x in c.get('nums') or []:
        if isinstance(x, dict) and not num_ok(x):
            x['bad'], x['v_raw'], x['v'] = 'unit', x.get('v'), None
            bad += 1
    if bad:
        c['nums_bad'] = bad
    return c


def gists(ledger, ds):
    out = []
    for d in ds:
        g = jload(os.path.join(ledger, 'digest', 'day', d.isoformat(), 'gist.json'))
        if isinstance(g, dict):
            out.append({'date': d.isoformat(), 'lines': g.get('lines') or [], 'fringe': g.get('fringe') or [], 'new_threads': g.get('new_threads') or []})
    return out


def _thr_ids(c):
    t = c.get('thr')
    return [t] if isinstance(t, str) else [x for x in (t or []) if isinstance(x, str)]


def threads(ledger, ds):
    """상위 실 — 12/11 고침: 실 목록은 허브 core/data/threads.json(목록), 한 주 움직임(n7)은 그 주 소화 카드의 thr 꼬리표로 센다.
    금요일 주간 실 초안(week_draft)은 RUN-digest 5번 경로 L/digest/threads/ledger.json(옛 L/threads/ledger.json도 읽음)."""
    defs = jload(os.path.join(HUB, 'core', 'data', 'threads.json')) or {}
    defs = defs.get('threads', []) if isinstance(defs, dict) else defs
    known = {t['id']: t for t in defs if isinstance(t, dict) and t.get('id')}
    led = {}
    for rel in (('digest', 'threads', 'ledger.json'), ('threads', 'ledger.json')):
        x = jload(os.path.join(ledger, *rel))
        if isinstance(x, dict):
            x = x.get('threads', x)
        if isinstance(x, list):
            x = {t.get('id'): t for t in x if isinstance(t, dict) and t.get('id')}
        if isinstance(x, dict) and x:
            led = x
            break
    prev_ds = [d - dt.timedelta(days=7) for d in ds]
    cnt, prev, first, last, recent = {}, {}, {}, {}, {}
    for c in cards_of(ledger, ds):
        for tid in _thr_ids(c):
            if tid.startswith('win-'):
                continue
            cnt[tid] = cnt.get(tid, 0) + 1
            first[tid] = min(first.get(tid, c['_day']), c['_day'])
            last[tid] = max(last.get(tid, c['_day']), c['_day'])
            if c.get('event_id'):
                recent.setdefault(tid, []).append(c['event_id'])
    for c in cards_of(ledger, prev_ds):
        for tid in _thr_ids(c):
            prev[tid] = prev.get(tid, 0) + 1
    ids = set(known) | set(led) | {t for t in cnt if t.startswith('new:')}
    rows = []
    for tid in ids:
        k, lg = known.get(tid) or {}, led.get(tid) if isinstance(led.get(tid), dict) else {}
        rows.append(dict(id=tid, name=k.get('name') or lg.get('name'), status=lg.get('status') or k.get('status'),
                         n7=cnt.get(tid, 0) or lg.get('n7') or 0, n7_prev=prev.get(tid, 0),
                         first=first.get(tid) or lg.get('first') or k.get('since'), last=last.get(tid) or lg.get('last'),
                         cards=(recent.get(tid) or lg.get('cards') or [])[-6:], week_draft=lg.get('week_draft')))
    lg_first = {k: v.get('first') for k, v in led.items() if isinstance(v, dict)}
    rows.sort(key=lambda r: (-(r['n7'] or 0), r['id']))
    draft = [{'id': r['id'], 'draft': r['week_draft']} for r in rows if r.get('week_draft')]
    w0 = ds[0].isoformat()
    new = [r['id'] for r in rows if r['n7'] and (r['id'].startswith('new:') or ((lg_first.get(r['id']) or known.get(r['id'], {}).get('since') or '') >= w0))]
    gone = [r['id'] for r in rows if not r['n7'] and r['n7_prev']]
    for r in rows:
        r.pop('week_draft', None)
    return [r for r in rows if r['n7']][:8], draft, new, gone


def lens(ledger, ds):
    base = os.path.join(ledger, 'reports', 'lens')
    led = jload(os.path.join(base, 'ledger.json'))
    w0 = ds[0].isoformat()
    if isinstance(led, dict):
        items = led.get('items') or led.get('lines') or led
        if isinstance(items, dict):
            items = [dict(v, id=k) if isinstance(v, dict) else {'id': k, 'v': v} for k, v in items.items()]
        if isinstance(items, list):
            led = [x for x in items if isinstance(x, dict) and str(x.get('updated') or x.get('last') or x.get('date') or w0) >= w0]
    dayf = {}
    for d in ds:
        x = jload(os.path.join(base, 'day', f'{d.isoformat()}.json'))
        if x is not None:
            dayf[d.isoformat()] = x
    return {'ledger': led, 'day': dayf}


# ── 증권가 집계(숫자만) ──
def _dir(v):
    if isinstance(v, dict):
        v = v.get('rating') or v.get('target')
    return VIEWDIR.get(str(v or '').lower())


def tally(cards):
    """리포트 카드 → 편수·분류·증권사 수·산업별 상향/유지/하향·목표가 올린 곳−내린 곳."""
    n = len(cards)
    brokers, cls, grade, ind = {}, {}, {}, {}
    tp_up = tp_down = 0
    for c in cards:
        r = c.get('report') or {}
        b = broker_name(r.get('broker') or ((c.get('src') or [{}])[0] or {}).get('name'))   # 12/11: 짧은·긴 이름 합침, 미상은 세지 않음
        if b:
            brokers[b] = brokers.get(b, 0) + 1
        cls[c.get('cls') or '기타'] = cls.get(c.get('cls') or '기타', 0) + 1
        g = r.get('grade') or ((c.get('src') or [{}])[0] or {}).get('grade') or '?'
        grade[g] = grade.get(g, 0) + 1
        v = r.get('view') if isinstance(r.get('view'), dict) else {'rating': r.get('view')}
        dr = _dir(v.get('rating'))
        for i in [ind_name((c.get('inds') or ['기타'])[0])]:   # 12/11: 카드 한 장은 첫 산업 하나에만(겹침 막기), 영어·한글 이름 하나로
            row = ind.setdefault(i, {'n': 0, 'up': 0, 'keep': 0, 'down': 0})
            row['n'] += 1
            if dr in ('up', 'keep', 'down'):
                row[dr] += 1
            elif dr == 'new':
                row['up'] += 1
        td = _dir(v.get('target'))
        tc = r.get('target_chg_pct')
        if td == 'up' or (isinstance(tc, (int, float)) and tc > 0):
            tp_up += 1
        elif td == 'down' or (isinstance(tc, (int, float)) and tc < 0):
            tp_down += 1
    sectors = sorted(({'sector': k, **v} for k, v in ind.items()), key=lambda x: -x['n'])
    return {'n': n, 'brokers': len(brokers), 'by_cls': cls, 'by_grade': grade, 'sectors': sectors[:15],
            'target_up': tp_up, 'target_down': tp_down, 'target_net': tp_up - tp_down}


def tally_delta(now, prev):
    if not prev.get('n'):
        return None   # 12/11: 지난주 자료가 없으면(1호) 비교 칸을 숨긴다 — '0에서 늘었다'로 보이지 않게
    pv = {s['sector']: s for s in prev.get('sectors') or []}
    out = []
    for s in now.get('sectors') or []:
        p = pv.get(s['sector']) or {'n': 0, 'up': 0, 'down': 0}
        out.append({'sector': s['sector'], 'n': s['n'], 'n_prev': p['n'], 'net': s['up'] - s['down'], 'net_prev': p['up'] - p['down']})
    return {'n_prev': prev.get('n', 0), 'target_net_prev': prev.get('target_net', 0), 'sectors': out}


# ── 공개 숫자(허브 풀) ──
def resolve(tok, asof):
    import numfill
    try:
        num, err = numfill.resolve(tok, asof)
    except Exception as e:  # noqa: BLE001
        return None, f'{type(e).__name__}'
    return (num, None) if num else (None, err)


def numbers(asof):
    rows = []
    for key, ser, label in NUMBERS:
        last, e1 = resolve(f'{ser}|last|num2', asof)
        d5, e2 = resolve(f'{ser}|d5|pct2', asof)
        rows.append({'key': key, 'label': label, 'tok_last': f'⟦{ser}|last|num2⟧', 'tok_d5': f'⟦{ser}|d5|pct2⟧',
                     'last': (last or {}).get('v'), 'd5': (d5 or {}).get('v'), 'unit': (d5 or {}).get('unit'),
                     'd5_text': (d5 or {}).get('d'), 'asof': (last or {}).get('asof'), 'missing': e1 or e2})
    return rows


def earnings_week(ds):
    c = jload(os.path.join(HUB, 'core', 'data', 'earnings_cal.json')) or {}
    cols = c.get('cols') or []
    ix = {k: i for i, k in enumerate(cols)}
    lo, hi = (ds[0] - dt.timedelta(days=1)).isoformat(), ds[-1].isoformat()
    out = []
    for r in c.get('rows') or []:
        try:
            d, s = r[ix['date']], r[ix['symbol']]
        except (KeyError, IndexError):
            continue
        if not (lo <= (d or '') <= hi):
            continue
        if 'top100' in ix and not r[ix['top100']]:
            continue
        ea, ee = r[ix['epsActual']], r[ix['epsEstimate']]
        ra, re_ = r[ix['revenueActual']], r[ix['revenueEstimate']]
        if ea is None and ra is None:
            continue
        surp = lambda a, e: round((a - e) / abs(e) * 100, 1) if isinstance(a, (int, float)) and isinstance(e, (int, float)) and e else None
        out.append({'date': d, 'sym': s, 'eps_surp_pct': surp(ea, ee), 'rev_surp_pct': surp(ra, re_)})
    return out


def _pavg(r):
    vals = [x for x in r[1:] if isinstance(x, dict)]
    keys = set().union(*[set(v) for v in vals]) if vals else set()
    return {kk: sum(v.get(kk, 0) for v in vals) / len(vals) for kk in keys}


def _roll_start(rows, jump=0.2):
    """'다음 회차' 시장은 회차가 지나면 새 시장으로 바뀐다(기록에 회차 칸이 없음). 하루 새 어느 결과든 확률이 jump 넘게 움직인
    마지막 날을 바뀐 날로 보고 그날부터 쓴다."""
    start = 0
    for i in range(1, len(rows)):
        a, b = _pavg(rows[i - 1]), _pavg(rows[i])
        if any(abs(b.get(kk, 0) - a.get(kk, 0)) > jump for kk in set(a) | set(b)):
            start = i
    return start


def odds_move(asof):
    e = jload(os.path.join(HUB, 'core', 'series', 'event_odds.json')) or {}
    h, ev = e.get('history') or {}, e.get('events') or {}
    wk = (dt.date.fromisoformat(asof) - dt.timedelta(days=7)).isoformat()
    out = []
    for k in ODDS_KEYS:
        rows = h.get(k) or []
        if not rows:
            continue
        now = rows[-1]
        if k.endswith('_next'):
            rows = rows[_roll_start(rows):]   # 12/11: 회차가 바뀐(12월→1월 회의) 앞 값과 잇지 않는다
        then = next((r for r in reversed(rows) if r[0] <= wk), rows[0])
        def p(r):
            vals = [x for x in r[1:] if isinstance(x, dict)]
            if not vals:
                return {}
            keys = set().union(*[set(v) for v in vals])
            return {kk: round(sum(v.get(kk, 0) for v in vals) / len(vals), 3) for kk in keys}
        a, b = p(then), p(now)
        top = max(b, key=b.get) if b else None
        same = then[0] == now[0]   # 회차가 이번 주에 바뀌어 비교할 앞 값이 없으면 '–'
        out.append({'key': k, 'title': (ev.get(k) or {}).get('title'), 'from_date': None if same else then[0], 'to_date': now[0],
                    'top': top, 'from': a.get(top) if top and not same else None, 'to': b.get(top) if top else None, 'p_from': a, 'p_to': b})
    return out


def editions(ds):
    out = []
    for d in ds:
        x = jload(os.path.join(HUB, 'core', 'brief', 'editions', f'{d.isoformat()}.json'))
        if isinstance(x, dict):
            out.append((d.isoformat(), x))
    return out


def ifthen_fired(eds, asof):
    import operator
    ops = {'>=': operator.ge, '<=': operator.le, '>': operator.gt, '<': operator.lt}
    out = []
    for ed, x in eds:
        for i, r in enumerate((x.get('brief') or {}).get('ifthen') or []):
            if not isinstance(r, dict) or r.get('series') not in IF_ALIAS or r.get('op') not in ops:
                continue
            num, err = resolve(f'{IF_ALIAS[r["series"]]}|last|num2', asof)
            v = (num or {}).get('v')
            try:
                fired = ops[r['op']](float(v), float(r['value'])) if v is not None else None
            except (TypeError, ValueError):
                fired = None
            out.append({'ed': ed, 'i': i, 'kind': r.get('kind'), 'series': r['series'], 'op': r['op'], 'value': r.get('value'),
                        'by': r.get('by'), 'now': v, 'fired': fired, 'if': r.get('if'), 'missing': err})
    return out


def wrong_preds(ds):
    ids = {f'P-brief-{d.isoformat()}' for d in ds}
    out = []
    p = os.path.join(HUB, 'core', 'fusion', 'outcomes.jsonl')
    if not os.path.exists(p):
        return out
    for line in open(p, encoding='utf-8'):
        try:
            x = json.loads(line)
        except ValueError:
            continue
        if x.get('kind') != 'grade':
            continue
        ref = str(x.get('ref') or '')
        if any(ref.startswith(k) for k in ids) and (x.get('score') == 0 or x.get('hit') is False):
            out.append({'ref': ref, 'value': x.get('value'), 'by': x.get('by')})
    return out


def prev_issue_delta(sat):
    prev = jload(os.path.join(HUB, 'core', 'seokonomy', 'issues', f'{(sat - dt.timedelta(days=7)).isoformat()}.json'))
    if not isinstance(prev, dict):
        return {'prev': None}
    if str(prev.get('v') or '1') not in ('1', ''):   # v2.1 지난 호(3호부터) — '지난주와 달라진 것' 재료: 축·전제 판정, 검증대 상태, 다음 대장 카드
        P, C, N = (prev.get(k) if isinstance(prev.get(k), dict) else {} for k in ('port', 'calls', 'next'))
        return {'prev': (sat - dt.timedelta(days=7)).isoformat(), 'v': prev.get('v'),
                'axes_prev': [{'axis': a.get('axis'), 'verdict': a.get('verdict')} for a in P.get('axes') or [] if isinstance(a, dict)],
                'premises_prev': [{'id': p.get('id'), 'verdict': p.get('verdict'), 'flag': p.get('flag')} for p in P.get('premises') or [] if isinstance(p, dict)],
                'calls_prev': [{'t': c.get('t'), 'status': c.get('status')} for c in (C.get('items') or []) + (C.get('carry') or []) if isinstance(c, dict)],
                'cands_prev': [{'sector': c.get('sector'), 'state': c.get('state')} for c in N.get('cands') or [] if isinstance(c, dict)]}
    v = prev.get('verdict') or {}
    return {'prev': (sat - dt.timedelta(days=7)).isoformat(),
            'axes_prev': [{'axis': a.get('axis'), 'move': a.get('move')} for a in v.get('axes') or [] if isinstance(a, dict)],
            'threads_prev': [t.get('title') for t in ((prev.get('story') or {}).get('threads') or []) if isinstance(t, dict)]}


def f13_week(sat):
    """2·5·8·11월 15일(13F 마감) 뒤 첫 토요일."""
    if sat.month not in (2, 5, 8, 11):
        return False
    first = dt.date(sat.year, sat.month, 15)
    first += dt.timedelta(days=(5 - first.weekday()) % 7)
    return sat == first


# ── 묶기 ──
FRAME_KEYS = ('id', 'rev', 'name', 'axis', 'claim', 'rival', 'state', 'born', 'updated', 'next_check')


def frames_for_week(ledger):
    """면 장부 살아 있는 면(버림 제외)의 주장·rev·활성 rule·만기만 — 보유·계좌 칸은 애초에 없음. 최초 보관본 rev(정식 표본)도 함께."""
    fdir = os.path.join(ledger, 'frames')
    origin = {}
    op = os.path.join(fdir, 'origins.jsonl')
    if os.path.exists(op):
        for ln in open(op, encoding='utf-8'):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get('kind') == 'frame-origin' and r.get('official') and r.get('frame') not in origin:   # 최초 정식 보관본만
                origin[r.get('frame')] = {'rev': r.get('rev'), 'ref': r.get('ref'), 'next_check': r.get('next_check')}
    out = []
    for p in sorted(glob.glob(os.path.join(fdir, '*.json'))):
        fr = jload(p)
        if not isinstance(fr, dict) or not fr.get('id') or fr.get('state') == '버림':
            continue
        row = {k: fr.get(k) for k in FRAME_KEYS if fr.get(k) is not None}
        row['scenarios'] = [{k: sc.get(k) for k in ('s', 'p', 'rule', 'looks_like', 'would_break') if sc.get(k) not in (None, '')}
                            for sc in fr.get('scenarios') or [] if isinstance(sc, dict)]
        if fr['id'] in origin:
            row['official'] = origin[fr['id']]
        out.append(row)
    return out


def indepth_first(sat):
    """그 주 인뎁스 후보 1순위 목록(memory.py miss_review가 씀) — 석코노미 적용일 전·비상 전환 중이면 []."""
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'thesis'))
        import imp_weights
        if not imp_weights.applies('seokonomy', sat.isoformat()):
            return []
    except Exception:  # noqa: BLE001
        return []
    doc = jload(os.path.join(HUB, 'core', 'seokonomy', 'indepth_candidates', f'{sat.isoformat()}.json')) or {}
    its = [x for x in (doc.get('items') or []) if isinstance(x, dict)]
    return sorted(its, key=lambda x: (x.get('rank') or 9, x.get('day') or ''))


def rank_shadow(ledger, ds, top=10):
    """석코노미 week 순위 그림자(전략실 판정 12/9 19:00 1-5, M1~M4용) — 그 주 사건·리포트 카드를 옛 순서(score+impact)와
    imp_weights.blend('seokonomy', 옛, I)로 한 번씩 줄 세워 순위만 남긴다. 지면 영향 없음(week.json 비공개 칸, 공개 표엔 숫자만).
    I는 장부 digest/day/<날짜>/imp.json(importance compute·preempt 소급)을 붙인다 — 없으면 그 카드는 옛 점수 그대로(blend가 I 없으면 옛 값)."""
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'thesis'))
        import imp_weights
        import importance as IM
        import rules
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'why': f'불러오기 실패: {type(e).__name__}'}
    cards, seen = [], set()
    for d in ds:
        cs = [c for c in cards_of(ledger, [d]) if c.get('type', 'event') in ('event', 'report') and c.get('event_id')]
        try:
            IM.attach(cs, IM.load_day(d.isoformat(), ledger))
        except Exception:  # noqa: BLE001
            pass
        for c in cs:
            if c['event_id'] not in seen:
                seen.add(c['event_id'])
                cards.append(c)

    def old(c):
        try:
            return float(c.get('score') or 0) + float(rules.impact(c) or 0)
        except Exception:  # noqa: BLE001
            return float(c.get('score') or 0)

    fill = imp_weights.fill_of(cards)   # 그 주 계산된 I 중앙값 — I 없는 카드가 옛 점수 그대로 앞서지 않게(12/10 검수 1)

    def new(c):
        return imp_weights.blend('seokonomy', old(c), imp_weights.imp_of(c), date=None, fill=fill, shadow=True)   # 적용일·비상 전환과 상관없이 그림자 셈(12/11 검수 4)
    a = [c['event_id'] for c in sorted(cards, key=lambda c: (-new(c), c['event_id']))]
    b = [c['event_id'] for c in sorted(cards, key=lambda c: (-old(c), c['event_id']))]
    w = imp_weights.load('seokonomy')
    return {'ok': True, 'cards': len(cards), 'scored': sum(1 for c in cards if imp_weights.imp_of(c) is not None),
            'weights': {'impact': w.get('impact'), 'preempt': w.get('preempt')}, 'applied': False,   # 석코노미 글감 순위는 세션이 고르고 코드 순위 자리가 없어 30:70은 그림자뿐(12/10 검수 11 — 사전등록에 명시)
            'apply_from_passed': imp_weights.applies('seokonomy', ds[-1].isoformat()),
            'new_top': a[:top * 2], 'old_top': b[:top * 2], 'same_top10': len(set(a[:top]) & set(b[:top])),
            'moved_in': [x for x in a[:top] if x not in b[:top]]}


def _norm_title(t):
    return re.sub(r'[\s\W_]+', '', str(t or '').lower())[:40]


def lineage(cards):
    """근거 계보(v2.1 판정 2 — final.md '근거 계보'): 같은 공시·같은 사례를 인용한 리포트 여럿은 '원천 사실 1 + 의견 n'.
    ① 같은 본문 카드(증권사 이름 표기만 다른 것 포함 — broker_name으로 합친 뒤 증권사+제목이 같으면) 먼저 하나로 합친다.
    ② 원천 키: 카드가 인용한 공시·사례 표시(report.cites·cite·fact_id·src_doc)가 있으면 그것, 없으면 (티커 묶음 + 단위 맞는 숫자 묶음)
       — 같은 공시를 옮긴 리포트는 같은 숫자를 싣는다. 숫자도 티커도 없으면 카드 하나가 원천 하나(합치지 않음 — 지어내지 않음).
    → {n_cards, dup_merged, facts, opinions, by_ind{산업:{facts,opinions}}, groups[원천 둘 이상 인용된 것: key·n·brokers·ind·cards]}"""
    seen, uniq, dup = set(), [], 0
    for c in cards:
        r = c.get('report') or {}
        b = broker_name(r.get('broker') or ((c.get('src') or [{}])[0] or {}).get('name')) or '?'
        url = ((c.get('src') or [{}])[0] or {}).get('url') or r.get('url') or r.get('doc_id')
        # 같은 본문: 문서 주소·id가 있으면 그것, 없으면 (증권사·날짜·전체 정규화 제목). 증권사 모르면 제목만으로 합치지 않음
        full = re.sub(r'[\s\W_]+', '', str(c.get('title') or c.get('head') or r.get('title') or '').lower())
        tk = ('url', str(url)) if url else ((b, c.get('_day'), full) if b != '?' and full else None)
        if tk and tk in seen:
            dup += 1
            continue
        seen.add(tk)
        uniq.append((b, c))
    # 원천 키(여러 개일 수 있음) → 카드 집합. facts = 고유 원천 수, opinions = 합친 뒤 카드 수(복수 인용으로 겹쳐 세지 않음)
    groups, ind_f, ind_o = {}, {}, {}
    for b, c in uniq:
        r = c.get('report') or {}
        cite = r.get('cites') or c.get('cite') or c.get('fact_id') or r.get('src_doc')
        keys = ['cite:' + str(x) for x in (cite if isinstance(cite, (list, tuple, set)) else [cite]) if x]
        if not keys:
            raw = c.get('tickers') or c.get('t')
            tks = sorted({str(x) for x in raw if x}) if isinstance(raw, (list, tuple, set)) else ([str(raw)] if raw else [])
            nums = sorted({f"{x.get('v')}{x.get('u') or ''}" for x in c.get('nums') or [] if isinstance(x, dict) and x.get('v') not in (None, '') and not x.get('bad')})
            keys = [('fact:' + ','.join(tks) + '#' + ','.join(nums)) if (tks and nums) else 'card:' + str(c.get('event_id') or id(c))]
        ind = ind_name((c.get('inds') or ['기타'])[0])
        cid = c.get('event_id') or id(c)
        ind_o.setdefault(ind, set()).add(cid)
        for key in keys:
            g = groups.setdefault(key, {'key': key, 'ids': set(), 'brokers': set(), 'ind': ind, 'cards': []})
            if cid not in g['ids']:
                g['ids'].add(cid)
                g['brokers'].add(b)
                if c.get('event_id'):
                    g['cards'].append(c['event_id'])
            ind_f.setdefault(g['ind'], set()).add(key)
    for g in groups.values():
        g['n'] = len(g['ids'])
    by_ind = {i: {'facts': len(ind_f.get(i, ())), 'opinions': len(ind_o.get(i, ()))} for i in set(ind_f) | set(ind_o)}
    multi = sorted((g for g in groups.values() if g['n'] > 1), key=lambda g: (-g['n'], g['key']))
    return {'n_cards': len(cards), 'dup_merged': dup, 'facts': len(groups), 'opinions': len(uniq),
            'by_ind': dict(sorted(by_ind.items(), key=lambda kv: (-kv[1]['opinions'], kv[0]))),
            'groups': [{'key': g['key'][:80], 'n': g['n'], 'brokers': len(g['brokers'] - {'?'}), 'ind': g['ind'], 'cards': g['cards'][:8]} for g in multi[:15]]}


def inner_doc(week, old=None):
    """지면에 안 나가는 내부 파일 core/seokonomy/inner/<토>.json(CONTRACT 13절 끝 — 동결 기간 그림자).
    threads = 그 주 크게 움직인 실(코드, 소화 카드 thr 꼬리표 n7 — 이름·날짜·건수만, 카드 원문 없음), eye·rule_cands 글은 B 1차가 채움
    (이미 채운 파일이면 글 칸은 그대로 둠), shadow = 순위 그림자 숫자."""
    old = old if isinstance(old, dict) else {}
    th = [{'title': t.get('name') or t.get('id'), 'id': t.get('id'), 'status': t.get('status'),
           'path': [x for x in (t.get('first'), t.get('last')) if x], 'n7': t.get('n7'), 'n7_prev': t.get('n7_prev'),
           'react': (next((o.get('react') for o in old.get('threads') or [] if isinstance(o, dict) and o.get('id') == t.get('id')), None) or [])}
          for t in week.get('top_threads') or []]
    now_ids = {t.get('id') for t in week.get('top_threads') or []}
    th += [dict(o, dropped=True) for o in old.get('threads') or [] if isinstance(o, dict) and o.get('react') and o.get('id') not in now_ids]   # 순위에서 빠져도 쓴 글은 남김
    eye = old.get('eye') if isinstance(old.get('eye'), dict) else {'right': [], 'wrong': [], 'why': None}
    # from(오답 ref) 기준으로 최신 오답과 합침 — 채운 글은 남기고, 저녁 재실행에서 새 오답도 들어오게(12/13 두 번째 시각)
    oldrc = {x.get('from'): x for x in old.get('rule_cands') or [] if isinstance(x, dict)}
    rc = [oldrc.get(w.get('ref')) or {'text': None, 'from': w.get('ref')} for w in week.get('wrong_preds') or []][:6]
    rc += [x for f, x in oldrc.items() if x.get('text') and f not in {y['from'] for y in rc}]
    rs = week.get('rank_shadow') or {}
    return {'v': 1, 'sat': week['sat'], 'made': week['made'], 'note': '지면에 안 나감 — 뇌 로직 동결(12/15~1/15) 동안 그림자. 글 칸(eye·rule_cands.text·threads.react)은 B 1차가 채움',
            'threads': th, 'eye': eye, 'rule_cands': rc,
            'shadow': {'applied': False, 'top10_diff': (10 - rs['same_top10']) if rs.get('ok') and rs.get('same_top10') is not None else None,
                       'moved_in': len(rs.get('moved_in') or []) if rs.get('ok') else None}}


def build(ledger, sat, mode, now):
    ds = days(sat, mode)
    asof = asof_for(sat, mode, now)
    reps = [clean_nums(c) for c in cards_of(ledger, ds, 'report')]   # 12/11: 단위 깨진 숫자는 비움
    prev_ds = [d - dt.timedelta(days=7) for d in ds]
    t_now, t_prev = tally(reps), tally(cards_of(ledger, prev_ds, 'report'))
    top, draft, new_thr, gone_thr = threads(ledger, ds)
    eds = editions(ds)
    why = {}
    for d in ds:
        w = jload(os.path.join(HUB, 'core', 'data', 'why', f'{d.isoformat()}.json'))
        if w is not None:
            why[d.isoformat()] = len(w.get('cards') or w.get('items') or []) if isinstance(w, dict) else len(w)
    nums = {'series': numbers(asof), 'earnings': earnings_week(ds), 'odds': odds_move(asof)}
    delta = dict(prev_issue_delta(sat), threads_new=new_thr, threads_gone=gone_thr)
    fired = ifthen_fired(eds, asof)
    wrong = wrong_preds(ds)
    score = jload(os.path.join(HUB, 'core', 'fusion', 'scorecard.json'))
    if score is None:
        tr = jload(os.path.join(HUB, 'core', 'fusion', 'trust.json')) or {}
        score = {'from': 'trust.json', 'keys': list(tr)[:20]}
    miss = {d.isoformat(): m for d in ds for m in [jload(os.path.join(HUB, 'core', 'brief', 'miss', f'{d.isoformat()}.json'))] if m is not None}
    week = {
        'v': 1, 'sat': sat.isoformat(), 'mode': mode, 'asof': asof, 'made': now.isoformat(timespec='minutes'),
        'range': f'{ds[0].month}/{ds[0].day}~{ds[-1].month}/{ds[-1].day}', 'days': [d.isoformat() for d in ds],
        'gists': gists(ledger, ds), 'thread_draft': draft, 'top_threads': top, 'why_tally': why,
        'reports': reps if mode != 'pre' or reps else [], 'lens': lens(ledger, ds) if mode != 'mid' else None,
        'score': score, 'thesis': [{'ed': ed, 'line': (x.get('front') or {}).get('meaning', {}).get('line'),
                                    'regime': (x.get('brief') or {}).get('regime'), 'ifthen': (x.get('brief') or {}).get('ifthen')} for ed, x in eds],
        'balance': jload(os.path.join(HUB, 'core', 'brief', 'balance.json')), 'miss': miss, 'f13': f13_week(sat),
        'numbers': nums, 'report_tally': dict(t_now, vs_prev=tally_delta(t_now, t_prev)),
        'delta': delta, 'ifthen_fired': fired, 'wrong_preds': wrong,
        'frames': frames_for_week(ledger) if mode != 'mid' else [],   # 12/13 GPT 검토 — 비공개 묶음에만(공개 표엔 없음)
        'indepth_first': indepth_first(sat) if mode != 'mid' else [],
        'rank_shadow': rank_shadow(ledger, ds) if mode != 'mid' else None,   # 12/9 판정 1-5 — 순위만, 지면 영향 없음
        'lineage': lineage(reps),   # 12/13 v2.1 판정 2 — 원천 사실 1 + 의견 n(비공개 묶음엔 카드 id까지)
    }
    tables = {
        'v': 1, 'sat': sat.isoformat(), 'mode': mode, 'asof': asof, 'made': week['made'], 'range': week['range'],
        'numbers': nums, 'report_tally': {k: week['report_tally'][k] for k in ('n', 'brokers', 'by_cls', 'by_grade', 'sectors', 'target_up', 'target_down', 'target_net', 'vs_prev')},
        'delta': delta, 'ifthen_fired': [{k: r[k] for k in ('ed', 'kind', 'series', 'op', 'value', 'by', 'now', 'fired')} for r in fired],
        'wrong_preds': len(wrong), 'f13': week['f13'],
        'rank_shadow': {k: (week['rank_shadow'] or {}).get(k) for k in ('cards', 'scored', 'same_top10', 'applied')} if week.get('rank_shadow') else None,   # 공개 — 숫자만
        'lineage': {k: week['lineage'][k] for k in ('n_cards', 'dup_merged', 'facts', 'opinions', 'by_ind')},   # 공개 — 숫자만(원천 키·카드 id 없음)
    }
    return week, tables


def drive_copy(path, sat):
    if not shutil.which('rclone'):
        return 'rclone 없음 — 드라이브 건너뜀'
    r = subprocess.run(['rclone', 'copy', path, f'{DRIVE}/{sat}/'], capture_output=True, text=True, timeout=120)
    return 'drive ok' if r.returncode == 0 else f'drive 실패: {(r.stderr or "").strip()[:160]}'


def cmd_build(a):
    now = dt.datetime.fromisoformat(a.now).replace(tzinfo=KST) if a.now else dt.datetime.now(KST)
    sat = dt.date.fromisoformat(a.sat) if a.sat else sat_of(now)
    week, tables = build(a.ledger, sat, a.mode, now)
    out = os.path.join(a.ledger, 'digest', 'out')
    name = f'{sat.isoformat()}-{"mid" if a.mode == "mid" else "week"}.json'
    jsave(os.path.join(out, name), week)
    if a.mode != 'mid':
        jsave(os.path.join(out, f'{sat.isoformat()}-tables.json'), tables)
        if a.out_hub:
            jsave(os.path.join(a.out_hub, 'core', 'seokonomy', 'week', f'{sat.isoformat()}-tables.json'), tables)
            if a.mode == 'main':   # 12/13 v2.1 판정 2 — 내부 파일(지면 밖)
                ip = os.path.join(a.out_hub, 'core', 'seokonomy', 'inner', f'{sat.isoformat()}.json')
                jsave(ip, inner_doc(week, jload(ip)))
    msg = ''
    if a.drive:
        msg = ' · ' + drive_copy(os.path.join(out, name), sat.isoformat())
    miss = sum(1 for r in tables['numbers']['series'] if r.get('missing'))
    print(f'week {a.mode} {sat} · 리포트 {week["report_tally"]["n"]} · 요지 {len(week["gists"])} · 실 {len(week["top_threads"])}'
          f' · 숫자 {len(tables["numbers"]["series"]) - miss}/{len(tables["numbers"]["series"])} · 조건판 {len(week["ifthen_fired"])}{msg}')
    return 0


def cmd_pub(a):
    """허브 쪽(seokonomy-week-pub): seoks-ledger 체크아웃의 tables → core/seokonomy/week/<토>-tables.json"""
    now = dt.datetime.now(KST)
    sat = dt.date.fromisoformat(a.sat) if a.sat else sat_of(now)
    src = os.path.join(a.ledger, 'digest', 'out', f'{sat.isoformat()}-tables.json')
    t = jload(src)
    if not isinstance(t, dict):
        print(f'표 없음({src}) — 건너뜀')
        return 0
    jsave(os.path.join(HUB, 'core', 'seokonomy', 'week', f'{sat.isoformat()}-tables.json'), t)
    print(f'공개 표 {sat} → core/seokonomy/week/')
    return 0


def selftest():
    import tempfile
    L = tempfile.mkdtemp()
    sat = dt.date(2026, 12, 12)
    d = os.path.join(L, 'digest', 'day', '2026-12-10')
    os.makedirs(d)
    jsave(os.path.join(d, 'pm.json'), {'cards': [
        {'event_id': 'card:report:a', 'type': 'report', 'cls': '반도체', 'inds': ['반도체'], 'src': [{'name': '갑증권', 'grade': 'A'}],
         'report': {'broker': '갑증권', 'view': {'rating': 'up', 'target': 'up'}, 'target_chg_pct': 12.0}},
        {'event_id': 'card:report:b', 'type': 'report', 'cls': '소프트웨어', 'inds': ['소프트웨어'], 'src': [{'name': '을증권', 'grade': 'B'}],
         'report': {'broker': '을증권', 'view': {'rating': 'down', 'target': 'down'}}},
        {'event_id': 'news:x', 'type': 'event', 'claim': '사건'}]})
    jsave(os.path.join(d, 'gist.json'), {'lines': [{'text': '요지'}], 'fringe': ['f1']})
    os.makedirs(os.path.join(L, 'threads'))
    jsave(os.path.join(L, 'threads', 'ledger.json'), {'memory-cycle': {'status': 'hot', 'n7': 5, 'first': '2026-12-09', 'last': '2026-12-11', 'week_draft': '초안'}})
    week, tables = build(L, sat, 'main', dt.datetime(2026, 12, 12, 8, 32, tzinfo=KST))
    t = week['report_tally']
    assert t['n'] == 2 and t['brokers'] == 2 and t['target_net'] == 0 and t['target_up'] == 1, t
    assert {s['sector']: (s['up'], s['down']) for s in t['sectors']} == {'반도체': (1, 0), '소프트웨어': (0, 1)}, t['sectors']
    assert week['thread_draft'] == [{'id': 'memory-cycle', 'draft': '초안'}] and week['delta']['threads_new'] == ['memory-cycle']
    assert 'reports' not in tables and '갑증권' not in json.dumps(tables, ensure_ascii=False), '공개 표에 증권사 이름 금지'
    # 12/13 GPT 검토 석코노미 fix 1 — 면 장부: 살아 있는 면의 주장·rev·rule·만기만, 버림 제외, 공개 표엔 없음
    os.makedirs(os.path.join(L, 'frames'))
    jsave(os.path.join(L, 'frames', 'F-a.json'), {'id': 'F-a', 'rev': 2, 'claim': '주장', 'next_check': '2026-12-26', 'state': '살아 있음',
                                                  'scenarios': [{'s': '기본', 'p': 0.6, 'rule': 'px:MU>1'}, {'s': '깨짐', 'p': 0.4, 'rule': 'else', 'would_break': 'x'}]})
    jsave(os.path.join(L, 'frames', 'F-b.json'), {'id': 'F-b', 'rev': 1, 'state': '버림', 'scenarios': []})
    with open(os.path.join(L, 'frames', 'origins.jsonl'), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'kind': 'frame-origin', 'frame': 'F-a', 'rev': 1, 'official': True, 'ref': '2026-12-12', 'next_check': '2026-12-26'}) + '\n')
    w2, t2 = build(L, sat, 'main', dt.datetime(2026, 12, 12, 8, 32, tzinfo=KST))
    assert [f['id'] for f in w2['frames']] == ['F-a'] and w2['frames'][0]['rev'] == 2 and w2['frames'][0]['official']['rev'] == 1, w2['frames']
    assert w2['frames'][0]['scenarios'][1]['rule'] == 'else' and 'frames' not in t2 and '주장' not in json.dumps(t2, ensure_ascii=False)
    assert week['asof'] == '2026-12-11' and len(tables['numbers']['series']) == len(NUMBERS)
    mid, _ = build(L, sat, 'mid', dt.datetime(2026, 12, 10, 20, 50, tzinfo=KST))
    assert mid['days'] == ['2026-12-08', '2026-12-09', '2026-12-10'] and mid['report_tally']['n'] == 2 and mid['lens'] is None
    assert f13_week(dt.date(2026, 2, 21)) and not f13_week(dt.date(2026, 2, 14)) and not f13_week(sat)
    assert week['indepth_first'] == [] or all('rank' in x for x in week['indepth_first'])
    # 뇌 로직 7-1: 인뎁스 후보 1순위 — 적용일(12/12) 전 토요일은 빈 목록, 뒤엔 파일 그대로 1순위부터
    cd = os.path.join(HUB, 'core', 'seokonomy', 'indepth_candidates')
    p = os.path.join(cd, '2099-01-03.json')
    made = not os.path.exists(p)
    try:
        if made:
            jsave(p, {'sat': '2099-01-03', 'items': [{'rank': 2, 'id': 'b'}, {'rank': 1, 'id': 'a', 'day': '2098-12-30'}]})
        assert [x['id'] for x in indepth_first(dt.date(2099, 1, 3))] == ['a', 'b']
        assert indepth_first(dt.date(2026, 12, 5)) == []
    finally:
        if made:
            os.remove(p)
            try:
                os.rmdir(cd)
            except OSError:
                pass
    # 12/9 판정 1-5: 석코노미 week 순위 그림자 — 숫자만 공개 표, id는 비공개 week에만
    rs = week['rank_shadow']
    assert rs['ok'] and rs['cards'] == 3 and set(rs['old_top']) == {'card:report:a', 'card:report:b', 'news:x'}, rs
    assert set(tables['rank_shadow']) == {'cards', 'scored', 'same_top10', 'applied'} and 'card:' not in json.dumps(tables['rank_shadow'])
    jsave(os.path.join(d, 'imp.json'), {'cards': {'news:x': {'I': 99.0}}})
    rs2 = rank_shadow(L, [dt.date(2026, 12, 10)])
    # 검수 1: I 없는 두 장은 그 주 중앙값(=99)으로 섞임 — 옛 점수 그대로 앞서지 않고 같은 I에서 옛 점수 순
    assert rs2['scored'] == 1 and rs2['new_top'] == rs2['old_top'], rs2
    jsave(os.path.join(d, 'imp.json'), {'cards': {'news:x': {'I': 99.0}, 'card:report:a': {'I': 10.0}, 'card:report:b': {'I': 10.0}}})
    rs2 = rank_shadow(L, [dt.date(2026, 12, 10)])
    assert rs2['scored'] == 3 and rs2['new_top'][0] == 'news:x', rs2           # I 높은 카드가 30:70 순위에서 앞으로
    # 12/13 근거 계보 — 같은 숫자·티커를 옮긴 리포트 셋 = 원천 1 + 의견 3, 같은 증권사 같은 제목(표기만 다름)은 하나로
    lc = [{'event_id': 'r1', 'title': '메모리 값 상승', 'tickers': ['MU'], 'nums': [{'v': '12', 'u': '%'}], 'inds': ['memory'], 'report': {'broker': '갑증권'}},
          {'event_id': 'r2', 'title': '메모리 값 상승 ', 'tickers': ['MU'], 'nums': [{'v': '12', 'u': '%'}], 'inds': ['memory'], 'report': {'broker': '갑 금융투자'}},
          {'event_id': 'r3', 'title': '마이크론 실적', 'tickers': ['MU'], 'nums': [{'v': '12', 'u': '%'}], 'inds': ['memory'], 'report': {'broker': '을증권'}},
          {'event_id': 'r4', 'title': '다른 글', 'tickers': ['MU'], 'nums': [{'v': '12', 'u': '%'}], 'inds': ['memory'], 'report': {'broker': '병증권'}},
          {'event_id': 'r5', 'title': '숫자 없는 글', 'inds': ['software'], 'report': {'broker': '갑증권'}}]
    lg = lineage(lc)
    assert (lg['dup_merged'], lg['facts'], lg['opinions']) == (1, 2, 4) and lg['groups'][0]['n'] == 3 and lg['groups'][0]['brokers'] == 3, lg
    assert lg['by_ind'] == {'메모리': {'facts': 1, 'opinions': 3}, '소프트웨어': {'facts': 1, 'opinions': 1}}, lg['by_ind']
    wk = {'sat': '2026-12-19', 'made': 'x', 'top_threads': [{'id': 'memory-cycle', 'name': '메모리', 'first': '2026-12-15', 'last': '2026-12-18', 'n7': 4, 'n7_prev': 1}],
          'wrong_preds': [{'ref': 'P-brief-2026-12-16#1'}], 'rank_shadow': {'ok': True, 'same_top10': 7, 'moved_in': ['a', 'b', 'c']}}
    ind = inner_doc(wk)
    assert ind['threads'][0]['path'] == ['2026-12-15', '2026-12-18'] and ind['shadow'] == {'applied': False, 'top10_diff': 3, 'moved_in': 3}
    assert ind['rule_cands'] == [{'text': None, 'from': 'P-brief-2026-12-16#1'}] and ind['eye'] == {'right': [], 'wrong': [], 'why': None}
    kept = inner_doc(wk, {'eye': {'right': ['가'], 'wrong': [], 'why': '나'}, 'rule_cands': [{'text': '규칙', 'from': 'x'}], 'threads': [{'id': 'memory-cycle', 'react': ['값 +3%']}]})
    assert kept['eye']['why'] == '나' and [x['text'] for x in kept['rule_cands']] == [None, '규칙'] and kept['threads'][0]['react'] == ['값 +3%'], kept
    lg2 = lineage([{'event_id': 'x1', 'tickers': 'AAA', 'nums': [{'v': '5', 'u': '%'}], 'report': {'broker': '갑'}},
                   {'event_id': 'x2', 'tickers': 'BBB', 'nums': [{'v': '5', 'u': '%'}], 'report': {'broker': '을'}},
                   {'event_id': 'x3', 'report': {'cites': ['A', 'B']}}, {'event_id': 'x4', 'report': {'cites': ['A']}},
                   {'event_id': 'x5', 'title': '같은 제목'}, {'event_id': 'x6', 'title': '같은 제목'}])
    assert lg2['facts'] == 6 and lg2['opinions'] == 6 and lg2['dup_merged'] == 0, lg2   # 다른 티커 안 합침·A·B 둘·증권사 모르면 제목으로 안 합침
    wk2 = dict(wk, wrong_preds=[{'ref': 'P1'}, {'ref': 'P2'}], top_threads=[])
    k2 = inner_doc(wk2, {'rule_cands': [{'text': None, 'from': 'P1'}, {'text': '쓴 글', 'from': 'P0'}], 'threads': [{'id': 'old', 'react': ['남김']}]})
    assert [x['from'] for x in k2['rule_cands']] == ['P1', 'P2', 'P0'] and k2['threads'][0]['dropped'], k2
    print('week selftest 통과 —', L)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        return selftest()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build'); b.add_argument('--ledger', required=True); b.add_argument('--sat'); b.add_argument('--now')
    b.add_argument('--mode', default='main', choices=('main', 'pre', 'mid')); b.add_argument('--drive', action='store_true'); b.add_argument('--out-hub')
    p = sub.add_parser('pub'); p.add_argument('--ledger', required=True); p.add_argument('--sat')
    a = ap.parse_args()
    return cmd_build(a) if a.cmd == 'build' else cmd_pub(a)


if __name__ == '__main__':
    sys.exit(main() or 0)
