"""공동 시세 풀 그림자 비교 (O-hq-공동시세풀, 2026-12-01) — 서버 작업 prices-shadow(화~토 08:50, 앱들이 아침 판정을 끝낸 뒤).

    python3 core/data/shadow.py --hub .        → core/data/shadow/<KST날짜>.json + core/data/shadow/log.jsonl 한 줄씩

앱이 예전처럼 직접 받은 마지막 가격과 풀의 마지막 봉(같은 날짜)을 맞춰 본다. 종가 차이 0.05% 넘음 = 다름, 날짜가 다르면 날짜 다름.
전환 기준은 PRICES.md 6절 — 서로 다른 미국 거래일의 최근 비교 2번 연속 다름 0(조정가 포함), 두 비교 사이 7일 이내.
"""
import argparse, csv, datetime as dt, glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prices as P  # noqa: E402
from pool import pool_root, jload, jsave, _repo_file  # noqa: E402

TOL = 0.0005


_ONE, _TAIL = {}, {}     # 방금 읽은 한 종목의 줄 · 종목마다 끝 열 줄


def pool_rows(pool, s):
    """풀 한 종목의 봉. 같은 종목을 잇달아 두 번 읽지 않는다(12/22 조정가 대조를 붙인 뒤 1분 → 10분, 12/26 시간 초과). 메모리를 아껴 한 종목만 들고 있는다."""
    if (pool, s) not in _ONE:
        rows = P.read_bars(os.path.join(pool, 'bars', P.fname(s) + '.csv'))
        _ONE.clear()
        _ONE[pool, s] = rows
        _TAIL[pool, s] = rows[-10:]
    return _ONE[pool, s]


def pool_last(pool, s):
    """(마지막 날, 종가, 끝 열 줄) — 여러 앱이 같은 종목을 보므로 끝 열 줄은 적어 둔다."""
    if (pool, s) not in _TAIL:
        pool_rows(pool, s)
    rows = _TAIL[pool, s]
    return (rows[-1]['date'], rows[-1]['close'], rows) if rows else (None, None, [])


def cmp_one(pool, s, app_date, app_close, out):
    pd_, pc, rows = pool_last(pool, s)
    if pd_ is None:
        out['pool_missing'].append(s); return
    if app_date and app_date != pd_:
        # 같은 날짜 봉이 풀에 있으면 그걸로 값 비교, 날짜 차이는 따로 셈
        same = [r for r in rows[-10:] if r['date'] == app_date]
        out['date_diff'].append([s, pd_, app_date])
        if not same:
            return
        pc = same[0]['close']
    if app_close in (None, 0) or not pc:
        return
    d = abs(app_close / pc - 1)
    out['n'] += 1
    if d > TOL:
        # 24시간 상품(환율·선물·코인)은 받은 시각이 다르면 값이 다른 게 정상 — '시각 차이'로 따로
        (out['timing'] if P.market_of(s) == '24h' else out['diff']).append([s, round(pc, 4), round(app_close, 4), round(d * 100, 3)])


def cmp_adj(pool, s, app_adj, out):
    """조정가(배당·분할 반영) 대조 — 마지막 날은 늘 종가와 같으므로 60·250·500거래일 앞을 본다(12/22, 판정이 조정가를 씀)."""
    rows = pool_rows(pool, s)
    same = [r for r in rows[-520:] if r.get('adjclose') and app_adj.get(r['date'])]
    if len(same) < 61:
        return
    out['adj_n'] = out.get('adj_n', 0) + 1
    base = app_adj[same[-1]['date']] / same[-1]['adjclose']   # 마지막 날 기준을 맞춘 뒤 비교(새 배당이 한쪽에만 들어온 것도 드러남)
    worst = max(abs(app_adj[same[-k]['date']] / same[-k]['adjclose'] / base - 1) for k in (60, 250, 500) if len(same) >= k)
    if worst > 0.002:
        out.setdefault('adj_diff', []).append([s, round(worst * 100, 3)])


def new_out():
    return {'n': 0, 'diff': [], 'timing': [], 'date_diff': [], 'pool_missing': [], 'note': ''}


def picker(pool, hub):
    o = new_out()
    cache = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'cache', 'chart_px')
    fs = glob.glob(os.path.join(cache, '*.csv'))
    if not fs:
        o['note'] = '캐시 chart_px 없음'; return o
    for f in fs:
        try:
            rows = [r for r in csv.reader(open(f)) if r and r[0] != 'ts']
            day = lambda r: dt.datetime.fromtimestamp(int(float(r[0])), dt.timezone.utc).date().isoformat()
            s = os.path.basename(f)[:-4]
            s = '^' + s if s in ('VIX',) else s
            cmp_one(pool, s, day(rows[-1]), float(rows[-1][4]), o)
            cmp_adj(pool, s, {day(r): float(r[5]) for r in rows[-520:]}, o)
        except Exception:
            continue
    return o


def stock(pool, hub):
    o = new_out()
    u = jload(os.path.join(hub, 'stock', 'data', 'universe.json'), {}) or {}
    for it in u.get('items', []):
        s, e, p = it.get('y'), str(it.get('e', '')), it.get('p')
        if not s or len(e) != 8:
            continue
        cmp_one(pool, s.upper(), f'{e[:4]}-{e[4:6]}-{e[6:]}', p, o)
    return o


def top100(pool, hub):
    o = new_out()
    d = _repo_file('hangseokemail-spec/top100', 'data', 'hist')
    if not d:
        o['note'] = 'top100 data 갈래 없음'; return o
    for f in glob.glob(os.path.join(d, '*.json')):
        b = (jload(f, {}) or {}).get('bars') or []
        if b:
            cmp_one(pool, os.path.basename(f)[:-5], str(b[-1][0])[:10], b[-1][4], o)
    return o


def wind(pool, hub):
    o = new_out()
    d = _repo_file('hangseokemail-spec/seoks', 'main', 'data/db')
    if not d:
        o['note'] = 'seoks 없음'; return o
    for f in glob.glob(os.path.join(d, '*.json')):
        j = jload(f, {}) or {}
        if j.get('sym') and j.get('d') and j.get('v'):
            cmp_one(pool, j['sym'], str(j['d'][-1])[:10], j['v'][-1], o)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    a = ap.parse_args()
    pool = pool_root(create=False)
    day = P.now_kst().strftime('%Y-%m-%d')
    res = {'_설명': '공동 시세 풀 그림자 비교 — core/data/shadow.py', 'at': P.now_kst().isoformat(timespec='minutes'), 'tol_pct': TOL * 100, 'apps': {}}
    for app, fn in (('picker', picker), ('stock', stock), ('top100', top100), ('wind', wind)):
        try:
            o = fn(pool, a.hub)
        except Exception as e:
            o = new_out(); o['note'] = f'오류: {e}'[:200]
        o['ok'] = o['n'] > 0 and not o['diff'] and not o.get('adj_diff')
        if o.get('adj_diff'):
            o['adj_diff_n'] = len(o['adj_diff']); o['adj_diff'] = sorted(o['adj_diff'], key=lambda x: -x[1])[:30]
        o['diff'] = sorted(o['diff'], key=lambda x: -x[3])[:30]
        o['date_diff'] = o['date_diff'][:30]; o['pool_missing'] = o['pool_missing'][:30]; o['timing'] = o['timing'][:30]
        res['apps'][app] = o
    res['apps']['bridge'] = {'note': '엔진이 메모리에서만 받음 — 전환 때 같은 날 엔진을 풀/직접 두 번 돌려 체결가 비교', 'n': 0, 'ok': None}
    d = os.path.join(a.hub, 'core', 'data', 'shadow'); os.makedirs(d, exist_ok=True)
    jsave(os.path.join(d, day + '.json'), res, indent=1)
    with open(os.path.join(d, 'log.jsonl'), 'a', encoding='utf-8') as f:
        for app, o in res['apps'].items():
            f.write(json.dumps({'day': day, 'app': app, 'n': o.get('n'), 'diff': len(o.get('diff', [])), 'date_diff': len(o.get('date_diff', [])),
                                'pool_missing': len(o.get('pool_missing', [])), 'adj_n': o.get('adj_n'), 'adj_diff': o.get('adj_diff_n', 0) if o.get('adj_n') else None, 'ok': o.get('ok')}, ensure_ascii=False) + '\n')
    for app, o in res['apps'].items():
        print(f'{app}: 비교 {o.get("n")} · 다름 {len(o.get("diff", []))} · 날짜 다름 {len(o.get("date_diff", []))} · 풀에 없음 {len(o.get("pool_missing", []))} {o.get("note", "")}')


if __name__ == '__main__':
    main()
