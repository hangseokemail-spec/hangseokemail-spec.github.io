"""한국투자증권(KIS) 수집기 — 토스에 없는 것만 받는다(core/kis/README.md, 활용은 core/toss/PLAN.md 8절).

  python3 collect.py <판> [--ledger 원장폴더] [--share 서버공유폴더]

판(KST, 서버 작업표 kis-*):
  us-close  화~토 06:25(07:10 예비)  미국 거래소(NYSE·NASDAQ·AMEX)별 신고가·신저가(돌파 유지), 거래량 급증(120분)·매수 체결강도 상위(당일) — 둘 다 100만 주 이상만,
                                    5일 상승률·하락률 → us_breadth.json · us_flow.json
  us-news   화~토 06:28 · 매일 18:35   해외 뉴스 제목(최근) → us_news.json
  kr-funds  월~금 18:45 · 화~토 07:15(예비)  국내 증시자금 종합(고객예탁금·신용융자 등) → kr_funds.json
  kr-view   월~금 15:50                국내 HTS 조회 상위 20 + 국내 시황 제목 → kr_view.json
  ping      손으로                     토큰 받고 HTS 조회 상위 한 번
쓰는 곳: 서버 공유 $RUNNER_ROOT/share/kis/latest/ + 원장 snap/kis/(latest·날짜). 파일 모양은 토스와 같음(source: "kis").
"""
import argparse, os, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'toss'))
from kis import Kis, KisError  # noqa: E402
from collect_common import Out, api_log  # noqa: E402

KST = ZoneInfo('Asia/Seoul')
EX = ('NYS', 'NAS', 'AMS')


def today():
    return datetime.now(KST).strftime('%Y-%m-%d')


def pages(k, tr, params, n=3):
    """순위 API는 KEYB·tr_cont로 이어 받는다 — 최대 n쪽. (output1 요약, output2 목록)"""
    head, rows, cont, p = None, [], '', dict(params)
    for _ in range(n):
        j = k.get(tr, p, tr_cont=cont)
        head = head or j.get('output1')
        out = j.get('output2') or j.get('output') or []
        rows += out if isinstance(out, list) else [out]
        if j.get('_next') not in ('M', 'F') or not (j.get('output1') or {}).get('keyb'):
            break
        p['KEYB'], cont = j['output1']['keyb'], 'N'
    return head, rows


def safe(fn, failed, label):
    try:
        return fn()
    except KisError as e:
        failed.append(f'{label} {e.status} {e.code} {str(e)[:60]}'.strip())
        return None


def run_us_close(k, o):
    f, f2, br, fl = [], [], {}, {}
    for ex in EX:
        b = {}
        for g, name in (('1', 'new_high'), ('0', 'new_low')):
            # 11/29 시험: 공식 예제에 없는 NDAY(N일자)가 필수였음(OPSQ2001 INPUT FIELD NOT FOUND [NDAY]) — 0=당일. 안 되면 돌파 구분을 바꿔 한 번 더
            r = None
            for g2 in ('1', '0'):
                r = safe(lambda: pages(k, 'HHDFS76300000', {'EXCD': ex, 'NDAY': '0', 'MINX': '9', 'VOL_RANG': '0', 'GUBN': g, 'GUBN2': g2, 'KEYB': '', 'AUTH': ''}, 5), f, f'{ex} {name} g2={g2}')
                if r:
                    break
            if r:
                b[name] = {'n': len(r[1]), 'head': r[0], 'rows': r[1]}
        r = safe(lambda: pages(k, 'HHDFS76290000', {'EXCD': ex, 'NDAY': '3', 'GUBN': '1', 'VOL_RANG': '3', 'KEYB': '', 'AUTH': ''}, 1), f, f'{ex} up5d')
        if r:
            b['up_5d'] = r[1]
        r = safe(lambda: pages(k, 'HHDFS76290000', {'EXCD': ex, 'NDAY': '3', 'GUBN': '0', 'VOL_RANG': '3', 'KEYB': '', 'AUTH': ''}, 1), f, f'{ex} down5d')
        if r:
            b['down_5d'] = r[1]
        br[ex] = b
        x = {}
        r = safe(lambda: pages(k, 'HHDFS76270000', {'EXCD': ex, 'MINX': '9', 'VOL_RANG': '5', 'KEYB': '', 'AUTH': ''}, 1), f2, f'{ex} surge')
        if r:
            x['volume_surge'] = r[1]
        r = safe(lambda: pages(k, 'HHDFS76280000', {'EXCD': ex, 'NDAY': '0', 'VOL_RANG': '5', 'KEYB': '', 'AUTH': ''}, 1), f2, f'{ex} power')
        if r:
            x['buy_power'] = r[1]
        fl[ex] = x
    d = today()
    # 한투 순위는 거래소당 100개에서 멈춘다(11/29 실측 nrec 100) — 100이면 '그 이상'이라 capped로 표시. 순 신고가는 capped 없는 날만 숫자로 쓴다
    summary = {ex: {'new_high': (br[ex].get('new_high') or {}).get('n'), 'new_low': (br[ex].get('new_low') or {}).get('n'),
                    'capped': [nm for nm in ('new_high', 'new_low') if ((br[ex].get(nm) or {}).get('n') or 0) >= 100]} for ex in EX}
    o.put('us_breadth', d, {'summary': summary, 'by_exchange': br}, n=len(br), failed=f)
    o.put('us_flow', d, fl, n=len(fl), failed=f2)
    print('신고가·신저가', summary, '못 받음', len(f))


def news_pages(k, n=3):
    """해외 뉴스 제목. 이 API만 목록이 output2가 아니라 outblock1에 온다(한투 공식 예제 news_title.py).
    12/30까지 output2를 읽어 한 달 내내 0건이었다. 이어 받기는 같은 물음에 tr_cont='N'."""
    rows, seen, cont = [], set(), ''
    p = {'INFO_GB': '', 'CLASS_CD': '', 'NATION_CD': '', 'EXCHANGE_CD': '', 'SYMB': '', 'DATA_DT': '', 'DATA_TM': '', 'CTS': ''}
    for _ in range(n):
        j = k.get('HHPSTH60100C1', p, tr_cont=cont)
        for r in j.get('outblock1') or []:
            key = r.get('news_key') or (r.get('data_dt'), r.get('data_tm'), r.get('title'))
            if key not in seen:
                seen.add(key)
                rows.append(r)
        if j.get('_next') not in ('M', 'F'):
            break
        cont = 'N'
    return rows


def run_us_news(k, o):
    f = []
    rows = safe(lambda: news_pages(k), f, 'news') or []
    if not rows and not f:
        f.append('news 0건(답은 왔는데 비었음)')   # 빈 값을 '못 받음 없음'으로 적지 않는다
    o.put('us_news', today(), rows, failed=f)
    print('해외 뉴스 제목', len(rows))


def run_kr_funds(k, o):
    f = []
    j = safe(lambda: k.get('FHKST649100C0', {'FID_INPUT_DATE_1': ''}), f, 'mktfunds')
    out = (j or {}).get('output') or []
    o.put('kr_funds', today(), out, failed=f)
    print('증시자금', len(out) if isinstance(out, list) else 1)
    try:
        print('증시자금 장부', funds_to_pool(k, o, out))
    except Exception as e:  # noqa: BLE001 — 장부가 막혀도 본 수집(kr_funds.json)은 그대로
        print('증시자금 장부 실패', type(e).__name__, str(e)[:120])


FUNDS_SERIES = {'kis:credit_loan': 'crdt_loan_rmnd', 'kis:cust_deposit': 'cust_dpmn_amt'}   # 신용융자 잔고·고객예탁금(억원)
FUNDS_WANT = 300   # 장부에 이만큼(거래일) 있으면 과거를 더 부르지 않음 — 고리 L-kr-2가 최근 252개 백분위를 봄


def funds_rows(rows):
    """한투 줄들 → {YYYY-MM-DD: 줄}. 두 값이 모두 양수인 날만."""
    m = {}
    for r in rows if isinstance(rows, list) else []:
        d = str(r.get('bsop_date') or '')
        try:
            ok = all(float(r[c]) > 0 for c in FUNDS_SERIES.values())
        except (KeyError, TypeError, ValueError):
            ok = False
        if len(d) == 8 and d.isdigit() and ok:
            m[f'{d[:4]}-{d[4:6]}-{d[6:]}'] = r
    return m


def funds_to_pool(k, o, out, max_calls=5):
    """서버 장부에 신용융자·예탁금을 잇는다(12/25 장기기억 고리 L-kr-2). 값은 서버에만.
    지난날은 ① 원장에 쌓인 날짜별 kr_funds.json ② 날짜를 앞으로 옮겨 가며 다시 부른 값(한 번 100거래일)으로 채운다."""
    import glob
    import json
    from datetime import timedelta
    sys.path.insert(0, os.path.join(HERE, '..', 'data'))
    import ledger
    have = {r['date'] for r in ledger.get_series(['kis:credit_loan'])['kis:credit_loan']}
    m = {}
    if len(have) < FUNDS_WANT:
        for p in sorted(glob.glob(os.path.join(o.ledger or '', 'snap', 'kis', '20??-??-??', 'kr_funds.json'))) if o.ledger else []:
            try:
                m.update(funds_rows(json.load(open(p, encoding='utf-8')).get('data')))
            except (OSError, ValueError):
                continue
    m.update(funds_rows(out))
    calls = 0
    while m and len(have | set(m)) < FUNDS_WANT and calls < max_calls:
        first = min(have | set(m))
        day = (datetime.strptime(first, '%Y-%m-%d') - timedelta(days=1)).strftime('%Y%m%d')
        calls += 1
        try:
            more = funds_rows(k.get('FHKST649100C0', {'FID_INPUT_DATE_1': day}).get('output'))
        except KisError as e:
            print('증시자금 지난날', day, str(e)[:100])
            break
        older = {d: r for d, r in more.items() if d < first}
        if not older:   # 날짜 칸이 먹지 않거나 더 옛날 값이 없음
            print('증시자금 지난날', day, '더 옛 값 없음')
            break
        m.update(older)
    n = 0
    for sid, col in FUNDS_SERIES.items():
        n += ledger.put_series(sid, [{'date': d, 'value': float(m[d][col])} for d in sorted(m)])
    return {'new': n, 'days': len(have | set(m)), 'from': min(have | set(m), default=None), 'calls': calls}


def run_kr_view(k, o):
    f, data = [], {}
    j = safe(lambda: k.get('HHMCM000100C0', {}), f, 'hts-top-view')
    if j:
        data['hts_top_view'] = j.get('output1') or j.get('output') or []
    j = safe(lambda: k.get('FHKST01011800', {'FID_NEWS_OFER_ENTP_CODE': '', 'FID_COND_MRKT_CLS_CODE': '', 'FID_INPUT_ISCD': '',
                                              'FID_TITL_CNTT': '', 'FID_INPUT_DATE_1': '', 'FID_INPUT_HOUR_1': '',
                                              'FID_RANK_SORT_CLS_CODE': '', 'FID_INPUT_SRNO': ''}), f, 'kr news')
    if j:
        data['kr_news'] = j.get('output') or []
    o.put('kr_view', today(), data, n=len(data), failed=f)
    print('HTS 조회 상위', len(data.get('hts_top_view') or []), '· 시황 제목', len(data.get('kr_news') or []))


def run_ping(k, o):
    j = k.get('HHMCM000100C0', {})
    print('한투 연결 됨 — HTS 조회 상위', len(j.get('output1') or j.get('output') or []), '개')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['us-close', 'us-news', 'kr-funds', 'kr-view', 'ping'])
    root = os.environ.get('RUNNER_ROOT', '/srv/seoks')
    ap.add_argument('--share', default=os.path.join(root, 'share', 'kis'))
    ap.add_argument('--state', default=os.path.join(root, 'state', 'kis'))
    ap.add_argument('--ledger', default=None)
    a = ap.parse_args()
    t0 = time.time()
    k, o = Kis(a.state), Out(a, src='kis')
    rc = 0
    try:
        {'us-close': run_us_close, 'us-news': run_us_news, 'kr-funds': run_kr_funds,
         'kr-view': run_kr_view, 'ping': run_ping}[a.mode](k, o)
    except KisError as e:
        print('한투 오류:', e)
        rc = 1
    api_log(o, k.calls, k.errors, f'kis-{a.mode}', 'kis', time.time() - t0, '무료(한국투자증권 Open API, 조회만)')
    gho = os.environ.get('GITHUB_OUTPUT')
    if gho:
        with open(gho, 'a') as fh:
            fh.write(f'failed={len(o.failed) or "없음"}\n')
    if o.failed:
        print('못 받은 것', len(o.failed), '예:', '; '.join(o.failed[:5]))
    print(f'한투 {a.mode} 끝 — 파일 {len(o.written)}개, 호출 {sum(k.calls.values())}번, {time.time() - t0:.0f}초')
    return rc


if __name__ == '__main__':
    sys.exit(main())
