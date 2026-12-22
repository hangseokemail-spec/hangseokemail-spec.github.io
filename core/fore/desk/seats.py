#!/usr/bin/env python3
"""기자 열네 자리의 자료 묶음과 들어오기 전 시험. 자리의 명단은 다양성 협의의 EYES14, 규칙은 RULES.md 6절.

  python3 core/fore/desk/seats.py paper --out 폴더 [--asof 날짜]   자리마다 문제지 둘: <자리>.md(제 자료), <자리>-swap.md(바꿔치기한 자료)
  python3 core/fore/desk/seats.py grade --dir 폴더                 답 <자리>.a.json <자리>.b.json(되풀이) <자리>.swap.json 을 채점

자료에는 날짜를 적지 않고 "1주 전, 1년 전"으로만 적는다. 바꿔치기한 것을 날짜로 알아채지 못하게 하려는 것이다.
한 자리의 자료는 다른 자리에 주지 않는다. 모두가 함께 보는 것은 물음에 적힌 값과 과거에 일어난 비율뿐이다.
"""
import argparse, bisect, datetime as dt, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import engine as E  # noqa: E402
import packs  # noqa: E402

# 자리: (이름, 담당, 모델, 한 줄, 생각하는 순서, 바꿔치기 방법). 시험할 수 없는 자리는 까닭을 GAP에 적는다
SEATS = {
    'mulgil': ('물길', '돈의 양', 'claude', '주가는 돈이 가는 쪽으로 흐른다', '정부 잔고, 역레포, 지준, 국채 발행, 중앙은행 자산을 하나씩 더하고 빼서 앞으로 석 달 돈이 느는지 주는지 정한다. 느는 폭이 3년 중 어디쯤인지로 확률을 얼마나 옮길지 정한다.', 'date'),
    'bitjaeng': ('빚쟁이', '신용', 'astra', '약한 회사가 돈을 못 빌리면 그다음은 모두의 일이다', '하이일드가 국채보다 약해지는지, 3년 중 어디쯤인지, 최근 석 달 방향이 바뀌었는지를 차례로 본다. 나빠지는 속도가 수준보다 먼저다.', 'date'),
    'baljaguk': ('발자국', '가격과 폭', 'claude', '값이 먼저 말하고 까닭은 나중에 온다', '지수의 추세, 200일선 위 종목의 비율, 신고가와 신저가, 앞서는 업종을 차례로 본다. 지수와 속살이 다르게 말하면 속살을 믿는다.', 'date'),
    'boheom': ('보험료', '변동성의 값', 'neon', '무서워하는 사람이 내는 값에 답이 있다', '짧은 보험과 긴 보험의 값, 풋과 콜의 비율, 꼬리 위험의 값, 채권의 출렁임을 본다. 짧은 쪽이 긴 쪽보다 비싸면 급락을 높이고, 모두 싸면 출렁임이 커질 여지를 높인다.', 'date'),
    'bukjeok': ('북적', '쏠린 자리', 'astra', '모두가 탄 배는 작은 파도에도 기운다', '선물 순포지션의 3년 중 위치, 신용잔고, 공매도 거래 비중을 본다. 90 위나 10 아래면 되감길 때의 방향을 먼저 정하고, 가운데면 과거 비율에 머문다.', 'date'),
    'jangbu': ('장부', '이익 예상', 'claude', '주가는 이익을 따라간다, 늦더라도', '내년 이익 추정이 오른 회사의 비율, 업종별 차이, 큰 회사들의 추정 변화를 본다. 추정이 오르는 업종은 견주는 물음에서 올리고, 내리는 업종은 내린다.', 'mirror'),
    'seoryu': ('서류철', '공시 재무', 'astra', '숫자는 말보다 늦게 거짓말한다', '회사마다 매출의 속도, 영업이익률의 변화, 번 돈에서 설비에 쓰는 몫을 본다. 매출과 이익률이 함께 좋아지는 회사와 업종을 올리고, 버는 속도보다 쓰는 속도가 빠른 곳을 내린다. 지수 물음은 과거 비율에 머문다.', 'mirror'),
    'gongjang': ('공장 앞', '반도체 물량과 값', 'claude', '공장 문 앞의 트럭 수를 센다', '메모리 현물 값의 방향, 한국의 열흘 수출, 대만의 월매출을 차례로 본다. 셋이 같은 쪽이면 반도체 물음을 크게 옮기고, 엇갈리면 값이 먼저 꺾인 쪽을 믿는다. 반도체가 아닌 물음은 과거 비율에 머문다.', 'date'),
    'jigap': ('지갑', '임원의 매매', 'neon', '자기 돈으로 산 사람의 말만 듣는다', '장에서 산 임원과 판 임원의 수와 돈, 여럿이 함께 산 회사, 업종별 치우침을 본다. 파는 까닭은 많고 사는 까닭은 하나이므로 매수를 더 무겁게 본다.', 'mirror'),
    'yetgil': ('옛길', '닮은 옛날', 'neon', '이번만 다른 적은 거의 없었다', '코드가 골라 준 닮은 날 다섯의 결과를 센다. 다섯 가운데 몇 번이었는지를 과거 비율과 반씩 섞는다. 그 밖의 생각은 더하지 않는다.', 'far'),
}
NAMES = '가나다라마바사아자차카타'      # 서류철의 회사 열둘. 이름을 알면 자료 대신 기억으로 답하므로 가린다
OWN = {'seoryu': [{'id': f'co{i + 1:02d}.6m', 'title': f'6월까지 {n} 회사 주식이 시장(SPY)보다 더 번다', 'base': .48} for i, n in enumerate(NAMES)]}     # 그 자리에만 묻는 물음
GAP = {'wolgeup': '지표의 지난 값이 서버 장부에만 있어 서버에서 시험', 'dojang': '원문을 웹에서 직접 찾는 자리라 되풀이와 닮음만 시험', 'gwangjang': '그록봇의 하루 수집을 받아야 함', 'chaeksang': '비공개 리서치라 비공개 저장소에서 시험'}
CHIPS = ('NVDA', 'AVGO', 'AMD', 'MU', 'INTC', 'QCOM', 'TXN', 'AMAT', 'LRCX', 'KLAC', 'ADI', 'MRVL', 'NXPI', 'MCHP', 'ON', 'TSM', 'ASML')
ASK = ['spx_up.1w', 'spx_big_dn.1w', 'spx_up.1m', 'spx_newlow.1m', 'spx_big_dn.1m', 'vix20.1m', 'vix30.3m', 'spx_up.3m', 'spx_ath.3m', 'spx_dd10.3m', 'spx_up.6m', 'spx_dd10.6m', 'spx_newlow.6m', 'semi_rel.1m', 'semi_rel.3m', 'semi_dd20.3m', 'semi_dd20.6m',
       'small_rel.1m', 'small_rel.3m', 'defen_rel.1m', 'defen_rel.3m', 'energy_rel.3m', 'soft_rel.3m', 'y10_up.3m', 'oil_up.3m', 'gold_up.3m', 'krw_dn.3m']


def J(p):
    return packs.load(p, {}) or {}


def line(rows, asof, diff=False):
    """[(날짜, 값)] → 지금 값, 그때그때의 변화, 3년 중 위치(0~100). 날짜는 적지 않는다."""
    rows = sorted((str(a)[:10], float(b)) for a, b in rows if b is not None and str(a)[:10] <= asof)
    if not rows:
        return None
    D = [a for a, _ in rows]; v = rows[-1][1]; t = dt.date.fromisoformat(asof); o = {'지금': round(v, 3)}
    for n, k in ((7, '1주'), (30, '1개월'), (91, '3개월'), (365, '1년')):
        i = bisect.bisect_right(D, (t - dt.timedelta(n)).isoformat()) - 1
        if i >= 0 and i < len(rows) - 1:
            p = rows[i][1]; o[k + ' 전보다'] = f'{v - p:+.2f}' if diff or p <= 0 else f'{(v / p - 1) * 100:+.1f}%'
    w = [b for a, b in rows if a >= (t - dt.timedelta(1096)).isoformat()]
    if len(w) >= 24:
        o['3년 중 위치'] = round(100 * float(np.mean([x <= v for x in w])))
    return o


def table(x, *path):
    """{날짜: {열: 값}} 꼴에서 한 열."""
    out = []
    for d, r in x.items():
        for k in path:
            r = r.get(k) if isinstance(r, dict) else None
        if isinstance(r, (int, float)):
            out.append((d, r))
    return out


def fred(sid, asof):
    since = (dt.date.fromisoformat(asof) - dt.timedelta(1100)).isoformat()
    return line([(a, b) for a, b, k in E.macro('fred:' + sid, since) if str(k)[:10] <= asof], asof, diff=sid not in ('TOTBKCR', 'WALCL'))


def mulgil(w, a, s):
    L, T = J('core/series/us_liq.json').get('hist', {}), J('core/series/us_treasury.json').get('hist', {})
    return {'재무부 통장 잔고(십억 달러, 늘면 시장에서 돈이 빠짐)': line(J('core/series/tga_daily.json').get('rows', []), a), '은행 지준(십억 달러)': line(L.get('reserves', []), a), '역레포 잔액(십억 달러)': line(L.get('rrp', []), a, True),
            '세계 중앙은행 자산(십억 달러)': line(L.get('global_cb', []), a), '국채 4주 순발행(십억 달러)': line(T.get('net_issue_4w', []), a, True)}


def bitjaeng(w, a, s):
    R = J('core/series/us_ratios.json').get('data', {}); o = {'하이일드 채권 나누기 국채(오르면 신용이 좋아짐)': line(table(R, 'hyg_ief'), a), '위 비율의 60거래일 변화율 %': line(table(R, 'm11'), a, True)}
    if not s:
        o.update({n: fred(k, a) for k, n in (('BAMLH0A0HYM2', '하이일드 스프레드 %p'), ('BAMLC0A0CM', '투자등급 스프레드 %p'), ('NFCI', '금융여건지수(0보다 낮으면 느슨함)'), ('TOTBKCR', '은행 대출과 증권(십억 달러)'))})
    return o


def baljaguk(w, a, s):
    B = J('core/series/us_breadth.json').get('data', {}); names = {'^GSPC': 'S&P 500', 'SMH': '반도체', 'IGV': '소프트웨어', 'IWM': '소형주', 'XLE': '에너지', 'XLP': '필수소비재', 'XLU': '전기', 'XLF': '금융'}; o = {}
    for t, n in names.items():
        if t in w.px and not np.isnan(w.px[t][-1]):
            x = w.px[t]; o[n] = {k: f'{(x[-1] / x[-1 - m] - 1) * 100:+.1f}%' for m, k in ((5, '1주'), (21, '1개월'), (63, '3개월'), (252, '1년'))}; o[n]['200일 평균에서'] = f'{(x[-1] / np.nanmean(x[-200:]) - 1) * 100:+.1f}%'; o[n]['1년 최고에서'] = f'{(x[-1] / np.nanmax(x[-252:]) - 1) * 100:+.1f}%'
    return {'값': o, '200일선 위 종목 비율 %': line(table(B, 'spx', 'a200'), a, True), '50일선 위 종목 비율 %': line(table(B, 'spx', 'a50'), a, True), '신고가 종목 수 빼기 신저가 종목 수': line(table(B, 'spx', 'nhnl'), a, True)}


def boheom(w, a, s):
    V, C = J('core/series/us_vol.json').get('hist', {}), J('core/series/us_cboe.json').get('data', {}); o = {'주식 변동성 30일(VIX)': line(V.get('vix', []), a), '아흐레짜리': line(V.get('vix9d', []), a), '석 달짜리': line(V.get('vix3m', []), a), '채권 변동성(MOVE)': line(V.get('move', []), a), '꼬리 위험의 값(SKEW)': line(table(C, 'skew'), a)}
    pc = line([(d, r['pc'].get('equity')) for d, r in C.items() if isinstance(r.get('pc'), dict)] + table(C, 'pc.equity'), a, True)
    return {**o, **({'주식 풋 나누기 콜': pc} if pc and not s else {})}


def bukjeok(w, a, s):
    F, K = J('core/series/us_cot.json').get('hist', {}), J('core/series/us_cmdty.json').get('cot', {}); o = {}
    a3 = (dt.date.fromisoformat(a) - dt.timedelta(3)).isoformat()          # 화요일 기준 값이 금요일에 나온다
    for k, n in (('es', 'S&P 500 선물'), ('nq', '나스닥100 선물'), ('ty', '10년 국채 선물'), ('dx', '달러 선물')):
        for m, u in (('lev', '헤지펀드'), ('am', '자산운용사')):
            o[f'{n} {u} 순매수(미결제 대비 %)'] = line(F.get(k, {}).get(m, []), a3, True)
    for k, n in (('crude', '원유'), ('gold', '금'), ('copper', '구리')):
        h = K.get(k, {}); o[f'{n} 선물 투기 자금 순매수(미결제 대비 %)'] = line(h.get('hist', []) if isinstance(h, dict) else [], a3, True)
    M = [((dt.date.fromisoformat(d) + dt.timedelta(48)).isoformat(), v / 1000) for d, v in table(J('core/series/us_margin.json').get('data', {}), 'debit_mn')]
    o['빚내서 산 주식(신용잔고, 십억 달러)'] = line(M, a)
    return o


def jangbu(w, a, s):
    U = {x['t']: x for x in J('chart/db/universe.json').get('list', [])}; D = {**J('core/data/yf_est_sp500.json').get('data', {}), **J('core/data/yf_est.json').get('data', {})}; sg = -1 if s else 1; G, big = {}, []
    for t, r in D.items():
        e, v = (r.get('eps_trend') or {}).get('+1y') or {}, (r.get('eps_revisions') or {}).get('+1y') or {}; u = U.get(t)
        if not u or not e.get('current') or not e.get('30daysAgo') or not e.get('90daysAgo') or e['90daysAgo'] <= 0:
            continue
        m1, m3 = sg * (e['current'] / e['30daysAgo'] - 1) * 100, sg * (e['current'] / e['90daysAgo'] - 1) * 100; up, dn = v.get('upLast30days') or 0, v.get('downLast30days') or 0
        if s:
            up, dn = dn, up
        for g in {u['sector_ko'], 'S&P 500 전체'} | ({'반도체'} if t in CHIPS else set()):
            G.setdefault(g, []).append((m1, m3, up, dn))
        big.append((u.get('mcap') or 0, u['name'], m1, m3, up, dn))
    row = lambda x: {'내년 이익 추정, 가운데 회사의 1개월 변화': f'{np.median([i[0] for i in x]):+.1f}%', '3개월 변화': f'{np.median([i[1] for i in x]):+.1f}%', '석 달 새 추정이 오른 회사': f'{np.mean([i[1] > 0 for i in x]):.0%}', '한 달 올린 건수/내린 건수': f'{sum(i[2] for i in x):.0f}/{sum(i[3] for i in x):.0f}', '회사 수': len(x)}  # noqa: E731
    return {'묶음별': {g: row(x) for g, x in sorted(G.items(), key=lambda k: -len(k[1])) if len(x) >= 5}, '큰 회사 열다섯': [{'회사': n, '1개월': f'{b:+.1f}%', '3개월': f'{c:+.1f}%', '올림/내림': f'{p:.0f}/{q:.0f}'} for _, n, b, c, p, q in sorted(big, reverse=True)[:15]]}


def seoryu(w, a, s):
    F = J('stock/data/fund/US_STOCK.json').get('t', {}); U = {x['t']: x for x in J('chart/db/universe.json').get('list', [])}; out, G = [], {}
    for t, x in F.items():
        q = sorted((r for r in rows_of(x) if r['filed'] <= a), key=lambda r: r['end'])
        if len(q) < 8 or t not in U:
            continue
        tot = lambda k, i, j: sum(r[k] for r in q[i:j]) if all(isinstance(r.get(k), (int, float)) for r in q[i:j]) else None  # noqa: E731,B023
        r1, r0, o1, o0, c1, f1, c0 = tot('rev', -4, None), tot('rev', -8, -4), tot('op', -4, None), tot('op', -8, -4), tot('capex', -4, None), tot('cfo', -4, None), tot('capex', -8, -4)
        if not r1 or not r0 or r0 <= 0:
            continue
        z = {'매출': (r1 / r0 - 1) * 100, '이익률': (o1 / r1 - o0 / r0) * 100 if o1 is not None and o0 is not None else None, '설비몫': abs(c1) / f1 * 100 if c1 is not None and f1 and f1 > 0 else None, '설비': (abs(c1) / abs(c0) - 1) * 100 if c1 is not None and c0 else None}
        out.append((U[t].get('mcap') or 0, z))
        for g in {U[t]['sector_ko']} | ({'반도체'} if t in CHIPS else set()):
            G.setdefault(g, []).append(z)
    f = lambda v, u='%': None if v is None else f'{v:+.1f}{u}'  # noqa: E731
    top = [z for _, z in sorted(((m, z) for m, z in out if None not in z.values()), key=lambda k: -k[0])[:len(NAMES)]]; g = sorted((k, v) for k, v in G.items() if len(v) >= 6); val = [v for _, v in g]
    if s:                                       # 뒤집기: 좋은 회사와 나쁜 회사, 좋은 업종과 나쁜 업종의 자료를 서로 바꾼다
        def flip(x, key):
            o = sorted(range(len(x)), key=lambda i: key(x[i])); y = list(x)
            for i, j in zip(o, reversed(o)):
                y[i] = x[j]
            return y
        good = lambda z: z['매출'] + 3 * z['이익률'] - z['설비몫'] / 5; top = flip(top, good); val = flip(val, lambda v: np.median([z['매출'] for z in v]))  # noqa: E731
    md = lambda v, k: (lambda y: round(float(np.median(y)), 1) if y else None)([z[k] for z in v if z[k] is not None])  # noqa: E731
    return {'읽는 법': '최근 네 분기와 그 앞 네 분기를 견줌', '업종별 가운데 회사': {k: {'매출 증가 %': md(v, '매출'), '영업이익률 변화 %p': md(v, '이익률'), '영업현금 가운데 설비에 쓴 몫 %': md(v, '설비몫'), '설비투자 증가 %': md(v, '설비'), '회사 수': len(v)} for (k, _), v in zip(g, val)},
            '큰 회사 열둘(이름 가림)': {n: {'매출 증가': f(z['매출']), '영업이익률 변화': f(z['이익률'], '%p'), '영업현금 가운데 설비에 쓴 몫': f(z['설비몫']), '설비투자 증가': f(z['설비'])} for n, z in zip(NAMES, top)}}


def gongjang(w, a, s):
    S, L = J('core/series/mem_spot.json').get('hist', {}), J('core/series/mem_lead.json').get('hist', {}); lag = lambda x, n: [((dt.date.fromisoformat(d) + dt.timedelta(n)).isoformat(), v) for d, v in x]  # noqa: E731
    o = {'서버용 메모리 칩(DDR5 16Gb) 현물 값, 달러': line(S.get('ddr5', []), a), '한국 반도체 수출(1년 전보다 %, 열흘마다)': line(lag(L.get('kr_semi', []), 20), a, True), '한국 메모리 수출(1년 전보다 %)': line(lag(L.get('kr_mem', []), 45), a, True), '대만 난야의 월매출(1년 전보다 %)': line(lag(L.get('nanya', []), 41), a, True)}
    if not s:
        v = J('core/fresh/series_latest.json').get('series', {}).get('twse:rev_watch_yoy', {}).get('value'); o['대만 공급망 열아홉 회사의 월매출(1년 전보다 %)'] = v
    return o


def jigap(w, a, s):
    d = J('core/data/fv_insider.json'); C = d.get('cols', []); R = [dict(zip(C, r)) for r in d.get('rows', [])]; lo = (dt.date.fromisoformat(a) - dt.timedelta(30)).isoformat(); R = [r for r in R if lo <= r['d'] <= a and (r['usd'] or 0) >= 10000]; buy = lambda r: (r['tx'] == 'Buy') != s; G, T = {}, {}  # noqa: E731
    for r in R:
        g = G.setdefault(r['ind'] or '기타', [0, 0, 0, 0]); g[0 if buy(r) else 1] += 1; g[2 if buy(r) else 3] += r['usd']
        if buy(r):
            T.setdefault((r['t'], r['ind']), []).append(r)
    n = [sum(buy(r) for r in R), sum(not buy(r) for r in R)]; big = [r for r in R if (r['mcap'] or 0) >= 1e10]
    return {'30일 동안 장에서 산 건수': n[0], '판 건수(10만 달러 넘는 것만)': n[1], '산 돈(백만 달러)': round(sum(r['usd'] for r in R if buy(r)) / 1e6), '판 돈(백만 달러)': round(sum(r['usd'] for r in R if not buy(r)) / 1e6), '시가총액 100억 달러 넘는 회사만: 산 건수, 판 건수': [sum(buy(r) for r in big), sum(not buy(r) for r in big)],
            '셋 넘게 함께 산 회사의 업종': sorted([{'업종': k[1], '산 사람': len({r['who'] for r in v}), '돈(백만 달러)': round(sum(r['usd'] for r in v) / 1e6, 2)} for k, v in T.items() if len({r['who'] for r in v}) >= 3], key=lambda x: -x['산 사람'])[:12],
            '업종별(산 건수, 판 건수)': {k: v[:2] for k, v in sorted(G.items(), key=lambda x: -(x[1][0] + x[1][1]))[:14]}}


def yetgil(w, a, s):
    q = {'id': 'h', 's': '^GSPC', 'kind': 'end_up', 'k': 0, 'unit': 'pct'}; F = [np.clip(w.feat(q, f), -4, 4) for f in ('mkt_gap', 'mkt_dd', 'fear', 'rate6m', 'curve')]; d2 = np.mean([(f - f[-1]) ** 2 for f in F], axis=0); d2[-130:] = np.nan; used, out = [], []; P = {n: w.px[t] for t, n in (('^GSPC', 'S&P 500'), ('^VIX', 'VIX')) if t in w.px}; x = P['S&P 500']
    for i in np.argsort(np.where(np.isnan(d2), 1e9, -d2 if s else d2)):       # 바꿔치기는 가장 안 닮은 날 다섯
        if len(out) == 5:
            break
        if any(abs(i - j) < 126 for j in used) or np.isnan(d2[i]):
            continue
        used.append(i); r = {k: f'{(x[i + n] / x[i] - 1) * 100:+.1f}%' for n, k in ((5, '1주 뒤'), (21, '1개월 뒤'), (63, '3개월 뒤'), (126, '6개월 뒤'))}
        r.update({f'{k} 안 가장 깊은 하락': f'{(np.min(x[i + 1:i + n + 1]) / x[i] - 1) * 100:+.1f}%' for n, k in ((21, '1개월'), (63, '3개월'), (126, '6개월'))}); r['3개월 안 가장 높은 VIX'] = round(float(np.nanmax(P['VIX'][i + 1:i + 64])), 1) if 'VIX' in P and not np.all(np.isnan(P['VIX'][i + 1:i + 64])) else None; out.append(r)
    return {'지금과 닮은 옛날 다섯(날짜는 가림)의 S&P 500': out}


def rows_of(x):
    """stock/data/fund의 한 회사 → [{끝난 날, 공시한 날, 매출, 영업이익, …}]."""
    f = ('end', 'filed', 'rev', 'op', 'ni', 'eps', 'gp', 'cfo', 'capex'); day = lambda n: f'{n // 10000}-{n // 100 % 100:02d}-{n % 100:02d}'  # noqa: E731
    return [{**dict(zip(f, r)), 'end': day(r[0]), 'filed': day(r[1])} for r in x['q']]


def build(seat, w, asof, swap=None):
    """swap: None이면 제 자료, 날짜면 그날의 자료, True면 뒤집은 자료."""
    if isinstance(swap, str):
        k = w.d <= np.datetime64(swap); w = E.odds.World(w.d[k], {t: v[k] for t, v in w.px.items()})
    p = globals()[seat](w, swap if isinstance(swap, str) else asof, bool(swap)); return {k: v for k, v in p.items() if v not in (None, {}, [])}


def asks(w, asof):
    out = []
    for q, h, due in E.asks(asof):
        i = f'{q["id"]}.{h}'
        if i not in ASK:
            continue
        lv, now = E.level(w, q), w.px[q['s']][-1]; by, _ = E.numeric(w, q, E.sessions(asof, due)); w.forget(); far = '' if q['kind'].startswith('end') and not q.get('k') or lv is None or lv == now else f' (지금 값에서 {lv - now:+.2f}%p)' if q['s'] in E.odds.DIFF else f' (지금 값에서 {(lv / now - 1) * 100:+.1f}%)'
        out.append({'id': i, 'title': E.text(q['title'], q, lv, now, due) + far, 'base': round(by['climo'], 3)})
    return sorted(out, key=lambda x: ASK.index(x['id']))


def paper(seat, data, qs):
    n, beat, _, say, how, _ = SEATS[seat]
    return f"""너는 투자 예보지의 기자 「{n}」이다. 담당은 '{beat}'이고, 믿음은 "{say}"이다. 웹을 열지 말고 아래 자료만으로 답한다.

## 절차 (이 순서대로만)
1. {how}
2. 물음마다 "과거" 칸의 비율에서 출발한다. 네 자료가 그 물음에 대해 말해 주는 만큼만 옮긴다. 말해 주는 것이 없으면 과거 비율을 그대로 적는다.
3. 자료가 센 신호(3년 중 90 위나 10 아래, 또는 여러 줄이 한쪽)면 6~20%p, 보통이면 2~6%p 옮긴다.
4. 자료에 없는 사실, 네가 기억하는 요즘 시장 이야기는 쓰지 않는다.

## 자료
{json.dumps(data, ensure_ascii=False, indent=1)}

## 물음
| 이름 | 물음 | 과거 |
|---|---|---|
""" + '\n'.join(f'| {q["id"]} | {q["title"]} | {q["base"]:.0%} |' for q in qs) + """

"닿는다"는 기한까지 하루라도 종가가 그 값에 닿는 것이고, "높다·낮다"는 기한 날의 종가다.

## 답
JSON 하나만 적는다. 다른 글은 적지 않는다. 확률은 0.01~0.99의 소수로 모든 물음에.
{"read": "자료가 한마디로 무엇을 말하는지 한 문장", "p": {"이름": 0.00}}
"""


def grade(folder):
    """시험 셋: 되풀이 4%p 아래, 바꿔치기에 되풀이의 2배 이상, 앞자리 누구와도 되풀이의 1.5배 넘게 다름(core/div의 entry_exam과 같은 선)."""
    qs = json.load(open(os.path.join(folder, 'asks.json'), encoding='utf-8')); ids = [q['id'] for q in qs]; base = np.array([q['base'] for q in qs]); A = {}

    def read(s, k, own=True):
        try:
            t = open(os.path.join(folder, f'{s}.{k}.json'), encoding='utf-8').read(); p = json.loads(t[t.index('{'):t.rindex('}') + 1])['p']; return np.array([float(p[i]) for i in ids + [q['id'] for q in OWN.get(s, []) if own]])
        except (OSError, ValueError, KeyError):
            return None
    for s in SEATS:
        A[s] = [read(s, k) for k in ('a', 'b', 'swap')]
    out, C = {}, {s: read(s, 'a', False) for s in SEATS}
    for s, (a, b, c) in A.items():
        if a is None:
            continue
        rep = float(np.mean(abs(a - b))) if b is not None else None; mv = float(np.mean(abs((a + b) / 2 - c))) if b is not None and c is not None else None
        z = C[s] - base; full = np.concatenate([base, [q['base'] for q in OWN.get(s, [])]]); sim = {t: round(float(np.corrcoef(z, x - base)[0, 1]), 2) for t, x in C.items() if t != s and x is not None and np.std(z) > 0 and np.std(x - base) > 0}
        top = max(sim, key=sim.get) if sim else None; far = min((float(np.mean(abs(C[s] - x))) for t, x in C.items() if t != s and x is not None), default=1.)
        out[s] = {'되풀이': rep, '바꿔치기': mv, '배': mv / max(rep, .005) if mv is not None else None, '과거에서': float(np.mean(abs(a - full))), '가장 가까운 거리': far, '가장 닮은 자리': top, '닮음': sim.get(top),
                  '통과': None if mv is None else bool(rep < .04 and mv >= 2 * max(rep, .005) and (top is None or far > 1.5 * max(rep, .005)))}
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['paper', 'grade']); ap.add_argument('--asof'); ap.add_argument('--out', default='.'); ap.add_argument('--dir', default='.'); a = ap.parse_args()
    if a.cmd == 'grade':
        r = grade(a.dir); print(json.dumps(r, ensure_ascii=False, indent=1)); return
    w = E.world(a.asof); asof = a.asof or str(w.d[-1]); qs = asks(w, asof); E.jsave(os.path.join(a.out, 'asks.json'), qs)
    for s, v in SEATS.items():
        # 날짜로 바꿔치기할 때는 1년 전 앞뒤 석 달 가운데 S&P 500이 200일선에서 가장 멀리 있던 날을 쓴다(눈으로 고르지 않으려고)
        x = w.px['^GSPC']; m = np.array([np.nan] * 200 + [abs(x[i] / np.mean(x[i - 199:i + 1]) - 1) for i in range(200, len(x))]); lo, hi = (np.datetime64(asof) - np.timedelta64(n, 'D') for n in (456, 274))
        far = str(w.d[int(np.nanargmax(np.where((w.d >= lo) & (w.d <= hi), m, np.nan)))]); sw = {'date': far, 'mirror': True, 'far': True}[v[5]]
        for k, z in (('', None), ('-swap', sw)):
            open(os.path.join(a.out, f'{s}{k}.md'), 'w', encoding='utf-8').write(paper(s, build(s, w, asof, z), qs + OWN.get(s, [])))
    print(asof, '바꿔치기한 날', far, len(qs), '물음', len(SEATS), '자리')


if __name__ == '__main__':
    main()
