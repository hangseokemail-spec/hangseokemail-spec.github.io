#!/usr/bin/env python3
"""공공데이터포털 키(DATA_GO_KR_KEY) 한 번 시험 — 어느 API가 이 키로 열리는지(12/8 석스님 "이미 신청했고 키도 있어").
키 값은 출력·로그 어디에도 남기지 않는다(응답 본문에서도 지움). 결과: --out JSON(이름·주소·HTTP·결과 코드·건수만)."""
import json, os, sys, urllib.parse, urllib.request, datetime as dt

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'core/ops/probe_datagokr_1208.json'
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
ym2 = (now.replace(day=1) - dt.timedelta(days=1)).strftime('%Y%m')
ym1 = (now.replace(day=1) - dt.timedelta(days=95)).strftime('%Y%m')
TESTS = [
    ('관세청 품목별 수출입실적(Itemtrade)', 'https://apis.data.go.kr/1220000/Itemtrade/getItemtradeList', {'strtYymm': ym1, 'endYymm': ym2, 'hsSgn': '8542'}),
    ('관세청 품목별 수출입실적(nitemtrade)', 'https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList', {'strtYymm': ym1, 'endYymm': ym2, 'hsSgn': '8542'}),
    ('관세청 품목별 국가별 수출입실적', 'https://apis.data.go.kr/1220000/nationitemtrade/getNationItemtradeList', {'strtYymm': ym1, 'endYymm': ym2, 'hsSgn': '8542'}),
    # 12/9 15:30 석스님 "확실하게 신청 했고 승인도 났음.. 잘못된 코드를 부여해서 부르고 있는건 아니야?" — data.go.kr 15100475 명세 그대로(필수 cntyCd 포함)·http·10자리 HS로 한 번씩
    ('관세청 nitemtrade(cntyCd=CN)', 'https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList', {'strtYymm': ym1, 'endYymm': ym2, 'cntyCd': 'CN', 'hsSgn': '8542'}),
    ('관세청 nitemtrade(http)', 'http://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList', {'strtYymm': ym1, 'endYymm': ym2, 'cntyCd': 'CN', 'hsSgn': '8542'}),
    ('관세청 nitemtrade(HS 10자리)', 'https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList', {'strtYymm': ym2, 'endYymm': ym2, 'cntyCd': 'CN', 'hsSgn': '8542321000'}),
    # 12/9 15:41 석스님 승인 8개 화면 — 남은 넷(명세 주소 data.go.kr 15094807·15043284·15157908, 파생은 서비스 이름 후보)
    ('금융위 지수시세 V2(주가지수)', 'https://apis.data.go.kr/1160100/GetMarketIndexInfoService_V2/getStockMarketIndex_V2', {'numOfRows': '1', 'resultType': 'json', 'idxNm': '코스피'}),
    ('금융위 지수시세 V2(파생지수)', 'https://apis.data.go.kr/1160100/GetMarketIndexInfoService_V2/getDerivationProductMarketIndex_V2', {'numOfRows': '3', 'resultType': 'json'}),
    ('금융위 주식배당 V2(배당정보)', 'https://apis.data.go.kr/1160100/GetStocDiviInfoService_V2/getDiviInfo_V2', {'numOfRows': '1', 'pageNo': '1', 'resultType': 'json'}),
    ('금융위 주식배당 V2(배당정보, _V2 없음)', 'https://apis.data.go.kr/1160100/GetStocDiviInfoService_V2/getDiviInfo', {'numOfRows': '1', 'pageNo': '1', 'resultType': 'json'}),
    ('관세청 수출 주요품목 10일 잠정치', 'https://apis.data.go.kr/1220000/prlstMmUtPrviExpAcrs/getPrlstMmUtPrviExpAcrsList', {'strtYymm': ym1, 'endYymm': ym2}),
    ('관세청 수출 주요품목 10일 잠정치(서비스 주소만)', 'https://apis.data.go.kr/1220000/prlstMmUtPrviExpAcrs', {'strtYymm': ym1, 'endYymm': ym2}),
    ('금융위 파생상품시세 V2(선물)', 'https://apis.data.go.kr/1160100/GetDerivativeProductInfoService_V2/getStockFuturesPriceInfo_V2', {'numOfRows': '1', 'resultType': 'json'}),
    ('금융위 파생상품시세 V2(옵션)', 'https://apis.data.go.kr/1160100/GetDerivativeProductInfoService_V2/getOptionsPriceInfo_V2', {'numOfRows': '1', 'resultType': 'json'}),
    ('관세청 국가별(nationtrade, 대조)', 'https://apis.data.go.kr/1220000/nationtrade/getNationtradeList', {'strtYymm': ym2, 'endYymm': ym2, 'cntyCd': 'CN'}),
    ('금융위 증권상품시세(ETF)', 'https://apis.data.go.kr/1160100/service/GetSecuritiesProductInfoService/getETFPriceInfo', {'numOfRows': '1', 'resultType': 'json'}),
    ('금융위 주식시세', 'https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/getStockPriceInfo', {'numOfRows': '1', 'resultType': 'json'}),
    ('금융위 증권상품시세 V2(ETF)', 'https://apis.data.go.kr/1160100/GetSecuritiesProductInfoService_V2/getETFPriceInfo', {'numOfRows': '1', 'resultType': 'json'}),
    ('금융위 증권상품시세 V2(ETF, _V2 오퍼)', 'https://apis.data.go.kr/1160100/GetSecuritiesProductInfoService_V2/getETFPriceInfo_V2', {'numOfRows': '1', 'resultType': 'json'}),
    ('금융위 주식시세 V2', 'https://apis.data.go.kr/1160100/GetStockSecuritiesInfoService_V2/getStockPriceInfo', {'numOfRows': '1', 'resultType': 'json'}),
    ('금융위 주식시세 V2(_V2 오퍼)', 'https://apis.data.go.kr/1160100/GetStockSecuritiesInfoService_V2/getStockPriceInfo_V2', {'numOfRows': '1', 'resultType': 'json'}),
    ('금융위 주식배당 V2', 'https://apis.data.go.kr/1160100/GetStocDiviInfoService_V2/getDiviInfo', {'numOfRows': '1', 'resultType': 'json'}),
    ('금융위 주식배당(대조군)', 'https://apis.data.go.kr/1160100/service/GetStocDiviInfoService/getDiviInfo', {'numOfRows': '1', 'resultType': 'json'}),
]
res = {'at': now.isoformat(timespec='minutes'), 'key_present': bool(KEY), 'period': [ym1, ym2], 'tests': []}
for name, base, params in TESTS:
    row = {'name': name, 'url': base}
    if not KEY:
        row['result'] = '키 없음'; res['tests'].append(row); continue
    q = urllib.parse.urlencode(params)
    url = f'{base}?serviceKey={urllib.parse.quote(KEY, safe="")}&{q}'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seoks-probe'}), timeout=20) as r:
            body = r.read(4000).decode('utf-8', 'replace'); row['http'] = r.status
    except urllib.error.HTTPError as e:
        body = e.read(2000).decode('utf-8', 'replace'); row['http'] = e.code
    except Exception as e:  # noqa: BLE001
        body = str(e); row['http'] = None
    body = body.replace(KEY, '***').replace(urllib.parse.quote(KEY, safe=''), '***')
    for tag in ('resultCode', 'returnReasonCode', 'returnAuthMsg', 'resultMsg', 'totalCount'):
        i = body.find(tag)
        if i >= 0: row[tag] = body[i:i + 80].split('<')[0 if body[i-1] != '<' else 1][:80]
    row['head'] = ' '.join(body.split())[:160]
    ok = row.get('http') == 200 and 'SERVICE_KEY_IS_NOT_REGISTERED' not in body and 'SERVICE ERROR' not in body
    row['result'] = '열림' if ok else ('신청 필요' if row.get('http') in (401, 403) or 'NOT_REGISTERED' in body else '확인 필요')
    res['tests'].append(row)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
print(json.dumps([[t['name'], t.get('http'), t['result']] for t in res['tests']], ensure_ascii=False))
