#!/usr/bin/env python3
"""추천 포트 넷(공격·방어·노후·올라운드) 지키기 — 방아쇠 → 점검 일감 (석스님 2026-12-11 20:29, 서버 코드, 토큰 0).

"이 포트는 너가 매일 뉴스 수집하는 일간지, 주간지 만들면서 어떤 변화가 오거나 너가 자체적인 트리거로 설정한 그런것들에
변화가 오면 너가 자동으로 적절한 순간에 잘 바꿔. 그리고 이유 잘 얘기해주고.. 특히 뭔가를 빼고 뭔가를 넣을 때는 그 설명은
최대한 자세하게 해줘. 왜 빼고.. 왜 이걸 넣었는지.."

  python3 core/wealth/ports_watch.py run --ledger <seoks-ledger> --hub <허브> [--dry] [--weekly]

이 코드는 '바꿀까 볼 때'만 정한다(숫자·규칙). 바꿀지·무엇으로는 판단(JUDGE.md 13절 '포트 운용')이 정한다.
방아쇠(포트마다, 최신 모아보기 판단의 model_ports 기준 — 체결일부터 허브 stock/data/px 조정 종가로 계산):
  P1 포트 낙폭   체결 뒤 고점 대비 — 공격 -30% · 방어 -10% · 노후 -6% · 올라운드 -13% (잣대 상한의 약 2/3에서 미리 봄)
  P2 종목 낙폭   담은 종목이 체결 뒤 고점(최근 63거래일 안) 대비 — 공격 -25% · 그 밖 -15% (ETF·국채 ETF는 뺌)
  P3 상대 약세   담은 종목이 체결 뒤 최근 20거래일 SPY 대비 -15%p 넘게 뒤처짐
  P4 실적        담은 종목 실적 발표 다음 날(core/data/earnings_cal.json — 미국 날짜)
  P5 논리 카드   core/thesis/status.json 축이 '닿음'(touched>0) — ai·semi 축은 공격·올라운드·방어(AVGO·APH 등)
  P6 시장 국면   브리프 Brief 국면 이름(core/brief/editions/<판>.json brief.regime.name)이 바뀜 — 참고로만 붙이고 혼자는 안 울림
  P7 잣대 이탈   공격·방어가 체결 뒤 63거래일 넘게 QQQ보다 10%p 넘게 뒤처짐 · 노후가 체결 뒤 낙폭 -8%
  P8 주간 점검   (12/16부터 토요일 협의체 안건 묶음이 대신 — --weekly는 남겨 둠)
  P9 종목 조건   담은 종목의 숫자 '빼는 조건'(holdings[].break_rule, 없으면 break_rules.default_rule) 하나라도 참 → 점검,
                 둘 이상이면 '교체 우선'(협의체 안건 맨 앞 '교체 검토'). 조건: 내년 EPS 추정 60일 −5% · 실적 뒤 내년 매출 추정 −3% ·
                 200일선 밑 20거래일+SPY 대비 63일 −15%p · 현금 ETF 단기 금리 3% 밑 · 국채 ETF 낙폭 (12/16 석스님 01:44)
  X1 하루 −15% 이상 · X2 내년 매출 추정 −10% 이상(30일 안 최고 대비) — 임시 협의체 숫자 예외(ports_council.shock_checks)
울리면(12/16 석스님 01:53 — JUDGE 14절 '결정은 주 1회 포트 협의체'): 결정하지 않고 장부 wealth/ports/council/<다음 토요일 주>/queue.jsonl에
쌓는다(토요일 07:20 안건 묶음 ⑤). 예외 = 임시 협의체(P1·X1·X2·사고): 장부 wealth/ports/req/<id>.json + 그날 ports_council.ask(adhoc,
마감 3시간) → tick이 decide → apply. 예전 B '점검 일감'·P9 둘 이상 '교체 우선' 급한 일감 길은 껐다(P9 둘 이상은 안건 맨 앞 '교체 검토').
같은 포트·같은 방아쇠는 3일에 한 번만(wealth/ports/seen.json). 출력엔 개수만.
"""
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import perf as PF  # noqa: E402
import break_rules as BR  # noqa: E402
import ports_council as PC  # noqa: E402
import ports_track as PT  # noqa: E402

PORT_DD = {'공격': -30, '방어': -10, '노후': -6, '올라운드': -13}
HOLD_DD = {'공격': -25}
ETF_LIKE = {'SGOV', 'SHY', 'BIL', 'IEF', 'TIP', 'TLT', 'IAU', 'GLD', 'USMV', 'QQQ', 'SPY', 'SMH', 'XLE', 'XLV', 'XLP', 'RSP', 'SCHD'}
TECH_AXES = ('ai', 'semi')
GAP_DAYS = 3
P4_RULE = 'v1'   # 한 달 평가(12/22~1/21) 동안 공식 방아쇠는 옛 규칙. 1/22에 'v2'로 — v2 결과는 wealth/ports/shadow/p4_v2.jsonl에 나란히 쌓임(12/22 다2)


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def latest_j(L):
    fs = sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', 'all', '*.json')))
    return ((B.load(fs[-1], {}) or {}) if fs else {}), (fs[-1] if fs else None)


def series(hub, t):
    return PF._px_series(hub, t) or {}


def port_nav(hub, mp, start):
    """체결일(start, 미국 날짜) 종가 기준 비중 그대로 들고 감(재조정 없음) → [(날짜, 가치)]."""
    w = {h['ticker']: float(h['weight']) for h in mp.get('holdings') or [] if h.get('weight')}
    s = sum(w.values()) or 1
    S = {t: series(hub, t) for t in w}
    days = sorted(set(d for t in S for d in S[t] if d >= start))
    # 12/21 아스트라 재검토(확신 99): 기준가를 운용 기록(ports_track.simulate)과 같은 함수로 — 체결일 종가, 없으면 그 앞 마지막 종가,
    # 그것도 없으면 첫 시세. 전에는 체결일 시세가 비면 그 종목을 끝까지 현금(1.0)으로 봐 그 뒤 낙폭을 통째로 놓쳤다.
    base = {t: PT.base_px(S[t], start) for t in w}
    out, last = [], {}
    for d in days:
        v = 0.0
        for t, x in w.items():
            ser = S[t]
            if d in ser and ser[d]:
                if not base[t]:
                    base[t] = ser[d]   # 앞 시세가 아예 없던 종목은 첫 시세가 기준
                last[t] = ser[d] / base[t]
            # 12/20 점검 2차: 그날 시세가 빈 종목(묵은 px 파일 등)은 마지막 값 그대로 — 전에는 체결가(1.0)로 되돌아가 가짜 낙폭(시험 -11.5%)
            v += x / s * last.get(t, 1.0)   # 기준가가 생기기 전 그 몫은 제자리(현금)
        out.append((d, v))
    return out


def start_of(at, us_days):
    """체결일 = perf.trade_day(판단 시각 뒤 처음 끝나는 미국 종가 — ports_track 운용 기록과 같은 규칙). 아직 안 끝났으면 None.
    12/20 점검 2차: 전에는 '판단 KST 날짜 − 1일 이후 첫 거래일'이라 낮·저녁 판단은 판단 전에 이미 끝난 종가(하루~한 주 앞)를 체결일로 잡았다."""
    return PF.trade_day(at, us_days) if at else None


def dd_now(vals):
    if not vals:
        return 0.0
    peak, last = max(v for _, v in vals), vals[-1][1]
    return (last / peak - 1) * 100


def hold_checks(hub, t, kind, start):
    """체결일(start) 뒤만 본다 — 넣기 전부터 빠져 있던 것으로 바로 울리지 않게(12/11 시험: 체결 때 이미 63일 고점 대비 -47%인 종목이 있었음)."""
    ser = series(hub, t)
    ks = [k for k in sorted(ser) if k >= start]
    if len(ks) < 2:
        return []
    out = []
    last = ser[ks[-1]]
    win = ks[-63:]
    hi = max(ser[k] for k in win)
    lim = HOLD_DD.get(kind, -15)
    dd = (last / hi - 1) * 100
    if dd <= lim:
        out.append(('P2', f'체결 뒤 고점 대비 {dd:.1f}% (기준 {lim}%)'))
    spy = series(hub, 'SPY')
    k0 = ks[-21] if len(ks) > 21 else ks[0]
    if k0 in spy and ks[-1] in spy:
        rel = (last / ser[k0] - spy[ks[-1]] / spy[k0]) * 100
        if rel <= -15:
            out.append(('P3', f'{min(20, len(ks) - 1)}거래일 SPY 대비 {rel:.1f}%p'))
    return out


def earnings_hits(hub, tickers, today_us):
    d = B.load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    cols = d.get('cols') or ['date', 'symbol']
    ix = {c: i for i, c in enumerate(cols)}
    hit = []
    y = (today_us - dt.timedelta(days=1)).isoformat()
    for r in d.get('rows') or []:
        try:
            if r[ix['symbol']] in tickers and r[ix['date']] == y:
                hit.append(r[ix['symbol']])
        except (IndexError, KeyError):
            continue
    return hit


def earnings_hits_v2(hub, tickers, today_us, us_days):
    """바로 앞 미국 거래일 <= 발표일 < 오늘(오늘 = SPY 마지막 봉 날) → [(티커, 발표일)]. 금요일·휴장 전날 발표가 다음 거래일에 걸린다.
    거래일은 봉이 있는 날(반일장 포함)에 휴장표로 빠진 날을 채워 센다 — SPY 봉 하루가 비어도 휴장으로 보지 않게. 장전 발표도 다음 거래일에(옛 규칙과 같음)."""
    d = B.load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    closed = ((B.load(os.path.join(hub, 'core', 'calendar.json'), {}) or {}).get('us') or {}).get('closed') or {}
    have = set(us_days)
    p = today_us - dt.timedelta(days=1)
    while p.isoformat() not in have and (p.weekday() >= 5 or p.isoformat() in closed) and (today_us - p).days < 7:
        p -= dt.timedelta(days=1)
    out = set()
    for r in d.get('rows') or []:
        x = dict(zip(d.get('cols') or ['date', 'symbol'], r))
        if x.get('symbol') in tickers and p.isoformat() <= str(x.get('date') or '') < today_us.isoformat():
            out.add((x['symbol'], str(x['date'])))
    return sorted(out)


def regime(hub):
    fs = sorted(glob.glob(os.path.join(hub, 'core', 'brief', 'editions', '20*.json')))
    if not fs:
        return None
    e = B.load(fs[-1], {}) or {}
    return ((e.get('brief') or {}).get('regime') or {}).get('name')


def run(L, hub, dry=False, weekly=False, t=None):
    t = t or B.now()
    j, path = latest_j(L)
    mps = [m for m in j.get('model_ports') or [] if m.get('direction') in PORT_DD]
    if not mps:
        print('새 포트 넷이 아직 없음 — 건너뜀'); return 0
    seen_p = os.path.join(L, 'wealth', 'ports', 'seen.json')
    seen = B.load(seen_p, {}) or {}
    today = t.date()
    us_today = dt.date.fromisoformat(max(series(hub, 'SPY'))) if series(hub, 'SPY') else today
    st = B.load(os.path.join(hub, 'core', 'thesis', 'status.json'), {}) or {}
    touched = [a for a, v in (st.get('axes') or {}).items() if (v or {}).get('touched')]
    reg = regime(hub)
    reg_changed = bool(reg and seen.get('_regime') and seen.get('_regime') != reg)
    snap_p = os.path.join(L, 'wealth', 'ports', 'est_snap.json')
    C = BR.Ctx(hub, B.load(snap_p, {}) or {})
    C.snap = BR.snap_update(C.snap, C.Y, us_today.isoformat()) if C.Y else C.snap
    rules_of = {}
    for p in j.get('picks') or []:
        for h in p.get('holdings') or []:
            if isinstance(h, dict) and h.get('break_rule'):
                rules_of[(p.get('direction') or p.get('title'), h.get('ticker'))] = h['break_rule']
    hits, p4v2 = [], []
    us_days = sorted(series(hub, 'SPY'))
    seen2_p = os.path.join(L, 'wealth', 'ports', 'shadow', 'p4_v2_seen.json')   # 다2 — 그림자 중복 방지는 공식 seen.json과 다른 파일
    seen2 = B.load(seen2_p, {})
    if not isinstance(seen2, dict):   # 배열·null 등 깨진 그림자 파일은 빈 것으로 — 공식 실행이 여기서 멈추지 않게
        if seen2 is not None:
            print('P4 v2 중복 기록이 깨져 새로 시작(공식은 그대로)', file=sys.stderr)
        seen2 = {}
    moved = [k_ for k_ in seen if k_.startswith('v2|')]   # 12/22 한때 공식 seen.json에 섞여 들어간 그림자 키를 옮김
    if moved:
        for k_ in moved:
            seen2.setdefault(k_[3:], seen[k_])
        try:   # 그림자 파일에 저장된 뒤에만 공식 seen에서 지운다 — 저장이 실패하면 키를 남겨 다음 실행이 다시 옮김
            if not dry:
                B.write(seen2_p, seen2, mode=0o644)
            for k_ in moved:
                seen.pop(k_)
        except Exception as e:  # noqa: BLE001
            print(f'P4 v2 섞인 키 못 옮김(공식 seen에 그대로 둠): {type(e).__name__}', file=sys.stderr)
    for mp in mps:
        kind = mp['direction']
        fill = str(mp.get('fill_at') or j.get('at') or '')
        start = start_of(fill, sorted(series(hub, 'SPY')))
        trig = []
        if start:
            nav = port_nav(hub, mp, start)
            dd = dd_now(nav)
            if dd <= PORT_DD[kind]:
                trig.append(('P1', f'체결 뒤 고점 대비 {dd:.1f}% (기준 {PORT_DD[kind]}%)'))
            if kind == '노후' and dd <= -8:
                trig.append(('P7', f'노후 낙폭 {dd:.1f}% — 잣대(-10%) 가까움'))
            if kind in ('공격', '방어') and len(nav) > 63:
                q = series(hub, 'QQQ')
                if start in q and nav[-1][0] in q:
                    gap = (nav[-1][1] - 1 - (q[nav[-1][0]] / q[start] - 1)) * 100
                    if gap <= -10:
                        trig.append(('P7', f'체결 뒤 QQQ 대비 {gap:.1f}%p'))
        tick = [h['ticker'] for h in mp.get('holdings') or []]
        for tk in tick:
            if tk in ETF_LIKE:
                continue
            for code, why in (hold_checks(hub, tk, kind, start) if start else []):
                trig.append((code, f'{tk}: {why}'))
        for h in mp.get('holdings') or []:
            tk = h.get('ticker')
            rule = h.get('break_rule') or rules_of.get((kind, tk)) or BR.default_rule(tk, h.get('kind', ''))
            res = BR.evaluate(rule, tk, C)
            k = sum(1 for x in res if x['hit'])
            if k:
                trig.append(('P9', f"{tk}: {'교체 우선 — ' if k >= 2 else ''}{BR.say(res)}"))
        for c in PC.shock_checks(hub, mp.get('holdings') or [], C):
            trig.append((c['code'], c['why']))
        v1 = earnings_hits(hub, set(tick), us_today)
        try:
            v2 = earnings_hits_v2(hub, set(tick), us_today, us_days)
        except Exception as e:  # noqa: BLE001 — 그림자 계산이 깨져도 공식 방아쇠는 그대로(v2가 공식이 되면 그대로 올림)
            if P4_RULE != 'v1':
                raise
            print(f'P4 v2 비교 실패(공식은 그대로): {type(e).__name__}', file=sys.stderr)
            v2 = []
        for tk in v1 if P4_RULE == 'v1' else [t_ for t_, _ in v2]:
            trig.append(('P4', f'{tk}: 실적 발표 다음 날'))
        for tk, ed in v2:   # 그림자 — 발표마다 한 번
            if f'{kind}|{tk}|{ed}' not in seen2:
                seen2[f'{kind}|{tk}|{ed}'] = today.isoformat()
                p4v2.append({'at': B.stamp(t), 'us_day': us_today.isoformat(), 'port': kind, 'ticker': tk, 'earn': ed, 'v1': tk in v1})
        if kind != '노후' and any(a in TECH_AXES for a in touched):
            trig.append(('P5', '논리 카드 닿음: ' + ', '.join(a for a in touched if a in TECH_AXES)))
        if weekly:
            trig.append(('P8', '토요일 주간 점검'))
        fresh = []
        for code, why in trig:
            key = f'{kind}|{code}|{why.split(":")[0] if code in ("P2", "P3", "P4", "P9", "X1", "X2") else ""}'
            last = seen.get(key)
            if code != 'P8' and last and (today - dt.date.fromisoformat(last)).days < GAP_DAYS:
                continue
            fresh.append((code, why))
            seen[key] = today.isoformat()
        if fresh:
            hits.append({'port': kind, 'trig': [{'code': c, 'why': w} for c, w in fresh]})
    if reg:
        seen['_regime'] = reg
    if not dry and C.Y:
        B.write(snap_p, C.snap, mode=0o644)
    def _shadow_out():   # 공식 상태(seen.json)·요청·안건을 다 쓴 뒤에, 깨져도 공식 실행은 끝까지
        if dry or not p4v2:   # 섞인 키 이관은 위에서 이미 저장
            return
        try:
            sp = os.path.join(L, 'wealth', 'ports', 'shadow', 'p4_v2.jsonl')
            os.makedirs(os.path.dirname(sp), exist_ok=True)
            if p4v2:
                with open(sp, 'a', encoding='utf-8') as f:
                    f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in p4v2)
            B.write(seen2_p, seen2, mode=0o644)
        except Exception as e:  # noqa: BLE001
            print(f'P4 v2 비교 기록 못 씀(공식은 그대로): {type(e).__name__}', file=sys.stderr)
    if not hits:
        if not dry:
            B.write(seen_p, seen, mode=0o644)
        _shadow_out()
        print('포트 방아쇠 0'); return 0
    rid = B.opaque_id()
    rel = f'wealth/ports/req/{rid}.json'
    adhoc = [h for h in hits if PC.is_adhoc(h['trig'])]
    rec = {'id': rid, 'at': B.stamp(t), 'judgment': os.path.basename(path or ''), 'hits': hits,
           'context': {'brief_regime': reg, 'regime_changed': reg_changed, 'thesis_touched': touched}, 'weekly': weekly,
           'queued': not adhoc}
    n = sum(len(h['trig']) for h in hits)
    if dry:
        print('포트', len(hits), '· 방아쇠', n, '· 임시 협의체' if adhoc else '· 다음 토요일 안건', '(시험 — 안 씀)'); return 0
    B.write(seen_p, seen, mode=0o644)
    # 12/16 석스님 01:53 — 주중 방아쇠는 결정하지 않고 다음 토요일 협의체 안건에 쌓는다(JUDGE 14절). 예전 '점검 일감'·P9 둘 이상 '교체 우선' 급한 일감 길은 끔.
    # 예외 = 임시 협의체(사고·내년 매출 추정 −10%↑·하루 −15%↑·P1): 그날 같은 순서(안건 → 세 자리 → 3시간 마감 → Fable 결정 → Opus 반영).
    B.write(os.path.join(L, rel), rec, mode=0o644)
    key = PC.queue(L, hits, t)
    if adhoc:
        why = '; '.join(f"{h['port']} " + ', '.join(c['code'] for c in h['trig'] if c['code'] in ('P1', 'X1', 'X2', 'X3')) for h in adhoc)
        PC.ask(L, hub, t=t, adhoc=why)
        print('포트', len(hits), '· 방아쇠', n, '→ 임시 협의체(마감 3시간)')
    else:
        print('포트', len(hits), '· 방아쇠', n, f'→ {key} 안건에 쌓음')
    _shadow_out()
    return 0


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd != 'run':
        print(__doc__); return 2
    return run(arg('--ledger', '.'), arg('--hub', os.path.abspath(os.path.join(HERE, '..', '..'))), '--dry' in sys.argv, '--weekly' in sys.argv)


if __name__ == '__main__':
    sys.exit(main())
