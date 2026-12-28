#!/usr/bin/env python3
"""변화 18개에서 돈을 버는 자리와 회사. 회사 이름으로 변화를 찾을 수 있게 잇는다(core/future/MOTTO.md).

    python3 core/future/firms.py check <firms.json> [--draft]     # 모양 검사. 틀리면 1. --draft는 변화 18개를 다 안 채워도 된다
    python3 core/future/firms.py of <티커> --ledger <seoks-ledger>  # 그 회사가 걸린 변화와 자리
    python3 core/future/firms.py list --ledger <seoks-ledger>       # 후보로 올릴 회사: 변화가 '관심 없음'이 아니고 밀려나는 자리가 아닌 곳

회사 고르기는 AI가 하고(계정 B와 아스트라가 따로, 페이블이 합침) 코드는 모양과 출처만 지킨다. 원본은 비공개 장부 future/firms.json.
매수 추천이 아니다. 후보로 올릴 뿐이고 살지는 계좌 협의체가 따로 정한다."""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROLE = ('주인', '공급', '밀려남')          # 그 자리의 값을 쥔 곳 · 그 자리에 물건이나 서비스를 대는 곳 · 변화가 오면 돈을 잃는 곳
DAY = re.compile(r'20\d\d-\d\d(-\d\d)?$')


def read(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def pieces():
    return {p['id']: p for p in read(os.path.join(HERE, 'map.json'))['pieces']}


def check(d, draft=False):
    """틀린 곳 목록. 비면 맞는 모양이다"""
    P, bad = pieces(), []
    got = (d or {}).get('pieces') or {}
    bad += [f'{i}: 변화 지도에 없는 이름' for i in got if i not in P]
    if not draft:
        bad += [f'{i}: 빠짐' for i in P if i not in got]
    for i, x in got.items():
        seats = x.get('seats') or []
        if not seats and not x.get('none'):
            bad.append(f'{i}: 자리가 없으면 none에 이유를 적는다')
        for s in seats:
            w = f"{i} · {s.get('seat')}"
            bad += [f'{w}: {k} 빔' for k in ('seat', 'how', 'keep') if not s.get(k)]
            if not s.get('firms'):
                bad.append(f'{w}: 회사가 없음')
            for f in s.get('firms') or []:
                v = f"{w} · {f.get('t')}"
                if not re.fullmatch(r'[A-Z]{1,5}(-[A-Z])?|\d{6}|\d{4}', str(f.get('t') or '')) or not f.get('name'):
                    bad.append(f'{v}: 티커나 이름이 이상함')
                if f.get('role') not in ROLE:
                    bad.append(f"{v}: role은 {' · '.join(ROLE)}")
                n = f.get('share')
                if n is not None and not (isinstance(n, (int, float)) and not isinstance(n, bool) and 0 <= n <= 100 and DAY.match(str(f.get('share_at') or ''))):
                    bad.append(f'{v}: share는 0~100이고 share_at(날짜)이 있어야 한다')
                if not f.get('src') or not all(str(u).startswith('https://') for u in f['src']):
                    bad.append(f'{v}: 출처 주소가 없음')
                if not f.get('against'):
                    bad.append(f'{v}: 반대 근거가 없음')
    return bad


def of(L, t):
    """[{id, piece 변화 이름, kind, seat, role, share, against}]. 가장 많이 걸린 자리부터"""
    P, out = pieces(), []
    for i, x in ((read(os.path.join(L, 'future', 'firms.json')) or {}).get('pieces') or {}).items():
        for s in x.get('seats') or []:
            for f in s['firms']:
                if f['t'] == t and i in P:
                    out.append({'id': i, 'piece': P[i]['name'], 'kind': P[i]['kind'], 'verdict': P[i]['verdict'], 'seat': s['seat'], **{k: f.get(k) for k in ('role', 'share', 'share_at', 'against')}})
    return sorted(out, key=lambda r: -(r['share'] or 0))


def names(L):
    """{티커: 걸린 변화들}. 관심이 없는 변화와 밀려나는 자리는 뺀다"""
    d, out = (read(os.path.join(L, 'future', 'firms.json')) or {}).get('pieces') or {}, {}
    for t in sorted({f['t'] for x in d.values() for s in x.get('seats') or [] for f in s['firms']}):
        r = [x for x in of(L, t) if x['role'] != '밀려남' and x['kind'] != '관심이 없는 것']
        if r:
            out[t] = r
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('cmd', choices=('check', 'of', 'list'))
    a.add_argument('what', nargs='?')
    a.add_argument('--ledger')
    a.add_argument('--draft', action='store_true')
    x = a.parse_args()
    if x.cmd == 'check':
        bad = check(read(x.what), x.draft)
        print('\n'.join(bad) or '모양 맞음')
        sys.exit(bool(bad))
    print(json.dumps(of(x.ledger, x.what) if x.cmd == 'of' else names(x.ledger), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
