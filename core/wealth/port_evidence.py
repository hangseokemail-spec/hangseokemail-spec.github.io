#!/usr/bin/env python3
"""추천 포트 근거 9칸 채우기 — 코드(AI 0). 석스님 12/11 21:39 "브리프 포트 추천 근거 채워.."

추천 포트 넷(공격·방어·노후·올라운드, JUDGE.md 14절)의 `picks[].evidence`가 비어 브리프 Port 탭·자산관리사 추천 탭에
'근거 9칸은 판단 담당이 채우는 중'만 떴다(ports_reset.py가 종목·비중·논지만 넣고 근거 칸은 비워 둠).
이 코드는 이미 있는 공동 풀만 읽어(새로 모으지 않음 — core/data/CATALOG.md) 칸마다 {level, text(25~45자), asof}를 만든다.
판단 담당이 이미 쓴 칸은 건드리지 않는다(빈 칸만 채움, --force면 코드 칸 전부 다시).

읽는 것: core/data/yf_est.json(다음 해 EPS·30일 추정치 변화·선행 PER, 매일) · core/data/companies/us_profile.json(매출 증가율)
         · stock/data/px/<티커>.json(종가 — 추세·자금 쏠림 대용·현재 낙폭) · 판단 파일 안 backtest·benchmarks·rule·break.
쓰는 것: 비공개 장부 판단 파일 하나(seoks-ledger wealth/judgments/all/<최신>.json)의 picks[].evidence — 공개 저장소에는 쓰지 않는다.

    python3 core/wealth/port_evidence.py fill --ledger <seoks-ledger 경로> [--file <판단 json>] [--force] [--dry]
    python3 core/wealth/port_evidence.py selftest
"""
import datetime as dt
import glob
import json
import os
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
CASH = {'SGOV', 'SHY', 'BIL', 'SHV', 'TLT', 'IEF', 'GLD', 'IAU'}
AI_SEMI = {'NVDA', 'MU', 'AVGO', 'TSM', 'ANET', 'APH', 'AMD', 'MRVL', 'SMH', 'SOXX'}
KEYS = ['flow', 'growth', 'est', 'val', 'trend', 'money', 'fit', 'counter', 'break']
TARGET = {'공격': {'mdd': -45}, '방어': {'vs': 'QQQ'}, '노후': {'mdd': -10, 'cagr': (8, 10)}, '올라운드': {}}


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _tail(t, last):
    if not os.environ.get('PX_TAIL'):
        return {}
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import wbase
    return wbase.px_tail(t, last)


def px(t):
    """종가 [(날짜, 값)] — stock/data/px(d0 + dd 누적 일수, c 종가)."""
    f = jl(os.path.join(HUB, 'stock', 'data', 'px', f'{t}.json'))
    if not f or not f.get('c'):
        return []
    d = dt.date(f['d0'] // 10000, f['d0'] // 100 % 100, f['d0'] % 100)
    out = [(d, f['c'][0])]
    for step, c in zip(f.get('dd') or [], f['c'][1:]):
        d = d + dt.timedelta(days=step)
        out.append((d, c))
    d0, c0 = out[-1]
    return out + [(dt.date.fromisoformat(k), c0 * m) for k, m in _tail(t, d0.isoformat()).items()]


def tech(t, spy):
    a = px(t)
    if len(a) < 210:
        return None
    c = [x[1] for x in a]
    last = c[-1]
    ma50, ma200 = sum(c[-50:]) / 50, sum(c[-200:]) / 200
    r63 = last / c[-64] - 1
    s63 = spy[-1][1] / spy[-64][1] - 1 if len(spy) > 64 else 0
    hi = max(c[-252:])
    return {'asof': str(a[-1][0]), 'a50': last > ma50, 'a200': last > ma200, 'rel63': (r63 - s63) * 100, 'dd': (last / hi - 1) * 100, 'series': a[-260:]}


def load_pool():
    y = (jl(os.path.join(HUB, 'core', 'data', 'yf_est.json'), {}) or {})
    u = jl(os.path.join(HUB, 'core', 'data', 'companies', 'us_profile.json'), {}) or {}
    U = {r[0]: dict(zip(u.get('cols') or [], r)) for r in u.get('rows') or []}
    import break_rules as BR
    return (*BR.over_now(HUB, y.get('data') or {}, str(y.get('at') or '')[:10]), U)


def wavg(rows, key, w):
    xs = [(r[key], w[r['t']]) for r in rows if r.get(key) is not None]
    s = sum(b for _, b in xs)
    return (sum(a * b for a, b in xs) / s, s) if s else (None, 0)


def lv(x, good, bad, hi=True):
    if x is None:
        return 'n'
    if hi:
        return 'g' if x >= good else 'r' if x < bad else 'y'
    return 'g' if x <= good else 'r' if x > bad else 'y'


def port_series(weights, techs):
    """비중 고정(오늘 비중)으로 1년 모의 값 — 지금 낙폭(1년 고점 대비)만 본다. 현금 ETF는 1로."""
    days = None
    for t, w in weights.items():
        s = techs.get(t)
        if s:
            d = {x[0]: x[1] for x in s['series']}
            days = set(d) if days is None else days & set(d)
    if not days:
        return None
    days = sorted(days)[-252:]
    val = []
    for d in days:
        v = 0
        for t, w in weights.items():
            s = techs.get(t)
            if s:
                m = {x[0]: x[1] for x in s['series']}
                v += w / 100 * m[d] / m[days[0]]
            else:
                v += w / 100
        val.append(v)
    return (val[-1] / max(val) - 1) * 100


def cells(p, bench, Y, yat, U, techs):
    W = {k: float(v) for k, v in (p.get('weights') or {}).items()}
    eq = {k: v for k, v in W.items() if k.upper() not in CASH}
    eqs = sum(eq.values()) or 1
    w = {k: v / eqs for k, v in eq.items()}
    rows = []
    for t in eq:
        d = (Y.get(t) or {}).get('derived') or {}
        pr = U.get(t) or U.get(t.replace('-', '.')) or {}
        tc = techs.get(t) or {}
        rows.append({'t': t, 'egt': d.get('egt'), 'fpe': d.get('fpe') or pr.get('fpe'), 'tr30': d.get('trend30_pct'), 'rev30': d.get('rev30'),
                     'sales': pr.get('sales_yoy'), 'a50': tc.get('a50'), 'a200': tc.get('a200'), 'rel': tc.get('rel63')})
    tasof = max((v['asof'] for v in techs.values() if v), default='')
    title = p.get('title') or p.get('direction') or ''
    cash = 100 - eqs
    eqtxt = f'주식 {eqs:.0f}% 몫 ' if cash >= 20 else ''
    E = {}
    # 시대 흐름 — 병목 몫(AI 인프라) 비중으로 말한다
    ai = sum(v for k, v in W.items() if k.upper() in AI_SEMI)
    E['flow'] = {'level': 'g' if ai >= 30 or title in ('노후', '방어') else 'y',
                 'text': (f'AI 인프라 병목 비중 {ai:.0f}% — 연산·메모리·네트워크 수요의 수혜를 직접 받음' if ai >= 30
                          else f'AI 인프라 {ai:.0f}%·현금성 {cash:.0f}% — 흐름보다 방어 쪽에 무게' if title in ('노후', '방어')
                          else f'AI 인프라 {ai:.0f}% — 흐름에 일부만 투자하고 나머지는 분산'), 'asof': yat}
    g, _ = wavg(rows, 'egt', w)
    s, _ = wavg(rows, 'sales', w)
    E['growth'] = {'level': lv(g, 20, 8), 'text': f'{eqtxt}다음 해 EPS 증가 {g:.0f}%(가중)' + (f'·매출 {s:.0f}%' if s is not None else '') + ' — 흑자 기업만' if g is not None else '추정치 자료 없음', 'asof': yat}
    tr, _ = wavg(rows, 'tr30', w)
    up = sum(w[r['t']] for r in rows if (r.get('rev30') or 0) > 0) * 100
    E['est'] = {'level': 'g' if tr is not None and tr > 0.3 and up >= 70 else 'r' if tr is not None and tr < 0 else 'y',
                'text': f'30일 EPS 추정 {tr:+.1f}%(가중) · 상향 우세 종목 비중 {up:.0f}%' if tr is not None else '추정치 변화 자료 없음', 'asof': yat}
    fp = [(r['fpe'], w[r['t']]) for r in rows if r.get('fpe')]
    hpe = (sum(b for _, b in fp) / sum(b / a for a, b in fp)) if fp else None   # 비중 조화평균(이익 수익률 평균)
    peg = hpe / g if hpe and g and g > 0 else None
    E['val'] = {'level': lv(peg, 1.2, 2.0, hi=False) if peg is not None else 'n',
                'text': f'선행 PER {hpe:.1f}배(가중 조화평균)' + (f' · PEG {peg:.2f}' if peg is not None else '') if hpe else '밸류 자료 없음', 'asof': yat}
    known = [r for r in rows if r.get('a200') is not None]
    if known:
        a200 = sum(w[r['t']] for r in known if r['a200']) / sum(w[r['t']] for r in known) * 100
        a50 = sum(w[r['t']] for r in known if r['a50']) / sum(w[r['t']] for r in known) * 100
        E['trend'] = {'level': 'g' if a200 >= 60 and a50 >= 50 else 'r' if a200 < 40 else 'y',
                      'text': f'{eqtxt}200일선 위 {a200:.0f}% · 50일선 위 {a50:.0f}%(비중 기준)', 'asof': tasof}
    else:
        E['trend'] = {'level': 'n', 'text': '가격 자료 없음', 'asof': ''}
    rel, _ = wavg(rows, 'rel', w)
    E['money'] = {'level': lv(rel, 3, -3), 'text': f'3개월 S&P500 대비 {rel:+.1f}%p — 돈이 몰리는지 보는 대용 지표' if rel is not None else '가격 자료 없음', 'asof': tasof}
    bt = p.get('backtest') or {}
    b5, b3, beta = bt.get('5y') or {}, bt.get('3y') or {}, bt.get('beta')
    q = (bench or {}).get('QQQ') or {}
    # 'fit' 칸 = 목적 달성(12/12 석스님 "보유 포트와 궁합 이거 빼라니까 … 이 포트는 내 포트와 전혀 상관없이 목적에 맞게 짰는데") —
    # 석스님 보유와 견주지 않고, 그 포트를 짠 목적의 기준(JUDGE.md 14절 넷)을 과거 성적으로 지키나만 본다. 칸 이름(키)은 옛 판과 맞추려 그대로.
    if title == '공격':
        m = b5.get('mdd')
        E['fit'] = {'level': 'g' if m is not None and m > -45 else 'r', 'text': f'목적 기준(5년 낙폭 -45% 안) — 5년 최대 낙폭 {m}% · 베타 {beta}', 'asof': '2026-12-10'}
    elif title == '방어':
        ok = (b3.get('cagr') or 0) >= ((q.get('3y') or {}).get('cagr') or 0) and (b5.get('mdd') or -99) > ((q.get('5y') or {}).get('mdd') or 0)
        E['fit'] = {'level': 'g' if ok else 'y', 'text': f'목적 기준(QQQ보다 덜 빠지고 덜 뒤처짐) — 3년 연 {b3.get("cagr")}%(QQQ {(q.get("3y") or {}).get("cagr")}%) · 5년 낙폭 {b5.get("mdd")}%(QQQ {(q.get("5y") or {}).get("mdd")}%)', 'asof': '2026-12-10'}
    elif title == '노후':
        m, c3 = b5.get('mdd'), b3.get('cagr')
        okm = m is not None and m > -10
        E['fit'] = {'level': 'r' if not okm else 'g' if c3 is not None and c3 >= 8 else 'y', 'text': f'목적 기준(연 8~10%·낙폭 -10% 안) — 3년 연 {c3}% · 5년 최대 낙폭 {m}%', 'asof': '2026-12-10'}
    else:
        E['fit'] = {'level': 'y' if beta is None else 'g' if 0.7 <= beta <= 1.1 else 'y', 'text': f'목적 기준(시장만큼 벌고 덜 빠짐, 베타 0.7~1.1) — 베타 {beta} · 5년 낙폭 {b5.get("mdd")}%', 'asof': '2026-12-10'}
    # 반론 — 가장 큰 쏠림
    top = max(eq.items(), key=lambda kv: kv[1]) if eq else ('', 0)   # 현금성 ETF는 빼고
    if ai >= 40:
        E['counter'] = {'level': 'r', 'text': f'AI 반도체 {ai:.0f}% 쏠림 — 설비투자 둔화 땐 함께 빠짐', 'asof': yat}
    elif cash >= 40:
        E['counter'] = {'level': 'y', 'text': f'현금성 {cash:.0f}% — 금리 내리면 목표 연 8~10% 미달 위험', 'asof': yat}
    else:
        E['counter'] = {'level': 'y', 'text': f'가장 큰 비중 {top[0]} {top[1]:.0f}% — 이 종목이 흔들리면 포트도 흔들림', 'asof': yat}
    dd = port_series(W, techs)
    import re
    br = str(p.get('break') or '')
    m = re.search(r'-(\d+(?:\.\d+)?)%에 닿으면', br)   # 판단 글에 적힌 '다시 짜는 낙폭 선'이 먼저, 없으면 잣대 한도
    lim = -float(m.group(1)) if m else (TARGET.get(title) or {}).get('mdd')
    if dd is not None:   # 깨지는 조건 글은 카드 아래 '깨지는 조건' 줄에 따로 있으니 여기는 거리 숫자만
        near = lim is not None and dd <= lim * 0.6
        E['break'] = {'level': 'r' if near else 'y' if dd < -10 else 'g',
                      'text': f'1년 고점 대비 {dd:.1f}%' + (f' — 다시 짜는 선 {lim:g}%까지 {dd - lim:.0f}%p' if lim is not None else (' — 다시 짜는 신호는 ' + ('실적 가이던스 하향' if '가이던스' in br else '깨지는 조건 글'))), 'asof': tasof}
    else:
        E['break'] = {'level': 'y', 'text': br[:44] or '깨지는 조건 빠짐', 'asof': ''}
    for k in KEYS:
        E[k]['by'] = 'code:port_evidence'
        lvl = E[k].get('level')
        w = WHY.get(k, {}).get(lvl)
        if k == 'flow' and title in ('노후', '방어') and lvl == 'g':
            w = '이 포트의 목적은 방어라서 흐름 비중을 일부러 낮췄다 — 크게 빠지지 않는 쪽을 먼저 골랐다는 뜻이다.'
        if w:
            E[k]['why'] = w   # 12/12 석스님 "근거는 2줄 정도면 좋겠음" — 숫자 한 줄 + 그래서 무슨 뜻 한 줄
    return E


# 근거 둘째 줄 — 칸·판정마다 '그래서 무슨 뜻'(코드 문장, 숫자 없음)
WHY = {
    'flow': {'g': '지금 돈과 실적이 몰리는 흐름에 올라탄 구성이라, 주도 흐름이 이어지면 가장 먼저 수혜를 본다.',
             'y': '흐름에 일부만 투자해 주도 흐름이 꺾여도 덜 흔들리지만, 오를 때는 덜 오른다.'},
    'growth': {'g': '담은 기업들의 이익이 빠르게 늘고 있어 주가를 뒷받침할 기반이 탄탄하다.',
               'y': '이익 증가가 평범해 주가가 오르려면 금리·흐름 같은 다른 동력이 필요하다.',
               'r': '이익 증가가 느려 이 포트의 수익은 성장보다 배당·안정성에 기대야 한다.'},
    'est': {'g': '애널리스트들이 이익 전망을 올리는 중이라 실적 발표 때 실망할 가능성이 낮은 편이다.',
            'y': '이익 전망이 크게 움직이지 않아 다음 실적 발표가 방향을 정한다.',
            'r': '이익 전망이 하향되는 중이라 실적 시즌에 주가가 하락 압력을 받을 수 있다.'},
    'val': {'g': '성장 속도에 비해 주가가 싸다 — 이익이 예상대로 늘면 주가가 따라올 여지가 크다.',
            'y': '주가가 성장에 맞는 수준이라 싸게 산다고 보기는 어렵다.',
            'r': '성장에 비해 주가가 비싸 이익이 조금만 어긋나도 주가가 크게 흔들릴 수 있다.'},
    'trend': {'g': '담은 종목 대부분이 평균선 위에서 오르는 중이라 지금 흐름이 이 포트에 유리하다.',
              'y': '오르는 종목과 내리는 종목이 섞여 방향이 아직 정해지지 않았다.',
              'r': '담은 종목 대부분이 평균선 아래라 아직 하락 흐름이다 — 반등을 확인하기 전엔 서두르지 않는다.'},
    'money': {'g': '최근 석 달 시장보다 강해 돈이 이쪽으로 들어오고 있다는 뜻이다.',
              'y': '시장과 비슷하게 움직여 돈이 특별히 몰리지도 빠지지도 않는다.',
              'r': '최근 석 달 시장보다 약해 돈이 다른 곳으로 옮겨 간 상태다.'},
    'fit': {'g': '이 포트를 짠 목적의 기준을 과거 성적에서 지켰다 — 목적대로 짜였다는 뜻이다.',
            'y': '목적 기준을 겨우 맞추거나 일부만 지킨다 — 운용 기록으로 계속 확인한다.',
            'r': '과거 성적이 목적 기준을 벗어나 다시 짜야 할 후보다.'},
    'counter': {'g': '뚜렷한 쏠림이 없어 한 곳의 충격이 포트 전체로 번지기 어렵다.',
                'y': '한쪽 쏠림이 있어 그 부분이 흔들리면 수익이 꺾일 수 있다.',
                'r': '그 비중이 흔들리면 포트 전체가 함께 빠진다 — 가장 먼저 지켜볼 위험이다.'},
    'break': {'g': '다시 짜야 할 선까지 여유가 있어 지금은 그대로 들고 간다.',
              'y': '고점에서 꽤 내려왔다 — 다시 짜는 선에 가까워지는지 매일 본다.',
              'r': '다시 짜는 선에 가까워 곧 구성을 바꿀 수 있다.'},
}


def fill(path, force=False, dry=False):
    j = jl(path)
    if not j:
        print('판단 파일 못 읽음', path)
        return 1
    Y, yat, U = load_pool()
    spy = px('SPY')
    allt = {t for p in (j.get('picks') or []) for t in (p.get('weights') or {})}
    techs = {}
    for t in allt:
        tc = tech(t, spy)
        if tc:
            techs[t] = tc
    n = 0
    for p in j.get('picks') or []:
        ev = p.get('evidence') if isinstance(p.get('evidence'), dict) else {}
        new = cells(p, j.get('benchmarks'), Y, yat, U, techs)
        for k in KEYS:
            cur = ev.get(k)
            empty = not cur or not str((cur or {}).get('text', '')).strip()
            if empty or (force and (cur or {}).get('by') == 'code:port_evidence'):
                ev[k] = new[k]
                n += 1
        p['evidence'] = ev
        print(f'— {p.get("title")}')
        for k in KEYS:
            print(f'   {k:8} {ev[k].get("level")}  {ev[k].get("text")}  ({len(ev[k].get("text", ""))}자)')
    try:   # 12/16 석스님 01:44 — 종목마다 숫자 '빼는 조건'(break_rule)도 빈 곳만 함께 채움
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import break_rules as BR  # noqa: E402
        nb = BR.fill_doc(j)
        n += nb
        print(f'break_rule 채움 {nb}')
    except Exception as e:  # noqa: BLE001
        print('break_rule 채우기 실패', e)
    if not dry:
        j.setdefault('evidence_by', 'core/wealth/port_evidence.py(코드 — 빈 칸만, 12/11 석스님 "포트 추천 근거 채워")')
        json.dump(j, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'채운 칸 {n}' + (' (시험 — 안 씀)' if dry else f' → {path}'))
    return 0


def latest(ledger):
    fs = sorted(glob.glob(os.path.join(ledger, 'wealth', 'judgments', 'all', '2*.json')))
    return fs[-1] if fs else None


def selftest():
    p = {'title': '공격', 'weights': {'NVDA': 50, 'SGOV': 50}, 'backtest': {'5y': {'mdd': -30}, 'beta': 1.2}, 'break': '이익이 꺾이면 줄인다.'}
    E = cells(p, {}, {'NVDA': {'derived': {'egt': 40, 'fpe': 20, 'trend30_pct': 1, 'rev30': 5}}}, '2026-12-11', {}, {})
    assert set(E) == set(KEYS) and E['growth']['level'] == 'g' and E['val']['level'] == 'g', E
    assert px('SPY'), 'SPY 가격 파일'
    print('port_evidence selftest 통과')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'selftest':
        selftest()
        sys.exit(0)
    led = a[a.index('--ledger') + 1] if '--ledger' in a else '.'
    f = a[a.index('--file') + 1] if '--file' in a else latest(led)
    sys.exit(fill(f, force='--force' in a, dry='--dry' in a))
