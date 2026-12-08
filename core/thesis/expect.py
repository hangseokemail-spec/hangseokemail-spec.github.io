#!/usr/bin/env python3
"""'기대 깨짐' 줄 + 괴리 경보(그림자) — O-hq-점선면 3 항목 1·2 (2026-12-08 B 실행기).

석스님 결정(12/8): 가격은 파는 신호가 아니라 '시장이 던진 반대표' 증거 칸이다. 울렸을 때 최대 행동 = 추가 매수 멈춤 + 부검 3문.
기계적 손절이 아니다. 화면·알림 없이 비공개 장부(seoks-ledger thesis/)에만 적는다(그림자).

1) expect_break(axis): 축 ETF ÷ SPY 상대강도가 26주(130거래일) 저점을 새로 쓰면 '닿음', 저점 2% 안이면 '근처'.
   축 ETF: ai=QQQ · semi=SMH · cyber=CIBR(없으면 HACK). 공동 시세 풀만 읽는다(allow_fetch 없음).
2) gap_alerts(axis, card_status): 축 감시 종목·축 ETF가 52주 고점 대비 −20% 이하인데 그 축 논리 카드가 '멀음'(닿음·근처 0)이면
   경보 줄 + 부검 3문. 문턱은 −20 한 줄(다단 경보 없음). 같은 종목은 고점이 새로 나기 전까지 한 번만(alerts.jsonl에 '처음 울린 날').
4) release_check(alert, rows): 멈춤 해제 조건(초안 — 사전 약정 서명 전 그림자) ① 고점 대비 −10% 위 회복 ② 저점 뒤 20거래일 새 저점 없음
   → '해제 가능' ③ 40거래일 지나도 안 풀리면 '재검토 기한'(이유 한 줄을 새로). cards.py가 열린 경보마다 매일 보고 alerts.jsonl에 release 줄.
3) replay(2026): 감시 종목·축 ETF마다 2026년 고점 뒤 −20%가 몇 주 만에 울렸나(8주 안이면 '빨랐음') — 카드 과거 상태는 없어 가격 조건만.

    python3 core/thesis/expect.py replay --out <seoks-ledger>/thesis/replay-2026.json
    python3 core/thesis/expect.py selftest
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'data'))

AXIS_ETF = {'ai': ['QQQ'], 'semi': ['SMH'], 'cyber': ['CIBR', 'HACK']}
BENCH = 'SPY'
RS_WIN = 130      # 26주
HIGH_WIN = 252    # 52주
GAP = -20.0       # 한 줄 문턱
QUESTIONS = ['이 판단이 틀렸다면 무엇 때문인가 — 논리 카드 어느 지표가 먼저 꺾일까',
             '이 종목·축의 추정치는 지난 3개월 얼마나 내려왔나(하향 비율)',
             '같은 축의 다른 종목도 함께 꺾였나, 이 종목만인가']


def closes(sym):
    import prices
    r = prices.get_daily([sym], allow_fetch=False)
    return [(x['date'], float(x['close'])) for x in (r.get(sym) or []) if x.get('close') is not None]


def _etf(axis, get=closes):
    for s in AXIS_ETF.get(axis, []):
        rows = get(s)
        if rows:
            return s, rows
    return None, []


def expect_break(axis, get=closes):
    etf, rows = _etf(axis, get)
    bench = dict(get(BENCH))
    rs = [(d, v / bench[d]) for d, v in rows if bench.get(d)]
    if len(rs) < RS_WIN + 1:
        return {'id': 'expect_break', 'name': '기대 깨짐 — 축 ETF÷SPY 26주 저점', 'etf': etf, 'status': '자료 없음', 'value': None}
    win = [v for _, v in rs[-RS_WIN - 1:-1]]
    lo, now = min(win), rs[-1][1]
    fired = None
    for i in range(len(rs) - 1, max(RS_WIN, len(rs) - 60) - 1, -1):  # 최근 60거래일 안 마지막 새 저점
        if rs[i][1] < min(v for _, v in rs[i - RS_WIN:i]):
            fired = rs[i][0]
            break
    st = '닿음' if now < lo else ('근처' if now <= lo * 1.02 else '멀음')
    return {'id': 'expect_break', 'name': '기대 깨짐 — 축 ETF÷SPY 26주 저점', 'etf': etf, 'asof': rs[-1][0],
            'value': round((now / lo - 1) * 100, 1), 'unit': '% (26주 저점 대비)', 'status': st, 'fired': fired,
            'note': '가격은 깨짐 조건이 아니다 — 시장이 던진 반대표. 닿으면 추가 매수 멈춤 + 부검 3문(12/8 석스님)'}


def drawdown(rows):
    if not rows:
        return None, None
    w = rows[-HIGH_WIN:]
    hi_d, hi = max(w, key=lambda x: x[1])
    return round((rows[-1][1] / hi - 1) * 100, 1), hi_d


def gap_alerts(axis, card_far, watch, seen=None, get=closes):
    """card_far: 그 축 카드가 '멀음'(닿음·근처 0)인가. seen: {(sym, 고점 날짜)} 이미 울린 것 → 새 줄만."""
    seen = seen or set()
    out = []
    etf, _ = _etf(axis, get)
    for s in ([etf] if etf else []) + list(watch):
        rows = get(s)
        dd, hi_d = drawdown(rows)
        if dd is None or dd > GAP or not card_far or (s, hi_d) in seen:
            continue
        out.append({'axis': axis, 'sym': s, 'dd': dd, 'peak': hi_d, 'asof': rows[-1][0], 'first': rows[-1][0],
                    'card': '멀음', 'act': '추가 매수 멈춤 + 부검 3문', 'questions': QUESTIONS, 'shadow': True})
    return out


# ── 멈춤 해제 조건(12/9 제미나이 기획 검토 4 — 해제 규칙 없는 브레이크는 반등장에서 발을 묶는다) ──
# 초안 값: 사전 약정(core/thesis/PLEDGE.md 4칸) 석스님 서명(12/21) 전까지 그림자. 서명되면 이 세 숫자만 바꾼다.
RELEASE_UP = -10.0      # ① 회복: 경보 고점 대비 −10% 위로 올라오면 '해제 가능'
RELEASE_BASE_D = 20     # ② 바닥 다짐: 경보 뒤 가장 낮은 날로부터 20거래일 동안 새 저점이 없으면 '해제 가능'
REVIEW_D = 40           # ③ 시간 상한: 경보 뒤 40거래일(약 8주) — 풀리지 않았으면 '재검토 기한'(멈춤을 이어가려면 이유 한 줄을 새로)


def release_check(alert, rows):
    """경보 한 줄(sym·peak·first) + 그 종목 종가 → {'state': 멈춤|해제 가능|재검토 기한, 'why', 'days'}"""
    first = alert.get('first') or alert.get('asof')
    pk = [v for d, v in rows if d == alert.get('peak')]
    after = [(d, v) for d, v in rows if first and d >= first]
    if not pk or not after:
        return {'state': '멈춤', 'why': '자료 없음 — 해제 판단 못 함', 'days': 0}
    peak = pk[0]
    d_now, v_now = after[-1]
    dd = (v_now / peak - 1) * 100
    if dd > RELEASE_UP:
        return {'state': '해제 가능', 'why': f'고점 대비 {dd:.1f}% — {RELEASE_UP:g}% 위로 회복({d_now})', 'days': len(after) - 1}
    lo_i = min(range(len(after)), key=lambda i: after[i][1])
    if len(after) - 1 - lo_i >= RELEASE_BASE_D:
        return {'state': '해제 가능', 'why': f'{after[lo_i][0]} 저점 뒤 {len(after) - 1 - lo_i}거래일 새 저점 없음(바닥 다짐)', 'days': len(after) - 1}
    if len(after) - 1 >= REVIEW_D:
        return {'state': '재검토 기한', 'why': f'경보 뒤 {len(after) - 1}거래일 — 멈춤을 이어가려면 이유 한 줄을 새로', 'days': len(after) - 1}
    return {'state': '멈춤', 'why': f'고점 대비 {dd:.1f}% · 저점 뒤 {len(after) - 1 - lo_i}거래일', 'days': len(after) - 1}


def replay(year=2026, axes=None, get=closes):
    axes = axes or json.load(open(os.path.join(HERE, 'axes.json'), encoding='utf-8'))
    out = []
    for ax in ('ai', 'semi', 'cyber'):
        etf, _ = _etf(ax, get)
        for s in ([etf] if etf else []) + list(axes[ax]['watch']):
            rows = get(s)
            yr = [r for r in rows if r[0][:4] == str(year)]
            if not yr:
                out.append({'axis': ax, 'sym': s, 'note': '자료 없음'})
                continue
            idx0 = rows.index(yr[0])
            peak_d, peak, fire = None, -1, None
            for i in range(idx0, len(rows)):
                d, v = rows[i]
                hi_d, hi = max(rows[max(0, i - HIGH_WIN + 1):i + 1], key=lambda x: x[1])
                if (v / hi - 1) * 100 <= GAP:
                    fire, peak_d, peak = d, hi_d, hi
                    break
            if not fire:
                ytd_hi = max(yr, key=lambda x: x[1])
                out.append({'axis': ax, 'sym': s, 'peak': ytd_hi[0], 'fired': None, 'max_dd': round((min(v for d, v in rows if d >= ytd_hi[0]) / ytd_hi[1] - 1) * 100, 1)})
                continue
            wk = (dt.date.fromisoformat(fire) - dt.date.fromisoformat(peak_d)).days / 7
            out.append({'axis': ax, 'sym': s, 'peak': peak_d, 'fired': fire, 'weeks': round(wk, 1), 'within8': wk <= 8})
    fired = [r for r in out if r.get('fired')]
    return {'year': year, 'rule': f'52주 고점 대비 {GAP}% (카드 과거 상태 없음 — 가격 조건만)', 'rows': out,
            'summary': {'n': len(out), 'fired': len(fired), 'within8': sum(1 for r in fired if r.get('within8'))}}


def selftest():
    import math
    base = dt.date(2025, 1, 1)
    days = [(base + dt.timedelta(days=i)).isoformat() for i in range(600) if (base + dt.timedelta(days=i)).weekday() < 5]
    series = {
        'SPY': [(d, 100.0 + i * 0.1) for i, d in enumerate(days)],
        'SMH': [(d, 100.0 + (i * 0.3 if i < 300 else 90 - (i - 300) * 0.4)) for i, d in enumerate(days)],
        'QQQ': [(d, 100.0 + i * 0.2) for i, d in enumerate(days)],
        'MU': [(d, 100.0 + 20 * math.sin(i / 30.0) + i * 0.05) for i, d in enumerate(days)],
    }
    get = lambda s: series.get(s, [])
    eb = expect_break('semi', get)
    assert eb['status'] == '닿음' and eb['fired'], eb
    assert expect_break('ai', get)['status'] != '닿음'
    assert expect_break('cyber', get)['status'] == '자료 없음'
    al = gap_alerts('semi', True, ['MU'], get=get)
    assert any(a['sym'] == 'SMH' for a in al) and all(len(a['questions']) == 3 for a in al), al
    assert gap_alerts('semi', False, ['MU'], get=get) == []
    seen = {(a['sym'], a['peak']) for a in al}
    assert gap_alerts('semi', True, ['MU'], seen=seen, get=get) == []
    # 멈춤 해제: 계속 빠지면 멈춤, 바닥 다진 뒤면 해제 가능, 오래되면 재검토 기한
    smh = series['SMH']
    a0 = [a for a in al if a['sym'] == 'SMH'][0]
    assert release_check(a0, smh)['state'] in ('멈춤', '재검토 기한')
    up = smh + [(f'2027-0{m}-01', 1000.0) for m in range(1, 2)]
    assert release_check(a0, up)['state'] == '해제 가능'
    flat_start = smh.index([x for x in smh if x[0] >= a0['first']][0])
    flat = smh[:flat_start + 1] + [(f'2028-{1 + i // 28:02d}-{1 + i % 28:02d}', smh[flat_start][1] + 0.01) for i in range(25)]
    r_flat = release_check(a0, flat)
    assert r_flat['state'] == '해제 가능' and '바닥' in r_flat['why'], r_flat
    down = smh[:flat_start + 1] + [(f'2028-{1 + i // 28:02d}-{1 + i % 28:02d}', smh[flat_start][1] - i) for i in range(45)]
    assert release_check(a0, down)['state'] == '재검토 기한'
    assert release_check({'peak': 'x', 'first': 'y'}, smh)['state'] == '멈춤'
    rp = replay(2026, {'ai': {'watch': []}, 'semi': {'watch': ['MU']}, 'cyber': {'watch': []}}, get)
    assert rp['summary']['n'] >= 2, rp
    print('expect selftest 통과')


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        selftest()
    elif sys.argv[1:2] == ['replay']:
        r = replay()
        p = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
        s = json.dumps(r, ensure_ascii=False, indent=1)
        if p:
            os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
            open(p, 'w', encoding='utf-8').write(s + '\n')
        print(json.dumps(r['summary'], ensure_ascii=False))
    else:
        print(__doc__)
