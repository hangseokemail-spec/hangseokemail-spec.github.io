#!/usr/bin/env python3
"""야후(yfinance) 애널리스트 추정치 → 공동 풀 그림자 — 수치 자동화 5(12/9 B 실행기, 제미나이 조사 core/agents/tasks/out/20261208-gem-revisions-source.gemini.json).

  python3 core/data/yf_est.py run   --hub . [--max N] [--gap 3]   # 기업 TOP 목록 전부 + 레이더 명부 → core/data/yf_est.json
  python3 core/data/yf_est.py run   --hub . --set sp500 [--gap 3]   # S&P 500 나머지(위 명부 뺀 것) → core/data/yf_est_sp500.json (12/13 석코노미 v2.1 판정 1)
  python3 core/data/yf_est.py probe --hub . --out core/ops/probe_yf_est.json   # 서버 시험(3종목, 필드 이름·건수만)
  python3 core/data/yf_est.py selftest

받는 것(종목마다, 기간 0q·+1q·0y·+1y): eps_trend(current·7·30·60·90일 전) · eps_revisions(7·30일 상향·하향 건수) ·
earnings_estimate(애널리스트 수·평균·낮음·높음·1년 전 EPS·증가율) · analyst_price_targets(평균·중앙·높음·낮음 — TOP100 tgt 빈 칸용).
파생 칸(코드 계산, 칸마다 src·asof): fpe = 현재가 ÷ +1y 평균 EPS · egt = +1y 증가율(%) · rev30 = 30일 상향 − 하향(+1y) ·
trend30_pct = +1y EPS 30일 전 대비 변화율(%) · tgt = 목표가 평균.

이력(12/9 협의체 뇌 로직 최종안 6절 1번 — 추정치가 바뀐 날 = 시장이 알아챈 날의 하나): run마다 종목별 4계열을 공동 장부에
덮어쓰지 않고 하루 한 줄씩 쌓는다(ledger.put_series — 서버 data/series/yf_est_<티커>_<칸>.csv, 날짜 = 받은 KST 날짜,
known_at = 받은 시각, 같은 날 다시 받아 값이 같으면 건너뜀·다르면 rev+1, 날이 바뀌면 값이 같아도 날짜만 바뀐 새 줄).
  yf_est:<티커>:eps1y  +1y 평균 EPS(없으면 eps_trend current) · yf_est:<티커>:rev30  30일 상향−하향(+1y)
  yf_est:<티커>:sales1y  +1y 평균 매출 추정(revenue_estimate, 있을 때만) · yf_est:<티커>:tgt  목표가 평균
읽기: ledger.get_series(['yf_est:NVDA:eps1y']) — 값이 바뀐 날짜를 보면 된다. 지면·화면 변화 없음.

원칙(core/data/README.md): 서버가 한 번만 받아 풀에 넣고 앱은 이 파일만 읽는다. 그림자로 시작(mode: shadow).
야후는 비공식 길이라(약관·429 위험, 제미나이 조사) 종목당 gap초 쉬고, 429·막힘이 3번 이어지면 그날은 멈추고 받은 것만 쓴다.
야후에서 못 받은 종목은 Alpha Vantage, Finviz 차례로 받아 서버의 비공개 자리에 두고(est_backup.py, 행의 src), 이 공개 파일에는 닷새 안의 지난 값을 got 날짜 그대로 이어 둔다(carried).
yfinance가 없으면 파일을 건드리지 않고 정상 종료. 키 없음. 보유·비중과 무관.
"""
import argparse
import datetime as dt
import json
import math
import re
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TOP100_URL = 'https://raw.githubusercontent.com/hangseokemail-spec/top100/data/meta.json'
PERIODS = ('0q', '+1q', '0y', '+1y')


def now_kst():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def jsave(p, obj):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    json.dump(obj, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, p)


def top100():
    try:
        with urllib.request.urlopen(urllib.request.Request(TOP100_URL, headers={'User-Agent': 'seoks-pool/1'}), timeout=20) as r:
            m = json.loads(r.read().decode())
        return [t for t in (m.get('top') or []) if isinstance(t, str) and t]  # 전부(1/2 TOP150). finnhub.py top100()과 같은 칸
    except Exception:  # noqa: BLE001
        return []


SP500_KEEP = ('eps_trend', 'eps_revisions', 'earnings_estimate')
CARRY_DAYS = 5


def sp500(hub):
    """S&P 500 명부(chart/db/sp500.csv — next_scan이 업종 지도로 쓰는 같은 파일)."""
    import csv
    try:
        with open(os.path.join(hub, 'chart', 'db', 'sp500.csv'), encoding='utf-8') as f:
            return [r['Symbol'].strip() for r in csv.DictReader(f) if (r.get('Symbol') or '').strip()]
    except (OSError, KeyError):
        return []


def slim(r):
    """S&P 500 묶음은 +1y 행만(파일 크기 — next_scan 실적 방향·week_pool 추정 변화가 쓰는 칸) + 파생 칸."""
    out = {k: {'+1y': (r.get(k) or {}).get('+1y')} for k in SP500_KEEP if (r.get(k) or {}).get('+1y')}
    for k in ('derived', 'px_asof', 'got'):
        if r.get(k) is not None:
            out[k] = r[k]
    return out


def carry(old, have, today, days=CARRY_DAYS):
    """오늘 못 받은 종목은 지난 파일 값을 got 날짜 그대로 이어 둔다(days일 넘은 것은 버림) — 429로 중간에 멈춘 날 명부가 줄지 않게."""
    out = {}
    lim = (dt.date.fromisoformat(today) - dt.timedelta(days=days)).isoformat()
    for t, r in (old or {}).items():
        if t in have or not isinstance(r, dict):
            continue
        if str(r.get('got') or '') >= lim:
            out[t] = dict(r, carried=True)
    return out


def radar(hub):
    try:
        u = json.load(open(os.path.join(hub, 'core', 'radar', 'universe.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [x['ticker'] for x in u.get('entries') or [] if isinstance(x, dict) and isinstance(x.get('ticker'), str)]


RENAMED = {'PSTG': 'P'}   # 우리 명부는 옛 티커, 야후는 새 티커(퓨어스토리지 → Everpure). core/radar/y1.py와 같음


TWIN = {'FOX': 'FOXA'}      # 야후가 한쪽 주식에만 추정치를 주는 회사. 주당순이익은 같은 회사 것이라 빌리고, 목표가는 주식마다 달라 빌리지 않는다


def fill(want, px, which, today):
    """야후에서 못 받은 종목을 다음 길로(core/data/est_backup.py) → ({티커: 행}, {길: [채운 수, 멈춘 까닭]})."""
    sys.path.insert(0, HERE)
    import est_backup as B
    out, how = {}, {}
    got, why = B.av(want)
    how['av'] = [len(got), why]
    for t, r in got.items():
        r['derived'] = derive(r, px.get(t, (None, None))[0])
        out[t] = r
    got, why = B.finviz([t for t in want if not (out.get(t) or {}).get('derived', {}).get('tgt')])
    how['finviz'] = [len(got), why]
    for t, d in got.items():
        if t in out:
            out[t]['derived'] = {**d, **out[t]['derived']}
        else:
            out[t] = {'eps_trend': {}, 'eps_revisions': {}, 'earnings_estimate': {}, 'derived': d, 'src': 'finviz'}
    for t, r in out.items():
        r['px_asof'], r['got'] = px.get(t, (None, None))[1], today
        out[t] = dict(slim(r), src=r['src']) if which == 'sp500' else r
    return out, how


def ysym(t):
    t = RENAMED.get(t, t)
    return t.replace('.', '-') if not t.endswith(('.KS', '.KQ', '.T', '.HK', '.TW')) else t


def clean(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) else round(f, 4)


def frame(df, cols):
    """판다스 표 → {기간: {칸: 값}} (pandas 없이도 dict면 그대로)."""
    out = {}
    if df is None:
        return out
    try:
        d = df.to_dict(orient='index')
    except Exception:  # noqa: BLE001
        d = df if isinstance(df, dict) else {}
    for p, row in (d or {}).items():
        if str(p) in PERIODS and isinstance(row, dict):
            out[str(p)] = {c: clean(row.get(c)) for c in cols if c in row}
    return out


def derive(r, px):
    """→ 파생 칸 {fpe, egt, rev30, trend30_pct, tgt, n}. 값이 없으면 칸을 두지 않음(지어내지 않음)."""
    d = {}
    ee = (r.get('earnings_estimate') or {}).get('+1y') or {}
    tr = (r.get('eps_trend') or {}).get('+1y') or {}
    rv = (r.get('eps_revisions') or {}).get('+1y') or {}
    avg = ee.get('avg') if ee.get('avg') is not None else tr.get('current')
    if px and avg and avg > 0:
        d['fpe'] = round(px / avg, 2)
    if ee.get('growth') is not None:
        d['egt'] = round(ee['growth'] * 100, 2)
    if rv.get('upLast30days') is not None and rv.get('downLast30days') is not None:
        d['rev30'] = int(rv['upLast30days'] - rv['downLast30days'])
    if tr.get('current') and tr.get('30daysAgo'):
        d['trend30_pct'] = round((tr['current'] / tr['30daysAgo'] - 1) * 100, 2)
    tg = r.get('price_targets') or {}
    if tg.get('mean'):
        d['tgt'] = round(tg['mean'], 2)
    if ee.get('numberOfAnalysts') is not None:
        d['n'] = int(ee['numberOfAnalysts'])
    return d


def one(yf, t):
    tk = yf.Ticker(ysym(t))
    r = {'eps_trend': frame(tk.eps_trend, ('current', '7daysAgo', '30daysAgo', '60daysAgo', '90daysAgo')),
         'eps_revisions': frame(tk.eps_revisions, ('upLast7days', 'upLast30days', 'downLast7days', 'downLast30days')),
         'earnings_estimate': frame(tk.earnings_estimate, ('numberOfAnalysts', 'avg', 'low', 'high', 'yearAgoEps', 'growth'))}
    try:  # 매출 추정 — 같은 earningsTrend 응답에서 나옴(12/9 이력용, 없으면 빈 칸)
        r['revenue_estimate'] = frame(tk.revenue_estimate, ('numberOfAnalysts', 'avg', 'low', 'high', 'growth'))
    except Exception:  # noqa: BLE001
        r['revenue_estimate'] = {}
    try:
        pt = tk.analyst_price_targets or {}
        r['price_targets'] = {k: clean(pt.get(k)) for k in ('current', 'mean', 'median', 'high', 'low') if pt.get(k) is not None}
    except Exception:  # noqa: BLE001
        r['price_targets'] = {}
    return r


CHUNK = 100      # S&P 500 나머지는 100종목마다 받는 프로세스를 새로 띄운다. 한 프로세스로 370종목을 받으면 메모리가 1100MB를 넘어 끊긴다(12/31)
ONE_SEC = 120    # 한 종목이 이 시간 안에 안 오면 그 프로세스를 버리고 다음 종목으로


def _one_child(t):
    import yfinance as yf
    try:
        return one(yf, t), None, None
    except Exception as e:  # noqa: BLE001 — 예외 객체는 프로세스 사이로 못 넘길 수 있어 글로 넘긴다
        return None, f'{type(e).__name__}: {str(e)[:80]}', safe_fail(e)


class Chunked:
    """받기를 딴 프로세스에 맡기고 size종목마다 새로 띄운다(쌓인 메모리를 돌려받음)."""

    def __init__(self, size=CHUNK, wait=ONE_SEC, fn=_one_child):
        self.size, self.wait, self.fn, self.pool = size, wait, fn, None

    def get(self, t):
        import multiprocessing as mp
        if self.pool is None:
            self.pool = mp.get_context('spawn').Pool(1, maxtasksperchild=self.size)
        try:
            return self.pool.apply_async(self.fn, (t,)).get(self.wait)
        except mp.TimeoutError:
            self.close()
            return None, f'TimeoutError: {self.wait}초', f'TimeoutError: {self.wait}초'

    def close(self):
        if self.pool is not None:
            self.pool.terminate()
            self.pool.join()
            self.pool = None


def pool_px(tickers):
    """현재가는 공동 시세 풀 마지막 종가(야후에 또 묻지 않음).
    한 종목씩 읽고 마지막 줄만 남긴다. 370종목의 전체 기록을 한꺼번에 들면 1.1GB를 넘어 실행기가 끊는다(12/31 새벽 두 번)."""
    out = {}
    try:
        sys.path.insert(0, HERE)
        import prices
    except Exception:  # noqa: BLE001
        return out
    for t in tickers:
        try:
            b = prices.get_daily([t], allow_fetch=False).get(t)
            if b:
                out[t] = (b[-1]['close'], b[-1]['date'])
        except Exception:  # noqa: BLE001 — 파일 하나가 깨져도 나머지는 쓴다
            continue
    return out


HIST = {'eps1y': ('달러/주', '+1y 평균 EPS 추정(없으면 eps_trend current)'),
        'rev30': ('건', '+1y EPS 30일 상향−하향 수정 건수'),
        'sales1y': ('달러', '+1y 평균 매출 추정(revenue_estimate)'),
        'tgt': ('달러', '애널리스트 목표가 평균'),
        'base1y': ('달러/주', '+1y 행의 yearAgoEps(기준 연도 EPS) — 이 값이 같은 날 크게 바뀌면 회계연도가 넘어간 것(수정 아님)')}


NOTE = ('값이 앞 줄과 다른 날짜 = "변화 최초 관측일"(수정은 그 앞 관측과 이 날 사이 어딘가 — 빈 날은 못 받은 날). '
        '+1y는 상대 기간이라 base1y가 같은 날 바뀌면 회계연도 교체로 보고 수정에서 뺀다. rev30은 30일 이동 집계라 차이를 개별 수정일로 쓰지 않는다. '
        '협의체 뇌 로직 최종안 6절 1번(선점 평가). 원본 core/data/yf_est.py')


def hist_vals(r):
    """종목 하나 → 이력 4칸 {eps1y, rev30, sales1y, tgt} (없는 칸은 빼고, 지어내지 않음)."""
    ee = (r.get('earnings_estimate') or {}).get('+1y') or {}
    tr = (r.get('eps_trend') or {}).get('+1y') or {}
    se = (r.get('revenue_estimate') or {}).get('+1y') or {}
    d = r.get('derived') or {}
    v = {'eps1y': ee.get('avg') if ee.get('avg') is not None else tr.get('current'),
         'rev30': d.get('rev30'), 'sales1y': se.get('avg'), 'tgt': d.get('tgt'), 'base1y': ee.get('yearAgoEps')}
    return {k: x for k, x in v.items() if x is not None}


def hist(hub, data, at=None):
    """공동 장부에 하루 한 줄씩(덮어쓰기 금지). → {added, tried, fail, err}. 장부 오류는 수집 파일을 막지 않고 yf_est.json hist 칸에 남는다."""
    at = at or now_kst()
    day, known = at.strftime('%Y-%m-%d'), at.replace(microsecond=0).isoformat()
    try:
        sys.path.insert(0, HERE)
        import ledger
    except Exception as e:  # noqa: BLE001
        print(f'이력: 장부 못 엶 — {type(e).__name__}')
        return {'added': 0, 'tried': 0, 'fail': 0, 'err': f'장부 못 엶: {type(e).__name__}'}
    n = tried = bad = 0
    for t, r in data.items():
        for k, x in hist_vals(r).items():
            tried += 1
            try:
                n += ledger.put_series(f'yf_est:{t}:{k}', [{'date': day, 'value': x, 'known_at': known, 'src': 'yf_est'}])
            except Exception as e:  # noqa: BLE001
                bad += 1
                print(f'이력 {t}:{k} 실패 — {type(e).__name__}')
    try:  # 등록부 — 없을 때만(있으면 파일을 건드리지 않음)
        reg = json.load(open(os.path.join(hub, 'core', 'series', 'registry.json'), encoding='utf-8'))
        have = {x.get('id') for x in reg.get('series') or []}
        for k, (unit, what) in HIST.items():
            sid = f'yf_est:<티커>:{k}'
            if sid not in have:
                ledger.register(sid, src='yf_est', unit=unit, freq='일(화~토 07:20)', axis=['earnings'], history='2026-12-10부터 쌓음',
                                note=f'{what} — 컨센서스 이력(덮어쓰기 없이 하루 한 줄, 날짜 = 받은 KST 날짜). {NOTE}')
    except Exception as e:  # noqa: BLE001
        print(f'이력 등록부 실패 — {type(e).__name__}')
    return {'added': n, 'tried': tried, 'fail': bad, 'err': '전부 실패' if tried and bad == tried else None}


def safe_fail(e):
    """공개 파일엔 예외 종류·HTTP 상태만(주소·쿼리 값이 섞이지 않게 — 12/13 두 번째 시각)."""
    m = re.search(r'\b(4\d\d|5\d\d)\b', str(e))
    return type(e).__name__ + (f' {m.group(1)}' if m else '')


def run(hub, mx=None, gap=3.0, tickers=None, which='main', max_sec=None):
    try:
        import yfinance as yf
    except ImportError:
        print('yfinance 없음 — 건너뜀(파일 그대로)')
        return 0
    base = list(dict.fromkeys(top100() + radar(hub)))
    if which == 'sp500':   # 기본 명부는 다 빼고, --max는 이번 수집 상한(12/13 두 번째 시각)
        syms = tickers or [t for t in sp500(hub) if t not in set(base)][:mx or None]
    else:
        syms = tickers or base[:mx or None]   # --max가 없으면 명부 전부
    t0 = time.time()
    if not syms:
        print('종목 목록 없음 — 건너뜀')
        return 0
    px = pool_px(syms)
    data, fail, streak = {}, [], 0
    child = Chunked() if which == 'sp500' else None
    if child:   # 중간에 멈춰도 다음 회차에 이어지게 받은 지 오래된(또는 없는) 종목부터
        had = old_rows(hub, which)
        syms = sorted(syms, key=lambda t: str((had.get(t) or {}).get('got') or ''))
    for i, t in enumerate(syms):
        if max_sec and time.time() - t0 > max_sec:   # 실행기 제한 전에 받은 것까지 쓰고 끝냄
            print(f'시간 상한 {max_sec}초 — {i}/{len(syms)}에서 멈추고 받은 것만 씀')
            break
        if i:
            time.sleep(gap)
        try:
            if child:
                r, err, safe = child.get(TWIN.get(t, t))
                if err:
                    fail.append([t, safe])
                    streak = streak + 1 if ('RateLimit' in err or '429' in err or 'Too Many' in err) else 0
                    if streak >= 3:
                        print('야후 429가 3번 이어짐 — 그날은 여기서 멈춤')
                        break
                    continue
            else:
                r = one(yf, TWIN.get(t, t))
            if t in TWIN:
                r['price_targets'], r['twin'] = {}, TWIN[t]
            if not any(r[k] for k in ('eps_trend', 'eps_revisions', 'earnings_estimate')):
                fail.append([t, '빈 값'])
                continue
            p, pd_ = px.get(t, (None, None))
            r['derived'] = derive(r, p)
            r['px_asof'] = pd_
            r['got'] = now_kst().strftime('%Y-%m-%d')
            data[t] = slim(r) if which == 'sp500' else r
            streak = 0
        except Exception as e:  # noqa: BLE001
            msg = f'{type(e).__name__}: {str(e)[:80]}'
            fail.append([t, safe_fail(e) if which == 'sp500' else msg])
            streak = streak + 1 if ('RateLimit' in msg or '429' in msg or 'Too Many' in msg) else 0
            if streak >= 3:
                print('야후 429가 3번 이어짐 — 그날은 여기서 멈춤')
                break
    if child:
        child.close()
    today = now_kst().strftime('%Y-%m-%d')
    old = old_rows(hub, which)
    skip = {'OPENAI', 'XAI'}      # 비상장이라 추정치가 없다
    gone = sorted((t for t in syms if t not in data and t not in skip), key=lambda t: str((old.get(t) or {}).get('got') or ''))      # 오래된 것부터
    more, how = {}, {}
    if gone:
        try:
            more, how = fill(gone, px, which, today)
        except Exception as e:  # noqa: BLE001 — 다음 길이 고장 나도 야후에서 받은 것은 쓴다
            how = {'err': type(e).__name__}
        print(f'야후에 없던 {len(gone)}종목 → 다음 길 {how}')
    # 다음 길의 숫자는 개인 이용 조건이라 공개 파일이 아니라 서버의 비공개 자리에 둔다. 공개 파일에는 닷새 안의 지난 값을 이어 둔다
    if more:
        import est_backup as B
        how['kept'] = B.keep(more, today)
    keep = carry(old, set(data), today)
    if not data:
        print(f'받은 것 없음({len(fail)} 실패) — 파일 그대로')
        return 1 if which == 'sp500' else 0   # 보조 묶음은 실행기가 실패로 알아채게(이어 둔 값은 읽는 쪽이 5일로 거름)
    asof = now_kst().strftime('%Y-%m-%d %H:%M KST')
    if which == 'sp500':
        return write_sp500(hub, data, fail, syms, asof, how)
    out = {'at': asof, 'source': 'yfinance(야후 비공식, 애널리스트 추정치)', 'kind': 'eps_estimates', 'mode': 'shadow',
           'order': '수치 자동화 5(12/9 B)', 'note': '그림자 — 화면·점수는 각 앱 규칙. 파생 칸 derived는 코드 계산(fpe=풀 종가÷+1y 평균 EPS, '
           'egt=+1y 증가율 %, rev30=30일 상향−하향, trend30_pct=+1y EPS 30일 변화율 %, tgt=목표가 평균). 원천을 직접 부르지 말고 이 파일을 읽는다.',
           'count': len(data), 'want': len(syms), 'fail': fail[:40], 'next': how, 'data': {**{t: r for t, r in keep.items() if t in syms and t not in data}, **data}}
    out['carried'] = len(out['data']) - len(data)
    out['hist'] = hist(hub, data)  # 장부 쓰기 결과(added·tried·fail·err) — err가 있으면 이력이 빠진 날
    jsave(os.path.join(hub, 'core', 'data', 'yf_est.json'), out)
    try:   # 12/11 실적 '예상 대비' 두 번째 집계 — 0q 평균 하루 한 줄(core/data/surp2.py)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import surp2
        surp2.snap(hub, data)
    except Exception as e:  # noqa: BLE001
        print('surp2 스냅샷 실패:', type(e).__name__, str(e)[:80])
    print(f'yf_est: {len(data)}/{len(syms)} · 실패 {len(fail)} · 이력 {out["hist"]}')
    return 0


def old_rows(hub, which):
    try:
        with open(os.path.join(hub, 'core', 'data', 'yf_est_sp500.json' if which == 'sp500' else 'yf_est.json'), encoding='utf-8') as f:
            return (json.load(f) or {}).get('data') or {}
    except (OSError, ValueError):
        return {}


def write_sp500(hub, data, fail, syms, asof, how=None):
    p = os.path.join(hub, 'core', 'data', 'yf_est_sp500.json')
    kept = carry(old_rows(hub, 'sp500'), data, asof[:10])
    out = {'at': asof, 'source': 'yfinance(야후 비공식, 애널리스트 추정치)', 'kind': 'eps_estimates', 'mode': 'shadow', 'set': 'sp500',
           'order': '석코노미 v2.1 판정 1(12/13 B 실행기 — 다음 대장 실적 방향 표본 넓히기)',
           'note': 'yf_est.json(TOP100·레이더 명부)에 없는 S&P 500 종목만. 칸은 +1y 행(eps_trend·eps_revisions·earnings_estimate)과 파생 칸 derived, '
                   f'받은 날 got. 못 받은 날은 {CARRY_DAYS}일 안의 지난 값을 carried로 이어 둠. 두 파일을 합쳐 읽는 쪽은 yf_est.json이 앞선다.',
           'count': len(data), 'carried': len(kept), 'want': len(syms), 'fail': fail[:40], 'next': how or {}, 'data': dict(sorted({**kept, **data}.items()))}
    out['hist'] = hist(hub, data)   # 새로 받은 것만 장부에(이어 둔 값은 다시 쓰지 않음)
    jsave(p, out)
    print(f'yf_est sp500: {len(data)}/{len(syms)} · 이어 둠 {len(kept)} · 실패 {len(fail)} · 이력 {out["hist"]}')
    return 0


AHEAD = 3   # 지금 만드는 판에서 기준일(미국 마지막 거래일)보다 뒤에 받은 값을 받아들이는 날수. 금요일 종가 판을 토요일에 만들면 하루 뒤다


def fresh_rows(data, ref, days=CARRY_DAYS, ahead=0):
    """S&P 500 묶음 행 중 got이 기준일 ref(YYYY-MM-DD)에서 0~days일 안인 것만 → (행, 버린 수). 수집이 오래 멈춰도 낡은 값이 판정에 안 들어가게.
    ahead: 기준일보다 며칠 뒤에 받은 것까지 쓰는가. 지난 날로 되돌려 보는 시험은 0(그날 없던 값이 섞이지 않게). 12/26 석코노미 판은 기준일 12/24, 받은 날 12/25라 399곳을 모두 버렸다."""
    try:
        r0 = dt.date.fromisoformat(str(ref)[:10])
    except ValueError:
        return {}, len(data or {})
    out, bad = {}, 0
    for t, r in (data or {}).items():
        try:
            age = (r0 - dt.date.fromisoformat(str(r.get('got'))[:10])).days
        except (ValueError, AttributeError):
            age = None
        if age is not None and -ahead <= age <= days:
            out[t] = r
        else:
            bad += 1
    return out, bad


def load_all(hub='.', ref=None):
    """읽는 쪽 도우미 — yf_est.json data + yf_est_sp500.json 중 ref(기본 오늘 KST)에서 5일 안 행(앞 파일이 우선) → {티커: 행}."""
    def rd(name):
        try:
            return json.load(open(os.path.join(hub, 'core', 'data', name), encoding='utf-8')) or {}
        except (OSError, ValueError):
            return {}
    m, _ = fresh_rows(rd('yf_est_sp500.json').get('data'), ref or now_kst().strftime('%Y-%m-%d'))
    m.update(rd('yf_est.json').get('data') or {})
    return with_private(m, ref)


def with_private(m, ref=None):
    """오늘 야후에서 못 받아 없거나 이어 둔(carried) 행만 서버의 예비 값으로 바꾼다. 추정 추세가 없는 Finviz 행은 아예 없던 종목에만. 결과를 공개 파일에 쓰지 않는다."""
    sys.path.insert(0, HERE)
    import est_backup as B
    for t, r in B.private(ref or now_kst().strftime('%Y-%m-%d'), CARRY_DAYS).items():
        if t not in m or m[t].get('carried') and r.get('src') == 'av' and str(r['got']) > str(m[t].get('got')):
            m[t] = r
    return m


def probe(hub, out):
    rec = {'at': now_kst().strftime('%Y-%m-%d %H:%M KST'), 'what': 'yfinance eps_trend·eps_revisions·earnings_estimate·analyst_price_targets 시험(3종목)'}
    try:
        import yfinance as yf
        rec['yfinance'] = getattr(yf, '__version__', '?')
    except ImportError:
        rec['yfinance'] = '없음 — pip install -U yfinance curl_cffi 필요'
        jsave(os.path.join(hub, out), rec)
        print(rec)
        return 0
    rows = {}
    for t in ('NVDA', 'MSFT', 'TSM'):
        try:
            r = one(yf, t)
            rows[t] = {k: (sorted(v) if isinstance(v, dict) else None) for k, v in r.items()}
            rows[t]['fields_1y'] = sorted(((r.get('earnings_estimate') or {}).get('+1y') or {}).keys())
            rows[t]['ok'] = bool(r.get('earnings_estimate'))
        except Exception as e:  # noqa: BLE001
            rows[t] = {'ok': False, 'err': f'{type(e).__name__}: {str(e)[:120]}'}
        time.sleep(3)
    rec['rows'] = rows
    rec['ok'] = sum(1 for v in rows.values() if v.get('ok'))
    jsave(os.path.join(hub, out), rec)
    print(json.dumps(rec, ensure_ascii=False)[:800])
    return 0


def selftest():
    r = {'earnings_estimate': {'+1y': {'avg': 5.0, 'growth': 0.25, 'numberOfAnalysts': 40}},
         'eps_trend': {'+1y': {'current': 5.0, '30daysAgo': 4.0}},
         'eps_revisions': {'+1y': {'upLast30days': 7, 'downLast30days': 2}},
         'price_targets': {'mean': 250.0}}
    d = derive(r, 200.0)
    assert d == {'fpe': 40.0, 'egt': 25.0, 'rev30': 5, 'trend30_pct': 25.0, 'tgt': 250.0, 'n': 40}, d
    assert derive({}, 100.0) == {}
    assert ysym('BRK.B') == 'BRK-B' and ysym('005930.KS') == '005930.KS'
    r['derived'] = d
    r['revenue_estimate'] = {'+1y': {'avg': 1.0e9}}
    assert hist_vals(r) == {'eps1y': 5.0, 'rev30': 5, 'sales1y': 1.0e9, 'tgt': 250.0}, hist_vals(r)
    r['earnings_estimate']['+1y']['yearAgoEps'] = 4.0
    assert hist_vals({'eps_trend': {'+1y': {'current': 3.0}}}) == {'eps1y': 3.0}
    import tempfile
    sys.path.insert(0, HERE)
    import ledger
    with tempfile.TemporaryDirectory() as tmp:
        old = os.environ.get('SEOKS_DATA_DIR')
        os.environ['SEOKS_DATA_DIR'] = tmp
        hub_reg = os.path.join(tmp, 'hub', 'core', 'series')
        os.makedirs(hub_reg)
        json.dump({'series': [{'id': f'yf_est:<티커>:{k}'} for k in HIST]}, open(os.path.join(hub_reg, 'registry.json'), 'w'))
        t1 = dt.datetime(2026, 12, 10, 7, 20, tzinfo=dt.timezone(dt.timedelta(hours=9)))
        a = hist(os.path.join(tmp, 'hub'), {'ZZZ': r}, t1)
        b = hist(os.path.join(tmp, 'hub'), {'ZZZ': r}, t1)            # 같은 날 같은 값 → 건너뜀
        c = hist(os.path.join(tmp, 'hub'), {'ZZZ': r}, t1 + dt.timedelta(days=1))  # 다음 날 같은 값 → 날짜만 새 줄
        g = ledger.get_series(['yf_est:ZZZ:eps1y'])['yf_est:ZZZ:eps1y']
        if old is None:
            os.environ.pop('SEOKS_DATA_DIR')
        else:
            os.environ['SEOKS_DATA_DIR'] = old
    a, b, c = a['added'], b['added'], c['added']
    assert (a, b, c) == (5, 0, 5) and [x['date'] for x in g] == ['2026-12-10', '2026-12-11'], (a, b, c, g)
    sl = slim(dict(r, got='2026-12-13'))
    assert set(sl) == {'eps_trend', 'eps_revisions', 'earnings_estimate', 'derived', 'got'} and list(sl['eps_trend']) == ['+1y'], sl
    old = {'A': {'got': '2026-12-10'}, 'B': {'got': '2026-12-01'}, 'C': {'got': '2026-12-12'}}
    k = carry(old, {'C': {}}, '2026-12-13')
    assert list(k) == ['A'] and k['A']['carried'], k
    fr, nb = fresh_rows({'A': {'got': '2026-12-10'}, 'B': {'got': '2026-12-01'}, 'C': {}, 'D': {'got': '2026-12-20'}}, '2026-12-13')
    assert list(fr) == ['A'] and nb == 3, (fr, nb)
    q = {'A': {'got': '2026-12-25'}, 'B': {'got': '2026-12-28'}, 'C': {}, 'D': {'got': '2026-12-19'}, 'E': {'got': '2026-12-18'}}
    assert sorted(fresh_rows(q, '2026-12-24', ahead=AHEAD)[0]) == ['A', 'D'] and sorted(fresh_rows(q, '2026-12-24')[0]) == ['D']
    assert safe_fail(Exception('HTTP Error 429: https://x?crumb=abc')) == 'Exception 429'
    print('yf_est selftest 통과')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['run', 'probe', 'selftest'])
    ap.add_argument('--hub', default='.')
    ap.add_argument('--max', type=int, default=None)
    ap.add_argument('--max-sec', type=int, default=None)
    ap.add_argument('--gap', type=float, default=3.0)
    ap.add_argument('--out', default='core/ops/probe_yf_est.json')
    ap.add_argument('--set', default='main', choices=['main', 'sp500'])
    a = ap.parse_args()
    if a.what == 'selftest':
        return selftest()
    if a.what == 'probe':
        return probe(a.hub, a.out)
    return run(a.hub, a.max, a.gap, which=a.set, max_sec=a.max_sec)


if __name__ == '__main__':
    sys.exit(main())
