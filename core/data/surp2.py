#!/usr/bin/env python3
"""실적 '예상 대비' 두 번째 집계 — 야후 0분기 컨센서스로 Finnhub 무료 예상치를 맞춰 본다 (B 일감 20261211-1950, 전략실 12/11 19:50).

까닭: Finnhub 무료 예상치는 LSEG·FactSet 컨센서스와 1~2%씩 달라 부호까지 뒤집혔다(AVGO 매출 Finnhub 대비 −0.4%, LSEG 대비 +1.6%).
야후 earnings_estimate·revenue_estimate '0q' 평균(서버 yf-est가 화~토 08:45 KST에 받음)은 LSEG와 거의 같다(AVGO 매출 348.9억 대 348.8억 달러).
일감이 말한 Finviz 스냅샷(seoks-ledger snap/finviz/screener.csv)은 4화면 43열에 EPS·Sales Surprise 열이 없어 야후를 두 번째로 쓴다.

  1) 스냅샷: yf_est.py run이 끝날 때 snap(hub, data) — 종목별 [KST 날짜, 0q EPS 평균, 0q 매출 평균]을 core/data/yf_est_q0.json에 하루 한 줄(45일 보관).
  2) 맞춰 보기: finnhub.py earnings가 저장 직전 merge(hub, cols, rows) — 실제치가 있는 줄마다 '발표 전' 마지막 스냅샷을 고른다.
     발표 전 = 스냅샷 KST 날짜 ≤ 미국 발표일(08:45 KST는 그 미국 날짜 전날 저녁 — 장 전·장 뒤 모두 발표 전).
     같은 분기인지: 야후 값이 Finnhub 예상치와 25% 넘게 다르면 다른 분기로 보고 버림('분기 다름').
     12/11 수신기 판정 1: 고른 스냅샷이 발표일보다 3일 넘게 앞서면 버림('스냅샷 묵음'), 두 예상치가 EPS 5%·매출 3% 넘게 다르면
     값은 두되 그 칸 surp_agree = false('집계 엇갈림' — 어느 컨센서스가 맞는지 모르니 한쪽 숫자로 단정하지 않음).
  붙는 열(기존 열 뒤): eps_surp2 · rev_surp2(야후 예상 대비 %, 소수 둘째) · surp_src2('yahoo-0q <날짜>' 또는 None) ·
     surp_agree([EPS, 매출] — 두 집계 부호가 같으면 true, 다르면 false, 둘째가 없으면 null)
  화면 규칙(brief/desk.js surpPair): false → '집계 엇갈림' · true → 두 값 중 절댓값이 작은 쪽(±3% 안쪽은 '예상 수준') · null → Finnhub 값만(±3% 규칙).

    python3 core/data/surp2.py merge --hub .      # 지금 earnings_cal.json에 열만 다시 붙임(Finnhub 안 부름)
    python3 core/data/surp2.py seed --hub . <yf_est.json>...   # 지난 yf_est.json 판(git show)으로 스냅샷 채우기 — 판의 at 날짜로
    python3 core/data/surp2.py selftest
"""
import datetime as dt
import json
import os
import sys

KEEP_DAYS = 45
MAXGAP = 0.25          # 야후·Finnhub 예상치가 이만큼 넘게 다르면 다른 분기로 보고 값을 버림
GAP_EPS, GAP_REV = 0.05, 0.03   # 12/11 수신기 판정 1(1954 ADBE): 이 문턱을 넘으면 값은 두되 '집계 엇갈림'(surp_agree false) — 화면 표시 규칙(사전등록 대상 아님)
STALE_DAYS = 3         # 고른 발표 전 스냅샷이 미국 발표일보다 이만큼 넘게 앞서면 버림('스냅샷 묵음')
NEW_COLS = ['eps_surp2', 'rev_surp2', 'surp_src2', 'surp_agree']


def _p(hub, name):
    return os.path.join(hub, 'core', 'data', name)


def _load(p, default):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return default


def _save(p, obj):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    os.replace(tmp, p)


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else None


def _at_utc(day, at):
    if at:
        return at
    return (dt.datetime.fromisoformat(day + 'T08:45:00+09:00')).astimezone(dt.timezone.utc).isoformat(timespec='minutes')


def snap(hub, data, day=None, at=None):
    """yf_est data(종목 → 받은 칸) → yf_est_q0.json에 하루 한 줄 [KST 날짜, EPS, 매출, 받은 UTC 시각].
    같은 날 다시 돌면 **앞 줄을 지킴**(늦게 다시 받은 값이 발표 뒤일 수 있어서 — 12/11 두 번째 시각 GPT).
    파일이 있는데 못 읽으면 덮지 않고 멈춤(이력 보존)."""
    now = dt.datetime.now(dt.timezone.utc)
    day = day or now.astimezone(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    at = _at_utc(day, at) if (at or day != now.astimezone(dt.timezone(dt.timedelta(hours=9))).date().isoformat()) else now.isoformat(timespec='minutes')
    p = _p(hub, 'yf_est_q0.json')
    if os.path.exists(p):
        try:
            cur = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError) as e:
            raise RuntimeError(f'yf_est_q0.json 못 읽음({type(e).__name__}) — 덮지 않음')
    else:
        cur = {}
    q = cur.get('data') or {}
    for t, r in (data or {}).items():
        e = _num(((r.get('earnings_estimate') or {}).get('0q') or {}).get('avg'))
        s = _num(((r.get('revenue_estimate') or {}).get('0q') or {}).get('avg'))
        if e is None and s is None:
            continue
        lst = list(q.get(t, []))
        if any(x[0] == day for x in lst):
            continue
        lst.append([day, e, s, at])
        q[t] = sorted(lst)
    cut = (dt.date.fromisoformat(day) - dt.timedelta(days=KEEP_DAYS)).isoformat()
    q = {t: [x for x in v if x[0] >= cut] for t, v in q.items()}
    q = {t: v for t, v in q.items() if v}
    _save(p, {'at': day, 'source': 'yfinance 0q 평균(core/data/yf_est.json에서)', 'mode': 'shadow',
              'note': '실적 예상 대비 두 번째 집계용 — core/data/surp2.py', 'cols': ['kst_date', 'eps0q', 'rev0q', 'at_utc'], 'data': q})
    return len(q)


def _surp(a, e):
    if a is None or not e:
        return None
    return (a / e - 1) * 100 * (-1 if e < 0 else 1)


def _sgn(v):
    return 0 if v is None or v == 0 else (1 if v > 0 else -1)


def pair(fh, yh):
    """두 집계 → (agree, 화면 값). 화면 값은 같은 부호일 때 절댓값이 작은 쪽."""
    if fh is None or yh is None:
        return None, fh
    if _sgn(fh) != _sgn(yh):
        return False, None
    return True, fh if abs(fh) <= abs(yh) else yh


def row_extra(r, ix, q0):
    t, us = r[ix['symbol']], r[ix['date']]
    ea, ra = _num(r[ix['epsActual']]), _num(r[ix['revenueActual']])
    if ea is None and ra is None or not us:
        return [None, None, None, None]
    # 발표 전 = 받은 시각 < 발표 시각(장 뒤 = 미국 날짜 20:00 UTC, 장 전·장중·미정 = 09:00 UTC — 미국 동부 04:00~05:00). 받은 시각이 없는 옛 줄은 KST 날짜 ≤ 미국 날짜
    cut = f"{us}T{'20' if r[ix['hour']] == 'amc' else '09'}:00+00:00"
    pre = [x for x in (q0.get(t) or []) if (len(x) > 3 and x[3] and dt.datetime.fromisoformat(x[3]) < dt.datetime.fromisoformat(cut)) or ((len(x) < 4 or not x[3]) and x[0] <= us)]
    if not pre:
        return [None, None, None, None]
    d, ye, ys = pre[-1][:3]
    if (dt.date.fromisoformat(us) - dt.date.fromisoformat(d)).days > STALE_DAYS:
        return [None, None, f'yahoo-0q {d} 스냅샷 묵음', None]
    fe, fs = _num(r[ix['epsEstimate']]), _num(r[ix['revenueEstimate']])
    if fe and ye is not None and abs(ye / fe - 1) > MAXGAP:
        ye = None   # 분기 다름
    if fs and ys is not None and abs(ys / fs - 1) > MAXGAP:
        ys = None
    e2, s2 = _surp(ea, ye), _surp(ra, ys)
    if e2 is None and s2 is None:
        return [None, None, f'yahoo-0q {d} 분기 다름', None]
    ag = [pair(_surp(ea, fe), e2)[0], pair(_surp(ra, fs), s2)[0]]
    if ag[0] and fe and ye is not None and abs(ye / fe - 1) > GAP_EPS:
        ag[0] = False   # 두 예상치가 크게 다름 → 집계 엇갈림
    if ag[1] and fs and ys is not None and abs(ys / fs - 1) > GAP_REV:
        ag[1] = False
    return [None if e2 is None else round(e2, 2), None if s2 is None else round(s2, 2), f'yahoo-0q {d}', ag]


def merge(hub, cols, rows):
    """cols·rows(earnings_cal 모양)에 NEW_COLS를 붙여 돌려줌(이미 있으면 다시 계산). 실패하면 None 열."""
    base = [c for c in cols if c not in NEW_COLS]
    n = len(base)
    ix = {c: i for i, c in enumerate(base)}
    q0 = (_load(_p(hub, 'yf_est_q0.json'), {}) or {}).get('data') or {}
    out = []
    for r in rows:
        r = list(r[:n])
        try:
            r += row_extra(r, ix, q0)
        except Exception:  # noqa: BLE001 — 한 줄이 깨져도 나머지는 붙음
            r += [None, None, None, None]
        out.append(r)
    return base + NEW_COLS, out


def merge_file(hub):
    p = _p(hub, 'earnings_cal.json')
    d = _load(p, None)
    if not d:
        print('earnings_cal.json 없음')
        return 0
    d['cols'], d['rows'] = merge(hub, d['cols'], d['rows'])
    d['surp2_note'] = '두 번째 집계 = 야후 0분기 컨센서스(발표 전 마지막 스냅샷, core/data/surp2.py). surp_agree = [EPS, 매출] 부호 일치'
    _save(p, d)
    n = sum(1 for r in d['rows'] if r[-2])
    print(f'두 번째 집계 붙음 {n}줄')
    return n


def selftest():
    import tempfile
    h = tempfile.mkdtemp()
    os.makedirs(os.path.join(h, 'core', 'data'))
    snap(h, {'AVGO': {'earnings_estimate': {'0q': {'avg': 3.8282}}, 'revenue_estimate': {'0q': {'avg': 34893761030.0}}}}, '2026-12-09')
    snap(h, {'AVGO': {'earnings_estimate': {'0q': {'avg': 9.9}}, 'revenue_estimate': {'0q': {'avg': 1.0}}}}, '2026-12-09', '2026-12-09T23:00+00:00')   # 같은 날 늦은 재실행 — 앞 줄 지킴
    snap(h, {'AVGO': {'earnings_estimate': {'0q': {'avg': 4.2577}}, 'revenue_estimate': {'0q': {'avg': 38797549760.0}}}}, '2026-12-10')
    q = json.load(open(_p(h, 'yf_est_q0.json')))['data']['AVGO']
    assert q[0][1] == 3.8282 and q[0][3].startswith('2026-12-08T23:45'), q
    cols = ['date', 'symbol', 'hour', 'epsEstimate', 'revenueEstimate', 'epsActual', 'revenueActual', 'quarter', 'year', 'top100']
    rows = [['2026-12-09', 'AVGO', 'amc', 3.8908, 35587977826, 3.91, 35442000000, 4, 2026, True],
            ['2026-12-08', 'AVGO', 'amc', 3.8908, 35587977826, 3.91, 35442000000, 4, 2026, True],
            ['2026-12-14', 'ORCL', 'amc', 1.93, 2.1e10, None, None, 2, 2027, True]]
    c2, r2 = merge(h, cols, rows)
    assert c2[-4:] == NEW_COLS
    a = dict(zip(c2, r2[0]))
    assert a['surp_src2'] == 'yahoo-0q 2026-12-09' and a['surp_agree'] == [True, False], a   # 12/10 판은 발표 뒤라 안 씀
    assert abs(a['rev_surp2'] - 1.57) < 0.05, a
    assert dict(zip(c2, r2[1]))['surp_src2'] is None          # 발표 전 스냅샷 없음
    assert r2[2][-4:] == [None, None, None, None]
    c3, r3 = merge(h, c2, r2)                                  # 두 번 붙여도 열이 늘지 않음
    assert len(c3) == len(c2) and r3[0] == r2[0]
    assert pair(-1.2, -5.7) == (True, -1.2) and pair(-0.4, 1.6) == (False, None) and pair(None, 2) == (None, None)
    rows[0][3] = 10.0                                          # 분기 다름(25% 넘게)
    assert merge(h, cols, rows)[1][0][-4] is None
    bmo = [['2026-12-09', 'AVGO', 'bmo', 3.8908, 35587977826, 3.91, 35442000000, 4, 2026, True]]
    assert merge(h, cols, bmo)[1][0][-2] == 'yahoo-0q 2026-12-09'   # 12/9 08:45 KST = 12/8 23:45 UTC < 12/9 09:00 UTC
    open(_p(h, 'yf_est_q0.json'), 'w').write('{깨짐')
    try:
        snap(h, {'AVGO': {'earnings_estimate': {'0q': {'avg': 1.0}}}}, '2026-12-11')
        raise AssertionError('깨진 파일을 덮음')
    except RuntimeError:
        pass
    # 12/11 판정 1: 묵은 스냅샷(발표 4일 전)은 버림 · 예상치 차이 문턱(EPS 5%·매출 3%)을 넘으면 엇갈림
    h2 = tempfile.mkdtemp(); os.makedirs(os.path.join(h2, 'core', 'data'))
    snap(h2, {'ADBE': {'earnings_estimate': {'0q': {'avg': 6.10}}, 'revenue_estimate': {'0q': {'avg': 6.97e9}}}}, '2026-12-05')
    old = [['2026-12-09', 'ADBE', 'amc', 6.4551, 6965492239, 6.38, 6866000000, 4, 2026, True]]
    assert merge(h2, cols, old)[1][0][-2] == 'yahoo-0q 2026-12-05 스냅샷 묵음'
    snap(h2, {'ADBE': {'earnings_estimate': {'0q': {'avg': 6.85}}, 'revenue_estimate': {'0q': {'avg': 6.97e9}}}}, '2026-12-08')
    r2b = merge(h2, cols, old)[1][0]
    assert r2b[-2] == 'yahoo-0q 2026-12-08' and r2b[-1] == [False, True], r2b   # EPS 부호는 같지만 예상치 6.1% 차이 → 엇갈림 · 매출은 0.1% 차이·부호 같음
    print('selftest ok')


def main():
    a = sys.argv[1:]
    hub = a[a.index('--hub') + 1] if '--hub' in a else '.'
    if not a or a[0] == 'selftest':
        return selftest()
    if a[0] == 'merge':
        merge_file(hub)
    elif a[0] == 'seed':
        for f in [x for x in a[1:] if x != '--hub' and x != hub]:
            d = _load(f, {})
            day = str(d.get('at', ''))[:10]
            if day and d.get('data'):
                print(f, day, snap(hub, d['data'], day))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
