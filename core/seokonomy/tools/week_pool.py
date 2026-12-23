#!/usr/bin/env python3
"""석코노미 주간 합산 묶음 + 깊이 주제 후보 셋 (2026-12-13 재기획 final.md 결정 4·9, 자료석 seat-data.md 3절 — 토큰 0, 표준 라이브러리만).

쓰는 법(서버 토 07:00 seokonomy-pool — 편입·켜기는 전략실이 정함):
  python3 core/seokonomy/tools/week_pool.py [--sat 토] [--ledger /경로/seoks-ledger] [--out 파일] [--private 파일]
  → 공개 core/seokonomy/week/<토>-pool.json(숫자·회사 이름·요지만) — 편집장(토 08:35 B 1차)이 읽는 재료
    비공개 몫(어닝콜 풀이·렌즈·글로벌 리서치·소화 카드 원문 요지)은 --private 파일(기본 <ledger>/seokonomy/pool/<토>.json)에만.

칸 아홉(seat-data.md 3-1) — 입력이 없으면 그 칸은 {"missing": 까닭}으로 두고 나머지는 계속(손상된 날도 정상처럼 보이지 않게)
  calls_tone       어닝콜 풀이(비공개 radar/calls_ko): 콜 수·공급 '빠듯' 수·이익률 가이던스 올림/내림(11/20 앞뒤)·마진 질문 비중
  lens_week        렌즈 논리 장부(비공개 reports/lens/day/<날짜>.json): 논제마다 강해짐·약해짐 횟수
  lead_vs_est      대장 업종 판(core/brief/lead/<토>.json) × 야후 추정(core/data/yf_est.json): 값 순위와 추정 변화가 같은 편인가
  etf_week         Active ETF 판(core/etf/hist/<날짜>.json flow): 그 주 신규·매수·매도·편출 합
  analyst_diverge  애널리스트 갈림(core/data/analyst_view.json): 상위 증권사가 전체보다 더 강세·약세
  surprise_week    실적 서프라이즈(core/data/earnings_season.json): 그 주 발표 중 EPS 서프라이즈 큰 것
  index_events     지수 변경(core/data/index_changes.json): 주요 지수 편입·편출
  global_tags      글로벌 리서치(비공개 reports/global/index.json): 그 주 편수·하우스·꼬리표
  unseen_cards     소화 카드(비공개 digest/day/<날짜>/am·pm.json + imp.json): 중요도 상위인데 그 주 브리프 판에 안 실린 것

깊이 주제 후보(depth_topics) — 12/13 v2.1 배점 초안(v21_score: 논리 30·연결 25·경쟁 설명 20·새 개념 15·확인 10, 질문 유형 힌트)으로 줄 세움: 회사(티커)를 업종으로 묶고, 서로 다른 자료 셋 이상이 같은 업종을 가리키는 곳에 점수.
  같은 쪽(강세·약세)을 가리키면 '모임', 엇갈리면 '갈림'(갈림에 가점 — 깊이는 이어야 답이 나오는 물음). 그 업종 이름이 그 주
  브리프 본문에 많이 나왔으면 감점(겹침 검사를 통과할 수 있는 것만 위로). 상위 셋을 편집장에게 — 고르지 않은 둘은 다음 주 후보.
"""
import datetime as dt
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
P = lambda *a: os.path.join(ROOT, *a)


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def arg(A, k, d=None):
    return A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else d


def week_days(sat):
    s = dt.date.fromisoformat(sat)
    return [(s - dt.timedelta(days=k)).isoformat() for k in range(6, -1, -1)]   # 일~토


def profile():
    d = load(P('core', 'data', 'companies', 'us_profile.json'), {}) or {}
    cols = d.get('cols') or []
    out = {}
    for r in d.get('rows') or []:
        x = dict(zip(cols, r))
        if x.get('t'):
            out[x['t']] = {'ko': x.get('name_ko') or x.get('name'), 'ind': x.get('industry_ko') or x.get('industry') or '', 'sec': x.get('sector') or ''}
    return out


PROF = {}


def ind_of(t):
    return (PROF.get(t) or {}).get('ind') or ''


# ---------- 칸 아홉 ----------
def calls_tone(ledger, sat):
    cdir = os.path.join(ledger, 'radar', 'calls_ko') if ledger else ''
    fs = sorted(glob.glob(os.path.join(cdir, '*.json'))) if cdir else []
    if not fs:
        return {'missing': '어닝콜 풀이 없음(비공개 radar/calls_ko — 서버에서만)'}, {}
    cut = '2026-11-20'
    n = tight = 0
    gd = {'early': Counter(), 'late': Counter()}
    qa_tot = Counter(); qa_m = Counter(); lower = []; per = {}
    for f in fs:
        d = load(f, {}) or {}
        t, tone, day = d.get('ticker'), d.get('tone') or {}, str(d.get('call_date') or '')
        if not t or not day or day > sat:
            continue
        n += 1
        side = 'late' if day >= cut else 'early'
        sup = str(tone.get('supply') or '')
        if re.search(r'tight|빠듯|short', sup, re.I):
            tight += 1
        g = str(tone.get('guide_dir') or '')
        gd[side][g] += 1
        if g == 'lower':
            lower.append(t)
        qa = d.get('qa') or []
        qa_tot[side] += len(qa)
        qa_m[side] += sum(1 for q in qa if re.search(r'margin|마진|이익률|cost|비용|pric|가격', json.dumps(q, ensure_ascii=False), re.I))
        per[t] = {'guide': g, 'tight': bool(re.search(r'tight|빠듯|short', sup, re.I))}
    pub = {'n': n, 'tight': tight, 'cut': cut,
           'guide': {k: {'raise': v['raise'], 'lower': v['lower'], 'n': sum(v.values())} for k, v in gd.items()},
           'margin_q_share': {k: round(100 * qa_m[k] / qa_tot[k], 1) if qa_tot[k] else None for k in gd},
           'lower_after_cut': sorted(t for t in lower if (per.get(t) or {}).get('guide') == 'lower')[:20],
           'note': '건수는 코드가 다시 셈(견본 숫자는 자료석 값 — 12/13 판정)'}
    sig = {t: (-1 if v['guide'] == 'lower' else 1 if v['guide'] == 'raise' else 0) for t, v in per.items()}
    return pub, sig


def lens_week(ledger, sat):
    days = week_days(sat)
    fs = [os.path.join(ledger, 'reports', 'lens', 'day', f'{d}.json') for d in days] if ledger else []
    fs = [f for f in fs if os.path.exists(f)]
    if not fs:
        return {'missing': '렌즈 장부 없음(비공개 reports/lens/day — 서버에서만)'}
    cnt = defaultdict(Counter)
    for f in fs:
        d = load(f, {}) or {}
        rows = d.get('changes') or d.get('rows') or d.get('items') or (d if isinstance(d, list) else [])
        for r in rows if isinstance(rows, list) else []:
            if not isinstance(r, dict):
                continue
            tid = r.get('thesis') or r.get('id') or r.get('t') or r.get('ref')
            mv = str(r.get('move') or r.get('dir') or r.get('change') or '')   # ref·line 모양은 방향 칸이 없어 건수만(other) — 글에서 방향을 짐작하지 않음(12/22)
            k = 'up' if re.search(r'strong|up|강', mv) else 'down' if re.search(r'weak|down|약', mv) else 'other'
            if tid:
                cnt[tid][k] += 1
    if not cnt:
        return {'missing': f'렌즈 파일 {len(fs)}개를 읽었으나 줄 모양을 못 알아봄(형식 확인 필요)'}
    return {'days': len(fs), 'theses': {k: dict(v) for k, v in sorted(cnt.items())}}


def lead_vs_est(sat):
    L = load(P('core', 'brief', 'lead', f'{sat}.json')) or load(sorted(glob.glob(P('core', 'brief', 'lead', '20*.json')))[-1] if glob.glob(P('core', 'brief', 'lead', '20*.json')) else '', None)
    Y = load(P('core', 'data', 'yf_est.json'), {}) or {}
    Y2 = load(P('core', 'data', 'yf_est_sp500.json'), {}) or {}   # 12/13 판정 1 — S&P 500 나머지(앞 명부가 우선)
    sys.path.insert(0, P('core', 'data'))
    import yf_est as _yf
    Y = dict(Y, data=dict(_yf.fresh_rows(Y2.get('data') or {}, sat)[0], **(Y.get('data') or {})))   # 토 기준 5일 안 행만
    if not L:
        return {'missing': '대장 업종 판 없음(core/brief/lead)'}, {}
    est = {t: (v.get('derived') or {}) for t, v in (Y.get('data') or {}).items()}
    by_ind = defaultdict(list)
    for t, d in est.items():
        if d.get('trend30_pct') is not None and ind_of(t):
            by_ind[ind_of(t)].append(d['trend30_pct'])
    groups = []
    for g in ([L.get('lead')] if isinstance(L.get('lead'), dict) else []) + (L.get('chase') or []) + (L.get('weak') or []):
        if not isinstance(g, dict):
            continue
        ts = [x.get('t') for x in g.get('leaders') or [] if x.get('t')]
        tr = [est[t]['trend30_pct'] for t in ts if t in est and est[t].get('trend30_pct') is not None]
        med = sorted(tr)[len(tr) // 2] if tr else None
        groups.append({'name': g.get('name'), 'rank': g.get('rank'), 'score': g.get('score'), 'rel_m1': (g.get('rel') or {}).get('m1'),
                       'est30_med': med, 'est_n': len(tr), 'same_side': None if med is None else ((med > 0) == (((g.get('rel') or {}).get('m1') or 0) > 0))})
    top_up = sorted(((t, d['trend30_pct']) for t, d in est.items() if d.get('trend30_pct') is not None), key=lambda x: -x[1])
    sig = {t: (1 if v > 3 else -1 if v < -3 else 0) for t, v in top_up}
    return {'asof': L.get('asof'), 'groups': groups, 'est_up': [{'t': t, 'pct': round(v, 1)} for t, v in top_up[:8]],
            'est_down': [{'t': t, 'pct': round(v, 1)} for t, v in top_up[-6:][::-1]]}, sig


def etf_week(sat):
    days = week_days(sat)
    tot = defaultdict(Counter); seen = 0
    for d in days:
        h = load(P('core', 'etf', 'hist', f'{d}.json'))
        if not h:
            continue
        seen += 1
        for f in h.get('flow') or []:
            for k in ('new', 'buy', 'sell', 'out'):
                tot[f.get('t')][k] += int(f.get(k) or 0)
    if not seen:
        return {'missing': 'ETF 판 없음(core/etf/hist)'}, {}
    rank = lambda k, n=8: [{'t': t, 'n': c[k]} for t, c in sorted(tot.items(), key=lambda kv: -kv[1][k]) if c[k]][:n]
    net = {t: c['new'] + c['buy'] - c['sell'] - c['out'] for t, c in tot.items()}
    sig = {t: (1 if v >= 3 else -1 if v <= -3 else 0) for t, v in net.items()}
    return {'days': seen, 'new': rank('new'), 'buy': rank('buy'), 'sell': rank('sell'), 'out': rank('out')}, sig


def analyst_diverge():
    A = load(P('core', 'data', 'analyst_view.json'), {}) or {}
    if not A.get('data'):
        return {'missing': '애널리스트 판 없음(core/data/analyst_view.json)'}, {}
    sc = lambda x: ((x or {}).get('buy', 0) - (x or {}).get('sell', 0)) / max(1, (x or {}).get('n', 0))
    bull, bear, sig = [], [], {}
    for t, v in A['data'].items():
        if not v.get('diverge'):
            continue
        dlt = sc(v.get('top')) - sc(v.get('all'))
        (bull if dlt > 0 else bear).append({'t': t, 'top': (v.get('top') or {}).get('label'), 'all': (v.get('all') or {}).get('label')})
        sig[t] = 1 if dlt > 0 else -1
    return {'at': A.get('at'), 'top_more_bull': bull[:10], 'top_more_bear': bear[:10]}, sig


SURPRISE_SIG = 'v1'   # 깊이 주제 신호. 한 달 평가 동안 v1, v2(|추정 EPS| 0.10달러 미만은 뺌)는 depth_topics_shadow에 나란히 — 1/22에 'v2'로(12/22 다12)
SURPRISE_TABLE = 'v1'   # 편집장이 읽는 표. 1/21까지 공식은 옛 표(v1), 새 표(v2 — 명부 회사만)는 shadow/<토>-surprise.json에만 — 1/22에 'v2'로(12/23 다12)
EPS_MIN, REV_MIN = 0.10, 1e8


def _named():
    """실적 레이더 명부의 티커(표에 싣는 회사). 명부를 못 읽으면 빈 집합 → top100 칸만."""
    U = load(P('core', 'radar', 'universe.json'), {}) or {}
    return {str(r.get('ticker') or '').upper() for r in U.get('entries') or [] if isinstance(r, dict)} - {''}


def surprise_table_v1(sat):
    """옛 표(12/22 전 공식) 그대로 — 그 주 모든 줄에서 |서프라이즈| 큰 순 10. 한 달 평가 동안 숫자를 바꾸지 않으려고 셈·칸을 고치지 않는다."""
    E = load(P('core', 'data', 'earnings_season.json'), {}) or {}
    cols = E.get('cols') or []
    if not E.get('rows'):
        return {'missing': '실적 판 없음(core/data/earnings_season.json)'}
    days, out = set(week_days(sat)), []
    for r in E['rows']:
        x = dict(zip(cols, r))
        if x.get('date') not in days or x.get('epsEstimate') in (None, 0) or x.get('epsActual') is None:
            continue
        s = (x['epsActual'] - x['epsEstimate']) / abs(x['epsEstimate']) * 100
        out.append({'t': x['symbol'], 'date': x['date'], 'surprise': round(s, 1)})
    out.sort(key=lambda z: -abs(z['surprise']))
    return {'n': len(out), 'big': out[:10]}


def surprise_week(sat):
    """→ (새 표 v2, 신호 v1, 신호 v2). 표 = 명부(레이더·TOP100) 회사만 원값 순 10 + 명부 밖 큰 회사 3(12/22 — 추정 EPS 0.02달러짜리 초소형주가 다 차지하던 것)."""
    E = load(P('core', 'data', 'earnings_season.json'), {}) or {}
    cols = E.get('cols') or []
    if not E.get('rows'):
        return {'missing': '실적 판 없음(core/data/earnings_season.json)'}, {}, {}
    days = set(week_days(sat))
    named, big, outside, sig, sig2, n = _named(), [], [], {}, {}, 0
    # 같은 종목은 그 주 마지막 줄(정정)만 — 쓸 수 있는 줄인지는 줄인 뒤에 본다(먼저 거르면 정정 줄의 추정·실제가 비었을 때 앞 줄이 남는다, 12/22 다12)
    last = {x['symbol']: x for x in (dict(zip(cols, r)) for r in E['rows']) if x.get('date') in days}
    for x in last.values():
        if x.get('epsEstimate') in (None, 0) or x.get('epsActual') is None:
            continue
        s = (x['epsActual'] - x['epsEstimate']) / abs(x['epsEstimate']) * 100
        n += 1
        row = {'t': x['symbol'], 'date': x['date'], 'surprise': round(s, 1), 'disp': f'{s:+.1f}%' if abs(s) <= 300 else ('+300% 초과' if s > 0 else '-300% 미만'), '_s': abs(s)}
        if x.get('top100') or str(x['symbol']).upper() in named:
            big.append(row)
        elif abs(x['epsEstimate']) >= EPS_MIN and (x.get('revenueEstimate') or 0) >= REV_MIN:
            outside.append(row)
        sig[x['symbol']] = 1 if s > 5 else -1 if s < -5 else 0
        if abs(x['epsEstimate']) >= EPS_MIN:
            sig2[x['symbol']] = sig[x['symbol']]
    for z in (big, outside):
        z.sort(key=lambda r: (-r['_s'], r['t']))
        for r in z:
            del r['_s']
    return {'n': n, 'rule': '명부(실적 레이더·TOP100) 회사만, 명부 밖은 매출 추정 1억 달러·|추정 EPS| 0.10달러 이상 3곳. ±300%를 넘으면 disp로 적음',
            'big': big[:10], 'outside': outside[:3]}, sig, sig2


def index_events(sat):
    I = load(P('core', 'data', 'index_changes.json'), {}) or {}
    if not I.get('items'):
        return {'missing': '지수 변경 없음(core/data/index_changes.json)'}
    return {'made': I.get('made'), 'major': [{'index': x.get('index'), 'kind': x.get('kind'), 'title': x.get('title')}
                                              for x in I['items'] if x.get('tier') == 'major' and x.get('kind') != '전망'][:10]}


def global_tags(ledger, sat):
    G = load(os.path.join(ledger, 'reports', 'global', 'index.json')) if ledger else None
    if not G:
        return {'missing': '글로벌 리서치 목록 없음(비공개 reports/global — 서버에서만)'}
    rows = G.get('items') if isinstance(G, dict) else G
    rows = list(rows.values()) if isinstance(rows, dict) else rows   # 실제 모양은 {id: 줄}(12/22)
    days = set(week_days(sat))
    wk = [r for r in rows or [] if isinstance(r, dict) and str(r.get('date') or r.get('at') or '')[:10] in days]
    if not wk:
        return {'missing': f'글로벌 리서치 {len(rows or [])}건 중 그 주 날짜가 하나도 없음(형식 확인 필요)'}
    house = Counter(r.get('broker') or r.get('house') or r.get('src') or '?' for r in wk)
    tags = Counter(t for r in wk for t in ([r['kind']] if r.get('kind') else []) + (r.get('tickers') or [])[:3] + (r.get('tags') or []))
    return {'n': len(wk), 'houses': house.most_common(10), 'tags': tags.most_common(12)}


def unseen_cards(ledger, sat, btext):
    """소화 카드 칸 이름은 event_id·syms·claim·axis, 중요도는 imp.json cards[event_id].I(12/22 — 옛 칸 이름을 읽어 빈 줄만 나오던 것)."""
    if not ledger:
        return {'missing': '소화 카드 없음(비공개 digest — 서버에서만)'}
    cards, seen = [], set()
    for d in week_days(sat):
        imp = (load(os.path.join(ledger, 'digest', 'day', d, 'imp.json'), {}) or {}).get('cards') or {}
        for slot in ('am', 'pm'):
            x = load(os.path.join(ledger, 'digest', 'day', d, f'{slot}.json'), {}) or {}
            for c in x.get('cards') or []:
                if not isinstance(c, dict):
                    continue
                cid = c.get('event_id') or c.get('id')
                if cid in seen:
                    continue
                if cid:
                    seen.add(cid)
                v = imp.get(cid)
                sc = v.get('I') if isinstance(v, dict) else None
                cards.append((sc if isinstance(sc, (int, float)) else None, d, c))
    if not cards:
        return {'missing': '소화 카드를 못 읽음(형식 확인 필요)'}
    if not any(sc is not None for sc, _, _ in cards):
        return {'missing': f'카드 {len(cards)}장에 중요도(imp.json I)가 하나도 없음(형식 확인 필요)'}
    out = []
    for sc, d, c in sorted(cards, key=lambda z: (z[0] is None, -(z[0] or 0))):   # 중요도 없는 카드는 뒤로(눈금이 다른 score와 섞지 않음)
        cid, title = str(c.get('event_id') or c.get('id') or ''), str(c.get('claim') or c.get('title') or '')
        if (cid and re.search(re.escape(cid) + r'(?![A-Za-z0-9_-])', btext)) or (len(title) >= 12 and title[:12] in btext):   # 티커가 나왔다는 것만으로는 '실림'으로 보지 않음
            continue
        ax = c.get('axis') or c.get('inds') or c.get('thr') or c.get('topic')
        out.append({'date': d, 'tickers': (c.get('syms') or c.get('tickers') or [])[:4], 'topic': (ax[0] if ax else None) if isinstance(ax, list) else ax, 'score': sc})
        if len(out) >= 12:
            break
    return {'n_cards': len(cards), 'unseen': out}   # 공개판엔 제목·원문 없이 티커·주제·점수만


# ---------- 깊이 주제 후보 ----------
V21 = (('logic', 30, '투자 논리를 바꿀 가능성'), ('link', 25, '여러 자료를 이어야만 보임'), ('rival', 20, '경쟁 설명 검증 가능'),
       ('concept', 15, '새 개념'), ('check', 10, '2~3개월 안 확인'))
PRICE_SRC = {'추정', 'ETF'}            # 가격·돈 쪽(시장이 이미 움직인 것)
FUND_SRC = {'어닝콜', '서프라이즈', '애널리스트'}   # 회사 말·숫자 쪽


def earn_ahead(sat, days=90):
    """sat 다음 날부터 days일 안 실적 발표 티커 — earnings_cal.json(오늘~+14일) + earnings_cal_ahead.json(+15일~다음 달 말)을 합치고
    날짜로 거름. → (티커 집합, 실제로 덮은 마지막 날짜 — 일정 파일이 90일을 다 덮지 못하면 점수 근거에 적음)."""
    s0 = dt.date.fromisoformat(sat)
    lo, hi = (s0 + dt.timedelta(days=1)).isoformat(), (s0 + dt.timedelta(days=days)).isoformat()
    out, cover = set(), None
    for name in ('earnings_cal.json', 'earnings_cal_ahead.json'):
        E = load(P('core', 'data', name), {}) or {}
        cols = E.get('cols') or []
        if E.get('to'):
            cover = max(cover or '', str(E['to'])[:10])
        for r in E.get('rows') or []:
            x = dict(zip(cols, r)) if cols and isinstance(r, list) else r if isinstance(r, dict) else {}
            d, t = str(x.get('date') or '')[:10], x.get('symbol') or x.get('t') or x.get('ticker')
            if t and lo <= d <= hi:
                out.add(t)
    return out, (min(cover, hi) if cover else None)


def v21_score(r, ahead, all_tickers=None, cover=None):
    """깊이 후보 v2.1 배점 초안(코드) — 편집장이 칸마다 까닭을 붙여 최종 점수를 낸다. 칸마다 {pt, max, why}.
    규칙(같은 입력 = 같은 점수):
      logic   30 — 갈림 18 / 모임 10, 회사 말(어닝콜·서프라이즈·애널리스트)과 값(추정·ETF)이 반대로 가리키면 +12(논리가 흔들리는 자리)
      link    25 — 서로 다른 자료 3곳 15, 한 곳 더할 때마다 +5(최대 25)
      rival   20 — 갈림 20(두 해석이 각자 다른 숫자를 예상) / 모임이지만 회사 말·값이 함께 있으면 10 / 그 밖 5
      concept 15 — 그 주 브리프에 업종 이름이 나온 횟수마다 −4(15에서, 최소 0)
      check   10 — 묶인 티커 중 90일 안 실적 발표가 있으면 10, 없으면 3
    질문 유형 힌트: 갈림 → 엇갈림, 회사 말이 먼저 움직이고 값이 아직 안 따라옴 → 전파, 값이 먼저 돌았고 회사 말이 반대 → 전환."""
    d = r['dirs']
    fund = [v for k, v in d.items() if k in FUND_SRC and v]
    price = [v for k, v in d.items() if k in PRICE_SRC and v]
    fsum, psum = sum(fund), sum(price)
    clash = bool(fund and price and (fsum > 0) != (psum > 0) and fsum and psum)
    pts = {}
    pts['logic'] = (min(30, (18 if r['kind'] == '갈림' else 10) + (12 if clash else 0)),
                    ('갈림' if r['kind'] == '갈림' else '모임') + (' · 회사 말과 값이 반대' if clash else ''))
    pts['link'] = (min(25, 15 + 5 * max(0, r['n_sources'] - 3)), f"자료 {r['n_sources']}곳({', '.join(r['sources'])})")
    pts['rival'] = ((20, '갈림 — 두 해석이 다른 숫자를 예상') if r['kind'] == '갈림' else
                    (10, '모임이지만 회사 말·값 둘 다 있음') if fund and price else (5, '한쪽 자료만'))
    pts['concept'] = (max(0, 15 - 4 * r['brief_hits']), f"그 주 브리프 업종 이름 {r['brief_hits']}번")
    hit = sorted(set(all_tickers or r['tickers']) & ahead)
    span = f'일정 파일이 {cover}까지만' if cover else '일정 파일 없음'
    pts['check'] = ((10, f"90일 안 실적: {' · '.join(hit[:3])}({span})") if hit else (3, f'90일 안 실적 일정 못 찾음({span})'))
    if r['kind'] == '갈림' and not clash:
        qtype = '엇갈림'
    elif fund and not price:
        qtype = '전파'
    elif clash:
        qtype = '전환'
    else:
        qtype = '전파'   # 모임(같은 쪽) — 한쪽에서 다른 쪽으로 번지는지 묻는 꼴
    sc = {k: {'pt': pts[k][0], 'max': m, 'name': nm, 'why': pts[k][1]} for k, m, nm in V21}
    return sc, sum(v['pt'] for v in sc.values()), qtype


def depth_topics(sigs, btext, ahead=None, cover=None):
    """sigs: {자료 이름: {티커: +1/0/−1}} → 업종마다 가리킨 자료 수·방향 → 상위 셋."""
    agg = defaultdict(lambda: defaultdict(list))
    for src, m in sigs.items():
        for t, v in (m or {}).items():
            ind = ind_of(t)
            if ind and v:
                agg[ind][src].append((t, v))
    rows = []
    for ind, by in agg.items():
        if len(by) < 3:
            continue
        dirs = {src: (1 if sum(v for _, v in xs) > 0 else -1 if sum(v for _, v in xs) < 0 else 0) for src, xs in by.items()}
        up, dn = sum(1 for v in dirs.values() if v > 0), sum(1 for v in dirs.values() if v < 0)
        kind = '갈림' if up and dn else '모임'
        hits = btext.count(ind) if ind else 0
        score = len(by) * 10 + (8 if kind == '갈림' else 0) + min(10, sum(len(x) for x in by.values())) - min(15, hits * 3)
        row = {'industry': ind, 'kind': kind, 'sources': sorted(by), 'n_sources': len(by), 'up': up, 'down': dn,
               'tickers': sorted({t for xs in by.values() for t, _ in xs})[:8], 'brief_hits': hits, 'score': score,
               'dirs': {k: dirs[k] for k in sorted(dirs)}}
        allt = {t for xs in by.values() for t, _ in xs}   # 자르기 전 전체 티커로 '확인' 칸을 셈(12/13 두 번째 시각)
        row['v21'], row['v21_total'], row['qtype_hint'] = v21_score(row, ahead or set(), allt, cover)
        rows.append(row)
    # v2.1(12/13 판정 2): 배점표 합 → 옛 점수 → 업종 이름 순(동점 규칙 고정). 옛 score는 참고로 남김
    rows.sort(key=lambda r: (-r['v21_total'], -r['score'], r['industry']))
    return rows[:3]


def main(A):
    global PROF
    today = dt.datetime.now(KST).date()
    sat = arg(A, '--sat') or (today - dt.timedelta(days=(today.weekday() - 5) % 7)).isoformat()
    ledger = arg(A, '--ledger') or os.environ.get('SEOKS_LEDGER') or ''
    PROF = profile()
    btext = ''
    for d in week_days(sat):
        e = load(P('core', 'brief', 'editions', f'{d}.json'))
        if e:
            btext += json.dumps({k: e.get(k) for k in ('front', 'brief')}, ensure_ascii=False)
    pool, sigs = {'sat': sat, 'made_by': 'core/seokonomy/tools/week_pool.py', 'made': dt.datetime.now(KST).isoformat(timespec='minutes')}, {}
    pool['calls_tone'], sigs['어닝콜'] = calls_tone(ledger, sat)
    pool['lens_week'] = lens_week(ledger, sat)
    pool['lead_vs_est'], sigs['추정'] = lead_vs_est(sat)
    pool['etf_week'], sigs['ETF'] = etf_week(sat)
    pool['analyst_diverge'], sigs['애널리스트'] = analyst_diverge()
    table2, s1, s2 = surprise_week(sat)
    table1 = surprise_table_v1(sat)
    pool['surprise_week'] = table1 if SURPRISE_TABLE == 'v1' else table2
    sigs['서프라이즈'] = s1 if SURPRISE_SIG == 'v1' else s2
    pool['index_events'] = index_events(sat)
    pool['global_tags'] = global_tags(ledger, sat)
    unseen = unseen_cards(ledger, sat, btext)
    pool['unseen_cards'] = {'missing': unseen['missing']} if 'missing' in unseen else {'n_cards': unseen['n_cards'], 'n_unseen': len(unseen['unseen'])}
    ahead, cover = earn_ahead(sat)
    pool['depth_topics'] = depth_topics(sigs, btext, ahead, cover)
    shadow = None
    try:   # 다12 — 비교 기록은 공식 pool에 넣지 않는다(재료 묶음 tables.week_pool로 편집장이 통째로 읽음). 깨져도 공식은 그대로
        other = depth_topics({**sigs, '서프라이즈': s2 if SURPRISE_SIG == 'v1' else s1}, btext, ahead, cover)
        shadow = {'sat': sat, 'sig': 'v2' if SURPRISE_SIG == 'v1' else 'v1', 'note': '비교 기록 — 주제 고르는 데 쓰지 않음',
                  'official': [r['industry'] for r in pool['depth_topics']], 'topics': other}
    except Exception as e:  # noqa: BLE001
        print(f'깊이 주제 비교 실패(공식 묶음은 그대로): {type(e).__name__}', file=sys.stderr)
    pool['depth_rule'] = 'v2.1 배점 초안(코드) — v21 칸마다 pt·why, 합 v21_total 순. 편집장이 칸마다 까닭을 붙여 최종 점수·질문 유형을 정한다(RUN-weekly 깊이 주제 고르기)'
    pool['missing'] = [k for k, v in pool.items() if isinstance(v, dict) and 'missing' in v]
    out = arg(A, '--out') or P('core', 'seokonomy', 'week', f'{sat}-pool.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(pool, f, ensure_ascii=False, indent=1)
    try:   # 서프라이즈 표 비교(다12) — 공식 묶음 밖에만. 못 써도 공식·뒤 저장은 그대로
        txt = json.dumps({'sat': sat, 'official': SURPRISE_TABLE, 'note': '비교 기록 — 편집장 재료가 아님', 'v1': table1, 'v2': table2}, ensure_ascii=False, indent=1)
        sp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(out))), 'shadow', f'{sat}-surprise.json')
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        with open(sp, 'w', encoding='utf-8') as f:
            f.write(txt)
    except Exception as e:  # noqa: BLE001
        print(f'서프라이즈 표 비교 기록 못 씀(공식 묶음은 그대로): {type(e).__name__}', file=sys.stderr)
    if shadow is not None:
        try:   # 공식 폴더(week/) 밖 — week_pack은 week/<토>-pool.json만 읽는다
            sp = arg(A, '--shadow') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(out))), 'shadow', f'{sat}-depth.json')
            if os.path.realpath(sp) == os.path.realpath(out):   # 같은 파일이면 공식 묶음을 덮어쓴다 — 비교 기록을 안 씀
                raise ValueError('--shadow가 공식 묶음과 같은 파일')
            txt = json.dumps(shadow, ensure_ascii=False, indent=1)   # 먼저 글로 — 직렬화가 깨져도 반쯤 쓴 파일이 안 남게
            os.makedirs(os.path.dirname(sp), exist_ok=True)
            with open(sp, 'w', encoding='utf-8') as f:
                f.write(txt)
        except Exception as e:  # noqa: BLE001 — 뒤의 비공개 몫 저장까지 멈추지 않게
            print(f'깊이 주제 비교 기록 못 씀(공식 묶음은 그대로): {type(e).__name__}', file=sys.stderr)
    priv = arg(A, '--private') or (os.path.join(ledger, 'seokonomy', 'pool', f'{sat}.json') if ledger else '')
    if priv and 'missing' not in unseen:
        os.makedirs(os.path.dirname(priv), exist_ok=True)
        with open(priv, 'w', encoding='utf-8') as f:
            json.dump({'sat': sat, 'unseen_cards': unseen, 'lens_week': pool['lens_week'], 'global_tags': pool['global_tags']}, f, ensure_ascii=False, indent=1)
    print(f"석코노미 주간 묶음 {sat} → {os.path.relpath(out, ROOT)} · 빈 칸 {len(pool['missing'])}({', '.join(pool['missing']) or '없음'}) · 깊이 후보 "
          + (' / '.join(f"{r['industry']}({r['kind']}·자료 {r['n_sources']})" for r in pool['depth_topics']) or '없음'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
