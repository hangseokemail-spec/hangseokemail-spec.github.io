#!/usr/bin/env python3
"""보유 종목 상대 강도 (JUDGE.md 17절 '보유 종목 상대 강도', 석스님 12/18 05:20
"시장지수가 오를 때 그 상승폭을 충분히 못따라가는 애는 협의체 구성에서 판단이 필요하고 떨어질 땐 시장보다 너무 크게 빠지면 그것도 협의 필요")
— 서버 코드, 토큰 0. 대세 협의체(stance.py check → dossier)가 장부를 붙여 부른다. 손으로도:

  python3 core/wealth/relstrength.py run --ledger <seoks-ledger> [--hub <허브>] [--day YYYY-MM-DD] [--dry]
  python3 core/wealth/relstrength.py selftest

잣대(17절 그대로 — 문턱은 아래 상수):
  기대 움직임 = 1년 베타 × 지수 움직임(개별주는 나스닥100 ^NDX(없으면 QQQ), ETF는 자기 기준 — 기술·반도체 ETF ^NDX, 그 밖 SPY).
  포착률 = 종목 수익 ÷ 기대 움직임.
  오를 때: 반등 구간(직전 저점 종가부터 3거래일 이상·지수 +4% 이상) 포착률 < 0.5 → 안건.
           지수 ±2.5% 큰 날 하루: 포착률 < 0.3 또는 종목이 내림 → 안건.
  내릴 때: 하락 구간(직전 고점 종가부터 3거래일 이상·지수 −4% 이하) 종목 하락 ÷ 기대 하락 > 1.5 이고 초과 하락 ≥ 5%p → 안건.
           하루: 실적 발표 없는 날 지수의 2배 넘게 빠지고 −6% 이하 → 안건('임시' — 그날 협의체).
  석스님이 짚은 종목은 문턱과 상관없이 안건(장부 wealth/relstrength/force.json {날짜: [{t, why, note}]}).
대상: 장부 보유(wealth/db/holdings.json) + 추천 포트(core/wealth/ports/picks.json). 국내 상장·채권·금 ETF는 건너뜀(까닭 적음).
→ 장부 wealth/relstrength/<날짜>.json (종목 이름·계산 결과는 비공개 장부에만 — 공개 허브엔 걸린 수만).
agenda(): 걸린 종목마다 협의체 재료(그날 회사 뉴스·업종 ETF·성장/가치·논리 카드·걸린 트리거·대체 후보·공격 계좌 기회비용)
→ 장부 wealth/stance/<날짜>/relstrength.json. 시세는 공동 풀만(allow_fetch=False).
"""
import argparse, datetime as dt, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

BIG = 2.5           # 지수 큰 날 %
SEG_MIN_DAYS = 3    # 구간 최소 거래일
SEG_MIN_MOVE = 4.0  # 구간 지수 최소 움직임 %
LOOK = 40           # 직전 저점·고점을 찾는 거래일 창
UP_CAP = 0.5        # 반등 구간 포착률 문턱
DAY_UP_CAP = 0.3    # 큰 날 하루 포착률 문턱
DOWN_RATIO = 1.5    # 하락 구간 배수
DOWN_EXCESS = 5.0   # 하락 구간 초과 하락 %p
DAY_DOWN_X = 2.0    # 하루 사고: 지수의 몇 배
DAY_DOWN_MIN = -6.0  # 하루 사고: 종목 하락 %
BETA_FLOOR = 0.3    # 기대 움직임이 0에 가까워 배수가 튀지 않게(베타가 이보다 낮으면 이 값으로, 반등 쪽 안건에서는 뺌)
NDX_ETF = {'QQQ', 'QQQM', 'TQQQ', 'SMH', 'SOXX', 'SOXL', 'XLK', 'VGT', 'IGV', 'CIBR', 'HACK', 'BUG', 'ARKK', 'FTEC'}
SKIP_ETF = {'SHY', 'SGOV', 'BIL', 'VGSH', 'IEF', 'TLT', 'GLD', 'IAU', 'BND', 'AGG', 'TIP', 'SCHO', 'USFR'}
KNOWN_ETF = NDX_ETF | SKIP_ETF | {'SPY', 'VOO', 'IVV', 'VTI', 'SCHD', 'VIG', 'USMV', 'SPLV', 'XLV', 'XLP', 'XLU', 'XLF', 'XLE',
                                  'XLI', 'XLY', 'XLC', 'XLB', 'XLRE', 'RSP', 'DIA', 'IWM', 'VUG', 'VTV', 'IWF', 'IWD', 'MTUM', 'QUAL'}
AXIS_ETF = {'ai': 'XLK', 'semi': 'SMH', 'cyber': 'CIBR'}
SECTOR_ETF = {'META': 'XLC', 'GOOGL': 'XLC', 'GOOG': 'XLC', 'NFLX': 'XLC', 'DIS': 'XLC', 'AMZN': 'XLY', 'TSLA': 'XLY',
              'LLY': 'XLV', 'UNH': 'XLV', 'JNJ': 'XLV', 'JPM': 'XLF', 'V': 'XLF', 'MA': 'XLF', 'BRK-B': 'XLF',
              'XOM': 'XLE', 'CVX': 'XLE', 'CEG': 'XLU', 'VST': 'XLU', 'GEV': 'XLI', 'ETN': 'XLI', 'APH': 'XLK'}
# 필수소비·헬스케어는 표에 없으면 기술 ETF로 잡혀 업종 탓인지 회사 탓인지 거꾸로 읽혔다(12/22 B 결과 0607)
SECTOR_ETF.update(dict.fromkeys(('WMT COST PG KO PEP PM MO MDLZ CL KMB KVUE KDP MNST KR TGT DG DLTR SYY GIS KHC HSY STZ ADM EL CHD CLX '
                                 'MKC K CAG CPB HRL TSN SJM TAP BG LW CCEP').split(), 'XLP'))
SECTOR_ETF.update(dict.fromkeys(('ABBV MRK PFE BMY AMGN GILD VRTX REGN BIIB MRNA ALNY ZTS TMO DHR ABT ISRG SYK BSX MDT BDX EW DXCM IDXX GEHC RMD '
                                 'ELV CI CVS HUM CNC HCA MCK COR CAH IQV A WAT MTD ZBH STE PODD NVO AZN NVS').split(), 'XLV'))
GV = ('VUG', 'VTV')  # 성장·가치 요인


def is_domestic(t):
    return bool(re.search(r'\.(KS|KQ)$', t)) or bool(re.fullmatch(r'[0-9A-Z]{6}', t) and any(c.isdigit() for c in t))


def is_etf(t, etfs=()):
    return t in KNOWN_ETF or t in etfs


def bench_of(t, etfs=()):
    if t in SKIP_ETF:
        return None
    if is_etf(t, etfs):
        return '^NDX' if t in NDX_ETF else 'SPY'
    return '^NDX'


def closes(bars):
    out = {}
    for b in bars or []:
        c = b.get('adjclose') or b.get('close')
        if c:
            out[b['date']] = float(c)
    return out


def beta1y(a, m, n=252):
    ds = sorted(set(a) & set(m))
    if len(ds) < 61:
        return None
    ds = ds[-(n + 1):]
    ra = [a[ds[i]] / a[ds[i - 1]] - 1 for i in range(1, len(ds))]
    rm = [m[ds[i]] / m[ds[i - 1]] - 1 for i in range(1, len(ds))]
    k = len(rm)
    ma, mm = sum(ra) / k, sum(rm) / k
    var = sum((x - mm) ** 2 for x in rm) / (k - 1)
    if var <= 0:
        return None
    return round(sum((x - ma) * (y - mm) for x, y in zip(ra, rm)) / (k - 1) / var, 2)


def pct(a, b):
    return round((b / a - 1) * 100, 2) if a else None


def segments(m, day):
    """지수 {날짜: 값} → (반등 구간, 하락 구간) — 각 {start, end, days, idx} 또는 None. 직전 저점/고점은 day 앞 LOOK 거래일 안."""
    ds = [d for d in sorted(m) if d <= day]
    if len(ds) < 2 or ds[-1] != day:
        return None, None
    win = ds[-(LOOK + 1):-1]
    out = []
    for pick, ok in ((min, lambda r: r >= SEG_MIN_MOVE), (max, lambda r: r <= -SEG_MIN_MOVE)):
        if not win:
            out.append(None)
            continue
        s = pick(win, key=lambda d: m[d])
        n = len([d for d in ds if s < d <= day])
        r = pct(m[s], m[day])
        out.append({'start': s, 'end': day, 'days': n, 'idx': r} if n >= SEG_MIN_DAYS and r is not None and ok(r) else None)
    return out[0], out[1]


def judge_one(a, m, beta, day, idx_day, earn_day=False):
    """한 종목 판정 → {stock_day, expect_day, cap_day, rally{}, decline{}, hits[], temp}."""
    b = max(beta, BETA_FLOOR) if beta is not None else 1.0
    ds = sorted(a)
    r = {'beta': beta, 'beta_used': b, 'hits': [], 'temp': False}
    low = beta is not None and beta < BETA_FLOOR   # 원래 지수를 안 따라가는 종목 — 기대치가 0.3으로 부풀려져 늘 '못 따라감'이 됨(12/22). 하락 쪽·강제 종목은 그대로
    if low:
        r['low_beta'] = f'1년 베타 {beta} — 반등 쪽 안건에서 뺌'
    if day not in a:
        r['skip'] = f'{day} 종가 없음'
        return r
    prev = [d for d in ds if d < day]
    sd = pct(a[prev[-1]], a[day]) if prev else None
    r['stock_day'] = sd
    if sd is not None and idx_day is not None:
        exp = round(b * idx_day, 2)
        r['expect_day'] = exp
        r['cap_day'] = round(sd / exp, 2) if exp else None
        if not low and idx_day >= BIG and ((r['cap_day'] is not None and r['cap_day'] < DAY_UP_CAP) or sd < 0):
            r['hits'].append(f'큰 날 못 따라감: 지수 {idx_day:+.2f}% · 기대 {exp:+.2f}% · 종목 {sd:+.2f}%')
        if not earn_day and idx_day < 0 and sd <= DAY_DOWN_X * idx_day and sd <= DAY_DOWN_MIN:
            r['hits'].append(f'하루 사고: 지수 {idx_day:+.2f}% · 종목 {sd:+.2f}%(실적 없는 날)')
            r['temp'] = True
        elif not earn_day and idx_day >= 0 and sd <= DAY_DOWN_MIN:
            r['hits'].append(f'하루 사고: 지수 {idx_day:+.2f}%인데 종목 {sd:+.2f}%(실적 없는 날)')
            r['temp'] = True
    up, dn = segments(m, day)
    for key, seg in (('rally', up), ('decline', dn)):
        if not seg or seg['start'] not in a:
            continue
        s = pct(a[seg['start']], a[day])
        exp = round(b * seg['idx'], 2)
        x = dict(seg, stock=s, expect=exp, cap=round(s / exp, 2) if exp else None, gap=round(s - exp, 2))
        r[key] = x
        if key == 'rally' and not low and x['cap'] is not None and x['cap'] < UP_CAP:
            r['hits'].append(f"반등 구간 못 따라감: {seg['start']}→{day} {seg['days']}일 지수 {seg['idx']:+.2f}% · 기대 {exp:+.2f}% · 종목 {s:+.2f}% · 포착률 {x['cap']}")
        if key == 'decline' and x['cap'] is not None and x['cap'] > DOWN_RATIO and (exp - s) >= DOWN_EXCESS:
            r['hits'].append(f"하락 구간 너무 빠짐: {seg['start']}→{day} {seg['days']}일 지수 {seg['idx']:+.2f}% · 기대 {exp:+.2f}% · 종목 {s:+.2f}% · {x['cap']}배")
    return r


def earn_syms(hub, day):
    e = B.load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    cols = e.get('cols') or []
    d0 = dt.date.fromisoformat(day)
    near = {day, (d0 - dt.timedelta(days=1)).isoformat()}   # 전날 장 뒤 발표도 그날 움직임
    out = set()
    for row in e.get('rows') or []:
        x = dict(zip(cols, row))
        if x.get('date') == day or (x.get('date') in near and x.get('hour') == 'amc'):
            out.add(x.get('symbol'))
    return out


def targets(L, hub):
    """{티커: {'accounts': [...], 'port': [포트 이름...]}} — 보유 + 추천 포트."""
    out = {}
    for t, accs in B.held_tickers(B.holdings(L)).items():
        out.setdefault(t, {'accounts': [], 'port': []})['accounts'] = sorted(accs)
    p = B.load(os.path.join(hub, 'core', 'wealth', 'ports', 'picks.json'), {}) or {}
    for pk in ((p.get('j') or {}).get('picks') or []):
        for t in (pk.get('weights') or {}):
            out.setdefault(t, {'accounts': [], 'port': []})['port'].append(pk.get('title') or '')
    return out


def ledger_etfs(L):
    j = B.load(os.path.join(L, 'wealth', 'etf_look.json'), {}) or {}
    src = j.get('etfs') if isinstance(j, dict) and isinstance(j.get('etfs'), dict) else j
    return set(src) if isinstance(src, dict) else set()


def load_bars(hub, syms, day):
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    import prices as P  # noqa
    since = (dt.date.fromisoformat(day) - dt.timedelta(days=400)).isoformat()
    # 12/18 시각고침 3: 풀에 아예 없는 종목만 야후에서 바로(allow_fetch) — 서버 밖·풀 늦을 때 '대상 0'이 되지 않게. 묵은 것은 풀 값 그대로.
    r = P.get_daily(sorted(syms), since=since, app='wealth', allow_fetch=False)
    miss = list(r.meta.get('missing') or []) if hasattr(r, 'meta') else []
    if miss:
        try:
            r2 = P.get_daily(sorted(miss), since=since, app='wealth', allow_fetch=True)
            r.update({k: v for k, v in r2.items() if v})
        except Exception as e:  # noqa: BLE001
            print(f'상대 강도: 풀 밖 시세 못 받음 {type(e).__name__}', file=sys.stderr)
    return {k: list(v) for k, v in r.items()}


def compute(L, hub, day, bars=None, force=None):
    T = targets(L, hub)
    etfs = ledger_etfs(L)
    force = force if force is not None else ((B.load(os.path.join(L, 'wealth', 'relstrength', 'force.json'), {}) or {}).get(day) or [])
    for f in force:
        T.setdefault(f['t'], {'accounts': [], 'port': []})
    if bars is None:
        bars = load_bars(hub, set(T) | {'^NDX', 'QQQ', 'SPY'}, day)
    idx = {'^NDX': closes(bars.get('^NDX')) or closes(bars.get('QQQ')), 'SPY': closes(bars.get('SPY'))}
    idx_day = {}
    for k, m in idx.items():
        ds = [d for d in sorted(m) if d <= day]
        idx_day[k] = pct(m[ds[-2]], m[ds[-1]]) if len(ds) >= 2 and ds[-1] == day else None
    earn = earn_syms(hub, day)
    items, skipped = {}, {}
    fmap = {f['t']: f for f in force}
    for t, meta in sorted(T.items()):
        if is_domestic(t):
            skipped[t] = '국내 상장 — 기준 지수·시차 맞춤은 다음 판'
            continue
        bk = bench_of(t, etfs)
        if not bk:
            skipped[t] = '채권·금 ETF — 시장 따라가기 잣대 밖'
            continue
        a, m = closes(bars.get(t)), idx.get(bk) or {}
        if (not a or not m) and t not in fmap:
            skipped[t] = '풀에 시세 없음' if not a else f'기준({bk}) 시세 없음'
            continue
        if not a or not m:   # 강제 종목은 시세가 없어도 안건(12/18 시각고침 3)
            items[t] = {'beta': None, 'hits': [], 'temp': False, 'skip': '풀에 시세 없음' if not a else f'기준({bk}) 시세 없음',
                        'bench': bk, 'accounts': meta['accounts'], 'port': meta['port'], 'earn_day': t in earn,
                        'forced': {'why': fmap[t].get('why'), 'note': fmap[t].get('note')}, 'agenda': True}
            continue
        late = None
        if day not in a and t in fmap:   # 강제 종목은 시세가 하루 늦어도 마지막 날로 판정하고 늦음 표시
            ds_ = [d for d in sorted(a) if d < day]
            if ds_:
                late = ds_[-1]
        r = judge_one(a, m, beta1y(a, m), late or day, (idx_day.get(bk) if not late else
                                                       (lambda ds: pct(m[ds[-2]], m[ds[-1]]) if len(ds) >= 2 and ds[-1] == late else None)(
                                                           [d for d in sorted(m) if d <= late])), t in earn)
        if late:
            r['late'] = f'시세 하루 늦음 — {late} 종가로 판정'
        r.update(bench=bk, accounts=meta['accounts'], port=meta['port'], earn_day=t in earn)
        if t in fmap:
            r['forced'] = {'why': fmap[t].get('why'), 'note': fmap[t].get('note')}
        r['agenda'] = bool(r['hits']) or t in fmap
        items[t] = r
    hits = sorted(t for t, r in items.items() if r['agenda'])
    return {'day': day, 'made': B.stamp(), 'rule': 'JUDGE.md 17절 보유 종목 상대 강도 — core/wealth/relstrength.py',
            'index_day': idx_day, 'agenda': hits, 'temp': sorted(t for t in hits if items[t].get('temp')),
            'items': items, 'skipped': skipped}, bars


# ───────── 협의체 재료(비공개)
def _news(LG, t, day):
    if LG is None:
        return '없음'
    d0 = dt.date.fromisoformat(day)
    try:
        ev = LG.get_events(kinds=['alpaca_news'], syms=[t], since=(d0 - dt.timedelta(days=1)).isoformat(),
                           until=(d0 + dt.timedelta(days=1)).isoformat())
    except Exception as e:  # noqa: BLE001
        return f'없음({type(e).__name__})'
    out = []
    for e in ev[-6:]:
        out.append(e.get('title') or e.get('headline') or e.get('text') or e.get('line') or str(e)[:120])
    return out or '없음'


def _axis(hub, t):
    ax = B.load(os.path.join(hub, 'core', 'thesis', 'axes.json'), {}) or {}
    for k, v in ax.items():
        w = v.get('watch') if isinstance(v, dict) else v
        if isinstance(w, list) and t in w:
            return k, [x for x in w if x != t]
    return None, []


def _trig(L, t):
    j = B.load(os.path.join(L, 'wealth', 'triggers.json'), {}) or {}
    out = []
    for x in j.get('triggers') or []:
        s = json.dumps(x, ensure_ascii=False)
        if (x.get('target') == t or re.search(rf'\b{re.escape(t)}\b', s)) and x.get('state') not in ('끝', '해제', '취소', '발동끝'):
            out.append({'id': x.get('id'), 'state': x.get('state'), 'level': x.get('level'),
                        'cond': (x.get('cond') or {}).get('text') if isinstance(x.get('cond'), dict) else x.get('cond'),
                        'action': x.get('action'), 'stance_gate': x.get('stance_gate')})
    return out


def _why(L, t):
    w = B.load(os.path.join(L, 'wealth', 'why', f'{t}.json'), None)
    if not isinstance(w, dict):
        return '없음'
    return {'state': w.get('state'), 'reason': w.get('reason'), 'breaks': [b.get('text') for b in w.get('breaks') or [] if isinstance(b, dict)],
            'review': w.get('review')}


def _weight(L, bars, acc, t, day):
    """계좌 안 대략 비중(%) — 달러 종목만, 수량 × 그날 종가. 원화·현금은 빼므로 '대략'."""
    H = B.holdings(L).get(acc) or {}
    tot, mine = 0.0, 0.0
    for s, v in H.items():
        c = closes(bars.get(s)).get(day)
        if not c or is_domestic(s):
            continue
        val = v['qty'] * c
        tot += val
        if s == t:
            mine = val
    return round(mine / tot * 100, 1) if tot else None


def agenda(hub, L, day, res=None, bars=None, LG=None, write=True):
    if res is None:
        res, bars = compute(L, hub, day)
    if LG is None:
        try:
            sys.path.insert(0, os.path.join(hub, 'core', 'data'))
            import ledger as LG  # noqa
        except Exception:  # noqa: BLE001
            LG = None
    need = set()
    axes = {}
    for t in res['agenda']:
        ax, peers = _axis(hub, t)
        axes[t] = (ax, peers)
        need |= set(peers) | {SECTOR_ETF.get(t) or AXIS_ETF.get(ax or '', 'XLK')}
    need |= set(GV)
    extra = {}
    if res['agenda']:
        try:
            extra = load_bars(hub, need - set(bars or {}), day) if need - set(bars or {}) else {}
        except Exception:  # noqa: BLE001
            extra = {}
    allb = dict(bars or {}, **extra)

    def chg(s, start=None):
        c = closes(allb.get(s))
        ds = [d for d in sorted(c) if d <= day]
        if not ds or ds[-1] != day:
            return None
        if start:
            return pct(c[start], c[day]) if start in c else None
        return pct(c[ds[-2]], c[day]) if len(ds) >= 2 else None

    rows = []
    for t in res['agenda']:
        r = res['items'][t]
        seg = r.get('rally') or r.get('decline') or {}
        st = seg.get('start')
        ax, peers = axes[t]
        etf = SECTOR_ETF.get(t) or AXIS_ETF.get(ax or '', 'XLK')
        alts = []
        if peers:
            m = closes(allb.get(r['bench']))
            for p in peers:
                a = closes(allb.get(p))
                if not a or not m:
                    continue
                x = judge_one(a, m, beta1y(a, m), day, None)
                sg = x.get('rally') or x.get('decline')
                if sg and sg.get('cap') is not None:
                    alts.append({'t': p, 'cap': sg['cap'], 'stock': sg['stock'], 'beta': x['beta']})
            alts = sorted(alts, key=lambda z: -z['cap'] if (r.get('rally')) else z['cap'])[:3]
        opp = []
        for acc in r['accounts']:
            if acc != 'a1' or not r.get('rally'):
                continue
            w = _weight(L, allb, acc, t, day)
            lag = round(r['rally']['expect'] - r['rally']['stock'], 2)
            opp.append({'account': acc, 'weight_pct': w, 'lag_pp': lag,
                        'acct_cost_pp': round(w * lag / 100, 2) if w is not None else None,
                        'note': '반등 구간에서 기대만큼 못 번 값(계좌 전체 %p) — 완충 역할(하락 때 덜 빠짐)과 견준다'})
        rows.append({
            't': t, 'accounts': r['accounts'], 'port': r['port'], 'bench': r['bench'], 'beta': r['beta'], 'hits': r['hits'],
            'forced': r.get('forced'), 'temp': r.get('temp'), '시세': r.get('skip') or r.get('late') or '그날 종가', 'rally': r.get('rally'), 'decline': r.get('decline'),
            'day': {'stock': r.get('stock_day'), 'expect': r.get('expect_day'), 'cap': r.get('cap_day'), 'earn_day': r.get('earn_day')},
            '원인 재료': {'회사 뉴스': _news(LG, t, day),
                       '업종 ETF': {'etf': etf, '그날': chg(etf), '구간': chg(etf, st)},
                       '성장·가치': {'VUG 그날': chg('VUG'), 'VTV 그날': chg('VTV'), 'VUG 구간': chg('VUG', st), 'VTV 구간': chg('VTV', st)}},
            '논리 카드': _why(L, t),
            '걸린 트리거': _trig(L, t),
            '대체 후보(같은 축, 강한 순)': alts or '없음',
            '공격 계좌 기회비용': opp or '없음',
            '결론 틀': '유지 · 비중 조정 · 교체(무엇으로) 가운데 하나 + 까닭 — 원인 셋(회사·업종·시장 요인) 나눔, 산 이유 그대로인지',
        })
    doc = {'day': day, 'made': B.stamp(), 'n': len(rows), 'temp': res['temp'], 'index_day': res['index_day'], 'rows': rows}
    if write:
        B.write(os.path.join(L, 'wealth', 'stance', day, 'relstrength.json'), doc)
    return doc


def run(L, hub, day, dry=False):
    res, bars = compute(L, hub, day)
    if not dry:
        B.write(os.path.join(L, 'wealth', 'relstrength', f'{day}.json'), res)
    print(f"상대 강도 {day}: 대상 {len(res['items'])} · 건너뜀 {len(res['skipped'])} · 안건 {len(res['agenda'])}(임시 {len(res['temp'])})")
    return res, bars


def selftest():
    days = [(dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(300)]
    import math
    m, a, w = {}, {}, {}
    for i, d in enumerate(days):
        base = 100 * (1 + 0.01 * math.sin(i / 3))
        m[d] = base * (0.93 if 290 <= i < 296 else 1.0) * (1.0 if i < 296 else 0.93 * (1 + 0.03 * (i - 295)))
        a[d] = 100 * (m[d] / 100) ** 1.0 if i < 296 else a[days[i - 1]] * 1.001   # 반등에서 거의 안 오름
        w[d] = m[d]
    day = days[-1]
    r = judge_one(a, m, beta1y(a, m), day, pct(m[days[-2]], m[day]))
    assert r.get('rally'), r
    assert any('반등 구간' in h for h in r['hits']), r['hits']
    r2 = judge_one(w, m, beta1y(w, m), day, pct(m[days[-2]], m[day]))
    assert not any('반등 구간' in h for h in r2['hits']), r2['hits']
    # 하루 사고
    a3 = dict(w)
    a3[day] = w[days[-2]] * 0.92
    r3 = judge_one(a3, m, 1.0, day, -1.0)
    assert r3['temp'] and any('하루 사고' in h for h in r3['hits'])
    assert is_domestic('005930.KS') and is_domestic('0271B0') and not is_domestic('META')
    assert bench_of('SMH') == '^NDX' and bench_of('SCHD') == 'SPY' and bench_of('TLT') is None and bench_of('META') == '^NDX'
    # 베타 0.3 아래: 반등 쪽만 빼고 하락 쪽은 그대로(12/22)
    r4 = judge_one(a, m, 0.1, day, 3.0)
    assert r4['rally'] and not r4['hits'] and r4['low_beta'], r4
    assert any('반등 구간' in h for h in judge_one(a, m, 0.3, day, 3.0)['hits'])
    assert judge_one(a3, m, 0.1, day, -1.0)['temp'], '하루 사고는 베타와 상관없이'
    assert [SECTOR_ETF[t] for t in ('WMT', 'KO', 'ABBV', 'LLY', 'META')] == ['XLP', 'XLP', 'XLV', 'XLV', 'XLC']
    print('selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd')
    ap.add_argument('--ledger')
    ap.add_argument('--hub', default=os.path.abspath(os.path.join(HERE, '..', '..')))
    ap.add_argument('--day')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd != 'run' or not a.ledger:
        print(__doc__)
        sys.exit(2)
    day = a.day
    if not day:
        sys.path.insert(0, os.path.join(a.hub, 'core', 'data'))
        import prices as P  # noqa
        day = P.last_us_session(B.now(), grace_min=10).isoformat()
    res, bars = run(a.ledger, a.hub, day, a.dry)
    if not a.dry:
        d = agenda(a.hub, a.ledger, day, res, bars)
        print(f"협의체 재료: 안건 {d['n']}건 → wealth/stance/{day}/relstrength.json")


if __name__ == '__main__':
    main()
