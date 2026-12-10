#!/usr/bin/env python3
"""종목 낙폭 — 브리프 Chart 칸의 '고점 −18%'·물속 그래프·3년 최대/평균 낙폭 선 (석스님 12/10 10:59, 일감 20261210-1102-차트-낙폭).

석스님: "브리프 차트 칸에 기업들의 mdd 같은것도 표기해주자.. 52주 신고가 대비 하락률도 넣어주고... 지금 얼마나 빠져 있는지도 궁금해서..
그리고 그 기업의 3년 정도 mdd 최대 하락과 평균 하락 값에 선을 연하게 그어주면 대략 어느정도 빠지는데 보통 정도구나 아니면 정도가 심하구나를 직관적으로 알 수 있을것 같아."

숫자는 모두 코드로, 공동 시세 풀 일봉의 조정가(adjclose — 분할·배당 반영)에서만(core/data/prices.py get_daily).
풀에 없거나 묵은 종목은 get_daily가 야후에서 바로 받고(src='direct'), 받은 종목은 core/data/dd/universe.json에 쌓여
consumers.json 'brief_dd' 소비자로 다음 회차부터 풀이 받는다(막혔다고 비우지 않음 — 12/10 원칙).

정의(화면 풀이도 그대로):
  dd52   = 오늘 종가 ÷ 최근 252거래일 최고 종가 − 1                         (52주 고점 대비, %)
  mdd3   = 최근 756거래일 안에서 앞선 최고점 대비 가장 깊었던 하락              (3년 최대 낙폭, %)
  avgdd3 = 같은 3년 안 하락 구간(고점 → 새 고점 회복 전까지)의 바닥 가운데
           −5%보다 깊은 것들의 평균 — '보통 한 번 빠지면 이 정도'. 지금 진행 중인 구간도 넣는다(바닥은 지금까지).
  n_ep   = 그 구간 수(2개 미만이면 화면은 선 대신 '표본 적음')
  dd_w   = 최근 1년 주간 하락률(5거래일 간격, 마지막 값 = 오늘 = dd52). 각 점 = 그날 종가 ÷ 그날까지 252거래일 최고 − 1
  yrs    = 계산에 쓴 기간(년). 3년이 안 되면 short: true → 화면에 '상장 ○년치'

    python3 core/data/drawdown.py [--us YYYY-MM-DD] [--no-fetch] [--only T1,T2]
    python3 core/data/drawdown.py selftest
결과: core/data/drawdown.json {"_meta": {...}, "<티커>": {asof, dd52, mdd3, avgdd3, n_ep, yrs, dd_w, [short]}}
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, 'drawdown.json')
UNI = os.path.join(HERE, 'dd', 'universe.json')
N52, N3Y, STEP, EP_MIN = 252, 756, 5, -5.0
KEEP_DAYS = 120


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, o, compact=False):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    s = json.dumps(o, ensure_ascii=False, separators=(',', ':')) if compact else json.dumps(o, ensure_ascii=False, indent=1)
    open(tmp, 'w', encoding='utf-8').write(s + '\n')
    os.replace(tmp, p)


def r1(x):
    return round(x * 100, 1)


def calc(px):
    """종가 목록(오래된 → 최근, 조정가) → {dd52, mdd3, avgdd3, n_ep, yrs, dd_w, short?} · 모자라면 None."""
    px = [float(v) for v in px if v]
    if len(px) < 30:
        return None
    w3 = px[-N3Y:]
    last = px[-1]
    dd52 = last / max(px[-N52:]) - 1
    # 3년 안: 앞선 최고점 대비 하락 — 구간(고점 → 그 고점 회복 전까지)마다 바닥
    peak, mdd, troughs, cur = w3[0], 0.0, [], None
    for v in w3:
        if v >= peak:
            if cur is not None:
                troughs.append(cur)
            peak, cur = v, None
            continue
        d = v / peak - 1
        mdd = min(mdd, d)
        cur = d if cur is None else min(cur, d)
    if cur is not None:
        troughs.append(cur)   # 진행 중인 구간(바닥은 지금까지)
    deep = [t for t in troughs if t * 100 < EP_MIN]
    # 1년 물속 그래프 — 마지막 점이 오늘이 되게 뒤에서부터 5거래일 간격
    n = len(px)
    idx = list(range(n - 1, max(n - 1 - N52, -1), -STEP))[::-1]
    dd_w = [r1(px[i] / max(px[max(0, i - N52 + 1):i + 1]) - 1) for i in idx]
    out = {'dd52': r1(dd52), 'mdd3': r1(mdd), 'avgdd3': r1(sum(deep) / len(deep)) if deep else None,
           'n_ep': len(deep), 'yrs': round(len(w3) / 252, 1), 'dd_w': dd_w}
    if len(w3) < N3Y:
        out['short'] = True
    return out


def tickers(us=None):
    """Chart 탭에 나오는 종목 전부: 매수 TOP10 후보(top10.json pool) + Picker 명부(index.json list) + TOP100(풀 명부의 top100 몫)."""
    d = os.path.join(HUB, 'chart', 'data')
    T = []
    for z in (jload(os.path.join(d, 'top10.json'), {}) or {}).get('pool') or []:
        T.append(z.get('t'))
    for x in (jload(os.path.join(d, 'index.json'), {}) or {}).get('list') or []:
        T.append(x.get('t'))
    try:
        sys.path.insert(0, HERE)
        import prices
        p = prices.pool_dir()
        u = (jload(os.path.join(p, 'universe.json'), {}) or {}).get('syms') or {} if p else {}
        T += [s for s, v in u.items() if 'top100' in (v.get('apps') or [])]
    except Exception:  # noqa — 서버 밖이면 TOP100 몫만 빠짐
        pass
    return [t for t in dict.fromkeys(t for t in T if isinstance(t, str) and t and not t.startswith('^'))]


CHUNK = 60


def _ok(v):
    try:
        return v is not None and float(v) > 0
    except (TypeError, ValueError):
        return False


def main(argv):
    sys.path.insert(0, HERE)
    import prices
    a = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith('--')}
    us = a.get('--us') or prices.last_us_session().isoformat()
    T = a['--only'].split(',') if '--only' in a else tickers(us)
    if not T:
        print('종목 목록을 못 읽음(chart/data/top10.json·index.json) — drawdown.json 그대로'); return 1
    since = (dt.date.fromisoformat(us) - dt.timedelta(days=int(N3Y * 1.47) + 20)).isoformat()
    out, miss, stale, direct = {}, {}, [], set()
    for i in range(0, len(T), CHUNK):   # 한 번에 CHUNK 종목씩 — 일봉 3년치를 다 올려 메모리 한도(jobs mem_mb)를 넘지 않게
        part = T[i:i + CHUNK]
        res = prices.get_daily(part, since=since, app='brief-dd', allow_fetch='--no-fetch' not in argv)
        direct |= set(res.meta.get('direct') or [])
        for t in part:
            b = res.get(t)
            if not b:
                miss[t] = '시세 없음(풀·야후 모두 못 받음)'; continue
            rows = sorted((r for r in b if r.get('date', '') <= us), key=lambda r: r.get('date', ''))
            # 한 종목 안에서 adjclose·close를 섞지 않음(분할 종목 가짜 폭락 막기), 값 없는·0 이하 행은 빼고 그 마지막 날을 asof로
            col = 'adjclose' if rows and all(_ok(x.get('adjclose')) for x in rows) else 'close'
            rows = [x for x in rows if _ok(x.get(col))]
            r = calc([float(x[col]) for x in rows])
            if not r:
                miss[t] = '일봉 모자람'; continue
            r = {'asof': rows[-1]['date'], **r}
            if r['asof'] < us:
                stale.append(t)
            out[t] = r
        del res
    old = jload(OUT, {}) or {}
    if '--only' not in a and len(out) < max(1, len(T) // 2):
        print(f'낙폭 {len(out)}/{len(T)} — 절반도 못 받음(풀·야후 이상), drawdown.json 그대로 두고 실패'); return 1
    for t in miss:   # 이번에 못 받은 종목은 어제 값을 남기고 묵음으로 셈(화면이 비지 않게, dd_check가 asof로 잡음)
        if isinstance(old.get(t), dict):
            out[t] = old[t]; stale.append(t)
    if '--only' in a:   # 몇 종목만 다시 — 나머지는 그대로 둠
        keep = {k: v for k, v in old.items() if not k.startswith('_') and k not in out}
        out = {**keep, **out}
    meta = {'asof': us, 'made': prices.now_kst().isoformat(timespec='minutes'), 'n': len(out),
            'src': {'direct': sorted(direct)}, 'stale': stale, 'miss': miss,
            'def': {'dd52': '오늘 종가 ÷ 최근 252거래일 최고 종가 − 1(조정가, %)',
                    'mdd3': '최근 756거래일 안 앞선 최고점 대비 가장 깊은 하락(%)',
                    'avgdd3': '같은 3년 안 하락 구간(고점→회복 전) 바닥 가운데 −5%보다 깊은 것들의 평균(%) — 진행 중 구간 포함',
                    'n_ep': '그 구간 수(2개 미만이면 화면은 선 대신 표본 적음)',
                    'dd_w': '최근 1년 5거래일 간격 52주 고점 대비 하락률(%), 마지막 = 오늘 = dd52'},
            '_설명': '종목 낙폭 — core/data/drawdown.py(서버 잡 drawdown 화~토 06:40·07:52). 화면 brief/chart.js가 읽음.'}
    jsave(OUT, {'_meta': meta, **{k: out[k] for k in sorted(out)}}, compact=True)
    up = jload(UNI, {}) or {}
    seen = dict(up.get('seen') or {})
    for t in direct:   # 풀 밖에서 받은 종목 → 다음부터 풀이 받게
        seen[t] = us
    cut = (dt.date.fromisoformat(us) - dt.timedelta(days=KEEP_DAYS)).isoformat()
    seen = {t: d for t, d in seen.items() if d >= cut}
    jsave(UNI, {'updated': us, 'list': sorted(seen), 'seen': seen,
                '_설명': f'낙폭 계산 때 풀에 없어 야후에서 바로 받은 종목(마지막 뒤 {KEEP_DAYS}일) — 공동 시세 풀이 받는 목록(consumers.json brief_dd)'})
    print(f"낙폭 {len(out)}/{len(T)} · 야후 직접 {len(direct)} · 묵음 {len(stale)} · 빈 곳 {len(miss)}"
          + (f" ({', '.join(list(miss)[:8])})" if miss else ''))
    return 0


def selftest():
    # ① 100 → 120(고점) → 90(−25%) → 125(새 고점) → 115(−8%) → 130 → 117(진행 중 −10%)
    def ramp(a, b, k):
        return [a + (b - a) * i / k for i in range(1, k + 1)]
    px = [100.0] + ramp(100, 120, 100) + ramp(120, 90, 100) + ramp(90, 125, 100) + ramp(125, 115, 50) + ramp(115, 130, 50) + ramp(130, 117, 50)
    r = calc(px)
    assert len(px) < N3Y and r['short'], r
    assert r['mdd3'] == -25.0, r
    assert r['n_ep'] == 3 and abs(r['avgdd3'] - round((-25 - 8 - 10) / 3, 1)) < 1e-9, r
    assert r['dd52'] == -10.0 and r['dd_w'][-1] == r['dd52'], r
    assert all(v <= 0 for v in r['dd_w']) and len(r['dd_w']) == 51, (len(r['dd_w']), r['dd_w'][:3])
    # ② −5%보다 얕은 출렁임은 구간으로 안 셈, 3년보다 길면 앞부분은 버림
    px2 = [50.0] * 400 + [100.0, 97.0, 100.0, 101.0, 96.0, 102.0] + [102.0] * 700
    r2 = calc(px2)
    assert r2['n_ep'] == 0 and r2['avgdd3'] is None and r2['mdd3'] == -5.0 and 'short' not in r2 and r2['dd52'] == 0.0, r2
    # ③ 52주 고점 = 최근 252거래일 안(그보다 오래된 고점은 dd52에 안 씀)
    px3 = [200.0] + [100.0] * 300
    r3 = calc(px3)
    assert r3['dd52'] == 0.0 and r3['mdd3'] == -50.0, r3
    assert calc([1.0] * 10) is None
    print('drawdown selftest 통과', {k: r[k] for k in ('dd52', 'mdd3', 'avgdd3', 'n_ep', 'yrs')})


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        selftest()
    else:
        sys.exit(main(sys.argv[1:]))
