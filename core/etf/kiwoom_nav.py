#!/usr/bin/env python3
"""액티브 ETF NAV·괴리율 — 키움 REST API(조회 전용) → core/etf/nav.json  (O-etf-6, 2026-12-03)

선생님 12/3 04:44~04:51 "키움 API를 서버에서, 컴퓨터 꺼져도 매일".
- 부르는 것은 딱 둘: 토큰 발급(au10001, /oauth2/token)과 ETF일별추이(ka40003, /api/dostk/etf).
  주문·계좌 TR은 부르지 않는다 — 아래 ALLOWED 밖의 주소·api-id는 코드가 막는다.
- 대상: core/etf/board.json 의 etfs[].code (Active ETF 판에 실린 ETF).
- 결과: core/etf/nav.json {asof, made, n_ok, n_fail, calls, etfs:{code:{d, close, nav, disp, te, vol}}}
  disp = NAV 대비 ETF 괴리율(%, navetfdispty_rt, + 비싸게·− 싸게), te = 추적오차율(%, trace_eor_rt ÷ 100).
- 상태: core/etf/nav_status.json (성공·실패 수, 오류 코드·문구, 첫 ETF 원본 한 줄 — 공개 시세만, 키·토큰은 안 씀)
- 키: APP_KEY·APP_SECRET(작업표 env_map) 또는 KIWOOM_APP_KEY·KIWOOM_APP_SECRET. KIWOOM_MODE=real|mock.
"""
import argparse, datetime as dt, json, os, sys, time, urllib.request, urllib.error

KST = dt.timezone(dt.timedelta(hours=9))
HOSTS = {'real': 'https://api.kiwoom.com', 'mock': 'https://mockapi.kiwoom.com'}
ALLOWED = {('/oauth2/token', 'au10001'), ('/api/dostk/etf', 'ka40003')}
GAP = 0.25          # 초당 4건 안쪽
calls = 0


def post(host, path, api_id, body, token=None, tries=3):
    global calls
    if (path, api_id) not in ALLOWED:
        raise SystemExit(f'막음: 허용 안 된 주소 {path} {api_id}')
    h = {'Content-Type': 'application/json;charset=UTF-8', 'api-id': api_id}
    if token:
        h.update({'authorization': 'Bearer ' + token, 'cont-yn': 'N', 'next-key': ''})
    last = None
    for i in range(tries):
        calls += 1
        req = urllib.request.Request(host + path, data=json.dumps(body).encode(), headers=h, method='POST')
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read().decode('utf-8') or '{}')
        except urllib.error.HTTPError as e:
            try:
                j = json.loads(e.read().decode('utf-8') or '{}')
            except Exception:
                j = {}
            last = (e.code, j)
            if e.code == 429 or str(j.get('return_code')) == '5':
                time.sleep(1.5 * (i + 1)); continue
            return last
        except Exception as e:  # 네트워크
            last = (0, {'return_msg': type(e).__name__ + ': ' + str(e)[:120]})
            time.sleep(1.0 * (i + 1))
    return last


def num(v, signed=True):
    if v is None:
        return None
    s = str(v).strip().replace(',', '')
    if s in ('', '-', '+'):
        return None
    try:
        x = float(s)
    except ValueError:
        return None
    return x if signed else abs(x)


def rows_of(j):
    if isinstance(j.get('etfdaly_trnsn'), list):
        return j['etfdaly_trnsn']
    for v in j.values():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            return v
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--board', default='core/etf/board.json')
    ap.add_argument('--out', default='core/etf/nav.json')
    ap.add_argument('--status', default='core/etf/nav_status.json')
    a = ap.parse_args()
    now = dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00')
    mode = (os.environ.get('KIWOOM_MODE') or 'real').strip().lower()
    host = HOSTS.get(mode, HOSTS['real'])
    key = os.environ.get('APP_KEY') or os.environ.get('KIWOOM_APP_KEY')
    sec = os.environ.get('APP_SECRET') or os.environ.get('KIWOOM_APP_SECRET')
    st = {'made': now, 'mode': mode, 'ok': False}

    def done(rc):
        st['calls'] = calls
        with open(a.status, 'w', encoding='utf-8') as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
        print(json.dumps({k: v for k, v in st.items() if k != 'sample'}, ensure_ascii=False))
        sys.exit(rc)

    if not key or not sec:
        st['error'] = '키 없음(KIWOOM_APP_KEY·KIWOOM_APP_SECRET)'
        done(0)
    board = json.load(open(a.board, encoding='utf-8'))
    codes = [e['code'] for e in board.get('etfs', []) if e.get('code')]
    names = {e['code']: e.get('name', '') for e in board.get('etfs', [])}
    st['n_target'] = len(codes)

    code, j = post(host, '/oauth2/token', 'au10001',
                   {'grant_type': 'client_credentials', 'appkey': key, 'secretkey': sec})
    tok = (j or {}).get('token')
    if not tok:
        st['error'] = '토큰 실패'
        st['http'] = code
        st['return_code'] = (j or {}).get('return_code')
        st['return_msg'] = str((j or {}).get('return_msg', ''))[:200]
        done(1)

    out, fails, dates = {}, [], []
    for c in codes:
        time.sleep(GAP)
        code, j = post(host, '/api/dostk/etf', 'ka40003', {'stk_cd': c}, tok)
        rows = rows_of(j or {})
        if code != 200 or str((j or {}).get('return_code', 0)) not in ('0', 'None') or not rows:
            fails.append({'code': c, 'http': code, 'rc': (j or {}).get('return_code'),
                          'msg': str((j or {}).get('return_msg', ''))[:80]})
            continue
        r = rows[0]
        if 'sample' not in st:
            st['sample'] = {'code': c, 'name': names.get(c, ''), 'row': r, 'n_rows': len(rows)}
        d = str(r.get('cntr_dt') or r.get('dt') or '')
        d = f'{d[:4]}-{d[4:6]}-{d[6:8]}' if len(d) == 8 else d
        te = num(r.get('trace_eor_rt'))
        out[c] = {'d': d,
                  'close': num(r.get('cur_prc') or r.get('close_pric'), signed=False),
                  'nav': num(r.get('nav'), signed=False),
                  'disp': num(r.get('navetfdispty_rt')),
                  'te': round(te / 100, 4) if te is not None else None,
                  'vol': num(r.get('trde_qty'), signed=False)}
        if d:
            dates.append(d)

    st['n_ok'], st['n_fail'] = len(out), len(fails)
    st['fails'] = fails[:60]
    if fails:
        st['first_fail'] = fails[0]
    if not out:
        st['error'] = '모든 ETF 실패'
        done(1)
    asof = max(dates) if dates else None
    res = {'asof': asof, 'made': now, 'src': '키움증권 REST API ka40003(ETF일별추이)',
           'note': 'disp = NAV 대비 장 가격 괴리율(%) — +는 NAV보다 비싸게, −는 싸게 거래됨. te = 추적오차율(%). 투자 권유가 아님',
           'n_ok': len(out), 'n_fail': len(fails), 'calls': calls, 'etfs': out}
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=0, sort_keys=False)
    st.update(ok=True, asof=asof)
    done(0)


if __name__ == '__main__':
    main()
