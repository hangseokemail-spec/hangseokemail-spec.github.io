#!/usr/bin/env python3
"""석코노미 Next — 차기 대장 업종·대장주의 '싹' 찾기 (2026-12-13 재기획 회의, 포트·다음 후보석)

Next는 '다음 주 볼 것'이 아니라 '다음 대장 업종이 될 싹'이다. 기존 세 축(반도체·사이버보안·AI 빅테크)은 뺀다.
풀에 이미 있는 자료만 읽는다(원천 호출 0, 표준 라이브러리만).

입력(상수 — 인자로 바꿀 수 있음)
  --px      chart/data/t/<T>.json        일봉 OHLCV(S&P 500 + TOP100, 약 320거래일, Seok's Picker 공동 풀)
  --univ    chart/db/universe.json       종목·섹터·시총(10억 달러)
  --gics    chart/db/sp500.csv           GICS 세부 업종(126개) / chart/db/subind_ko.json 한글 이름
  --prof    core/data/companies/us_profile.json   Finviz 1,871곳 — 업종·시총·PER·선행 PER(→ 선행 이익 성장 어림)
  --est     core/data/yf_est.json        EPS 추정 30일 변화(trend30_pct)·30일 상향−하향(rev30) — TOP100·레이더 명부 약 130곳
  --reco    core/data/fh_reco.json       애널리스트 추천 인원 달별(TOP100)
  --insider core/data/insider_signal.json 30일 내부자 점수(시장 전체)
  --f13     <ledger>/snap/guru13f/data/stats.json   13F 최근 분기 새 매수·순매수(공개 구루 앱 자료의 사본)
  --calls   <ledger>/radar/calls_ko      어닝콜 풀이 — tone.guide_dir(raise/maintain/mixed/lower)
  (13F·어닝콜은 비공개 장부 폴더에 있어 없으면 중립 0.5로 두고 건너뜀 — 결과에 '자료 없음' 표시)

점수(업종마다, 각 항목을 업종 사이 백분위 0~1로 바꾼 뒤 가중합 ×100)
  상대강도 변화 rs_chg   0.25  63거래일 SPY 대비 초과수익 중앙값의 업종 순위가 21거래일 전보다 얼마나 올랐나
  이번 주 rs_1w          0.10  5거래일 SPY 대비 초과수익 중앙값
  상대강도 수준 rs_lvl   0.10  63거래일 초과수익 중앙값
  폭 breadth             0.10  50일선 위 종목 비율
  거래대금 vol           0.10  최근 20일 평균 거래대금 ÷ 그 앞 60일 평균(중앙값)
  매집 accum             0.05  최근 20일 오른 날 거래량 ÷ 내린 날 거래량(중앙값)
  추정 상향 est          0.10  yf_est trend30_pct 중앙값(+ rev30 부호) — 덮는 종목이 없으면 중립
  선행 성장 fwd          0.05  PER÷선행 PER−1(Finviz) 중앙값
  애널리스트 reco        0.05  강력매수+매수 비중 한 달 변화(fh_reco) 평균
  13F f13                0.05  최근 분기 새 매수·순매수에 든 구루 수 합
  어닝콜 calls           0.05  최근 콜 가이던스 방향 평균(raise +1 · maintain/mixed 0 · lower −1)
거르기
  · 세 축 제외: 세부 업종 Semiconductors·Semiconductor Materials & Equipment, 사이버보안·AI 빅테크 종목
  · 유동성: 20일 평균 거래대금 2천만 달러 이상 종목이 3곳 이상인 업종만
  · 이미 대장: 직전 구간(126~63거래일 전)에도, 지금(최근 63일)도 상대강도 순위 상위 10%면 '이미 대장'으로 빼고 따로 적음
  · 방어 표시: 업종 60일 일간 수익률의 SPY 베타 < 0.5면 '방어'(돈이 숨는 곳일 수 있음 — 싹인지 피난처인지 카드에서 가름)
  · AI 곁가지 표시: 업종 60일 일간 수익률과 SMH의 상관 ≥0.6이면 'AI 곁가지'(빼지는 않음 — 세 축과 분산이 안 된다는 뜻)
대장주 후보(업종 안): 63일 초과수익 + 52주 고점 근접 + 거래대금 증가 백분위 합, 시총 50억 달러 이상, 위 둘

쓰기:  python3 core/council/2026-12-13-seokonomy-replan/next_scan.py [--ledger /home/user/seoks-ledger] [--top 8] [--json out.json]
"""
import argparse, csv, glob, json, os, statistics as st, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
P = lambda *a: os.path.join(HUB, *a)

EXCL_SUB = {'Semiconductors', 'Semiconductor Materials & Equipment'}
CYBER = {'CRWD', 'PANW', 'FTNT', 'ZS', 'NET', 'OKTA', 'S', 'TENB', 'QLYS', 'RBRK', 'VRNS', 'GEN', 'AKAM', 'CHKP', 'CYBR'}
AI_BIG = {'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'META', 'NVDA', 'AAPL', 'ORCL'}
EXCL_T = CYBER | AI_BIG
W = {'rs_chg': .25, 'rs_1w': .10, 'rs_lvl': .10, 'breadth': .10, 'vol': .10, 'accum': .05,
     'est': .10, 'fwd': .05, 'reco': .05, 'f13': .05, 'calls': .05}
NAME_KO = {'rs_chg': '상대강도 변화', 'rs_1w': '이번 주', 'rs_lvl': '상대강도', 'breadth': '폭', 'vol': '거래대금',
           'accum': '매집', 'est': '추정 상향', 'fwd': '선행 성장', 'reco': '애널리스트', 'f13': '13F', 'calls': '어닝콜'}


MISSING = []   # 읽지 못한 입력(경로·까닭) — 결과에 함께 적는다(12/13 두 번째 시각: 손상된 날도 정상처럼 보이지 않게)


def load(p, default=None):
    try:
        with open(p) as f:
            return json.load(f)
    except FileNotFoundError:
        MISSING.append((str(p), '없음'))
    except Exception as e:
        MISSING.append((str(p), type(e).__name__))
        print(f'입력 읽기 실패: {p} ({type(e).__name__})', file=sys.stderr)
    return default


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def pct_rank(d):
    """{k: v} → {k: 0~1 백분위}, None은 None."""
    # 같은 값은 같은 백분위(순위 구간 평균) — 입력 순서가 점수를 바꾸지 않게(12/13 두 번째 시각 GPT 지적)
    ks = sorted([k for k, v in d.items() if v is not None], key=lambda k: d[k])
    n = len(ks)
    out = {k: None for k in d}
    i = 0
    while i < n:
        j = i
        while j + 1 < n and d[ks[j + 1]] == d[ks[i]]:
            j += 1
        r = ((i + j) / 2) / (n - 1) if n > 1 else .5
        for k in ks[i:j + 1]:
            out[k] = r
        i = j + 1
    return out


def ret(c, n, end=0):
    """끝에서 end일 전 종가 기준 n일 수익률(%)"""
    i1 = len(c) - 1 - end
    i0 = i1 - n
    if i0 < 0 or c[i0] in (None, 0) or c[i1] is None:
        return None
    return (c[i1] / c[i0] - 1) * 100


def corr(a, b):
    n = min(len(a), len(b))
    a, b = a[-n:], b[-n:]
    if n < 20:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a) ** .5
    vb = sum((x - mb) ** 2 for x in b) ** .5
    if not va or not vb:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb)


def beta(a, b):
    n = min(len(a), len(b))
    a, b = a[-n:], b[-n:]
    if n < 20:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    vb = sum((y - mb) ** 2 for y in b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / vb if vb else None


def daily(c):
    return [(c[i] / c[i - 1] - 1) for i in range(1, len(c)) if c[i - 1]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--px', default=P('chart', 'data', 't'))
    ap.add_argument('--univ', default=P('chart', 'db', 'universe.json'))
    ap.add_argument('--gics', default=P('chart', 'db', 'sp500.csv'))
    ap.add_argument('--gics-ko', default=P('chart', 'db', 'subind_ko.json'))
    ap.add_argument('--prof', default=P('core', 'data', 'companies', 'us_profile.json'))
    ap.add_argument('--est', default=P('core', 'data', 'yf_est.json'))
    ap.add_argument('--reco', default=P('core', 'data', 'fh_reco.json'))
    ap.add_argument('--insider', default=P('core', 'data', 'insider_signal.json'))
    ap.add_argument('--ledger', default='/home/user/seoks-ledger')
    ap.add_argument('--min-dv', type=float, default=20e6)
    ap.add_argument('--top', type=int, default=8)
    ap.add_argument('--json', default=None)
    ap.add_argument('--lag', type=int, default=0, help='끝에서 N거래일을 잘라 과거 시점으로 다시 채점(지난주 대조용 — 가격 칸만 되돌아감)')
    a = ap.parse_args()

    # ── 업종 지도: GICS 세부 업종, S&P 밖 종목은 Finviz 업종 → 가장 많이 겹치는 GICS 세부 업종으로
    gics = {r['Symbol'].replace('.', '-'): r['GICS Sub-Industry'] for r in csv.DictReader(open(a.gics))}
    gko = load(a.gics_ko, {})
    univ = {x['t']: x for x in load(a.univ, {}).get('list', [])}
    prof = load(a.prof, {})
    cols = prof.get('cols', [])
    pro = {r[0]: dict(zip(cols, r)) for r in prof.get('rows', [])}
    fv2g = {}
    for t, s in gics.items():
        ind = (pro.get(t) or {}).get('industry')
        if ind:
            fv2g.setdefault(ind, {}).setdefault(s, 0)
            fv2g[ind][s] += 1
    fv2g = {k: max(v, key=v.get) for k, v in fv2g.items()}

    def sub_of(t):
        if t in gics:
            return gics[t]
        ind = (pro.get(t) or {}).get('industry')
        return fv2g.get(ind)

    # ── 가격
    px = {}
    for f in glob.glob(os.path.join(a.px, '*.json')):
        d = load(f)
        if not d or 'chart' not in d:
            continue
        ch = d['chart']
        if len(ch.get('c', [])) < 140:
            continue
        if a.lag:
            ch = {k: (v[:-a.lag] if isinstance(v, list) else v) for k, v in ch.items()}
        px[os.path.basename(f)[:-5]] = ch
    if 'SPY' not in px:
        sys.exit('SPY 일봉 없음')
    asof = px['SPY']['t'][-1]
    spy = px['SPY']['c']
    smh_d = daily(px['SMH']['c'][-61:]) if 'SMH' in px else None
    spy_d = daily(spy[-61:])

    # ── 곁자료
    est = (load(a.est, {}) or {}).get('data', {})
    reco = (load(a.reco, {}) or {}).get('data', {})
    ins = (load(a.insider, {}) or {}).get('data', {})
    f13 = {}
    st13 = load(os.path.join(a.ledger, 'snap', 'guru13f', 'data', 'stats.json'))
    f13_p = None
    if isinstance(st13, list):
        qs = [x for x in st13 if x.get('sec') == 'quarter']
        if qs:
            q = qs[-1]
            f13_p = q.get('p')
            for row in q.get('newbuys', []):
                f13[row[0]] = f13.get(row[0], 0) + (row[2] or 0)
            for row in q.get('netbuy', []):
                f13[row[0]] = f13.get(row[0], 0) + len(row[3] or [])
    calls = {}
    cdir = os.path.join(a.ledger, 'radar', 'calls_ko')
    for f in sorted(glob.glob(os.path.join(cdir, '*.json'))):
        d = load(f) or {}
        t, g, dt = d.get('ticker'), (d.get('tone') or {}).get('guide_dir'), d.get('call_date') or ''
        if not t or g is None:
            continue
        v = {'raise': 1, 'lower': -1}.get(g, 0)
        if t not in calls or dt >= calls[t][1]:
            calls[t] = (v, dt)

    # ── 종목별 지표
    S = {}
    for t, ch in px.items():
        if t in ('SPY', 'SMH', 'SOXX', 'QQQ', 'RSP') or (univ.get(t, {}).get('sector') in (None, 'ETF') and t not in gics):
            continue
        c, v = ch['c'], ch.get('v') or []
        if ch['t'][-1] != asof:
            continue
        sub = sub_of(t)
        if not sub:
            continue
        r63 = ret(c, 63); r63p = ret(c, 63, 21); r63pp = ret(c, 63, 63)
        s63 = ret(spy, 63); s63p = ret(spy, 63, 21); s63pp = ret(spy, 63, 63)
        dv = [ci * vi for ci, vi in zip(c, v) if ci and vi]
        dv20 = sum(dv[-20:]) / 20 if len(dv) >= 80 else None
        dv60 = sum(dv[-80:-20]) / 60 if len(dv) >= 80 else None
        up = sum(v[i] for i in range(len(c) - 20, len(c)) if c[i] > c[i - 1])
        dn = sum(v[i] for i in range(len(c) - 20, len(c)) if c[i] < c[i - 1])
        ma50 = sum(c[-50:]) / 50
        hi = max(c[-252:])
        e = est.get(t, {}).get('derived') or {}
        pf = pro.get(t) or {}
        fwd = (pf['pe'] / pf['fpe'] - 1) * 100 if pf.get('pe') and pf.get('fpe') and pf['pe'] > 0 and pf['fpe'] > 0 else None
        if fwd is not None:
            fwd = max(-50, min(100, fwd))
        rc = None
        if reco.get(t) and len(reco[t]) >= 2:
            def bull(r):
                tot = sum(r[1:6]) or 1
                return (r[1] + r[2]) / tot
            rc = (bull(reco[t][0]) - bull(reco[t][1])) * 100
        mc = univ.get(t, {}).get('mcap')
        if mc is None and pf.get('mcap'):
            mc = pf['mcap'] / 1000
        S[t] = dict(sub=sub, ex63=None if r63 is None else r63 - s63,
                    ex63_prev=None if r63p is None else r63p - s63p,
                    ex63_6m=None if r63pp is None else r63pp - s63pp,
                    ex5=(ret(c, 5) or 0) - (ret(spy, 5) or 0),
                    above50=c[-1] > ma50, near_hi=c[-1] / hi * 100, dv20=dv20,
                    dvr=(dv20 / dv60) if dv20 and dv60 else None, accum=(up / dn) if dn else None,
                    est=e.get('trend30_pct'), rev30=e.get('rev30'), fwd=fwd, reco=rc,
                    f13=f13.get(t, 0), calls=calls.get(t, (None,))[0], ins=(ins.get(t) or {}).get('score'),
                    mcap=mc, d60=daily(c[-61:]), name=pf.get('name_ko') or pf.get('name') or univ.get(t, {}).get('name') or t)

    # ── 업종 묶기
    G = {}
    for t, s in S.items():
        G.setdefault(s['sub'], []).append(t)
    rows, excluded = {}, {'세 축': [], '유동성·종목 수': [], '이미 대장': []}
    for g, ts in G.items():
        if g in EXCL_SUB:
            excluded['세 축'].append(g)
            continue
        ts = [t for t in ts if t not in EXCL_T]
        liq = [t for t in ts if (S[t]['dv20'] or 0) >= a.min_dv]
        if len(liq) < 3:
            excluded['유동성·종목 수'].append(g)
            continue
        m = lambda k: med([S[t][k] for t in liq])
        ests = [S[t]['est'] for t in liq if S[t]['est'] is not None]
        revs = [S[t]['rev30'] for t in liq if S[t]['rev30'] is not None]
        # 업종 일간 수익률(같은 가중)과 SMH 상관
        dl = [S[t]['d60'] for t in liq if len(S[t]['d60']) == 60]
        gd = [sum(x[i] for x in dl) / len(dl) for i in range(60)] if dl else []
        rows[g] = dict(n=len(liq), members=liq, ex63=m('ex63'), ex63_prev=m('ex63_prev'), ex63_6m=m('ex63_6m'),
                       ex5=m('ex5'), breadth=sum(S[t]['above50'] for t in liq) / len(liq) * 100,
                       vol=m('dvr'), accum=m('accum'),
                       est=(st.median(ests) if ests else None), est_n=len(ests),
                       rev30=(sum(revs) if revs else None),
                       fwd=m('fwd'), reco=(st.mean([S[t]['reco'] for t in liq if S[t]['reco'] is not None])
                                           if any(S[t]['reco'] is not None for t in liq) else None),
                       f13=sum(S[t]['f13'] for t in liq) or None,
                       calls=(st.mean([S[t]['calls'] for t in liq if S[t]['calls'] is not None])
                              if any(S[t]['calls'] is not None for t in liq) else None),
                       calls_n=sum(S[t]['calls'] is not None for t in liq),
                       ins=sum(S[t]['ins'] or 0 for t in liq),
                       smh_corr=corr(gd, smh_d) if smh_d and gd else None,
                       beta=beta(gd, spy_d) if gd else None)

    # 순위 — 지금·21일 전·126일 전 상대강도 순위
    r_now = pct_rank({g: r['ex63'] for g, r in rows.items()})
    r_prev = pct_rank({g: r['ex63_prev'] for g, r in rows.items()})
    r_6m = pct_rank({g: r['ex63_6m'] for g, r in rows.items()})
    for g, r in rows.items():
        r['rank_now'], r['rank_prev'], r['rank_6m'] = r_now[g], r_prev[g], r_6m[g]
        r['rs_chg'] = None if r_now[g] is None or r_prev[g] is None else r_now[g] - r_prev[g]
    for g in list(rows):
        r = rows[g]
        if (r['rank_now'] or 0) >= .9 and (r['rank_6m'] or 0) >= .9:
            excluded['이미 대장'].append(g)
            del rows[g]

    comp_src = {'rs_chg': 'rs_chg', 'rs_1w': 'ex5', 'rs_lvl': 'ex63', 'breadth': 'breadth', 'vol': 'vol',
                'accum': 'accum', 'est': 'est', 'fwd': 'fwd', 'reco': 'reco', 'f13': 'f13', 'calls': 'calls'}
    pr = {k: pct_rank({g: r[src] for g, r in rows.items()}) for k, src in comp_src.items()}
    for g, r in rows.items():
        parts = {k: (pr[k][g] if pr[k][g] is not None else .5) for k in W}
        r['parts'] = {k: round(v, 2) for k, v in parts.items()}
        r['score'] = round(100 * sum(W[k] * parts[k] for k in W), 1)
        r['missing'] = [NAME_KO[k] for k in W if pr[k][g] is None]
        r['ai_link'] = r['smh_corr'] is not None and r['smh_corr'] >= .6
        r['defensive'] = r['beta'] is not None and r['beta'] < .5
        # 대장주 후보
        ms = [t for t in r['members'] if (S[t]['mcap'] or 0) >= 5]
        if len(ms) < 2:
            ms = r['members']
        p1 = pct_rank({t: S[t]['ex63'] for t in ms}); p2 = pct_rank({t: S[t]['near_hi'] for t in ms})
        p3 = pct_rank({t: S[t]['dvr'] for t in ms})
        sc = {t: (p1[t] or 0) + (p2[t] or 0) + (p3[t] or 0) for t in ms}
        r['leaders'] = [dict(t=t, name=S[t]['name'], ex63=round(S[t]['ex63'] or 0, 1), near_hi=round(S[t]['near_hi'], 1),
                             dvr=round(S[t]['dvr'] or 0, 2), mcap=round(S[t]['mcap'] or 0, 1),
                             est=S[t]['est'], f13=S[t]['f13'], calls=S[t]['calls'])
                        for t in sorted(ms, key=lambda t: -sc[t])[:2]]
        r['members'] = [[t, round(S[t]['ex63'] or 0, 1), S[t]['f13'], S[t]['est'], S[t]['calls']] for t in sorted(r['members'], key=lambda t: -(S[t]['ex63'] or -999))]

    top = sorted(rows.items(), key=lambda kv: -kv[1]['score'])[:a.top]
    out = dict(asof=asof, made_by='core/council/2026-12-13-seokonomy-replan/next_scan.py', weights=W,
               f13_quarter=f13_p, n_industries=len(rows) + sum(len(v) for v in excluded.values()),
               n_scored=len(rows), excluded=excluded, missing_inputs=[dict(path=a_, why=b_) for a_, b_ in MISSING],
               top=[dict(sub=g, sub_ko=gko.get(g, g), **{k: (round(v, 2) if isinstance(v, float) else v)
                                                        for k, v in r.items()}) for g, r in top])
    if a.json:
        with open(a.json, 'w') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    # 표
    print(f"기준 {asof} · 채점 업종 {len(rows)} · 제외 세 축 {len(excluded['세 축'])} / 유동성 {len(excluded['유동성·종목 수'])} / 이미 대장 {len(excluded['이미 대장'])}")
    if MISSING:
        print('읽지 못한 입력:', ', '.join(f'{x}({y})' for x, y in MISSING))
    print('이미 대장:', ', '.join(gko.get(g, g) for g in excluded['이미 대장']) or '없음')
    print('| # | 업종 | 점수 | 63일 초과 | 순위 21일 전→지금 | 이번 주 초과 | 50일선 위 | 거래대금 | 추정 30일(n) | 13F | 콜 | SMH 상관 | 베타 | 대장주 후보 |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for i, (g, r) in enumerate(top, 1):
        f = lambda x, d=1: '–' if x is None else f'{x:+.{d}f}'
        ld = ' · '.join(f"{x['t']}({x['ex63']:+.0f}%p, 고점 {x['near_hi']:.0f}%)" for x in r['leaders'])
        print(f"| {i} | {gko.get(g, g)} | {r['score']} | {f(r['ex63'])}%p | {r['rank_prev']*100:.0f}→{r['rank_now']*100:.0f} | "
              f"{f(r['ex5'])}%p | {r['breadth']:.0f}% | ×{(r['vol'] or 0):.2f} | {f(r['est'],2)}({r['est_n']}) | "
              f"{r['f13'] or 0} | {f(r['calls'],1)}({r['calls_n']}) | {'–' if r['smh_corr'] is None else format(r['smh_corr'], '.2f')}{' AI곁' if r['ai_link'] else ''} | {'–' if r['beta'] is None else format(r['beta'], '.2f')}{' 방어' if r['defensive'] else ''} | {ld} |")


if __name__ == '__main__':
    main()
