#!/usr/bin/env python3
"""원장 snap/etf/home/<집>-<YYYYMMDD>.json에 us_changes가 읽는 `days` 칸을 붙인다 (12/21 금융 프로젝트 — 메모리·ETF 원천 빈칸).

까닭: 집 파일(석스님 컴퓨터 RISE 예약·rise_relay·gem_fill)은 ETF마다 `rows`([[키, 수량, 비중, 금액]])로 쓰는데,
etf-tracker pipeline/us_changes.py home_rows()는 `etfs[코드].days[YYYYMMDD]`만 읽는다. 그래서 12/3부터 RISE 집 파일이
한 번도 쓰이지 못하고 늘 'RISE 실패(URLError timed out)' → WiseReport(하루 늦음)였다(us_changes site_probe 12/3~12/22 전부).
여기서 `days = {date: rows}`를 덧붙인다(rows는 그대로 둠 — 다른 읽는 곳이 있어도 안 깨짐).

  python3 home_days.py --ledger <seoks-ledger 폴더> [--dry]   # 폴더 전체를 고침(바뀐 파일만 씀)
"""
import argparse, glob, json, os, re


def add_days(doc, fname=''):
    """doc을 고쳐 바뀌었으면 True. 날짜는 doc['date'] → 파일 이름 끝 8자리."""
    d = re.sub(r'\D', '', str(doc.get('date') or ''))[:8]
    if len(d) != 8:
        m = re.search(r'-(\d{8})\.json$', fname or '')
        d = m.group(1) if m else ''
    if len(d) != 8:
        return False
    changed = False
    for e in (doc.get('etfs') or {}).values():
        if not isinstance(e, dict):
            continue
        rows = e.get('rows')
        if not rows:
            continue
        days = e.get('days') if isinstance(e.get('days'), dict) else {}
        if days.get(d) != rows:
            days[d] = rows
            e['days'] = days
            changed = True
    return changed


def fix_dir(ledger, dry=False):
    out = []
    for f in sorted(glob.glob(os.path.join(ledger, 'snap', 'etf', 'home', '*-*.json'))):
        try:
            doc = json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if add_days(doc, f):
            out.append(os.path.basename(f))
            if not dry:
                open(f, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    got = fix_dir(a.ledger, a.dry)
    print(json.dumps({'ok': True, 'days_added': got}, ensure_ascii=False))
