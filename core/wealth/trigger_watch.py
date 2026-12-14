#!/usr/bin/env python3
"""자산관리사 걸어 둔 트리거 감시 (JUDGE.md 9절, 석스님 12/10 13:41 — 서버 코드, 토큰 0).

"어느 레인지에 오면 그렇게 하세요 라고 사전에 트리거와 행동 요령을 알려주고 … 발동해서 실제 행동을 해야 할 때가 오면
여기, 텔레그램, 앱 모두 알림을 줘. 도저히 모를 수가 없게"

  python3 core/wealth/trigger_watch.py run --ledger <seoks-ledger> --data /srv/seoks/state/radar-data [--hub <허브>] [--dry]
    미국 장중 15분마다·장외 하루 2번(jobs.json wealth-trigger-watch).

장부 wealth/triggers.json (판단 쪽이 씀):
  {"triggers": [{"id", "target": "티커|vix|a50|fg|top_score", "cond": {…}, "action": "어느 계좌에서 무엇을 몇 %→몇 %",
                 "until": "YYYY-MM-DD", "basis": "근거", "release": {…}?, "level": "strong|mid", "state": "대기|발동|해제|만료"}]}
  cond / release 모양(type):
    price_above {value} · price_below {value} · price_range {lo, hi} — 가격(장중이면 공동 시세 풀 장중 값, 아니면 마지막 종가)
    ma_gap {ma: 50|200, op: ">="|"<=", value: %} — 이동평균 이격
    from_high {value: %} — 52주 고점 대비 value% 이상 내려옴
    indicator {op, value} — target이 vix·a50(S&P500 50일선 위 %)·fg(공포탐욕)·top_score(Picker 꼭지 점수)·margin_dd일 때
    indicator {series, op, value} — series 칸이 있으면 target 대신 그 지표(여러 지표를 한 트리거에 묶을 때)
    all {conds: [조건…]} — 모두 닿아야 울림(12/14 A인계 ② — 예: 공포탐욕 < 20 AND FINRA 신용잔고 고점 대비 −10% 이하).
        하나라도 자료가 없으면 판정 안 함(None). margin_dd = FINRA 신용잔고(core/series/us_margin.json 월간) 최근 24개월 고점 대비 %,
        월간이라 마지막 달이 70일 안이면 신선으로 본다.
    eps_cut {value: %} — EPS 추정 30일 하향(실적 숫자 — 레이더 카드 칸은 다음 판)
발동 → state '발동'·fired_at, 장부 wealth/alerts.jsonl에 강 알림(웹 푸시 본문에 행동까지), 텔레그램(push.py — 강은 한 번 더),
       공개 hq inbox `*-wealth-행동알림.md`(id만 — 수신기가 PushNotification). '봤음'(POST /api/wealth/ack)을 누를 때까지 하루 한 번 다시(최대 3일).
대기 중 release에 닿으면 '해제', until이 지나면 '만료'.
12/11 화면 개편: 대기 항목마다 measure(지금 값·가격 문턱·거리 %·평소 흔들림 대비) — 이동평균·고점 조건도 가격으로 바꿈.
'가까워짐'(가격 문턱 3% 안) → 장부 알림 kind 'near'(중) — 같은 트리거(구간)는 하루 한 번(12/13 대행 H7, 석스님 12/11 텔레그램 지시).
  앱 푸시 제목·본문엔 종목 없이, 장부 알림 'tg' 칸에 행동 요령 내용(대상·지금 값·문턱·거리·할 일)을 적어 wealth-push가 석스님 텔레그램 개인 채팅으로만 보낸다.
장부 항목 칸: side(buy|sell)·account·from_pct·to_pct — 판단 쪽이 씀(없으면 화면이 행동 글로 어림).
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import turn_alert as T  # noqa: E402
import ma_levels as MA  # noqa: E402

PORT_NOTE = '포트가 바뀌어 새 판단 전 — 이 계좌에 아직 그 종목·현금이 있는지 먼저 확인'


STALE_DAYS = 4   # 일봉 마지막 날짜가 오늘보다 이만큼(달력 일) 넘게 앞이면 묵은 시세 — 주말+하루 휴장까지는 정상


def px_stale(target, q, today):
    """가격 조건 대상의 시세가 묵었으면 그 날짜(문자열), 아니면 None. 장중 시세(live)가 있으면 늘 신선.
    12/14 금융고리 2차: 시세 풀 일봉이 멈춰도 마지막 종가로 발동·가까워짐을 판정하던 빈 곳 — 묵으면 판정하지 않고 하루 한 번 hq 경보."""
    if target in IND or target in (q.get('live') or ()) or 'px_date' not in q:   # 날짜 칸 없는 q(시험·옛 호출)는 판정 안 함
        return None
    d = (q.get('px_date') or {}).get(target)
    if not d:
        return None if target not in (q.get('px') or {}) else 'unknown'
    try:
        return d if (today - dt.date.fromisoformat(d)).days > STALE_DAYS else None
    except ValueError:
        return 'unknown'


def stale_accounts(L):
    """마지막 판단이 지금 보유와 다른 계좌 id 집합(port_sync.stale_judgments — 2차 금융고리 ②, 12/14).
    트리거를 끄지 않는다(빵구 없게) — 알림·화면에 '새 판단 전' 표시만 붙인다. 판단이 새로 오면 triggers.py가 트리거를 바꾼다.
    target은 재는 종목이라 파는 종목과 다를 수 있어(예: 실적·지표로 다른 종목을 줄임) 'target 보유 여부'로 보류하지 않는다."""
    try:
        import port_sync as PS
        return set(PS.stale_judgments(L))
    except Exception as e:   # 판정 못 하면 표시 없이 예전처럼(경보는 port_sync audit·wealth-fresh가 맡음)
        print(f'포트 판정 못 함: {type(e).__name__}', file=sys.stderr)
        return set()

IND = ('vix', 'a50', 'fg', 'top_score', 'margin_dd')
MARGIN_FRESH_DAYS = 70   # 월간 발표(한 달 늦게) — 마지막 달 1일이 70일 안이면 신선
REPEAT_DAYS = 3


def load_triggers(L):
    j = B.load(os.path.join(L, 'wealth', 'triggers.json'), {}) or {}
    return j, (j.get('triggers') if isinstance(j, dict) else j) or []


def _key(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True)


def merge_triggers(loaded, ours, fresh):
    """동시 쓰기 병합(12/14 A인계 ④-6) — 감시가 읽은 뒤 판단 쪽(세션·triggers.py·git pull)이 파일을 바꿨으면 id 기준으로 합친다.
    loaded = 감시가 읽을 때의 항목 사본, ours = 감시가 고친 항목, fresh = 쓰기 직전 파일의 항목.
    · fresh에서 그 항목이 읽은 때와 같으면 → 감시 몫(ours)
    · 다른 쪽이 그 항목을 바꿨으면 → 다른 쪽 것(다음 회차에 감시가 다시 잼)
    · 다른 쪽이 새로 넣은 항목 → 그대로 · 다른 쪽이 뺀 항목(읽을 땐 있었는데 지금 없음) → 뺌
    · id 없는 항목은 fresh 것을 그대로. 순서는 fresh 기준."""
    if fresh is None:
        return ours
    lid = {x.get('id'): _key(x) for x in loaded if isinstance(x, dict) and x.get('id')}
    oid = {x.get('id'): x for x in ours if isinstance(x, dict) and x.get('id')}
    out = []
    for x in fresh:
        i = x.get('id') if isinstance(x, dict) else None
        if i and i in oid and lid.get(i) == _key(x):
            out.append(oid[i])
        else:
            out.append(x)
    return out


def cmp(op, a, b):
    return a >= b if op in ('>=', '>', 'ge', '이상') else a <= b


def check(cond, target, q):
    """→ (닿음 True/False/None(자료 없음), 지금 값 설명).
    조건이 글(문자열)이면 코드가 잴 수 없다 → None(사람이 읽는 메모). 12/14 금융고리 2차: 판단이 release를 글로 적어
    cond.get에서 죽던 길(감시 회차 전체가 멈춰 다른 트리거 알림까지 끊김)을 막음."""
    if not cond or not isinstance(cond, dict):
        return None, ''
    ty = cond.get('type')
    if ty == 'all':   # 여러 조건 AND(12/14 A인계 ②)
        subs = [c for c in (cond.get('conds') or []) if isinstance(c, dict)]
        if not subs:
            return None, '조건 모양 틀림'
        res = [check(c, c.get('series') or target, q) for c in subs]
        notes = ' · '.join(n for _, n in res if n)
        if any(h is None for h, _ in res):
            return None, notes
        return all(h for h, _ in res), notes
    if ty == 'indicator' and cond.get('series'):
        target = cond['series']
    try:
        if target in IND:
            v = q['ind'].get(target)
            if v is None:
                return None, ''
            return cmp(cond.get('op', '>='), float(v), float(cond['value'])), f'{target} {v:g}'
        px, cl = q['px'].get(target), T.closes(q['bars'].get(target) or [])
        if ty in ('price_above', 'price_below', 'price_range'):
            if px is None:
                return None, ''
            if ty == 'price_above':
                return px >= float(cond['value']), f'{px:g}'
            if ty == 'price_below':
                return px <= float(cond['value']), f'{px:g}'
            return float(cond['lo']) <= px <= float(cond['hi']), f'{px:g}'
        if ty == 'ma_gap':
            n = int(cond.get('ma', 200))
            m = T.sma(cl, n)
            if not m:
                return None, ''
            g = ((px or cl[-1]) / m - 1) * 100
            return cmp(cond.get('op', '>='), g, float(cond['value'])), f'{n}일선 {g:+.1f}%'
        if ty == 'from_high':
            if len(cl) < 20:
                return None, ''
            dd = ((px or cl[-1]) / max(cl[-252:]) - 1) * 100
            return dd <= -abs(float(cond['value'])), f'고점 대비 {dd:.1f}%'
        if ty == 'eps_cut':
            v = q['eps'].get(target)
            if v is None:
                return None, ''
            return v <= -abs(float(cond['value'])), f'EPS 추정 30일 {v:+.1f}%'
    except (KeyError, TypeError, ValueError):
        return None, '조건 모양 틀림'
    return None, ''


def distance(cond, target, q):
    """대기 목록 '지금 거리 %'(가격 조건만) — 옛 칸(화면 호환). 새 칸은 measure()."""
    m = measure(cond, target, q)
    return m.get('dist_pct') if m.get('kind') == 'price' else (m.get('dist_pct') if m else None)


def daily_vol(cl, n=60):
    """평소 흔들림 = 최근 n거래일 하루 등락률 표준편차(%)."""
    if len(cl) < 21:
        return None
    r = [(cl[i] / cl[i - 1] - 1) * 100 for i in range(max(1, len(cl) - n), len(cl)) if cl[i - 1]]
    if len(r) < 20:
        return None
    m = sum(r) / len(r)
    return (sum((x - m) ** 2 for x in r) / (len(r) - 1)) ** 0.5


def measure(cond, target, q):
    """12/11 화면 개편 — 모든 조건에 지금 값·가격으로 바꾼 문턱·거리 %·평소 흔들림 대비 거리.
    → {now, level(가격 문턱), dist_pct(문턱/지금 −1, %), vol(하루 σ %), vol_x(|거리|÷σ), kind: price|indicator|eps|manual}
    가격으로 못 바꾸는 조건(지표·EPS)은 지표 값끼리 거리(dist_pct = 문턱−지금, 단위 그대로)."""
    if not cond:
        return {}
    if not isinstance(cond, dict):
        return {'kind': 'manual', 'note': str(cond)[:200]}   # 글 조건 — 사람이 확인(화면 '직접 확인')
    ty = cond.get('type')
    if ty == 'all':   # 여러 지표 AND — 지표마다 지금 값·거리(화면은 parts를 줄줄이)
        parts = [dict(measure(c, c.get('series') or target, q), series=c.get('series') or target) for c in (cond.get('conds') or []) if isinstance(c, dict)]
        return {'kind': 'all', 'parts': parts}
    if ty == 'indicator' and cond.get('series'):
        target = cond['series']
    out = {'kind': 'manual' if ty == 'manual' else 'price'}
    try:
        if target in IND or ty == 'indicator':
            v = q['ind'].get(target)
            if v is None or cond.get('value') is None:
                return {'kind': 'indicator'}
            return {'kind': 'indicator', 'now': round(float(v), 2), 'dist_abs': round(float(cond['value']) - float(v), 2)}
        if ty == 'eps_cut':
            v = q['eps'].get(target)
            if v is None:
                return {'kind': 'eps'}
            return {'kind': 'eps', 'now': round(v, 2), 'dist_abs': round(-abs(float(cond['value'])) - v, 2)}
        if ty == 'manual':
            return out
        cl = T.closes(q['bars'].get(target) or [])
        px = q['px'].get(target) or (cl[-1] if cl else None)
        if not px:
            return out
        out['now'] = round(px, 4)
        lv = None
        if ty in ('price_above', 'price_below'):
            lv = float(cond['value'])
        elif ty == 'price_range':
            lo, hi = float(cond['lo']), float(cond['hi'])
            lv = hi if px > hi else lo if px < lo else px
            out['lo'], out['hi'] = lo, hi
        elif ty == 'ma_gap':
            m = T.sma(cl, int(cond.get('ma', 200)))
            if m:
                lv = m * (1 + float(cond['value']) / 100)
                out['ma'] = round(m, 4)
        elif ty == 'from_high':
            if len(cl) >= 20:
                hi = max(cl[-252:])
                lv = hi * (1 - abs(float(cond['value'])) / 100)
                out['high'] = round(hi, 4)
        if lv is None:
            return out
        out['level'] = round(lv, 4)
        out['dist_pct'] = round((lv / px - 1) * 100, 1)
        vol = daily_vol(cl)
        if vol:
            out['vol'] = round(vol, 2)
            out['vol_x'] = round(abs(out['dist_pct']) / vol, 2)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return {'kind': out['kind'], 'err': '조건 모양 틀림'}
    return out


NEAR_PCT, NEAR_VOL, FAR_PCT = 3.0, 1.0, 6.0


def is_near(m):
    """'가까워짐' — 가격 문턱 3% 안(가격 조건만). 12/13 대행 H7: 석스님 지시 '3% 안이면'에 맞춰 평소 흔들림(σ) 기준은 뺌."""
    d = m.get('dist_pct')
    if d is None or m.get('kind') != 'price':
        return False
    return abs(d) <= NEAR_PCT


def ma_line(x, rec):
    """트리거 글(이름표·조건)에 'N일선'이 있으면 그 선의 가격·현재가와의 차이를 끼운 한 줄(12/14 석스님). 없으면 ''."""
    c = x.get('cond') or {}
    s = x.get('label') or (c.get('text') if isinstance(c, dict) else '') or ''
    if isinstance(c, dict) and c.get('type') == 'ma_gap' and '일선' not in s:
        s = f"{c.get('ma')}일선 이격 {c.get('op', '')} {c.get('value')}%"
    if '일선' not in s or not rec:
        return ''
    return f"\n  선: {MA.annotate(s, rec)} · 종가 기준 {rec.get('asof')}"


def ma_rec(MAL, x):
    """가격표에서 그 트리거 대상 찾기 — ma_levels.targets와 같은 정규화(접두사·공백 뺌). 없으면 '시세 없음' 기록."""
    k = str(x.get('target') or '').split(':')[-1].strip()
    return MAL.get(k) or ({'missing': True, 'warn': ['missing'], 'ma': {}} if MAL and k else None)


def near_tg(x, m, rec=None):
    """텔레그램 개인 채팅용 행동 요령 한 덩이 — 장부(비공개) alerts.jsonl에만 적힘, 허브·커밋엔 안 감."""
    lv = m.get('level')
    rng = f"{m['lo']:g}~{m['hi']:g}" if m.get('lo') is not None and m.get('hi') is not None else (f'{lv:g}' if lv is not None else '?')
    now = m.get('now')
    return (f"{x.get('target')} 지금 {now if now is None else format(now, 'g')} · 걸어 둔 구간 {rng}까지 {abs(m.get('dist_pct') or 0):.1f}%"
            + ma_line(x, rec) + "\n"
            f"  할 일: {x.get('action') or '(행동 칸 비어 있음 — 앱에서 확인)'}"
            + (f"\n  근거: {str(x.get('basis'))[:160]}" if x.get('basis') else '')
            + (f"\n  기한: {x.get('until')}" if x.get('until') else ''))


def side_of(x):
    """사기·팔기 — 장부 side가 우선, 없으면 행동 글로 어림."""
    s = x.get('side')
    if s in ('buy', 'sell'):
        return s
    a = str(x.get('action') or '')
    if any(k in a for k in ('→', '줄', '팔', '뺀', '정리', '절반')) and not any(k in a for k in ('담', '산다', '사기', '더 사')):
        return 'sell'
    return 'buy' if a else None


def quotes(hub, L, syms, t):
    q = {'px': {}, 'bars': {}, 'ind': {}, 'eps': {}}
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    try:
        import prices as P
        r = P.get_daily(syms, since=(t.date() - dt.timedelta(days=400)).isoformat(), app='wealth', allow_fetch=False)
        q['bars'] = {k: list(v) for k, v in r.items()}
        q['px_date'], q['live'] = {}, set()
        for k, v in q['bars'].items():
            c = T.closes(v)
            if c:
                q['px'][k] = c[-1]
                q['px_date'][k] = str((T.valid(v)[-1] or {}).get('date') or '')[:10]
        try:
            lv = P.get_quote(syms, max_age_min=20, app='wealth', allow_fetch=False)
            for k, v in (lv.items() if hasattr(lv, 'items') else []):
                p = v.get('price') if isinstance(v, dict) and not v.get('stale') else None
                if p:
                    q['px'][k] = float(p)
                    q['live'].add(k)
        except Exception:  # noqa: BLE001
            pass
    except Exception as e:  # noqa: BLE001
        print(f'시세 풀 못 읽음: {type(e).__name__}')
    def _fresh(k):   # 지표 날짜 키가 STALE_DAYS 안인가(12/14 금융고리 2차 — 지표 시리즈가 멈춰도 옛 값으로 판정하던 빈 곳)
        try:
            return (t.date() - dt.date.fromisoformat(str(k)[:10])).days <= STALE_DAYS
        except ValueError:
            return False
    br = B.load(os.path.join(hub, 'core', 'series', 'us_breadth.json'), {}) or {}
    if br.get('data') and _fresh(max(br['data'])):
        q['ind']['a50'] = ((br['data'][max(br['data'])] or {}).get('spx') or {}).get('a50')
    q['ind']['top_score'] = ((B.load(os.path.join(hub, 'chart', 'data', 'market_turn.json'), {}) or {}).get('turn') or {}).get('top_score')
    se = (B.load(os.path.join(hub, 'core', 'series', 'us_sentiment.json'), {}) or {}).get('data') or {}
    for k in sorted(se, reverse=True):
        if se[k].get('fg') is not None:
            if _fresh(k):
                q['ind']['fg'] = se[k]['fg']
            break
    mg = (B.load(os.path.join(hub, 'core', 'series', 'us_margin.json'), {}) or {}).get('data') or {}
    mk = sorted(k for k in mg if isinstance(mg.get(k), dict) and mg[k].get('debit_mn'))
    if mk:
        try:
            fresh_m = (t.date() - dt.date.fromisoformat(mk[-1][:10])).days <= MARGIN_FRESH_DAYS
        except ValueError:
            fresh_m = False
        peak = max(float(mg[k]['debit_mn']) for k in mk[-24:])
        if fresh_m and peak:
            q['ind']['margin_dd'] = round((float(mg[mk[-1]]['debit_mn']) / peak - 1) * 100, 2)
    vb = q['bars'].get('^VIX')
    if vb:
        q['ind']['vix'] = T.closes(vb)[-1]
    est = (B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}).get('data') or {}
    for s in syms:
        e = ((est.get(s) or {}).get('eps_trend') or {}).get('0y') or {}
        if e.get('current') is not None and e.get('30daysAgo'):
            q['eps'][s] = (e['current'] - e['30daysAgo']) / abs(e['30daysAgo']) * 100
    return q


def run(L, hub, data, dry=False, t=None, q=None):
    t = t or B.now()
    today = t.date().isoformat()
    j, trs = load_triggers(L)
    loaded = json.loads(json.dumps(trs, ensure_ascii=False))   # 읽은 때 사본 — 쓰기 직전 병합용(④-6)
    if not trs:
        print('걸어 둔 트리거: 없음')
        return {'fired': [], 'repeat': []}
    syms = sorted({x.get('target') for x in trs if x.get('target') and x.get('target') not in IND} | {'^VIX'})
    q = q if q is not None else quotes(hub, L, syms, t)
    ack = B.acks(data)
    fired, repeat, loud, near, stale = [], [], [], [], []
    MAL = MA.load(L)   # 서버 wealth-ma-levels가 매 거래일 종가 뒤 씀 — 없으면 선 줄만 빠짐
    STALE = stale_accounts(L)
    try:   # 글 release → release_note(장부도 이 회차에 고쳐 씀 — judge_lint와 같은 규칙)
        import judge_lint as JL
        nfix = sum(len(JL.fix_trigger(x)) for x in trs if isinstance(x, dict))
        if nfix:
            print(f'트리거 모양 고침 {nfix}(글 release → release_note)')
        nbad = JL.bad_conds(trs)
        for x in trs:
            if isinstance(x, dict):
                x.pop('unmeasurable', None)
        for x in trs:
            if isinstance(x, dict) and str(x.get('id') or '?') in {b.split('(')[0] for b in nbad}:
                x['unmeasurable'] = '코드가 잴 수 없는 조건 — 사람이 확인하거나 판단 쪽이 모양을 고침(JUDGE.md 9절)'
        if nbad and not dry:   # 영영 안 울리는 트리거를 조용히 두지 않음(아스트라 2차 2) — 공개 편지엔 수만(id에 종목이 섞일 수 있음)
            B.task_file(hub, 'hq', f'wealth-트리거잴수없음-{t:%m%d}', f"""# 자산관리사 트리거 — 코드가 잴 수 없는 조건 {len(nbad)}개 ({t:%Y-%m-%d})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보
- 대기 중 트리거 {len(nbad)}개의 cond/release가 trigger_watch.py 모양이 아니라 자동으로 울리지 않는다(장부 triggers.json `unmeasurable` 칸).
- 할 일: 판단 쪽(B)이 `python3 core/wealth/judge_lint.py triggers <장부>/wealth/triggers.json`로 보고 모양을 고치거나 `{{type: manual}}`로 바꾼다.

## 막힌 것
없음
""", t)
    except Exception as e:
        print(f'트리거 모양 고침 못 함: {type(e).__name__}', file=sys.stderr)
    for x in trs:
        if not isinstance(x, dict):   # 페이블 2차 7: 글 항목 하나로 회차 전체가 죽지 않게(장부엔 그대로 남김)
            continue
        st = x.get('state') or '대기'
        tid = str(x.get('id') or '')
        if not tid:
            continue
        if st == '대기':
            if str(x.get('account') or '') in STALE:
                x['port_stale'] = PORT_NOTE
            else:
                x.pop('port_stale', None)
            if x.get('until') and str(x['until']) < today:
                x.update(state='만료', closed_at=B.stamp(t))
                continue
            rel, _ = check(x.get('release'), x.get('target'), q)
            if rel:
                x.update(state='해제', closed_at=B.stamp(t))
                continue
            sd_ = px_stale(x.get('target'), q, t.date())
            if sd_:
                x['stale_px'] = sd_
                x['checked'] = B.stamp(t)
                stale.append(tid)
                continue   # 묵은 시세로 발동·가까워짐을 판정하지 않는다(경보는 아래 한 번)
            x.pop('stale_px', None)
            hit, now_s = check(x.get('cond'), x.get('target'), q)
            m = measure(x.get('cond'), x.get('target'), q)
            x['measure'] = m
            x['distance'] = m.get('dist_pct') if m.get('kind') == 'price' else None
            x['checked'] = B.stamp(t)
            if not hit:
                if is_near(m):
                    if x.get('near_day') != today:   # 같은 구간은 하루 한 번(12/13 대행 H7)
                        first = not x.get('near_day')
                        x['near_at'], x['near_day'] = B.stamp(t), today
                        rid = B.alert_id('trigger', tid, f'near:{today}')
                        sd = side_of(x)
                        rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'near', 'target': f'trig:{tid}',
                               'trigger': tid, 'level': 'mid', 'loud': False,
                               'title': f'행동 요령 확인 — {"사는" if sd == "buy" else "줄이는" if sd == "sell" else "걸어 둔"} 구간에 가까워짐',
                               'push': f'걸어 둔 조건까지 {abs(m.get("dist_pct") or 0):.1f}% — 앱 \'행동 요령\'에서 할 일을 미리 보세요',
                               'url': f'/wealth/#act={tid}', 'tg': near_tg(x, m, ma_rec(MAL, x))}
                        if x.get('port_stale'):
                            rec['push'] = PORT_NOTE + ' · ' + rec['push']
                            rec['tg'] = PORT_NOTE + '\n' + (rec['tg'] or '')
                        if not dry and B.queue_alert(L, rec) and first:
                            near.append(rid)   # hq 편지(B 깨움)는 그 트리거 첫 가까워짐 때만 — 다음 날부터는 텔레그램·앱만
                elif x.get('near_at') and (m.get('dist_pct') is None or abs(m['dist_pct']) >= FAR_PCT):
                    x.pop('near_at', None)   # 화면의 '가까워짐' 표시만 끔 — 알림은 near_day(하루 한 번)가 정함
                continue
            x.update(state='발동', fired_at=B.stamp(t), fired_value=now_s)
            rid = B.alert_id('trigger', tid, 'fire')
            lv = x.get('level') or 'strong'
            rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'trig:{tid}',
                   'trigger': tid, 'level': lv, 'loud': lv == 'strong', 'title': f'걸어 둔 트리거 발동 — {x.get("target")}',
                   'push': T.text(f'{x.get("target")} {now_s} — 미리 걸어 둔 조건에 닿음', x.get('basis') or '',
                                  '', x.get('action') or '', x.get('if_not') or '정해 둔 행동을 미루면 그 구간의 기회·방어를 놓친다'),
                   'url': f'/wealth/#trigger={tid}'}
            _ml = ma_line(x, ma_rec(MAL, x))
            if _ml:
                rec['tg'] = f"{x.get('target')} 발동 {now_s}{_ml}\n  할 일: {x.get('action') or '(행동 칸 비어 있음 — 앱에서 확인)'}"
            if x.get('port_stale'):
                rec['push'] = PORT_NOTE + ' · ' + rec['push']
                if rec.get('tg'):
                    rec['tg'] = PORT_NOTE + '\n' + rec['tg']
            if not dry and B.queue_alert(L, rec):
                fired.append(rid)
                if rec['loud']:
                    loud.append(rid)
        elif st == '발동':
            if str(x.get('account') or '') in STALE:   # 아스트라 2차 1: 발동 뒤 포트가 바뀌어도 다시 알림에 '먼저 확인'
                x['port_stale'] = PORT_NOTE
            else:
                x.pop('port_stale', None)
            if tid in ack or str(B.alert_id('trigger', tid, 'fire')) in ack:
                if not x.get('acked'):
                    x['acked'] = B.stamp(t)
                continue
            try:
                f0 = dt.date.fromisoformat(str(x.get('fired_at'))[:10])
            except ValueError:   # 손으로 '발동'만 적은 항목(페이블 2차 7) — 오늘 발동으로 채움
                x['fired_at'] = B.stamp(t)
                f0 = t.date()
            n = (t.date() - f0).days
            if 1 <= n <= REPEAT_DAYS and x.get('repeated', {}).get(today) is None and t.hour >= 9:
                rid = B.alert_id('trigger', tid, f'again:{today}')
                rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'trig:{tid}',
                       'trigger': tid, 'level': x.get('level') or 'strong', 'loud': False,
                       'title': f'다시 알림({n}/{REPEAT_DAYS}) — 걸어 둔 트리거 {x.get("target")}',
                       'push': f'{x.get("fired_at", "")[:10]}에 발동한 트리거를 아직 확인 안 하셨어요 · 할 일: {x.get("action") or ""} · 앱에서 \'봤음\'을 누르면 멈춤',
                       'url': f'/wealth/#trigger={tid}'}
                if x.get('port_stale'):
                    rec['push'] = PORT_NOTE + ' · ' + rec['push']
                if not dry and B.queue_alert(L, rec):
                    repeat.append(rid)
                x.setdefault('repeated', {})[today] = rid
    if (loud or near) and not dry:
        B.hq_action_letter(hub, loud + near, 'trigger_watch', t)
    if stale and not dry:
        B.task_file(hub, 'hq', f'wealth-트리거시세묵음-{t:%m%d}', f"""# 자산관리사 트리거 감시 — 시세 묵음 ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버 wealth-trigger-watch(자동, core/wealth/trigger_watch.py) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보
- 걸어 둔 트리거 {len(stale)}개의 대상 시세(공동 시세 풀 일봉)가 {STALE_DAYS}일 넘게 묵어 발동·가까워짐 판정을 멈춤(종목은 장부 triggers.json stale_px 칸).
- 할 일: prices-daily·prices-kr 마지막 실행·실패를 보고 다시 돌린다. 시세가 들어오면 다음 회차에 저절로 다시 판정.

## 막힌 것
없음
""", t)
    if not dry:
        j2, fresh = load_triggers(L)   # 그 사이 판단 쪽이 바꿨으면 id 기준으로 합침(덮어써 잃지 않게)
        if _key(fresh) != _key(loaded):
            trs = merge_triggers(loaded, trs, fresh)
            j = j2 if isinstance(j2, dict) else j
            print('걸어 둔 트리거: 감시 중 파일이 바뀜 — id 기준 병합')
        if isinstance(j, dict):
            j['triggers'] = trs
            j['watched'] = B.stamp(t)
        else:
            j = {'triggers': trs, 'watched': B.stamp(t)}
        B.write(os.path.join(L, 'wealth', 'triggers.json'), j, mode=0o644)
    print(f'걸어 둔 트리거: {len(trs)}개 · 발동 {len(fired)} · 가까워짐 {len(near)} · 다시 알림 {len(repeat)} · 시세 묵음 {len(stale)}(이름 안 찍음)')
    return {'fired': fired, 'repeat': repeat, 'near': near, 'stale': stale}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--data', default='/srv/seoks/state/radar-data')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    run(os.path.abspath(a.ledger), os.path.abspath(a.hub), a.data, a.dry)


if __name__ == '__main__':
    main()
