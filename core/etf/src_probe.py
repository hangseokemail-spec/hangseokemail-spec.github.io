#!/usr/bin/env python3
"""ETF 그날 보유(PDF) 원천 두드려 보기 — 서버에서 한 번씩 (12/22 석스님 "api, mcp 자료들 뒤져보고..방법을 찾아").

RISE 2개(0176E0·495940)는 KB 사이트가 서버 IP를 받지 않고, HANARO 2개(461340·0219Z0)는 저녁에 홈페이지가 전날 날짜만 준다.
운용사 사이트 말고 그날 PDF를 주는 곳(거래소·예탁원·코스콤·정보 사이트)을 하나씩 두드려 응답 모양만 적는다.
결과는 비공개 원장 snap/etf/src_probe/<시각>.json (보유 내용이 들어 있을 수 있어 공개 허브엔 안 씀). 키 없음.
  python3 src_probe.py --ledger <seoks-ledger> [--date YYYYMMDD]
"""
import argparse, datetime as dt, json, os, re, ssl, urllib.parse, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
CODES = ['0176E0', '495940', '461340', '0219Z0']
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def isin(code):
    """KR7 + 단축코드 + 00 + 검사 숫자."""
    body = 'KR7' + code + '00'
    digits = ''.join(str(int(c, 36)) for c in body)
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 0:
            n *= 2
            n = n // 10 + n % 10
        total += n
    return body + str((10 - total % 10) % 10)


def fetch(url, data=None, headers=None, timeout=20):
    h = {'User-Agent': UA, 'Accept': '*/*', 'Accept-Language': 'ko-KR,ko;q=0.9'}
    h.update(headers or {})
    body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
    req = urllib.request.Request(url, data=body, headers=h)
    t0 = dt.datetime.now()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
            raw = r.read(400000)
            return {'status': r.status, 'ms': int((dt.datetime.now() - t0).total_seconds() * 1000), 'len': len(raw), 'text': raw.decode('utf-8', 'replace')}
    except urllib.error.HTTPError as e:
        return {'status': e.code, 'ms': int((dt.datetime.now() - t0).total_seconds() * 1000), 'err': str(e)[:120], 'text': e.read(3000).decode('utf-8', 'replace') if e.fp else ''}
    except Exception as e:
        return {'status': None, 'ms': int((dt.datetime.now() - t0).total_seconds() * 1000), 'err': (type(e).__name__ + ' ' + str(getattr(e, 'reason', '') or e))[:160]}


def sniff(t):
    t = t or ''
    us = re.findall(r'US[0-9A-Z]{9}\d', t)
    dates = sorted(set(re.findall(r'20\d{2}[./-]?\d{2}[./-]?\d{2}', t)))[-6:]
    return {'us_isin_n': len(set(us)), 'us_isin_head': sorted(set(us))[:5], 'dates_seen': dates, 'head': t[:400]}


def candidates(code, d):
    i = isin(code)
    dd = f'{d[:4]}-{d[4:6]}-{d[6:]}'
    krx_form = {'bld': 'dbms/MDC/STAT/standard/MDCSTAT05001', 'locale': 'ko_KR', 'tboxisuCd_finder_secuprodisu1_0': code,
                'isuCd': i, 'isuCd2': i, 'codeNmisuCd_finder_secuprodisu1_0': '', 'param1isuCd_finder_secuprodisu1_0': '',
                'trdDd': d, 'share': '1', 'money': '1', 'csvxls_isNo': 'false'}
    krx_h = {'Referer': 'http://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd?menuId=MDC0201030108', 'X-Requested-With': 'XMLHttpRequest'}
    return [
        ('krx_mdcstat05001', 'http://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd', krx_form, krx_h),
        ('krx_mdcstat05001_https', 'https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd', krx_form, krx_h),
        ('funetf_view', f'https://www.funetf.co.kr/product/etf/view/{i}', None, None),
        ('etfcheck_item', f'https://www.etfcheck.co.kr/mobile/etpitem/{code}/compose', None, None),
        ('naver_m_etf', f'https://m.stock.naver.com/api/stock/{code}/etfAnalysis', None, None),
        ('naver_integration', f'https://m.stock.naver.com/api/stock/{code}/integration', None, None),
        ('fnguide_etf', f'https://comp.fnguide.com/SVO2/ASP/etf_snapshot.asp?pGB=1&gicode=A{code}', None, None),
        ('seibro_etf', 'https://seibro.or.kr/websquare/control.jsp?w2xPath=/IPORTAL/user/etf/BIP_CNTS06030V.xml&menuNo=174', None, None),
        ('kbam_cf_host', f'https://www.riseetf.co.kr/api/products/etfs/44K3/holdings?base_dt={d}' if code == '0176E0' else '', None, None),
        ('hanaro_api_d', {'461340': f'https://www.hanaroetf.com/api/v1/fund/63DB8E39AFF3482D/get-fund-holdings-list?baseDate={dd.replace("-", ".")}',
                          '0219Z0': f'https://www.hanaroetf.com/api/v1/fund/3DF9E0B3B0C74485/get-fund-holdings-list?baseDate={dd.replace("-", ".")}'}.get(code, ''), None, None),
        ('hanaro_page', {'461340': 'https://www.hanaroetf.com/fund/63DB8E39AFF3482D', '0219Z0': 'https://www.hanaroetf.com/fund/3DF9E0B3B0C74485'}.get(code, ''), None, None),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--date')
    a = ap.parse_args()
    now = dt.datetime.now(KST)
    d = a.date or now.strftime('%Y%m%d')
    out = {'made_at': now.strftime('%Y-%m-%d %H:%M KST'), 'date': d, 'codes': {}}
    for code in CODES:
        res = {'isin': isin(code)}
        for name, url, data, h in candidates(code, d):
            if not url:
                continue
            r = fetch(url, data, h)
            t = r.pop('text', '')
            r.update(sniff(t))
            if name.startswith('hanaro_page'):
                m = re.search(r'data-target="maxBaseDate"\s+value="([\d.]+)"', t)
                r['maxBaseDate'] = m.group(1) if m else None
            res[name] = r
        out['codes'][code] = res
    od = os.path.join(a.ledger, 'snap', 'etf', 'src_probe')
    os.makedirs(od, exist_ok=True)
    f = os.path.join(od, now.strftime('%Y%m%d-%H%M') + '.json')
    json.dump(out, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({c: {k: (v.get('status'), v.get('us_isin_n')) for k, v in r.items() if isinstance(v, dict)} for c, r in out['codes'].items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()
