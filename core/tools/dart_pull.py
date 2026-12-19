#!/usr/bin/env python3
"""OpenDART 공시 받기 — 삼성전자(005930.KS) 등 한국 상장사 실적 자료를 seoks-ledger filings/에 둔다.
(2026-12-19 O-top100-1219갱신 — 석스님 '삼성은 DART로'. 키 DART_API_KEY는 서버 비밀값에만 있고 여기엔 쓰지 않는다.)

  python3 core/tools/dart_pull.py --out filings --since 2026-09-01            # 기본: 삼성전자
  python3 core/tools/dart_pull.py --out filings --corp 00126380:005930.KS --since 2026-09-01
  python3 core/tools/dart_pull.py selftest

받는 것: 정기보고서(분기·반기·사업보고서, pblntf_ty=A) + 거래소공시 중 '영업(잠정)실적'(공정공시, 실적 발표) 원문 텍스트.
저장: <out>/<티커>/<접수일>-<접수번호>-<보고서 이름>/doc.txt, 이미 받은 접수번호는 건너뜀.
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import zipfile

KST = dt.timezone(dt.timedelta(hours=9))
API = 'https://opendart.fss.or.kr/api'
DEFAULT = ['00126380:005930.KS']          # 삼성전자 고유번호
WANT_I = re.compile(r'영업\(잠정\)실적|잠정\s*실적|실적\s*발표|IR')


def http(url, raw=False):
    req = urllib.request.Request(url, headers={'User-Agent': 'SeoksResearch dart-pull'})
    with urllib.request.urlopen(req, timeout=40) as r:
        b = r.read()
    return b if raw else json.loads(b.decode('utf-8'))


def to_text(xml_bytes):
    s = xml_bytes.decode('utf-8', 'ignore')
    s = re.sub(r'(?is)<(script|style).*?</\1>', ' ', s)
    s = re.sub(r'(?i)</(p|tr|div|li|title|section[^>]*|table)>', '\n', s)
    s = re.sub(r'(?i)</t[dh]>', ' | ', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = s.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    s = re.sub(r'[ \t\u3000]+', ' ', s)
    return re.sub(r'\n\s*\n+', '\n', s).strip()


def wanted(ty, name):
    return ty == 'A' or (ty == 'I' and bool(WANT_I.search(name or '')))


def list_reports(key, corp, bgn, end, ty):
    q = urllib.parse.urlencode({'crtfc_key': key, 'corp_code': corp, 'bgn_de': bgn, 'end_de': end,
                                'pblntf_ty': ty, 'page_count': 100})
    j = http(f'{API}/list.json?{q}')
    if j.get('status') not in ('000', '013'):      # 013 = 조회된 데이터 없음
        raise RuntimeError(f"DART list {j.get('status')} {j.get('message')}")
    return j.get('list', [])


def pull(key, corp, tk, out, since):
    bgn = since.replace('-', '')
    end = dt.datetime.now(KST).strftime('%Y%m%d')
    have = set()
    base = os.path.join(out, tk)
    if os.path.isdir(base):
        for d in os.listdir(base):
            m = re.match(r'\d{4}-\d{2}-\d{2}-(\d{14})-', d)
            if m:
                have.add(m.group(1))
    n = 0
    for ty in ('A', 'I'):
        for it in list_reports(key, corp, bgn, end, ty):
            rc, name = it.get('rcept_no', ''), it.get('report_nm', '').strip()
            if rc in have or not wanted(ty, name):
                continue
            q = urllib.parse.urlencode({'crtfc_key': key, 'rcept_no': rc})
            try:
                z = zipfile.ZipFile(io.BytesIO(http(f'{API}/document.xml?{q}', raw=True)))
            except Exception as e:  # noqa: BLE001
                print(f'  {tk} {rc} {name} 실패 {type(e).__name__}')
                continue
            txt = '\n\n'.join(to_text(z.read(x)) for x in z.namelist() if x.lower().endswith(('.xml', '.html', '.htm')))
            d = it.get('rcept_dt', '')
            day = f'{d[:4]}-{d[4:6]}-{d[6:8]}'
            safe = re.sub(r'[^0-9A-Za-z가-힣._-]+', '_', name)[:60]
            folder = os.path.join(base, f'{day}-{rc}-{safe}')
            os.makedirs(folder, exist_ok=True)
            open(os.path.join(folder, 'doc.txt'), 'w', encoding='utf-8').write(
                f'{name}\n접수일 {day} · 접수번호 {rc} · 출처 OpenDART\n\n{txt}')
            print(f'  {tk} {day} {name} {len(txt)}자')
            n += 1
    return n


def selftest():
    assert to_text('<p>매출 <b>79조</b></p><tr><td>a</td><td>b</td></tr>'.encode()).startswith('매출 79조')
    assert wanted('A', '분기보고서 (2026.09)') and wanted('I', '연결재무제표기준영업(잠정)실적(공정공시)')
    assert not wanted('I', '주식매입선택권행사')
    print('dart_pull selftest 통과')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--since', default='2026-09-01')
    ap.add_argument('--corp', action='append', help='고유번호:티커 (여러 번)')
    a = ap.parse_args()
    key = os.environ.get('DART_API_KEY', '')
    if not key:
        print('DART_API_KEY 없음 — 서버에서만 돈다')
        return 1
    total = 0
    for spec in (a.corp or DEFAULT):
        corp, tk = spec.split(':')
        try:
            total += pull(key, corp, tk, a.out, a.since)
        except Exception as e:  # noqa: BLE001
            print(f'{tk} 실패 {type(e).__name__}: {e}')
    print(f'새 공시 {total}건')
    return 0


if __name__ == '__main__':
    sys.exit(main())
