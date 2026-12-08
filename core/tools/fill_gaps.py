#!/usr/bin/env python3
"""fill_gaps — 내 앱 빈 칸을 이미 있는 자료로 채우고, 못 채우는 칸은 까닭을 붙여 나눈다(O-hq-빈칸채우기 2·3, 2026-12-09 B 실행기).
표준 라이브러리, 토큰 0. 새로 받지 않는다 — 공동 풀(core/data)·서버 장부·시세 풀에 이미 있는 값만 쓴다.

  python3 core/tools/fill_gaps.py top100  --site <top100 사본> [--dry]   # 서버 작업 gaps-fill-top100 (top100-fund 다음, fpe·egt·tgt는 core/data/yf_est.json)
  python3 core/tools/fill_gaps.py guru13f --site <guru13f 사본> [--dry]  # 서버 작업 gaps-fill-13f (companies-pool 다음)
  python3 core/tools/fill_gaps.py series-urls [--dry]                    # 지표 원천 주소(규칙) → core/series/source_urls.json
  python3 core/tools/fill_gaps.py web [--dry]                            # 제미나이 결과(out/20261209-gem-gaps-*) → core/data/companies/web_facts.json

칸마다 결과는 셋 중 하나 — fill(값을 넣음, src·asof 함께) · na(원래 없는 값: 금융업 매출총이익, 무배당 배당률, 적자 PER,
상장이 짧아 없는 수익률, 신규 편입의 직전 비교 등 — 채우지 않음) · blocked(원천이 없거나 막힘 — 대안 한 줄). 그 밖은 open.
앱 사본에는 data/gaps_fill.json(채운 칸·na·blocked 목록)을 남기고, gaps.py가 같은 규칙(classify_*)으로 빈 칸을 셀 때 나눈다.
숫자는 제미나이 값을 쓰지 않는다(web은 출처 주소가 붙은 글 칸 — 한글 이름·한 줄 업종·소개·업종 분류만).
"""
import argparse, datetime as dt, glob, json, os, re, sys

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
NOW = dt.datetime.now(KST)
TODAY = NOW.date()
POOL_MAX_AGE = 30   # 공동 풀 기업 정보는 받은 날이 30일 안일 때만 채움
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))


def empty(v):
    return v is None or v == '' or v == [] or v == {}


def r2(x, n=2):
    return None if x is None else round(x, n)


def load_json(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return default


def pool_companies():
    """공동 풀 기업 정보 {티커: dict} — web_facts(출처 붙은 글 칸)도 함께(companies.py가 합침)."""
    try:
        import companies  # noqa: E402
        return companies._load()  # noqa: SLF001
    except Exception:  # noqa: BLE001
        return {}


def fresh(asof):
    try:
        return (TODAY - dt.date.fromisoformat(str(asof)[:10])).days <= POOL_MAX_AGE
    except ValueError:
        return False


# ───────────────────────── TOP100 ─────────────────────────
RET = ('r1d', 'r1w', 'r1m', 'r3m', 'ytd', 'r1y', 'r3y', 'r5y', 'h52')
EST = ('fpe', 'eg', 'tgt', 'rec')
POOLMAP = {'emp': 'employees', 'roe': 'roe', 'dy': 'div_yield', 'eps': 'eps', 'fpe': 'fpe', 'nm': 'pm',
           'sales': 'sales', 'sg': 'sales_yoy', 'egt': 'eps_yoy'}
FIN = re.compile(r'Bank|Insurance|Capital Markets|Credit Services|Asset Management|Mortgage|Healthcare Plans|Financial', re.I)


def is_fin(row):
    return row.get('sec') == 'Financial' or bool(FIN.search(row.get('ind') or ''))


def young(row, doc):
    """상장·분사 1년 안: top100-px가 풀 일봉으로 r1y를 매일 계산하는데 비어 있으면 일봉이 1년이 안 됨."""
    return row.get('r1y') is None and row['t'] not in (doc.get('px_miss') or [])


def classify_top100(row, doc, prof=None):
    """[(칸, kind, why)] — 빈 칸만. fill 판단은 fill_top100이 먼저 하고, 여기서는 못 채운 칸의 까닭."""
    out, t, prof = [], row['t'], prof or {}
    eps = row.get('eps')
    for k, v in row.items():
        if not empty(v):
            continue
        if k in RET:
            if t in (doc.get('px_miss') or []):
                out.append((k, 'open', '풀에 시세 없음(top100-px px_miss) — 풀에 종목 추가'))
            else:
                out.append((k, 'na', '일봉이 그 기간만큼 없음(상장·분사 뒤 짧음) — top100-px가 매일 다시 계산'))
        elif young(row, doc) and k != 'emp':
            out.append((k, 'na' if k == 'beta' else 'blocked',
                        '상장 1년 안 — 베타 계산할 일봉 부족' if k == 'beta' else
                        '상장 직후 — Finviz 실적·추정 칸 없음, series:sec 분기 부족(공시가 쌓이면 top100-fund가 채움)'))
        elif k in ('gm', 'eve') and is_fin(row):
            out.append((k, 'na', '금융·보험업 — 매출총이익·EV/EBITDA를 쓰지 않음'))
        elif k == 'dy':
            out.append((k, 'na', '무배당(Finviz·공동 풀 모두 배당 없음)'))
        elif k == 'pe' and eps is not None and eps <= 0:
            out.append((k, 'na', '적자(EPS≤0) — PER 없음'))
        elif k == 'roe':
            out.append((k, 'na', '적자' if (eps is not None and eps <= 0) else '자기자본 음수 추정(Finviz·풀 모두 ROE를 비움)'))
        elif k == 'emp':
            out.append((k, 'blocked', '직원 수 원천 없음(Finviz·풀 빈 값, 해외 상장사) — 제미나이가 원문 주소를 찾고 숫자는 원문 확인 뒤'))
        elif k in EST or k == 'egt':
            out.append((k, 'blocked', '추정·EPS 증가율·목표가 — Finviz 빈 값이고 야후 추정치 풀(core/data/yf_est.json)에도 없음'
                        + ('' if k in YF_MAP else '(rec·eg는 야후 파생 칸 없음 — fh_reco로 대체 검토)')))
        elif k == 'eve':
            out.append((k, 'blocked', 'EV/EBITDA — Finviz 빈 값, series:sec에 EBITDA 없음'))
        elif k == 'beta':
            out.append((k, 'blocked', '베타 — Finviz 빈 값, 풀 일봉 24달 미만'))
        else:
            out.append((k, 'open', 'Finviz 빈 값 — 원인 미확인'))
    return out


YF_MAX_AGE = 4   # yf_est(야후 추정치)는 받은 날이 4일 안일 때만 채움
YF_MAP = {'fpe': 'fpe', 'egt': 'egt', 'tgt': 'tgt'}  # TOP100 칸 → core/data/yf_est.json derived 칸(코드 계산)
_YF = None


def yf_est():
    """공동 풀 core/data/yf_est.json(서버 yf-est — eps_trend·eps_revisions·earnings_estimate·목표가) → ({티커: derived}, 받은 날). 낡으면 빈 것."""
    global _YF
    if _YF is None:
        d = load_json(os.path.join(HUB, 'core', 'data', 'yf_est.json'), {}) or {}
        at = str(d.get('at') or '')[:10]
        try:
            ok = (TODAY - dt.date.fromisoformat(at)).days <= YF_MAX_AGE
        except ValueError:
            ok = False
        _YF = ({t: (r.get('derived') or {}) for t, r in (d.get('data') or {}).items()} if ok else {}, at)
    return _YF


def pool_beta(t):
    """풀 일봉 월말 수익률(최대 60달, 24달 이상) vs S&P500 — Finviz 베타와 같은 틀. 서버에서만(풀 없으면 None)."""
    try:
        import prices  # noqa: E402
        since = (TODAY - dt.timedelta(days=5 * 366 + 40)).isoformat()
        r = prices.get_daily([t, '^GSPC'], since=since, allow_fetch=False)
    except Exception:  # noqa: BLE001
        return None, None

    def monthly(bars):
        m = {}
        for b in bars or []:
            c = b.get('adjclose') or b.get('close')
            if c not in (None, ''):
                m[b['date'][:7]] = float(c)
        ks = sorted(m)
        return {ks[i]: m[ks[i]] / m[ks[i - 1]] - 1 for i in range(1, len(ks)) if m[ks[i - 1]]}
    a, b = monthly(r.get(t)), monthly(r.get('^GSPC'))
    ks = sorted(set(a) & set(b))[-60:]
    if len(ks) < 24:
        return None, None
    xa, xb = [a[k] for k in ks], [b[k] for k in ks]
    ma, mb = sum(xa) / len(xa), sum(xb) / len(xb)
    var = sum((y - mb) ** 2 for y in xb)
    if not var:
        return None, None
    return r2(sum((x - ma) * (y - mb) for x, y in zip(xa, xb)) / var), ks[-1]


def sec_vals(t):
    """series:sec 매출·원가 분기 → sales(TTM 백만 달러)·sg·sq·gm. 서버 장부에서만."""
    try:
        import ledger  # noqa: E402
        s = ledger.get_series([f'sec:{t}.revenue', f'sec:{t}.cogs'])
    except Exception:  # noqa: BLE001
        return {}
    rv = {r['date']: float(r['value']) for r in s.get(f'sec:{t}.revenue', []) if r.get('value') not in (None, '')}
    cg = {r['date']: float(r['value']) for r in s.get(f'sec:{t}.cogs', []) if r.get('value') not in (None, '')}
    ds, o = sorted(rv), {}
    if len(ds) >= 4:
        ttm = sum(rv[d] for d in ds[-4:])
        o['sales'] = r2(ttm / 1e6, 1)
        if all(d in cg for d in ds[-4:]) and ttm > 0:
            o['gm'] = r2((ttm - sum(cg[d] for d in ds[-4:])) / ttm * 100)
        if len(ds) >= 8:
            p = sum(rv[d] for d in ds[-8:-4])
            if p > 0:
                o['sg'] = r2((ttm / p - 1) * 100)
        if len(ds) >= 5 and rv.get(ds[-5]):
            o['sq'] = r2((rv[ds[-1]] / rv[ds[-5]] - 1) * 100)
        o['_asof'] = ds[-1]
    return o


def fill_top100(site, dry=False):
    path = os.path.join(site, 'data', 'top100.json')
    doc = json.load(open(path, encoding='utf-8'))
    prof = pool_companies()
    filled, na, blocked, opened = [], [], [], []
    for row in doc.get('rows', []):
        t = row['t']
        p = prof.get(t.upper().replace('.', '-')) or {}
        blanks = [k for k, v in row.items() if empty(v)]
        if not blanks:
            continue
        sec = None
        for k in blanks:
            val, src, asof = None, None, None
            if k in POOLMAP and not empty(p.get(POOLMAP[k])) and fresh(p.get('asof')) and not young(row, doc):
                val, src, asof = p[POOLMAP[k]], 'pool:companies', p.get('asof')
                if k == 'dy' and not val:
                    val = None   # 0은 무배당 — 채우지 않음(na)
            if val is None and k == 'pe' and (row.get('eps') or 0) > 0 and row.get('px'):
                val, src, asof = r2(row['px'] / row['eps']), 'calc:px/eps', doc.get('px_asof') or doc.get('snap', '')[:10]
            if val is None and k == 'ps' and row.get('mc') and (row.get('sales') or 0) > 0:
                val, src, asof = r2(row['mc'] / row['sales']), 'calc:mc/sales', doc.get('fund') or doc.get('snap', '')[:10]
            if val is None and k in ('sales', 'sg', 'sq') or (val is None and k == 'gm' and not is_fin(row)):
                if sec is None:
                    sec = sec_vals(t)
                if sec.get(k) is not None:
                    val, src, asof = sec[k], 'series:sec', sec.get('_asof')
            if val is None and k in YF_MAP and not young(row, doc):  # 수치 자동화 5(12/9): 추정·목표가 = 야후 추정치 풀(그림자 원천, 빈 칸만)
                yd, yat = yf_est()
                v = (yd.get(t) or yd.get(t.replace('.', '-')) or {}).get(YF_MAP[k])
                if v is not None:
                    val, src, asof = v, 'pool:yf_est(' + YF_MAP[k] + ')', yat
            if val is None and k == 'beta' and not young(row, doc):
                b, last = pool_beta(t)
                if b is not None:
                    val, src, asof = b, 'pool:us_daily(월 수익률 vs ^GSPC)', last
            if val is not None:
                row[k] = val
                filled.append({'t': t, 'field': k, 'value': val, 'src': src, 'asof': asof})
        for k, kind, why in classify_top100(row, doc, p):
            {'na': na, 'blocked': blocked, 'open': opened}[kind].append({'t': t, 'field': k, 'why': why})
    # 지난번에 채운 칸은 값이 그대로면 기록을 남김(다음 실행에 채울 게 없어도 src·asof가 사라지지 않게)
    rows = {r['t']: r for r in doc.get('rows', [])}
    seen = {(f['t'], f['field']) for f in filled}
    for f in (load_json(os.path.join(site, 'data', 'gaps_fill.json'), {}) or {}).get('filled', []):
        if (f['t'], f['field']) not in seen and (rows.get(f['t']) or {}).get(f['field']) == f.get('value'):
            filled.append(f)
    side = {'_설명': '허브 core/tools/fill_gaps.py top100 — 빈 칸을 공동 풀·계산·series:sec·시세 풀로 채운 칸(src·asof)과, '
                     '원래 없는 값(na)·원천 없음(blocked)·원인 미확인(open). 값을 지어내지 않음.',
            'filled': filled, 'na': na, 'blocked': blocked, 'open': opened,
            'count': {'filled': len(filled), 'na': len(na), 'blocked': len(blocked), 'open': len(opened)}}
    print(f'TOP100 빈 칸: 채움 {len(filled)} · na {len(na)} · blocked {len(blocked)} · open {len(opened)}')
    for f in filled:
        print('  채움', f['t'], f['field'], f['value'], f['src'], f['asof'])
    for f in opened:
        print('  open', f['t'], f['field'], f['why'])
    if dry:
        print('--dry: 쓰지 않음'); return side
    if filled:
        json.dump(doc, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    write_side(os.path.join(site, 'data', 'gaps_fill.json'), side)
    return side


def write_side(p, side):
    """내용이 같으면 쓰지 않음(at만 바뀐 커밋 막기)."""
    old = load_json(p, {}) or {}
    if {k: v for k, v in old.items() if k != 'at'} == side:
        print('그대로:', p); return
    side = {'at': NOW.strftime('%Y-%m-%dT%H:%M+09:00'), **side}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(side, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('씀:', p)


# ───────────────────────── 구루 13F ─────────────────────────
PRICE_COLS = (8, 9, 10)   # trades·buy10·sell10 줄: 매매 뒤 수익률 칸(가격이 없으면 빔)
NEW = '신규 편입 — 직전 분기 비교 없음'


def walk2(o, path='', row=None, idxs=(), keys=()):
    """gaps.walk와 같은 경로 문자열 + 맥락(가장 가까운 목록 줄·목록 번호들·dict 키들)."""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk2(v, f'{path}.{k}' if path else k, row, idxs, keys + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o[:200]):
            yield from walk2(v, f'{path}[]', o, idxs + (i,), keys)
    elif empty(o):
        yield path, row, idxs, keys


def rule_13f(sec, keys, row, idxs, x, has_price, lead):
    """(kind, why) — 13F 빈 칸 하나의 까닭."""
    i = idxs[-1] if idxs else None
    k0 = keys[0] if keys else ''

    def price():
        t = row[0] if isinstance(row, list) and row else ''
        if has_price and has_price(t):
            return 'open', f'매매 뒤 수익률 — {t} 시세 풀에 있음(map_prices가 풀에서 읽으면 채워짐)'
        return 'blocked', '매매 뒤 수익률 — 가격 없음(합병·상폐·티커 바뀜 추정)'
    if sec == 'holdings' and k0 == 'rows' and i == 7 and row[6] == 'NEW':
        return 'na', NEW
    if sec == 'trades' and k0 in ('buys', 'sells'):
        if i == 4 and row[2] == 'NEW':
            return 'na', NEW
        if i in PRICE_COLS:
            return price()
    if sec == 'quarter':
        if k0 in ('buy10', 'sell10') and i in PRICE_COLS:
            return price()
        if k0 == 'top3' and i == 1:
            return 'na', '이름 칸은 설계상 비움(화면이 티커로 이름을 찾음)'
        if k0 in ('top10', 'top10_out') and i == 2:
            return 'na', '신규·순위 밖 — 비교할 순위 없음'
    if sec == 'perf':
        if k0 == 'quarterly' and keys[-1] in ('notrade', 'effect') and idxs and idxs[0] == 0:
            return 'na', '첫 분기 — 직전 보유가 없어 매매 효과 없음'
        if k0 == 'weekly' and len(idxs) == 2 and idxs[0] < lead.get(idxs[1], 0):
            return 'na', '그 열이 늦게 시작 — 시작 전 구간'
    if sec == 'info' and k0 == 'firms' and 'sel' in keys and re.search(r'(12|20)$', str(keys[-1])):
        return 'na', '13F 이력이 그 분기 수보다 짧음'
    return 'open', f'{sec} {".".join(map(str, keys))} 칸'


def classify_13f(doc, has_price=None):
    """[(gaps.py 경로, kind, why)] — 빈 칸마다(gaps.py와 같은 경로·같은 200줄 한도). has_price(티커)→bool이면 가격 칸을 더 정확히 나눔(서버 풀)."""
    out = []
    if not isinstance(doc, list):
        return out
    for x in doc[:200]:
        if not isinstance(x, dict):
            continue
        sec, lead = x.get('sec'), {}
        w = (x.get('weekly') or [])[:200] if sec == 'perf' else []
        for c in range(max((len(r) for r in w), default=0)):
            n = 0
            while n < len(w) and c < len(w[n]) and empty(w[n][c]):
                n += 1
            lead[c] = n
        for pth, row, idxs, keys in walk2(x):
            kind, why = rule_13f(sec, keys, row, idxs, x, has_price, lead)
            out.append(('[].' + pth, kind, why))
    return out


def fill_13f(site, dry=False):
    prof = pool_companies()

    def sector_of(t):
        p = prof.get(str(t).upper().replace('.', '-')) or {}
        if p.get('etf'):
            return 'ETF', p.get('asof')
        return p.get('sector') or None, p.get('asof')
    filled, files_changed = [], []
    for fp in sorted(glob.glob(os.path.join(site, 'data', 'firms', '*.json'))):
        doc = load_json(fp)
        if not isinstance(doc, list):
            continue
        quarters = {q['p']: q for x in doc if x.get('sec') == 'quarters' for q in x.get('rows', [])}
        changed = False
        for x in doc:
            if x.get('sec') != 'holdings':
                continue
            for r in x.get('rows', []):
                if r[2] != '미분류':
                    continue
                s, asof = sector_of(r[0])
                if not s or s == '미분류':
                    continue
                r[2] = s
                q = quarters.get(x['p'])
                if q and isinstance(q.get('sectors'), dict) and isinstance(r[4], (int, float)):
                    sc = q['sectors']   # 옮긴 종목 비중만큼 '미분류' → 새 업종(합산 방식과 무관하게 맞음)
                    sc['미분류'] = round(sc.get('미분류', 0) - r[4], 4)
                    if sc['미분류'] <= 0.00005:
                        sc.pop('미분류')
                    sc[s] = round(sc.get(s, 0) + r[4], 4)
                filled.append({'file': 'firms/' + os.path.basename(fp), 'p': x['p'], 't': r[0], 'field': 'sector',
                               'value': s, 'src': 'pool:companies', 'asof': asof})
                changed = True
        info = next((x for x in doc if x.get('sec') == 'info'), None)
        if changed and info and isinstance(info.get('top_sector'), list) and info['top_sector'][0] == '미분류' and quarters:
            sc = quarters[max(quarters)].get('sectors') or {}
            if sc:
                k = max(sc, key=sc.get)
                info['top_sector'] = [k, sc[k]]
        if changed:
            files_changed.append((fp, doc))
    sp = os.path.join(site, 'data', 'stats.json')
    stats = load_json(sp)
    st_changed = False
    if isinstance(stats, list):
        for x in stats:
            if x.get('sec') != 'quarter':
                continue
            for key, v in x.items():
                if not isinstance(v, list):
                    continue
                for r in v:
                    if isinstance(r, list) and len(r) > 2 and isinstance(r[0], str) and r[2] == '미분류':
                        s, asof = sector_of(r[0])
                        if s and s != '미분류':
                            r[2] = s
                            st_changed = True
                            filled.append({'file': 'stats.json', 'p': x.get('p'), 't': r[0], 'field': key + '.sector',
                                           'value': s, 'src': 'pool:companies', 'asof': asof})
    seen = {(f['file'], f.get('p'), f['t'], f['field']) for f in filled}
    for f in (load_json(os.path.join(site, 'data', 'gaps_fill.json'), {}) or {}).get('filled', []):
        if (f['file'], f.get('p'), f['t'], f['field']) not in seen:
            filled.append(f)   # 지난번 채운 기록(분기 재구축 전까지 값이 그대로)
    filled = filled[-1000:]
    has_price = price_checker()
    kinds = {}
    for fp in sorted(glob.glob(os.path.join(site, 'data', 'firms', '*.json'))) + [sp]:
        d = next((doc for f, doc in files_changed if f == fp), None) or (stats if fp == sp else load_json(fp))
        for pth, kind, why in classify_13f(d, has_price):
            kinds.setdefault(kind, {}).setdefault(why, 0)
            kinds[kind][why] += 1
    na, blocked, opened = (sum((kinds.get(k) or {}).values()) for k in ('na', 'blocked', 'open'))
    side = {'_설명': '허브 core/tools/fill_gaps.py guru13f — 업종 미분류를 공동 풀 업종으로 채운 칸(src·asof, 분기 업종 비중도 그만큼 옮김)과 '
                     '빈 칸 까닭(na 원래 없음·blocked 원천 없음·open 원인 미확인) 개수. 값을 지어내지 않음.',
            'filled': filled, 'why': kinds,
            'count': {'filled': len(filled), 'na': na, 'blocked': blocked, 'open': opened}}
    print(f'13F: 채움 {len(filled)} · na {na} · blocked {blocked} · open {opened}')
    for k, v in kinds.items():
        for why, n in sorted(v.items(), key=lambda z: -z[1])[:6]:
            print(f'  {k} {n} — {why}')
    if dry:
        print('--dry: 쓰지 않음'); return side
    for fp, doc in files_changed:
        write_records(fp, doc)
    if st_changed:
        write_records(sp, stats)
    write_side(os.path.join(site, 'data', 'gaps_fill.json'), side)
    return side


def write_records(path, recs):
    """guru13f build_data.py와 같은 모양(한 줄에 한 덩어리)."""
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in recs) + '\n]\n')


def price_checker():
    """서버 시세 풀에 그 티커 일봉 파일이 있나 — 풀이 없으면 None(가격 칸은 blocked로만 셈)."""
    try:
        import prices  # noqa: E402
        d = prices.pool_dir()
    except Exception:  # noqa: BLE001
        return None
    bars = os.path.join(d, 'bars') if d and os.path.isdir(os.path.join(d, 'bars')) else d
    if not bars or not os.path.isdir(bars):
        return None
    have = {os.path.basename(p)[:-4].upper() for p in glob.glob(os.path.join(bars, '*.csv'))}
    return lambda t: str(t).upper() in have or str(t).upper().replace('-', '.') in have


# ───────────────────────── 지표 원천 주소(규칙) ─────────────────────────
FEED_URL = {
    'twse': 'https://openapi.twse.com.tw/v1/opendata/t187ap05_L',
    'dramexchange': 'https://www.dramexchange.com/',
    'customs': 'https://apis.data.go.kr/1220000/Itemtrade/getItemtradeList',
    'ecos': 'https://ecos.bok.or.kr/api/StatisticSearch',
}


def series_urls(dry=False):
    reg = load_json(os.path.join(HUB, 'core', 'series', 'registry.json'), {}).get('series', [])
    sym = {s['sym']: s.get('cik') for s in load_json(os.path.join(HUB, 'core', 'data', 'symbols.json'), {}).get('symbols', [])}
    out, miss = {}, []
    for s in reg:
        sid, src = s['id'], s.get('src')
        kind, _, rest = sid.partition(':')
        url, code = None, None
        if src == 'fred':
            url = f'https://fred.stlouisfed.org/series/{rest}'
        elif src == 'sec':
            t = rest.split('.')[0]
            cik = sym.get(t)
            url = (f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json' if cik
                   else f'https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={t}&type=10-Q')
        elif src in FEED_URL:
            url = FEED_URL[src]
            m = re.search(r'\((\d{3}Y\d{3})', s.get('note', '')) if src == 'ecos' else re.search(r'rev_(\d{4})', sid) if src == 'twse' else \
                re.search(r'hs(\d+)', sid) if src == 'customs' else None
            code = m.group(1) if m else None
        if url:
            out[sid] = {'url': url, **({'code': code} if code else {}), 'src': src}
        else:
            miss.append(sid)
    doc = {'_설명': '지표 등록부(core/series/registry.json) 계열마다 원천 주소 — 규칙으로 만듦(fill_gaps.py series-urls). '
                    'sec는 SEC companyfacts(CIK는 core/data/symbols.json), 키가 필요한 원천(ecos·customs)은 키 없는 기본 주소와 통계·품목 code만.',
           'n': len(out), 'missing': miss, 'urls': out}
    print(f'원천 주소 {len(out)}개 · 규칙 없음 {len(miss)}')
    if not dry:
        write_side(os.path.join(HUB, 'core', 'series', 'source_urls.json'), doc)
    return doc


# ───────────────────────── 제미나이 결과(글 칸만) ─────────────────────────
TEXT_KEYS = ('name_ko', 'what_ko', 'desc_ko', 'sector')
SECTORS = {'기술', '헬스케어', '금융', '경기소비재', '필수소비재', '산업재', '에너지', '유틸리티', '부동산', '통신', '소재', 'ETF'}
NUMLIKE = re.compile(r'\d[\d,.]*\s*(?:%|달러|원|억|조|만\s*명|명|배)')


def web(dry=False):
    """out/20261209-gem-gaps-*.gemini.json 의 result.items → web_facts.json. 출처 주소(http) 없는 줄·숫자 든 글은 버림."""
    facts, dropped, cands = {}, [], {}
    outp = os.path.join(HUB, 'core', 'agents', 'tasks', 'out')
    for f in sorted(glob.glob(os.path.join(outp, '20261209-gem-gaps-*.gemini.json'))):
        d = load_json(f, {}) or {}
        res = d.get('result')
        if isinstance(res, str):
            try:
                res = json.loads(re.sub(r'^```(?:json)?|```$', '', res.strip(), flags=re.M))
            except ValueError:
                dropped.append({'file': os.path.basename(f), 'why': 'result가 JSON 아님'}); continue
        for it in (res or {}).get('items', []) if isinstance(res, dict) else []:
            t = str(it.get('t') or '').upper().replace('.', '-')
            srcs = [s for s in it.get('sources') or [] if isinstance(s, dict) and str(s.get('url', '')).startswith('http')]
            if not t or not srcs:
                dropped.append({'t': t, 'why': '출처 주소 없음'}); continue
            row = {}
            for k in TEXT_KEYS:
                v = str(it.get(k) or '').strip()
                if not v or '[추정]' in v or (k != 'sector' and NUMLIKE.search(v)):
                    continue
                if k == 'sector' and v not in SECTORS:
                    continue
                row[k] = v
            for k in ('employees',):   # 숫자는 넣지 않고 후보로만(원문 확인 전)
                if it.get(k) not in (None, ''):
                    cands[t] = {k: it.get(k), 'asof': it.get('asof'), 'sources': srcs, 'verified': False}
            if row:
                facts[t] = {**row, 'sources': srcs[:3], 'by': 'gemini', 'got': (d.get('finished') or '')[:10]}
    old = load_json(os.path.join(HUB, 'core', 'data', 'companies', 'web_facts.json'), {}) or {}
    merged = {**(old.get('facts') or {}), **facts}
    doc = {'_설명': '웹에만 있는 기업 글 칸(한글 이름·한 줄 업종·소개·업종) — 제미나이 일감 20261209-gem-gaps-*, 출처 주소가 붙은 줄만. '
                    '공동 풀 빈 칸만 채움(companies.py _load가 합침). 숫자 칸은 candidates(verified false)에만 — 화면에 쓰지 않음.',
           'n': len(merged), 'facts': merged, 'candidates': {**(old.get('candidates') or {}), **cands}, 'dropped': dropped[-50:]}
    print(f'웹 사실 {len(facts)}곳 새로 · 모두 {len(merged)} · 버림 {len(dropped)} · 숫자 후보 {len(cands)}')
    if not dry and (facts or cands):
        write_side(os.path.join(HUB, 'core', 'data', 'companies', 'web_facts.json'), doc)
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=['top100', 'guru13f', 'series-urls', 'web'])
    ap.add_argument('--site', default='.')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.what == 'top100':
        fill_top100(a.site, a.dry)
    elif a.what == 'guru13f':
        fill_13f(a.site, a.dry)
    elif a.what == 'series-urls':
        series_urls(a.dry)
    else:
        web(a.dry)


if __name__ == '__main__':
    main()
