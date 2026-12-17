#!/usr/bin/env python3
"""석코노미 공부 탭(study) 업종 고르기 — 토큰 0, 표준 라이브러리만. 규칙 원본은 core/seokonomy/SPEC.md 3-7절.

고르는 순서
  ① 석스님 요청 core/seokonomy/study/requests.jsonl — 아직 다루지 않은 것 가운데 오래된 것 먼저(업종 점검 표에 없는 업종도 받는다)
  ② 요청이 없으면 업종 점검 표(core/seokonomy/next/<가장 최근 토>.json table)에서
     빼는 것: 26주 안에 공부한 업종 · AI·반도체·보안(업종 점검이 이미 뺀 것 + 아래 AXIS) · 그 주 길목 카드 업종 · 회사 3곳 미만 ·
              최근 세 번 다룬 큰 갈래(GICS 섹터)와 같은 갈래
     점수(100): 상태 30 · 움직임 크기(넉 주 시장 대비 중앙값의 절댓값, 표 안 백분위) 30 · 회사 수 20 · 이익 추정 있음 10 · 8주 안 안 다룬 갈래 10
     같은 점수면 업종 영문 이름 순(같은 입력 = 같은 결과)
  공부한 기록 = 공개된 호의 study 탭 `sub_ko` + core/seokonomy/study/log.jsonl(이 도구가 --write 때 한 줄)

쓰는 법
  python3 core/seokonomy/tools/study_pick.py --sat <토> [--scan 경로] [--write]
    → 표준 출력 JSON. --write면 core/seokonomy/study/<토>-pick.json 쓰기 + log.jsonl 한 줄(같은 토가 있으면 덮지 않고 그대로 둠)
"""
import csv
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SK = os.path.join(ROOT, 'core', 'seokonomy')
STUDY = os.path.join(SK, 'study')

AXIS = {'Semiconductors', 'Semiconductor Materials & Equipment', 'Systems Software', 'Interactive Media & Services'}
STATE_W = {'확립된 주도': 30, '경계 후보': 26, '초기 주도': 22, '잠재 후보': 22, '가격만': 12, '해당 없음': 6}
SECTOR_KO = {'Information Technology': '정보기술', 'Health Care': '헬스케어', 'Financials': '금융', 'Consumer Discretionary': '경기소비재',
             'Consumer Staples': '필수소비재', 'Industrials': '산업재', 'Energy': '에너지', 'Utilities': '유틸리티', 'Real Estate': '부동산',
             'Materials': '소재', 'Communication Services': '커뮤니케이션'}
LOOKBACK_WEEKS, SECTOR_GAP, SECTOR_FRESH_WEEKS = 26, 3, 8


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def jlines(p):
    out = []
    try:
        with open(p, encoding='utf-8') as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except Exception:  # noqa: BLE001
                        pass
    except FileNotFoundError:
        pass
    return out


def latest_scan(sat):
    fs = sorted(f for f in glob.glob(os.path.join(SK, 'next', '*.json')) if os.path.basename(f)[:10] <= sat)
    return fs[-1] if fs else None


def members():
    """GICS 세부 업종 → 회사(시총 큰 순), 큰 갈래"""
    uni = {x['t']: x for x in (jload(os.path.join(ROOT, 'chart', 'db', 'universe.json'), {}) or {}).get('list', [])}
    by, sec = {}, {}
    try:
        with open(os.path.join(ROOT, 'chart', 'db', 'sp500.csv'), encoding='utf-8') as f:
            for r in csv.DictReader(f):
                sub = r.get('GICS Sub-Industry')
                t = r.get('Symbol')
                if not sub or not t:
                    continue
                sec[sub] = r.get('GICS Sector') or ''
                u = uni.get(t) or {}
                by.setdefault(sub, []).append({'t': t, 'name': r.get('Security') or u.get('name') or t, 'mcap': u.get('mcap')})
    except FileNotFoundError:
        pass
    for v in by.values():
        v.sort(key=lambda c: -(c['mcap'] or 0))
    return by, sec


def studied(sat):
    """[(date, sub_ko, sector)] — 공개 호 study 탭 + log.jsonl"""
    out = []
    for f in glob.glob(os.path.join(SK, 'issues', '20*.json')):
        d = jload(f, {}) or {}
        for t in d.get('tabs') or []:
            if isinstance(t, dict) and t.get('id') == 'study' and t.get('sub_ko'):
                out.append((d.get('date') or os.path.basename(f)[:10], t['sub_ko'], t.get('sector') or ''))
    for r in jlines(os.path.join(STUDY, 'log.jsonl')):
        if r.get('sat') and r.get('sub_ko') and r['sat'] != sat:
            out.append((r['sat'], r['sub_ko'], r.get('sector') or ''))
    seen, uniq = set(), []
    for x in sorted(out):
        if (x[0], x[1]) not in seen:
            seen.add((x[0], x[1]))
            uniq.append(x)
    return [x for x in uniq if x[0] < sat]


def pick(sat, scan_path=None):
    scan_path = scan_path or latest_scan(sat)
    scan = jload(scan_path, {}) if scan_path else {}
    table = [r for r in (scan.get('table') or []) if isinstance(r, dict)]
    by, sec = members()
    sat_d = dt.date.fromisoformat(sat)
    hist = studied(sat)
    recent = {s for d, s, _ in hist if (sat_d - dt.date.fromisoformat(d)).days <= LOOKBACK_WEEKS * 7}
    last_secs = [x[2] for x in hist[-SECTOR_GAP:] if x[2]]
    fresh_secs = {x[2] for x in hist if x[2] and (sat_d - dt.date.fromisoformat(x[0])).days <= SECTOR_FRESH_WEEKS * 7}
    cards = {c.get('sub') for c in (scan.get('cards') or []) if isinstance(c, dict)}
    res = {'sat': sat, 'scan': os.path.relpath(scan_path, ROOT) if scan_path else None, 'scan_asof': scan.get('asof'),
           'studied_recent': sorted(recent), 'last_sectors': last_secs, 'rule': 'SPEC 3-7 — 요청 먼저, 없으면 점수 1위'}
    by_ko = {r.get('sub_ko'): r for r in table}

    def card(sub, sub_ko, r, why, how):
        cos = by.get(sub, [])
        return {'sub': sub, 'sub_ko': sub_ko, 'sector': sec.get(sub, ''), 'sector_ko': SECTOR_KO.get(sec.get(sub, ''), ''),
                'how': how, 'why': why, 'state': (r or {}).get('state'), 'n_scan': (r or {}).get('n'),
                'ex4_med': ((r or {}).get('price') or {}).get('ex4_med'), 'beat_pct': ((r or {}).get('spread') or {}).get('beat_pct'),
                'earn': {k: ((r or {}).get('earn') or {}).get(k) for k in ('n_est', 'up', 'down', 'verdict')},
                'picks': (r or {}).get('picks'), 'companies': cos[:10]}

    # ① 요청
    for q in jlines(os.path.join(STUDY, 'requests.jsonl')):
        ko = (q.get('sub_ko') or '').strip()
        if not ko or q.get('done') or ko in recent:
            continue
        if q.get('from') and q['from'] > sat:
            continue
        r = by_ko.get(ko)
        sub = (r or {}).get('sub') or q.get('sub') or ''
        res['pick'] = card(sub, ko, r, f"석스님 요청({q.get('at', '')}) — {q.get('why', '')}".strip(' —'), 'request')
        return res
    # ② 점수
    rows = []
    moves = sorted(abs((r.get('price') or {}).get('ex4_med') or 0) for r in table if r.get('state'))
    for r in table:
        sub, ko = r.get('sub'), r.get('sub_ko')
        why_out = None
        if not r.get('state') or r.get('excluded'):
            why_out = '업종 점검에서 빠짐'
        elif sub in AXIS or r.get('axis_removed') and len(r['axis_removed']) >= (r.get('n_all') or 99) / 2:
            why_out = 'AI·반도체·보안'
        elif ko in recent:
            why_out = f'{LOOKBACK_WEEKS}주 안에 공부함'
        elif sub in cards:
            why_out = '이번 주 길목 후보'
        elif (r.get('n') or 0) < 3:
            why_out = '회사 3곳 미만'
        elif sec.get(sub) and sec.get(sub) in last_secs:
            why_out = f'최근 {SECTOR_GAP}번 안에 같은 갈래({SECTOR_KO.get(sec[sub], sec[sub])})'
        if why_out:
            continue
        mv = abs((r.get('price') or {}).get('ex4_med') or 0)
        pct = (sum(1 for m in moves if m <= mv) / len(moves)) if moves else 0
        s_state = STATE_W.get(r.get('state'), 6)
        s_move = round(30 * pct, 1)
        s_n = min(r.get('n') or 0, 10) * 2
        s_earn = 10 if ((r.get('earn') or {}).get('n_est') or 0) >= 3 else 0
        s_sec = 10 if sec.get(sub) not in fresh_secs else 0
        score = round(s_state + s_move + s_n + s_earn + s_sec, 1)
        rows.append((-score, sub, {'sub': sub, 'sub_ko': ko, 'score': score,
                                   'parts': {'상태': s_state, '움직임': s_move, '회사 수': s_n, '추정': s_earn, '새 갈래': s_sec}}))
    rows.sort(key=lambda x: (x[0], x[1]))
    res['ranked'] = [x[2] for x in rows[:8]]
    if not rows:
        res['pick'] = None
        res['note'] = '고를 업종 없음 — 공부 탭을 쉰다'
        return res
    top = rows[0][2]
    r = by_ko.get(top['sub_ko'])
    res['pick'] = card(top['sub'], top['sub_ko'], r, f"업종 점검 점수 1위 {top['score']}점 — " + ' · '.join(f'{k} {v}' for k, v in top['parts'].items()), 'score')
    return res


def main(a):
    sat = a[a.index('--sat') + 1] if '--sat' in a else None
    if not sat:
        t = dt.date.today()
        sat = (t + dt.timedelta(days=(5 - t.weekday()) % 7)).isoformat()
    scan = a[a.index('--scan') + 1] if '--scan' in a else None
    res = pick(sat, scan)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if '--write' in a and res.get('pick'):
        os.makedirs(STUDY, exist_ok=True)
        out = os.path.join(STUDY, f'{sat}-pick.json')
        if not os.path.exists(out):
            with open(out, 'w', encoding='utf-8') as f:
                json.dump(res, f, ensure_ascii=False, indent=1)
            p = res['pick']
            with open(os.path.join(STUDY, 'log.jsonl'), 'a', encoding='utf-8') as f:
                f.write(json.dumps({'sat': sat, 'sub_ko': p['sub_ko'], 'sub': p['sub'], 'sector': p['sector'], 'how': p['how'],
                                    'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%Y-%m-%d %H:%M KST')},
                                   ensure_ascii=False) + '\n')
        print(f'→ {os.path.relpath(out, ROOT)}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
