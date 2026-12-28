#!/usr/bin/env python3
"""feed-macro — FRED 지표·발표 일정 + Nasdaq 실적 달력 (새 판 3번, 2026-12-02).

- FRED 지표(series fred:<id>): 관측일마다 값, known_at = 그 값이 처음 실린 날(realtime_start).
- FRED 발표 일정(calendar kind 'macro'): 앞으로 30일, 시장에 중요한 발표만.
- Nasdaq 실적 달력(calendar kind 'earnings'): 앞으로 14일, 공통 종목 키에 있는 종목만.
  EPS 추정치는 날마다 사진으로 쌓는다(series nasdaq:epsfc_<종목>) — 추정치가 바뀌는 흐름을 보려고.
  Nasdaq은 비공식 주소라 막힌 날은 빈칸으로 두고 실패로만 적는다.

환경: FRED_KEY.   python3 core/data/feed_macro.py
"""
import datetime as dt
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feed  # noqa: E402
import ledger  # noqa: E402

FRED_SERIES = {  # id: (설명, 축·쓰는 곳)
    'DGS10': '미 10년물 금리', 'DGS2': '미 2년물 금리', 'T10Y2Y': '10년−2년', 'T10Y3M': '10년−3개월',
    'DFF': '연방기금 실효금리', 'BAMLH0A0HYM2': '하이일드 스프레드', 'WALCL': '연준 총자산',
    'RRPONTSYD': '역레포 잔액', 'WTREGEN': '재무부 일반계정(TGA)', 'DTWEXBGS': '달러 지수(광의)',
    'VIXCLS': 'VIX', 'CPIAUCSL': '소비자물가(CPI)', 'PCEPILFE': '근원 PCE 물가', 'UNRATE': '실업률', 'ICSA': '신규 실업수당 청구',
    # 12/8 O-hq-실적레이더: 실적 레이더 거시 배경(레이더는 새로 모으지 않고 풀에서 읽음)
    'BAMLC0A0CM': '투자등급 회사채 스프레드', 'RSAFS': '소매판매', 'GACDFSA066MSFRBPHI': '필라델피아 연준 제조업 지수(ISM 대용)',
    # 12/8 O-hq-Flow신선도 2: 풍향계 Flow가 FRED를 직접 부르지 않고 풀에서 읽게(seoks data/pool_map.json)
    'EFFR': '연방기금 실효금리(영업일, DFF와 정의 다름)', 'M2SL': 'M2 통화량(월간)', 'TOTBKCR': '은행 신용 총액(H.8 주간)',
    'NFCI': '시카고 연준 금융여건지수(주간)', 'VXVCLS': 'VIX 3개월(VIX3M)',
    # 12/25 시장국면: 글로벌 리포트가 인용한 통계를 공식 값으로 확인(core/regime/series.json)
    'PAYEMS': '비농업 고용', 'JTSJOL': '구인 건수', 'CPILFESL': '근원 소비자물가', 'DRTSCILM': '대기업 대출 기준을 조인 은행 비율(분기)', 'BUSLOANS': '은행의 기업 대출(월간)',
    'DRBLACBS': '기업 대출 연체율(분기)', 'DRCCLACBS': '신용카드 연체율(분기)', 'CP': '미국 기업 세후 이익(분기)',
}
RELEASES = {10: 'CPI', 50: '고용보고서', 53: 'GDP', 54: '개인소득·PCE', 46: 'PPI', 9: '소매판매', 13: '산업생산',
            180: '주간 실업수당 청구', 101: 'FOMC 성명'}


def fred(path, **q):
    q.update(api_key=os.environ['FRED_KEY'], file_type='json')
    return feed.get(f'https://api.stlouisfed.org/fred/{path}?' + urllib.parse.urlencode(q))


def fred_series(errs):
    n = 0
    for sid, desc in FRED_SERIES.items():
        try:
            last = ledger.get_series([f'fred:{sid}']).get(f'fred:{sid}') or []  # 목록으로(문자열이면 늘 빈 값 → 매번 2015년부터 다시 받던 것, 12/9 고침)
            start = (dt.date.fromisoformat(last[-1]['date']) - dt.timedelta(days=60)).isoformat() if last else '2015-01-01'
            obs = fred('series/observations', series_id=sid, observation_start=start).get('observations', [])
            rows = [{'date': o['date'], 'value': o['value'], 'known_at': o.get('realtime_start') or o['date']}
                    for o in obs if o.get('value') not in ('.', '', None)]
            n += ledger.put_series(f'fred:{sid}', rows)
            if not last:
                ledger.register(f'fred:{sid}', src='fred', freq='원천 주기', note=desc,
                                history='2015~ (known_at은 지금 판의 realtime_start — 과거 빈티지는 아님)')
        except Exception as e:  # noqa
            errs.append(f'fred {sid}: {e}'[:120])
    return n


def fred_calendar(errs):
    t0 = feed.now().date()
    end = (t0 + dt.timedelta(days=45)).isoformat()
    try:
        rows = []
        for rid in RELEASES:                                    # 지표마다 따로 묻는다. 모든 발표를 한꺼번에 받으면 줄 수에 걸려 뒤쪽 일정이 말없이 빠질 수 있다
            d = fred('release/dates', release_id=rid, realtime_start=t0.isoformat(), realtime_end='9999-12-31',
                     include_release_dates_with_no_data='true', sort_order='asc', limit=1000)
            rows += [{'release_id': rid, 'date': r['date']} for r in d.get('release_dates', []) if t0.isoformat() <= r['date'] <= end]
    except Exception as e:  # noqa
        errs.append(f'fred 일정: {e}'[:120])
        return 0
    items = [{'date': r['date'], 'kind': 'macro', 'title': RELEASES[r['release_id']], 'release_id': r['release_id']}
             for r in rows if r.get('release_id') in RELEASES]
    return ledger.put_calendar(items, 'fred')


def nasdaq(errs):
    want = {s['sym'] for s in feed.symbols() if s.get('type') == 'stock'}
    t0 = feed.now().date()
    items, snaps, bad = [], 0, 0
    for k in range(15):
        d = t0 + dt.timedelta(days=k)
        if d.weekday() >= 5:
            continue
        try:
            js = feed.get(f'https://api.nasdaq.com/api/calendar/earnings?date={d.isoformat()}',
                          headers={'Accept': 'application/json, text/plain, */*', 'Origin': 'https://www.nasdaq.com',
                                   'Referer': 'https://www.nasdaq.com/'}, tries=2, timeout=25)
        except Exception as e:  # noqa
            bad += 1
            if bad == 1:
                errs.append(f'nasdaq {d}: {e}'[:120])
            continue
        for r in (js.get('data') or {}).get('rows') or []:
            sym = (r.get('symbol') or '').upper()
            if sym not in want:
                continue
            est = (r.get('epsForecast') or '').replace('$', '').replace('(', '-').replace(')', '').strip()
            when = {'time-pre-market': '장 전', 'time-after-hours': '장 마감 뒤'}.get(r.get('time'), '')
            items.append({'date': d.isoformat(), 'time': when, 'kind': 'earnings', 'title': f'{sym} 실적', 'syms': [sym],
                          'est': est or None, 'quarter': r.get('fiscalQuarterEnding')})
            if est:
                snaps += ledger.put_series(f'nasdaq:epsfc_{sym}', [{'date': t0.isoformat(), 'value': est,
                                                                     'known_at': feed.now().isoformat(timespec='seconds')}])
    if items or not bad:
        ledger.put_calendar(items, 'nasdaq')   # 다 막힌 날은 지난 일정을 지우지 않는다
    return len(items), snaps, bad


def main():
    errs = []
    ser = fred_series(errs) if os.environ.get('FRED_KEY') else 0
    if not os.environ.get('FRED_KEY'):
        errs.append('FRED_KEY 없음')
    cal = fred_calendar(errs) if os.environ.get('FRED_KEY') else 0
    earn, snaps, bad = nasdaq(errs)
    ok = bool(os.environ.get('FRED_KEY')) and len([e for e in errs if e.startswith('fred')]) <= 2
    feed.report('feed-macro', ok, fred_rows_added=ser, macro_dates=cal, earnings_dates=earn, eps_snapshots=snaps,
                nasdaq_failed_days=bad, errors=len(errs), error_sample=errs[:5])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
