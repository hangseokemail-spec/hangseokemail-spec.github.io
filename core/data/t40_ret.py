#!/usr/bin/env python3
"""신고가 TOP40 수익률 — 브리프 산업 풍향계 표의 1주·1달·3달·YTD·1년·3년 빈칸 없애기 (석스님 12/10 09:56, 일감 20261210-1006 2번).

화면(brief/wind.js)은 Picker 종목(chart/data/hilo.json, 약 524종목)의 수익률만 알아서, 그 밖의 신고가 종목은 칸이 비었다.
이 코드가 풍향계 숫자판(seoks data/board/<미국 날짜>.json)의 top40·nh_list 종목을 받아
  ① 공동 시세 풀 일봉(core/data/prices.py get_daily)에서 계산 — 풀에 없으면 get_daily가 야후에서 바로 받음(src='direct')
  ② 받은 종목은 core/data/t40/universe.json에 쌓는다 → consumers.json 'brief' 소비자로 다음 회차부터 풀이 받음(한 번 받으면 풀에서)
  ③ 결과 core/data/t40/ret.json {asof, list:{티커:{w1,m1,m3,ytd,y1,y3}}, miss:{티커: 까닭}} — 화면은 hilo 다음으로 이걸 읽고, 비면 까닭을 칸 제목에
수익률은 조정가(adjclose — 분할·배당 반영) 기준, 거래일 수 5·21·63·252·756, YTD는 지난해 마지막 거래일 종가 대비.

    python3 core/data/t40_ret.py [--us YYYY-MM-DD] [--board <숫자판 경로>] [--no-fetch]
    python3 core/data/t40_ret.py newhigh [--us YYYY-MM-DD] [--board <숫자판 경로>]   # 신고가 칩 보관 한 장(아래)
    python3 core/data/t40_ret.py selftest

신고가 칩 보관(12/12 B — 일감 20261212-2030 3-1, GPT안 past-gaps-2의 파일 모양): 같은 숫자판의 신고가 업종(sectors)·TOP40을
core/data/newhigh/<미국 날짜>.json 한 장으로 남긴다 {date, nh_total, sectors[{name,count,pct}], top40[{t,name,sector,ind,mcap,chg,desc}]}.
브리프 지난 호(brief/w1.js)가 그날 숫자판이 없을 때 이걸로 신고가 칩을 그린다. 공개 시장 자료만(보유·계정 정보 없음).
서버 작업 newhigh-keep(화~토 09:17, 발행 보호 창 밖)이 돌린다.
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, 't40')
NH_DIR = os.path.join(HERE, 'newhigh')
NH_ROW = ('t', 'name', 'sector', 'ind', 'mcap', 'chg', 'desc')
N = {'w1': 5, 'm1': 21, 'm3': 63, 'y1': 252, 'y3': 756}
KEEP_DAYS = 120   # universe에 쌓아 둔 종목은 마지막으로 TOP40에 든 뒤 120일까지


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    open(tmp, 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, indent=1) + '\n')
    os.replace(tmp, p)


def returns(rows):
    """일봉 행 목록(dict: date·close·adjclose) → {w1,m1,m3,ytd,y1,y3}(%, 소수 2자리) — 모자란 기간은 빠짐."""
    px = [(r['date'], r.get('adjclose') or r.get('close')) for r in rows if (r.get('adjclose') or r.get('close'))]
    if len(px) < 2:
        return {}
    last = px[-1][1]
    out = {}
    for k, n in N.items():
        if len(px) > n and px[-1 - n][1]:
            out[k] = round((last / px[-1 - n][1] - 1) * 100, 2)
    y0 = str(px[-1][0])[:4]
    prev = [v for d, v in px if str(d)[:4] < y0]
    if prev and prev[-1]:
        out['ytd'] = round((last / prev[-1] - 1) * 100, 2)
    return out


def tickers_of(board):
    out = []
    for k in ('top40', 'nh_list'):
        for r in board.get(k) or []:
            t = r.get('t') if isinstance(r, dict) else r
            if isinstance(t, str) and t and t not in out:
                out.append(t)
    return out


def newhigh_doc(board):
    """숫자판 → 신고가 칩 보관 한 장. 업종 수(count)는 숫자판 값 그대로(TOP40 안 업종별 종목 수)."""
    top = [{k: r.get(k) for k in NH_ROW} for r in board.get('top40') or [] if isinstance(r, dict) and r.get('t')]
    sec = [{'name': x['name'], 'count': x.get('count'), 'pct': x.get('pct')} for x in board.get('sectors') or [] if isinstance(x, dict) and x.get('name')]
    return {'date': str(board.get('date') or '')[:10], 'nh_total': board.get('nh_total'), 'sectors': sec, 'top40': top,
            '_설명': '신고가 업종 칩 보관(그날 풍향계 숫자판 sectors·top40) — core/data/t40_ret.py newhigh. 브리프 지난 호가 숫자판이 없을 때 읽음.'}


def newhigh_main(argv):
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
    import prices
    a = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith('--')}
    us = a.get('--us') or prices.last_us_session().isoformat()
    if '--board' in a:
        board, bsrc = jload(a['--board'], {}) or {}, a['--board']
    else:
        sys.argv = [sys.argv[0]]
        import why_targets
        board, bsrc = why_targets.load_board(us)
    doc = newhigh_doc(board or {})
    if doc['date'] != us or not doc['top40']:
        print(f'신고가 보관 건너뜀 — 숫자판 날짜 {doc["date"] or "없음"}·TOP40 {len(doc["top40"])}종목(원하는 날 {us}, {bsrc})')
        return 0
    jsave(os.path.join(NH_DIR, f'{us}.json'), doc)
    print(f'신고가 보관 {us}: 업종 {len(doc["sectors"])} · TOP40 {len(doc["top40"])}종목')
    return 0


def main(argv):
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
    import prices
    a = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith('--')}
    us = a.get('--us') or prices.last_us_session().isoformat()
    if '--board' in a:
        board, bsrc = jload(a['--board'], {}) or {}, a['--board']
    else:
        sys.argv = [sys.argv[0]]   # why_targets.arg()가 우리 인자를 읽지 않게
        import why_targets
        board, bsrc = why_targets.load_board(us)
    T = tickers_of(board or {})
    if not T:
        print(f'TOP40 종목을 못 읽음({bsrc}) — ret.json 그대로')
        last_run(us, False, f'TOP40 종목을 못 읽음({bsrc})'); return 1
    since = (dt.date.fromisoformat(us) - dt.timedelta(days=int(756 * 1.47) + 20)).isoformat()   # 3년 + 여유
    res = prices.get_daily(T, since=since, app='brief-t40', allow_fetch='--no-fetch' not in argv)
    lst, miss = {}, {}
    for t in T:
        b = res.get(t)
        if not b:
            miss[t] = '시세 없음(풀·야후 모두 못 받음 — 상장 폐지·티커 바뀜 의심)'; continue
        r = returns(b)
        if not r:
            miss[t] = '일봉 모자람'; continue
        if getattr(b, 'stale', False):
            r['stale'] = b.last
        if len([k for k in N if k in r]) < len(N):
            r['short'] = len(b)   # 상장 3년 안 된 종목 — 긴 기간은 빈칸이 맞음
        lst[t] = r
    jsave(os.path.join(OUT, 'ret.json'), {'asof': us, 'board': bsrc if not str(bsrc).startswith('/') else os.path.basename(str(bsrc)),
                                         'made': prices.now_kst().isoformat(timespec='minutes'),
                                         'src': {'pool': sorted(t for t in lst if (res.get(t) and res[t].src == 'pool')),
                                                 'direct': sorted(res.meta.get('direct') or [])},
                                         'list': lst, 'miss': miss,
                                         '_설명': '신고가 TOP40 수익률(조정가) — core/data/t40_ret.py. 화면 brief/wind.js가 hilo 다음으로 읽음.'})
    # 한 번 받은 종목은 풀에 쌓이게 — consumers.json brief 소비자가 이 목록을 읽음
    up = jload(os.path.join(OUT, 'universe.json'), {}) or {}
    seen = dict(up.get('seen') or {})
    for t in T:
        seen[t] = us
    cut = (dt.date.fromisoformat(us) - dt.timedelta(days=KEEP_DAYS)).isoformat()
    seen = {t: d for t, d in seen.items() if d >= cut}
    jsave(os.path.join(OUT, 'universe.json'), {'updated': us, 'list': sorted(seen), 'seen': seen,
                                              '_설명': f'신고가 TOP40에 든 종목(마지막으로 든 뒤 {KEEP_DAYS}일) — 공동 시세 풀이 받는 목록(consumers.json brief)'})
    print(f"TOP40 수익률 {len(lst)}/{len(T)} · 풀 {len(T) - len(res.meta.get('direct') or []) - len(miss)} · 야후 직접 {len(res.meta.get('direct') or [])} · 빈 곳 {len(miss)}"
          + (f" ({', '.join(list(miss)[:8])})" if miss else ''))
    last_run(us, True, f'{len(lst)}/{len(T)} · 빈 곳 {len(miss)}')
    return 0


def last_run(us, ok, why):
    """돌린 결과 한 줄(성공·실패 모두) — jobs.json의 '|| echo'가 실패를 삼켜도 까닭이 저장소에 남게(12/10 B: 10:35 검사 뒤 ret.json이 안 생겼는데 까닭을 알 수 없었음)."""
    try:
        import prices
        at = prices.now_kst().isoformat(timespec='minutes')
    except Exception:  # noqa
        at = dt.datetime.now().isoformat(timespec='minutes')
    jsave(os.path.join(OUT, 'last_run.json'), {'at': at, 'us': us, 'ok': ok, 'why': str(why)[:300]})


def selftest():
    d0 = dt.date(2023, 1, 2)
    rows, k = [], 0
    d = d0
    while len(rows) < 800:
        if d.weekday() < 5:
            rows.append({'date': d.isoformat(), 'close': 100 + k, 'adjclose': 100 + k}); k += 1
        d += dt.timedelta(days=1)
    r = returns(rows)
    last = rows[-1]['adjclose']
    assert abs(r['w1'] - round((last / rows[-6]['adjclose'] - 1) * 100, 2)) < 1e-9, r
    assert set(r) == {'w1', 'm1', 'm3', 'y1', 'y3', 'ytd'}, r
    assert returns(rows[-30:]).keys() >= {'w1', 'm1'} and 'y1' not in returns(rows[-30:])
    assert tickers_of({'top40': [{'t': 'A'}, {'t': 'B'}], 'nh_list': [{'t': 'B'}, {'t': 'C'}]}) == ['A', 'B', 'C']
    nd = newhigh_doc({'date': '2026-12-11', 'nh_total': 3, 'top40': [{'t': 'A', 'name': 'a', 'sector': '기술', 'spark': [1, 2], 'chg': 1.2}, {'name': '티커 없음'}],
                      'sectors': [{'name': '기술', 'count': 1, 'pct': 100.0}]})
    assert nd['date'] == '2026-12-11' and len(nd['top40']) == 1 and 'spark' not in nd['top40'][0] and nd['top40'][0]['mcap'] is None and nd['sectors'][0]['count'] == 1, nd
    print('t40_ret selftest 통과', r)


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        selftest()
    elif sys.argv[1:2] == ['newhigh']:
        sys.exit(newhigh_main(sys.argv[2:]))
    else:
        try:
            sys.exit(main(sys.argv[1:]))
        except SystemExit:
            raise
        except Exception as e:  # noqa — 까닭을 남기고 실패로 끝냄
            last_run(None, False, f'{type(e).__name__}: {e}')
            raise
