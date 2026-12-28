#!/usr/bin/env python3
"""지금 울려 있는 위험 공시 목록. 표준 라이브러리만.
  SEC_UA=... python now.py 2027-01-02 [--out 폴더]      SEC에서 바로 받아 now_2027-01-02.csv를 만든다(약 10분)
  python now.py 2026-12-22 --src 폴더 [--out 폴더]        받아 둔 trig_filings_*.csv.gz로 만든다(SEC에 붙지 않음)
  python now.py test
날짜는 한국 날짜. 그날 18:00(한국)까지 접수된 공시만, 그 앞 90일치를 싣는다. 그 시각 전에 돌리거나, 자료가 그때까지 닿지 않거나,
받지 못한 회사가 1%를 넘으면 파일을 만들지 않는다(쓰는 쪽은 "자료 없음"). 곁의 now_날짜.json에 받은 때와 빠진 회사를 적는다.
대상은 그날의 S&P 500 회사뿐이다(석스님 2026-12-22). 명단은 sp500/members_history.csv, 거래대금은 pc/universe.json(적힌 날의 값).
S&P 500 안에서는 다섯 다 앞으로의 하락을 뚜렷이 알리지 못했다(MAP.md). 그래서 이 목록은 "기록만"이며 경보가 아니다."""
import argparse, csv, datetime as dt, glob, gzip, io, json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); UTC = dt.timezone.utc; KST = dt.timezone(dt.timedelta(hours=9))
RULE = [('B4 재무제표를 믿지 말라', {'4.02'}, set()), ('D10 빚 조기상환 통지', {'2.04'}, set()), ('B13 상장 유지 경고', {'3.01'}, set()), ('B10 등록 없는 주식 발행', {'3.02'}, {'2.01'})]
HEAD = ['방아쇠', '티커', '접수(미 동부)', '하루거래대금_백만', '뒤에_보고서', '원문']


def et(u):
    """UTC → 미국 동부(3월 둘째 일요일~11월 첫 일요일은 서머타임)"""
    sun = lambda m, k: next(d for d in (dt.datetime(u.year, m, x) for x in range(1 + 7 * (k - 1), 8 + 7 * (k - 1))) if d.weekday() == 6)
    n = u.replace(tzinfo=None); s = sun(3, 2) + dt.timedelta(hours=7) <= n < sun(11, 1) + dt.timedelta(hours=6)
    return n - dt.timedelta(hours=4 if s else 5)


def rows(t, cik, dv, F, cut):
    """F: [(양식, 접수 UTC, 항목, 접수번호)]. cut까지 접수된 것만 본다"""
    F = sorted({f for f in F if f[1] <= cut}, key=lambda f: f[1]); lo = cut - dt.timedelta(days=90); out = []
    for form, a, items, an in F:
        if a < lo: continue
        s = {q.strip() for q in items.split(',')}; n = [k for k, y, x in RULE if form == '8-K' and s & y and not s & x]; rep = ''
        if form in ('NT 10-K', 'NT 10-Q'):
            n = ['B6 보고서 지연']; rep = next((et(b).strftime('%Y-%m-%d') for g, b, _, _ in F if g in ('10-Q', '10-K') and b > a), '')
        for k in n: out.append([k, t, et(a).strftime('%Y-%m-%d %H:%M'), dv, rep, f"https://www.sec.gov/Archives/edgar/data/{cik}/{an.replace('-', '')}/{an}-index.htm"])
    return out


def members(date, dv, path=None):
    """그날의 S&P 500: {티커: (회사 번호, 거래대금)}. 주식 종류가 둘인 회사는 한 번만"""
    out = {}; seen = set()
    for r in csv.DictReader(open(path or os.path.join(HERE, 'sp500', 'members_history.csv'), encoding='utf-8')):
        if r['cik'] and r['start'] <= date and (not r['end'] or date < r['end']) and (c := int(float(r['cik']))) not in seen: seen.add(c); out[r['ticker'].replace('.', '-')] = (c, dv.get(c, ''))
    if len(out) < 480: sys.exit(f'자료 없음: S&P 500 명단이 {len(out)}곳뿐')
    return out


def fetch(cik, ua):
    for i in range(4):
        time.sleep(.15 + 5 * i)
        try:
            r = urllib.request.urlopen(urllib.request.Request('https://data.sec.gov/submissions/CIK%010d.json' % cik, headers={'User-Agent': ua, 'Accept-Encoding': 'gzip'}), timeout=60)
            b = r.read(); q = json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b)['filings']['recent']
            return list(zip(q['form'], map(when, q['acceptanceDateTime']), q['items'], q['accessionNumber']))
        except Exception:  # noqa: BLE001
            pass
    return None


when = lambda s: dt.datetime.fromisoformat(s[:19]).replace(tzinfo=UTC)


def main():
    p = argparse.ArgumentParser(); p.add_argument('date'); p.add_argument('--src'); p.add_argument('--out', default=HERE); a = p.parse_args()
    d = dt.date.fromisoformat(a.date); cut = dt.datetime(d.year, d.month, d.day, 18, tzinfo=KST).astimezone(UTC); start = dt.datetime.now(UTC)
    U = json.load(open(os.path.join(HERE, 'pc', 'universe.json'), encoding='utf-8')); C = members(a.date, {v[0]: v[1] for v in U['tickers'].values()}); miss = []; out = []; last = ''
    if a.src:
        by = {}; who = {c: t for t, (c, _) in C.items()}
        for f in sorted(glob.glob(os.path.join(a.src, 'trig_filings_*.csv.gz'))):
            for r in csv.reader(io.TextIOWrapper(gzip.open(f), encoding='utf-8')):
                last = max(last, r[5])
                t = who.get(int(r[1]))
                if t and r[3] in ('8-K', 'NT 10-K', 'NT 10-Q', '10-Q', '10-K'): by.setdefault(t, []).append((r[3], when(r[5]), r[7], r[8]))
        if not last or when(last) < cut - dt.timedelta(hours=14): sys.exit(f'자료 없음: 받아 둔 공시가 {last}까지뿐')
        miss = [t for t in C if t not in by]
    else:
        if start < cut: sys.exit('자료 없음: 아직 그날 18시(한국)가 되지 않음')
        ua = os.environ.get('SEC_UA', '').strip() or sys.exit('SEC_UA가 없습니다'); by = {}
        for n, (t, (cik, _)) in enumerate(C.items()):
            by[t] = fetch(cik, ua)
            if by[t] is None: miss.append(t); del by[t]
            if n % 200 == 0: print(n, len(C), len(miss), '실패', flush=True)
            if len(miss) > .01 * len(C): sys.exit(f'자료 없음: 받지 못한 회사가 1%를 넘음({len(miss)}곳)')
    for t, F in by.items(): out += rows(t, C[t][0], C[t][1], F, cut)
    out.sort(key=lambda r: (r[0], r[2], r[1])); path = os.path.join(a.out, f'now_{a.date}.csv')
    with open(path + '.tmp', 'w', newline='', encoding='utf-8') as f: csv.writer(f, lineterminator='\n').writerows([HEAD] + out)
    os.replace(path + '.tmp', path)
    json.dump(dict(날짜=a.date, 여기까지_UTC=cut.isoformat(), 만든때_UTC=start.isoformat(timespec='seconds'), 자료='받아 둔 파일' if a.src else 'SEC', 회사=len(C), 빠진회사=miss, 거래대금_날짜=U['asof'], 줄=len(out)),
              open(path[:-3] + 'json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(path, len(out), '줄, 빠진 회사', len(miss))


if __name__ == '__main__':
    if sys.argv[1:] == ['test']:
        T = lambda s: when(s); c = T('2026-12-22T09:00:00'); F = [('8-K', T('2026-12-22T08:59:00'), '3.01,9.01', 'a-1'), ('8-K', T('2026-12-22T09:01:00'), '4.02', 'a-2'), ('8-K', T('2026-12-01T12:00:00'), '3.02,2.01', 'a-3'),
                                                                 ('NT 10-Q', T('2026-12-04T21:45:00'), '', 'a-4'), ('10-Q', T('2026-12-09T21:41:00'), '', 'a-5'), ('8-K', T('2026-09-01T00:00:00'), '4.02', 'a-6')]
        r = rows('X', 1, 5, F, c); assert [(x[0][:3], x[4]) for x in r] == [('B6 ', '2026-12-09'), ('B13', '')], r
        assert rows('X', 1, 5, F, T('2026-12-08T00:00:00'))[0][4] == '' and et(T('2026-07-01T12:00:00')).hour == 8 and et(T('2026-11-01T06:30:00')).hour == 1 and et(T('2026-03-08T06:59:00')).hour == 1; sys.exit('시험 통과')
    main()
