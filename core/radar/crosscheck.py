#!/usr/bin/env python3
"""어닝콜 검증대 재료 — radar/crosscheck.json (코드, AI 0). 석코노미 「어닝콜 검증대」(depth.calls)가 읽는다.

석스님 12/11 20:52 "어닝콜들에서 유의미한 것들이 있다면 모아서 석코노미에서 다뤄주는 것도 좋아. 여기서 이런 부분이 있는데
이게 진짜인지 거짓인지는 이 기업의 실적으로 확인할 수 있다.. 뭐 이런 류의 딥한 분석과 체인 같은 분석 … 실적 시즌에는 석코노미에서
매주 … 실적 레이더, 어닝콜 분석이 top100의 근간 … 이 기본 분석이 잘못되면 모래 위에 쌓은 성"

한 회사가 콜에서 한 말(남긴 말·달라진 말·병목 숫자)마다, 그 말이 맞는지 **다른 회사의 실적**으로 확인할 길을 체인(core/radar/chains.json)과
10-K로 확인된 거래선(회사 한 장 links)에서 코드로 찾아 둔다:
  고객 쪽(체인 위 단계 — 그 말이 맞으면 고객의 설비투자·주문이 받쳐 줘야 함) · 공급 쪽(체인 아래 단계 — 맞으면 부품·장비 주문이 늘어야 함) ·
  같은 마디 경쟁사(같은 말을 하나) · 10-K 거래선 — 그 회사들의 지금 판정·최근 발표일·다음 발표일.
판단(맞음·아직·틀림)은 석코노미 편집장이 한다. 이 파일은 '어디를 보면 판가름 나는가'만.

  python3 core/radar/crosscheck.py --pub radar/index.html --chains core/radar/chains.json --out radar/crosscheck.json [--days 21]
"""
import argparse, datetime as D, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import events  # noqa: E402

KST = D.timezone(D.timedelta(hours=9))


SUPPLY = {'ai_infra', 'health', 'economy'}  # 단계가 '사는 쪽 → 대는 쪽' 순서인 체인(나머지는 층 나눔이라 고객·공급으로 부르지 않음)


def est_next(co, today):
    """다음 발표일 — 일정표에 있으면 그 날, 없으면 지난 발표 + 91일(어림)."""
    if co.get('next_date'):
        return co['next_date'], False
    if not co.get('call_date'):
        return None, False
    d = D.date.fromisoformat(co['call_date'][:10]) + D.timedelta(days=91)
    while d.isoformat() < today:
        d += D.timedelta(days=91)
    return d.isoformat(), True


def brief(co, today=None):
    if not co:
        return None
    v = co.get('verdict') or {}
    nd, est = est_next(co, today or D.date.today().isoformat())
    return {k: x for k, x in {'t': co.get('ticker'), 'ko': co.get('ko'), 'node': co.get('node'), 'card': co.get('card') or ('call' if co.get('status') == 'reported' else None),
                              'line': v.get('line'),   # 판정 태그(label)는 싣지 않는다 — 12/15 0단계 결정(12/20 P0: 공개 crosscheck.json에 157곳 남아 있었음)
 'call_date': co.get('call_date'), 'fq': co.get('fq'),
                              'next_date': nd, 'next_est': est or None, 'rank': co.get('mcap_rank')}.items() if x is not None}


# ── 반도체 숫자 맞대 보기(12/11 20:58 석스님 "반도체쪽은 기본 데이터셋에 여러가지 정량 수치들 … 수출입 데이터랑 대만쪽 수치들도 있으니까 크로스체크") ──
# 공동 풀(서버 장부 series/)에서 코드로: 대만 월매출(TWSE·TPEx 공시, 전년 같은 달 대비) · 한국 관세청 반도체·메모리 수출(금액·물량·kg당 값, 전년 같은 달 대비, 나라별)
# · 서버 메모리 현물(DRAMeXchange — 공개 지면엔 방향만). 서버 밖(풀 없음)이면 공개 요약 core/data/datagokr_more/customs10.json만.
TW = {'2330': 'TSMC', '2303': 'UMC', '5347': 'VIS', '6488': '글로벌웨이퍼', '3711': 'ASE(후공정)', '3661': '알칩(맞춤칩 설계)', '3443': 'GUC(맞춤칩 설계)',
      '2454': '미디어텍', '2317': '훙하이(서버 조립)', '2382': '콴타(서버 조립)', '3231': '위스트론(서버 조립)', '6669': '위윈(서버 조립)',
      '5274': '에이스피드(서버 관리칩)', '2345': '액턴(네트워크 장비)', '2379': '리얼텍', '8299': '파이슨(저장장치 칩)', '2408': '난야(D램)',
      '2344': '윈본드(메모리)', '2308': '델타(전원)', '3017': 'AVC(냉각)', '6223': 'MPI(프로브 카드)', '3034': '노바텍'}
NODE_DATA = {  # 마디 → [('tw', 코드) | ('cus', HS, 나라) | ('dram',) | ('tw_sum',)]
    'memory': [('dram',), ('cus', '854232', 'ALL'), ('cus', '854232', 'TW'), ('cus', '854232', 'CN'), ('cus', '854232', 'US'), ('tw', '2408'), ('tw', '2344'), ('tw', '8299')],
    'foundry': [('tw', '2330'), ('tw', '2303'), ('tw', '5347'), ('tw', '6488'), ('cus', '8542', 'ALL')],
    'chip': [('tw', '2330'), ('tw', '3661'), ('tw', '3443'), ('tw', '3711'), ('tw', '2454'), ('cus', '854232', 'TW')],
    'server': [('tw', '2317'), ('tw', '2382'), ('tw', '3231'), ('tw', '6669'), ('tw', '5274')],
    'network': [('tw', '2345'), ('tw', '2379')],
    'storage': [('tw', '8299'), ('cus', '854232', 'ALL')],
    'equip': [('cus', '8542', 'ALL'), ('tw', '6223'), ('tw', '6488'), ('tw', '2330')],
    'power': [('tw', '2308'), ('tw', '3017')],
    'cloud': [('tw_sum',), ('tw', '6669'), ('tw', '2382'), ('tw', '5274')],
}
CNT = {'ALL': '전체', 'TW': '대만행', 'CN': '중국행', 'US': '미국행', 'VN': '베트남행', 'HK': '홍콩행'}
HSN = {'8542': '반도체(집적회로)', '854232': '메모리'}


def _pct(a, b):
    return round((a / b - 1) * 100, 1) if a is not None and b else None


def semi_data(hub):
    """{'asof', 'src', 'facts': {키: {...}}} — 코드 숫자만. 키 = 'tw:2330' · 'cus:854232:ALL' · 'dram' · 'tw_sum'."""
    facts, src = {}, None
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import ledger  # noqa
        base = ledger.root()
        if not base or not os.path.isdir(os.path.join(base, 'series')):
            raise RuntimeError('풀 없음')
        src = 'pool'
        for code, nm in TW.items():
            g = ledger.get_series([f'twse:rev_{code}', f'twse:ly_{code}'])
            cur, ly = g.get(f'twse:rev_{code}') or [], {r['date']: r['value'] for r in g.get(f'twse:ly_{code}') or []}
            if not cur:
                continue
            r = cur[-1]
            prev = cur[-2]['value'] if len(cur) > 1 else None
            facts[f'tw:{code}'] = {'name': f'{nm} 월매출', 'month': r['date'][:7], 'yoy': _pct(r['value'], ly.get(r['date'])),
                                   'mom': _pct(r['value'], prev), 'src': '대만 거래소 월매출 공시', 'unit': '전년 같은 달 대비 %'}
        g = ledger.get_series('twse:rev_watch_yoy').get('twse:rev_watch_yoy') or []
        if g:
            facts['tw_sum'] = {'name': '대만 AI·반도체 공급망 19사 월매출 합', 'month': g[-1]['date'][:7], 'yoy': g[-1]['value'], 'src': '대만 거래소 월매출 공시',
                               'unit': '전년 같은 달 대비 %'}
        for hs, cc in {(x[1], x[2]) for v in NODE_DATA.values() for x in v if x[0] == 'cus'}:
            sid = f'customs:{hs}:{cc}'
            g = ledger.get_series([sid, sid + ':kg'])
            d, w = g.get(sid) or [], {r['date']: r['value'] for r in g.get(sid + ':kg') or []}
            if not d:
                continue
            r = d[-1]
            dd = {x['date']: x['value'] for x in d}
            ly_key = f"{int(r['date'][:4]) - 1}{r['date'][4:]}"
            up = (r['value'] / w[r['date']]) if w.get(r['date']) else None
            up_ly = (dd.get(ly_key) / w[ly_key]) if dd.get(ly_key) and w.get(ly_key) else None
            facts[f'cus:{hs}:{cc}'] = {'name': f'한국 {HSN[hs]} 수출 {CNT.get(cc, cc)}', 'month': r['date'][:7], 'yoy': _pct(r['value'], dd.get(ly_key)),
                                       'kg_yoy': _pct(w.get(r['date']), w.get(ly_key)), 'unit_price_yoy': _pct(up, up_ly),
                                       'src': '관세청 품목별 국가별 수출', 'unit': '전년 같은 달 대비 % (금액·물량·kg당 값)'}
        try:
            sys.path.insert(0, os.path.join(hub, 'core', 'thesis'))
            import memory_srv  # noqa
            m = memory_srv.indicator()
            if m.get('now') is not None:  # DRAMeXchange — 공개 지면엔 방향만
                facts['dram'] = {'name': '서버 DDR5 RDIMM 현물', 'asof': m.get('asof'), 'dir_4w': m.get('dir'),
                                 'spot_vs_contract': (None if m.get('spot_contract') is None else ('계약가 위' if m['spot_contract'] >= 1 else '계약가 아래')),
                                 'src': 'DRAMeXchange 현물(방향만)', 'unit': '4주 방향'}
        except Exception as e:  # noqa: BLE001
            print('서버 메모리 현물 건너뜀:', type(e).__name__)
    except Exception as e:  # noqa: BLE001
        print('공동 풀 없음 — 공개 요약만:', type(e).__name__, str(e)[:60])
    try:  # 공개 요약(관세청 10일 단위 잠정치 — 반도체 전체)
        c = json.load(open(os.path.join(hub, 'core', 'data', 'datagokr_more', 'customs10.json'), encoding='utf-8')).get('semi') or {}
        if c.get('semi_yoy') is not None:
            facts['cus10:semi'] = {'name': f"한국 반도체 수출 {c.get('asof', '')} {c.get('period', '')} 잠정", 'month': c.get('asof'), 'yoy': c.get('semi_yoy'),
                                   'vs_prev_month_same_span': c.get('semi_vs_prev_month_same_span'), 'share': c.get('semi_share'),
                                   'src': '관세청 10일 단위 수출 잠정치', 'unit': '전년 같은 기간 대비 %'}
            src = src or 'public'
    except Exception:  # noqa: BLE001
        pass
    return {'src': src, 'facts': facts}


def node_data(node, S):
    F = S.get('facts') or {}
    out = []
    for x in NODE_DATA.get(node, []):
        k = {'tw': lambda: f'tw:{x[1]}', 'cus': lambda: f'cus:{x[1]}:{x[2]}', 'dram': lambda: 'dram', 'tw_sum': lambda: 'tw_sum'}[x[0]]()
        if k in F:
            out.append(dict(F[k], key=k))
    if node in ('memory', 'foundry', 'equip', 'chip') and 'cus10:semi' in F:
        out.append(dict(F['cus10:semi'], key='cus10:semi'))
    return out


def build(R, chains, days=21, at=None, hub=None):
    at = at or D.datetime.now(KST)
    C = R.get('companies') or {}
    cut = (at.date() - D.timedelta(days=days)).isoformat()
    # 체인: 단계 순서(위 = 수요 쪽) · 마디마다 회사
    order, members = {}, {}
    for ch in chains.get('chains') or []:
        for i, st in enumerate(ch.get('steps') or []):
            for nd in st.get('nodes') or []:
                order[f"{ch['id']}/{nd['id']}"] = (ch['id'], i, nd.get('short') or nd.get('name'))
    for t, h in (chains.get('home') or {}).items():
        if h:
            members.setdefault(h, []).append(t)

    def order_node(chain, node, step_delta):
        """바로 위·아래 단계의 마디들 중 숫자가 붙는 첫 마디 id."""
        k = f'{chain}/{node}'
        if k not in order:
            return None
        cid, i, _ = order[k]
        for kk, (c2, j, _) in order.items():
            if c2 == cid and j == i + step_delta and kk.split('/')[1] in NODE_DATA:
                return kk.split('/')[1]
        return None

    def neighbors(chain, node, step_delta):
        k = f'{chain}/{node}'
        if k not in order:
            return []
        cid, i, _ = order[k]
        out = []
        for kk, (c2, j, nm) in order.items():
            if c2 == cid and j == i + step_delta:
                out += [(t, nm) for t in members.get(kk, [])]
        return out

    S = semi_data(hub or os.path.normpath(os.path.join(HERE, '..', '..')))
    items = []
    for t, co in C.items():
        if co.get('status') != 'reported' or co.get('card') == 'code' or not co.get('call_date') or co['call_date'] < cut:
            continue
        claims = []
        for x in co.get('left') or []:
            if x.get('text'):
                claims.append({'kind': '남긴 말', 'eff': x.get('eff'), 'text': x['text']})
        for x in co.get('changed') or []:
            if x.get('text'):
                claims.append({'kind': {'up': '좋아진 말', 'risk': '새 위험', 'down': '약해진 말', 'gone': '사라진 말', 'new': '새 말'}.get(x.get('kind'), '달라진 말'), 'text': x['text']})
        for k, x in (co.get('bneck') or {}).items():
            if x and x.get('ko'):
                claims.append({'kind': {'sold_out': '매진', 'volume': '물량', 'capex': '설비투자', 'price': '가격', 'lta': '장기 계약'}.get(k, k), 'text': x['ko']})
        for g in co.get('guide') or []:
            if g.get('vs_prev') in ('올림', '내림'):
                claims.append({'kind': f"전망 {g['vs_prev']}", 'text': f"{g.get('item')} {g.get('value') or ''}".strip()})
        if not claims:
            continue
        ch, nd = co.get('chain'), co.get('node')

        def pick(pairs, n=6):
            seen, out = set(), []
            for tk, nm in pairs:
                if tk == t or tk in seen or tk not in C:
                    continue
                seen.add(tk)
                b = brief(C[tk], at.date().isoformat())
                b['node_name'] = nm
                out.append(b)
            return sorted(out, key=lambda b: (b.get('rank') or 999))[:n]
        sup = ch in SUPPLY
        cust = pick(neighbors(ch, nd, -1)) if ch else []   # 체인 위 단계(공급 체인이면 고객)
        supp = pick(neighbors(ch, nd, +1)) if ch else []   # 체인 아래 단계(공급 체인이면 공급처)
        peers = pick([(x, order.get(f'{ch}/{nd}', (0, 0, nd))[2]) for x in members.get(f'{ch}/{nd}', [])]) if ch else []
        linked = []
        for L in co.get('links') or []:
            if L.get('ticker') in C and L.get('conf') in ('confirmed', 'said'):
                b = brief(C[L['ticker']], at.date().isoformat())
                b.update(rel=L.get('rel'), why=L.get('line'), conf=L.get('conf'), said_at=L.get('at'))
                linked.append(b)
        # 앞으로 판가름 날 날짜(이웃 회사의 다음 발표, 오늘 뒤 60일 안)
        upcoming = sorted({(b['next_date'], b['t'], bool(b.get('next_est'))) for b in cust + supp + peers + linked if b.get('next_date') and b['next_date'] >= at.date().isoformat()
                           and b['next_date'] <= (at.date() + D.timedelta(days=60)).isoformat()})
        items.append({'t': t, 'ko': co.get('ko'), 'rank': co.get('mcap_rank'), 'call_date': co['call_date'], 'fq': co.get('fq'),
                      'chain': ch, 'node': nd, 'node_name': order.get(f'{ch}/{nd}', (0, 0, nd))[2] if ch else None,
                      'verdict': {'label': None, 'line': (co.get('verdict') or {}).get('line')},   # 판정 태그는 공개 파일에 싣지 않음(칸 이름만 남김)
                      'claims': claims[:6], 'supply_chain': sup,
                      'up': {'name': '고객 쪽(사는 쪽)' if sup else '체인 위 층', 'cos': cust},
                      'down': {'name': '공급 쪽(대는 쪽)' if sup else '체인 아래 층', 'cos': supp},
                      'peers': peers, 'linked': linked[:6],
                      'decide_dates': [{'date': d, 't': x, 'ko': (C.get(x) or {}).get('ko'), 'est': e or None} for d, x, e in upcoming[:8]],
                      'own_next': est_next(co, at.date().isoformat())[0],
                      # 이 회사 마디 + 바로 위·아래 마디의 반도체 숫자(대만 월매출·관세청 수출·메모리 현물) — 콜의 말과 맞대 보기
                      'data': {'own': node_data(nd, S) if ch == 'ai_infra' else [],
                               'up': node_data(order_node(ch, nd, -1), S) if ch == 'ai_infra' else [],
                               'down': node_data(order_node(ch, nd, +1), S) if ch == 'ai_infra' else []}, 'tenq': (co.get('tenq') or {}).get('line'), 'url': f'https://seoks.app/radar/v3/c/{t}.html#p5'})
    items.sort(key=lambda x: (x['rank'] or 999))
    return {'v': 1, 'built': at.isoformat(timespec='minutes'), 'days': days, 'n': len(items),
            'semi': {'src': S.get('src'), 'facts': S.get('facts'), 'about': '반도체 숫자 맞대 보기 — 대만 월매출·관세청 수출(금액·물량·kg당 값)·서버 메모리 현물(방향만). 회사의 말이 공급망 숫자와 같은 쪽인지 보는 재료'},
            'about': ('어닝콜 검증대 재료(core/radar/crosscheck.py, AI 0) — 콜에서 한 말마다 체인 위(up)·아래(down)·같은 마디(peers)·콜과 10-K에서 나온 거래선(linked, conf confirmed가 더 확실) 회사의 '
                      '지금 판정과 다음 발표일(next_est = 지난 발표+91일 어림). supply_chain이 참이면 up = 고객·down = 공급처. '
                      '맞음·아직·틀림 판단은 석코노미 편집장(RUN-weekly 3-1절). 인용 원문 없음'),
            'items': items}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pub', default='radar/index.html')
    ap.add_argument('--chains', default='core/radar/chains.json')
    ap.add_argument('--out', default='radar/crosscheck.json')
    ap.add_argument('--days', type=int, default=21)
    a = ap.parse_args()
    out = build(events.read_R(a.pub), json.load(open(a.chains, encoding='utf-8')), a.days, hub=os.path.normpath(os.path.join(HERE, '..', '..')))
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"어닝콜 검증대 재료 {out['n']}곳 → {a.out}")


if __name__ == '__main__':
    main()
