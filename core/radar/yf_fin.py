#!/usr/bin/env python3
"""실적 레이더 — 두 번째 출처(Yahoo 재무) 분기 숫자 · 12/12 석스님 "오라클 매출총이익률 같은 기본지표가 안 들어가 있음 … 총체적으로 점검 … 나눠서 크로스 체크 … 코드로 자동화".

까닭
  SEC companyfacts만으로는 빈칸이 생긴다 — 오라클(2018 뒤 매출원가를 회사 고유 태그로만 보고)·비자(EPS가 주식 종류별)·
  외국 회사(20-F 연 1회, 분기는 6-K 보도자료)·10-Q 나오기 전(콜 직후). Yahoo는 보도자료·공시로 분기 손익을 다시 맞춰 두므로
  ① 빈칸 보충(출처 'Yahoo 재무'로 밝힘) ② SEC 값과 맞대어 틀린 값 찾기(coverage.py)에 쓴다. 화면 숫자의 1순위는 그대로 SEC·보도자료.

한 번 돌 때(서버 radar-yf, 공개 숫자만 — 키 없음)
  공개 화면 radar/index.html 회사(미국 상장 티커) → yfinance quarterly_income_stmt·quarterly_cashflow 최근 5분기 →
  core/radar/yf_fin.json {at, by: {티커: {ccy, q: [{end, revenue, gross_profit, cost_of_revenue, op_income, eps_diluted, capex}]}}}
  통화가 달러가 아니면(TSM 대만달러 등) 비율(마진·성장률)만 쓰고 금액·EPS는 쓰지 않는다(coverage.py가 가림).

  python3 core/radar/yf_fin.py --hub . [--only ORCL,AVGO] [--sleep 1.2]
  python3 core/radar/yf_fin.py selftest
"""
import argparse, datetime as D, json, math, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join('core', 'radar', 'yf_fin.json')
KST = D.timezone(D.timedelta(hours=9))
ROWS = {  # 칸: Yahoo 줄 이름(앞이 우선)
    'revenue': ['Total Revenue', 'Operating Revenue'],
    'gross_profit': ['Gross Profit'],
    'cost_of_revenue': ['Cost Of Revenue', 'Reconciled Cost Of Revenue'],
    'op_income': ['Operating Income', 'Total Operating Income As Reported'],
    'eps_diluted': ['Diluted EPS'],
}
CF = {'capex': ['Capital Expenditure', 'Capital Expenditure Reported']}
YF_TICKER = {'BRK-A': 'BRK-A', 'BRK.B': 'BRK-B'}


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def tickers(hub):
    sys.path.insert(0, HERE)
    import events
    R = events.read_R(os.path.join(hub, 'radar', 'index.html'))
    # 12/19 석스님 "이건 해야 하는 거니까 그냥 하면 됨" — 삼성전자(005930.KS)·폭스콘(2317.TW)처럼 거래소 꼬리 붙은 외국 티커도(통화는 ccy로 밝힘)
    import top_list      # 기업 TOP150도 같이(2027-01-02 "150개 수집하자 앞으로")
    return sorted(t for t in set(R.get('companies') or {}) | set(top_list.tickers()) if re.match(r'^[A-Z0-9][A-Z0-9\-]*(\.[A-Z]{1,3})?$', t))


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def frame_rows(df, rows, n=5):
    """판다스 표(줄=항목, 열=분기 말) → [{end, 칸: 값}] 최근 n분기."""
    out = {}
    if df is None or getattr(df, 'empty', True):
        return out
    for col in list(df.columns)[:n]:
        end = str(getattr(col, 'date', lambda: col)())[:10]
        row = out.setdefault(end, {'end': end})
        for k, names in rows.items():
            for nm in names:
                if nm in df.index:
                    v = _num(df.loc[nm, col])
                    if v is not None:
                        row[k] = v
                        break
    return out


def fetch_one(tk):
    import yfinance as yf
    t = yf.Ticker(YF_TICKER.get(tk, tk))
    q = frame_rows(t.quarterly_income_stmt, ROWS)
    for end, r in frame_rows(t.quarterly_cashflow, CF).items():
        if end in q and r.get('capex') is not None:
            q[end]['capex'] = abs(r['capex'])
    ccy = None
    try:
        ccy = (t.get_info() or {}).get('financialCurrency')
    except Exception:  # noqa: BLE001 — 통화를 못 받으면 금액은 쓰지 않음(coverage.py가 USD 아닐 때처럼 다룸)
        pass
    rows = sorted(q.values(), key=lambda r: r['end'], reverse=True)
    rows = [r for r in rows if len(r) > 1]
    return {'ccy': ccy, 'q': rows}


def run(a):
    hub = os.path.abspath(a.hub)
    p = os.path.join(hub, OUT)
    book = jl(p, {}) or {}
    by = book.setdefault('by', {})
    tks = tickers(hub)
    if a.only:
        want = {x.strip().upper() for x in a.only.split(',')}
        tks = [t for t in tks if t in want]
    ok = bad = 0
    for i, tk in enumerate(tks):
        try:
            got = fetch_one(tk)
        except Exception as e:  # noqa: BLE001
            print(tk, '못 받음:', type(e).__name__, str(e)[:100])
            bad += 1
            time.sleep(a.sleep * 3)
            continue
        if got['q']:
            by[tk] = dict(got, at=D.datetime.now(KST).isoformat(timespec='minutes'))
            ok += 1
        time.sleep(a.sleep)
        if i and i % 25 == 0:   # 중간 저장(끊겨도 받은 만큼은 남게)
            save(p, book)
    if not ok:   # 12/25: 한 곳도 못 받으면 파일 시각을 새로 찍지 않음
        print(f'Yahoo 재무 0곳 받음 · 못 받음 {bad}곳 — 파일 그대로')
        return 1
    book.update(at=D.datetime.now(KST).isoformat(timespec='minutes'),
                source='Yahoo Finance 분기 손익·현금흐름(yfinance) — 두 번째 출처: 빈칸 보충·SEC 맞대기용, 1순위 아님',
                note='core/radar/yf_fin.py → coverage.py. 금액은 원 단위(달러가 아니면 ccy), capex는 양수.')
    save(p, book)
    print(f'Yahoo 재무 {ok}곳 받음 · 못 받음 {bad}곳 · 전체 {len(tks)}곳')
    return 0 if ok else 1


def save(p, book):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(book, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def selftest():
    import pandas as pd
    df = pd.DataFrame({pd.Timestamp('2026-08-31'): [19345e6, 11612e6, float('nan')], pd.Timestamp('2026-05-31'): [1, 2, 3]},
                      index=['Operating Revenue', 'Gross Profit', 'Diluted EPS'])
    r = frame_rows(df, ROWS)
    assert r['2026-08-31']['revenue'] == 19345e6 and r['2026-08-31']['gross_profit'] == 11612e6 and 'eps_diluted' not in r['2026-08-31'], r
    print('selftest ok')


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--only')
    ap.add_argument('--sleep', type=float, default=1.2)
    return run(ap.parse_args())


if __name__ == '__main__':
    sys.exit(main() or 0)
