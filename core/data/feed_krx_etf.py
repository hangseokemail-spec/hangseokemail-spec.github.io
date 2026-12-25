#!/usr/bin/env python3
"""공공데이터 증권상품시세 원천 — 금융위원회_증권상품시세정보(data.go.kr 15094806) (O-hq-증권상품시세, 2026-12-03).

선생님 12/3 05:04 "공공데이터포털에서 증권상품시세정보 api 받았어".
- 서비스: apis.data.go.kr/1160100/service/GetSecuritiesProductInfoService — getETFPriceInfo(_V2)·getETNPriceInfo·getELWPriceInfo.
- 키: 서버의 기존 DATA_GO_KR_KEY(공공데이터포털 인증키는 계정당 하나 — 새 API도 같은 키, 활용신청만 따로). 값은 어디에도 안 씀.
- 자료는 '기준일 다음 영업일 13시 뒤'(T+1). 그래서 당일 판단은 키움(O-etf-6 nav.json), 하루 늦은 정답 확인·긴 역사는 이 원천.

  python3 core/data/feed_krx_etf.py probe                      # 시험 → core/ops/probe_datagokr_etf.json
  python3 core/data/feed_krx_etf.py daily [--board core/etf/board.json --nav core/etf/nav.json]
      → 서버 /srv/seoks/data/krx_etf/<기준일>.json(전체 ETF 하루치, 한 줄 JSON — 90일, 보관은 archive.py)
      → 허브 core/data/krx_etf/status.json(기준일·건수·호출 수) · core/data/krx_etf/flows.json(액티브 ETF 최근 5일 설정·환매 어림, 억원)
      → core/data/feeds/status.json 'etf-krx-daily' 줄(키움 NAV와 같은 날 대조 일치율)
자금 흐름 = (상장좌수 오늘 − 앞 거래일) × 오늘 NAV — 설정(+)·환매(−) 어림. 투자 권유가 아님.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feed  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
BASE = 'apis.data.go.kr/1160100'  # 12/8 21:0x: 새 판 호출 주소는 /service 없이 <서비스>_V2(data.go.kr 15094806 상세) — 옛 /service 길은 뒤 순번
SVC = 'GetSecuritiesProductInfoService'


def ops_for(kind):
    # 주문서가 준 이름(_V2) 먼저. 12/3 05:29 첫 시험: 옛 서비스 아래 _V2 오퍼레이션은 NO_OPENAPI_SERVICE(없음),
    # 옛 이름은 SERVICE_KEY_IS_NOT_REGISTERED(승인 대기) → 새 판이 서비스 이름째 _V2일 수 있어 그 길도 본다
    # 12/8 21:5x 서버 시험: <서비스>_V2/get…PriceInfo_V2 가 열림(200), _V2 없는 오퍼레이션은 400
    return [f'{SVC}_V2/get{kind}PriceInfo_V2', f'{SVC}_V2/get{kind}PriceInfo', f'service/{SVC}/get{kind}PriceInfo']


ETF_OPS, ETN_OPS, ELW_OPS = ops_for('ETF'), ops_for('ETN'), ops_for('ELW')
COLS = ['srtnCd', 'itmsNm', 'clpr', 'nav', 'stLstgCnt', 'nPptTotAmt', 'trqu', 'trPrc', 'mrktTotAmt', 'bssIdxIdxNm', 'bssIdxClpr', 'fltRt']
WANT = {'nav': 'NAV', 'nPptTotAmt': '순자산총액', 'stLstgCnt': '상장좌수', 'bssIdxIdxNm': '기초지수명', 'bssIdxClpr': '기초지수 종가'}
TRAFFIC = '공공데이터포털 개발계정 기본 하루 10,000건(오퍼레이션마다) — 이 작업은 하루 약 3~20건'
CALLS = {'n': 0}


def key_forms():
    v = (os.environ.get('DATA_GO_KR_KEY') or '').strip()
    if not v:
        return []
    if '%' in v:   # 이미 인코딩된 키(Encoding) — 그대로, 안 되면 풀어서 다시 인코딩
        return [('as-is', v), ('decoded-quoted', urllib.parse.quote(urllib.parse.unquote(v), safe=''))]
    return [('quoted', urllib.parse.quote(v, safe=''))]


def http(url, timeout=40):
    CALLS['n'] += 1
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=timeout, context=feed._ctx()) as r:
            return r.status, r.read().decode('utf-8', 'ignore')
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode('utf-8', 'ignore')
        except Exception:  # noqa
            return e.code, ''
    except Exception as e:  # noqa
        return 0, type(e).__name__


def why_bad(code, text):
    t = text[:600]
    for k in ('SERVICE_KEY_IS_NOT_REGISTERED', 'SERVICE_ACCESS_DENIED', 'LIMITED_NUMBER_OF_SERVICE_REQUESTS_EXCEEDS',
              'NO_OPENAPI_SERVICE', 'UNREGISTERED_IP', 'DEADLINE_HAS_EXPIRED', 'INVALID_REQUEST_PARAMETER'):
        if k in t:
            return k
    if code in (401, 403):
        return f'HTTP {code}(키 미등록·승인 전일 때 흔함)'
    if code == 404:
        return 'HTTP 404(오퍼레이션 이름 없음)'
    if code == 0:
        return f'연결 실패 {t}'
    return f'HTTP {code} ' + t.replace('\n', ' ')[:120]


class Api:
    """오퍼레이션·키 모양·주소(https→http)를 처음 성공한 조합으로 고정."""

    def __init__(self, ops):
        self.ops, self.fixed, self.errors = ops, None, []

    def _url(self, scheme, op, key, params):
        q = urllib.parse.urlencode(dict(params, resultType='json'))
        return f'{scheme}://{BASE}/{op}?serviceKey={key}&{q}'

    def call(self, **params):
        combos = [self.fixed] if self.fixed else [(s, op, kf, k) for op in self.ops for kf, k in key_forms() for s in ('https', 'http')]
        for s, op, kf, k in combos:
            code, text = http(self._url(s, op, k, params))
            try:
                j = json.loads(text)
                hd = j['response']['header']
                if str(hd.get('resultCode')) == '00':
                    self.fixed = (s, op, kf, k)
                    body = j['response'].get('body') or {}
                    it = (body.get('items') or {}) if isinstance(body.get('items'), dict) else {}
                    it = it.get('item') or []
                    if isinstance(it, dict):
                        it = [it]
                    return {'total': int(body.get('totalCount') or 0), 'items': it}
                self.errors.append(f'{op}/{kf}/{s}: resultCode {hd.get("resultCode")} {hd.get("resultMsg")}'[:160])
            except (ValueError, KeyError, TypeError):
                self.errors.append(f'{op}/{kf}/{s}: {why_bad(code, text)}'[:160])
            if code == 0 and s == 'https':
                continue
        return None

    @property
    def op(self):
        return self.fixed[1] if self.fixed else None

    @property
    def key_form(self):
        return self.fixed[2] if self.fixed else None


def weekdays_back(start, n):
    d, out = start, []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= dt.timedelta(days=1)
    return out


def fetch_day(api, d, first=None):
    """그날 전체(1000줄씩 쪽 넘김). 자료 없으면 None."""
    r = first or api.call(basDt=d.strftime('%Y%m%d'), numOfRows=1000, pageNo=1)
    if not r or r['total'] == 0:
        return None
    rows, page = list(r['items']), 1
    while len(rows) < r['total'] and page < 10:
        page += 1
        nx = api.call(basDt=d.strftime('%Y%m%d'), numOfRows=1000, pageNo=page)
        if not nx or not nx['items']:
            break
        rows += nx['items']
        time.sleep(0.3)
    return rows


def latest(api, now, tries=8):
    """오늘(13시 뒤면)부터 거슬러 자료가 있는 첫 날과 그날 첫 쪽."""
    start = now.date() if now.hour >= 13 else now.date() - dt.timedelta(days=1)
    for d in weekdays_back(start, tries):
        r = api.call(basDt=d.strftime('%Y%m%d'), numOfRows=1000, pageNo=1)
        if r is None:
            return None, None   # 키·오퍼레이션 문제 — 더 거슬러 봐야 같다
        if r['total'] > 0:
            return d, r
    return None, None


def num(v):
    try:
        return float(str(v).replace(',', ''))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- 시험
def probe(a):
    now = feed.now()
    out = {'at': now.isoformat(timespec='minutes'), 'order': 'O-hq-증권상품시세', 'service': 'data.go.kr 15094806 ' + BASE + '/' + SVC + '(_V2)',
           'key': 'DATA_GO_KR_KEY ' + ('있음' if key_forms() else '없음'), 'traffic_limit': TRAFFIC}
    if not key_forms():
        out.update(ok=False, why='DATA_GO_KR_KEY 없음')
    else:
        etf = Api(ETF_OPS)
        d, first = latest(etf, now)
        rows = fetch_day(etf, d, first) if d else None
        fields = sorted({k for r in (rows or []) for k in r})
        out['etf'] = {'ok': bool(rows), 'op': etf.op, 'key_form': etf.key_form, 'basDt': d.isoformat() if d else None,
                      'count': len(rows or []), 'fields': fields,
                      'has': {WANT[k]: (k in fields) for k in WANT},
                      'sample_069500': next((r for r in (rows or []) if str(r.get('srtnCd')) in ('069500', 'A069500')), None),
                      'errors': etf.errors[-6:]}
        for name, ops in (('etn', ETN_OPS), ('elw', ELW_OPS)):
            api = Api(ops)
            r = api.call(basDt=(d or now.date()).strftime('%Y%m%d'), numOfRows=1, pageNo=1)
            out[name] = {'ok': r is not None, 'op': api.op, 'count_that_day': (r or {}).get('total'),
                         'fields': sorted((r or {}).get('items', [{}])[0].keys()) if r and r.get('items') else [],
                         'errors': api.errors[-4:]}
        out['ok'] = bool(rows)
        if not rows:
            out['why'] = (etf.errors[-1] if etf.errors else '자료 없음') + ' — 승인 직후면 1~2시간 뒤 예비 시험(etf-krx-probe-retry)'
    out['calls'] = CALLS['n']
    p = os.path.join(HUB, 'core', 'ops', 'probe_datagokr_etf.json')
    open(p, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    print('시험', '성공' if out.get('ok') else '실패', json.dumps({k: out.get(k) for k in ('why', 'calls')}, ensure_ascii=False),
          json.dumps((out.get('etf') or {}).get('has'), ensure_ascii=False))
    return 0 if out.get('ok') else 1


# ---------------------------------------------------------------- 하루치
def data_dir():
    root = os.environ.get('RUNNER_ROOT', '/srv/seoks')
    for p in ([os.environ['KRX_ETF_DIR']] if os.environ.get('KRX_ETF_DIR') else []) + [os.path.join(root, 'data', 'krx_etf'), os.path.join(root, 'cache', 'krx_etf')]:
        try:
            os.makedirs(p, exist_ok=True)
            t = os.path.join(p, '.w'); open(t, 'w').close(); os.remove(t)
            return p
        except OSError:
            continue
    raise SystemExit('krx_etf 자리를 못 만듦')


def save_day(dirp, d, rows, op):
    tab = []
    for r in rows:
        code = str(r.get('srtnCd') or '').lstrip('A')
        tab.append([code] + [r.get(c) for c in COLS[1:]])
    obj = {'basDt': d.isoformat(), 'op': op, 'src': 'data.go.kr 금융위원회_증권상품시세정보', 'fetched': feed.now().isoformat(timespec='minutes'),
           'n': len(tab), 'cols': COLS, 'rows': tab}
    p = os.path.join(dirp, d.isoformat() + '.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + '\n')   # 한 줄 — archive.py가 줄로 묶음
    os.replace(p + '.tmp', p)


def load_day(p):
    try:
        j = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None
    ix = {c: i for i, c in enumerate(j.get('cols') or COLS)}
    return j['basDt'], {r[0]: {c: r[i] for c, i in ix.items()} for r in j.get('rows', [])}


def daily(a):
    now = feed.now()
    hub_dir = os.path.join(HUB, 'core', 'data', 'krx_etf')
    os.makedirs(hub_dir, exist_ok=True)
    st_p = os.path.join(hub_dir, 'status.json')
    if not key_forms():
        feed.report('etf-krx-daily', False, why='DATA_GO_KR_KEY 없음')
        return 1
    dirp = data_dir()
    api = Api(ETF_OPS)
    d, first = latest(api, now)
    if not d:
        why = api.errors[-1] if api.errors else '최근 8영업일 자료 없음'
        json.dump({'at': now.isoformat(timespec='minutes'), 'ok': False, 'why': why, 'calls': CALLS['n'], 'traffic_limit': TRAFFIC},
                  open(st_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        feed.report('etf-krx-daily', False, why=why[:160], calls=CALLS['n'])
        return 1
    have = {os.path.basename(p)[:10] for p in glob.glob(os.path.join(dirp, '20??-??-??.json'))}
    got = []
    rows = fetch_day(api, d, first)
    save_day(dirp, d, rows, api.op)
    got.append(d.isoformat())
    # 자금 흐름에 필요한 앞 거래일 5개(+1)를 채움 — 휴장일은 자료 0건이라 건너뜀
    trading = [d]
    for back in weekdays_back(d - dt.timedelta(days=1), 12):
        if len(trading) >= 7:
            break
        if back.isoformat() in have:
            trading.append(back)
            continue
        rr = fetch_day(api, back)
        if rr:
            save_day(dirp, back, rr, api.op)
            got.append(back.isoformat())
            trading.append(back)
        time.sleep(0.3)
    files = sorted(glob.glob(os.path.join(dirp, '20??-??-??.json')))
    days = [x for x in (load_day(p) for p in files[-7:]) if x]

    # 액티브 ETF(판 board.json의 ETF) 최근 5일 설정·환매 어림
    codes = []
    try:
        codes = [e['code'] for e in json.load(open(a.board, encoding='utf-8')).get('etfs', [])]
    except (OSError, ValueError, KeyError):
        pass
    flows = {}
    pairs = list(zip(days[:-1], days[1:]))[-5:]
    for code in codes:
        tot, n, last = 0.0, 0, None
        for (d0, t0), (d1, t1) in pairs:
            r0, r1 = t0.get(code), t1.get(code)
            if not r0 or not r1:
                continue
            c0, c1, nv = num(r0.get('stLstgCnt')), num(r1.get('stLstgCnt')), num(r1.get('nav'))
            if c0 is None or c1 is None or not nv:
                continue
            f = (c1 - c0) * nv / 1e8
            tot += f
            n += 1
            last = f
        if n:
            cur = days[-1][1].get(code) or {}
            aum = num(cur.get('nPptTotAmt'))
            flows[code] = {'f5': round(tot, 1), 'n': n, 'd1': round(last, 1) if last is not None else None,
                           'aum': round(aum / 1e8, 1) if aum else None}
    json.dump({'asof': days[-1][0] if days else None, 'days': [x[0] for x in days[-6:]], 'n_etfs': len(flows), 'unit': '억원',
               'src': '공공데이터포털 금융위원회_증권상품시세정보(T+1)',
               'note': 'f5 = 최근 5거래일 (상장좌수 변화 × 그날 NAV) 합 — 설정(+)·환매(−) 어림, d1 = 마지막 하루, aum = 순자산총액. 투자 권유가 아님',
               'etfs': flows}, open(os.path.join(hub_dir, 'flows.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # 키움 NAV(O-etf-6)와 같은 날 대조
    nav_check = None
    try:
        kw = json.load(open(a.nav, encoding='utf-8'))
        byday = {x[0]: x[1] for x in days}
        n = m = exact = 0
        worst = None
        for code, e in (kw.get('etfs') or {}).items():
            t = byday.get(e.get('d'))
            if not t or code not in t or not e.get('nav'):
                continue
            nv = num(t[code].get('nav'))
            if not nv:
                continue
            n += 1
            gap = abs(nv - e['nav']) / e['nav'] * 100
            m += gap <= 0.1
            exact += abs(nv - e['nav']) < 0.015
            if worst is None or gap > worst[1]:
                worst = [code, round(gap, 3)]
        nav_check = {'date': kw.get('asof'), 'n': n, 'match_0.1pct': m, 'exact': exact,
                     'rate': round(m / n * 100, 1) if n else None, 'worst': worst}
    except (OSError, ValueError):
        pass

    try:   # 12/25 장기기억 고리 L-kr-4 — 테마별 5일 순유입 순위. 지난 1년은 회차마다 2분씩 거꾸로 채움(막혀도 본 수집은 그대로)
        import etf_flow_rank
        rank = etf_flow_rank.update({k: list(t.values()) for k, t in days} | {d.isoformat(): rows}, etf_flow_rank.api_fetch(), sec=120)
    except Exception as e:  # noqa: BLE001
        rank = {'err': f'{type(e).__name__}: {e}'[:120]}

    fields = sorted({k for r in rows for k in r})
    st = {'at': now.isoformat(timespec='minutes'), 'ok': True, 'basDt': d.isoformat(), 'n': len(rows), 'op': api.op,
          'calls': CALLS['n'], 'fetched_days': got, 'server_files': len(files), 'missing_fields': [WANT[k] for k in WANT if k not in fields],
          'flows_etfs': len(flows), 'flow_rank': rank, 'nav_check': nav_check, 'traffic_limit': TRAFFIC,
          'about': '서버 /srv/seoks/data/krx_etf/<기준일>.json(90일, 보관 core/data/archive.py) — 여기는 개수·기준일만. 규칙 core/data/PRICES.md 9절'}
    json.dump(st, open(st_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    feed.report('etf-krx-daily', True, basDt=d.isoformat(), n=len(rows), calls=CALLS['n'], fetched_days=len(got),
                flows_etfs=len(flows), nav_check=nav_check)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['probe', 'daily'])
    ap.add_argument('--board', default=os.path.join(HUB, 'core', 'etf', 'board.json'))
    ap.add_argument('--nav', default=os.path.join(HUB, 'core', 'etf', 'nav.json'))
    a = ap.parse_args()
    sys.exit(probe(a) if a.mode == 'probe' else daily(a))


if __name__ == '__main__':
    main()
