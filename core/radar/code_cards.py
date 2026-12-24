#!/usr/bin/env python3
"""실적 레이더 코드 카드(51~100위·실 핵심 중 어닝콜 카드가 아직 없는 회사) — SEC 숫자만, AI 0.

협의체 B1(COUNCIL-2026-12-08.md): 51~100위는 코드 카드(SEC 숫자·가이던스 대비·주가 반응). 석스님 12/9 20:37 "실적 레이더부터 최신으로".
'대기(준비 중)'로 숫자가 비어 있던 회사와 화면에 아예 없던 명부 회사를, 어닝콜 카드(비공개 장부)가 생기기 전까지 공시 숫자 카드로 채운다.

  받기(서버 radar-code-cards · 하루 1번): python3 core/radar/code_cards.py --fetch [--only NFLX,GS] [--missing-from radar/index.html]
      → core/radar/code_cards.json (SEC companyfacts 분기 숫자 + 최근 실적 8-K(Item 2.02) 날짜 — 공개 숫자만)
  공개 화면에 바로 붙이기: python3 core/radar/code_cards.py --patch-public radar/index.html
      → 화면 속 자료(R)에서 카드 없는 회사만 코드 카드로 바꾸고 app.html로 다시 그림(어닝콜 카드·인용은 건드리지 않음)
  v2_build.py(정식·--from-radar)도 apply()를 불러 같은 카드를 만든다.
외국 상장(20-F·6-K)은 SEC에 미국 회계(us-gaap) 분기 숫자가 없어 '분기 숫자 없음 — 반기·연간만' 까닭을 붙인다.
"""
import argparse, datetime as D, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, 'code_cards.json')
UA = os.environ.get('SEC_UA') or 'SeoksRadar research-bot'
CIK_FIX = {'PSTG': 1474432, 'BRK-A': 1067983}  # 퓨어스토리지 → SEC 이름 Everpure(티커 P) · 버크셔 A주
KEEP = ('end', 'form', 'filed', 'fy', 'fp', 'revenue', 'gross_profit', 'op_income', 'net_income', 'eps_diluted', 'capex', 'op_cash', 'inventory',
        'receivables', 'rpo', 'gross_margin_pct', 'op_margin_pct', 'revenue_yoy_pct', 'revenue_qoq_pct', 'capex_yoy_pct', 'capex_qoq_pct',
        'op_income_yoy_pct', 'inventory_yoy_pct', 'receivables_yoy_pct', 'rpo_yoy_pct', 'gross_margin_qoq_bp')
FOREIGN_WHY = '분기 실적 없음 — 외국 상장(20-F·6-K)이라 SEC에는 반기·연간 실적만 있다'


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=90) as r:
        b = r.read()
    time.sleep(0.15)
    return json.loads(b)


def cik_map(hub):
    m = {}
    try:
        for v in get('https://www.sec.gov/files/company_tickers.json').values():
            m.setdefault(v['ticker'].replace('.', '-'), int(v['cik_str']))
    except Exception as e:
        print('SEC 티커 표 못 받음:', e)
    for s in (jl(os.path.join(hub, 'core', 'data', 'symbols.json'), {}) or {}).get('symbols', []):
        if s.get('cik'):
            m[s['sym']] = int(s['cik'])
    m.update(CIK_FIX)
    return m


def latest_release(cik):
    """최근 실적 8-K(Item 2.02) 접수일. 외국 회사는 가장 최근 6-K. (날짜, 양식, 외국 여부)"""
    sub = get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json')['filings']['recent']
    forms = sub['form']
    foreign = any(f in ('20-F', '40-F') for f in forms) and '10-Q' not in forms[:200]
    for f, dt, it in zip(forms, sub['filingDate'], sub.get('items', [''] * len(forms))):
        if f == '8-K' and '2.02' in (it or ''):
            return dt, '8-K', foreign
    return None, None, foreign   # 6-K는 실적 발표인지 양식만으로 알 수 없어 release로 쓰지 않는다(12/9 GPT 검토)


def fy_fp(facts, end):
    """그 분기 말을 처음 보고한 10-Q/10-K의 회계연도·분기(fp FY → Q4)."""
    best = None
    for tag in ('RevenueFromContractWithCustomerExcludingAssessedTax', 'Revenues', 'NetIncomeLoss', 'OperatingIncomeLoss'):
        for x in (facts.get('us-gaap', {}).get(tag) or {}).get('units', {}).get('USD', []):
            if x.get('end') == end and x.get('form') in ('10-Q', '10-K') and x.get('fy') and x.get('fp'):
                if best is None or x.get('filed', '') < best.get('filed', ''):
                    best = x
        if best:
            break
    if not best:
        return None, None
    fp = best['fp']
    return best['fy'], (4 if fp == 'FY' else int(fp[1]) if re.match(r'Q\d', fp) else None)


def fetch_one(tk, cik):
    import sec_numbers as SN
    facts_box = {}
    real = SN.fetch

    def once(c):
        if 'd' not in facts_box:
            facts_box['d'] = real(c)
        return facts_box['d']
    SN.fetch = once
    try:
        rel, rform, foreign = latest_release(cik)
        try:
            b = SN.build(tk, cik, nq=9, pool=True)
        except Exception as e:  # 외국 회사는 us-gaap가 비어 오류가 날 수 있다
            b = {'quarters': [], 'name': None, 'err': str(e)[:120]}
        facts = (facts_box.get('d') or ({}, None))[0].get('facts', {}) if facts_box.get('d') else {}
        qs = []
        for q in b.get('quarters') or []:
            src = q.get('src') or {}
            for k in ('eps_diluted', 'net_income'):  # 연간−누계 차감 값은 주식 수·범위가 달라 틀리기 쉬움(BKNG·ADBE EPS, ANET 순이익 — 12/9 GPT 검토) → 비움
                if (src.get(k) or {}).get('how') == 'ytd-diff':
                    q[k] = None
            if not q.get('revenue') and q.get('eps_diluted') is None:
                continue
            fy, fq = fy_fp(facts, q['end'])
            q = dict(q, fy=fy, fp=fq)
            qs.append({k: (round(q[k], 2) if k == 'eps_diluted' else round(q[k], 1) if isinstance(q[k], float) else q[k]) for k in KEEP if q.get(k) is not None})  # 소수점 찌꺼기 정리(12/9 제미나이)
        return {'cik': int(cik), 'name': b.get('name'), 'release': rel, 'release_form': rform, 'foreign': bool(foreign),
                'quarters': qs[-9:], 'fetched_at': D.datetime.now(D.timezone.utc).isoformat(timespec='seconds')}
    finally:
        SN.fetch = real


def universe(hub):
    u = jl(os.path.join(hub, 'core', 'radar', 'universe.json'), {}) or {}
    return [e for e in u.get('entries', []) if not e.get('private')]


def read_public(path):
    s = open(path, encoding='utf-8').read()
    i = s.find('const R = ')
    st = i + len('const R = ')
    obj, end = json.JSONDecoder().raw_decode(s[st:])
    return s, st, st + end, obj


STALE_DAYS, STALE_PER_RUN = 5, 15


def fetch(hub, only=None, missing_from=None):
    ents = universe(hub)
    tks = [e['ticker'] for e in ents if re.match(r'^[A-Z][A-Z\-]*$', e['ticker'])]  # 2317.TW·005930.KS는 SEC 밖
    if missing_from:
        R = read_public(missing_from)[3]
        tks = [t for t in tks if (R['companies'].get(t) or {}).get('status') != 'reported' or (R['companies'].get(t) or {}).get('card') == 'code']
        # 12/19 O-hq-편지묶음-1219 ⑥: 한 번 받은 뒤 어닝콜 카드가 생긴 회사는 다시 안 받아, 태그 규칙을 고쳐도(12/12 sec_numbers PER_CO·CAPEX_ADD)
        # 옛 숫자가 남았다(AXP 매출 11,232 — 고친 규칙은 20,062). 5일 넘게 묵은 줄을 하루 15곳씩 돌려 다시 받는다.
        cut = (D.datetime.now(D.timezone.utc) - D.timedelta(days=STALE_DAYS)).isoformat(timespec='seconds')
        olds = (jl(OUT, {}) or {}).get('by') or {}
        stale = sorted((t for t, v in olds.items() if t not in tks and re.match(r'^[A-Z][A-Z\-]*$', t) and isinstance(v, dict)
                        and (v.get('fetched_at') or '') < cut), key=lambda t: olds[t].get('fetched_at') or '')
        tks += stale[:STALE_PER_RUN]
    if only:
        tks = [t for t in tks if t in only]
    cm = cik_map(hub)
    old = jl(OUT, {}) or {}
    by = dict(old.get('by') or {})
    ok = fail = 0
    for tk in tks:
        cik = cm.get(tk) or cm.get(tk.replace('-', '.'))
        if not cik:
            by[tk] = {'err': 'CIK 없음'}
            fail += 1
            continue
        try:
            by[tk] = fetch_one(tk, cik)
            ok += 1
        except Exception as e:
            fail += 1
            print(tk, '실패', str(e)[:100])
            by.setdefault(tk, {})['err'] = str(e)[:120]
    out = {'asof': D.date.today().isoformat(), 'built_at': D.datetime.now(D.timezone(D.timedelta(hours=9))).isoformat(timespec='minutes'),
           'note': 'SEC companyfacts·submissions 공개 숫자만(AI 0) — core/radar/code_cards.py', 'by': dict(sorted(by.items()))}
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'코드 카드 숫자: 받음 {ok} · 실패 {fail} · 합 {len(by)}')
    return out


def _base(tk, e, home, ko):
    chain, node = (home.split('/', 1) if home else (None, None))
    name = e.get('name') or ko.get(tk) or e.get('en') or tk
    en = e.get('en') or tk
    al = sorted({x for x in (tk.lower(), en.lower(), name, name.replace(' ', '')) if x})
    return {'ticker': tk, 'ko': name, 'en': en, 'alias': al, 'chain': chain, 'node': node, 'mcap_rank': e.get('rank') if e.get('group') != 'core' else None,
            'sector_ko': None, 'next_date': None, 'group': e.get('group'), 'status': 'pending', **({'also': e['also']} if e.get('also') else {}), **({'scout': e['scout']} if e.get('scout') else {})}


def apply(out, hub=None, cc=None, add_missing=True, ledger=None):
    """radar.json(비공개·공개 어느 쪽이든)에서 어닝콜 카드가 없는 회사를 코드 카드로. 바꾼 회사 수를 돌려준다."""
    import v2_build as V
    from build import load_px, reaction, session_of
    from rules import QWIN
    hub = hub or HUB
    cc = cc if cc is not None else (jl(OUT, {}) or {})
    by = cc.get('by') or {}
    chains = jl(os.path.join(hub, 'core', 'radar', 'chains.json'), {}) or {}
    home = chains.get('home') or {}
    ko = dict(V.KO)
    ko.update(chains.get('names') or {})
    comp = out.setdefault('companies', {})
    if add_missing:
        for e in universe(hub):
            if e['ticker'] not in comp:
                comp[e['ticker']] = _base(e['ticker'], e, home.get(e['ticker']) or e.get('home'), ko)
    spy, _ = load_px(hub, 'SPY')
    asof = out.get('asof') or D.date.today().isoformat()
    n_code = 0
    for tk, co in comp.items():
        if co.get('status') == 'reported' and co.get('card') != 'code':
            continue
        x = by.get(tk)
        if not x or x.get('err') and not x.get('quarters'):
            continue
        qs = x.get('quarters') or []
        if not qs:
            if x.get('foreign'):
                co['pending_why'] = FOREIGN_WHY
            continue
        q = qs[-1]
        age = (D.date.fromisoformat(asof) - D.date.fromisoformat(q['end'])).days
        if age > 200:  # SEC 표의 마지막 분기가 너무 오래됨(태그가 바뀜 등) — 낡은 숫자를 최신처럼 보이지 않게
            co['pending_why'] = f"SEC 숫자 표의 마지막 분기가 {q['end']}에 멈춰 있다 — 최신 분기는 어닝콜 카드로 채운다"
            continue
        cd = x.get('release')
        # 그 8-K가 이 분기 것인가: 분기 말 뒤 QWIN일 안이고, 이 분기 10-Q/10-K 접수일(+3일)보다 늦지 않아야 한다
        # (12/20 P0 분기 오결합 — 100일 창만 보면 다음 분기 실적 8-K가 옛 분기 숫자·주가 반응에 붙을 수 있었음)
        gap = (D.date.fromisoformat(cd) - D.date.fromisoformat(q['end'])).days if cd else None
        after_filed = bool(cd and q.get('filed') and (D.date.fromisoformat(cd) - D.date.fromisoformat(q['filed'])).days > 3)
        same_q = gap is not None and 0 <= gap <= QWIN and not after_filed
        late = cd if cd and not same_q and gap is not None and gap > 0 else None
        if not same_q:
            cd = q.get('filed')  # 실적 8-K가 그 분기와 안 맞으면 10-Q/10-K 접수일
        if not cd or cd > asof:
            continue
        if not ledger and co.get('card') == 'code' and co.get('period_end') == q['end'] and co.get('call_date') == cd:
            # 장부 없이 도는 길(서버 radar-code-cards의 patch_public)에서 같은 분기·같은 발표일 카드는 그대로 둔다.
            # 12/20: 여기서 SEC 숫자만으로 다시 만들면 정식 빌드가 채운 보도자료 EPS·Yahoo 메움·원문 대조 값이 매일 낮에 지워졌다(23곳) — 새 분기 카드만 만들고 나머지는 radar-rebuild 몫
            n_code += 1
            continue
        nums = {tk: {'quarters': qs}}
        n = V.numbers_from(tk, cd, nums, None, None)
        if n.get('rev_yoy') is None and n.get('revenue') is None:
            continue
        if n.get('gm') is not None and (co.get('chain') == 'finance' or co.get('node') in ('payer', 'insure') or (n['gm'] >= 85 and co.get('chain') not in ('ai_use', 'ai_infra'))):
            n['gm'] = n['gm_chg_bp'] = None  # 보험·금융·외식 등은 '매출원가' 태그가 일부 비용뿐이라 매출총이익률이 뜻이 없다
        n['src'] = 'SEC XBRL(코드 카드)'
        warns = V.warnings_from(n)
        v = V.verdict_of(n, {}, warns, [])
        v['note'] = '공시 숫자로만 만든 카드 — 경영진 발언·질의응답 요지는 아직 없다'
        if late:
            v['note'] += f' · {late[5:7].lstrip("0")}/{late[8:].lstrip("0")} 발표한 분기 실적은 SEC 표에 아직 없다(10-Q 반영 전이거나 태그가 다름)'
        rx = None
        try:
            prx = co.get('reaction') or {}
            if not same_q:   # 접수일로 대신 잡은 날은 발표 시각을 알 수 없음
                ses, ses_src = None, None
            elif not ledger and co.get('call_date') == cd and prx.get('session'):
                ses, ses_src = prx['session'], prx.get('session_src')   # 장부 없이 도는 길(patch_public)은 지난 빌드가 정한 발표 시각을 그대로 — 반응 값이 회차마다 뒤집히지 않게
            else:
                ses, ses_src = session_of(hub, ledger, tk, cd)
            rx = reaction(hub, tk, cd, spy, ses)
        except Exception:
            rx, ses, ses_src = None, None, None
        rr = V.reaction_view(rx, ses, ses_src, V.reaction_read(v['tag'], (rx or {}).get('d1')))
        sig = V.signal_of(n, {}, co.get('node'))
        fy, fp = q.get('fy'), q.get('fp')
        fq = f'FY{fy}Q{fp}' if fy and fp else ''
        co.pop('pending_why', None)
        co.update({'status': 'reported', 'card': 'code', 'card_src': f"SEC {q.get('form') or ''} {q.get('filed') or ''}".strip(),
                   'period': f"{q['end'][:4]}년 {int(q['end'][5:7])}월 끝 분기", 'fq': fq, 'period_end': q['end'], 'call_date': cd,
                   'verdict': v, 'numbers': n, 'reaction': rr, 'changed': [], 'warnings': warns, 'claims': [], 'guide': [], 'watch': [],
                   'risk_new': [], 'links': co.get('links') or [], 'signal': sig, 'history': V.history_from(tk, nums), 'prepared': [],
                   'qa': [], 'qs': [], 'qs_src': None, 'call_line': None, 'qa_call': None, 'qa_note': None})
        if co.get('next_date') and co['next_date'] <= cd:
            co['next_date'] = None
        n_code += 1
    # 마디 온도·개수 다시(코드 카드도 넣어서)
    node_temp = {}
    for co in comp.values():
        if co.get('status') == 'reported' and co.get('chain') and co.get('signal') and not co.get('scout'):
            node_temp.setdefault(f"{co['chain']}/{co['node']}", []).append(co['signal']['score'])
    nt = {}
    for k, ss in node_temp.items():
        mean = sum(ss) / len(ss)
        nt[k] = {'score': round(50 + 25 * mean), 'phase': '가속' if mean > 0.33 else ('둔화' if mean < -0.33 else '유지'), 'n': len(ss),
                 'line': f'{len(ss)}곳 중 가속 {sum(1 for s in ss if s > 0)}·유지 {sum(1 for s in ss if s == 0)}·둔화 {sum(1 for s in ss if s < 0)}'}
    out['node_temp'] = nt
    rep = [c for c in comp.values() if c.get('status') == 'reported']
    out['counts'] = {'companies': len(comp), 'reported': len(rep), 'code': sum(1 for c in rep if c.get('card') == 'code'),
                     'good': sum(1 for c in rep if (c.get('verdict') or {}).get('tag') == 'good'),
                     'bad': sum(1 for c in rep if (c.get('verdict') or {}).get('tag') == 'bad'),
                     'pending': sum(1 for c in comp.values() if c['status'] == 'pending'),
                     'upcoming': sum(1 for c in comp.values() if c['status'] == 'upcoming'),
                     'none': sum(1 for c in comp.values() if c['status'] == 'none')}
    return n_code


def patch_public(path, hub):
    s, st, en, R = read_public(path)
    old_R = json.loads(json.dumps(R))  # '새로 들어온 분석' 기록(events.py)용 — 바뀌기 전
    before = sum(1 for c in R['companies'].values() if c.get('status') == 'reported')
    n = apply(R, hub)
    try:  # 10-Q 정독 칸(tenq_cards.py) — 공개판에 실린 어닝콜 카드 위에
        import tenq_cards
        tenq_cards.apply(R, hub)
    except (Exception, SystemExit) as e:
        print('10-Q 정독 칸 건너뜀:', e)
    R['code_built_at'] = D.datetime.now(D.timezone(D.timedelta(hours=9))).isoformat(timespec='minutes')
    # 화면 틀은 늘 지금 app.html로 다시 그린다(render.py — 같은 chains·chain.js·잠금 API 주소)
    import subprocess, tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False)
    tmp = path + '.tmp'
    subprocess.run([sys.executable, os.path.join(HERE, 'v2', 'render.py'), '--data', f.name, '--chains', os.path.join(hub, 'core', 'radar', 'chains.json'),
                    '--chainjs', os.path.join(hub, 'core', 'radar', 'chain.js'), '--qa-api', '/api', '--out', tmp], check=True, stdout=subprocess.DEVNULL)
    os.unlink(f.name)
    os.replace(tmp, path)
    after = R['counts']['reported']
    try:  # 첫 화면 '새로 들어온 분석' 달력(radar/updates.json) — 숫자 카드·10-Q 정독이 새로 붙은 회사
        import events
        added = events.log_updates(old_R, R, os.path.join(os.path.dirname(os.path.abspath(path)), 'updates.json'))
        print('새로 들어온 것', len(added), '건')
    except Exception as e:
        print('새로 들어온 분석 기록 건너뜀:', e)
    print(f'공개 화면: 발표됨 {before} → {after}(코드 카드 {n}) · 회사 {len(R["companies"])} · 대기 {R["counts"]["pending"]}')
    return before, after


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--only', help='쉼표로 티커')
    ap.add_argument('--missing-from', help='공개 화면 index.html — 거기서 카드 없는 회사만 받기')
    ap.add_argument('--patch-public', help='공개 화면 index.html에 코드 카드 붙이기')
    ap.add_argument('--hub', default=HUB)
    a = ap.parse_args()
    if a.fetch:
        fetch(a.hub, set(a.only.split(',')) if a.only else None, a.missing_from)
    if a.patch_public:
        patch_public(a.patch_public, a.hub)


if __name__ == '__main__':
    main()
