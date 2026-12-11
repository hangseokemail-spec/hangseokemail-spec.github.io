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
                              'label': v.get('label'), 'line': v.get('line'), 'call_date': co.get('call_date'), 'fq': co.get('fq'),
                              'next_date': nd, 'next_est': est or None, 'rank': co.get('mcap_rank')}.items() if x is not None}


def build(R, chains, days=21, at=None):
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
            if L.get('ticker') in C and L.get('conf') == 'confirmed':
                b = brief(C[L['ticker']], at.date().isoformat())
                b.update(rel=L.get('rel'), why=L.get('line'))
                linked.append(b)
        # 앞으로 판가름 날 날짜(이웃 회사의 다음 발표, 오늘 뒤 60일 안)
        upcoming = sorted({(b['next_date'], b['t'], bool(b.get('next_est'))) for b in cust + supp + peers + linked if b.get('next_date') and b['next_date'] >= at.date().isoformat()
                           and b['next_date'] <= (at.date() + D.timedelta(days=60)).isoformat()})
        items.append({'t': t, 'ko': co.get('ko'), 'rank': co.get('mcap_rank'), 'call_date': co['call_date'], 'fq': co.get('fq'),
                      'chain': ch, 'node': nd, 'node_name': order.get(f'{ch}/{nd}', (0, 0, nd))[2] if ch else None,
                      'verdict': {k: (co.get('verdict') or {}).get(k) for k in ('label', 'line')},
                      'claims': claims[:6], 'supply_chain': sup,
                      'up': {'name': '고객 쪽(사는 쪽)' if sup else '체인 위 층', 'cos': cust},
                      'down': {'name': '공급 쪽(대는 쪽)' if sup else '체인 아래 층', 'cos': supp},
                      'peers': peers, 'linked': linked[:6],
                      'decide_dates': [{'date': d, 't': x, 'ko': (C.get(x) or {}).get('ko'), 'est': e or None} for d, x, e in upcoming[:8]],
                      'own_next': est_next(co, at.date().isoformat())[0], 'tenq': (co.get('tenq') or {}).get('line'), 'url': f'https://seoks.app/radar/#{t}/call'})
    items.sort(key=lambda x: (x['rank'] or 999))
    return {'v': 1, 'built': at.isoformat(timespec='minutes'), 'days': days, 'n': len(items),
            'about': ('어닝콜 검증대 재료(core/radar/crosscheck.py, AI 0) — 콜에서 한 말마다 체인 위(up)·아래(down)·같은 마디(peers)·10-K 거래선(linked) 회사의 '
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
    out = build(events.read_R(a.pub), json.load(open(a.chains, encoding='utf-8')), a.days)
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"어닝콜 검증대 재료 {out['n']}곳 → {a.out}")


if __name__ == '__main__':
    main()
