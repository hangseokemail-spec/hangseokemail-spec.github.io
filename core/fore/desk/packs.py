"""기자마다 다른 자료를 묶는다. 같은 것을 주면 같은 답이 나오므로, 기자는 자기 묶음만 본다.

출처: 허브 아침 브리프의 사실 문장(core/brief/editions, 해석은 빼고 사실과 출처만), 지표(core/fresh/series_latest.json),
시장이 매긴 확률(core/data/odds.json), 실적 달력, 시세(World), 손으로 조사한 메모(desk/notes/<기준일>.json, 있으면).
"""
import datetime as dt, glob, json, os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))

BEATS = {      # 묶음: (브리프의 이야기 줄기, 지표, 시세, 확률판의 갈래)
    'money': (['rates-liquidity', 'win-macro', 'win-eujp'], ['DFF', 'DGS2', 'DGS10', 'T10Y2Y', 'BAMLH0A0HYM2', 'BAMLC0A0CM', 'WALCL', 'RRPONTSYD', 'WTREGEN', 'NFCI', 'M2SL', 'TOTBKCR', 'DTWEXBGS'], ['HYG', 'IEF', 'TLT', 'KRW=X'], ['연준']),
    'history': ([], [], ['^GSPC', '^VIX', '^TNX'], []),
    'profit': (['ai-monetization', 'memory-cycle', 'security-platform'], ['ppi_semi'], ['SMH', 'IGV', 'SPY', 'RSP'], []),
    'world': (['win-energy', 'export-control', 'win-geo', 'win-china', 'win-policy', 'win-eujp'], [], ['BZ=F', 'XLE', 'ITA', 'GLD', 'KRW=X'], ['지정학', '유가']),
    'consensus': (['sector-rotation', 'ai-monetization'], ['VIXCLS'], ['SPY', 'SMH', 'IWM', 'XLP'], ['연준', '경기']),
    'crowd': (['sector-rotation', None], ['VIXCLS', 'VXVCLS'], ['^GSPC', '^VIX', 'SPY', 'RSP', 'IWM', 'SMH', 'IGV', 'XLE', 'XLP', 'XLU', 'XLF', 'GLD'], []),
    'build': (['ai-capex', 'power-grid', 'memory-cycle'], ['BAMLH0A0HYM2', 'ramp_ai', 'ppi_semi'], ['SMH', 'XLU', 'URA'], []),
    'work': (['rates-liquidity', 'win-macro'], ['UNRATE', 'ICSA', 'RSAFS', 'CPIAUCSL', 'PCEPILFE', 'GACDFSA066MSFRBPHI', 'DFF'], ['XLY', 'XLP', 'IWM'], ['물가', '고용', '경기', '연준']),
}
NAMES = {'DFF': '실효 연방기금금리 %', 'DGS2': '2년 국채 %', 'DGS10': '10년 국채 %', 'T10Y2Y': '10년-2년 %p', 'BAMLH0A0HYM2': '하이일드 스프레드 %p', 'BAMLC0A0CM': '투자등급 스프레드 %p', 'WALCL': '연준 자산 백만 달러',
         'RRPONTSYD': '역레포 십억 달러', 'WTREGEN': '재무부 계좌 백만 달러', 'NFCI': '금융여건지수(높을수록 빡빡함)', 'M2SL': 'M2 십억 달러', 'TOTBKCR': '은행 신용 십억 달러', 'DTWEXBGS': '달러지수', 'ppi_semi': '반도체 생산자물가 지수',
         'VIXCLS': 'VIX', 'VXVCLS': '석 달 VIX', 'ramp_ai': 'AI에 돈 쓰는 기업 비율 %(램프)', 'UNRATE': '실업률 %', 'ICSA': '신규 실업수당 청구 건', 'RSAFS': '소매판매 백만 달러', 'CPIAUCSL': '소비자물가지수', 'PCEPILFE': '근원 PCE 지수', 'GACDFSA066MSFRBPHI': '필라델피아 연은 제조업지수'}


def load(p, d=None):
    try:
        return json.load(open(os.path.join(HUB, p), encoding='utf-8'))
    except (OSError, ValueError):
        return d


def facts(threads, asof, days=9, limit=9):
    """그 줄기의 브리프 사실 문장. 브리프의 해석(meaning·wrong_if)은 넣지 않는다."""
    out, seen = [], set(); lo = (dt.date.fromisoformat(asof) - dt.timedelta(days)).isoformat(); hi = (dt.date.fromisoformat(asof) + dt.timedelta(2)).isoformat()
    for p in sorted(glob.glob(os.path.join(HUB, 'core', 'brief', 'editions', '2*.json')), reverse=True):
        day = os.path.basename(p)[:10]
        if not lo <= day <= hi:
            continue
        d = load(p, {}); num = {k: v.get('d') or '' for k, v in d.get('nums', {}).items()}
        for h in d.get('front', {}).get('hot', []):
            t = h.get('thr'); t = t if isinstance(t, list) else [t]
            if not set(t or [None]) & set(threads) or h['title'] in seen or len(out) >= limit:
                continue
            seen.add(h['title']); body = [re.sub(r'\{\{(n\d+)\}\}', lambda m: num.get(m[1], ''), x) for x in h.get('fact', [])]
            out.append({'d': day, 'title': h['title'], 'fact': body, 'src': [{'name': s['name'], 'url': s['url']} for s in h.get('src', [])[:3] if s.get('url')]})
    return out


def moves(w, names):
    out = []
    for t in names:
        x = w.px.get(t)
        if x is None or np.isnan(x[-1]):
            continue
        rate = t in ('^TNX', '^IRX'); r = {'이름': t, '값': round(float(x[-1]), 2)}
        for n, k in ((5, '1주'), (21, '1개월'), (63, '3개월'), (252, '1년')):
            if len(x) > n and not np.isnan(x[-1 - n]):
                r[k] = f'{x[-1] - x[-1 - n]:+.2f}%p' if rate else f'{(x[-1] / x[-1 - n] - 1) * 100:+.1f}%'
        r['1년 최고에서'] = f'{x[-1] - np.nanmax(x[-252:]):+.2f}%p' if rate else f'{(x[-1] / np.nanmax(x[-252:]) - 1) * 100:+.1f}%'
        out.append(r)
    return out


def history(w):
    """지금과 가장 닮은 옛날(서로 석 달 넘게 떨어진 것)과 그 뒤. 200일선과의 거리, 고점에서 빠진 폭, 변동성, 반년 금리 변화로 닮음을 잰다."""
    q = {'id': 'h', 's': '^GSPC', 'kind': 'end_up', 'k': 0, 'unit': 'pct'}; F = [np.clip(w.feat(q, f), -4, 4) for f in ('mkt_gap', 'mkt_dd', 'fear', 'rate6m', 'curve')]
    d2 = np.mean([(f - f[-1]) ** 2 for f in F], axis=0); d2[-130:] = np.nan; x = w.px['^GSPC']; out, used = [], []
    for i in np.argsort(np.where(np.isnan(d2), 1e9, d2)):
        if len(out) == 10:
            break
        if any(abs(i - j) < 63 for j in used):
            continue
        used.append(i); f = lambda n: f'{(x[i + n] / x[i] - 1) * 100:+.1f}%' if i + n < len(x) else None  # noqa: E731,B023
        out.append({'날': str(w.d[i]), '1주 뒤': f(5), '1개월 뒤': f(21), '3개월 뒤': f(63), '6개월 뒤': f(126), '1년 뒤': f(252), '6개월 안 가장 깊은 하락': f'{(np.min(x[i + 1:i + 127]) / x[i] - 1) * 100:+.1f}%'})
    yr = np.array([str(a)[:4] for a in w.d]); years = [{'해': y, '오름': f'{(x[yr == y][-1] / x[yr == str(int(y) - 1)][-1] - 1) * 100:+.1f}%'} for y in sorted(set(yr)) if str(int(y) - 1) in yr and y != yr[-1]]
    return {'지금과 닮은 날': out, '해마다 S&P 500(배당 제외)': years[-41:]}


def pack(beat, w, asof):
    thr, ser, px, kinds = BEATS[beat]; S = (load('core/fresh/series_latest.json', {}) or {}).get('series', {}); o = {'시세': moves(w, px)}
    if ser:
        o['지표'] = [{'이름': NAMES.get(s, s), '값': S['fred:' + s]['value'], '날': S['fred:' + s]['date']} for s in ser if 'fred:' + s in S]
    if thr:
        o['최근 소식'] = facts(thr, asof)
    if kinds:
        q = [x for x in (load('core/data/odds.json', {}) or {}).get('questions', []) if any(k in x.get('kind', '') for k in kinds)]
        o['시장이 매긴 확률'] = [{'물음': x['q'], '지금': x['now'], '1주 전': x.get('1w')} for x in q[:10]]
    if beat == 'history':
        o.update(history(w))
    if beat == 'consensus':
        o['요즘 브리프가 정리한 모두의 생각과 반론'] = [{'날': e['asof'], '요약': e['front']['summary'], '반론': (e['front'].get('contra') or {}).get('text')} for e in
                                       (load(os.path.relpath(p, HUB)) for p in sorted(glob.glob(os.path.join(HUB, 'core', 'brief', 'editions', '2*.json')))[-3:])]
    if beat == 'profit':
        c = load('core/data/earnings_cal_ahead.json', {}) or {}; o['다가오는 실적'] = [r[:5] for r in c.get('rows', [])][:30]
    note = load(os.path.relpath(os.path.join(HERE, 'notes', asof + '.json'), HUB), {}) or {}
    if note.get(beat):
        o['조사 메모'] = note[beat]
    return o
