#!/usr/bin/env python3
"""대장 업종 판 — 브리프 Front 옆칸 '지금 시장을 이끄는 업종' (2026-12-12 석스님).

석스님 12/12 11:42: "브리프 프론트의 AI·반도체·보안은 … 꼭 내 축과 연결하기보다는 지금 시점에서 봐야 할 섹터 …
가장 대장 섹터, 거기에 나오는 얘기들을 정리해서 보여주면 좋겠어 … 내가 가지고 있는 축도 대장 섹터에서 계속
벗어난다면 바꿔야지 … 매일 어느 섹터, 그 섹터에서의 대장주의 행동은 어떻게 되고 있나를 보는 게 중요."

코드만(모델 0). 숫자는 전부 이 파일이 차트 엔진 자료에서 계산하고, 글(왜 대장인가·그 업종에서 나오는 이야기)은
편집장이 `front.meaning.lead`에 쓴다(RUN-judge 1절).

입력(허브 안 — 매일 미국장 마감 뒤 차트 엔진이 다시 씀)
  chart/data/index.json  종목별 업종·RS·52주 고점 거리·추세 단계   chart/data/hilo.json  종목별 1일·1주·1달·3달 등락
  chart/data/sectors.json  S&P 500(SPY) 기준 등락              chart/db/sp500.csv·subind_ko.json  세부 업종(GICS)·한글 이름
나가는 것
  core/brief/lead/<판 날짜>.json · core/brief/lead/latest.json · core/brief/lead/hist.jsonl(하루 한 줄 — 연속 1위 일수·
  넘겨받기·성적 채점) — 잠글 때 lock.py가 판 `snap.lead`에 찍어 지난 호도 그날 판 그대로 보인다.

업종 점수(설명용 규칙 — 예측 팩터 아님, 성적은 hist.jsonl로 채점: 1위 업종의 다음 20거래일 S&P 대비 초과 수익)
  무리 = GICS 세부 업종(종목 3개↑) + 주제 무리 몇 개(사이버보안·메모리·전력 설비·AI 클라우드 — GICS가 가르는 것).
  재료 = 중앙값 기준 S&P 대비 1달(0.30)·3달(0.25)·1주(0.10) 초과 등락, RS 80↑ 비율(0.10), 52주 고점 10% 안 비율(0.10),
  RS 85↑ 종목 수(0.15 — 대장주가 몰린 곳). GICS 세부 업종은 5종목↑, 주제 무리는 4종목↑.
  각 재료를 무리 사이 백분위로 바꿔 가중 평균 → 0~100.
관심 업종 점검(석스님 'AI·반도체·보안'): 무리 순위 상위 25% 밖으로 20거래일 연속 나가 있으면 `review: true`
  → 일요일 주간 정리 안건(core/orders/sunday.md 상시 줄). 20거래일 = 판정은 1달 단위(12/9 석스님).

쓰는 법
  python3 core/brief/tools/lead_sector.py --date 2026-12-15          # 판 날짜(브리프 today.py date)
  python3 core/brief/tools/lead_sector.py --date 2026-12-15 --print  # 화면에 요약
  python3 core/brief/tools/lead_sector.py --score                    # hist.jsonl 1위 업종 성적(20거래일 뒤) 다시 셈
"""
import argparse
import csv
import json
import os
import statistics as st
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CH = os.path.join(ROOT, 'chart')
OUT = os.path.join(ROOT, 'core', 'brief', 'lead')
HIST = os.path.join(OUT, 'hist.jsonl')

W = {'m1': .30, 'm3': .25, 'w1': .10, 'rs': .10, 'hi': .10, 'ld': .15}
MIN_N = 5          # GICS 세부 업종은 5종목↑(4개 이하 무리는 한두 종목에 휘둘림 — 12/12 첫 시험에서 영화·엔터 4종목이 1위)
MIN_THEME = 4
TOP_LEADERS = 4
REVIEW_DAYS = 20          # 관심 업종이 상위 25% 밖으로 이만큼 연속 나가 있으면 일요일 안건

# S&P 500 명부(sp500.csv)에 없는 큰 종목 — 업종을 손으로 붙임(ETF는 넣지 않음)
EXTRA_SUB = {
    'TSM': 'Semiconductors', 'SKHY': 'Semiconductors', 'ARM': 'Semiconductors',
    'ASML': 'Semiconductor Materials & Equipment',
    'NET': 'Internet Services & Infrastructure', 'SNOW': 'Internet Services & Infrastructure', 'S': 'Systems Software',
    'SAP': 'Application Software', 'SHOP': 'Internet Services & Infrastructure',
    'NVS': 'Pharmaceuticals', 'AZN': 'Pharmaceuticals', 'NVO': 'Pharmaceuticals',
    'HSBC': 'Diversified Banks', 'RY': 'Diversified Banks', 'TD': 'Diversified Banks', 'MUFG': 'Diversified Banks', 'SAN': 'Diversified Banks',
    'TM': 'Automobile Manufacturers', 'SHEL': 'Integrated Oil & Gas', 'TTE': 'Integrated Oil & Gas',
    'BABA': 'Broadline Retail', 'BHP': 'Diversified Metals & Mining', 'SONY': 'Consumer Electronics', 'BUD': 'Brewers',
    'SPCX': 'Aerospace & Defense',
}
# 주제 무리 — GICS가 여러 칸으로 가르는 것(석스님이 '섹터'라고 부르는 단위)
THEMES = {
    'th:cyber': ('사이버보안', ['PANW', 'CRWD', 'ZS', 'FTNT', 'NET', 'S', 'OKTA', 'CYBR', 'CHKP']),
    'th:memory': ('메모리·저장장치', ['MU', 'SKHY', 'WDC', 'STX', 'SNDK']),
    'th:power': ('전력 설비·발전', ['VST', 'CEG', 'GEV', 'ETN', 'PWR', 'VRT', 'NRG', 'TLN']),
    'th:aicloud': ('AI 클라우드·플랫폼', ['MSFT', 'GOOGL', 'AMZN', 'META', 'ORCL', 'CRWV']),
}
# 석스님 관심 업종(브리프 옛 세 칸) — 어느 무리로 잴지
AXIS_GROUPS = {'ai': ('AI', 'th:aicloud'), 'semi': ('반도체', 'sub:Semiconductors'), 'cyber': ('보안', 'th:cyber')}


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def med(v):
    v = [x for x in v if isinstance(x, (int, float))]
    return st.median(v) if v else None


def pctile(vals):
    """값 목록 → 같은 순서의 백분위(0~100, 큰 값이 높음). None은 50."""
    ok = sorted(x for x in vals if x is not None)
    n = len(ok)
    out = []
    for x in vals:
        if x is None or n < 2:
            out.append(50.0)
            continue
        below = sum(1 for y in ok if y < x)
        same = sum(1 for y in ok if y == x)
        out.append(100.0 * (below + (same - 1) / 2) / (n - 1))
    return out


def act(r):
    """대장주 한 종목의 행동을 한 낱말로(코드 규칙 — 화면에 그대로)."""
    h, w1, m1, d1 = r.get('h52'), r.get('w1'), r.get('m1'), r.get('d1')
    if h is not None and h >= -3:
        word = '신고가 근처'
    elif m1 is not None and w1 is not None and m1 > 0 and w1 >= -1:
        word = '버팀'
    elif m1 is not None and m1 > 0:
        word = '숨 고르기'
    elif w1 is not None and w1 <= -5:
        word = '밀림'
    else:
        word = '약해짐'
    if d1 is not None and d1 >= 3:
        word += ' · 그날 강하게 오름'
    elif d1 is not None and d1 <= -3:
        word += ' · 그날 크게 밀림'
    return word


def load():
    idx = jload(os.path.join(CH, 'data', 'index.json'), {}) or {}
    hl = (jload(os.path.join(CH, 'data', 'hilo.json'), {}) or {}).get('list') or {}
    sec = jload(os.path.join(CH, 'data', 'sectors.json'), {}) or {}
    spy = next((x for x in sec.get('list') or [] if x.get('etf') == 'SPY'), {}) or {}
    ko = jload(os.path.join(CH, 'db', 'subind_ko.json'), {}) or {}
    sub = {}
    try:
        with open(os.path.join(CH, 'db', 'sp500.csv'), encoding='utf-8') as f:
            for r in csv.DictReader(f):
                sub[r['Symbol'].replace('.', '-')] = r['GICS Sub-Industry']
    except Exception:  # noqa: BLE001
        pass
    sub.update({k: v for k, v in EXTRA_SUB.items() if k not in sub})
    rows = {}
    for x in idx.get('list') or []:
        t = x.get('t')
        r = (hl.get(t) or {}).get('r') or {}
        if not t or not r:
            continue
        rows[t] = {'t': t, 'n': x.get('n') or t, 'sector': x.get('s'), 'sub': sub.get(t), 'rs': x.get('rs'),
                   'h52': x.get('h52') if x.get('h52') is not None else (hl.get(t) or {}).get('h'),
                   'd1': r.get('d1'), 'w1': r.get('w1'), 'm1': r.get('m1'), 'm3': r.get('m3'),
                   'stage': x.get('st'), 'tt': x.get('tt'), 'phase': x.get('p')}
    dates = {'index': str(idx.get('asof') or '')[:10], 'hilo': str((jload(os.path.join(CH, 'data', 'hilo.json'), {}) or {}).get('asof') or '')[:10],
             'sectors': str(sec.get('asof') or '')[:10]}
    return dates, rows, spy, ko, len(sub) > len(EXTRA_SUB)


def groups(rows, ko):
    g = {}
    for r in rows.values():
        if r['sub']:
            g.setdefault('sub:' + r['sub'], {'name': ko.get(r['sub'], r['sub']), 'kind': 'gics', 'members': []})['members'].append(r['t'])
    for gid, (name, mem) in THEMES.items():
        have = [t for t in mem if t in rows]
        if len(have) >= MIN_THEME:
            g[gid] = {'name': name, 'kind': 'theme', 'members': have}
    return {k: v for k, v in g.items() if len(v['members']) >= (MIN_THEME if v['kind'] == 'theme' else MIN_N)}


def build(asof, rows, spy, ko):
    G = groups(rows, ko)
    base = {k: spy.get(k) for k in ('w1', 'm1', 'm3', 'd1')}
    ids = list(G)
    raw = {}
    for gid in ids:
        M = [rows[t] for t in G[gid]['members']]
        rel = {k: (med(r[k] for r in M) - base[k]) if med(r[k] for r in M) is not None and base.get(k) is not None else None
               for k in ('w1', 'm1', 'm3')}
        rsr = [r['rs'] for r in M if r['rs'] is not None]
        hir = [r['h52'] for r in M if r['h52'] is not None]
        raw[gid] = {'w1': rel['w1'], 'm1': rel['m1'], 'm3': rel['m3'],
                    'rs': 100.0 * sum(1 for x in rsr if x >= 80) / len(rsr) if rsr else None,
                    'hi': 100.0 * sum(1 for x in hir if x >= -10) / len(hir) if hir else None,
                    'ld': float(sum(1 for x in rsr if x >= 85)),
                    'd1': (med(r['d1'] for r in M) - base['d1']) if med(r['d1'] for r in M) is not None and base.get('d1') is not None else None}
        raw[gid]['valid'] = sum(1 for r in M if r['m1'] is not None and r['rs'] is not None)
    # 12/12 GPT 검토: 값이 있는 종목이 4개 미만이거나 구성원의 80% 미만이면 순위에서 뺌(한 종목이 중앙값을 정하지 않게)
    ids = [g for g in ids if raw[g]['valid'] >= 4 and raw[g]['valid'] >= .8 * len(G[g]['members'])]
    # 백분위·상위 25% 기준은 서로 겹치지 않는 GICS 무리로만 — 주제 무리는 같은 분포에 대 보아 자리만 매김(이중 집계 막기)
    gics = [g for g in ids if G[g]['kind'] == 'gics']

    def pos(k, x):
        ok = sorted(raw[g][k] for g in gics if raw[g][k] is not None)
        if x is None or len(ok) < 2:
            return 50.0
        return 100.0 * (sum(1 for y in ok if y < x) + (sum(1 for y in ok if y == x) - 1) / 2) / (len(ok) - 1)
    score = {g: round(sum(W[k] * max(0.0, min(100.0, pos(k, raw[g][k]))) for k in W), 1) for g in ids}
    order = sorted(ids, key=lambda g: (-score[g], -(raw[g]['m1'] or -99)))
    gorder = [g for g in order if G[g]['kind'] == 'gics']
    rank = {g: i + 1 for i, g in enumerate(gorder)}
    for g in order:   # 주제 무리 = 그 점수가 GICS 줄에서 설 자리
        if G[g]['kind'] == 'theme':
            rank[g] = 1 + sum(1 for x in gorder if score[x] > score[g])

    def leaders(gid):
        M = sorted((rows[t] for t in G[gid]['members']), key=lambda r: (-(r['rs'] or 0), -(r['m1'] or -99)))
        out = []
        for r in M[:TOP_LEADERS]:
            out.append({'t': r['t'], 'n': r['n'], 'rs': r['rs'], 'd1': r['d1'], 'w1': r['w1'], 'm1': r['m1'],
                        'h52': r['h52'], 'stage': r['stage'], 'act': act(r)})
        return out

    def card(gid):
        rw = raw[gid]
        L = leaders(gid)
        held = sum(1 for x in L if x['act'].startswith(('신고가', '버팀')))
        return {'id': gid, 'name': G[gid]['name'], 'kind': G[gid]['kind'], 'n': len(G[gid]['members']), 'rank': rank[gid],
                'score': score[gid], 'rel': {k: None if rw[k] is None else round(rw[k], 1) for k in ('d1', 'w1', 'm1', 'm3')},
                'rs80': None if rw['rs'] is None else round(rw['rs']), 'near_hi': None if rw['hi'] is None else round(rw['hi']),
                'leaders': L, 'leaders_held': held, 'members': G[gid]['members']}

    # 위쪽 무리: 앞 무리와 종목이 절반 넘게 겹치면(주제 무리와 GICS 칸) 건너뜀
    top, seen = [], []
    for gid in order:
        mem = set(G[gid]['members'])
        if any(len(mem & s) / min(len(mem), len(s)) > .5 for s in seen):
            continue
        top.append(card(gid))
        seen.append(mem)
        if len(top) >= 5:
            break
    weak = [card(g) for g in gorder[::-1][:3]]
    q = max(1, round(len(gorder) * .25))
    axes = {}
    for k, (label, gid) in AXIS_GROUPS.items():
        if gid in rank and gid in ids:
            c = card(gid)
            axes[k] = {'label': label, 'group': c['name'], 'rank': c['rank'], 'of': len(gorder), 'in_top': c['rank'] <= q,
                       'rel_m1': c['rel']['m1'], 'leaders_held': c['leaders_held'], 'leaders_n': len(c['leaders'])}
    sec = [x for x in (jload(os.path.join(CH, 'data', 'sectors.json'), {}) or {}).get('list') or [] if x.get('etf') != 'SPY']
    big = sorted(({'etf': x['etf'], 'name': x.get('s'), 'rel_m1': round(x['m1'] - base['m1'], 1), 'rel_m3': round(x['m3'] - base['m3'], 1)}
                  for x in sec if x.get('m1') is not None and x.get('m3') is not None and base.get('m1') is not None and base.get('m3') is not None),
                 key=lambda x: -(x['rel_m1'] * .6 + x['rel_m3'] * .4))
    return {'v': 2, 'asof': asof, 'groups_n': len(gorder), 'top_q': q, 'base': base, 'big': big[:3],
            'lead': top[0] if top else None, 'chase': top[1:5], 'weak': weak, 'axes': axes,
            'rule': '무리 점수 = S&P 대비 1달 0.30·3달 0.25·1주 0.10 초과 등락(중앙값) + RS 80↑ 비율 0.10 + 52주 고점 10% 안 비율 0.10 + RS 85↑ 종목 수 0.15, 무리 사이 백분위'}


def hist_rows():
    out = []
    try:
        with open(HIST, encoding='utf-8') as f:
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


def with_history(doc, ed):
    a0 = str(doc.get('asof') or '')
    H = sorted((h for h in hist_rows() if str(h.get('asof') or '') < a0), key=lambda h: str(h.get('asof')))   # 그날보다 앞선 거래일만(12/12 GPT 검토)
    lead = doc.get('lead') or {}
    lid = lead.get('id')
    streak = 1
    for h in reversed(H):
        if h.get('lead') == lid:
            streak += 1
        else:
            break
    prev = H[-1] if H else None
    doc['streak'] = streak if lid else 0
    doc['prev_lead'] = prev and prev.get('lead') != lid and {'id': prev.get('lead'), 'name': prev.get('lead_name')} or None
    top_now = [lid] + [c['id'] for c in doc.get('chase') or []]
    doc['new_in'] = [c['name'] for c in doc.get('chase') or [] if prev and c['id'] not in (prev.get('top') or [])]
    doc['dropped'] = [n for i, n in zip(prev.get('top') or [], prev.get('top_names') or []) if i not in top_now] if prev else []
    for k, a in (doc.get('axes') or {}).items():
        out = 0 if a['in_top'] else 1
        if not a['in_top']:
            for h in reversed(H):
                if ((h.get('axes') or {}).get(k) or {}).get('in_top') is False:
                    out += 1
                else:
                    break
        a['out_days'] = out
        a['review'] = out >= REVIEW_DAYS
    return doc, {'ed': ed, 'asof': doc.get('asof'), 'lead': lid, 'lead_name': lead.get('name'), 'score': lead.get('score'),
                 'top': top_now, 'top_names': [lead.get('name')] + [c['name'] for c in doc.get('chase') or []],
                 'members': lead.get('members'), 'axes': {k: {'rank': a['rank'], 'in_top': a['in_top']} for k, a in (doc.get('axes') or {}).items()}}


def write(doc, row, ed):
    os.makedirs(OUT, exist_ok=True)
    for p in (os.path.join(OUT, f'{ed}.json'), os.path.join(OUT, 'latest.json')):
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(dict(doc, ed=ed), f, ensure_ascii=False, indent=1)
    H = [h for h in hist_rows() if h.get('ed') != ed and h.get('asof') != row.get('asof')]   # 같은 거래일은 한 줄
    H.append(row)
    H.sort(key=lambda h: str(h.get('asof')))
    tmp = HIST + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        for h in H:
            f.write(json.dumps(h, ensure_ascii=False) + '\n')
    os.replace(tmp, HIST)


def summary(doc):
    L = doc.get('lead') or {}
    s = [f"기준 {doc.get('asof')} · 무리 {doc.get('groups_n')}개",
         f"대장: {L.get('name')} (점수 {L.get('score')}, {doc.get('streak')}거래일째 1위, S&P 대비 1달 {L.get('rel', {}).get('m1')}%p)"]
    for x in L.get('leaders') or []:
        s.append(f"  {x['t']} RS {x['rs']} · 1주 {x['w1']}% · 1달 {x['m1']}% · 고점 대비 {x['h52']}% → {x['act']}")
    s.append('큰 업종(11개) 앞: ' + ' · '.join(f"{b['name']} 1달 {b['rel_m1']}%p" for b in doc.get('big') or []))
    s.append('뒤쫓는: ' + ' · '.join(f"{c['name']}({c['rank']})" for c in doc.get('chase') or []))
    s.append('관심 업종: ' + ' · '.join(f"{a['label']} {a['rank']}/{a['of']}{' 점검' if a.get('review') else ''}" for a in (doc.get('axes') or {}).values()))
    return '\n'.join(s)


def score_hist():
    """1위 업종의 다음 20거래일 S&P 대비 초과 수익 — 지금 hilo의 m1(약 21거래일)로 20거래일 전 줄만 채점(근사)."""
    H = hist_rows()
    if len(H) <= 20:
        print(f'채점할 줄 없음(쌓인 줄 {len(H)} — 21줄부터)')
        return 0
    _dates, rows, spy, _, _ok = load()
    asof = _dates['index']
    h = H[-21]
    M = [rows[t] for t in h.get('members') or [] if t in rows]
    r = med(x['m1'] for x in M)
    if r is None or spy.get('m1') is None:
        print('채점 재료 없음')
        return 0
    h['score_20d'] = round(r - spy['m1'], 2)
    h['scored_at'] = asof
    with open(HIST, 'w', encoding='utf-8') as f:
        for x in H:
            f.write(json.dumps(x, ensure_ascii=False) + '\n')
    print(f"{h.get('ed')} 1위 {h.get('lead_name')} → 20거래일 뒤 S&P 대비 {h['score_20d']}%p")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', help='브리프 판 날짜 YYYY-MM-DD')
    ap.add_argument('--print', action='store_true')
    ap.add_argument('--score', action='store_true')
    ap.add_argument('--dry', action='store_true', help='쓰지 않고 요약만')
    a = ap.parse_args()
    if a.score:
        return score_hist()
    dates, rows, spy, ko, has_sub = load()
    bad = []
    if not rows:
        bad.append('종목 자료 없음(index·hilo)')
    if any(spy.get(k) is None for k in ('d1', 'w1', 'm1', 'm3')):
        bad.append('SPY 기준 등락 빠짐(sectors.json)')
    if not has_sub:
        bad.append('세부 업종 명부 못 읽음(chart/db/sp500.csv)')
    if len(set(dates.values())) != 1:
        bad.append(f'자료 기준일이 서로 다름 {dates} — 차트 엔진 갱신 중일 수 있음')
    if bad:
        print('대장 업종 판 안 씀: ' + ' · '.join(bad), file=sys.stderr)
        return 2
    asof = dates['index']
    ed = a.date or str(asof)
    doc = build(asof, rows, spy, ko)
    if not doc.get('lead'):
        print('대장 업종 판 안 씀: 순위를 매길 무리 없음', file=sys.stderr)
        return 2
    doc, row = with_history(doc, ed)
    if not a.dry:
        write(doc, row, ed)
    if a.print or a.dry:
        print(summary(doc))
    return 0


if __name__ == '__main__':
    sys.exit(main())
