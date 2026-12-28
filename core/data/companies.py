#!/usr/bin/env python3
"""공동 데이터 풀 — 미국 상장사 기본 정보(회사 이름·업종·나라·시총·PER·EPS·매출·순이익·이익률·ROE·성장률·직원·실적일·소개)와 한글 이름.

석스님 2026-12-08 21:22 "데이터 풀에 정리 잘해놔" — 13F 30곳 재구축 때 받은 종목 기본 정보를 앱마다 따로 받지 않게 한 곳에.
원천: 구루 13F 앱 수집기(guru13f `pipeline/map_prices.py companies` — Finviz 공개 종목 쪽, 키 없음, 1.2초 간격)가 쌓은
      `pipeline/company_cache.json` + 한글 이름 guru13f `data/names_ko.json`. 이 파일은 그것을 정리해 허브에 작은 표로 둔다(새로 받지 않음).
두는 곳: core/data/companies/us_profile.json — 표 한 장(cols + rows), 값은 숫자로 풀어 둠(시총·매출·순이익 = 백만 달러, 비율 = %).
갱신: 서버 작업 companies-pool(일 10:40 + guru13f 캐시가 바뀌면) — guru13f를 받아 build.

읽는 법(앱):
    import sys; sys.path.insert(0, '<허브>/core/data'); import companies
    companies.get(['AAPL', 'MU'])      # {티커: {name, sector, industry, mcap, pe, ..., asof}}
    companies.name_ko('MU')             # '마이크론' (없으면 None)
손으로:
    python3 core/data/companies.py build --cache <guru13f>/pipeline/company_cache.json --names <guru13f>/data/names_ko.json
    python3 core/data/companies.py status
주의: 실적 숫자는 받은 날(asof) 기준이라 최신 실적 판정용이 아니다 — 최신 값은 TOP100 표(top100-fund)·실적 레이더·series:sec를 쓴다.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'companies', 'us_profile.json')
KST = dt.timezone(dt.timedelta(hours=9))
COLS = ['t', 'name', 'name_ko', 'what_ko', 'sector', 'industry', 'industry_ko', 'country', 'etf', 'index',
        'mcap', 'sales', 'income', 'pe', 'fpe', 'eps', 'eps_next_y', 'eps_yoy', 'sales_yoy', 'pm', 'roe', 'div_yield',
        'employees', 'earnings', 'desc_ko', 'desc_en', 'asof']
SECTOR_KO = {'Technology': '기술', 'Healthcare': '헬스케어', 'Financial': '금융', 'Consumer Cyclical': '경기소비재',
             'Consumer Defensive': '필수소비재', 'Industrials': '산업재', 'Energy': '에너지', 'Utilities': '유틸리티',
             'Real Estate': '부동산', 'Communication Services': '통신', 'Basic Materials': '소재'}
_MULT = {'K': 1e-3, 'M': 1, 'B': 1e3, 'T': 1e6}   # → 백만 달러


def _money(v):
    m = re.fullmatch(r'\s*(-?[\d.]+)\s*([KMBT])?\s*', str(v or ''))
    return round(float(m.group(1)) * _MULT.get(m.group(2) or 'M', 1), 2) if m else None


def _num(v):
    try:
        return round(float(str(v).replace(',', '').replace('%', '').strip()), 4)
    except (TypeError, ValueError):
        return None


def _divy(v):
    m = re.search(r'\(([-\d.]+)%\)', str(v or ''))
    return float(m.group(1)) if m else None


def build(cache_p, names_p=None, desc_cut=300):
    cache = json.load(open(cache_p, encoding='utf-8'))
    names = {}
    if names_p and os.path.exists(names_p):
        for r in json.load(open(names_p, encoding='utf-8')):
            names[r['k']] = (r.get('ko'), r.get('what'))
    rows = []
    for c in sorted(cache, key=lambda r: r['k']):
        if c.get('status') != 'ok':
            continue
        t = c['k']
        ko, what = names.get(t, (None, None))
        d = (c.get('desc_en') or '').strip()
        if len(d) > desc_cut:
            d = d[:desc_cut - 1].rsplit(' ', 1)[0].rstrip(',;:') + '…'
        rows.append([t, c.get('name'), ko, what, SECTOR_KO.get(c.get('sector'), c.get('sector')), c.get('industry'), c.get('ind_ko'),
                     c.get('country'), {'true': True, 'false': False}.get(str(c.get('etf')).lower()), c.get('index') if c.get('index') not in ('-', '') else None,
                     _money(c.get('mcap')), _money(c.get('sales')), _money(c.get('income')), _num(c.get('pe')), _num(c.get('fpe')),
                     _num(c.get('eps')), _num(c.get('eps_next_y')), _num(c.get('eps_yoy')), _num(c.get('sales_yoy')), _num(c.get('pm')),
                     _num(c.get('roe')), _divy(c.get('div')), _num(c.get('employees')), c.get('earnings') if c.get('earnings') not in ('-', '') else None,
                     c.get('ko') or None, d or None, c.get('fetched')])
    asofs = sorted(r[-1] for r in rows if r[-1])
    doc = {'_설명': '미국 상장사 기본 정보 표(공동 데이터 풀) — 읽기 core/data/companies.py get()·name_ko(). 시총·매출·순이익 = 백만 달러, 비율 = %. '
                  '받은 날(asof)마다 다름 — 최신 실적 판정용 아님.',
           'updated': dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00'),
           'src': 'Finviz 공개 종목 쪽(구루 13F 수집기 guru13f pipeline/map_prices.py companies, 키 없음) + 한글 이름 guru13f data/names_ko.json',
           'asof_range': [asofs[0], asofs[-1]] if asofs else None,
           'n': len(rows), 'n_name_ko': sum(1 for r in rows if r[2]), 'n_desc_ko': sum(1 for r in rows if r[24]),
           'cols': COLS, 'rows': rows}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('{' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}:{json.dumps(v, ensure_ascii=False, separators=(",", ":"))}'
                                  for k, v in doc.items() if k != 'rows'))
        f.write(',\n"rows":[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n]}\n')
    print(f'기업 정보 표 {len(rows)}곳 · 한글 이름 {doc["n_name_ko"]} · 한글 소개 {doc["n_desc_ko"]} · 받은 날 {doc["asof_range"]} → {OUT}')
    return doc


_CACHE = None


def _load():
    global _CACHE
    if _CACHE is None:
        d = json.load(open(OUT, encoding='utf-8'))
        _CACHE = {r[0]: dict(zip(d['cols'], r)) for r in d['rows']}
        # 웹에만 있는 글 칸(제미나이 일감, 출처 주소 붙은 줄만 — core/tools/fill_gaps.py web)은 빈 칸에만 합침
        try:
            wf = json.load(open(os.path.join(HERE, 'companies', 'web_facts.json'), encoding='utf-8')).get('facts') or {}
        except Exception:  # noqa: BLE001
            wf = {}
        for t, f in wf.items():
            row = _CACHE.get(t)
            if row is None:
                continue
            for k in ('name_ko', 'what_ko', 'desc_ko', 'sector'):
                if f.get(k) and not row.get(k):
                    row[k] = f[k]
                    row.setdefault('web_src', f.get('sources'))
    return _CACHE


def _key(t):
    return str(t).upper().replace('.', '-')


def get(tickers):
    """{티커: 정보 dict} — 없는 티커는 빠짐. BRK.B·BRK-B 둘 다 받음."""
    m = _load()
    return {t: m[_key(t)] for t in tickers if _key(t) in m}


def name_ko(t):
    r = _load().get(_key(t))
    return r.get('name_ko') if r else None


def status():
    d = json.load(open(OUT, encoding='utf-8'))
    print({k: d[k] for k in ('updated', 'n', 'n_name_ko', 'n_desc_ko', 'asof_range')})


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['build', 'status'])
    ap.add_argument('--cache')
    ap.add_argument('--names')
    a = ap.parse_args()
    if a.what == 'build':
        if not a.cache or not os.path.exists(a.cache):
            sys.exit('캐시 파일이 없음: ' + str(a.cache))
        build(a.cache, a.names)
    else:
        status()
