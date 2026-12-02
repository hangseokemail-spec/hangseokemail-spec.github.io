#!/usr/bin/env python3
"""액티브 ETF NAV·괴리율 — 키움 REST API(조회 전용) → core/etf/nav.json  (O-etf-6, 2026-12-03)

선생님 12/3 04:44~04:51 "키움 API를 서버에서, 컴퓨터 꺼져도 매일".
- 부르는 것은 딱 둘: 토큰 발급(au10001, /oauth2/token)과 ETF일별추이(ka40003, /api/dostk/etf).
  주문·계좌 TR은 부르지 않는다 — 공통 호출기 core/data/kiwoom.py의 허용 목록 밖 주소·api-id는 막힌다(12/3 O-hq-키움풀로 옮김).
- 대상: core/etf/board.json 의 etfs[].code (Active ETF 판에 실린 ETF).
- 결과: core/etf/nav.json {asof, made, n_ok, n_fail, calls, etfs:{code:{d, close, nav, disp, te, vol}}}
  disp = NAV 대비 ETF 괴리율(%, navetfdispty_rt, + 비싸게·− 싸게), te = 추적오차율(%, trace_eor_rt ÷ 100).
- 상태: core/etf/nav_status.json (성공·실패 수, 오류 코드·문구, 첫 ETF 원본 한 줄 — 공개 시세만, 키·토큰은 안 씀)
- 키: APP_KEY·APP_SECRET(작업표 env_map) 또는 KIWOOM_APP_KEY·KIWOOM_APP_SECRET. KIWOOM_MODE=real|mock.
"""
import argparse, datetime as dt, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'))
import kiwoom  # noqa: E402 — 공통 호출기(O-hq-키움풀): 토큰 캐시·초당 제한·조회 TR 허용 목록(주문·계좌 TR은 막음)

KST = dt.timezone(dt.timedelta(hours=9))


def num(v, signed=True):
    x = kiwoom.num(v)
    return x if (signed or x is None) else abs(x)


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
    cl = kiwoom.Client()
    mode = cl.mode
    st = {'made': now, 'mode': mode, 'ok': False}

    def done(rc):
        st['calls'] = cl.calls
        with open(a.status, 'w', encoding='utf-8') as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
        print(json.dumps({k: v for k, v in st.items() if k != 'sample'}, ensure_ascii=False))
        sys.exit(rc)

    if not cl.has_keys():
        st['error'] = '키 없음(KIWOOM_APP_KEY·KIWOOM_APP_SECRET)'
        done(0)
    board = json.load(open(a.board, encoding='utf-8'))
    codes = [e['code'] for e in board.get('etfs', []) if e.get('code')]
    names = {e['code']: e.get('name', '') for e in board.get('etfs', [])}
    st['n_target'] = len(codes)

    tok = cl.token()
    if not tok:
        ti = cl.token_info
        st['error'] = '토큰 실패'
        st['http'] = ti.get('http')
        st['return_code'] = ti.get('rc')
        st['return_msg'] = str(ti.get('msg', ''))[:200]
        done(1)

    out, fails, dates = {}, [], []
    for c in codes:
        res = cl.call('ka40003', {'stk_cd': c}, list_key='etfdaly_trnsn')
        rows = res.rows or rows_of(res.j)
        if not res.ok or not rows:
            fails.append({'code': c, 'http': res.http, 'rc': res.rc, 'msg': res.msg[:80]})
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
           'n_ok': len(out), 'n_fail': len(fails), 'calls': cl.calls, 'etfs': out}
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=0, sort_keys=False)
    st.update(ok=True, asof=asof)
    done(0)


if __name__ == '__main__':
    main()
