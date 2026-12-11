"""Seoks 신선도 감시 — 모든 앱의 공개 자료가 '지금 있어야 할 날짜'인지 확인한다.

사용: python3 core/fresh/check.py [--now 2026-11-27T07:30+09:00]
결과: core/fresh/status.json (화면·알림이 읽음), 표준 출력에 한 줄 요약.
GitHub 액션 core-fresh.yml이 하루 여러 번 돌린다. 토큰을 쓰지 않는다(Claude 없음).
"""
import json, os, re, sys, datetime as dt, urllib.request
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import ghfetch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
KST, ET = ZoneInfo('Asia/Seoul'), ZoneInfo('America/New_York')
CAL = json.load(open(os.path.join(ROOT, 'core', 'calendar.json')))
FEEDS = json.load(open(os.path.join(HERE, 'feeds.json')))
US_CLOSED, US_HALF = set(CAL['us']['closed']), set(CAL['us']['half_days'])
KR_CLOSED = set(CAL['kr']['closed'])


def now_kst():
    for i, a in enumerate(sys.argv):
        if a == '--now':
            return dt.datetime.fromisoformat(sys.argv[i + 1]).astimezone(KST)
    return dt.datetime.now(KST)


NOW = now_kst()


def us_trading(d): return d.weekday() < 5 and d.isoformat() not in US_CLOSED
def kr_trading(d): return d.weekday() < 5 and d.isoformat() not in KR_CLOSED


def us_close(d):
    h, m = (13, 0) if d.isoformat() in US_HALF else (16, 0)
    return dt.datetime.combine(d, dt.time(h, m), ET)


def us_open(d): return dt.datetime.combine(d, dt.time(9, 30), ET)


def expected_us_eod(delay_min):
    d = NOW.astimezone(ET).date()
    for _ in range(12):
        if us_trading(d) and us_close(d) + dt.timedelta(minutes=delay_min) <= NOW:
            return d
        d -= dt.timedelta(days=1)


def edition_day(k):  # 한국 아침 신문: 바로 전날(미국 날짜) 정규장이 열렸으면 낸다
    return us_trading(k - dt.timedelta(days=1))


def at_kst(d, hhmm, grace=0):
    h, m = map(int, hhmm.split(':'))
    return dt.datetime.combine(d, dt.time(h, m), KST) + dt.timedelta(minutes=grace)


def expected_edition(f):
    k = NOW.date()
    for _ in range(12):
        if edition_day(k) and at_kst(k, f['publish'], f.get('grace_min', 0)) <= NOW:
            return k
        k -= dt.timedelta(days=1)


def expected_weekly(f):
    k = NOW.date()
    for _ in range(21):
        if k.weekday() == 5 and at_kst(k, f['publish'], f.get('grace_min', 0)) <= NOW:
            week = [k - dt.timedelta(days=i) for i in range(1, 6)]
            if any(us_trading(x) for x in week):
                return k
        k -= dt.timedelta(days=1)


def expected_kr(f):
    k = NOW.date()
    for _ in range(12):
        if kr_trading(k) and at_kst(k, f.get('ready', '23:59')) <= NOW:
            return k
        k -= dt.timedelta(days=1)


def fetch(url):
    hdr = {'User-Agent': 'seoks-core-fresh', 'Cache-Control': 'no-cache'}
    if 'api.github.com' in url and os.environ.get('GITHUB_TOKEN'):
        hdr['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    sep = '&' if '?' in url else '?'
    u = url if 'api.github.com' in url else f"{url}{sep}t={int(NOW.timestamp())}"
    if 'api.github.com' in url:
        with urllib.request.urlopen(urllib.request.Request(u, headers=hdr), timeout=30) as r:
            return json.loads(r.read().decode('utf-8'))
    # Pages·raw가 막혀도 GitHub API로 같은 파일을 읽는다(core/tools/ghfetch.py, O-hq-5)
    return json.loads(ghfetch.get_bytes(u, 30, hdr).decode('utf-8'))


def pdate(s):
    s = str(s)
    if re.fullmatch(r'\d{8}', s):
        return dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    return dt.date.fromisoformat(s[:10])


def pdt(s):
    s = str(s).replace('Z', '+00:00')
    return dt.datetime.fromisoformat(s)


def actual(f, data):
    g = f['get']
    if g.startswith('path:'):  # 'path:daily.us.asof' — 공동 시세 풀 요약처럼 안쪽 칸
        v = data
        for k in g[5:].split('.'):
            v = v[k]
        return pdt(v) if f['kind'] == 'intraday' else pdate(v)
    if g.startswith('item:'):
        _, key, fld = g.split(':')
        it = next(x for x in data['items'] if x.get('k') == key)
        return pdate(it[fld])
    if g == 'bars_last':
        return pdate(data['bars'][-1][0])
    if g.startswith('commit:'):
        word = g.split(':', 1)[1]
        ds = []
        for c in data:
            m = re.search(word + r'\s*(\d{4}-\d{2}-\d{2})', c['commit']['message'])
            if m:
                ds.append(pdate(m.group(1)))
        return max(ds) if ds else None
    v = data[g]
    if f['kind'] == 'intraday':
        return pdt(v)
    return v if f['kind'] == 'series' else pdate(v)


def check(f):
    row = {'id': f['id'], 'app': f['app'], 'owner': f.get('owner', ''), 'retry': f.get('retry')}
    try:
        data = fetch(f['url'])
        got = actual(f, data)
    except Exception as e:  # 읽기 실패도 알린다
        row.update(state='unknown', msg=f'읽기 실패: {type(e).__name__}')
        return row
    k = f['kind']
    if k == 'intraday':
        d = NOW.astimezone(ET).date()
        live = us_trading(d) and us_open(d) + dt.timedelta(minutes=30) <= NOW <= us_close(d) + dt.timedelta(minutes=30)
        age = (NOW - got).total_seconds() / 60
        row.update(actual=got.astimezone(KST).strftime('%m-%d %H:%M'), expected=f"장중 {f['max_age_min']}분 이내" if live else '장 밖(검사 안 함)')
        row['state'] = 'late' if live and age > f['max_age_min'] else 'ok'
        row['msg'] = f'{age:.0f}분 전 값' if live else ''
        return row
    if k == 'series':
        bad = []
        for key, lag in f['max_lag_days'].items():
            if key in got:
                a = pdate(got[key])
                gap = (NOW.date() - a).days
                # 평일 미국 휴장일(월요일 휴일 뒤 수요일 등)만큼은 늦어도 묵음이 아님 — 일간 지표 오경보 막기(12/1 ⑨)
                gap -= sum(1 for i in range(1, gap + 1) if (a + dt.timedelta(days=i)).weekday() < 5 and (a + dt.timedelta(days=i)).isoformat() in US_CLOSED)
                if gap > lag:
                    bad.append(f'{key} {got[key]}({gap}일)')
        row.update(expected='지표별 허용 지연 안', actual=f'{len(got)}개 지표', state='warn' if bad else 'ok', msg=', '.join(bad))
        return row
    exp = {'us_eod': lambda: expected_us_eod(f['delay_min']), 'edition': lambda: expected_edition(f),
           'weekly': lambda: expected_weekly(f), 'kr_eod': lambda: expected_kr(f)}[k]()
    row.update(expected=exp.isoformat() if exp else None, actual=got.isoformat() if got else None)
    if got is None:
        row.update(state='unknown', msg='날짜를 찾지 못함')
    elif exp and got < exp:
        lag = sum(1 for i in range((exp - got).days) if (us_trading if k != 'kr_eod' else kr_trading)(got + dt.timedelta(days=i + 1)))
        row.update(state='late', msg=f'{lag}거래일 늦음' if k in ('us_eod', 'kr_eod') else '최신 호 없음')
    else:
        row.update(state='ok', msg='')
        # 판을 만든 시각도 본다(O-hq-12월2일준비 ⑥): 12/1 05:04 장중 Picker 판이 asof만 그날이라 'ok'로 통과했다.
        # made가 그 날짜 미국 마감(뉴욕 16:00 = KST 06:00, 서머타임이면 05:00·반일장 13:00) + made_grace_min 전이면 장중 판 → 늦음(다시 돌리기)
        if f.get('made_url') and got:
            try:
                md = data if f['made_url'] == f['url'] else fetch(f['made_url'])
                if str(md.get('asof', got.isoformat()))[:10] == got.isoformat() and md.get(f.get('made_key', 'made')):
                    made = pdt(md[f.get('made_key', 'made')]).astimezone(KST)
                    cl = us_close(got).astimezone(KST) + dt.timedelta(minutes=f.get('made_grace_min', 3))
                    row['made'] = made.strftime('%m-%d %H:%M')
                    if made < cl:
                        row.update(state='late', msg=f'장중 판 — 만든 때 {made:%m-%d %H:%M} KST < 미국 마감 뒤 {cl:%H:%M}')
            except Exception as e:  # 만든 시각을 못 읽으면 날짜 판정만
                row['msg'] = f'만든 시각 못 읽음: {type(e).__name__}'
    return row


def soften(f, row):
    """새 감시 줄 시험 기간(feeds.json soft_until 'YYYY-MM-DD' 그날까지): 늦음·읽기 실패를 '주의'로만 낸다.
    배포나 새 칸(px_date)이 생기기 전에 '늦음'으로 소리치지 않게 — 날짜가 지나면 저절로 보통 줄이 된다(O-hq-시세판정점검 12/1)."""
    su = f.get('soft_until')
    if su and row.get('state') in ('late', 'unknown') and NOW.date() <= pdate(su):
        row['msg'] = (row.get('msg') or '') + f' (시험 줄 ~{su}: 주의로만)'
        row['state'] = 'warn'
    return row


def price_check():
    pc = FEEDS['price_check']; out = []
    try:
        uni = {x['k']: x for x in fetch('https://hangseokemail-spec.github.io/stock/data/universe.json')['items']}
    except Exception:
        uni = {}
    for t in pc['tickers']:
        src = {}
        try:
            p = fetch(f'https://hangseokemail-spec.github.io/chart/data/t/{t}.json'); src['Picker'] = (p['asof'], p['price'])
        except Exception:
            pass
        if t in uni:
            src['Stock'] = (pdate(uni[t]['e']).isoformat(), uni[t]['p'])
        try:
            # 화면이 실제로 읽는 seoks.app 배포 사본 먼저(O-top100-묵음 12/1), 안 되면 data 갈래(API)
            try:
                h = fetch(f'https://seoks.app/top100/gh-data/hist/{t}.json')
            except Exception:
                h = fetch(f'https://raw.githubusercontent.com/hangseokemail-spec/top100/data/hist/{t}.json')
            b = h['bars'][-1]; src['TOP100'] = (b[0], b[4])
        except Exception:
            pass
        dates = {v[0] for v in src.values()}
        newest = max(dates) if dates else None
        behind = [k for k, v in src.items() if v[0] != newest]
        # Stock 시세는 마감 + stock_grace_min 뒤(약 08:30 KST)에 올리는 게 정상 — 그 전엔 하루 전 값이어도 '늦음'이 아니다
        # (12/11 07:37 점검이 07:52 갱신 전 값을 늦음으로 알린 오탐, 전략실 편지로 고침). stock 줄(feeds.json delay_min)과 같은 기준.
        g = pc.get('stock_grace_min')
        if g and 'Stock' in behind:
            exp = expected_us_eod(g)
            if exp and src['Stock'][0] >= exp.isoformat():
                behind.remove('Stock')
        same = [v[1] for v in src.values() if v[0] == newest]
        spread = (max(same) / min(same) - 1) * 100 if len(same) > 1 and min(same) > 0 else 0
        state = 'late' if behind else ('mismatch' if spread > pc['tol_pct'] else 'ok')
        out.append({'ticker': t, 'state': state, 'newest': newest, 'behind': behind, 'spread_pct': round(spread, 2),
                    'src': {k: {'date': v[0], 'close': v[1]} for k, v in src.items()}})
    return out


def main():
    items = [soften(f, check(f)) for f in FEEDS['feeds']]
    prices = price_check()
    # 내용 기준 검사(O-hq-12월2일준비 ⑤, core/fresh/content.py): 날짜가 맞아도 안의 숫자(코스피·VIX·10년물·S&P·공포탐욕)가 묵었나
    try:
        import content
        cont = content.rows(NOW)
    except Exception as e:  # 내용 검사가 깨져도 날짜 감시는 낸다
        cont = [{'id': 'content', 'app': '내용 검사', 'kind': 'content', 'state': 'skip', 'msg': f'검사 실패: {type(e).__name__}'}]
    items += cont
    bad = [i for i in items if i['state'] in ('late', 'unknown')]
    warn = [i for i in items if i['state'] == 'warn'] + [p for p in prices if p['state'] != 'ok']
    st = {'checked_at': NOW.strftime('%Y-%m-%d %H:%M KST'), 'ok': not bad, 'items': items, 'prices': prices,
          'retry': sorted({i['retry'] for i in bad if i.get('retry')}),
          'content_warn': [i['id'] for i in cont if i['state'] == 'warn'],
          'summary': ('모두 최신' if not bad and not warn else f"늦음 {len(bad)} · 주의 {len(warn)}")
                     + (f" (내용 {sum(1 for i in cont if i['state'] == 'warn')})" if any(i['state'] == 'warn' for i in cont) else '')}
    json.dump(st, open(os.path.join(HERE, 'status.json'), 'w'), ensure_ascii=False, indent=1)
    print(st['checked_at'], st['summary'])
    for i in items:
        print(f"  {i['state']:7} {i['app']:<18} 기대 {i.get('expected')} / 실제 {i.get('actual')} {i.get('msg','')}")
    for p in prices:
        print(f"  가격 {p['state']:8} {p['ticker']:5} 최신 {p['newest']} 늦은 곳 {p['behind']} 차이 {p['spread_pct']}%")
    gh = os.environ.get('GITHUB_OUTPUT')
    if gh:
        with open(gh, 'a') as fh:
            fh.write(f"retry={' '.join(st['retry'])}\nbad={len(bad)}\nwarn={len(warn)}\n")


if __name__ == '__main__':
    main()
