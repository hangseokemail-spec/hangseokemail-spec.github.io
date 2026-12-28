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

12/15 석스님 06:27 "추천 수익률, 시세, 행동요령 모두 시세 빠르게 … 데이터풀에 데이터 들어오면 자동연동 … 미리 걸어둔 기준에 따라
행동요령 말이 달라지게 … 텔레그램 알림은 미리 주지 말고 기준선에 오면 연락":
  · 장중(미국·국내) 1분마다 돎 — 새 시세(풀 quote.json·토스 웹소켓·국내는 야후 spark 직접)가 없으면 `fresh` 검사가 건너뜀.
  · 국내 6자리 종목(069500 등)은 풀 기호(069500.KS — Stock 시세 목록 y)로 바꿔 잼(전에는 시세를 못 찾아 영영 안 울렸음).
  · 단계(stage) far(멀리)·near(3% 안)·hit(닿음·발동)·past(닿은 뒤 past_pct% 넘게 더 감)와 그 단계의 말(say_now).
    판단 쪽이 트리거에 say {far, near, hit, past}(자리표 {d} {lv} {now} {action})·past_pct를 적으면 그 말, 없으면 코드 기본 말.
    화면(wealth/panels.js stageOf·sayOf)도 같은 규칙을 장중 1분 시세로 다시 잰다.
  · '가까워짐'은 화면 표시만 — 앱 푸시·텔레그램·hq 편지 없음. 알림은 선에 닿아 발동할 때만(텔레그램에 할 일까지).
  · 바뀐 게 시세 칸(measure·checked 등)뿐이면 15분에 한 번만 장부를 씀(1분마다 커밋하지 않게).
  · 풀·토스 구독 목록 wealth/live_syms.json(비공개 — 트리거 대상·보유·추천 포트 종목, 풀 기호)을 바뀔 때만 씀.
"""
import argparse, copy, datetime as dt, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import turn_alert as T  # noqa: E402
import ma_levels as MA  # noqa: E402
import cond_check as CC  # noqa: E402  12/22 약속한 조건을 전부 코드로 확인
import alert_gate as AG  # noqa: E402  12/22 조건을 다 확인한 것만 '발동'
import trigger_axis as AX  # noqa: E402  12/18 한 축 한 방향(협의체 K1~K11)

PORT_NOTE = '포트가 바뀌었고 새 판단은 아직 — 이 계좌에 아직 그 종목·현금이 있는지 먼저 확인'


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
        d0 = dt.date.fromisoformat(d)
        if (today - d0).days <= STALE_DAYS:
            return None
        need = q.get('last_session') or {}   # 연휴로 달력이 벌어진 것은 묵은 게 아님 — 끝난 마지막 거래일의 앞 거래일까지는 정상
        lim = need.get('kr' if KR_CODE.match(CC.norm(target)) else 'us')
        return None if lim and d0 >= lim else d
    except ValueError:
        return 'unknown'


def stale_accounts(L):
    """마지막 판단이 지금 보유와 다른 계좌 id 집합(port_sync.stale_judgments — 2차 금융고리 ②, 12/14).
    트리거를 끄지 않는다(빵구 없게) — 알림·화면에 '새 판단 전' 표시만 붙인다. 판단이 새로 오면 triggers.py가 트리거를 바꾼다.
    target은 재는 종목이라 파는 종목과 다를 수 있어(예: 실적·지표로 다른 종목을 줄임) 'target 보유 여부'로 보류하지 않는다."""
    try:
        with open(os.path.join(L, 'wealth', 'db', 'holdings.json'), encoding='utf-8') as f:
            if not json.load(f):   # 없거나 깨지면 예외 → 모름('바뀐 계좌 없음'이 아님)
                return None
        import port_sync as PS
        return set(PS.stale_judgments(L))
    except Exception as e:   # 판정 못 하면 None = 모름 → 매수·매도로 나가지 않음(12/22)
        print(f'포트 판정 못 함: {type(e).__name__}', file=sys.stderr)
        return None

KR_CODE = re.compile(r'^\d[0-9A-Z]{5}$')   # 국내 종목 코드(069500·0123A0) — 풀 기호는 .KS/.KQ
_YMAP = None


def pool_sym(target, hub=None):
    """트리거 대상 → 공동 시세 풀 기호. 국내 6자리는 Stock 시세 목록(stock/data/universe.json)의 y(069500.KS), 없으면 .KS."""
    global _YMAP
    t = str(target or '').strip().upper()
    if CC.norm(t) != t and KR_CODE.match(CC.norm(t)):   # KRX:390390·390390.KS → 390390
        t = CC.norm(t)
    if not KR_CODE.match(t):
        return t
    if _YMAP is None:
        _YMAP = {}
        try:
            u = B.load(os.path.join(hub or B.HUB, 'stock', 'data', 'universe.json'), {}) or {}
            _YMAP = {str(x.get('k')).upper(): x.get('y') for x in u.get('items') or [] if x.get('k') and x.get('y')}
        except Exception:  # noqa: BLE001
            _YMAP = {}
    return _YMAP.get(t) or t + '.KS'


def kr_open(t):
    """국내 정규장(09:00~15:30 KST, 주말·휴장일 빼고) — 동시호가 뒤 5분까지."""
    if t.weekday() >= 5:
        return False
    try:
        sys.path.insert(0, os.path.join(B.HUB, 'core', 'data'))
        import prices as P
        if t.date().isoformat() in (P.calendar().get('kr') or {}).get('closed', []):
            return False
    except Exception:  # noqa: BLE001
        pass
    m = t.hour * 60 + t.minute
    return 9 * 60 <= m <= 15 * 60 + 35


def us_open(t):
    try:
        sys.path.insert(0, os.path.join(B.HUB, 'core', 'data'))
        import prices as P
        return bool(P.us_market_open(t))
    except Exception:  # noqa: BLE001
        return False


# ───────────── 단계와 그 단계의 말(12/15 석스님 "미리 걸어둔 기준에 따라 행동요령 말이 달라지게") ─────────────
STAGE_KO = {'far': '기다림', 'near': '준비', 'hit': '지금', 'past': '지나침', 'back': '되돌아옴', 'watch': '직접 확인'}
PAST_PCT = 5.0
SAY_DEFAULT = {
    'far': '{lv}까지 {d}% {way} — 지금은 아무것도 안 함. 닿으면: {action}',
    'near': '선까지 {d}%({lv}) — 주문을 미리 준비{plan}. 닿으면 바로: {action}',
    'hit': '선에 닿음({now}) — 지금 할 일: {action}',
    'past': '선({lv})은 이미 지났고 지금 {now} — 안 했으면 지금: {action}. 했으면 더 하지 않음(더 하려면 새 판단)',  # 12/18 쉬운 말(선과 지금 값을 나란히)
    'back': '발동 뒤 선 밖으로 {d}% 되돌아옴({now}) — 했으면 그대로, 안 했으면 다시 닿을 때: {action}',
    'watch': '코드로 확인할 수 없는 조건 — 숫자가 나오면 판단 쪽에서 기록함. 그때 할 일: {action}',
}


def plan_of(x):
    """'준비' 단계 말에 끼우는 주문 크기 — 계좌·몇 %→몇 %(판단 쪽 칸). 없으면 ''."""
    a, f, t_ = x.get('account'), x.get('from_pct'), x.get('to_pct')
    if f is None or t_ is None:
        return ''
    try:
        f, t_ = float(f), float(t_)
    except (TypeError, ValueError):
        return ''
    g = lambda v: f'{v:g}'  # noqa: E731
    return f"({(str(a) + ' ') if a else ''}{g(f)}%→{g(t_)}%)"


def reached(cond, m):
    """가격 문턱으로 바꾼 조건에 지금 값이 닿았나(measure 기준 — 화면 reached()와 같은 규칙). 모르면 None."""
    if not isinstance(cond, dict) or m.get('kind') != 'price' or m.get('now') is None:
        return None
    p, ty = float(m['now']), cond.get('type')
    if ty == 'price_range' and m.get('lo') is not None and m.get('hi') is not None:
        return float(m['lo']) <= p <= float(m['hi'])
    lv = m.get('level')
    if lv is None:
        return None
    if ty == 'price_above' or (ty == 'ma_gap' and cond.get('op', '>=') in ('>=', '>', 'ge', '이상')):
        return p >= float(lv)
    return p <= float(lv)


def _fmt(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return '?'
    return f'{v:,.0f}' if abs(v) >= 1000 else f'{v:,.2f}'


def stage_of(x, m):
    """→ (단계, %). far·near = 선까지 남은 %, hit = 닿음(넘어선 %), past = 닿은 뒤 past_pct% 넘게 더 감,
    back = 발동했는데 지금은 선 밖으로 되돌아옴(벗어난 %), watch = 가격으로 못 잼."""
    if not isinstance(m, dict) or m.get('kind') != 'price' or m.get('now') is None or m.get('dist_pct') is None:
        return 'watch', None
    d = float(m['dist_pct'])
    r = reached(x.get('cond'), m)
    fired = '발동' in str(x.get('state') or '')
    if r:
        lv = m.get('level')
        over = 0.0 if (x.get('cond') or {}).get('type') == 'price_range' or not lv else abs(CC._pct(float(m['now']), float(lv)))
        try:
            pp = float(x.get('past_pct') or PAST_PCT)
        except (TypeError, ValueError):
            pp = PAST_PCT
        if not fired:   # 선만 닿았고 약속한 조건이 남음 — '지금'은 발동한 것만
            return 'near', round(over, 1)
        return ('past' if over >= pp else 'hit'), round(over, 1)
    if fired:
        return 'back', abs(d)
    return ('near' if abs(d) <= NEAR_PCT else 'far'), abs(d)


def rest_at(x, st):
    """지나친 단계에 판단이 따로 적은 말(쉬어라·다음 장에 등)이 있나 — 그때는 방향·비중을 앞세우지 않고 그 말만."""
    return st == 'past' and bool((x.get('say') if isinstance(x.get('say'), dict) else {}).get('past'))


def fire_stage(x, m, F):
    """울릴 때의 단계 — 조건을 확인한 바로 그 확정 종가와 지금 값 가운데 더 간 쪽. 지나쳤는지 모르는데 지나친 때의 말이 따로 있으면 None."""
    k = x.get('target')
    rows = (F.get('bars') or {}).get(k) or []
    m2 = measure(x.get('cond'), k, {'px': {k: rows[-1][1]}, 'bars': {k: [{'date': d, 'close': c, 'adjclose': c, 'volume': 1} for d, c, _ in rows]}, 'ind': {}, 'eps': {}}) if rows else {}
    got = [(*stage_of(x, z), z) for z in (m, m2)]
    got = [s for s in got if s[0] != 'watch']
    past = [s for s in got if s[0] == 'past']
    if 'alt' in F and rows and rest_at(x, 'past'):   # 지나친 때의 말이 따로 있는 장은 첫 원천·둘째 원천의 확정 종가와 지금 값이 모두 같은 쪽일 때만(12/23)
        two = CC._seen(F, k, rows).get(rows[-1][0])
        m3 = two and measure(x.get('cond'), k, {'px': {k: two}, 'bars': {k: [{'date': d, 'close': c, 'adjclose': c, 'volume': 1} for d, c, _ in rows[:-1]] + [{'date': rows[-1][0], 'close': two, 'adjclose': two, 'volume': 1}]}, 'ind': {}, 'eps': {}})
        side = {stage_of(x, z)[0] == 'past' for z in (m, m2, m3) if stage_of(x, z)[0] != 'watch'}
        if not m3 or len(side) != 1 or 'watch' in (stage_of(x, m2)[0], stage_of(x, m3)[0]):
            return None
    if past:
        return past[0]
    if not got and rest_at(x, 'past') and (x.get('cond') or {}).get('type') in ('price_above', 'price_below', 'price_range', 'ma_gap', 'from_high'):
        return None
    return next((s for s in got if s[0] == 'hit'), ('hit', 0.0, m or m2))


RULE_NOTE = '이 계좌는 주간 규칙을 주 마지막 거래일 종가로 따로 판정 — 며칠 뒤 주문표가 이 알림과 다를 수 있음'


SAME_NOTE = '{}에 알린 것과 같은 할 일 — 이미 하셨으면 넘기세요'
SAME_MAYBE = '{}에 나갔을 수 있는 같은 할 일 — 이미 하셨으면 넘기세요'


def _md(d):
    try:
        d = dt.date.fromisoformat(str(d)[:10])
        return f'{d.month}/{d.day}'
    except ValueError:
        return '앞서'


RULE_UNKNOWN = '계좌 파일을 못 읽어 주간 규칙 계좌인지 확인하지 못함 — 주간 규칙 계좌면 주문표가 이 알림과 다를 수 있음'


def rule_accounts(L):
    """주간 규칙(포트 v2)대로 가는 계좌 이름들."""
    d = B.load(os.path.join(L, 'wealth', 'db', 'accounts.json'), None)
    if not (isinstance(d, dict) and isinstance(d.get('accounts'), list)):
        return None   # 못 읽음 — 안내 줄을 조용히 빼지 않고 '확인 못 함'으로
    return {str(a.get('id')) for a in d['accounts'] if isinstance(a, dict) and a.get('rule')}


def with_rule(rec, x, RULE_):
    """주간 규칙 계좌의 주중 알림에는 그 사실을 함께 적음(12/22 07:27 석스님 — 주중에도 바로 알림)."""
    note = RULE_UNKNOWN if RULE_ is None else RULE_NOTE if set(CC.accounts_of(x)) & RULE_ else ''
    if note:
        rec['push'] = f"{rec['push']} · {note}"
        if rec.get('tg'):
            rec['tg'] = f"{rec['tg']}\n  {note}"
    return rec


def see_release(x, F):
    """종가와 묶인 추정·보유의 오늘 값을 적어 둠 — 며칠 뒤 지난 종가를 되짚을 때 지금 값으로 어림하지 않게."""
    try:
        log = CC.rel_log(x, F)
    except ValueError:   # 휴장일 표가 없음 — 적지 않음
        return
    x.pop('rel_seen', None)   # 12/22 08시대 판이 잠깐 쓰던 칸
    if log:
        x['rel_log'] = log
    else:
        x.pop('rel_log', None)


def moved(x):
    """'하라'로 울렸는데 지금은 선을 지나쳐 판단이 따로 적은 말(쉬어라 등)을 해야 하나 — 처음 글을 (다시) 보내면 안 됨."""
    return bool(rest_at(x, x.get('stage')) and not x.get('fired_say'))


def touch_say(m, checks):
    """선에는 닿았지만 약속한 조건이 남은 때의 화면 말 — wealth/live.js touchSay와 같게."""
    left = [str(c.get('text') or '') for c in checks or [] if isinstance(c, dict) and c.get('ok') is not True]
    return f"선에는 닿음({_fmt((m or {}).get('now'))}) — 아직 할 일 아님." + (f" 남은 확인: {' / '.join(left[:3])}" if left else '')


def do_of(x, st):
    """휴대폰에 적는 할 일은 하나 — 앱·텔레그램·B가 모두 이 글. 지나친 단계에 판단이 따로 적은 말이 있으면 화면의 그 말(숫자까지 채운 say_now), 아니면 action.
    부르기 전에 say_now를 먼저 채울 것."""
    return str(x.get('say_now') or '') if rest_at(x, st) else str(x.get('action') or '')


def say_of(x, m, st=None, d=None):
    """그 단계의 말 — 판단 쪽 say[단계]가 있으면 그것, 없으면 기본. 자리표 {d} {lv} {now} {action} {way} {plan}."""
    if st is None:
        st, d = stage_of(x, m)
    if '발동' not in str(x.get('state') or '') and isinstance(m, dict) and m.get('kind') == 'price' and m.get('now') is not None and reached(x.get('cond'), m):
        return touch_say(m, x.get('checks'))
    tpl = ((x.get('say') or {}) if isinstance(x.get('say'), dict) else {}).get(st) or SAY_DEFAULT.get(st) or ''
    if st == 'hit':   # 닿았을 때의 할 일은 action 한 가지 — '{action} 말고 관망'처럼 앞뒤에 다른 말을 섞지 못하게 늘 기본 말(12/22 네온 5차)
        tpl = SAY_DEFAULT['hit']
    if any(CC.NO_NUM in str(r.get('now')) for r in x.get('checks') or [] if isinstance(r, dict)):
        tpl = tpl.replace('({now})', '')
    lv = m.get('level') if isinstance(m, dict) else None
    if isinstance(m, dict) and m.get('lo') is not None and m.get('hi') is not None:
        lvs = f"{_fmt(m['lo'])}~{_fmt(m['hi'])}"
    else:
        lvs = _fmt(lv) if lv is not None else '?'
    way = '더 올라야' if (m or {}).get('dist_pct') is not None and m['dist_pct'] > 0 else '더 내려야'
    try:
        return tpl.format(d=f'{(d or 0):.1f}', lv=lvs, now=_fmt((m or {}).get('now')), action=str(x.get('action') or '(할 일 칸 비어 있음)'), way=way, plan=plan_of(x))
    except (KeyError, IndexError, ValueError):
        return tpl


VOLATILE = ('checks', 'measure', 'distance', 'checked', 'stage', 'say_now', 'near_at')


def _stable(trs):
    """시세 따라 늘 바뀌는 칸을 뺀 모양 — 이것만 같으면 15분 안엔 다시 쓰지 않음. 울린 것의 단계(지나침·되돌아옴)는 보내는 쪽이 보므로 바로 씀."""
    return _key([{k: v for k, v in x.items() if k not in VOLATILE or k == 'stage' and x.get('state') == '발동'} if isinstance(x, dict) else x for x in trs])


WRITE_EVERY_MIN = 15


IND = ('vix', 'a50', 'fg', 'top_score', 'margin_dd')
MARGIN_FRESH_DAYS = 70   # 월간 발표(한 달 늦게) — 마지막 달 1일이 70일 안이면 신선
REPEAT_DAYS = 3


def read_triggers(L):
    """→ (문서, 목록) 또는 None(못 읽음) — 한 번 읽은 것을 검사하고 그대로 써서, 읽기 실패가 '트리거 없음'이 되지 않게."""
    j = B.load(os.path.join(L, 'wealth', 'triggers.json'), None)
    trs = j.get('triggers') if isinstance(j, dict) else j
    return (j, trs) if isinstance(trs, list) else None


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
            g = CC._pct(px or cl[-1], m)
            return cmp(cond.get('op', '>='), g, float(cond['value'])), f'{n}일선 {g:+.1f}%'
        if ty == 'from_high':
            if len(cl) < 20:
                return None, ''
            dd = CC._pct(px or cl[-1], max(cl[-252:]))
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


def fire_tg(x, m, now_s, rec=None):
    """발동 텔레그램(석스님 개인 채팅 — 12/15 "기준선에 오면 연락") — 무엇이 닿았고 지금 무엇을 하나. 장부 alerts.jsonl에만 적힘."""
    rest = rest_at(x, x.get('stage'))
    sd = x.get('side') if not rest else '지나침'   # 글에서 어림하지 않음 — 장부에 적힌 방향만
    head = f"{({'buy': '사자', 'sell': '줄이자', 'switch': '바꾸자', '지나침': '이미 지나침'}).get(sd, '확인')} — {x.get('target')} {now_s}"
    lab = x.get('label') or ''
    return (head + (f" · {lab}" if lab else '') + ma_line(x, rec)
            + f"\n  {x.get('say_now') or ''}"
            + (f"\n  안 하면: {x.get('if_not')}" if x.get('if_not') and not rest else '')
            + (f"\n  근거: {str(x.get('basis'))[:160]}" if x.get('basis') else '')
            + (f"\n  계좌 비중 {x.get('from_pct')}% → {x.get('to_pct')}%" if x.get('from_pct') is not None and x.get('to_pct') is not None and not rest else '')
            + (('\n  확인한 것: ' + ' / '.join(f"{r['text']} — {r['now']}" for r in (x.get('checks') or []) if r.get('now') and r['text'] != '기한 안')) if x.get('checks') else '')
            + ('' if rest else _stance_line(x)))


def _stance_line(x):
    """12/18 05:08 텔레그램 '행동 요령 울림' — 대세와의 관계 한 줄(지금 대세가 없으면 빈칸)."""
    cur = stance_now(None)
    if not cur:
        return ''
    g = gate_list(x)
    return (f"\n  대세와의 관계: 지금 대세 {cur.get('phase')} · {cur.get('direction')}"
            + (f" — 이 행동은 {', '.join(map(str, g))} 대세에서만 하는 행동" if g else ' — 이 트리거엔 대세 조건(stance_gate)이 아직 없음'))


CLASH = '충돌 — 협의체 중'
GATED = '대세 대기'   # 12/18 JUDGE 17절 — 지금 대세와 어긋난 트리거(stance_gate 밖)는 쉬고 울리지 않음


def stance_now(hub):
    """허브 core/stance/current.json(대세 협의체 결정 — 공개, 보유 없음). 없거나 유효 기간이 지났으면 {} → 문 없이 예전처럼."""
    c = B.load(os.path.join(hub or B.HUB, 'core', 'stance', 'current.json'), {}) or {}
    if c.get('valid_until') and str(c['valid_until']) < B.now().date().isoformat():
        return {}
    return c if c.get('direction') else {}


def gate_list(x):
    g = x.get('stance_gate')
    return [g] if isinstance(g, str) else list(g or [])


def gate_ok(x, cur):
    """None = 문 없음(대세 없음·stance_gate 없음) · True = 지금 대세가 문 안 · False = 문 밖(쉼)."""
    g = gate_list(x)
    if not g or not cur:
        return None
    return cur.get('direction') in g or cur.get('phase') in g


def group_fires(L, hub, trs, pend, t, today, fired, loud, clash, dry=False):
    """이번 회차에 울린 트리거(pend=[(x, rec)])를 축마다 묶는다(12/18 협의체 K1·K7·K10).
    ① 같은 축에서 오늘 반대 방향이 함께 울림(이번 회차 + 오늘 먼저 발동한 것) → 모두 state '충돌 — 협의체 중', 알림 한 번(가족 축 순변화 %p),
       B에 협의체 일감 한 장. K7 쌍(논리 깨짐 줄이기 ↔ 새 납입 사자)은 충돌이 아니라 ② 로.
    ② 논리 깨짐 줄이기(thesis)가 울리면 그 축 느린 계좌 새 납입 사자는 '보류'(알림 없음).
    ③ 같은 축·같은 방향 여러 장 → 알림 한 번(카드 한 장). level low(중간 구간 납입 안내)는 화면에만(알림 없음).
    축이 없는 트리거는 예전처럼 한 장씩."""
    byax, solo = {}, []
    for x, rec in pend:
        ax = AX.axis_of(x)[0] if AX.axis_of(x)[1] == 'core' else None
        (byax.setdefault(ax, []) if ax else solo).append((x, rec))
    fw = None
    for ax, xs in byax.items():
        hot = [y for y in trs if isinstance(y, dict) and y not in [a for a, _ in xs] and str(y.get('state') or '') == '발동'
               and str(y.get('fired_at') or '')[:10] == today and AX.axis_of(y) == (ax, 'core')]
        # 확인·옮기기(방향 0)는 충돌·보류와 무관 — 아래 ③에서 제 알림 그대로(두 번째 시각 044158: 방향 있는 것과 함께 울리면 사라지던 것)
        allx = [a for a in [a for a, _ in xs] + hot if AX.dir_of(a)]
        # 논리 깨짐은 오늘 울린 것만이 아니라 아직 풀리지 않은 발동이면 계속 막는다(다음 날 새 납입 사자가 울려도 보류)
        th = [a for a in allx if AX.dir_of(a) == -1 and a.get('thesis') is True] or [
            y for y in trs if isinstance(y, dict) and str(y.get('state') or '') == '발동' and y.get('thesis') is True and AX.dir_of(y) == -1
            and AX.axis_of(y) == (ax, 'core') and not (y.get('until') and str(y['until'])[:10] < today)]
        if th:   # ② K7
            for y in trs:
                if (isinstance(y, dict) and AX.axis_of(y)[0] == ax and AX.dir_of(y) == 1 and y.get('funding') == 'new_cash'
                        and all(AX.is_slow(v) for v in AX.accounts_of(y) or ['?']) and str(y.get('state') or '대기') in ('대기', '발동')):
                    y.update(state='보류', hold_why=f'같은 축에서 \'논리 깨짐\' 줄이기 신호가 뜸({B.stamp(t)}) — 사자 보류(K7)')
            xs = [(a, r) for a, r in xs if a.get('state') != '보류']
            allx = [a for a in allx if a.get('state') != '보류']
        dirs = {AX.dir_of(a) for a in allx} - {0}
        if dirs == {1, -1}:   # ① K1 — 같은 날 반대 방향
            fw = fw if fw is not None else AX.family_weights(L, hub=None if dry else hub)
            pp, n_new = AX.net_pp(allx, fw)
            for a in allx:
                a.update(state=CLASH, clash_at=B.stamp(t), clash_ids=[b.get('id') for b in allx if b is not a])
            rid = B.alert_id('trigger', f'clash:{ax}:' + ','.join(sorted(str(a.get('id')) for a in allx)), today)   # 같은 날 다른 충돌이 묻히지 않게
            n_s, n_b = sum(AX.dir_of(a) == -1 for a in allx), sum(AX.dir_of(a) == 1 for a in allx)
            net = (f'가족 축 순변화 {pp:+.1f}%p' if pp is not None else '가족 축 순변화 모름') + (f' + 새 납입 {n_new}건(금액 모름)' if n_new else '')
            rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'clash:{ax}',
                   'trigger': ','.join(str(a.get('id')) for a in allx), 'level': 'strong', 'loud': True, 'note': 'clash',
                   'title': f'같은 축에서 사자·줄이자가 함께 뜸 — 협의체로',
                   'push': f'줄이자 {n_s} · 사자 {n_b}가 같은 원인으로 함께 떠서 둘 다 멈춤 · {net} · 지금은 아무것도 하지 않음(협의체가 한 방향으로 정함)',
                   'tg': f'충돌 — {ax} 축 줄이자 {n_s} · 사자 {n_b}\n  둘 다 멈춤(협의체 검토 중) · {net}\n  ' + '\n  '.join(f"{'줄이자' if AX.dir_of(a) == -1 else '사자'} {a.get('account') or ','.join(AX.accounts_of(a))} {a.get('target')}" for a in allx),
                   'url': '/wealth/#act=clash'}
            clash.append(rid)
            if not dry:   # 일감은 알림 중복 여부와 따로 — 알림이 이미 있어도 충돌 상태만 남고 일감이 빠지지 않게
                if B.queue_alert(L, rec):
                    fired.append(rid)
                    loud.append(rid)
                B.task_file(hub, 'b', f'wealth-트리거충돌-{t:%m%d}-{rid[:6]}', f"""# 자산관리사 — 같은 축 트리거가 반대 방향으로 함께 발동 ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: b · 급함: 즉시 · 실행: B만
- 할 때: 바로
- 모델: top
- 할 일: 비공개 장부 wealth/triggers.json의 state '{CLASH}' 트리거({len(allx)}건)를 협의체로 한 방향으로 정한다(JUDGE.md 9절 '한 축 한 방향'). 보류·해제·합침 뒤 `judge_lint.py triggers` 막음 0. 알림 id {rid}.

## 막힌 것
없음
""", t)
            xs = [(a, r) for a, r in xs if not AX.dir_of(a)]   # 남은 확인·옮기기만 아래로
        for d in sorted({AX.dir_of(a) for a, _ in xs}):   # ③ 같은 방향은 한 번(확인·옮기기는 장마다 따로)
            grp = [(a, r) for a, r in xs if (AX.dir_of(a) or 0) == d]
            if not grp:
                continue
            send = [(a, r) for a, r in grp if a.get('level') != 'low']
            if not send:
                continue   # 중간 구간 납입 안내 — 화면에만
            if len(send) == 1 or d == 0:
                solo.extend(send)
                continue
            a0, r0 = send[0]
            ids = ','.join(sorted(str(a.get('id')) for a, _ in send))
            same = len({json.dumps([AX.tick(a.get('target')), a.get('cause_key') or a.get('cond')], ensure_ascii=False, sort_keys=True) for a, _ in send}) == 1
            r0 = dict(r0, id=B.alert_id('trigger', f'group:{ax}:{d}:{ids}', today + ':' + ','.join(str(a.get('fire_n') or 0) for a, _ in sorted(send, key=lambda z: str(z[0].get('id'))))), trigger=','.join(str(a.get('id')) for a, _ in send),
                      sigs={str(a.get('id')): CC.act_sig(a) for a, _ in send},
                      title=(f'같은 원인으로 {len(send)}건이 함께 발동 — {a0.get("target")}' if same else f'같은 방향 {len(send)}건이 함께 발동'),
                      push=f'{len(send)}장 · ' + ' / '.join(r.get('push') or '' for _, r in send),
                      tg='\n'.join(r.get('tg') or '' for _, r in send))
            r0['loud'] = any(r.get('loud') for _, r in send)
            solo.append((a0, r0))
            for a, _ in send:   # '봤음'을 묶음에 눌러도 낱장이 다음 날 다시 울리지 않게
                a['fire_id'] = r0['id']
                a['fire_group'] = ids.split(',')
    for x, rec in solo:
        if x.get('level') == 'low':
            continue
        if not dry and B.queue_alert(L, rec):
            fired.append(rec['id'])
            if rec.get('loud'):
                loud.append(rec['id'])


def facts_for(hub, L, trs, t):
    """그 트리거들을 재는 데 필요한 자료 전부."""
    series = {str(v['series']) for x in trs if isinstance(x, dict) for v in [*CC.leaves(x.get('verify')), *CC.leaves(x.get('release_verify'))] if v.get('type') == 'released' and v.get('series')}
    return CC.facts(hub, L, CC.needs(trs) | {str(x['target']) for x in trs if isinstance(x, dict) and x.get('target') and x.get('target') not in IND and B.TICK_RE.match(str(x['target']))},
                    t, pool_sym, series, oldest=min((d for x in trs if isinstance(x, dict) and x.get('state') in (None, '대기', GATED, '발동', AG.NEED) and (d := CC.made_of(x))), default=None))


def look_at(x, F, trs, stale):
    """한 장 재기 — 이 장에서 무엇이 터져도 다른 장을 멈추지 않고 '모름'으로."""
    try:
        v = CC.verify(x, F, trs, stale)
        why = AX.band_gate(x, F['band']) if 'band' in F and v['ok'] is True else ''
        return {**v, 'ok': None, 'late': False, 'left': [why], 'safe': [why]} if why else v
    except Exception as e:  # noqa: BLE001
        return {'ok': None, 'late': False, 'rows': [{'text': '조건 읽기', 'ok': None, 'now': f'못 읽음({type(e).__name__})', 'asof': None}], 'at': B.stamp(F.get('t')), 'left': ['조건을 읽지 못함']}


def hold_sig(F, x):
    """이 할 일과 얽힌 종목(대상·확인 조건 속 종목)의 그 계좌 수량 지문. 자료를 못 읽었으면 '' — '바뀜'으로 보지 않는다."""
    H = F.get('hold') or {}
    acc = CC.accounts_of(x)
    if not acc or any(a not in H for a in acc):
        return ''
    ks = {CC.norm(x.get('target'))} | {CC.norm(v.get('ticker')) for v in CC.leaves(x.get('verify')) if v.get('ticker')}
    return B.alert_id('hold', _key([[a, k, v.get('qty')] for a in acc for k, v in sorted(H[a].items()) if CC.norm(k) in ks]), '')


def closes_met(x, v):
    """종가 약속은 다 맞았는데 다른 자료를 몰라 못 울리는 경우 — 장중 값이 되돌아왔어도 '확인 필요'로 드러낸다."""
    items = x.get('verify') if isinstance(x.get('verify'), list) else []
    oks = [r['ok'] or r.get('seen') for i, r in zip(items, v['rows']) if isinstance(i, dict) and i.get('type') in ('close', 'ma', 'from_high', 'roll_high', 'any', 'all')]
    return bool(items) and all(o is True for o in (oks or [r['ok'] or r.get('seen') for r in v['rows'][:len(items)]]))


def sess_of(x, F):
    """그 종목 시장의 끝난 마지막 거래일."""
    try:
        return CC.session(CC.market_of(x, F), F['t'])[0].isoformat()
    except ValueError:
        return F['t'].date().isoformat()


def check_why(v):
    left = '; '.join(v['left'])[:300]
    return f'조건 확인 필요 — {AG.WAIT_WORDS}.' + (f' 남은 확인: {left}' if left else ' 모든 조건은 맞지만 알림은 아직 막혀 있음')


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
    """시세: 일봉(풀) + 지금 값(장중이면 토스 웹소켓 → 풀 quote.json → 그 시장이 열려 있고 풀에 없으면 야후 spark 직접).
    대상 이름(069500)으로 돌려줌 — 풀 기호(069500.KS)는 안에서만."""
    q = {'px': {}, 'bars': {}, 'ind': {}, 'eps': {}}
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    ps = {s: pool_sym(s, hub) for s in syms}
    back = {}
    for s, p in ps.items():
        back.setdefault(p, s)
    try:
        import prices as P
        r = P.get_daily(sorted(set(ps.values())), since=(t.date() - dt.timedelta(days=400)).isoformat(), app='wealth', allow_fetch=False)
        q['bars'] = {s: list(r[ps[s]]) for s in syms if ps[s] in r}
        q['px_date'], q['live'] = {}, set()
        try:
            q['last_session'] = {m: CC.prev_session(m, CC.session(m, t)[0]) for m in ('us', 'kr')}
        except ValueError:
            pass
        for k, v in q['bars'].items():
            c = T.closes(v)
            if c:
                q['px'][k] = c[-1]
                q['px_date'][k] = str((T.valid(v)[-1] or {}).get('date') or '')[:10]
        uo, ko = us_open(t), kr_open(t)
        groups = (([p for p in set(ps.values()) if P.market_of(p) == 'us'], uo),
                  ([p for p in set(ps.values()) if P.market_of(p) == 'kr'], ko))
        for part, opened in groups:
            if not part or not opened:   # 그 시장이 닫혀 있으면 '지금 값'이 아님
                continue
            try:
                lv = P.get_quote(part, max_age_min=5, app='wealth', allow_fetch=opened)
                for k, v in (lv.items() if hasattr(lv, 'items') else []):
                    p = v.get('price') if isinstance(v, dict) and not v.get('stale') and (v.get('age_min') is None or v['age_min'] <= 10) else None   # 한국 장중엔 stale 표시가 미국 기준이라 나이로도 봄
                    if p:
                        for s in syms:
                            if ps[s] == k:
                                q['px'][s] = float(p)
                                q['live'].add(s)
                        q.setdefault('src', {})[back.get(k, k)] = v.get('src')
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


def live_list(L, hub, trs):
    """풀·토스 구독에 올릴 자산관리사 종목(풀 기호) — 트리거 대상(대기·발동)·보유·지금 추천 포트·추천 종목. 지수·지표 대상은 뺌."""
    out = set()
    for x in trs:
        if isinstance(x, dict) and (x.get('state') or '대기') in ('대기', '발동', AG.NEED) and x.get('target') not in IND:
            t_ = str(x.get('target') or '').strip()
            if B.TICK_RE.match(t_) and ' ' not in t_:
                out.add(pool_sym(t_, hub))
    try:
        for rows in B.holdings(L).values():
            out.update(pool_sym(t_, hub) for t_ in rows)
    except Exception:  # noqa: BLE001
        pass
    ms = B.load(os.path.join(L, 'wealth', 'model', 'summary.json'), {}) or {}
    for pt in (ms.get('ports') or {}).values():
        out.update(pool_sym(t_, hub) for t_ in ((pt or {}).get('holding') or {}))
    for it in ((ms.get('compare') or {}).get('items') or []):
        if it.get('kind') in ('stock', 'bench'):
            out.add(pool_sym(it.get('id'), hub))
        out.update(pool_sym(t_, hub) for t_ in (it.get('lw') or {}))
    return sorted(s_ for s_ in out if s_ and B.TICK_RE.match(s_) and not s_.upper().startswith('CASH'))


def write_live_syms(L, hub, trs):
    """비공개 장부 wealth/live_syms.json — 공동 시세 풀 consumers.json 'wealth'와 토스 웹소켓 구독(core/toss/stream.py)이 읽음. 바뀔 때만 씀."""
    p = os.path.join(L, 'wealth', 'live_syms.json')
    syms = live_list(L, hub, trs)
    old = (B.load(p, {}) or {}).get('syms')
    if old != syms and syms:
        B.write(p, {'_설명': '자산관리사 장중 시세 종목(풀 기호) — trigger_watch.py가 씀, 공동 시세 풀 wealth 소비자·토스 구독이 읽음. 공개 저장소에 옮기지 말 것',
                    'made': B.stamp(), 'syms': syms}, mode=0o644)
        return True
    return False


def _seen_path():
    return os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'state', 'wealth', 'trigger_seen.json')


def _feed_stamps(hub):
    """새 시세가 들어왔나 보는 표 — 풀 quote.json 'at'·토스 웹소켓 quotes.json 'at'(분까지)."""
    out = {}
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as P
        pd = P.pool_dir()
        if pd:
            out['pool'] = (B.load(os.path.join(pd, 'quote.json'), {}) or {}).get('at')
    except Exception:  # noqa: BLE001
        pass
    tl = os.environ.get('TOSS_LIVE') or os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'toss', 'live', 'quotes.json')
    out['toss'] = str((B.load(tl, {}) or {}).get('at') or '')[:16]
    return out


def mark_seen(t):
    try:
        p = _seen_path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        B.write(p, {'at': B.stamp(t), 'feeds': _feed_stamps(B.HUB)}, mode=0o644)
    except Exception:  # noqa: BLE001
        pass


def fresh(hub, t=None):
    """skip_if용: 0 = 건너뜀(새 시세 없음), 1 = 돌아야 함. 국내 장중은 풀에 없는 국내 값을 직접 받으니 늘 돎.
    마지막 실행이 15분 넘었거나 판단 쪽이 트리거를 바꿨어도(watch·after는 skip_on 밖) 돎."""
    t = t or B.now()
    if kr_open(t):
        return 1
    seen = B.load(_seen_path(), {}) or {}
    try:
        if (t - dt.datetime.fromisoformat(seen.get('at'))).total_seconds() >= WRITE_EVERY_MIN * 60:
            return 1
    except (TypeError, ValueError):
        return 1
    return 1 if _feed_stamps(hub) != (seen.get('feeds') or {}) else 0


def run(L, hub, data, dry=False, t=None, q=None, F=None):
    t = t or B.now()
    today = t.date().isoformat()
    got, ack = read_triggers(L), B.acks(data)
    if got is None or ack is None:
        what = '봤음 파일(ack.json)을 못 읽음' if got else '걸어 둔 트리거 파일(triggers.json)을 못 읽음'
        print(f'걸어 둔 트리거: {what} — 이번 회차는 쉼', file=sys.stderr)
        if not dry:
            B.alarm(hub, 'wealth-봤음깨짐' if got else 'wealth-트리거파일깨짐', what, '다음 회차에도 같으면 마지막 정상 버전으로 되돌린다(트리거는 비공개 장부 git 기록).', t)
        return {'fired': [], 'repeat': []}
    j, trs = got
    loaded = json.loads(json.dumps(trs, ensure_ascii=False))   # 읽은 때 사본 — 쓰기 직전 병합용(④-6)
    if not trs:
        print('걸어 둔 트리거: 없음')
        return {'fired': [], 'repeat': []}
    syms = sorted({str(x.get('target')) for x in trs if isinstance(x, dict) and x.get('target') and x.get('target') not in IND} | {'^VIX'})
    q = q if q is not None else quotes(hub, L, syms, t)
    fired, repeat, loud, near, stale, gated = [], [], [], [], [], []
    need, cooled = [], []   # 12/22 선에 닿았지만 확인 안 됨 · 울린 뒤 조건이 풀림
    OPEN = AG.is_open()
    F = F if F is not None else facts_for(hub, L, trs, t)
    F.setdefault('band', AX.family_now(L))
    LOG_ = B.sent_log(L, t)
    LOC_ = B.sent_local(data) or {}
    SENT = {**{k: z for k, z in LOC_.items() if z.get('done')}, **((LOG_ or {}).get('sent') or {})}   # 서버에만 적힌 것(장부에 못 올라간 회차)도 나간 것으로
    TOLD = {**LOC_, **SENT}   # 보내다 멈춰 나갔을 수도 있는 것까지
    blind, unsure = [], []   # 자료가 비어 못 잰 것 · 알린 뒤 모르게 된 것
    STANCE = stance_now(hub)
    pend, rearm, clash, again = [], [], [], []
    hand_ask = set()   # 나머지가 다 맞아 협의체가 확인할 일만 남은 장
    hand_rel = set()   # 코드가 믿고 잴 수 없는 조건(CC.by_hand) 때문에 풀림에 닿은 것으로 나온 장 — 틀린 자료로 말없이 닫히지 않게 협의체가 정함
    stuck = {}   # 기다려도 '모름'이 안 풀리는 장 {id: 이번 회차에 선에 닿았나}
    MAL = MA.load(L)   # 서버 wealth-ma-levels가 매 거래일 종가 뒤 씀 — 없으면 선 줄만 빠짐
    STALE = stale_accounts(L)
    STALE_ = STALE or set()
    RULE_ = rule_accounts(L)

    def look(x):   # 12/22 — 약속 전부 확인. 문이 닫혀 있으면 다 맞아도 '모름'으로 둔다
        v = look_at(x, F, trs, STALE)
        if v.get('stuck') and x.get('verify'):
            stuck[str(x.get('id'))] = False
        x['checks'] = [{k: r.get(k) for k in ('text', 'ok', 'now', 'asof')} for r in v['rows']]
        left = [r for r in v['rows'] if r.get('ok') is not True]
        told = x.get('fire_id') and not x.get('told_hold') and (LOG_ is None or x['fire_id'] in TOLD)   # 이미 매매 글이 나갔고 거두지도 않은 장은 다시 물을 것 없음. 못 나갔거나 '확인되면 다시 알려 드립니다'라고 한 장은 물음(12/22 페이블)
        if any(r.get('hand') for r in left) and all(r.get('hand') or str(r.get('text')).startswith('풀림 조건') and '코드가 잴 수 없' in str(r.get('now')) for r in left) and not told:
            hand_ask.add(str(x.get('id')))
            x['hand_ask'] = today
        else:
            x.pop('hand_ask', None)
        x.pop('stuck', None)
        if v.get('stuck') and x.get('verify'):
            x['stuck'] = v['stuck']
        return v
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
                x['unmeasurable'] = '코드로 확인할 수 없는 조건 — 사람이 확인하거나 판단 쪽이 형식을 고침(JUDGE.md 9절)'
        if nbad and not dry:   # 영영 안 울리는 트리거를 조용히 두지 않음(아스트라 2차 2) — 공개 편지엔 수만(id에 종목이 섞일 수 있음)
            B.task_file(hub, 'hq', f'wealth-트리거잴수없음-{t:%m%d}', f"""# 자산관리사 트리거 — 코드로 확인할 수 없는 조건 {len(nbad)}개 ({t:%Y-%m-%d})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보
- 대기 중 트리거 {len(nbad)}개의 cond/release가 trigger_watch.py 형식이 아니라 자동으로 발동하지 않는다(장부 triggers.json `unmeasurable` 칸).
- 할 일: 판단 쪽(B)이 `python3 core/wealth/judge_lint.py triggers <장부>/wealth/triggers.json`로 보고 형식을 고치거나 `{{type: manual}}`로 바꾼다.

## 막힌 것
없음
""", t)
    except Exception as e:
        print(f'트리거 모양 고침 못 함: {type(e).__name__}', file=sys.stderr)
    def step(x):
        if not isinstance(x, dict):   # 페이블 2차 7: 글 항목 하나로 회차 전체가 죽지 않게(장부엔 그대로 남김)
            return
        st = x.get('state') or '대기'
        tid = str(x.get('id') or '')
        if not tid:
            return
        if x.get('fire_id') and x['fire_id'] in TOLD and x.get('fire_sig') and not x.get('fired_say'):   # '지나쳤으니 쉬자'로 나간 것은 할 일을 알린 것이 아님(12/22 아스트라 9차)
              # 이 할 일은 휴대폰에 나갔음(또는 나갔을 수 있음) — 풀렸다 다시 맞아도 처음 듣는 말처럼 하지 않게
            x['told'] = {'sig': x['fire_sig'], 'at': str(TOLD[x['fire_id']].get('at') or '')[:10], **({} if x['fire_id'] in SENT else {'maybe': True})}
        if st in ('발동', AG.NEED) and CC.expired(x, F):   # 울린 뒤에도 기한이 지나면 닫음
            x.update(state='만료', closed_at=B.stamp(t))
            return
        if st in ('발동', AG.NEED) and x.get('verified') and x.get('hold_sig') and hold_sig(F, x) not in ('', x['hold_sig']):
            # 알린 뒤 계좌가 바뀜 = 하셨거나 상황이 달라짐 — 같은 할 일을 두 번 말하지 않게 닫고 새 판단에 맡김(아스트라 12/22 "이미 실행한 권고의 재발급")
            x.update(state='해제', closed_at=B.stamp(t), close_why='알린 뒤 계좌가 바뀜 — 다음 할 일은 새 판단에서')
            return
        grp_ = x.get('fire_group') if st == '발동' else None
        young = str(x.get('fired_at') or '')[:16] > (t - dt.timedelta(days=2)).isoformat()[:16]   # 오래된 묶음은 보낸 기록이 정리됐을 뿐
        back_ = bool(grp_) and not px_stale(x.get('target'), q, t.date()) and stage_of(x, measure(x.get('cond'), x.get('target'), q))[0] == 'back'
        if back_ and not x.get('fired_say'):
            x['stage'] = 'back'   # 지난 회차의 단계가 아니라 지금 값으로 — 되돌아온 장이 혼자 새로 울리지 않게(12/22 아스트라 12차)
        if grp_ and not back_ and x.get('stage') != 'back' and LOG_ is not None and young and x.get('fire_id') not in SENT and not B.acked(x, ack) and \
                {str(y.get('id')) for y in trs if isinstance(y, dict) and y.get('state') == '발동' and y.get('fire_id') == x['fire_id'] and y.get('stage') != 'back' and not B.acked(y, ack)} != set(grp_):
            x['state'] = st = '대기'   # 묶음이 나가기 전에 한 장이 풀리거나 빠지거나 선 밖으로 되돌아오거나 '봤음'이 눌려 묶음 알림이 막힘 — 남은 장은 혼자 다시 울림
            for k in ('fire_id', 'fire_group', 'hold_sig', 'repeated', 'acked'):
                x.pop(k, None)
        if st == '발동' and x.get('fire_sig') and x['fire_sig'] != CC.act_sig(x):   # 지문은 할 일만 — 봤음을 누른 뒤라도 다른 할 일이면 새 말
            x['state'] = st = '대기'   # 울린 뒤 할 일을 고침 — 옛 글은 문에서 막히니 새 글로 다시 울림
            for k in ('fire_id', 'fire_group', 'fire_sig', 'hold_sig', 'repeated', 'verified', 'acked', 'fired_say'):
                x.pop(k, None)
        rl = None
        if st not in ('해제', '만료', '대체됨', '닫음'):
            g = CC.est_log(x, F)   # 대세로 쉬거나 시세가 묵은 날에도 수집마다 적음 — 빠진 날을 건너 '이어진 두 번'이 되지 않게(12/22 아스트라 13차)
            x.pop('est_log', None) if g is None else x.update(est_log=g)
        if st in ('대기', GATED, '발동', AG.NEED):
            see_release(x, F)
            rl = CC.released(x, F)
        if st in ('발동', AG.NEED):   # 12/22 울린 뒤에도 회차마다 약속을 다시 확인 — 풀리면 되돌리고, 모르면 할 일로 말하지 않음
            v = look(x)
            if OPEN and x.get('fire_id') and v['ok'] is None and v.get('late'):   # 새 종가를 기다리는 중 — 울린 기록은 그대로, 다시 알림만 쉼
                x['checked'], x['recheck'] = B.stamp(t), '새 종가나 다음 이익 추정 수집을 기다리는 중'
                return
            x.pop('recheck', None)
            if v['ok'] is False:
                if x.get('fire_id') and (LOG_ is None or x['fire_id'] in TOLD):
                    cooled.append((x, v))   # 진짜로 알렸던 것만 '풀렸음'을 한 번 알림 — '봤음'을 눌렀어도(보고 아직 안 했을 수 있음)
                x.update(state='대기', cooled_at=B.stamp(t), cooled_why='; '.join(v['left'])[:300], unfired=x.get('fired_at'))
                for k in ('fired_at', 'fired_value', 'check_why', 'verified', 'fire_id', 'hold_sig', 'repeated', 'acked', 'told_hold'):
                    x.pop(k, None)
                st = '대기'
            elif v['ok'] is None or not OPEN or not x.get('verified'):
                if st == '발동' and x.get('fire_id') and (LOG_ is None or x['fire_id'] in TOLD) and OPEN and not B.acked(x, ack):
                    unsure.append((x, v))
                    x['told_hold'] = B.alert_id('trigger', tid, f"hold:{x.get('fire_n')}:{today}")   # '확인되면 다시 알려 드립니다'라고 했으니 다시 맞으면 새로 알림
                x['state'] = AG.NEED
                x['check_why'] = check_why(v)
                st = AG.NEED
            if st == AG.NEED:
                if not px_stale(x.get('target'), q, t.date()):
                    x['measure'] = measure(x.get('cond'), x.get('target'), q) or x.get('measure')
                x['checked'], x['stage'], x['say_now'] = B.stamp(t), 'watch', x['check_why']
                if v['ok'] is None and not v.get('late') and any(r['ok'] is None and not CC._free(r) for r in v['rows']):
                    blind.append(tid)
                if not (v['ok'] is True and OPEN):
                    return
                if LOG_ is None and x.get('told_hold'):   # 보낸 기록을 이번에 못 읽음 — '다시 알려 드립니다'라고 했는지 모르니 다음 회차에 정함
                    return
                if x.get('fire_id') and (not x.get('told_hold') or x['told_hold'] is not True and x['told_hold'] not in SENT or B.acked(x, ack)):   # 그 안내가 실제로 나간 적이 없으면(자료를 한 번 못 읽은 것) 새 번호로 또 말하지 않음. 이미 알린 할 일이 다시 확인됨 — 새로 알리지 않고 이어 감(같은 말을 두 번 하지 않게)
                    x['state'] = st = '발동'
                    x.pop('told_hold', None)
                    x.pop('check_why', None)
                else:
                    x['state'] = st = '대기'   # 이제 다 확인됨 — 아래에서 정식으로 발동
                    for k in ('told_hold', 'fire_id', 'repeated', 'acked'):
                        x.pop(k, None)
        if st in ('대기', GATED):   # 대세로 쉬는 동안에도 풀림은 봄(12/22 네온 7차). 확정 자료로만 — 장중에 잠깐 닿은 것으로 손절 선이 사라지지 않게
            x.pop('hand_rel', None)
            if rl and rl['ok'] is True and CC.HAND and not CC.expired(x, F) and (CC.released(x, F, sure=True) or {}).get('ok') is not True:
                x['hand_rel'] = today   # 닫지 않고 기다림. verify의 풀림 줄이 '아님'이라 그 사이 매매 글은 나가지 않음
                hand_rel.add(tid)
            elif rl and rl['ok'] is True and not CC.expired(x, F):
                x.update(state='해제', closed_at=B.stamp(t), closed_why=str(rl.get('now') or '')[:200])
                return
        if st in ('대기', GATED, '발동'):   # 12/18 JUDGE 17절 — 대세와 어긋난 트리거는 쉬게(알림 없음), 닿으면 재료 큐에만
            g = gate_ok(x, STANCE)
            if g is False:
                if st == '발동':   # 12/18 수신기 판정 0943-0950 ③ — 이미 발동한 것도 문 밖이면 쉼(다시 알림 멈춤, 발동 기록은 gated_from에)
                    x['gated_from'] = {'state': '발동', 'fired_at': x.get('fired_at'), 'at': B.stamp(t)}
                if st in ('대기', '발동'):
                    x.update(state=GATED, gate_why=f"지금 대세 {STANCE.get('direction')}({STANCE.get('day')}) — 이 트리거는 {', '.join(map(str, gate_list(x)))}에서만")
                hit_g, now_g = check(x.get('cond'), x.get('target'), q)
                if hit_g and x.get('gate_hit_day') != today:
                    x['gate_hit_day'] = today
                    if not dry:
                        B.append_jsonl(os.path.join(L, 'wealth', 'stance', 'queue.jsonl'),
                                       {'at': B.stamp(t), 'trigger': tid, 'target': x.get('target'), 'now': now_g,
                                        'stance': STANCE.get('direction'), 'gate': gate_list(x)})
                    gated.append(tid)
                return
            if st == GATED:
                x['state'] = st = '대기'
                x.pop('gate_why', None)
        if st == '대기':
            if set(CC.accounts_of(x)) & STALE_:
                x['port_stale'] = PORT_NOTE
            else:
                x.pop('port_stale', None)
            if CC.expired(x, F):
                x.update(state='만료', closed_at=B.stamp(t))
                return
            sd_ = px_stale(x.get('target'), q, t.date())
            if sd_:
                x['stale_px'] = sd_
                x['checked'] = B.stamp(t)
                stale.append(tid)
                return   # 묵은 시세로 발동·가까워짐을 판정하지 않는다(경보는 아래 한 번)
            x.pop('stale_px', None)
            v = look(x)
            now_s = ' · '.join(str(r['now']) for r in v['rows'][:len(x.get('verify') or [])] if r.get('now'))[:160]
            line, line_s = check(x.get('cond'), x.get('target'), q)   # 화면용 선 — 알림을 정하지 않음
            now_s = now_s or line_s
            hit = v['ok'] is True or (v['ok'] is None and (bool(line) or closes_met(x, v)))
            if v['ok'] is None and not v.get('late') and not hit and x.get('verify') and not any(r['ok'] is False for r in v['rows']) and not CC.only_first_wait(v['rows']):
                blind.append(tid)
            m = measure(x.get('cond'), x.get('target'), q)
            x['measure'] = m
            x['distance'] = m.get('dist_pct') if m.get('kind') == 'price' else None
            x['checked'] = B.stamp(t)
            st_, d_ = stage_of(x, m)
            x['stage'], x['say_now'] = st_, say_of(x, m, st_, d_)
            if not hit:
                # 12/15 석스님 "텔레그램 알림은 미리 주지 말고 기준선에 오면 연락" — 가까워짐은 화면 표시(near_at)만, 알림 줄·편지 없음
                if is_near(m):
                    if x.get('near_day') != today:
                        x['near_day'] = today
                        near.append(tid)
                    x['near_at'] = x.get('near_at') or B.stamp(t)
                elif x.get('near_at') and (m.get('dist_pct') is None or abs(m['dist_pct']) >= FAR_PCT):
                    x.pop('near_at', None)
                return
            alt_ = [z for r in v['rows'] if r['ok'] is None for z in CC._unk(r)]
            if v['ok'] is None and alt_ and all(CC.ALT_WAIT in str(z['now']) for z in alt_):   # 둘째 원천의 종가만 기다림(아침 8시쯤) — 곧 가려지니 '아직 사고팔지 마세요'를 먼저 보내지 않음. 늦으면 ALT_MISS가 되어 알림
                x['say_now'] = check_why(v)
                return
            fire_n = int(x.get('fire_n') or 0) + 1   # 울림 번호 — 풀렸다 다시 맞으면 새 번호라 새 알림(12/22, 전에는 같은 id라 조용히 버려짐)
            x.update(state='발동', fired_at=B.stamp(t), fired_value=now_s)
            rid = B.alert_id('trigger', tid, f"fire:{fire_n}:{sess_of(x, F)}:{CC.act_sig(x)}")   # 할 일이 바뀌면 다른 알림
            lv = {'high': 'strong'}.get(x.get('level'), x.get('level') or 'strong')
            rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'trig:{tid}',
                   'trigger': tid, 'name': str(x.get('target') or ''), 'level': lv, 'loud': lv == 'strong', 'title': f'걸어 둔 트리거 발동 — {x.get("target")}',
                   'push': T.text(f'{x.get("target")} {now_s} — 미리 걸어 둔 조건에 닿음', x.get('basis') or '',
                                  '', '{do}', x.get('if_not') or '정해 둔 행동을 미루면 그 구간의 기회·방어를 놓친다'),
                   'url': f'/wealth/#trigger={tid}'}
            fs = fire_stage(x, m, F)
            if fs is None and v['ok'] is True:   # 지나친 때의 말이 따로 있는데 지나쳤는지 못 잼
                v = {**v, 'ok': None, 'late': False, 'left': ['선을 얼마나 지나쳤는지 — 시세 자료가 부족해 계산 못 함'], 'safe': ['선을 얼마나 지나쳤는지 — 시세 자료가 부족해 계산 못 함']}
                blind.append(tid)
            st2, d2, ms = fs or ('hit', 0.0, m)   # 발동 = 닿음(지표·EPS 조건 포함)
            if v['ok'] is not True or not OPEN:   # 확인 안 된 닿음 — 중립 문구로 한 번만, 매수·매도 문구는 held 칸에
                x.update(state=AG.NEED, stage='watch', check_why=check_why(v))
                x['say_now'] = x['check_why']
                rec['push'] = rec['push'].replace('{do}', x.get('action') or '')
                rec['tg'] = fire_tg(x, m, now_s, ma_rec(MAL, x))
                rec['left'] = v.get('safe') or []
                if tid in stuck:   # '확인이 끝나면 다시 알려 드립니다'를 지킬 수 없음 — 휴대폰 대신 판단 쪽에
                    stuck[tid] = True
                elif x.get('level') != 'low' and not dry:
                    B.queue_alert(L, {**AG.neutral(rec), 'id': B.alert_id('trigger', tid, f'need:{today}')})   # 진짜 울림과 다른 번호
                need.append(tid)
                return
            x['fire_n'], x['unsent'] = fire_n, False   # 나간 것이 보이면 지움 — 울린 직후 서버가 며칠 멈춰도 못 나간 것을 앎
            rec['sigs'] = {tid: CC.act_sig(x)}
            rec['verified'] = {'at': v['at'], 'rows': x['checks']}
            x.pop('fire_group', None)
            x.pop('check_why', None)   # '확인 필요'였다가 울린 장에 옛 이유가 남지 않게
            x['fire_sig'], x['fired_ts'] = CC.act_sig(x), t.isoformat(timespec='seconds')
            x['verified'], x['fire_id'], x['hold_sig'] = v['at'], rid, hold_sig(F, x)
            x['stage'], x['say_now'] = st2, say_of(x, ms, st2, d2)   # 글의 숫자는 단계를 정한 그 값으로(확정 종가·지금 값이 섞이지 않게)
            x.pop('fired_say', None)
            if rest_at(x, st2):   # 처음에 '지나침' 말로 울린 것은 값이 되돌아와도 '하라'로 바뀌지 않음(12/22 네온 5차)
                x['fired_say'] = x['say_now']
            rec['do'] = do_of(x, st2)
            if rest_at(x, st2):
                rec['push'] = T.text(f'{x.get("target")} {now_s} — 걸어 둔 선을 이미 지나침', '', '', '{do}', '')
            rec['push'] = rec['push'].replace('{do}', rec['do'])
            rec['tg'] = fire_tg(x, m, now_s, ma_rec(MAL, x))
            if (x.get('told') or {}).get('sig') == x['fire_sig'] and not x.get('fired_say'):
                same = (SAME_MAYBE if x['told'].get('maybe') else SAME_NOTE).format(_md(x['told']['at']))
                rec['push'], rec['tg'] = f"{same} · {rec['push']}", f"{same}\n{rec['tg']}"
            if x.get('port_stale'):
                rec['push'] = PORT_NOTE + ' · ' + rec['push']
                if rec.get('tg'):
                    rec['tg'] = PORT_NOTE + '\n' + rec['tg']
            with_rule(rec, x, RULE_)
            pend.append((x, rec))   # 12/18 — 같은 축은 아래에서 묶어 한 번(K10)·반대 방향이면 충돌(K1)
        elif st == '보류':   # 12/18 새 상태 — 알림 없음. 다시 볼 조건(rearm)에 닿으면 실행이 아니라 새 판단 일감 한 번
            rc = x.get('rearm')
            if (isinstance(rc, dict) and rc.get('type') not in (None, 'manual', 'event') and x.get('rearm_hit') is None
                    and not px_stale(x.get('target'), q, t.date())):   # 묵은 시세로 한 번 찍히면 다시 안 보므로 신선할 때만
                hit_r, _ = check(rc, x.get('target'), q)
                if hit_r:
                    x['rearm_hit'] = B.stamp(t)
                    rearm.append(tid)
        elif st == '발동':
            if not px_stale(x.get('target'), q, t.date()):   # 발동 뒤에도 지금 값·단계 말을 새로(지나침·되돌아옴)
                m = measure(x.get('cond'), x.get('target'), q)
                if m:
                    x['measure'] = m
                    st2, d2 = stage_of(x, m)
                    if st2 not in ('back', 'past'):
                        st2, d2, m = fire_stage(x, m, F) or ('past', 0.0, m)   # 글의 숫자도 단계를 정한 그 값으로
                    x['stage'], x['say_now'] = ('past', x['fired_say']) if x.get('fired_say') else (st2, say_of(x, m, st2, d2))
                    x['checked'] = B.stamp(t)
                    if x.get('fire_id') in SENT:
                        x.pop('unsent', None)
                    elif LOG_ is not None and x.get('fire_id') and str(x.get('fired_at') or '')[:16] > (t - dt.timedelta(days=3)).isoformat()[:16]:   # 보낸 기록이 정리되기 전에만 '못 나감'으로 봄
                        x['unsent'] = True if x['stage'] == 'back' and not x.get('fired_say') else x.get('unsent') or False
                    # 휴대폰에 나가기도 전에 선을 지나쳐 할 말이 달라졌거나, 되돌아와 못 나간 채로 다시 닿았거나, 못 나간 채 너무 오래됨(문이 묵은 글을 막음) — 옛 글은 거두고 다음 회차에 지금 말로 다시 울림
                    if LOG_ is not None and 'unsent' in x and (moved(x) or x['unsent'] and x['stage'] != 'back' or st2 != 'back' and x.get('level') != 'low' and str(x.get('fired_ts') or '9')[:16] < (t - dt.timedelta(hours=AG.FRESH_H - 6)).isoformat()[:16]) and not B.acked(x, ack):
                        x['state'] = '대기'
                        for k in ('fire_id', 'fire_group', 'fire_sig', 'hold_sig', 'repeated', 'verified', 'acked', 'unsent'):
                            x.pop(k, None)
                        return
            if set(CC.accounts_of(x)) & STALE_:   # 아스트라 2차 1: 발동 뒤 포트가 바뀌어도 다시 알림에 '먼저 확인'
                x['port_stale'] = PORT_NOTE
            else:
                x.pop('port_stale', None)
            if B.acked(x, ack):
                if not x.get('acked'):
                    x['acked'] = B.stamp(t)
                return
            try:
                f0 = dt.date.fromisoformat(str(x.get('fired_at'))[:10])
            except ValueError:   # 손으로 '발동'만 적은 항목(페이블 2차 7) — 오늘 발동으로 채움
                x['fired_at'] = B.stamp(t)
                f0 = t.date()
            n = (t.date() - f0).days
            if x.get('stage') == 'back':
                return   # 지금은 선 밖으로 되돌아옴 — 화면은 '다시 닿을 때'인데 휴대폰만 지금 하라고 하지 않게 이 회차는 쉼
            if 1 <= n <= REPEAT_DAYS and x.get('repeated', {}).get(today) is None and t.hour >= 9 and x.get('level') != 'low':   # 납입 안내(low)는 다시 알림 없음
                rid = B.alert_id('trigger', tid, f'again:{today}')
                rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'trig:{tid}',
                       'sigs': {tid: CC.act_sig(x)}, 'verified': {'at': B.stamp(t), 'rows': x.get('checks') or []},   # 위에서 이번 회차에 다시 확인함
                       'trigger': tid, 'name': str(x.get('target') or ''), 'level': x.get('level') or 'strong', 'loud': False,
                       'title': f'다시 알림({n}/{REPEAT_DAYS}) — 걸어 둔 트리거 {x.get("target")}',
                       'push': f'{x.get("fired_at", "")[:10]}에 발동한 트리거를 아직 확인 안 하셨어요 · 할 일: {do_of(x, x.get("stage"))} · 앱에서 \'확인\'을 누르면 멈춤',
                       'url': f'/wealth/#trigger={tid}'}
                if x.get('port_stale'):
                    rec['push'] = PORT_NOTE + ' · ' + rec['push']
                again.append((x, with_rule(rec, x, RULE_)))
    broken = []
    for x in trs:   # 한 장이 틀린 모양이어도 다른 장은 멈추지 않게 — 그 장만 손대기 전으로 되돌리고 '모름'(12/22 페이블)
        if isinstance(x, dict):
            x.pop('broken', None)
            if not isinstance(x.get('repeated', {}), dict):
                x.pop('repeated')
        snap = copy.deepcopy(x)
        try:
            step(x)
        except Exception as e:  # noqa: BLE001
            for zs in (pend, cooled, unsure, again):
                zs[:] = [z for z in zs if z[0] is not x]
            x.clear()
            x.update(snap)
            x['broken'] = B.stamp(t)   # 되돌린 옛 '발동·닿음'으로 옛 문구가 나가지 않게 — 보내는 문이 봄
            x['unmeasurable'] = f'조건을 읽다가 오류({type(e).__name__}) — 판단 쪽이 형식을 고침(JUDGE.md 9절)'
            x['checks'] = [{'text': '조건 읽기', 'ok': None, 'now': f'못 읽음({type(e).__name__})', 'asof': None}]
            broken.append(str(x.get('id') or '?'))
    if broken and not dry:   # 공개 편지엔 수만
        B.task_file(hub, 'hq', f'wealth-트리거오류-{t:%m%d}', f"""# 자산관리사 트리거 — 읽다가 오류 난 것 {len(broken)}개 ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보
- 그 건만 건너뛰고 나머지는 정상으로 봤다. 장부 triggers.json의 `unmeasurable` 칸에 오류 이름이 있다.
- 할 일: 판단 쪽(B)이 그 건의 형식을 고친다(`judge_lint.py triggers`).

## 막힌 것
없음
""", t)
    group_fires(L, hub, trs, pend, t, today, fired, loud, clash, dry)
    for note, xs in (('cool', cooled), ('hold', unsure)):   # 이미 알린 할 일이 풀렸거나 모르게 됨 — 아직 안 했으면 하지 않게 한 번
        for x, v in xs:
            rec = AG.neutral({'id': B.alert_id('trigger', str(x.get('id')), f"{note}:{x.get('fire_n')}:{today}"), 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger',
                              'target': f"trig:{x.get('id')}", 'trigger': x.get('id'), 'name': str(x.get('target') or ''), 'note': note, 'left': v.get('safe') or [], 'url': f"/wealth/#trigger={x.get('id')}"})
            if x.get('level') != 'low' and not dry:
                B.queue_alert(L, rec)
    if blind and not dry:   # 자료가 비어 아예 못 재는 트리거 — 조용히 두지 않음(공개 편지엔 수만)
        B.task_file(hub, 'hq', f'wealth-트리거자료빔-{t:%m%d}', f"""# 자산관리사 트리거 — 자료가 비어 확인 못 한 것 {len(blind)}개 ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보
- 장부 triggers.json의 checks 칸에 '모름'으로 남은 이유가 있다(시세 풀·이익 추정·금리 자료·판단 날짜). 하나라도 모르면 매수·매도 알림은 나가지 않는다.
- 할 일: 자료 문제면 그 수집 작업을, 조건 형식 문제면 판단 쪽(B)이 verify를 고친다.

## 막힌 것
없음
""", t)
    for x, rec in again:   # 다시 알림은 묶음·보류·충돌을 정한 뒤 — 이번 회차에 보류로 바뀐 사자를 다시 알리지 않게
        if str(x.get('state') or '') != '발동':
            continue
        if not dry and B.queue_alert(L, rec):
            repeat.append(rec['id'])
        x.setdefault('repeated', {})[today] = rec['id']
    new = CC.to_read(trs, F)
    if new and not dry:   # 걸어 둔 뒤 미리 맞춰 봄 — 닿은 뒤에 읽으면 늦음
        B.task_file(hub, 'b', f"wealth-글맞춤-{today}-{B.alert_id('read', ','.join(map(CC.read_sig, new)), today)[:6]}", f"""# 자산관리사 — 할 일 글과 조건을 맞춰 볼 트리거 {len(new)}개 ({t:%Y-%m-%d})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: b · 급함: 즉시 · 실행: B만
- 할 때: 바로
- 모델: top
- 이유: 글은 '사흘 연속'인데 조건은 이틀인 것처럼 둘이 어긋나면 틀린 매매 글이 나간다. 그래서 그 장을 쓴 쪽이 아닌 자리가 읽어 본 장만 서버가 매매 글을 낸다. 읽기 전에 조건에 닿으면 '아직 사고팔지 마세요'만 나간다.
- 할 일: `python3 core/wealth/trigger_read.py list --ledger <비공개 장부>`로 안 읽은 장을 보고, 한 장씩 `show <id>`로 할 일 글과 조건을 읽는다. 계좌·종목·사고파는 방향·가격·방향(이상·이하)·며칠 연속·기한·대세·수량(지금 보유와 맞는지)이 모두 같은 뜻이면 `ok <id> --by <읽은 자리>`. 하나라도 다르면 `ok`를 하지 말고 협의체(Fable 최종)로 장을 고쳐 다시 건다. 한꺼번에 찍지 않는다. 끝나면 장부 main에 올린다.

## 막힌 것
없음
""", t)
    if (hand_ask or hand_rel) and not dry:   # 공개 편지엔 수만. 하루 한 장
        B.task_file(hub, 'b', f"wealth-협의체확인-{today}-{B.alert_id('hand', ','.join(sorted(hand_ask | hand_rel)), today)[:6]}", f"""# 자산관리사 — 협의체가 확인할 트리거 {len(hand_ask | hand_rel)}개 ({t:%Y-%m-%d})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: b · 급함: 즉시 · 실행: B만
- 할 때: 바로
- 모델: top
- 이유: 약속이 다 맞은 것으로 나온 장 {len(hand_ask)}개, 풀림에 닿은 것으로 나온 장 {len(hand_rel)}개. 이동평균·고점·비중·지수·이익 추정이 든 장은 틀린 자료 하나로 답이 바뀔 수 있어, 코드가 매매 글을 내지도 닫지도 않고 협의체가 정한다.
- 할 일: 비공개 장부 wealth/triggers.json의 `hand_ask`나 `hand_rel`이 {today}인 장마다 JUDGE.md 9절대로 협의체(Fable 최종, 아스트라 필수)로 다시 판단한다. 약속·풀림과 화면용 선의 이동평균·고점·비중·지수는 다른 원천의 일봉으로 다시 셈하고, 이익 추정(rev·eps·eps_cut)은 야후가 아닌 원천으로 이어진 두 수집 날짜의 값을 본다. 판단한 뒤 풀림에 닿은 적이 있는지까지 확인한다. 풀림이 진짜면 그 장을 '해제'로 닫는다. 약속이 맞고 풀림에 안 닿았으면 그 장을 '대체됨'으로 닫고 새 판단을 낸다. 이어서 기다릴 조건은 정한 가격의 종가로 적은 새 장으로 건다(확인한 값·날짜·원천은 `basis`에). 어긋나거나 못 찾으면 그대로 두고 `hand_note`에 이유 한 줄.

## 막힌 것
없음
""", t)
    if stuck and not dry:   # 선에 닿은 것이 있으면 그날, 아니면 한 주에 한 번. 공개 편지엔 수만
        hot = sum(stuck.values())
        B.task_file(hub, 'b', f"wealth-다시판단-{t:%m%d}-닿음" if hot else f"wealth-다시판단-{'-'.join(map(str, t.isocalendar()[:2]))}주", f"""# 자산관리사 — 다시 판단해야 발동할 수 있는 트리거 {len(stuck)}개 ({t:%Y-%m-%d})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: b · 급함: {'즉시' if hot else '다음 정기'} · 실행: B만
- 할 때: 바로
- 모델: judge
- 이유: 계좌·판단 날짜가 안 적혔거나, 화면용 선을 코드가 계산하지 못하거나, 같은 종목에 더 새 판단이 있거나, 글과 verify가 어긋나 조건이 다 맞아도 휴대폰 알림이 나가지 않는다. 오늘 선에 닿은 것 {hot}개.
- 할 일: 비공개 장부 wealth/triggers.json의 `stuck` 칸이 있는 건을 협의체로 다시 본다. 아직 맞는 판단이면 형식을 고치고 confirmed_at을 적고, 아니면 state를 '대체됨'으로 닫는다. `judge_lint.py triggers` 막음 0.

## 막힌 것
없음
""", t)
    if rearm and not dry:   # 보류 트리거의 다시 볼 조건 — 공개 편지엔 수만
        B.task_file(hub, 'b', f"wealth-보류재검토-{t:%m%d}-{B.alert_id('rearm', ','.join(sorted(rearm)), today)[:6]}", f"""# 자산관리사 — 보류한 트리거 {len(rearm)}개가 다시 볼 조건에 닿음 ({t:%Y-%m-%d})
- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: b · 급함: 다음 정기 · 실행: B만
- 할 때: 바로
- 모델: judge
- 할 일: 비공개 장부 wealth/triggers.json에서 `rearm_hit`가 오늘인 '보류' 트리거를 협의체로 새로 판단한다(바로 실행하지 않음 — JUDGE.md 9절 '보류'). 결정대로 state를 대기·해제로 바꾸고 `judge_lint.py triggers` 막음 0.

## 막힌 것
없음
""", t)
    if loud and not dry:
        B.hq_action_letter(hub, loud, 'trigger_watch', t)
    if stale and not dry:
        B.task_file(hub, 'hq', f'wealth-트리거시세묵음-{t:%m%d}', f"""# 자산관리사 트리거 감시 — 시세 오래됨 ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버 wealth-trigger-watch(자동, core/wealth/trigger_watch.py) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보
- 걸어 둔 트리거 {len(stale)}개의 대상 시세(공동 시세 풀 일봉)가 {STALE_DAYS}일 넘게 갱신되지 않아 발동·가까워짐 판정을 멈춤(종목은 장부 triggers.json stale_px 칸).
- 할 일: prices-daily·prices-kr 마지막 실행·실패를 보고 다시 돌린다. 시세가 들어오면 다음 회차에 저절로 다시 판정.

## 막힌 것
없음
""", t)
    wrote = False
    now_file = read_triggers(L) if not dry else None
    if not dry and now_file is None:   # 저장 직전에 못 읽음 — 빈 목록과 합쳐 전부 지우지 않게 이번엔 안 씀(같은 울림은 번호가 같아 다시 쌓이지 않음)
        print('걸어 둔 트리거: 저장 직전에 파일을 못 읽음 — 쓰지 않음', file=sys.stderr)
        B.alarm(hub, 'wealth-트리거파일깨짐', '걸어 둔 트리거 파일(triggers.json)을 못 읽음', '다음 회차에도 같으면 비공개 장부 git 기록에서 마지막 정상 버전으로 되돌린다.', t)
    elif not dry:
        j2, fresh = now_file   # 그 사이 판단 쪽이 바꿨으면 id 기준으로 합침(덮어써 잃지 않게)
        if _key(fresh) != _key(loaded):
            trs = merge_triggers(loaded, trs, fresh)
            j = j2 if isinstance(j2, dict) else j
            print('걸어 둔 트리거: 감시 중 파일이 바뀜 — id 기준 병합')
        try:
            last_w = dt.datetime.fromisoformat(str((j2 if isinstance(j2, dict) else {}).get('watched') or ''))
            age = (t - last_w).total_seconds() / 60
        except (ValueError, TypeError):
            age = 1e9
        if _stable(trs) != _stable(fresh or []) or age >= WRITE_EVERY_MIN or fired or repeat:
            if isinstance(j, dict):
                j['triggers'] = trs
                j['watched'] = B.stamp(t)
            else:
                j = {'triggers': trs, 'watched': B.stamp(t)}
            B.write(os.path.join(L, 'wealth', 'triggers.json'), j, mode=0o644)
            wrote = True
        write_live_syms(L, hub, trs)
    print(f'걸어 둔 트리거: {len(trs)}개 · 발동 {len(fired)} · 확인 필요 {len(need)} · 충돌 {len(clash)} · 보류 재검토 {len(rearm)} · 가까워짐 {len(near)}(화면만) · 다시 알림 {len(repeat)} · 시세 묵음 {len(stale)} · 대세 대기 닿음 {len(gated)}(재료 큐만)'
          f" · 장중 값 {len((q or {}).get('live') or ())} · 장부 {'씀' if wrote else '그대로(시세 칸만 바뀜)'}(이름 안 찍음)")
    if not dry:
        mark_seen(t)
    return {'fired': fired, 'repeat': repeat, 'near': near, 'stale': stale, 'wrote': wrote, 'clash': clash, 'rearm': rearm, 'gated': gated, 'need': need, 'cooled': [x.get('id') for x, _ in cooled]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'fresh'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--data', default='/srv/seoks/state/radar-data')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'fresh':   # skip_if: 끝 코드 0이면 '이미 됨' — 새 시세가 없을 때 0
        sys.exit(1 if fresh(os.path.abspath(a.hub)) else 0)
    run(os.path.abspath(a.ledger), os.path.abspath(a.hub), a.data, a.dry)


if __name__ == '__main__':
    main()
