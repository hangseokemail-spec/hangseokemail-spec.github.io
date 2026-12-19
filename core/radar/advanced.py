#!/usr/bin/env python3
"""실적 레이더 '고급 분석' 칸 — v2_build가 회사 카드마다 부른다(코드, AI 0). B 일감 20261212-1005 2·3·4번.

  beat_of(co, cons, press)      → co['beat']  시장 예상(발표 직전 컨센서스) 대비 성적표
      {rev:{actual,cons,pct,src}, eps:{actual_adj,actual_gaap,cons,pct,adj_src}, next_guide_vs_cons:{item,mid,cons,pct},
       fy_guide_vs_cons:{item,mid,cons,pct}, cons_src, cons_asof, n}
  beat_verdict(v, beat)         → 판정에 '전망이 시장 예상 밑' 같은 근거를 더하고 좋아짐/나빠짐/섞임을 다시 정함
  press_numbers(co, press)      → 보도자료에서 뽑은 조정 EPS·외국 회사 콜 분기 매출(core/radar/press_numbers.json, press_eps.py)을 숫자 칸에
  abs_guide(guide, fq)          → 전망 항목 '다음 분기·올해·내년·하반기·4분기·12월 분기' → 'FY2027 1분기' 식 절대 기간
  ladder(guide, prev_guides)    → 같은 항목 이전 값이 있으면 g['ladder'] = {prev, prev_fq, chg_pct} ('1,920→2,020억(+5%)')

  python3 core/radar/advanced.py selftest
숫자 단위: 매출 백만 달러(레이더 numbers와 같음). 퍼센트는 소수 첫째. 판단 문장은 한다체.
"""
import re

# ── 돈 읽기 ───────────────────────────────────────────────
_NUM = r'(\d[\d,]*(?:\.\d+)?)'
_UNIT_M = {'조': 1e6, '억': 100.0, '만': 0.01}   # 한국어 단위 → 백만 달러


def _f(s):
    return float(s.replace(',', ''))


def _ko_amount(part, unit_hint=None):
    """'462억 5,000만' → 46250.0(백만 달러). 단위가 없으면 unit_hint(같은 범위의 다른 쪽 단위)."""
    toks = re.findall(_NUM + r'\s*(조|억|만)?', part)
    if not toks:
        return None, None
    tot, last = 0.0, None
    for n, u in toks:
        u = u or unit_hint
        if not u:
            return None, None
        tot += _f(n) * _UNIT_M[u]
        last = u
    return tot, last


def money_m(value):
    """전망 값 글 → 중간값(백만 달러). '387억 달러' · '1,300억 달러 ±3%' · '462억 5,000만 ~ 464억 달러' · '$38.7B' · '$1.2 billion'.
    달러 금액이 아니면 None(%·배·개)."""
    s = str(value or '')
    if not s or '%' in s.split('±')[0] and '달러' not in s and '$' not in s:
        return None
    s = re.sub(r'±.*$', '', s)          # ±오차는 중간값에 영향 없음
    s = re.sub(r'\(.*?\)', '', s)
    s = s.replace('약', '').replace('초과', '').replace('이상', '').replace('미만', '').replace('이하', '')
    U = r'(B|bn|billion|M|mn|million)'
    k_ = lambda u: 1000 if u and u.lower() in ('b', 'bn', 'billion') else 1
    m2 = re.search(r'\$\s*' + _NUM + r'\s*' + U + r'?\s*(?:~|–|-|to)\s*\$?\s*' + _NUM + r'\s*' + U + r'\b', s, re.I)
    if m2:   # '$900M–$1.1B'·'$1.2–1.4B' — 끝점마다 단위, 빠진 쪽만 다른 끝에서 빌림(두 번째 시각 GPT 6)
        a_ = _f(m2.group(1)) * k_(m2.group(2) or m2.group(4))
        b_ = _f(m2.group(3)) * k_(m2.group(4))
        return round((a_ + b_) / 2, 1)
    m = re.search(r'\$\s*' + _NUM + r'\s*(B|bn|billion|M|mn|million)\b', s, re.I)
    if m:
        return round(_f(m.group(1)) * k_(m.group(2)), 1)
    if '달러' not in s:
        return None
    s = s.split('달러')[0] if s.count('달러') == 1 else s.replace('달러', '')
    parts = [p for p in re.split(r'\s*(?:~|–|―|〜)\s*', s) if re.search(r'\d', p)]
    if not parts or len(parts) > 2:
        return None
    units = [(re.findall(r'(조|억|만)', p) or [None])[-1] for p in parts]
    hint = next((u for u in reversed(units) if u), None)
    vals = []
    for p in parts:
        v, _ = _ko_amount(p, hint)
        if v is None:
            return None
        vals.append(v)
    return round(sum(vals) / len(vals), 1)


def pct_value(value):
    """'71~72%' → 71.5 · '약 34.3%' → 34.3 (퍼센트 항목 사다리용)."""
    s = re.sub(r'±.*$', '', str(value or ''))
    if '%' not in s:
        return None
    ns = [_f(x) * (-1 if sg in ('-', '−', '–') else 1) for sg, x in re.findall(r'([-−–]?)\s*' + _NUM, s.split('%')[0])]
    if len(ns) == 2 and re.search(r'\d\s*[-–~]\s*\d', s) and ns[1] < 0 < ns[0]:
        ns[1] = -ns[1]   # '71-72%'의 '-'는 범위
    if not ns or len(ns) > 2:
        return None
    return round(sum(ns) / len(ns), 2)


def _pct(a, b):
    if a is None or not b:
        return None
    return round((a / b - 1) * 100 * (-1 if b < 0 else 1), 1)


# ── 절대 기간 ─────────────────────────────────────────────
def _fq(fq):
    m = re.match(r'FY(\d{4})Q([1-4])', fq or '')
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def _norm_fy(s):
    s = re.sub(r'\bFY\s*(\d{2})\b(?!\d)', lambda m: f'FY20{m.group(1)}', s)
    s = re.sub(r'\bFY\s*(\d{4})\b', r'FY\1', s)
    s = re.sub(r'(\d{4})\s*회계\s*연도', r'FY\1', s)
    s = re.sub(r'(\d{4})\s*년\s*회계\s*연도', r'FY\1', s)
    return s


def abs_item(item, fq):
    """전망 항목 이름의 상대 기간을 콜의 회계 분기(fq = 이번에 발표한 분기)로 절대 기간으로. 바꿀 것이 없으면 그대로."""
    s = _norm_fy(str(item or ''))
    fy, q = _fq(fq)
    if not fy:
        return s
    ny, nq = (fy + 1, 1) if q == 4 else (fy, q + 1)
    cy = fy + 1 if q == 4 else fy     # '올해·연간'이 가리키는 회계연도(4분기 콜이면 새 해)
    rep = [
        (r'(다음|이번|당)\s*분기', f'FY{ny} {nq}분기'),
        (r'\b(\d{1,2})월\s*(?:말\s*)?분기', None),
        (r'(올해|금년|이번\s*회계\s*연도|당해\s*회계\s*연도|올\s*회계\s*연도)', f'FY{cy}'),
        (r'(내년|다음\s*회계\s*연도)', f'FY{cy + 1}'),
        (r'하반기', None), (r'상반기', None),
    ]
    for pat, to in rep:
        if pat.startswith(r'\b(\d{1,2})월'):
            m = re.search(pat, s)
            if m and 'FY' not in s:
                s = s[:m.start()] + f'FY{ny} {nq}분기({m.group(1)}월 분기)' + s[m.end():]
            continue
        if pat in ('하반기', '상반기'):
            if re.search(pat, s) and not re.search(r'FY\d{4}\s*' + pat, s):
                h2 = pat == '하반기'
                y = (fy if q <= 2 else fy + 1) if h2 else (fy if q < 2 else fy + 1)
                s = re.sub(pat, f'FY{y} {pat}', s, count=1)
            continue
        s = re.sub(pat, to, s)
    if not re.search(r'FY\d{4}', s) and re.search(r'연간|통년|full[- ]year', s, re.I):
        s = re.sub(r'(연간|통년|full[- ]year)', lambda m: f'FY{cy} {m.group(1)}', s, count=1, flags=re.I)
    # '4분기'·'Q4'처럼 연도 없는 분기 → 이번 분기보다 뒤면 같은 해, 아니면 다음 해
    if not re.search(r'FY\d{4}\s*\d분기', s):
        m = re.search(r'(?<![\dFY])(?:Q([1-4])|([1-4])\s*분기)', s)
        if m and not re.search(r'FY\d{4}', s[:m.start()][-8:]):
            qq = int(m.group(1) or m.group(2))
            y = fy if qq > q else fy + 1
            s = s[:m.start()] + f'FY{y} {qq}분기' + s[m.end():]
    return re.sub(r'\s+', ' ', s).strip()


def abs_guide(guide, fq):
    for g in guide or []:
        if g.get('item'):
            a = abs_item(g['item'], fq)
            if a != g['item']:
                g['item_raw'] = g['item']
                g['item'] = a
    return guide


def _key(item):
    s = re.sub(r'\(.*?\)', '', str(item or ''))
    s = re.sub(r'연결|총|약|전체|연간|중간값|가이던스|전망|예상|\s|·', '', s)
    return s.lower()


def ladder(guide, prev_guide, prev_fq):
    """이번 전망 항목과 지난 콜 같은 항목(절대 기간으로 맞춘 이름이 같은 것)의 값 사다리. 돈이면 백만 달러, %면 %p."""
    pv = {}
    for g in prev_guide or []:
        k = _key(abs_item(g.get('item'), prev_fq))
        if k:
            pv.setdefault(k, g)
    n = 0
    for g in guide or []:
        p = pv.get(_key(g.get('item')))
        if not p:
            continue
        a, b = money_m(g.get('value')), money_m(p.get('value'))
        if a is not None and b:
            if abs(a / b - 1) > 1.5:   # 단위가 어긋난 값(10배 넘게 차이)은 버림
                continue
            g['ladder'] = {'prev': p.get('value'), 'prev_fq': prev_fq, 'chg_pct': _pct(a, b), 'kind': 'money'}
            if g.get('vs_prev') in (None, '', '처음'):   # 지난 값이 있는데 딱지가 비거나 '처음'이면 숫자로 정함(12/12 감사 — 델 연간 매출 1,920→2,020억 딱지 빠짐)
                c = g['ladder']['chg_pct'] or 0
                g['vs_prev'] = '올림' if c >= 0.5 else ('내림' if c <= -0.5 else '유지')
                g['vs_prev_src'] = '사다리'
            n += 1
            continue
        a, b = pct_value(g.get('value')), pct_value(p.get('value'))
        if a is not None and b is not None and '%' in str(g.get('value')):
            g['ladder'] = {'prev': p.get('value'), 'prev_fq': prev_fq, 'chg_pp': round(a - b, 2), 'kind': 'pct'}
            n += 1
    return n


# ── 컨센서스 성적표 ───────────────────────────────────────
_REV_ITEM = re.compile(r'매출|revenue|sales', re.I)
_NOT_TOTAL = re.compile(r'AI|서비스|부문|데이터센터|클라우드|성장|증가|비중|이익률|마진|세그먼트|CSG|ISG|반도체|소프트웨어|지역|중국|구독|광고|cRPO|RPO', re.I)


def _guide_rev(guide, want, fq=None):
    """전망 중 회사 전체 매출 항목(금액) — want='q'면 콜 바로 다음 분기만, 'fy'면 통년만(반기·분기 아님). (항목, 중간값 백만 달러, 회계연도)"""
    fy, q = _fq(fq)
    nxt = (f'FY{fy + 1} 1분기' if q == 4 else f'FY{fy} {q + 1}분기') if fy else None
    for g in guide or []:
        it = str(g.get('item') or '')
        if not _REV_ITEM.search(it) or _NOT_TOTAL.search(it):
            continue
        if want == 'q' and not (nxt and nxt in it):
            continue
        if want == 'fy' and re.search(r'분기|반기|Q[1-4]|H[12]', it):
            continue
        v = money_m(g.get('value'))
        if v:
            m = re.search(r'FY(\d{4})', it)
            return it, v, (int(m.group(1)) if m else None)
    return None


def beat_of(co, cons, press=None):
    """co(레이더 회사 칸, abs_guide 뒤) + 컨센서스 칸(consensus.pick) + 보도자료 숫자 → beat 또는 None."""
    if not cons:
        return None
    n = co.get('numbers') or {}
    ce, cr = cons.get('eps') or {}, cons.get('rev') or {}
    fh, afh = cons.get('fh') or {}, cons.get('actual_fh') or {}
    out, srcs = {}, []
    # 매출
    fh_src = 'Finnhub 예상' if fh.get('pre', True) else 'Finnhub 예상(발표 뒤 받은 판)'
    rev_cons, rsrc = (cr.get('avg'), cr.get('src')) if cr.get('avg') else (fh.get('rev'), fh_src)
    rev_act = n.get('revenue') or (press or {}).get('revenue_m') or afh.get('rev')
    if rev_cons and rev_act:
        p = _pct(rev_act, rev_cons)
        if p is not None and abs(p) <= 25:       # 25% 넘게 어긋나면 다른 분기·다른 기준으로 보고 버림
            out['rev'] = {'actual': rev_act, 'cons': rev_cons, 'pct': p, 'src': rsrc}
            srcs.append(rsrc)
    # EPS — 컨센서스는 조정 EPS 기준이라 조정 실제치와만 % 비교
    # 발표 뒤에 처음 받은 Finnhub 예상치는 EPS에선 쓰지 않는다(발표 뒤 고쳐진 값일 수 있음 — 매출은 25% 문턱으로 거름)
    eps_cons, esrc = (ce.get('avg'), ce.get('src')) if ce.get('avg') is not None else ((fh.get('eps'), fh_src) if fh.get('pre', True) else (None, None))
    adj, adj_src = None, None
    if press and press.get('eps_adj') is not None:
        adj, adj_src = press['eps_adj'], press.get('adj_label') or '조정(보도자료)'
    elif afh.get('eps') is not None:
        adj, adj_src = afh['eps'], 'Finnhub 실제치(대개 조정)'
    gaap = (press or {}).get('eps_gaap') if (press or {}).get('eps_gaap') is not None else n.get('eps')
    if eps_cons is not None and (adj is not None or gaap is not None):
        p = _pct(adj, eps_cons) if adj is not None else None
        if p is not None and abs(p) > 60:
            p = None
        out['eps'] = {'actual_adj': adj, 'actual_gaap': gaap, 'cons': round(eps_cons, 2), 'pct': p, 'adj_src': adj_src, 'src': esrc}
        srcs.append(esrc)
    # 다음 분기 전망 중간값 vs 다음 분기 컨센서스(발표 전 +1q)
    nx = cons.get('next') or {}
    g = _guide_rev(co.get('guide'), 'q', co.get('fq'))
    if g and nx.get('rev'):
        p = _pct(g[1], nx['rev'])
        if p is not None and abs(p) <= 40:
            out['next_guide_vs_cons'] = {'item': g[0], 'mid': g[1], 'cons': nx['rev'], 'pct': p, 'src': nx.get('src')}
    # 연간 매출 전망 vs 그 해 컨센서스(발표 전 0y·+1y)
    g = _guide_rev(co.get('guide'), 'fy', co.get('fq'))
    fy, _ = _fq(co.get('fq'))
    if g and g[2] and fy:
        k = 'fy0' if g[2] == fy else ('fy1' if g[2] == fy + 1 else None)
        c = (cons.get(k) or {}) if k else {}
        if c.get('rev'):
            p = _pct(g[1], c['rev'])
            if p is not None and abs(p) <= 40:
                out['fy_guide_vs_cons'] = {'item': g[0], 'mid': g[1], 'cons': c['rev'], 'pct': p, 'src': c.get('src')}
    if not out:
        return None
    out['cons_src'] = ' · '.join(dict.fromkeys(srcs)) or None
    out['cons_asof'] = (cr.get('asof') or ce.get('asof') or fh.get('asof'))
    out['n'] = cr.get('n') or ce.get('n')
    out['cons_date'] = cons.get('date')
    return out


GOOD_PREFIX = ('전망 올림', '성장 빨라짐', '이익률 오름', '약속보다 잘함', '매출 예상 상회', 'EPS 예상 상회', '전망이 시장 예상 위', '연간 전망이 시장 예상 위')


def _pp(v):
    return (f'+{v:.1f}%' if v >= 0 else f'−{abs(v):.1f}%')


def beat_verdict(v, beat):
    """판정 why·line에 시장 예상 대비 근거를 더하고 tag를 다시 정한다. 전망이 예상 밑이면 '전망 올림'이어도 섞임·나빠짐으로."""
    if not beat or not v:
        return v
    add = []   # (why, 문장, 좋음?)
    for key, tag in (('next_guide_vs_cons', '전망'), ('fy_guide_vs_cons', '연간 전망')):   # 둘 다 따로 본다(두 번째 시각 GPT 7)
        ng = beat.get(key)
        if not ng or abs(ng['pct']) < 1:
            continue
        if ng['pct'] > 0:
            add.append((f'{tag}이 시장 예상 위({_pp(ng["pct"])})', f'{tag}({ng["item"]})이 시장 예상보다 {_pp(ng["pct"])} 높음', True))
        else:
            add.append((f'{tag}이 시장 예상 밑({_pp(ng["pct"])})', f'{tag}({ng["item"]})이 시장 예상보다 {abs(ng["pct"]):.1f}% 낮음', False))
    r = beat.get('rev')
    if r and abs(r['pct']) >= 1:
        add.append(((f'매출 예상 상회' if r['pct'] > 0 else '매출 예상 하회') + f'({_pp(r["pct"])})',
                    f'매출이 시장 예상보다 {_pp(r["pct"])}', r['pct'] > 0))
    e = beat.get('eps')
    if e and e.get('pct') is not None and abs(e['pct']) >= 2:
        add.append(((f'EPS 예상 상회' if e['pct'] > 0 else 'EPS 예상 하회') + f'({_pp(e["pct"])})',
                    f'조정 EPS가 시장 예상보다 {_pp(e["pct"])}', e['pct'] > 0))
    if not add:
        return v
    why = [w for w in (v.get('why') or []) if not w.startswith(('매출 예상', 'EPS 예상', '전망이 시장', '연간 전망이 시장'))] + [a[0] for a in add]
    good = [w for w in why if w.startswith(GOOD_PREFIX)]
    bad = [w for w in why if w not in good]
    tag = 'good' if good and not bad else ('bad' if bad and not good else 'mixed')
    lead = add[0][1]   # 시장이 실제로 반응하는 숫자를 판정 문장 맨 앞에(12/12 세일즈포스 — 전망 올림인데 예상 밑이라 주가 하락)
    base = v.get('line_base', v.get('line') or '')   # 다시 돌아도 앞머리가 겹치지 않게
    line = lead + (' · ' + base if base else '')
    return dict(v, tag=tag, label={'good': '좋아짐', 'bad': '나빠짐', 'mixed': '섞임'}[tag], line=line, why=why, line_base=base)


def _jl(p, d=None):
    import json
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _cards_by_ticker(L):
    import glob, os
    by = {}
    for p in glob.glob(os.path.join(L or '', 'radar', 'cards_api', '????-??-??-*.json')):
        c = _jl(p)
        if c and (c.get('check') or {}).get('ok') and c.get('call_date'):
            by.setdefault(c.get('ticker') or os.path.basename(p)[11:-5], []).append(c)
    for v in by.values():
        v.sort(key=lambda c: c['call_date'])
    return by


def apply(out, hub, ledger, reaction_read=None):
    """v2_build 끝(코드 카드·10-Q 칸 뒤)에 한 번: 발표함 회사마다 전망 절대 기간·사다리·보도자료 숫자·시장 예상 대비·판정 근거."""
    import datetime as D, os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import consensus as CN
    cons = _jl(os.path.join(hub, 'core', 'radar', 'consensus.json'), {}) or {}
    press = (_jl(os.path.join(hub, 'core', 'radar', 'press_numbers.json'), {}) or {}).get('by') or {}
    cards = _cards_by_ticker(ledger)
    k = {'abs': 0, 'ladder': 0, 'beat': 0, 'press': 0}
    for tk, co in (out.get('companies') or {}).items():
        if co.get('status') != 'reported' or not co.get('call_date'):
            continue
        fq = co.get('fq') or ''
        before = [g.get('item') for g in co.get('guide') or []]
        abs_guide(co.get('guide'), fq)
        k['abs'] += sum(1 for a, g in zip(before, co.get('guide') or []) if a != g.get('item'))
        try:
            cd = D.date.fromisoformat(co['call_date'][:10])
            prev = [c for c in cards.get(tk, []) if (cd - D.date.fromisoformat(c['call_date'][:10])).days >= 30]
        except ValueError:
            prev = []
        if prev and co.get('guide'):
            k['ladder'] += ladder(co['guide'], prev[-1].get('guide'), prev[-1].get('fiscal_q'))
        try:  # 문답 주제 Top3·피한 답(qa_deep.py — 비공개 장부의 판정 결과, 질문 요지만)
            import qa_deep
            dp = qa_deep.load(ledger, co.get('qa_call') or f'{tk}-{fq}')
        except Exception:  # noqa: BLE001
            dp = None
        co.pop('deep', None)
        if dp:
            co['deep'] = dp
            k['deep'] = k.get('deep', 0) + 1
        pr = (press.get(tk) or {}).get(fq)
        if pr:
            press_numbers(co, pr)
            k['press'] += 1
        b = beat_of(co, CN.pick(cons, tk, co['call_date'], fq=fq), pr)
        co.pop('beat', None)
        if b:
            co['beat'] = b
            k['beat'] += 1
            if co.get('verdict'):
                co['verdict'] = beat_verdict(co['verdict'], b)
                if reaction_read and (co.get('reaction') or {}).get('d1') is not None:
                    co['reaction']['read'] = reaction_read(co['verdict']['tag'], co['reaction']['d1'])
    print(f"고급 칸: 절대 기간 {k['abs']}항목 · 전망 사다리 {k['ladder']} · 보도자료 숫자 {k['press']}곳 · 시장 예상 대비 {k['beat']}곳 · 문답 주제·피한 답 {k.get('deep', 0)}곳")
    return k


def beats(out, hub):
    """시장 예상 대비(beat)만 최종 숫자로 다시 — coverage.apply(원문 대조·빈칸 메움)가 매출·EPS를 바꾼 뒤 v2_build.close_out이 부른다(12/20 P0 계산 순서).
    판정에는 손대지 않는다(판정은 v2_build.finalize가 beat_verdict로 다시 낸다)."""
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import consensus as CN
    cons = _jl(os.path.join(hub, 'core', 'radar', 'consensus.json'), {}) or {}
    press = (_jl(os.path.join(hub, 'core', 'radar', 'press_numbers.json'), {}) or {}).get('by') or {}
    k = 0
    for tk, co in (out.get('companies') or {}).items():
        if co.get('status') != 'reported' or not co.get('call_date'):
            continue
        fq = co.get('fq') or ''
        b = beat_of(co, CN.pick(cons, tk, co['call_date'], fq=fq), (press.get(tk) or {}).get(fq))
        co.pop('beat', None)
        if b:
            co['beat'] = b
            k += 1
    return k


def press_numbers(co, press):
    """보도자료 숫자(press_eps.py)로 숫자 칸 보강: GAAP·조정 EPS 둘 다 + 정의 꼬리표, 외국 회사는 콜 분기 매출."""
    if not press:
        return
    n = co.setdefault('numbers', {})
    if press.get('eps_gaap') is not None:
        n['eps_gaap'] = press['eps_gaap']
        n.setdefault('eps', press['eps_gaap'])
    if press.get('eps_adj') is not None or press.get('eps_gaap') is not None:
        n['eps_src'] = f"보도자료({press.get('form') or '8-K'} {press.get('filed') or ''})".replace(' )', ')')
    if press.get('eps_adj') is not None:
        n['eps_adj'] = press['eps_adj']
        n['eps_adj_label'] = press.get('adj_label') or '조정'
    if press.get('revenue_m') and (not n.get('revenue') or str(n.get('src', '')).startswith('TOP100')):
        n['revenue'] = press['revenue_m']
        if press.get('rev_yoy') is not None:
            n['rev_yoy'] = press['rev_yoy']
        n['src'] = f"보도자료({press.get('form') or '8-K'} {press.get('filed') or ''})".replace(' )', ')')
        n['period_end'] = press.get('period_end') or n.get('period_end')
    if press.get('rev_local') and not n.get('revenue'):   # 달러가 아닌 외국 회사 — 현지 통화 그대로(환산하지 않음)
        n['rev_local'], n['rev_ccy'] = press['rev_local'], press.get('rev_ccy')
        if press.get('rev_yoy') is not None:
            n['rev_yoy'] = press['rev_yoy']
        n['src'] = f"보도자료({press.get('form') or '6-K'} {press.get('filed') or ''})".replace(' )', ')')
    if press.get('rev_label'):
        n['rev_label'] = press['rev_label']
    # 12/12 석스님 "매출총이익률 같은 기본지표" — 10-Q 전(콜 직후)·외국 회사 마진은 보도자료 GAAP 표에서(SEC 값이 있으면 SEC 그대로)
    for k in ('gm', 'op_margin'):
        if n.get(k) is None and press.get(k) is not None:
            n[k] = press[k]
            n.setdefault('fill', {})[k] = '보도자료 GAAP'



def selftest():
    assert money_m('387억 달러') == 38700.0
    assert money_m('1,300억 달러 ±3%') == 130000.0
    assert money_m('462억 5,000만 ~ 464억 달러') == 46325.0, money_m('462억 5,000만 ~ 464억 달러')
    assert money_m('45억~52.5억 달러') == 4875.0
    assert money_m('86억 달러 ±4억 달러') == 8600.0
    assert money_m('$38.7B') == 38700.0 and money_m('$1.2 billion') == 1200.0
    assert money_m('약 71%') is None and money_m('33개') is None
    assert money_m('세전 약 4억 2000만~4억 7000만 달러') == 445.0, money_m('세전 약 4억 2000만~4억 7000만 달러')
    assert pct_value('71~72%') == 71.5 and pct_value('71-72%') == 71.5 and pct_value('−5%') == -5.0
    assert money_m('$900M–$1.1B') == 1000.0 and money_m('$1.2–1.4B') == 1300.0
    assert abs_item('다음 분기 총매출 성장률', 'FY2026Q4') == 'FY2027 1분기 총매출 성장률'
    assert abs_item('4분기 매출(중간값)', 'FY2027Q3') == 'FY2027 4분기 매출(중간값)'
    assert abs_item('Q4 cRPO 성장률', 'FY2027Q3') == 'FY2027 4분기 cRPO 성장률'
    assert abs_item('12월 분기 매출', 'FY2027Q1') == 'FY2027 2분기(12월 분기) 매출'
    assert abs_item('2027 회계연도 매출', 'FY2027Q3') == 'FY2027 매출'
    assert abs_item('FY27 매출', 'FY2027Q2') == 'FY2027 매출'
    assert abs_item('올해 매출', 'FY2026Q4') == 'FY2027 매출' and abs_item('내년 설비투자', 'FY2026Q2') == 'FY2027 설비투자'
    assert abs_item('하반기 매출 성장', 'FY2026Q2') == 'FY2026 하반기 매출 성장'
    assert abs_item('FY2027 1분기 연결 매출', 'FY2026Q4') == 'FY2027 1분기 연결 매출'
    assert abs_item('연간 매출', 'FY2027Q2') == 'FY2027 연간 매출' and abs_item('FY27 연간 매출', 'FY2027Q3') == 'FY2027 연간 매출'
    cur = [{'item': 'FY2027 매출', 'value': '2,020억 달러'}, {'item': 'FY2027 4분기 매출총이익률', 'value': '21~22%'}]
    prev = [{'item': 'FY27 매출', 'value': '1,920억 달러'}, {'item': '4분기 매출총이익률', 'value': '20%'}]
    assert ladder(cur, prev, 'FY2027Q2') == 2 and cur[0]['ladder']['chg_pct'] == 5.2 and cur[1]['ladder']['chg_pp'] == 1.5, cur
    co = {'fq': 'FY2027Q3', 'numbers': {'revenue': 11630.0, 'eps': 2.47},
          'guide': abs_guide([{'item': 'Q4 매출', 'value': '124억 달러'}, {'item': 'FY27 연간 매출', 'value': '462억 5,000만 ~ 464억 달러'}], 'FY2027Q3')}
    cons = {'date': '2026-12-02', 'rev': {'avg': 11580.0, 'src': '야후 0q 평균', 'asof': '2026-12-02', 'n': 40}, 'eps': {'avg': 3.47, 'src': '야후 0q 평균'},
            'actual_fh': {'eps': 4.14}, 'next': {'rev': 12600.0, 'src': '야후 +1q 평균'}, 'fy0': {'rev': 46500.0}}
    b = beat_of(co, cons)
    assert b['rev']['pct'] == 0.4 and b['eps']['pct'] == 19.3 and b['next_guide_vs_cons']['pct'] == -1.6 and b['fy_guide_vs_cons']['pct'] == -0.4, b
    co2 = dict(co, guide=[{'item': 'FY2028 1분기 매출', 'value': '124억 달러'}, {'item': 'FY2027 하반기 매출', 'value': '240억 달러'}])
    b2 = beat_of(co2, cons)
    assert 'next_guide_vs_cons' not in b2 and 'fy_guide_vs_cons' not in b2, b2   # 다음 분기가 아니거나 반기면 맞대지 않음
    v = beat_verdict({'tag': 'good', 'label': '좋아짐', 'line': '전망을 올림', 'why': ['전망 올림']}, b)
    assert v['tag'] == 'mixed' and v['line'].startswith('전망(FY2027 4분기 매출)이 시장 예상보다 1.6% 낮음'), v
    print('selftest ok')


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['selftest']:
        selftest()
