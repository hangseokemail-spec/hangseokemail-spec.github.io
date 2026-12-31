#!/usr/bin/env python3
"""실적 레이더 — 한국 회사 분기 숫자: OpenDART(1순위) + 네이버 증권(대조·대신).

석스님 12/19 20:38 "삼성전자는 dart에서 받으면 됨 … 네이버 증권에도 있을 꺼고 … 우리나라 기업은 다 거기 있음".
레이더에 있는 한국 회사(티커 꼬리 .KS·.KQ, 또는 아래 KR_ADR처럼 미국 ADR로 올라 있는 한국 회사)를 모두 같은 길로 받는다.
새 한국 회사가 레이더에 들어오면 꼬리(.KS·.KQ)만으로 저절로 대상이 되고, 고유번호(corp_code)는 DART corpCode 목록에서 찾는다.

받는 것(한 회사 최근 6분기, 연결 재무제표 CFS — 없으면 별도 OFS)
  OpenDART fnlttSinglAcntAll(단일회사 전체 재무제표): 1분기(11013)·반기(11012)·3분기(11014)·사업(11011)보고서
  → 손익은 분기 3개월 값(사업보고서 4분기 = 연간 − 3분기 누적), 설비투자(유형자산 취득)는 누적 차이로 분기 값.
  네이버 증권 모바일 분기 재무(억 원): 같은 분기 매출·영업이익을 맞대어 1% 넘게 다르면 check에 적음. DART가 막히면 네이버 숫자만이라도 씀(src 'naver').
쓰는 곳: core/radar/kr_fin.json {at, by: {티커: {ccy:'KRW', src, q:[{end, revenue, gross_profit, op_income, net_income, eps_diluted, capex, filed}], check}}}
  금액은 원 단위. gen.py(레이더 3판)가 이 파일이 있으면 그 회사를 '숫자 대기'가 아닌 보통 회사 페이지로 만든다(출처 'DART 정기보고서').
키: DART_API_KEY(서버 비밀값, 이름만). 키·응답 원문은 어디에도 쓰지 않는다.

  python3 core/radar/kr_fin.py --hub . [--only 005930.KS,SKHY] [--sleep 0.6]
  python3 core/radar/kr_fin.py selftest
"""
import argparse, datetime as D, io, json, os, re, sys, time, urllib.parse, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join('core', 'radar', 'kr_fin.json')
KST = D.timezone(D.timedelta(hours=9))
API = 'https://opendart.fss.or.kr/api'
NAVER = 'https://m.stock.naver.com/api/stock/{code}/finance/quarter'
KR_ADR = {'SKHY': '000660'}            # 레이더 티커 → 한국 종목코드(미국 ADR로 올라 있는 한국 회사)
KNOWN = {'005930': '00126380', '000660': '00164779'}   # 종목코드 → DART 고유번호(목록을 못 받을 때)
REPRT = [('11013', 3), ('11012', 6), ('11014', 9), ('11011', 12)]   # 보고서 코드, 누적 개월
IDS = {
    'revenue': (['ifrs-full_Revenue', 'ifrs_Revenue'], ['매출액', '수익(매출액)', '영업수익', '매출']),
    'gross_profit': (['ifrs-full_GrossProfit', 'ifrs_GrossProfit'], ['매출총이익']),
    'op_income': (['dart_OperatingIncomeLoss'], ['영업이익', '영업이익(손실)']),
    'net_income': (['ifrs-full_ProfitLoss', 'ifrs_ProfitLoss'], ['당기순이익', '분기순이익', '반기순이익', '당기순이익(손실)']),
    'eps_diluted': (['ifrs-full_DilutedEarningsLossPerShare', 'ifrs_DilutedEarningsLossPerShare'], ['희석주당이익', '희석주당순이익']),
    'eps_basic': (['ifrs-full_BasicEarningsLossPerShare', 'ifrs_BasicEarningsLossPerShare'], ['기본주당이익', '기본주당순이익']),
    'capex': (['ifrs-full_PurchaseOfPropertyPlantAndEquipment'], ['유형자산의 취득', '유형자산 취득', '유형자산의취득']),
}


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def http(url, raw=False):
    req = urllib.request.Request(url, headers={'User-Agent': 'SeoksResearch kr-fin'})
    with urllib.request.urlopen(req, timeout=40) as r:
        b = r.read()
    return b if raw else json.loads(b.decode('utf-8'))


def amt(s):
    """'1,234' · '-1,234' · '(1,234)' · '' → 숫자."""
    if s is None:
        return None
    s = str(s).strip().replace(',', '')
    neg = s.startswith('(') and s.endswith(')')
    s = s.strip('()')
    if s in ('', '-'):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v


def kr_tickers(hub):
    sys.path.insert(0, HERE)
    import events
    R = events.read_R(os.path.join(hub, 'radar', 'index.html'))
    out = {}
    for t in (R.get('companies') or {}):
        m = re.match(r'^(\d{6})\.(KS|KQ)$', t)
        if m:
            out[t] = m.group(1)
        elif t in KR_ADR:
            out[t] = KR_ADR[t]
    return out


def corp_codes(key, cache):
    """DART corpCode.xml(zip) → {종목코드: 고유번호}. 하루 한 번만 받음."""
    c = jl(cache, {}) or {}
    if c.get('day') == D.date.today().isoformat() and c.get('map'):
        return c['map']
    try:
        z = zipfile.ZipFile(io.BytesIO(http(f'{API}/corpCode.xml?crtfc_key={key}', raw=True)))
        x = z.read(z.namelist()[0]).decode('utf-8', 'ignore')
        m = {}
        for blk in re.findall(r'<list>(.*?)</list>', x, re.S):
            sc = re.search(r'<stock_code>\s*(\d{6})\s*</stock_code>', blk)
            cc = re.search(r'<corp_code>\s*(\d{8})\s*</corp_code>', blk)
            if sc and cc:
                m[sc.group(1)] = cc.group(1)
        if m:
            os.makedirs(os.path.dirname(cache) or '.', exist_ok=True)
            json.dump({'day': D.date.today().isoformat(), 'map': m}, open(cache, 'w'))
            return m
    except Exception as e:  # noqa: BLE001 — 목록을 못 받으면 아는 번호만
        print('DART 고유번호 목록 못 받음:', type(e).__name__)
    return dict(c.get('map') or {}, **KNOWN)


def pick(rows, k):
    ids, names = IDS[k]
    sj = ('CF',) if k == 'capex' else ('IS', 'CIS')
    for r in rows:
        if r.get('sj_div') in sj and r.get('account_id') in ids:
            return r
    for r in rows:
        nm = re.sub(r'\s+', '', r.get('account_nm') or '')
        if r.get('sj_div') in sj and any(nm == re.sub(r'\s+', '', n) for n in names):
            return r
    return None


def dart_report(key, corp, year, rc):
    for fs in ('CFS', 'OFS'):
        q = urllib.parse.urlencode({'crtfc_key': key, 'corp_code': corp, 'bsns_year': year, 'reprt_code': rc, 'fs_div': fs})
        d = http(f'{API}/fnlttSinglAcntAll.json?{q}')
        if d.get('status') == '000' and d.get('list'):
            return d['list'], fs
        if d.get('status') not in ('013',):   # 013 = 자료 없음 → 별도로 한 번 더, 그 밖의 오류는 멈춤
            return None, d.get('status')
    return None, '013'


def parse_report(rows, months):
    """한 보고서 → {칸: (3개월 값, 누적 값)} — 사업보고서(12개월)는 3개월 값을 비워 둠(4분기는 차이로)."""
    out = {}
    for k in IDS:
        r = pick(rows, k)
        if not r:
            continue
        if k == 'capex':   # 현금흐름표는 누적만
            out[k] = (None, amt(r.get('thstrm_amount')))
        elif months == 12:
            out[k] = (None, amt(r.get('thstrm_amount')))
        elif months == 3:
            v = amt(r.get('thstrm_amount'))
            out[k] = (v, v)
        else:
            out[k] = (amt(r.get('thstrm_amount')), amt(r.get('thstrm_add_amount')))
    return out


def quarters_from(reps):
    """{(연도, 누적개월): parse_report} → 분기 줄. 3개월 값이 없으면 누적 차이로."""
    q = []
    for (y, m), cur in sorted(reps.items()):
        prev = reps.get((y, m - 3)) if m > 3 else {}
        row = {'end': f'{y}-{m:02d}-{30 if m in (6, 9) else 31}'}
        for k, (v3, cum) in cur.items():
            v = v3
            if v is None and cum is not None and k not in ('eps_diluted', 'eps_basic'):
                pc = (prev or {}).get(k, (None, None))[1] if m > 3 else 0
                v = None if pc is None else cum - pc
            if v is None and k in ('eps_diluted', 'eps_basic') and cum is not None and m == 12:
                pc = (prev or {}).get(k, (None, None))[1]
                v = None if pc is None else round(cum - pc, 2)   # 주당이익 4분기는 근사(연간 − 3분기 누적)
            if v is not None:
                row[k] = v
        if row.get('eps_diluted') is None and row.get('eps_basic') is not None:
            row['eps_diluted'] = row['eps_basic']
        row.pop('eps_basic', None)
        if len(row) > 1:
            q.append(row)
    return q


def dart_one(key, corp, years):
    reps = {}
    for y in years:
        for rc, m in REPRT:
            rows, st = dart_report(key, corp, y, rc)
            if rows:
                reps[(y, m)] = parse_report(rows, m)
            time.sleep(0.3)
    return quarters_from(reps)


def naver_one(code):
    """네이버 증권 모바일 분기 재무(억 원) → [{end, revenue, op_income, net_income}] — 실적 확정 분기만."""
    d = http(NAVER.format(code=code))
    fi = d.get('financeInfo') or d
    heads = [h for h in (fi.get('trTitleList') or []) if (h.get('isConsensus') or 'N') == 'N']
    rows = {re.sub(r'\s+', '', r.get('title') or ''): r for r in (fi.get('rowList') or [])}
    want = {'revenue': '매출액', 'op_income': '영업이익', 'net_income': '당기순이익'}
    out = []
    for h in heads:
        k = h.get('key') or re.sub(r'\D', '', h.get('title') or '')
        if len(k) < 6:
            continue
        y, m = int(k[:4]), int(k[4:6])
        row = {'end': f'{y}-{m:02d}-{30 if m in (6, 9) else 31}'}
        for f, nm in want.items():
            col = ((rows.get(nm) or {}).get('columns') or {}).get(k) or {}
            v = amt(col.get('value'))
            if v is not None:
                row[f] = v * 1e8
        if len(row) > 1:
            out.append(row)
    return out


def cross(dq, nq):
    """DART와 네이버 같은 분기 매출·영업이익이 1% 넘게 다르면 적음."""
    nb = {r['end']: r for r in nq}
    bad = []
    for r in dq:
        n = nb.get(r['end'])
        for k in ('revenue', 'op_income'):
            if n and r.get(k) and n.get(k) and abs(n[k] / r[k] - 1) > 0.01:
                bad.append({'end': r['end'], 'k': k, 'dart': r[k], 'naver': n[k]})
    return {'n': sum(1 for r in dq if r['end'] in nb), 'diff': bad}


def run(a):
    hub = os.path.abspath(a.hub)
    p = os.path.join(hub, OUT)
    book = jl(p, {}) or {}
    by = book.setdefault('by', {})
    tks = kr_tickers(hub)
    if a.only:
        want = {x.strip().upper() for x in a.only.split(',')}
        tks = {t: c for t, c in tks.items() if t.upper() in want}
    key = os.environ.get('DART_API_KEY', '')
    cc = corp_codes(key, os.path.join(a.state or '/tmp', 'dart_corp.json')) if key else dict(KNOWN)
    y = D.date.today().year
    ok = 0
    for t, code in sorted(tks.items()):
        dq, nq, src = [], [], ''
        if key and cc.get(code):
            try:
                dq = dart_one(key, cc[code], [y - 2, y - 1, y])[-6:]
                src = 'dart' if dq else ''
            except Exception as e:  # noqa: BLE001
                print(t, 'DART 못 받음:', type(e).__name__, str(e)[:80])
        try:
            nq = naver_one(code)
        except Exception as e:  # noqa: BLE001
            print(t, '네이버 못 받음:', type(e).__name__, str(e)[:80])
        if not dq and nq:   # DART가 막히면 네이버 숫자로(매출·영업이익·순이익만)
            dq, src = nq[-6:], 'naver'
        if dq:
            by[t] = {'ccy': 'KRW', 'src': src, 'code': code, 'q': sorted(dq, key=lambda r: r['end'], reverse=True),
                     'check': cross(dq, nq) if src == 'dart' and nq else None, 'at': D.datetime.now(KST).isoformat(timespec='minutes')}
            ok += 1
            print(t, src, len(dq), '분기', '· 네이버 대조', (by[t]['check'] or {}).get('n'), '분기, 다름', len((by[t]['check'] or {}).get('diff') or []))
        time.sleep(a.sleep)
    if not ok:   # 12/25: 한 곳도 못 받으면 파일 시각을 새로 찍지 않음
        print(f'한국 회사 0/{len(tks)}곳 — 파일 그대로')
        return 1
    book.update(at=D.datetime.now(KST).isoformat(timespec='minutes'),
                source='OpenDART 정기보고서(연결) 1순위 · 네이버 증권 분기 재무 대조·대신 — 한국 회사 분기 손익(원)',
                note='core/radar/kr_fin.py → core/radar/v3/gen.py. 키는 서버 비밀값 DART_API_KEY(이름만).')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(book, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
    print(f'한국 회사 {ok}/{len(tks)}곳')
    return 0 if ok else 1


def selftest():
    assert amt('1,234') == 1234 and amt('(1,234)') == -1234 and amt('-') is None and amt('-5') == -5
    mk = lambda acc, nm, a, b='', sj='IS': {'sj_div': sj, 'account_id': acc, 'account_nm': nm, 'thstrm_amount': a, 'thstrm_add_amount': b}
    reps = {
        (2026, 3): parse_report([mk('ifrs-full_Revenue', '매출액', '790'), mk('dart_OperatingIncomeLoss', '영업이익', '60'),
                                 mk('ifrs-full_PurchaseOfPropertyPlantAndEquipment', '유형자산의 취득', '(100)', '', 'CF')], 3),
        (2026, 6): parse_report([mk('ifrs-full_Revenue', '매출액', '740', '1,530'), mk('dart_OperatingIncomeLoss', '영업이익', '45', '105'),
                                 mk('x', '유형자산의 취득', '(250)', '', 'CF')], 6),
        (2026, 9): parse_report([mk('ifrs-full_Revenue', '매출액', '860', '2,390'), mk('dart_OperatingIncomeLoss', '영업이익', '120', '225')], 9),
        (2025, 12): parse_report([mk('ifrs-full_Revenue', '매출액', '3,000')], 12),
        (2025, 9): parse_report([mk('ifrs-full_Revenue', '매출액', '700', '2,100')], 9),
    }
    q = {r['end']: r for r in quarters_from(reps)}
    assert q['2026-03-31']['revenue'] == 790 and q['2026-06-30']['revenue'] == 740 and q['2026-09-30']['op_income'] == 120, q
    assert q['2025-12-31']['revenue'] == 900, q          # 4분기 = 연간 − 3분기 누적
    assert q['2026-06-30']['capex'] == -150, q            # 누적 차이(부호 그대로 — gen이 절댓값)
    c = cross([{'end': '2026-09-30', 'revenue': 100.0}], [{'end': '2026-09-30', 'revenue': 103.0}])
    assert c['n'] == 1 and c['diff'][0]['k'] == 'revenue'
    print('selftest ok')
    return 0


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--only', default='')
    ap.add_argument('--state', default='')
    ap.add_argument('--sleep', type=float, default=0.6)
    return run(ap.parse_args())


if __name__ == '__main__':
    sys.exit(main())
