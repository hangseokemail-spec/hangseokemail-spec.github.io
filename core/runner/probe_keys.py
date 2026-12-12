#!/usr/bin/env python3
"""한국은행 ECOS·공공데이터포털 키 시험 — O-hq-키확인(2026-12-03, 선생님 05:16 "한국은행 키 넣었음. 공공데이터포탈이랑 한국은행이랑 확인해줘").

서버에서 한 번 돈다(jobs.json probe-keys-1203, 예비 probe-keys-1203-retry). 키 이름·상태 코드·결과 코드·메시지·건수·필드 이름만
core/ops/probe_keys_1203.json 에 적는다. 키 값·응답 본문은 적지 않는다(메시지에 키가 섞여 오면 지운다).

- 한국은행 ECOS: 이름 후보 NAMES_ECOS 중 들어 있는 것 → KeyStatisticList(100대 통계) + StatisticSearch 둘
  (731Y001 원/달러 매매기준율 일별 최근 한 달, 722Y001 기준금리 월별 최근 반년).
- 공공데이터포털: DATA_GO_KR_KEY → 금융위원회 증권상품시세 getETFPriceInfo·getETFPriceInfo_V2를 키 두 방식
  (디코딩 키를 인코딩해 넣기 / 받은 그대로 넣기)으로, 같은 키로 관세청 품목별 수출입(이미 활용신청된 것)도 한 번 —
  키 자체가 안 되는지, 새 API 활용신청만 아직인지 가른다.
--retry: 지난 결과에서 안 된 쪽만 다시(둘 다 됐으면 아무것도 안 함).
--only eia: 미국 에너지정보청(EIA) 키만 시험해 같은 파일 eia 칸에 덧붙임(O-hq-EIA, 12/3 선생님 05:41 "eia 키 오케이").
  이름 EIA_API_KEY(없으면 EIA_KEY) → api.eia.gov v2 petroleum/stoc/wstk WCESTUS1 주간 최근 5개 — HTTP 코드·건수·최근 주만.
--dg-only(O-hq-키확인-재시험 — 12/3 06:15 선생님 승인 여섯: 증권상품·주식시세·지수시세·주식배당·파생상품시세·관세청, 12/3 05:46 선생님 "공공데이터 다시 넣음"): 공공데이터만 — 증권상품시세 getETFPriceInfo(V2 뺌)와
  금융위원회 주식시세정보 getStockPriceInfo(활용신청 따로)를 키 두 방식(+ 키 안에 공백이 있으면 공백 뺀 방식)으로.
  결과는 data_go_kr 칸만 덮어쓰고 history에 한 줄. --skip-if-ok면 이미 '됨'일 때 건너뜀(1시간 뒤 예비).
"""
import argparse
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

NAMES_ECOS = ['ECOS_API_KEY', 'BOK_API_KEY', 'ECOS_KEY', 'BOK_KEY', 'ECOS_AUTH_KEY', 'BOK_ECOS_KEY',
              'BANK_OF_KOREA_KEY', 'KOREA_BANK_KEY', 'ECOS']
ALLOWED = ('https://ecos.bok.or.kr/api/', 'https://apis.data.go.kr/', 'http://apis.data.go.kr/', 'https://api.eia.gov/')
NAMES_EIA = ['EIA_API_KEY', 'EIA_KEY']
SECRET_VALS = []


def kst_now():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def scrub(s):
    s = str(s or '')
    for v in SECRET_VALS:
        if v and len(v) > 6:
            s = s.replace(v, '<키>').replace(urllib.parse.quote(v, safe=''), '<키>')
    return s[:200]


def get(url, again=True):
    if not url.startswith(ALLOWED):
        raise ValueError('허용되지 않은 주소')
    req = urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'seoks-probe/1'})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            code, body = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, body = e.code, e.read()
    except Exception as e:  # 연결 실패 — 종류 이름만(한 번 더)
        if again:
            time.sleep(3)
            return get(url, again=False)
        return {'http': None, 'error': type(e).__name__, 'sec': round(time.time() - t0, 2)}, None, ''
    text = body.decode('utf-8', 'replace')
    try:
        j = json.loads(text)
    except Exception:
        j = None
    return {'http': code, 'sec': round(time.time() - t0, 2)}, j, text


# ───────── 한국은행 ECOS ─────────
def ecos_err(j, text):
    if isinstance(j, dict) and 'RESULT' in j:
        r = j['RESULT'] or {}
        return {'code': r.get('CODE'), 'message': scrub(r.get('MESSAGE'))}
    if j is None and text:
        return {'code': None, 'message': scrub(text.strip()[:120])}
    return None


def ecos(key):
    out = {}
    info, j, text = get(f'https://ecos.bok.or.kr/api/KeyStatisticList/{key}/json/kr/1/10')
    e = ecos_err(j, text)
    if e:
        info.update(e, ok=False)
    else:
        blk = (j or {}).get('KeyStatisticList') or {}
        rows = blk.get('row') or []
        info.update(ok=bool(rows), total=blk.get('list_total_count'), rows=len(rows),
                    first=(rows[0].get('KEYSTAT_NAME') if rows else None),
                    first_value=(rows[0].get('DATA_VALUE') if rows else None),
                    fields=sorted(rows[0].keys()) if rows else [])
    out['KeyStatisticList'] = info
    now = kst_now()
    tests = [('731Y001_원달러_일별', '731Y001', 'D', (now - dt.timedelta(days=35)).strftime('%Y%m%d'),
              now.strftime('%Y%m%d'), '0000001'),
             ('722Y001_기준금리_월별', '722Y001', 'M', (now - dt.timedelta(days=190)).strftime('%Y%m'),
              now.strftime('%Y%m'), '0101000')]
    for name, stat, cyc, s, t, item in tests:
        info, j, text = get(f'https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/1/60/{stat}/{cyc}/{s}/{t}/{item}')
        e = ecos_err(j, text)
        if e:
            info.update(e, ok=False)
        else:
            blk = (j or {}).get('StatisticSearch') or {}
            rows = blk.get('row') or []
            info.update(ok=bool(rows), rows=len(rows), item=(rows[-1].get('ITEM_NAME1') if rows else None),
                        last_time=(rows[-1].get('TIME') if rows else None),
                        last_value=(rows[-1].get('DATA_VALUE') if rows else None),
                        fields=sorted(rows[0].keys()) if rows else [])
        out[name] = info
    return out


# ───────── 공공데이터포털 ─────────
def dg_parse(info, j, text):
    hdr, body = {}, {}
    if isinstance(j, dict) and 'OpenAPI_ServiceResponse' in j:  # 게이트웨이 오류(JSON)
        h = (j['OpenAPI_ServiceResponse'] or {}).get('cmmMsgHeader') or {}
        for tag in ('errMsg', 'returnAuthMsg', 'returnReasonCode'):
            if h.get(tag) is not None:
                info[tag] = scrub(h.get(tag))
        info['ok'] = False
        return info
    if isinstance(j, dict):
        resp = j.get('response') or {}
        hdr, body = resp.get('header') or {}, resp.get('body') or {}
    if hdr:
        items = ((body.get('items') or {}).get('item')) if isinstance(body.get('items'), dict) else None
        if isinstance(items, dict):
            items = [items]
        items = items or []
        info.update(resultCode=hdr.get('resultCode'), resultMsg=scrub(hdr.get('resultMsg')),
                    totalCount=body.get('totalCount'), rows=len(items),
                    fields=sorted(items[0].keys()) if items else [],
                    basDt=(items[0].get('basDt') if items else None))
    else:  # 게이트웨이 오류는 XML(OpenAPI_ServiceResponse)이나 평문
        t = text or ''
        for tag in ('returnAuthMsg', 'returnReasonCode', 'errMsg', 'resultCode', 'resultMsg'):
            a, b = t.find(f'<{tag}>'), t.find(f'</{tag}>')
            if a >= 0 and b > a:
                info[tag] = scrub(t[a + len(tag) + 2:b])
        if not any(k in info for k in ('returnAuthMsg', 'resultCode', 'errMsg')):
            info['text'] = scrub(t.strip()[:120])
    info['ok'] = info.get('resultCode') == '00' and (info.get('rows') or 0) > 0
    return info


def shape(v):
    """키 모양만(값 없음): 길이·글자 종류 — 잘못 붙여 넣었는지 가르기."""
    import string
    b64 = set(string.ascii_letters + string.digits + '+/=')
    return {'len': len(v), 'inner_space': any(c.isspace() for c in v), 'non_ascii': sum(ord(c) > 127 for c in v),
            'hex_only': all(c in string.hexdigits for c in v), 'base64_only': all(c in b64 for c in v),
            'ends_eq': v.endswith('='), 'has_percent': '%' in v, 'quote_chars': sum(c in '"\'' for c in v),
            'expect': '공공데이터포털 일반 인증키는 보통 64자 16진수(새 형식) 또는 88~100자 base64(Decoding, ==로 끝남)'}


def datagokr(v):
    forms = [('디코딩키를 인코딩해 넣음', urllib.parse.quote(urllib.parse.unquote(v), safe='')),
             ('받은 그대로 넣음', v)]
    if forms[0][1] == forms[1][1] or any(c.isspace() or ord(c) > 127 for c in v):
        forms = forms[:1]  # 같거나, 주소에 그대로 못 넣는 글자(공백·한글)가 있으면 한 방식만
    out = {}
    base = 'https://apis.data.go.kr/1160100/service/GetSecuritiesProductInfoService/'
    for op in ('getETFPriceInfo', 'getETFPriceInfo_V2'):
        for label, k in forms:
            info, j, text = get(f'{base}{op}?serviceKey={k}&resultType=json&numOfRows=5&pageNo=1')
            out[f'증권상품시세_{op}_{label}'] = dg_parse(info, j, text)
    # 같은 키로 이미 쓰던 관세청 API — 키 자체가 되는지 가르기
    k = forms[0][1]
    info, j, text = get('https://apis.data.go.kr/1220000/Itemtrade/getItemtradeList?serviceKey=' + k
                        + '&strtYymm=202509&endYymm=202509&hsSgn=8542')
    t = text or ''
    if isinstance(j, dict):
        dg_parse(info, j, text)
    elif '<resultCode>' in t:
        a = t.find('<resultCode>') + 12
        info['resultCode'] = t[a:t.find('</resultCode>')]
        b = t.find('<resultMsg>')
        if b >= 0:
            info['resultMsg'] = scrub(t[b + 11:t.find('</resultMsg>')])
        info['ok'] = info['resultCode'] == '00'
    else:
        dg_parse(info, j, text)
    out['관세청_수출입_비교'] = info
    return out


def dg_forms(v):
    forms = [('디코딩키를 인코딩해 넣음', urllib.parse.quote(urllib.parse.unquote(v), safe='')),
             ('받은 그대로 넣음', v)]
    if any(c.isspace() or ord(c) > 127 for c in v):
        forms = forms[:1]
        nv = ''.join(c for c in v if not c.isspace())
        forms.append(('공백 뺀 키를 인코딩해 넣음', urllib.parse.quote(urllib.parse.unquote(nv), safe='')))
    elif forms[0][1] == forms[1][1]:
        forms = forms[:1]
    return forms


def datagokr_retry(v):
    out = {}
    # 12/8 21:30 A 실행기: 새 판 주소(/service 없이 <서비스>_V2 — 주식배당 V2가 되는 것과 같은 꼴)를 먼저 본다.
    # 옛 /service 길만 보면 활용신청이 승인돼도 '안 됨'으로 남아 dg-key-retry가 끝나지 않음
    # 12/12 주간 자료 점검: V2 서비스는 오퍼레이션 이름도 끝에 _V2가 붙는다(getETFPriceInfo_V2 — feed_krx_etf.py·kr_stocks.py와 같게).
    #   _V2 없는 이름은 서비스가 있어도 늘 NO_OPENAPI_SERVICE라 열려도 '안 됨'으로 남던 것을 바로잡음(21번 연속 실패의 까닭)
    tests = [('증권상품시세V2_getETFPriceInfo',
              'https://apis.data.go.kr/1160100/GetSecuritiesProductInfoService_V2/getETFPriceInfo_V2'
              '?resultType=json&numOfRows=5&pageNo=1&serviceKey='),
             ('주식시세정보V2_getStockPriceInfo',
              'https://apis.data.go.kr/1160100/GetStockSecuritiesInfoService_V2/getStockPriceInfo_V2'
              '?resultType=json&numOfRows=5&pageNo=1&likeSrtnCd=005930&serviceKey='),
             ('지수시세정보V2_getStockMarketIndex',
              'https://apis.data.go.kr/1160100/GetMarketIndexInfoService_V2/getStockMarketIndex_V2'
              '?resultType=json&numOfRows=5&pageNo=1&idxNm=%EC%BD%94%EC%8A%A4%ED%94%BC&serviceKey='),
             ('파생상품시세정보V2_getStockFuturesPriceInfo',
              'https://apis.data.go.kr/1160100/GetDerivativeProductInfoService_V2/getStockFuturesPriceInfo_V2'
              '?resultType=json&numOfRows=5&pageNo=1&serviceKey='),
             ('증권상품시세_getETFPriceInfo',
              'https://apis.data.go.kr/1160100/service/GetSecuritiesProductInfoService/getETFPriceInfo'
              '?resultType=json&numOfRows=5&pageNo=1&serviceKey='),
             ('주식시세정보_getStockPriceInfo',
              'https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/getStockPriceInfo'
              '?resultType=json&numOfRows=5&pageNo=1&likeSrtnCd=005930&serviceKey='),
             ('지수시세정보_getStockMarketIndex',
              'https://apis.data.go.kr/1160100/service/GetMarketIndexInfoService/getStockMarketIndex'
              '?resultType=json&numOfRows=5&pageNo=1&idxNm=%EC%BD%94%EC%8A%A4%ED%94%BC&serviceKey='),
             ('주식배당정보_getDiviInfo_V2',
              'https://apis.data.go.kr/1160100/GetStocDiviInfoService_V2/getDiviInfo_V2'
              '?resultType=json&numOfRows=5&pageNo=1&serviceKey='),
             ('파생상품시세정보_getStockFuturesPriceInfo',
              'https://apis.data.go.kr/1160100/service/GetDerivativeProductInfoService/getStockFuturesPriceInfo'
              '?resultType=json&numOfRows=5&pageNo=1&serviceKey='),
             ('파생상품시세정보_getOptionsPriceInfo',
              'https://apis.data.go.kr/1160100/service/GetDerivativeProductInfoService/getOptionsPriceInfo'
              '?resultType=json&numOfRows=5&pageNo=1&serviceKey='),
             ('관세청_수출입_비교(12/2 승인)',
              'https://apis.data.go.kr/1220000/Itemtrade/getItemtradeList?strtYymm=202509&endYymm=202509&hsSgn=8542&serviceKey=')]
    for name, url in tests:
        for label, k in dg_forms(v):
            info, j, text = get(url + k)
            t = text or ''
            if name.startswith('관세청') and not isinstance(j, dict) and '<resultCode>' in t:
                info['resultCode'] = t[t.find('<resultCode>') + 12:t.find('</resultCode>')]
                info['ok'] = info['resultCode'] == '00'
            else:
                info = dg_parse(info, j, text)
            if name.startswith('주식') and info.get('fields'):
                f = info['fields']
                info['adjusted_field'] = [x for x in f if 'adj' in x.lower() or '수정' in x]
                info['dividend_note'] = ('수정주가 칸 있음' if info['adjusted_field'] else
                                         '수정주가 칸 없음 — clpr는 배당·분할 미반영 원가격(백업은 가격 대조·빈칸 메우기용, 수익률 계산엔 배당 보정 따로)')
            out[f'{name}_{label}'] = info
            time.sleep(0.5)
    return out


def verdict_dg_retry(r):
    t = r.get('tests') or {}
    if not r.get('present'):
        return {'etf': '안 됨 — 서버 비밀값 DATA_GO_KR_KEY 없음', 'stock': '안 됨 — 키 없음'}
    res = {}
    for key, pre in (('etf', '증권상품시세'), ('stock', '주식시세정보')):
        sub = {k: v for k, v in t.items() if k.startswith(pre)}
        good = [k for k, v in sub.items() if v.get('ok')]
        if good:
            res[key] = '됨 — ' + good[0] + f" (건수 {sub[good[0]].get('totalCount')}, 기준일 {sub[good[0]].get('basDt')})"
            continue
        msgs = sorted({str(v.get('errMsg') or v.get('returnAuthMsg') or v.get('resultMsg') or v.get('error') or v.get('http')) for v in sub.values()})
        if any('NOT_REGISTERED' in m for m in msgs):
            why = 'SERVICE_KEY_IS_NOT_REGISTERED(등록 안 된 키 — 승인 반영 대기 또는 이 API 활용신청 안 됨)'
        elif any('NO_OPENAPI' in m for m in msgs):
            why = 'NO_OPENAPI_SERVICE(주소·서비스 없음)'
        else:
            why = ' / '.join(msgs)
        res[key] = '안 됨 — ' + why
    return res


def run_dg_only(out_path, skip_if_ok):
    prev = {}
    if os.path.exists(out_path):
        try:
            prev = json.load(open(out_path, encoding='utf-8'))
        except Exception:
            prev = {}
    if skip_if_ok and str((prev.get('data_go_kr') or {}).get('verdict', '')).startswith('됨'):
        print('공공데이터: 이미 됨 — 건너뜀')
        return
    v = (os.environ.get('DATA_GO_KR_KEY') or '').strip()
    r = {'present': bool(v), 'order': 'O-hq-키확인-재시험', 'at': kst_now().strftime('%Y-%m-%d %H:%M KST')}
    if v:
        SECRET_VALS.extend([v, urllib.parse.unquote(v), ''.join(c for c in v if not c.isspace())])
        r['key_shape'] = shape(v)
        r['tests'] = datagokr_retry(v)
    vv = verdict_dg_retry(r)
    r['verdict_etf'], r['verdict_stock'] = vv['etf'], vv['stock']
    r['verdict'] = ('됨' if vv['etf'].startswith('됨') else '안 됨') + ' — 증권상품시세: ' + vv['etf'] + ' / 주식시세정보: ' + vv['stock']
    for pre in ('지수시세정보', '주식배당정보', '파생상품시세정보'):
        sub = {k: v for k, v in (r.get('tests') or {}).items() if k.startswith(pre)}
        if sub:
            okk = [k.split('_', 2)[1] for k, v in sub.items() if v.get('ok')]
            r['verdict_' + pre] = ('됨 — ' + '·'.join(okk)) if okk else ('안 됨 — ' + '/'.join(sorted({str(v.get('errMsg') or v.get('resultMsg') or v.get('http')) for v in sub.values()})))
            r['verdict'] += f' / {pre}: ' + r['verdict_' + pre]
    cmp = [v for k, v in (r.get('tests') or {}).items() if k.startswith('관세청')]
    r['verdict_customs'] = ('됨(키 자체 정상 — 증권상품시세는 반영 대기)' if any(v.get('ok') for v in cmp)
                            else '안 됨(어제 승인된 API도 안 됨 — 키 전체가 아직 반영 전이거나 키 문제)') if cmp else None
    r['verdict'] += ' / 관세청 비교: ' + str(r['verdict_customs'])
    prev['data_go_kr'] = r
    prev.setdefault('history', []).append({'at': r['at'], 'mode': 'dg-only', 'data_go_kr': r['verdict']})
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    json.dump(prev, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('공공데이터:', r['verdict'])


def verdict_ecos(r):
    if not r.get('name'):
        return '안 됨 — 서버 비밀값에 한국은행 키 이름이 없음(후보 ' + '·'.join(NAMES_ECOS[:4]) + ' …)'
    t = r.get('tests') or {}
    oks = [k for k, v in t.items() if v.get('ok')]
    if len(oks) == len(t):
        return f'됨 — {r["name"]}, 시험 {len(oks)}/{len(t)} 통과'
    bad = next((v for v in t.values() if not v.get('ok')), {})
    return f'안 됨 — {r["name"]}, 통과 {len(oks)}/{len(t)}, {bad.get("code") or bad.get("http") or bad.get("error")} {bad.get("message") or ""}'.strip()


def verdict_dg(r):
    t = r.get('tests') or {}
    if not r.get('present'):
        return '안 됨 — 서버 비밀값 DATA_GO_KR_KEY 없음'
    etf = {k: v for k, v in t.items() if k.startswith('증권상품시세')}
    good = [k for k, v in etf.items() if v.get('ok')]
    cmp_ok = (t.get('관세청_수출입_비교') or {}).get('ok')
    if good:
        return '됨 — ' + good[0].replace('증권상품시세_', '')
    msgs = sorted({str(v.get('errMsg') or v.get('returnAuthMsg') or v.get('resultMsg') or v.get('error') or v.get('http')) for k, v in etf.items()
                   if 'V2' not in k or len(etf) == 1})
    if any('NOT_REGISTERED' in m for m in msgs):
        why = 'SERVICE_KEY_IS_NOT_REGISTERED — 활용신청 승인이 게이트웨이에 아직 반영 안 됨(보통 1~2시간, 길면 하루)'
    else:
        why = ' / '.join(msgs)
    return f'안 됨 — {why}; 같은 키 관세청 API {"됨(키 자체는 정상)" if cmp_ok else "도 안 됨(키 자체 문제 가능)"}'


def eia(key):
    q = urllib.parse.urlencode([('api_key', key), ('frequency', 'weekly'), ('data[0]', 'value'),
                                ('facets[series][]', 'WCESTUS1'), ('sort[0][column]', 'period'),
                                ('sort[0][direction]', 'desc'), ('length', '5')])
    info, j, text = get('https://api.eia.gov/v2/petroleum/stoc/wstk/data/?' + q)
    resp = (j or {}).get('response') if isinstance(j, dict) else None
    if isinstance(resp, dict):
        rows = resp.get('data') or []
        info.update(ok=bool(rows), total=resp.get('total'), rows=len(rows),
                    last_period=(rows[0].get('period') if rows else None),
                    last_value=(rows[0].get('value') if rows else None),
                    units=(rows[0].get('units') if rows else None),
                    fields=sorted(rows[0].keys()) if rows else [])
    else:
        err = (j or {}).get('error') if isinstance(j, dict) else None
        info.update(ok=False, message=scrub(err if err else (text or '').strip()[:120]))
    return {'WCESTUS1_주간': info}


def run_eia(out_path):
    prev = None
    if os.path.exists(out_path):
        try:
            prev = json.load(open(out_path, encoding='utf-8'))
        except Exception:
            prev = None
    res = dict(prev or {})
    name = next((n for n in NAMES_EIA if (os.environ.get(n) or '').strip()), None)
    r = {'name': name, 'looked_for': NAMES_EIA, 'at': kst_now().strftime('%Y-%m-%d %H:%M KST'), 'order': 'O-hq-EIA'}
    if name:
        key = os.environ[name].strip()
        SECRET_VALS.append(key)
        r['key_len'] = len(key)
        r['tests'] = eia(key)
        t = r['tests']['WCESTUS1_주간']
        r['verdict'] = (f'됨 — {name}, {t.get("rows")}건, 최근 주 {t.get("last_period")}' if t.get('ok')
                        else f'안 됨 — {name}, HTTP {t.get("http") or t.get("error")} {t.get("message") or ""}'.strip())
    else:
        r['verdict'] = '안 됨 — 서버 비밀값에 EIA_API_KEY·EIA_KEY 없음'
    res['eia'] = r
    json.dump(res, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('EIA:', r['verdict'])


def run(out_path, retry):
    prev = None
    if os.path.exists(out_path):
        try:
            prev = json.load(open(out_path, encoding='utf-8'))
        except Exception:
            prev = None
    do_ecos = do_dg = True
    if retry and prev:
        do_ecos = not str(prev.get('ecos', {}).get('verdict', '')).startswith('됨')
        do_dg = not str(prev.get('data_go_kr', {}).get('verdict', '')).startswith('됨')
        if not (do_ecos or do_dg):
            print('예비 실행: 둘 다 이미 됨 — 건너뜀')
            return
    res = dict(prev or {}) if retry else {}
    res.update(at=kst_now().strftime('%Y-%m-%d %H:%M KST'), order='O-hq-키확인', mode='retry' if retry else 'first',
               note='키 이름·상태·건수·필드만(값·본문 없음)')
    if do_ecos:
        name = next((n for n in NAMES_ECOS if (os.environ.get(n) or '').strip()), None)
        r = {'name': name, 'looked_for': NAMES_ECOS}
        if name:
            key = os.environ[name].strip()
            SECRET_VALS.append(key)
            r['key_len'] = len(key)
            r['tests'] = ecos(key)
        r['verdict'] = verdict_ecos(r)
        res['ecos'] = r
    if do_dg:
        v = (os.environ.get('DATA_GO_KR_KEY') or '').strip()
        r = {'present': bool(v)}
        if v:
            SECRET_VALS.extend([v, urllib.parse.unquote(v)])
            r['key_shape'] = shape(v)
            r['tests'] = datagokr(v)
        r['verdict'] = verdict_dg(r)
        res['data_go_kr'] = r
    if retry:
        res.setdefault('history', []).append({'at': res['at'], 'ecos': res.get('ecos', {}).get('verdict'),
                                             'data_go_kr': res.get('data_go_kr', {}).get('verdict')})
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    json.dump(res, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('한국은행:', res.get('ecos', {}).get('verdict'))
    print('공공데이터:', res.get('data_go_kr', {}).get('verdict'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='core/ops/probe_keys_1203.json')
    ap.add_argument('--retry', action='store_true')
    ap.add_argument('--only', choices=['eia'])
    ap.add_argument('--dg-only', action='store_true')
    ap.add_argument('--skip-if-ok', action='store_true')
    a = ap.parse_args()
    if a.dg_only:
        run_dg_only(a.out, a.skip_if_ok)
    elif a.only == 'eia':
        run_eia(a.out)
    else:
        run(a.out, a.retry)
