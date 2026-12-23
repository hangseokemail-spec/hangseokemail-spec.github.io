#!/usr/bin/env python3
"""RISE 2개(0176E0·495940) 그날 보유를 FunETF 공개 주소에서 받아 원장 집 파일로 (12/23 금융 프로젝트 — ETF 빈칸).

까닭: KB 사이트가 서버 IP를 받지 않아 RISE는 석스님 컴퓨터 파일(RISE-<날짜>.json)에만 기대 왔다. 컴퓨터가 꺼진 날
대신 쓸 길. 주소는 dot이 12/23 찾음: GET https://www.funetf.co.kr/api/public/product/view/etfpdf?itemId=<ISIN>&etfPdfYmd=YYYYMMDD
(로그인·머리글 없이 JSON 배열). 12/22 RISE 두 개는 FunETF 값이 KB 엑셀·석스님 컴퓨터 파일과 금액까지 같았다.
HANARO는 FunETF 날짜가 운용사 홈페이지와 하루 어긋나 쓰지 않는다(운용사 홈페이지 아침 수집이 채움).

규칙
- 그날 집 파일에 그 ETF가 이미 있으면(석스님 컴퓨터 파일) 건드리지 않는다(--force 빼고).
- 그날 표가 비었거나 바로 앞 거래일 표와 수량까지 똑같으면 '아직 안 올라옴'으로 보고 쓰지 않는다(날짜만 바꾼 옛 자료 금지).
- 이름은 영문(citmNm) 그대로 — us_changes가 영문 이름·티커로 미국 종목표와 맞춘다. rows=[[ISIN, 수량, 비중, 금액]], days 칸은 home_days.

  python3 funetf_rise.py --ledger <seoks-ledger> [--date YYYYMMDD] [--codes 0176E0,495940] [--force] [--dry]
"""
import argparse, datetime as dt, json, os, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_days  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
API = 'https://www.funetf.co.kr/api/public/product/view/etfpdf?itemId={isin}&etfPdfYmd={d}'
NAMES = {'0176E0': 'RISE 미국AI전력인프라액티브', '495940': 'RISE 미국AI테크액티브'}


def isin(code):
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


def prev_bday(d):
    x = dt.date(int(d[:4]), int(d[4:6]), int(d[6:])) - dt.timedelta(days=1)
    while x.weekday() >= 5:
        x -= dt.timedelta(days=1)
    return x.strftime('%Y%m%d')


def holdings_day(now):
    d = now.date() - (dt.timedelta(days=1) if now.hour < 16 else dt.timedelta(0))
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d.strftime('%Y%m%d')


def fetch(code, d, timeout=25):
    req = urllib.request.Request(API.format(isin=isin(code), d=d), headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        j = json.loads(r.read().decode('utf-8', 'replace') or '[]')
    return j if isinstance(j, list) else (j.get('data') or [] if isinstance(j, dict) else [])


def to_rows(arr):
    rows, names = [], {}
    for x in arr:
        k = str(x.get('grpItmNo') or x.get('ticker') or '').strip()
        if not k:
            continue
        q = x.get('icuStkc') or 0
        w = x.get('evP') or 0
        a = x.get('evAmt') or 0
        if not (q or w):
            continue
        rows.append([k, q, round(float(w), 4), int(a) if a else 0])
        nm = home_days.eng_name(x.get('citmNm') or x.get('ticker') or k)
        names[k] = nm
    return rows, names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--date', default='')
    ap.add_argument('--codes', default='0176E0,495940')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    d = (a.date or holdings_day(dt.datetime.now(KST))).replace('-', '')
    p = prev_bday(d)
    path = os.path.join(a.ledger, 'snap', 'etf', 'home', f'RISE-{d}.json')
    doc = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'house': 'RISE', 'date': d, 'etfs': {}}
    doc.setdefault('etfs', {})
    out = {'date': d, 'prev': p, 'done': {}, 'skip': {}}
    for code in [c.strip() for c in a.codes.split(',') if c.strip()]:
        have = (doc['etfs'].get(code) or {})
        if not a.force and ((have.get('days') or {}).get(d) or have.get('rows')) and have.get('via') != 'funetf':
            out['skip'][code] = '석스님 컴퓨터 파일 있음'
            continue
        try:
            cur = fetch(code, d)
        except Exception as e:
            out['skip'][code] = f'받기 실패({type(e).__name__})'
            continue
        rows, names = to_rows(cur)
        if not rows:
            out['skip'][code] = '그날 표 빔'
            continue
        try:
            prev_rows, _ = to_rows(fetch(code, p))
        except Exception:
            prev_rows = []
        if prev_rows and sorted((r[0], r[1]) for r in prev_rows) == sorted((r[0], r[1]) for r in rows):
            out['skip'][code] = f'{p} 표와 수량까지 같음 — 아직 안 올라온 것으로 봄'
            continue
        doc['etfs'][code] = {'name': NAMES.get(code, code), 'names': names, 'rows': rows, 'via': 'funetf',
                             'source_url': API.format(isin=isin(code), d=d)}
        out['done'][code] = len(rows)
    if out['done'] and not a.dry:
        home_days.add_days(doc, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    out['made_at'] = dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')
    if not a.dry:   # 무엇을 받고 왜 건너뛰었는지 남김(서버 로그는 밖에서 못 봄)
        sp = os.path.join(a.ledger, 'snap', 'etf', 'src_probe', f'funetf-{d}.json')
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        open(sp, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    main()
