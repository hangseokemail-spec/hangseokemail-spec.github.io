#!/usr/bin/env python3
"""회사가 콜이나 보도자료에서 말한 다음 분기 전망 → core/data/fin_next.json. 레이더 카드(비공개 장부 radar/cards_api)가 이미 뽑아 둔 숫자만 읽는다. AI를 부르지 않는다.

  python3 core/data/fin_next.py --hub . --ledger <seoks-ledger>

- by[티커]: fq(분기), at(말한 날), rev, gm, om, eps는 [낮은 값, 높은 값](매출은 백만 달러, 이익률은 %), 원문 인용은 비공개 장부의 카드에만 있다. act는 같은 카드에 적힌 방금 끝난 분기의 실제 값(전망과 같은 잣대라 견줄 때 이것을 쓴다)
- 회사가 준 것만 적고 비운 것은 비워 둔다. 한 해 전망만 준 회사는 fy에 따로 두고 다음 분기 값으로 바꾸지 않는다
- log: 지난 전망과 뒤에 나온 실제. [티커, 분기, 잣대, 낮은 값, 높은 값, 실제]. 카드가 새로 생길 때마다 저절로 늘어난다
"""
import argparse, collections, glob, json, os, re, sys, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fin  # noqa: E402
NAME = {'revenue': 'rev', 'gross_margin': 'gm', 'op_margin': 'om', 'eps': 'eps'}
SC = {'USD_B': 1000, 'USD_M': 1, 'USD': 1, '%': 1}
Q = re.compile(r'^FY(\d{4})Q([1-4])$')
LIM = {'gm': (-50, 100), 'om': (-300, 95), 'eps': (-200, 2000), 'rev': (1, 1e6)}


def nextq(s):
    m = Q.match(s or '')
    return m and (f'FY{int(m[1]) + 1}Q1' if m[2] == '4' else f'FY{m[1]}Q{int(m[2]) + 1}')


def val(x, k):
    lo, hi = x.get('lo'), x.get('hi')
    if k in ('gm', 'om') and x.get('unit') != '%' or k == 'eps' and x.get('unit') != 'USD' or k == 'rev' and x.get('unit') not in ('USD_B', 'USD_M'):
        return None
    if not isinstance(lo, (int, float)) or not isinstance(hi, (int, float)) or lo > hi:
        return None
    a = [round(v * SC[x['unit']], 3) for v in (lo, hi)]
    return a if LIM[k][0] <= a[0] and a[1] <= LIM[k][1] else None


def act(card):
    """그 카드의 사실 가운데 방금 끝난 분기의 실제 값. 같은 잣대가 둘이면(회계 기준과 조정) 전망과 같은 조정 쪽은 모르므로 둘 다 두고 비운다"""
    o = collections.defaultdict(set)
    for f in card.get('facts') or []:
        k = NAME.get(f.get('metric'))
        if k and f.get('kind') == 'num' and f.get('period') == card.get('fiscal_q') and isinstance(f.get('value'), (int, float)) and f.get('unit') in SC:
            if (k in ('gm', 'om')) == (f['unit'] == '%') and (k == 'eps') == (f['unit'] == 'USD'):
                o[k].add(round(f['value'] * SC[f['unit']], 3))
    return {k: next(iter(v)) for k, v in o.items() if len(v) == 1}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--ledger', required=True)
    a = ap.parse_args()
    C = collections.defaultdict(list)
    for p in sorted(glob.glob(os.path.join(a.ledger, 'radar', 'cards_api', '20*.json'))):
        try:
            c = json.load(open(p, encoding='utf-8'))
        except ValueError:
            continue
        if Q.match(c.get('fiscal_q') or ''):
            C[c['ticker']].append(c)
    F = json.load(open(os.path.join(a.hub, 'core/data/fin.json'), encoding='utf-8'))['by']
    by, log = {}, []
    for t, L in sorted(C.items()):
        L.sort(key=lambda c: c['call_date'])
        done = {c['fiscal_q']: act(c) for c in L}
        for c in L:
            n, o, fy = nextq(c['fiscal_q']), {}, {}
            for g in c.get('guide') or []:
                k = NAME.get(g.get('metric'))
                v = k and val(g, k)
                if not v:
                    continue
                if g.get('period') == n and k not in o:
                    o[k] = v
                elif g.get('period') == n[:6] and k not in fy:
                    fy[k] = v
            for k in ('rev', 'gm', 'om', 'eps'):
                if k in o and k in done.get(n, {}):
                    log.append([t, n, k, *o[k], done[n][k]])
        r = F.get(t)
        late = r and r['end'] > c['call_date'] or (dt.date.today() - fin.D(c['call_date'])).days > 130      # 그 전망의 분기가 이미 끝나 발표됐으면 내린다
        if (o or fy) and not late:
            by[t] = {'fq': n, 'at': c['call_date'], **o, **({'act': {k: v for k, v in done[c['fiscal_q']].items()}} if done[c['fiscal_q']] else {}), **({'fy': {'fq': n[:6], **fy}} if fy else {})}
    path = os.path.join(a.hub, 'core/data/fin_next.json')
    try:
        old = json.load(open(path, encoding='utf-8'))
    except OSError:
        old = {}
    hit = collections.Counter((k, 'in' if lo <= v <= hi else 'up' if v > hi else 'dn') for _, _, k, lo, hi, v in log)
    if old.get('by') != by or old.get('log') != log:
        fin.save(path, {'at': dt.datetime.now(fin.KST).isoformat(timespec='minutes'), 'src': '레이더 카드의 전망', 'log': log, 'by': by})
    print(f'다음 분기 전망 {sum(any(k in x for k in ("rev", "gm", "om", "eps")) for x in by.values())}곳(이익률을 말한 곳 {sum("gm" in x or "om" in x for x in by.values())}), 한 해 전망만 {sum(not any(k in x for k in ("rev", "gm", "om", "eps")) for x in by.values())}곳. 지난 전망과 실제 {len(log)}건 {dict(hit)}')


if __name__ == '__main__':
    main()
