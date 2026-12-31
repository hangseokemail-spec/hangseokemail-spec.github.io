#!/usr/bin/env python3
"""공동 풀에 없는 지수 구성 회사(S&P500·나스닥100·시총 50위)를 SEC에서 모아 fund/extra/<티커>.json에 둔다.
  extra.py update [--max 80]    서버에서 날마다. 새 분기가 나올 때가 된 회사만 SEC에서 다시 받고, 시세는 공동 시세 풀에서 읽는다
  extra.py seed <facts 폴더>    받아 둔 원자료로 처음 채우기
회사가 공동 풀(US_STOCK.json)에 들어오면 pool.extra()가 저절로 풀 것을 쓴다. 분기 보고서를 SEC에 내지 않는 외국 회사는 넣지 못한다."""
import datetime as dt, json, os, sys, time
import basis, collect, panel, pool, sec
D = dt.date.fromisoformat
COLS = ['end', 'filed', 'filed_src', 'gap', 'rev', 'oi', 'ni', 'gp', 'cfo', 'capex', 'eq', 'ta', 'bb', 'div', 'sh']
KEEP, MONTHS, DUE, AGAIN, LATE = 52, 150, 75, 3, 135   # LATE: 마지막 분기 끝에서 이만큼 지나면 새 분기가 나왔어야 한다(engine.py의 '오래된 실적'과 같은 날수)
NO = {'ARM', 'ASML', 'AZN', 'CCEP', 'HSBC', 'NVS', 'PDD', 'RY', 'SHEL', 'SKHY', 'TSM', 'NBIS'}   # 20-F·6-K로 내는 외국 회사


def want():
    s = pool.sets() or {}; return sorted({t for k in ('ndx100', 'sp500', 'top50') for t in s.get(k, [])} - set(pool.fund()['t']) - NO)

def months(W):
    """[(날짜, 종가)] → 달마다 마지막 것 + 가장 최근 것"""
    o = [x for i, x in enumerate(W) if i == len(W) - 1 or x[0][:7] != W[i + 1][0][:7]][-MONTHS:]; return [x[0] for x in o], [round(x[1], 4) for x in o]

def pack(j, old=None):
    """원자료 하나 → 저장할 모양. 분기가 하나도 없으면 None"""
    t = j['t']; sec.raw = lambda _: j; sec.px.cache_clear(); R = sec.base(t); p = sec.px(t)
    if not R or not p: return None
    today = j['at'][:10]; last = max(D(today) - dt.timedelta(days=1), D(p['d'][-1]) - dt.timedelta(days=4))   # 이번 주 값은 받은 날 전날 종가로 본다
    d, c = months([(min(a, last.isoformat()), b) for a, b in zip(p['d'], p['c'])]); b = basis.snap(j['facts'], today) if int(j.get('sic') or 0) not in (6021, 6022) else None   # 은행은 매출 항목이 수수료뿐인 경우가 있어 맞춰 보지 않는다
    if len(R) < 5 or R[-1]['end'] < (D(today) - dt.timedelta(days=400)).isoformat(): return None
    return dict(t=t, cik=j['cik'], sic=j.get('sic'), at=today, cols=COLS, rows=[[r.get(k) for k in COLS] for r in R[-KEEP:]], b=b and dict(b, at=today), px=dict(d=d, c=c, sh=[list(x) for x in p['sh']][-KEEP:]))

def write(x):
    os.makedirs(pool.EXTRA, exist_ok=True); json.dump(x, open(f"{pool.EXTRA}/{x['t']}.json", 'w'), separators=(',', ':'))

def index(T):
    o = {}
    for t in T:
        p = f'{pool.EXTRA}/{t}.json'
        if os.path.exists(p): j = json.load(open(p)); o[t] = dict(sic=j['sic'], at=j['at'], end=j['rows'][-1][0])
    json.dump(dict(updated=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), t=o), open(pool.EXTRA + '/_index.json', 'w'), separators=(',', ':')); return o

def seed(d):
    n = 0
    for t in want():
        p = f'{d}/{t}.json.gz'
        if not os.path.exists(p): continue
        j = sec.clean(panel.load(p))
        x = pack(j)
        if x: write(x); n += 1
        else: print('비어 있음', t)
    print(n, '곳 채움', len(index(want())))

def hole(x):
    """최근 한 해 남짓 안에 빈 분기가 있나"""
    return any(r[COLS.index('gap')] for r in x['rows'][-6:])

def keep(x, old):
    """새로 받은 표의 최근 여섯 분기에 빈 분기나 빈 칸이 생겼으면 앞 표에서 확인된 값을 옮겨 온다. 빠진 보고서는 BACK일 안의 것만 원본에서 다시 읽으므로, 옮겨 두지 않으면 한 해 뒤에 도로 빈다."""
    if old.get('cols') != x['cols']: return x
    I = {c: i for i, c in enumerate(COLS)}; O = [r for r in old['rows'][-8:] if not r[I['gap']]]
    for n, r in enumerate(x['rows']):
        if n < len(x['rows']) - 8: continue
        near = min(O, key=lambda o: abs((D(o[0]) - D(r[0])).days), default=None)
        if near is None: break
        g = abs((D(near[0]) - D(r[0])).days)
        if r[I['gap']] and g <= 46:
            x['rows'][n] = list(near); a, b = x.get('b'), old.get('b'); e = near[0]
            if a and b and a.get('tag') == b.get('tag') and a.get('brk') == b.get('brk') and e in b['q']: a['q'].setdefault(e, b['q'][e])
        elif g <= 10 and not r[I['gap']]:
            for c in ('rev', 'oi', 'ni', 'cfo', 'capex', 'eq', 'ta', 'sh'):
                if r[I[c]] is None and near[I[c]] is not None: r[I[c]] = near[I[c]]
    return x

def lost(x, old):
    """새로 받은 표가 더 못한가: 마지막 분기가 뒤로 갔거나, 앞 표에 있던 분기가 새 표에서 비었다. 회계연도 끝이 바뀌어 분기 끝날이 통째로 달라진 회사는 빈 분기가 없으면 받는다."""
    g = lambda z: sum(bool(r[COLS.index('gap')]) for r in z['rows'][-6:])
    return x['rows'][-1][0] < old['rows'][-1][0] or g(x) > g(old)

def prices(T):
    """공동 시세 풀에서 일봉을 읽어 달마다 종가를 다시 만든다. 분할이 나도 통째로 새로 만들므로 어긋나지 않는다."""
    sys.path.insert(0, pool.HUB + '/core/data'); import prices as P
    since = (dt.date.today() - dt.timedelta(days=int(MONTHS * 30.5))).isoformat(); B = dict(P.get_daily(T, since=since, app='fund', allow_fetch=False))
    late = [t for t in T if not B.get(t)]   # 상장한 지 얼마 안 된 회사는 시작일을 못 맞춰 빠진다. 시작일 없이 다시 묻는다
    if late: B |= {t: [r for r in b if r['date'] >= since] for t, b in P.get_daily(late, app='fund').items() if b}
    return B

def update(limit):
    have = {t: json.load(open(f'{pool.EXTRA}/{t}.json')) for t in want() if os.path.exists(f'{pool.EXTRA}/{t}.json')}; today = dt.date.today(); T = want(); err = []; got = 0; probe = {}
    late = {t for t in T if t in have and (today - D(have[t]['rows'][-1][0])).days > LATE}   # 답이 묵었거나 멈춘 회사: 언제 받았든 맨 먼저 다시 받는다
    due = [t for t in T if t not in have or t in late or ((today - D(have[t]['rows'][-1][0])).days >= DUE or hole(have[t])) and (today - D(have[t].get('tried') or have[t]['at'])).days >= AGAIN]
    def fee(x):   # 수수료만 매출로 잡힌 은행
        r = x['rows'][-1]; g = lambda k: r[x['cols'].index(k)] or 0
        return int(x.get('sic') or 0) in (6021, 6022) and g('rev') < 1.4 * g('ni')
    due = list(dict.fromkeys(due + [t for t in T if t in have and fee(have[t])]))
    due.sort(key=lambda t: (t not in late and t in have, have[t].get('tried') or have[t]['at'] if t in have else '0'))
    if due:
        try: ciks = {v['ticker'].upper(): v['cik_str'] for v in collect.get('https://www.sec.gov/files/company_tickers.json').values()}
        except Exception as e: ciks = {}; err.append(f'회사 번호표: {e}'[:120])
        for t in due[:limit]:
            cik = (have.get(t) or {}).get('cik') or ciks.get(t)
            if not cik: err.append(f'{t}: CIK 없음'); continue
            try:
                s = collect.get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json') or {}; log = []
                f, name = collect.facts(cik, s, log); err += [f'{t}: {k}' for k in log]
                for c in collect.PRED.get(t, []):
                    for k, v in collect.facts(c)[0].items(): f[k] = v + f.get(k, [])
                x = pack(sec.clean(dict(t=t, cik=cik, name=name, sic=s.get('sic'), at=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), facts=f, px=collect.yahoo(t)))) if f else None
                if x and t in have: x = keep(x, have[t])
                if x and (t not in have or not lost(x, have[t])): have[t] = x; got += 1
                elif t in have:
                    have[t]['tried'] = today.isoformat()
                    if x: err.append(f'{t}: 새로 받은 표에 있던 분기가 없어 앞 표를 그대로 둠')
                else: err.append(f'{t}: 분기 자료 없음'); probe[t] = dict(cik=cik, name=name, sic=s.get('sic'), tags=collect.tags(cik, (today - dt.timedelta(days=300)).isoformat()))
            except Exception as e: err.append(f'{t}: {e}'[:120])
    try: B = prices(list(have))
    except Exception as e: B = {}; err.append(f'시세 풀: {e}'[:120])
    miss = []
    for t, x in have.items():
        b = B.get(t)
        if b:
            x['px']['d'], x['px']['c'] = months([(r['date'], r['close']) for r in b if r.get('close')]); a = (pool.profile().get(t) or {}).get('asof')
            x['px']['ref'] = next(([r['date'], round(r['close'], 4)] for r in reversed(b) if a and r.get('close') and r['date'] <= a), None)   # 다른 원천의 시가총액이 적힌 날의 종가. 달마다 하나뿐인 종가로는 한 달까지 어긋난다
        else: miss.append(t)
        write(x)
    json.dump(probe, open(pool.EXTRA + '/_probe.json', 'w'), ensure_ascii=False, indent=0)
    try: import capex; capex.update()
    except Exception as e: err.append(f'설비투자 항목: {e}'[:120])
    try: import eight; eight.update()
    except Exception as e: err.append(f'8-K: {e}'[:120])
    try: import cover; cover.update()
    except Exception as e: err.append(f'표지 주식 수: {e}'[:120])
    index(T); print(f'새로 받은 곳 {got}, 전체 {len(have)}, 아직 {len([t for t in T if t not in have])}, 시세 풀에 없음 {len(miss)} {miss[:8]}, 오류 {len(err)} {err[:5]}')

if __name__ == '__main__':
    if sys.argv[1] == 'seed': seed(sys.argv[2])
    else: update(int(sys.argv[3]) if len(sys.argv) > 3 else 80)
