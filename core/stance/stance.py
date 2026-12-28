#!/usr/bin/env python3
"""대세 협의체 — 시장 방향을 먼저 정하고 행동 요령은 그 아래 (JUDGE.md 17절, 석스님 12/18 05:03·05:07·05:08).

"시장 지수가 2.5% 넘게 오르거나 내리는 날은 협의체가 자동 구성되고.. 전체 방향 설정이 필요한듯.. 그 이후 세부 행동 요령들이
 정해지면 좋겠어.. 그 행동요령이 코드화 되어 자동알림이 와야 하는데.. 대세, 방향성 정할 때는 그 동안 모아둔 자료와 새롭게
 추가된 자료 바탕으로 센티, 펀더, 매크로 다 고려해야지" · "실적레이더도 같이 봐"

  python3 core/stance/stance.py check   [--hub H] [--day YYYY-MM-DD] [--force 까닭] [--dry]   # 열지 정함 → 열면 dossier+ask까지
  python3 core/stance/stance.py dossier [--hub H] [--day D] [--dry]                            # 재료 묶음만(시험·손으로)
  python3 core/stance/stance.py ask     [--hub H] [--day D] [--dry]                            # 세 자리 요청(req)
  python3 core/stance/stance.py decide  [--hub H] [--day D] [--now] [--dry]                    # 마감 뒤 → B inbox Fable(top) 일감
  python3 core/stance/stance.py apply   [--hub H] [--ledger L] [--day D] [--dry]               # 결정 생기면 → Opus 반영 일감·대세 카드
  python3 core/stance/stance.py tick    [--hub H] [--ledger L] [--only check|decide|apply] [--dry]  # 서버가 자주 — 위 순서를 알아서
  python3 core/stance/stance.py watch   [--hub H] [--dry]                                     # 08:20 뒤 '열 조건인데 안 열림'이면 hq 텔레그램 한 줄(끝 0 = 놓침)
  python3 core/stance/stance.py card    --ledger L --day D [--dry]                            # 대세 카드 손으로 다시 쌓기
  python3 core/stance/stance.py lint    [--day D]                                             # current.json 모양 점검(0 = 좋음)
  python3 core/stance/stance.py selftest

공개 허브 core/stance/ (보유·계좌·비중 없음 — 공개 재료와 시장 판단만):
  current.json            지금 대세 {day, at, by, phase, direction, conf, why{fund,senti,macro,all}, valid_until,
                          invalid_if[{what, op, value, text}], confirm_if[...], alarm, next}
  log/<날짜>.json          그날 결정(Fable이 current.json과 같이 씀)
  open/<날짜>.json         협의체 기록 — 왜 열었나·요청 id·마감·결정 시각·반영 여부
  dossier/<날짜>.json·.md  재료 묶음(펀더=실적 레이더 중심·센티·매크로·시장 내부·우리 해석)
  wait/<날짜>.json         풀 대기 기록(지수 종가가 풀에 없던 회차 시각·놓침 알림 시각 — 12/18 시각고침)
  seats/<날짜>.json        자리 의견 모음(아스트라·네온·뮤즈, 없으면 '불참')
비공개 장부(seoks-ledger) wealth/stance/<날짜>/ : todo.json(계좌별 할 일 표 — Opus 반영 일감이 씀) · card.json(보낸 카드 기록)
  · words.json(글 카드와 리포트 카드의 요지. 공개 재료에는 수와 방향만)
  · wealth/stance/queue.jsonl(대세와 어긋나 쉬는 트리거가 닿은 기록 — 다음 협의체 재료, trigger_watch.py가 씀).
표준 라이브러리만. 시세는 공동 풀(core/data/prices.py), 매크로 장부(core/data/ledger.py) — 새로 모으지 않는다.
"""
import datetime as dt
import glob
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB0 = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))

BIG = 2.5            # 지수 큰 날 ±%
EARN_MOVE = 7.0      # 실적 큰 날 — 시간외(또는 다음 날) ±%
EARN_GUIDE = 5.0     # 다음 분기 안내 vs 컨센서스 ±%
TIER1_TOP = 15       # 레이더 1등급 = 시총 15위 안 + AI 체인 핵심
AI_CORE = ('NVDA', 'AVGO', 'TSM', 'MU', 'AMD', 'ASML', 'AMAT', 'LRCX', 'KLAC', 'ANET', 'ORCL', 'MSFT', 'AMZN', 'GOOGL', 'META',
           'VRT', 'CEG', 'SMCI', 'DELL', 'CRWV', 'MRVL')
ASK_MIN = 55         # 요청 뒤 결정까지(분) — 자리가 비면 '불참'으로 진행
EARN_DECIDE = (7, 50)   # 실적 큰 날(1등급 장 뒤 발표가 낀 날)은 콜 풀이를 기다려 07:50(12/18 0512 일감 3)
CARD_WAIT_MIN = 40   # 결정 뒤 Opus 계좌별 표를 기다리는 시간 — 지나면 표 없이 대세 카드 먼저
PHASES = ('바닥', '상승 초입', '상승', '과열', '꼭지', '하락 초입', '하락', '중간(반등/조정)')
DIRS = ('공격', '중립', '수비')
REGIMES = ('up', 'top', 'down', 'deadcat', 'hold', 'bottom')   # 시장국면 앱의 이름표(core/regime/engine.py LABEL)
FRAME = {'phase': '|'.join(PHASES), 'direction': '|'.join(DIRS), 'conf': '확신 % (0~100 정수)',
         'why': {'fund': '펀더(실적 레이더) 한 줄', 'senti': '센티 한 줄', 'macro': '매크로 한 줄'},
         'invalid_if': [{'what': 'SPY|QQQ|^GSPC|^NDX|vix|hy|fg|a50|dgs10', 'op': '<|>', 'value': '숫자', 'text': '쉬운 말 한 줄'}],
         'confirm_if': ['확인 조건 한 줄(예: 반등 4~7일째 +1.25%·거래량 증가)'],
         'alarm': "바닥이면 '겁내지 말고 사세요', 꼭지면 '너무 취하지 말고 파세요', 아니면 빈칸",
         '반론': '이 판단이 틀릴 가장 강한 까닭 한두 줄'}
SEATS = (('gpt', '아스트라', '반론', 'gpt-6.3-astra'), ('gemini', '네온', '매크로·과거 비슷한 국면', 'neon'),
         ('muse', '뮤즈', '센티·현장', None))
INDEXES = ('S&P500', '나스닥100')   # index_moves가 내는 칸
MEASURABLE = ('SPY', 'QQQ', '^GSPC', '^NDX', 'vix', '^vix', 'hy', 'fg', 'a50', 'dgs10', 'dgs2')   # invalid_if what — measure_now가 읽는 것
PROMPT_MAX = 60000   # 자리 요청 재료 글자 한도 — 넘으면 실적 카드부터 줄임(중간에서 자르지 않음)
REF_MAX = 30000      # 그 가운데 실적 참고(radar/latest.json)가 쓸 수 있는 몫
REQUIRED = ('gpt', 'gemini')   # 프로젝트 지침: Fable(최종 판단)·아스트라·네온이 반드시 앉음 — 평소 회차는 하나라도 빠지면 '잠정'(판단은 내되 확정·반영만 미룸).
#   12/24 13:42 석스님(급한 날 카드 답): "일단 남은 위원끼리 확정하고.. 향후 다른 ai의 의견을 받아서 전체 의견이 달라진다면 나한테 바로 알리고 수정한거 올리면 됨"
#   → 급한 날(±2.5%·무효 조건)은 남은 위원끼리 확정 + recheck(빠진 위원), 돌아온 회차에서 국면·방향이 달라지면 '[대세 고침]' 카드(텔레그램), 같으면 카드 없음
FABLE_FROM = '2026-12-24'   # 'Fable이 아니면 잠정' 규칙은 생긴 날(12/24) 기록부터. 그 앞 12/17·12/18(opus×2)은 확정된 그대로 둠(편지 20261225-1255 4번)
PENDING_DAYS = 14    # 다 못 본 결론(잠정·recheck)을 찾아 거슬러 보는 날 수 — 확정될 때까지 다음 회차가 다시 엶
STALE_H = 72         # 처음 잠정 뒤 이 시간이 지나거나 잠정이 2번 이어지면 전략실에 경보(시간만으로 확정하지는 않음)
SECTORS = ('XLK', 'SMH', 'XLC', 'XLY', 'XLF', 'XLI', 'XLE', 'XLV', 'XLP', 'XLU', 'XLB', 'XLRE')


# ───────────────────────── 바탕
def now():
    return dt.datetime.now(KST)


def stamp(t=None):
    return (t or now()).isoformat(timespec='minutes')


def load(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def sdir(hub, *p):
    return os.path.join(hub, 'core', 'stance', *p)


def _mods(hub):
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    import prices as P  # noqa
    try:
        import ledger as LG  # noqa
    except Exception:  # noqa: BLE001
        LG = None
    return P, LG


def pct(a, b):
    return None if a in (None, 0) or b is None else round((b / a - 1) * 100, 2)


def closes(P, syms, since, now_=None):
    """{sym: [(date, close, volume)]} — 풀에서(없으면 prices.py가 야후 직접)."""
    out = {}
    try:
        r = P.get_daily(list(syms), since=since, app='stance', now=now_)
    except Exception as e:  # noqa: BLE001
        print(f'시세 못 읽음: {type(e).__name__}', file=sys.stderr)
        return out
    for s, rows in r.items():
        out[s] = [(x['date'], x.get('close'), x.get('volume')) for x in rows if x.get('close') is not None]
    return out


# ───────────────────────── check — 열지 정함
def session_of(P, t):
    return P.last_us_session(t, grace_min=10)


def index_moves(P, day):
    """쉬는 날(27일 일요일처럼) 여는 회의는 마지막 거래일 종가를 씀 — date 칸에 그날이 남음."""
    while not P.us_open(day):
        day -= dt.timedelta(days=1)
    since = (day - dt.timedelta(days=20)).isoformat()
    c = closes(P, ['^GSPC', '^NDX', 'SPY', 'QQQ'], since)
    out = {}
    for name, a, b in (('S&P500', '^GSPC', 'SPY'), ('나스닥100', '^NDX', 'QQQ')):
        for sym in (a, b):
            rows = [x for x in c.get(sym, []) if x[0] <= day.isoformat()]
            if len(rows) >= 2 and rows[-1][0] == day.isoformat():
                out[name] = {'sym': sym, 'date': rows[-1][0], 'close': rows[-1][1], 'prev': rows[-2][1], 'chg': pct(rows[-2][1], rows[-1][1])}
                break
        out.setdefault(name, {'sym': a, 'date': None, 'chg': None, 'note': '그날 종가 없음(풀 미갱신)'})
    return out


def measure_now(hub, P, LG, what):
    """invalid_if·confirm 숫자 — 지금(마지막) 값."""
    w = str(what or '').strip()
    wl = w.lower()
    if wl in ('vix', '^vix'):
        b = load(os.path.join(hub, 'core', 'series', 'us_macro_board.json'), {}) or {}
        for c in b.get('cards') or []:
            v = ((c.get('extra') or {}).get('vix') or {}).get('value')
            if v is not None:
                return v
        w = '^VIX'
    if wl == 'fg':
        s = load(os.path.join(hub, 'core', 'series', 'us_sentiment.json'), {}) or {}
        d = s.get('data') or {}
        return d[max(d)].get('fg') if d else None
    if wl == 'a50':
        s = load(os.path.join(hub, 'core', 'series', 'us_breadth.json'), {}) or {}
        d = s.get('data') or {}
        return ((d[max(d)] or {}).get('spx') or {}).get('a50') if d else None
    if wl in ('hy', 'dgs10', 'dgs2'):
        sid = {'hy': 'fred:BAMLH0A0HYM2', 'dgs10': 'fred:DGS10', 'dgs2': 'fred:DGS2'}[wl]
        try:
            rows = (LG.get_series([sid]) if LG else {}).get(sid) or []
            return rows[-1]['value'] if rows else None
        except Exception:  # noqa: BLE001
            return None
    c = closes(P, [w], (now().date() - dt.timedelta(days=10)).isoformat())
    rows = c.get(w) or []
    return rows[-1][1] if rows else None


def invalid_hits(hub, P, LG, cur):
    hits = []
    for c in (cur or {}).get('invalid_if') or []:
        if not isinstance(c, dict) or c.get('value') in (None, '') or c.get('op') not in ('<', '>', '<=', '>='):
            continue
        try:
            v, lim = measure_now(hub, P, LG, c.get('what')), float(c['value'])
            v = None if v is None else float(v)
        except (TypeError, ValueError):
            continue
        if v is None:
            print(f"무효 조건 못 잼: {c.get('what')}", file=sys.stderr)   # 안 닿음과 구분
            continue
        ok = {'<': v < lim, '>': v > lim, '<=': v <= lim, '>=': v >= lim}[c['op']]
        if ok:
            hits.append({**c, 'now': v})
    return hits


def tier1(hub):
    s = set(AI_CORE)
    c = load(os.path.join(hub, 'core', 'data', 'companies', 'us_profile.json'), {}) or {}
    cols, rows = c.get('cols') or [], c.get('rows') or []
    if cols and rows and 'mcap' in cols and 't' in cols:
        i, it = cols.index('mcap'), cols.index('t')
        top = sorted((r for r in rows if isinstance(r, list) and len(r) > max(i, it) and isinstance(r[i], (int, float)) and r[i]), key=lambda r: -r[i])[:TIER1_TOP]
        s |= {r[it] for r in top}
    return s


def earn_rows(hub, day):
    """그 미국 세션에 발표한 1등급 — 장 뒤(amc)는 그날, 장 전(bmo)은 그날 아침."""
    e = load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    cols = e.get('cols') or []
    t1 = tier1(hub)
    out = []
    for r in e.get('rows') or []:
        x = dict(zip(cols, r))
        if x.get('date') == day.isoformat() and x.get('symbol') in t1:
            out.append(x)
    return out


def _has_lines(x):
    """요지 카드에 쓸 줄(공백 아닌 글)이 한 줄 이상 — 빈 카드가 '레이더 있음'이 되지 않게(두 번째 시각 12/20)."""
    ls = x.get('lines') if isinstance(x, dict) else None
    return isinstance(ls, list) and any(isinstance(l, str) and l.strip() for l in ls)


def handoff_card(it):
    """handoff.json 한 항목 → briefs.json 카드 모양(lines 5줄 안). 출처 '레이더 묶음'."""
    ar = {'up': '↑', 'down': '↓'}
    L = [x.strip() for x in (it.get('left') or [])[:2] if isinstance(x, str) and x.strip()]
    ch = [f"{ar.get(c.get('kind'), '·')}{c.get('text')}" for c in (it.get('changed') or [])[:3] if isinstance(c, dict) and c.get('text')]
    if ch:
        L.append('바뀐 것: ' + ' '.join(ch))
    g = [f"{x.get('item')} {x.get('value')}" + (f"({x['vs_prev']})" if x.get('vs_prev') else '') for x in (it.get('guide') or [])[:3]
         if isinstance(x, dict) and x.get('item') and x.get('value')]
    if g:
        L.append('다음 안내: ' + '; '.join(g))
    sv = [f"{x.get('item')} {x.get('verdict')}" for x in (it.get('said_vs_done') or [])[:2] if isinstance(x, dict) and x.get('verdict')]
    tail = (['약속 대비 ' + ', '.join(sv)] if sv else []) + (['경고 ' + '; '.join((it.get('warnings') or [])[:1])] if it.get('warnings') else [])
    if tail:
        L.append(' · '.join(tail))
    v = it.get('verdict') or {}
    return {'key': f"{it.get('t')}|{it.get('call_date')}", 'ticker': it.get('t'), 'ko': it.get('ko'), 'call_date': it.get('call_date'),
            'period': it.get('period'), 'node': '/'.join(x for x in (it.get('chain'), it.get('node')) if x) or None,
            'lines': L[:5], 'tag': v.get('label'), 'src': '레이더 묶음', 'made_at': it.get('made_at')}


def radar_cards(hub, since, until=None):
    """실적 레이더 공개 화면 자료 — 어닝콜 요지(briefs.json)·새로 들어온 분석(updates.json). until = 그 날 다음 날까지(장 뒤 발표 콜은 KST로 하루 뒤)."""
    b = load(os.path.join(hub, 'radar', 'briefs.json'), {}) or {}
    u = load(os.path.join(hub, 'radar', 'updates.json'), {}) or {}
    hi = until or '9999'
    cards = [x for x in (b.get('items') or []) if since <= str(x.get('call_date') or '') <= hi and _has_lines(x)]
    # briefs.json에 아직 없는 콜은 레이더 넘김 묶음(handoff.json)으로 채움 — 요지가 늦어도 대세 재료가 숫자 한 줄만 받지 않게(12/20 깊이 점검)
    got = {(x.get('ticker'), str(x.get('call_date') or '')) for x in cards}
    h = load(os.path.join(hub, 'radar', 'handoff.json'), {}) or {}
    for it in (h.get('items') or []) if isinstance(h, dict) else []:
        k = (it.get('t'), str(it.get('call_date') or ''))
        if k[0] and since <= k[1] <= hi and k not in got and (it.get('left') or it.get('changed') or it.get('guide')):
            hc = handoff_card(it)
            if _has_lines(hc):
                got.add(k)
                cards.append(hc)
    ev, seen = [], set()
    for x in u.get('events') or []:
        k = (x.get('t'), x.get('kind'), x.get('line'))
        if since <= str(x.get('call_date') or x.get('d') or '') <= hi and k not in seen:
            seen.add(k)
            ev.append(x)
    return cards, ev


def _day_move(rows, day):
    """일봉 rows에서 그날 종가의 전 거래일 대비 % — 그날 봉이 없으면 None."""
    rows = [x for x in rows or [] if x[0] <= day.isoformat()]
    return pct(rows[-2][1], rows[-1][1]) if len(rows) >= 2 and rows[-1][0] == day.isoformat() else None


def _prev_session(P, day):
    """그 앞 미국 거래일."""
    d = day - dt.timedelta(days=1)
    for _ in range(10):
        if P.us_open(d):
            return d
        d -= dt.timedelta(days=1)
    return d


def earn_big(hub, P, day, t):
    """실적 큰 날: 1등급 발표 반응 ±7% 또는 안내 vs 컨센서스 ±5%. 카드가 없으면 '레이더 대기'.
    반응 재는 법(두 번째 시각 052404, 12/18): 장 전(bmo)은 그날 종가 ÷ 전 거래일 종가, 장 뒤(amc)는 그날 종가 → 지금 시간외,
    그리고 앞 거래일 장 뒤 발표는 오늘 정규장 반응(그날 협의체가 이미 그 실적으로 열렸으면 뺌)."""
    rows = earn_rows(hub, day)
    try:
        pv = _prev_session(P, day)
        used = {x.get('t') for x in (opened(hub, pv.isoformat()) or {}).get('earn_big') or []}
        late = [dict(x, late=True) for x in earn_rows(hub, pv) if x.get('hour') == 'amc' and x['symbol'] not in used]
    except Exception:  # noqa: BLE001
        pv, late = None, []
    if not rows and not late:
        return [], []
    cards, ev = radar_cards(hub, day.isoformat(), (day + dt.timedelta(days=1)).isoformat())
    have = {x.get('ticker') for x in cards}   # 콜 요지 카드(briefs·handoff)만 — 숫자·판정 한 줄 이벤트는 '있음'으로 치지 않음
    cl = closes(P, sorted({x['symbol'] for x in rows + late}), (day - dt.timedelta(days=12)).isoformat())
    big, wait = [], []
    for x in rows + late:
        s = x['symbol']
        mv = None
        if x.get('late') or x.get('hour') == 'bmo':
            mv = _day_move(cl.get(s), day)
        else:
            try:
                qq = (P.get_quote([s], max_age_min=30, app='stance') or {}).get(s) or {}
                px = qq.get('price') or qq.get('last')
                base = [r for r in cl.get(s) or [] if r[0] == day.isoformat()]   # 발표 직전 종가(그날 봉)만 — 없으면 못 잼
                if px and base:
                    mv = pct(base[-1][1], px)
            except Exception:  # noqa: BLE001
                pass
        g = None if x.get('late') else guide_gap(hub, s, day)
        rec = {'t': s, 'hour': x.get('hour'), 'move': mv, 'guide_gap': g, 'radar': s in have}
        if x.get('late'):
            rec['reported'] = pv.isoformat()
        if (mv is not None and abs(mv) >= EARN_MOVE) or (g is not None and abs(g) >= EARN_GUIDE):
            big.append(rec)
        if s not in have and not x.get('late'):
            wait.append(rec)
    return big, wait


def guide_gap(hub, sym, day):
    """레이더 보도자료 숫자(press_numbers.json)의 다음 분기 매출 안내 vs 컨센서스(%) — 이번 발표(filed가 발표일 앞뒤 2일) 것만, 없으면 None."""
    pn = load(os.path.join(hub, 'core', 'radar', 'press_numbers.json'), {}) or {}
    try:
        x = (pn.get('by') or pn).get(sym) or {}
        if isinstance(x, dict) and x:
            last = x[max(x)] if all(isinstance(v, dict) for v in x.values()) else x
            if abs((dt.date.fromisoformat(str(last.get('filed'))[:10]) - day).days) > 2:
                return None   # 지난 분기 숫자를 오늘 발표로 잘못 쓰지 않게
            g, c = last.get('guide_rev_mid') or last.get('guide_rev'), last.get('cons_next_rev')
            if g and c:
                return pct(c, g)
    except Exception:  # noqa: BLE001
        pass
    return None


def opened(hub, day):
    return load(sdir(hub, 'open', f'{day}.json'))


def provisional_before(hub, day, same=False):
    """다 못 본 마지막 결정 — day 앞(same이면 그날도) PENDING_DAYS일 안의 가장 최근 결정이 잠정(provisional)이거나
    급한 날 확정하며 빠진 자리를 남긴 것(recheck)이면 그 결정(dict), 아니면 None. 확정될 때까지 매 회차가 다시 엶(기간이 지나도 풀리지 않게 넉넉히)."""
    d0 = dt.date.fromisoformat(day)
    for i in range(0 if same else 1, PENDING_DAYS + 1):
        lg = load(sdir(hub, 'log', f'{(d0 - dt.timedelta(days=i)).isoformat()}.json'))
        if isinstance(lg, dict):
            return lg if (lg.get('provisional') or lg.get('recheck')) else None
    return None


def provisional_run(hub, day):
    """day 앞으로 이어진 잠정 결정 수와 그 첫 날."""
    d0, n, first = dt.date.fromisoformat(day), 0, None
    for i in range(0, PENDING_DAYS + 1):
        lg = load(sdir(hub, 'log', f'{(d0 - dt.timedelta(days=i)).isoformat()}.json'))
        if not isinstance(lg, dict):
            continue
        if not lg.get('provisional'):
            break
        n, first = n + 1, lg.get('day')
    return n, first


def emergency(op):
    """급한 날(지수 ±BIG%·무효 조건 닿음) — 자리가 빠져도 남은 위원끼리 확정(12/24 석스님), 빠진 위원은 recheck로 남겨 돌아오면 다시 봄.
    무효 조건은 check가 남긴 논리값(inv_hit)으로 봄 — 옛 기록만 why 글로."""
    op = op or {}
    inv = op['inv_hit'] if 'inv_hit' in op else any(str(w).startswith('무효 조건') for w in op.get('why') or [])
    return _big(_today(op.get('moves'), op.get('day')) if op.get('day') else op.get('moves')) or bool(inv)


def _alarm(hub, name, what, todo, t):
    sys.path.insert(0, os.path.join(hub, 'core', 'wealth'))
    import wbase as B  # noqa
    return B.task_file(hub, 'hq', f'{name}-{t:%m%d}', f"""# 대세 협의체 — {what} ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버 core/stance/stance.py(자동) · 받는 곳: hq · 급함: 즉시 · 종류: 경보
- {what}.
- 할 일: {todo}

## 막힌 것
없음
""", t)


def _big(mv):
    """지수 큰 날인가 — 지수 두 칸만 봄(다른 항목이 섞여도 지수 급변으로 치지 않음)."""
    return any(isinstance(v, dict) and v.get('chg') is not None and abs(v['chg']) >= BIG for v in ((mv or {}).get(k) for k in INDEXES))


def _today(mv, day):
    return {k: v for k, v in (mv or {}).items() if not isinstance(v, dict) or v.get('date') in (None, str(day))}


def open_mode(hub, P, day, mv, inv, big):
    """'review'(어제 판단 유지/수정만)는 지수 큰 날이 이틀 연속일 때만 — 오늘 무효 조건·실적 큰 날이 있으면 늘 full(JUDGE 17절).
    직전 거래일은 그날 협의체 기록(open/<날짜>.json)의 moves로 봄. 기록이 없으면 full."""
    if inv or big or not _big(_today(mv, day)):
        return 'full'
    pday = _prev_session(P, day).isoformat()
    lg = load(sdir(hub, 'log', f'{pday}.json'))
    if not isinstance(lg, dict) or lg.get('day') != pday or bad_fields(lg):   # 어제 결정이 온전히 저장돼 있어야 '유지할지'를 물을 수 있음
        return 'full'
    return 'review' if _big((opened(hub, pday) or {}).get('moves')) else 'full'


def check(hub, t=None, day=None, force=None, dry=False, L=None):
    t = t or now()
    P, LG = _mods(hub)
    day = dt.date.fromisoformat(day) if day else session_of(P, t)
    if day > t.date():   # 12/27 재확정 작업이 prices-daily에 이어 12/25 08:19에 먼저 돌아, 이틀 뒤 회의가 빈 재료로 열렸던 일
        print(f'대세 협의체 {day}: 아직 오지 않은 날 — 열지 않음')
        return None
    if opened(hub, day.isoformat()) and not force:
        print(f'대세 협의체 {day}: 이미 열림')
        return None
    try:   # 자동 회차는 막 끝난 세션만(서머타임 05:10 회차가 전날 세션을 뒤늦게 여는 일 막기) — 토요일 정기는 금요일 세션
        age = (t - P.us_close_kst(day)).total_seconds() / 3600
    except Exception as e:  # noqa: BLE001
        print(f'마감 시각을 못 구함: {type(e).__name__} — 시간 제한 없이 봄', file=sys.stderr)
        age = 0
    # 30시간 예외는 토요일 07:00 뒤 정기(금요일 휴장 주의 목요일 세션)만 — 그 전 회차가 목요일 세션을 정기로 열지 않게
    if not force and age > (30 if t.weekday() == 5 and t.hour >= 7 else 8):
        print(f'대세 협의체 {day}: 지난 세션({age:.0f}시간 전 마감) — 열지 않음')
        return None
    mv = index_moves(P, day)
    if not force and all(v.get('chg') is None for v in mv.values()):
        # 풀 대기(12/18 시각고침): 그 세션 종가가 아직 풀에 없음 — '새 세션 없음'으로 끝내지 않고 기록 → 실행기가 15분 뒤 다시(retry)
        wp = sdir(hub, 'wait', f'{day}.json')
        w = load(wp, {}) or {'day': day.isoformat(), 'tries': []}
        w['tries'] = (w.get('tries') or [])[-20:] + [stamp(t)]
        w.update(state='풀 대기', note='지수 종가(^GSPC·^NDX·SPY·QQQ)가 아직 풀에 없음 — 15분 뒤 다시 봄')
        print(f'대세 협의체 {day}: 풀 대기 — 지수 종가 없음({len(w["tries"])}번째)')
        if not dry:
            write(wp, w)
        return {'day': day.isoformat(), 'wait': True}
    why = []
    for k, v in mv.items():
        if v.get('date') == day.isoformat() and v.get('chg') is not None and abs(v['chg']) >= BIG:   # 쉬는 날 회의에 실린 지난 종가로 '큰 날'을 다시 세지 않음
            why.append(f"{k} {v['chg']:+.2f}%")
    cur = load(sdir(hub, 'current.json'), {}) or {}
    inv = invalid_hits(hub, P, LG, cur) if cur.get('direction') else []
    if inv:
        why.append('무효 조건 닿음: ' + ' · '.join(str(x.get('text') or f"{x.get('what')} {x.get('op')} {x.get('value')}") for x in inv))
    big, wait = earn_big(hub, P, day, t)
    if big:
        why.append('실적 큰 날: ' + ' · '.join(f"{x['t']}" + (f"({x['reported'][5:]} 장 뒤 발표)" if x.get('reported') else '') + (f" {x['move']:+.1f}%" if x.get('move') is not None else '')
                                           + (f" 안내 {x['guide_gap']:+.1f}%" if x.get('guide_gap') is not None else '') for x in big))
    pv = provisional_before(hub, day.isoformat(), same=True)
    if pv:
        why.append(f"{'잠정 결론' if pv.get('provisional') else '급한 날 빠진 자리'} 다시 확정: log/{pv['day']}.json"
                   f"(빠진 자리 {', '.join(pv.get('missing') or pv.get('recheck') or [])})")
        n, first = provisional_run(hub, day.isoformat())
        try:
            old = (t - dt.datetime.fromisoformat(f'{first}T07:00+09:00')).total_seconds() / 3600 if first else 0
        except ValueError:
            old = 0
        if not dry and (n >= 2 or old >= STALE_H):
            _alarm(hub, '대세-잠정-길어짐', f'대세 결론이 {n}번 잠정({first}부터 {old:.0f}시간) — 앱은 그 앞 확정 판단을 그대로 씀',
                   '네온 자리를 먼저 살려(한도·CLI) 다시 소집. 앞 확정 판단의 valid_until이 지났거나 무효 조건에 닿았으면 그 판단에 기댄 새 자동 반영을 멈출지 정함. 시간만으로 잠정을 확정하지 않음', t)
    if t.weekday() == 5 and not why:
        why.append('토요일 정기(포트 협의체 앞)')
    if force:
        why.append(f'손으로 열기: {force}')
    rec = {'day': day.isoformat(), 'checked_at': stamp(t), 'moves': mv, 'why': why, 'earn_big': big, 'radar_wait': wait, 'inv_hit': bool(inv)}
    if not why:
        print(f'대세 협의체 {day}: 열지 않음 — ' + ' · '.join(f"{k} {v['chg']:+.2f}%" if v.get('chg') is not None else f'{k} 없음'
                                                       for k, v in mv.items()))
        return rec
    rec['mode'] = open_mode(hub, P, day, mv, inv, big)
    earn_amc = any(x.get('hour') == 'amc' for x in earn_rows(hub, day))
    dec = t + dt.timedelta(minutes=ASK_MIN)
    if earn_amc:
        dec = max(dec, t.replace(hour=EARN_DECIDE[0], minute=EARN_DECIDE[1], second=0, microsecond=0))
        rec['wait_radar'] = sorted(x['symbol'] for x in earn_rows(hub, day) if x.get('hour') == 'amc')
    rec['decide_at'] = stamp(dec)
    print(f'대세 협의체 {day}: 엶 — {" / ".join(why)} · 결정 {rec["decide_at"]}')
    if dry:
        return rec
    write(sdir(hub, 'open', f'{day}.json'), rec)
    dossier(hub, day.isoformat(), t, L=L)
    ask(hub, day.isoformat(), t)
    return rec


# ───────────────────────── dossier — 재료(새로 모으지 않음)
def _last(d, n=None):
    if not d:
        return None, None
    ks = sorted(d)
    return ks[-1], d[ks[-1]]


def fund_of(hub, P, day):
    since = (day - dt.timedelta(days=7)).isoformat()
    cards, ev = radar_cards(hub, since, (day + dt.timedelta(days=1)).isoformat())
    ch = load(os.path.join(hub, 'core', 'radar', 'chains.json'), {}) or {}
    node_of = {}
    for c in ch.get('chains') or []:
        for stp in c.get('steps') or []:
            for nd in stp.get('nodes') or []:
                for tk in nd.get('tickers') or []:
                    node_of.setdefault(tk, []).append((c.get('id'), nd.get('id'), [x for x in nd.get('tickers') or [] if x not in (nd.get('private') or [])]))
    rep = []
    seen = set()
    for x in cards:
        tk = x.get('ticker')
        seen.add(tk)
        evs = [e for e in ev if e.get('t') == tk]
        peers = sorted({p for _, _, ps in node_of.get(tk, []) for p in ps if p != tk})[:6]
        rep.append({'t': tk, 'ko': x.get('ko'), 'call_date': x.get('call_date'), 'period': x.get('period'), 'node': x.get('node'),
                    'tag': x.get('tag'), '요지': x.get('lines') or [], '출처': x.get('src') or '레이더 요지',
                    '공시 주목': [e.get('line') for e in evs if e.get('kind') == 'watch'][:3],
                    '숫자 카드': [e.get('line') for e in evs if e.get('kind') == 'num'][:3], 'peers': peers})
    for e in ev:
        if e.get('t') not in seen and e.get('kind') in ('num', 'call', 'watch'):
            seen.add(e.get('t'))
            rep.append({'t': e.get('t'), 'call_date': e.get('call_date'), '요지': [], '공시 주목': [e.get('line')], 'peers': []})
    # 밸류 체인 반응(실) — 발표 회사의 같은 마디 회사들 그날 등락
    syms = sorted({p for r in rep for p in r['peers']} | {r['t'] for r in rep if r.get('t')} | {'NVDA'})
    c = closes(P, syms, (day - dt.timedelta(days=18)).isoformat())
    cal = load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    when = {}
    for z in cal.get('rows') or []:
        z = dict(zip(cal.get('cols') or [], z))
        when.setdefault(z.get('symbol'), []).append((str(z.get('date') or ''), z.get('hour') or ''))

    def react_day(tk, call):
        """발표 반응이 나온 거래일 — 장 전은 그날, 장 뒤는 다음 거래일. 시각을 모르면 None, 아직 안 열렸으면 '대기'."""
        try:
            k = dt.date.fromisoformat(str(call)[:10])
            near = [(d, h) for d, h in when.get(tk, []) if d and abs((dt.date.fromisoformat(d) - k).days) <= 1]
        except ValueError:
            return None
        if not near or near[0][1] not in ('bmo', 'amc'):
            return None
        d, h = near[0]
        q = dt.date.fromisoformat(d)
        for _ in range(10):
            if (h == 'bmo' or q.isoformat() > d) and P.us_open(q):
                return q if q <= day else '대기'
            q += dt.timedelta(days=1)
        return None
    for r in rep:   # 카드마다 그 발표의 반응일 등락(12/18까지는 모든 카드에 협의체 날 등락이 붙었음 — 두 번째 시각 052404)
        q = react_day(r['t'], r.get('call_date'))
        ok_ = isinstance(q, dt.date)
        r['반응일'] = q.isoformat() if ok_ else q or '모름(발표 시각 없음)'
        r['발표 반응'] = _day_move(c.get(r['t']), q) if ok_ else None
        r['체인 반응'] = {p: _day_move(c.get(p), q) for p in r['peers']} if ok_ else {}
    # 레이더 대기 = 그날 발표했는데 콜 요지 카드(briefs·handoff 둘 다)가 없는 회사 — 숫자 카드만 있으면 대기(12/17 MU가 '없음'으로 나온 빈 곳)
    full = {x.get('ticker') for x in cards}
    wait = sorted({x['symbol'] for x in earn_rows(hub, day)} | {r['t'] for r in rep if r.get('t') and not r.get('요지')})
    wait = [w for w in wait if w not in full]
    # 이익 수정 폭(그 주) — yf_est 요약이 있으면
    rev = None
    y = load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}
    if isinstance(y.get('summary'), dict):
        rev = y['summary']
    # 산업 지도 온도 — 레이더 coverage
    cov = load(os.path.join(hub, 'radar', 'coverage.json'), {}) or {}
    temp = cov.get('temp') or cov.get('nodes_temp') or None
    return {'reported': rep, '레이더 대기': wait or [], 'eps_revision': rev or '없음', '산업 지도 온도': temp or '없음',
            'season': cov.get('season') or cov.get('progress') or '없음'}


def senti_of(hub, P, day):
    se = load(os.path.join(hub, 'core', 'series', 'us_sentiment.json'), {}) or {}
    d = {k: v for k, v in (se.get('data') or {}).items() if k <= day.isoformat()}
    k, last = _last(d)
    wk = [x for x in sorted(d) if x <= (day - dt.timedelta(days=7)).isoformat()]
    aa = [x for x in sorted(d) if (d[x].get('aaii') or {}).get('bull') is not None]
    out = {'asof': k, 'fg': (last or {}).get('fg'), 'fg_rating': (last or {}).get('fg_rating'),
           'fg_1w': d[wk[-1]].get('fg') if wk else None, 'putcall': (last or {}).get('pc'),
           'aaii': ({'asof': aa[-1], **d[aa[-1]]['aaii']} if aa else '없음')}
    b = load(os.path.join(hub, 'core', 'series', 'us_macro_board.json'), {}) or {}
    for cd in b.get('cards') or []:
        ex = cd.get('extra') or {}
        if 'vix' in ex:
            out['vix'] = ex['vix'].get('value')
            out['vix_term_9d_3m'] = cd.get('value')
    m = load(os.path.join(hub, 'core', 'series', 'us_margin.json'), {}) or {}
    md = m.get('data') or {}
    if md:
        mk = max(md)
        out['finra_margin'] = {'asof': mk, 'v': md[mk]}
    # 분산일(지난 25거래일, 지수 −0.2%↓ + 거래량 늘어난 날) — SPY·QQQ 대용
    c = closes(P, ['SPY', 'QQQ'], (day - dt.timedelta(days=45)).isoformat())
    for s in ('SPY', 'QQQ'):
        rows = [r for r in c.get(s, []) if r[0] <= day.isoformat()][-26:]
        n = sum(1 for a, b2 in zip(rows, rows[1:]) if b2[1] and a[1] and (b2[1] / a[1] - 1) <= -0.002 and (b2[2] or 0) > (a[2] or 0))
        out[f'분산일_{s}'] = n if rows else '없음'
    out['뮤즈 현장'] = '뮤즈 자리 의견으로'
    return out


def macro_of(hub, LG, day):
    out = {}
    if LG:
        ids = {'미 10년물': 'fred:DGS10', '미 2년물': 'fred:DGS2', '달러 지수': 'fred:DTWEXBGS', '하이일드 스프레드': 'fred:BAMLH0A0HYM2',
               'VIX(fred)': 'fred:VIXCLS', '금융여건(NFCI)': 'fred:NFCI'}
        try:
            got = LG.get_series(list(ids.values()), since=(day - dt.timedelta(days=40)).isoformat())
        except Exception:  # noqa: BLE001
            got = {}
        for k, sid in ids.items():
            rows = [r for r in got.get(sid) or [] if isinstance(r.get('value'), float)]
            if rows:
                wk = [r for r in rows if r['date'] <= (dt.date.fromisoformat(rows[-1]['date']) - dt.timedelta(days=7)).isoformat()]
                out[k] = {'asof': rows[-1]['date'], 'v': rows[-1]['value'], '1주 전': wk[-1]['value'] if wk else None}
    od = load(os.path.join(hub, 'core', 'data', 'odds.json'), {}) or {}
    if od:
        out['사건 확률'] = {k: od[k] for k in list(od)[:6] if k not in ('_설명', 'about')}
    cm = load(os.path.join(hub, 'core', 'series', 'us_cmdty.json'), {}) or {}
    if cm:
        out['원자재'] = {k: cm[k] for k in ('last', 'board') if k in cm} or '있음(형식 다름)'
    try:
        out['이번 주 지표'] = [{'date': i.get('date'), 'name': i.get('name') or i.get('title'), 'kind': i.get('kind')}
                          for i in (LG.get_calendar(days=7, kinds=['macro', 'fomc', 'econ'], today=day.isoformat()) if LG else [])][:12] or '없음'
    except Exception:  # noqa: BLE001
        out['이번 주 지표'] = '없음'
    for k in ('미 10년물', '미 2년물', '달러 지수', '하이일드 스프레드'):
        out.setdefault(k, '없음')
    return out


def inside_of(hub, P, day):
    br = load(os.path.join(hub, 'core', 'series', 'us_breadth.json'), {}) or {}
    d = {k: v for k, v in (br.get('data') or {}).items() if k <= day.isoformat()}
    k, last = _last(d)
    out = {'asof': k, 'spx': (last or {}).get('spx'), 'ndx': (last or {}).get('ndx')}
    c = closes(P, ['RSP', 'SPY', *SECTORS], (day - dt.timedelta(days=40)).isoformat())
    def ch(s, n):
        rows = [r for r in c.get(s, []) if r[0] <= day.isoformat()]
        return pct(rows[-1 - n][1], rows[-1][1]) if len(rows) > n else None
    out['동일가중−시총가중 20일'] = (None if ch('RSP', 20) is None or ch('SPY', 20) is None else round(ch('RSP', 20) - ch('SPY', 20), 2))
    sec = {s: {'1일': ch(s, 1), '5일': ch(s, 5)} for s in SECTORS}
    out['섹터'] = sec
    out['주도(5일)'] = [s for s, _ in sorted(((s, v['5일']) for s, v in sec.items() if v['5일'] is not None), key=lambda x: -x[1])[:3]]
    return out


def judged_at(hub, day, t):
    """그날 판단 시각 → (시각, 지금 하는 판단인가). 이미 결정한 날을 다시 묶으면 그 결정 시각, 며칠 지난 날이면 정했던 결정 시각까지만 봄.
    지금 하는 판단 = 사흘 안의 첫 결정이면서 t가 실제 지금(한 시간 안)일 때만 — 지난 시각을 넣어 다시 구성하는 것은 시각까지만 보되 '지금'이 아님(12/22 가3)."""
    for rel, k in (('log', 'at'), ('open', 'decide_at')):
        if rel == 'open' and (t.date() - day).days <= 3:   # 토요일 정기·늦은 첫 결정(12/18분을 12/20에)은 지금 하는 판단
            return t, now() - t <= dt.timedelta(hours=1)
        try:
            return min(t, _kst((load(sdir(hub, rel, f'{day}.json')) or {})[k])), False
        except (KeyError, TypeError, ValueError):
            pass
    return min(t, dt.datetime(day.year, day.month, day.day, tzinfo=KST) + dt.timedelta(days=1, hours=9)), False   # 기록이 없으면 다음 날 아침 9시


def _kst(s):
    x = dt.datetime.fromisoformat(s)
    return x if x.tzinfo else x.replace(tzinfo=KST)


def out_by(s, cut):
    """발행 시각이 적혀 있고 cut까지 나왔나 — 날짜만 있거나 없으면 확인 못 한 것."""
    try:
        return len(str(s or '')) > 10 and _kst(str(s)) <= cut
    except ValueError:
        return False


def _timed(s):
    """시각까지 적힌 값인가."""
    return out_by(s, dt.datetime.max.replace(tzinfo=dt.timezone.utc))


def ours_of(hub, day, t=None):
    """우리 해석 재료 — 판단 시각까지 나왔음이 확인되는 것만(12/22 가2 M1). 시각을 모르는 자료는 지난 날을 다시 볼 때 '미확인'."""
    cut, live = judged_at(hub, day, t or now())
    out = {}
    fs = sorted(f for f in glob.glob(os.path.join(hub, 'core', 'brief', 'editions', '20*.json')) if os.path.basename(f)[:10] <= (day + dt.timedelta(days=1)).isoformat())
    hit = next(((f, e) for f, e in ((f, load(f, {}) or {}) for f in reversed(fs)) if out_by(e.get('published_at'), cut)), None)   # 최신 판부터 거슬러 그때까지 나온 첫 판(몇 장만 자르면 앞의 유효한 판이 빠짐)
    if hit:
        f, e = hit
        b = e.get('brief') or {}
        out['브리프'] = {'판': os.path.basename(f)[:10], '총평 읽는 법': '이 총평은 앞선 대세 결론을 받아 보고 쓴 글이다. 결론을 뒷받침하는 새 근거로 세지 않는다',
                      '국면': (b.get('regime') or {}).get('name'), '총평': (b.get('regime') or {}).get('why'),
                      '큰 소식(글 카드에서 고른 것)': [x['title'] for x in ((e.get('front') or {}).get('hot') or []) if x.get('title')][:8],
                      '갈림길': [x.get('if') or x.get('text') or x for x in (b.get('ifthen') or [])][:3] if isinstance(b.get('ifthen'), list) else b.get('ifthen')}
    w = ((hit[1].get('snap') or {}).get('wind') or {}) if hit else {}
    out['증시 풍향계'] = ({'점수': w['w'], '기준일': w.get('date'), '읽는 법': '앞으로 시장을 미는 힘. 낮으면 역풍, 높으면 순풍. 투자자가 들뜰수록 내려가고 유동성이 늘수록 올라간다. 네 결론과 반대인데 받아들이지 않으면 이유를 한 문장 적는다'}
                      if w.get('w') is not None else '없음')
    si = load(os.path.join(hub, 'core', 'seokonomy', 'issues', 'index.json'), {}) or {}
    iss = si.get('issues') if isinstance(si, dict) else si
    if isinstance(iss, list) and iss:
        iss = [x for x in iss if out_by((load(os.path.join(hub, 'core', 'seokonomy', 'issues', f"{x.get('date')}.json")) or {}).get('published_at'), cut)]   # date는 다룬 주의 끝이라 호 파일의 발행 시각을 봄
    if isinstance(iss, list) and iss:
        x = iss[0] if str(iss[0].get('date', '')) >= str(iss[-1].get('date', '')) else iss[-1]
        out['석코노미'] = {'호': x.get('label') or x.get('no') or x.get('issue'), 'date': x.get('date'), 'summary': x.get('summary')}
    nx = next((d for d in (load(f, {}) or {} for f in sorted(glob.glob(os.path.join(hub, 'core', 'seokonomy', 'next', '20*.json')), reverse=True)) if str(d.get('ed') or '9999') < cut.date().isoformat()), {})   # 만든 시각이 없어 하루 지난 호까지만
    if nx.get('cards'):
        out['다음 대장 업종 후보(석코노미)'] = {'기준일': nx.get('asof'), '후보': [f"{c.get('sub_ko')}({c.get('state')})" for c in nx['cards']]}
    ax = {k: a for k, a in ((load(os.path.join(hub, 'core', 'thesis', 'status.json'), {}) or {}).get('axes') or {}).items() if a.get('thesis')}
    if ax and not all(out_by(a.get('made'), cut) for a in ax.values()):
        out['점선면 논리 카드'] = '미확인(판단 시각 뒤에 만들었거나 시각 모름)'
    elif ax:
        out['점선면 논리 카드'] = [{'논리': a['thesis'], '틀릴 조건에 닿음': a.get('touched'), '가까움': a.get('near'), '자료 없음': a.get('missing'),
                              '닿거나 가까운 것': [f"{x['name']}({x['status']})" for x in a.get('indicators') or [] if x.get('status') in ('닿음', '근처')]} for a in ax.values()]
    out['새 리포트'] = reports_of(hub, cut)
    st = load(os.path.join(hub, 'core', 'criteria', 'state.json'), {}) or {}
    v = st.get('v2') or {}
    if v and str(st.get('asof') or '9999') <= day.isoformat() and not st.get('확인 중') and (out_by(st.get('made'), cut) or (live and not _timed(st.get('made')))):   # 그날까지의 판만(지난 날을 다시 볼 때 뒤 판을 안 읽음). 만든 시각이 적혀 있으면 지금 하는 판단이어도 그 시각을 지킴
        out['포트 v2(원칙 계좌 기준판)'] = {'판': st.get('criteria'), '판정일': st['asof'], '축 단계': {t: a.get('단계') for t, a in (v.get('축') or {}).items()},
                                    '국면': v.get('국면'), '틀릴 조건 켜짐': [k for k, x in (v.get('틀릴 조건') or {}).items() if x is True]}
    else:
        out['포트 v2(원칙 계좌 기준판)'] = '확인 못 함(그날까지의 판 없음 또는 확인 중)'
    for k in ('브리프', '석코노미', '점선면 논리 카드', '새 리포트'):
        out.setdefault(k, '없음')
    return out


def reports_of(hub, cut):
    """많이 본 리포트. 쉬는 날은 목록이 비므로 나흘 안의 마지막 목록을 날짜와 함께 쓴다(12/25 빈 목록이 '없음'도 아닌 빈칸으로 나갔음)."""
    fs = [os.path.join(hub, 'core', 'reports', 'latest.json')] + sorted(glob.glob(os.path.join(hub, 'core', 'reports', 'daily', '20*.json')), reverse=True)[:8]
    rows, late = [r for r in (load(f, {}) or {} for f in fs) if r], False
    for r in rows:
        late = late or not out_by(r.get('at'), cut)
        if out_by(r.get('at'), cut) and r.get('top10') and _kst(r['at']) >= cut - dt.timedelta(days=4):
            return {'목록 날짜': r.get('date'), '많이 본 것': [{'title': x.get('title'), 'firm': x.get('firm') or x.get('broker')} for x in r['top10'][:5]]}
    return '미확인(판단 시각 뒤에 나왔거나 시각 모름)' if late else '없음(나흘 안에 모인 리포트가 없음)'


WORD_CLS = ('매크로', '전략', '산업', '기업', '기타')


def words_of(hub, L, day, t=None):
    """글(텔레그램·X·유료 기사)과 리포트 카드. 요지와 출처는 비공개 장부 wealth/stance/<날짜>/words.json에만 두고, 공개 재료에는 수와 방향만 적는다.
    카드에 만든 시각이 없어, 이미 정한 날을 다시 묶을 때는 새로 고르지 않는다."""
    d0, t = dt.date.fromisoformat(day), t or now()
    cut, live = judged_at(hub, d0, t)
    if not live:
        return '미확인(카드에 만든 시각이 없어 지난 날에는 넣지 않음)'
    fs = sorted((f for f in glob.glob(os.path.join(L, 'digest', 'day', '20*', '?m.json')) if (f.split(os.sep)[-2], f[-7:-5]) <= (cut.date().isoformat(), 'pm' if cut.hour >= 18 else 'am')))[-2:]
    cards, seen = [], set()
    for f in reversed(fs):   # 새 묶음부터. 같은 일은 한 번만
        for c in (load(f, {}) or {}).get('cards') or []:
            if c.get('claim') and c.get('event_id') not in seen:
                seen.add(c.get('event_id'))
                cards.append({**{k: c.get(k) for k in ('cls', 'claim', 'fact', 'stance', 'conf', 'score', 'axis', 'syms')}, 'when': f"{f.split(os.sep)[-2]} {'아침' if f.endswith('am.json') else '저녁'}",
                              'src': sorted({x.get('name') or x.get('src_key') or '' for x in c.get('src') or []}),
                              'rooms': sorted({x.get('name') for x in c.get('src') or [] if x.get('name') and not str(x.get('src_key') or '').startswith(('x:', 'news:', 'web:'))})})
    if not cards:
        old = os.path.join(L, 'wealth', 'stance', day, 'words.json')
        if os.path.exists(old):   # 앞에 묶은 글이 이번 자료처럼 읽히지 않게
            os.remove(old)
        return '없음(정리된 글 카드가 없음)'
    top = [c for k in WORD_CLS for c in sorted((c for c in cards if c['cls'] == k), key=lambda c: -(c['score'] or 0))[:{'매크로': 12, '전략': 8, '산업': 8, '기업': 8}.get(k, 4)]]
    lo = (d0 - dt.timedelta(days=10)).isoformat()
    rp = sorted((r for r in ((load(os.path.join(L, 'reports', 'cards', 'index.json'), {}) or {}).get('cards') or {}).values()
                 if r.get('ok') is not False and r.get('thesis') and lo <= str(r.get('date'))[:10] <= cut.date().isoformat() and out_by(r.get('made_at'), cut)), key=lambda r: r['date'], reverse=True)[:8]
    write(os.path.join(L, 'wealth', 'stance', day, 'words.json'), {
        '_설명': '대세 협의체가 읽는 글과 리포트. 공개 저장소에 옮기지 않는다. 참고 자료이며 답을 저절로 바꾸지 않는다', 'made': stamp(t),
        'cards': top, 'reports': [{k: r.get(k) for k in ('date', 'broker', 'title', 'axis', 'thesis')} for r in rp]})
    lean = {k: {n: len({tuple(c['src']) or c['claim'] for c in cards if c['cls'] == k and c['stance'] == v}) for n, v in (('오른다', 'bull'), ('내린다', 'bear'), ('어느 쪽도 아님', 'neutral'))}
            for k in WORD_CLS if any(c['cls'] == k for c in cards)}
    return {'가장 새 묶음': cards[0]['when'], '글 카드 수': len(cards), '갈래마다 방향': lean, '리포트 카드 수': len(rp),
            '소문으로 적힌 글': sum(1 for c in cards if c.get('fact') == '소문'), '확인 표시가 없는 글': sum(1 for c in cards if not c.get('fact')),
            '읽는 법': '방향의 수는 그쪽을 말한 출처의 수다(한 곳이 여러 장을 써도 하나). 표가 아니다', '재료': f'비공개 장부 wealth/stance/{day}/words.json'}


def relstrength_of(hub, L, day):
    """보유 종목 상대 강도 안건(JUDGE 17절, 석스님 12/18 05:20) — 계산·재료는 비공개 장부 wealth/relstrength·wealth/stance/<날짜>/relstrength.json,
    공개 재료엔 걸린 수만."""
    sys.path.insert(0, os.path.join(hub, 'core', 'wealth'))
    import relstrength as RS  # noqa
    res, bars = RS.run(L, hub, day)
    a = RS.agenda(hub, L, day, res, bars)
    return {'걸린 수': a['n'], '임시(하루 −6% 사고)': len(a['temp']), '재료': f'비공개 장부 wealth/stance/{day}/relstrength.json',
            '다룸': '대세 반영(Opus) 일감에서 종목마다 유지·비중·교체'}


def prev_stance(hub, day, t=None):
    """앞선 대세 — 그날보다 앞선 날의 마지막 결정 가운데 판단 시각까지 나온 것. 그날 확정한 판단은 넣지 않는다(다시 구성할 때 정답이 새지 않게, 12/22 가3)."""
    cut, _ = judged_at(hub, dt.date.fromisoformat(day), t or now())
    ok = lambda x: isinstance(x, dict) and '' < str(x.get('day') or '') < day and out_by(x.get('at'), cut)   # noqa: E731
    cur = load(sdir(hub, 'current.json'), {}) or {}
    ds = sorted((d for d in (os.path.basename(f)[:10] for f in glob.glob(sdir(hub, 'log', '20*.json'))) if d < day), reverse=True)
    old = next((x for x in (load(sdir(hub, 'log', f'{d}.json'), {}) for d in ds) if ok(x)), None)
    if ok(cur) and (not old or cur['day'] >= old['day']):
        return cur
    return old or '없음'


def radar_ref():
    """실적 참고 칸을 만드는 코드(core/share/radar_ref.py). 쓸 때만 부르고, 길(sys.path)에 core/share를 넣지 않는다(같은 이름의 facts.py가 core/data 것을 가린다)."""
    sp = importlib.util.spec_from_file_location('radar_ref', os.path.join(HUB0, 'core', 'share', 'radar_ref.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def ref_of(hub, day, fund):
    """실적 참고 칸 — 최근 7일 밖의 회사까지 넓게(radar/latest.json). 사실만이고 판정은 없다. 요지가 있는 '펀더' 카드와 같은 콜은 뺀다."""
    rep = fund.get('reported') or [] if isinstance(fund, dict) else []
    return radar_ref().block(hub, day, {(x.get('t'), x.get('call_date')) for x in rep if x.get('요지')})


def blanks(D):
    """재료에서 비어 나간 칸. '없음'은 찾아보고 없던 것이라 빼고, 값이 비었거나 읽지 못한 칸만 센다."""
    def empty(v):
        return v is None or v == '' or v == [] or v == {} or (isinstance(v, str) and v.startswith(('없음(', '미확인', '확인 못 함', '있음(형식')))
    out = [f'{k} {n}' for k, v in (D.get('moves') or {}).items() for n in ['등락'] if (v or {}).get('chg') is None]
    if not D.get('moves'):
        out.append('지수 등락')
    for k in ('펀더', '센티', '매크로', '시장 내부', '우리 해석', '글과 리포트', '상대 강도 안건'):
        v = D.get(k)
        out += [k] if empty(v) else [f'{k} · {n}' for n, x in v.items() if empty(x) and n != '레이더 대기'] if isinstance(v, dict) else []
    return out + (['실적 참고'] if '실적 참고' in D and empty(D['실적 참고']) else [])


def brain_of(hub, L, day, D, t):
    """장기기억 — 우리가 세상을 보는 틀(이름·상태·확률)과 이어지는 줄기, 비슷했던 과거. 공개해도 되는 칸만(틀의 주장·맞수는 private이라 안 옴). 참고이고 답을 저절로 바꾸지 않는다."""
    if not judged_at(hub, dt.date.fromisoformat(day), t)[1]:
        return '미확인(이미 정한 날에는 넣지 않음)'
    sys.path.insert(0, os.path.join(hub, 'core', 'thesis'))
    import brain_read
    prev = D.get('prev_stance') if isinstance(D.get('prev_stance'), dict) else {}
    text = ' · '.join(str(x) for x in [prev.get('phase'), prev.get('direction')] + [f"{k} {v.get('chg')}%" for k, v in (D.get('moves') or {}).items() if isinstance(v, dict)] + list(D.get('why_open') or []) if x)
    return {'읽는 법': '지금 일어난 일이 어느 틀의 어느 갈래를 미는지 풀어 볼 것. 틀의 확률은 우리 예상이지 증거가 아니다', **brain_read.pack('stance', day, text, write=False, ledger=L)['parts']}


def lane_of(hub, L, day, t):
    """다른 앱이 공용 길(core/share/lane.py)로 보낸 시장·업종 정보. 비공개라 장부에만 두고 공개 재료에는 수만."""
    if not judged_at(hub, dt.date.fromisoformat(day), t)[1]:
        return '미확인(이미 정한 날에는 넣지 않음)'
    sys.path.insert(0, os.path.join(hub, 'core', 'share'))
    import lane
    xs = lane.take(L, 'stance', t.isoformat(timespec='seconds'))
    write(os.path.join(L, 'wealth', 'stance', day, 'lane.json'), {'_설명': '다른 앱이 보낸 정보. 공개 저장소에 옮기지 않는다. 참고 자료이며 답을 저절로 바꾸지 않는다', 'made': stamp(t), 'items': xs})
    return {'건수': len(xs), '재료': f'비공개 장부 wealth/stance/{day}/lane.json'}


def drops_of(hub, day, t=None):
    """시장국면이 하락 기준 10, 12, 15%마다 내는 답 한 줄(regime/verdict.json의 drops를 옮길 뿐 다시 셈하지 않음).
    결정하는 자리가 읽는 재료(.md)에만 싣는다. 자리마다의 요청(core_material)에는 넣지 않아 의견이 이 답에 끌려가지 않는다."""
    v = load(os.path.join(hub, 'regime', 'verdict.json'), {}) or {}
    rows = (v.get('drops') or {}).get('rows') or []
    if not v.get('usable') or not rows:
        return '없음(시장국면 결과에 기준별 답이 없음)'
    if str(v.get('asof') or '9999') > day.isoformat() or not out_by(v.get('made'), judged_at(hub, day, t or now())[0]):
        return '미확인(판단 시각 뒤에 나온 결과)'      # 지난 날을 다시 묶을 때 뒤에 나온 답을 읽지 않는다
    say = {'buy': '새로 사도 됨', 'wait': '기다림', 'avoid': '새로 사지 않음'}
    split = ('이름과 새 돈의 답이 모두 갈림' if v['drops'].get('split_entry') else '이름만 갈리고 새 돈의 답은 같음') if v['drops'].get('split') else '이름은 같고 새 돈의 답만 갈림' if v['drops'].get('split_entry') else '셋이 같음'
    return f"{v['asof']} 종가, 하락 기준 " + ' · '.join(f"{x['pct']}% → {x['label']}({say.get(x['entry'], x['entry'])})" for x in rows) + f'. {split}'


def dossier(hub, day, t=None, dry=False, L=None):
    t = t or now()
    P, LG = _mods(hub)
    d0 = dt.date.fromisoformat(day)
    op = opened(hub, day) or {}
    mv = op.get('moves') or {}
    if not mv or any(v.get('chg') is None for v in mv.values()):   # 열 때 한 지수 종가가 늦었으면 결정 앞에 다시 묶을 때 채움
        mv = {**mv, **{k: v for k, v in index_moves(P, d0).items() if v.get('chg') is not None or k not in mv}}
    D = {'day': day, 'made_at': stamp(t), 'why_open': op.get('why') or ['손으로'], 'mode': op.get('mode', 'full'),
         'moves': mv, 'prev_stance': prev_stance(hub, day, t)}
    for k, f in (('펀더', lambda: fund_of(hub, P, d0)), ('센티', lambda: senti_of(hub, P, d0)), ('매크로', lambda: macro_of(hub, LG, d0)),
                 ('시장 내부', lambda: inside_of(hub, P, d0)), ('우리 해석', lambda: ours_of(hub, d0, t))):
        try:
            D[k] = f()
        except Exception as e:  # noqa: BLE001 — 한 칸이 죽어도 나머지는 묶는다
            D[k] = f'없음({type(e).__name__})'
    was = load(sdir(hub, 'dossier', f'{day}.json'), {}) or {}
    for k, f in (('글과 리포트', lambda: words_of(hub, L, day, t)), ('상대 강도 안건', lambda: relstrength_of(hub, L, day)),
                 ('장기기억', lambda: brain_of(hub, L, day, D, t)), ('다른 앱이 보낸 정보', lambda: lane_of(hub, L, day, t))):
        try:   # 장부 없이 다시 묶을 때(decide)는 앞 판의 것을 이어 씀
            D[k] = f() if L and not dry else was.get(k) or '없음(장부 없이 묶음)'
        except (Exception, SystemExit) as e:  # noqa: BLE001
            D[k] = f'없음({type(e).__name__})'
    try:
        D['실적 참고'] = ref_of(hub, day, D.get('펀더'))
    except Exception as e:  # noqa: BLE001
        D['실적 참고'] = f'없음({type(e).__name__})'
    try:
        D['시장국면 기준별 답'] = drops_of(hub, d0, t)
    except Exception as e:  # noqa: BLE001
        D['시장국면 기준별 답'] = f'없음({type(e).__name__})'
    D['빈칸'] = blanks(D)
    if dry:
        print(json.dumps(D, ensure_ascii=False, indent=1)[:3000])
        return D
    write(sdir(hub, 'dossier', f'{day}.json'), D)
    with open(sdir(hub, 'dossier', f'{day}.md'), 'w', encoding='utf-8') as f:
        f.write(dossier_md(D))
    print(f'재료 묶음 {day}: 펀더 {len((D.get("펀더") or {}).get("reported", []) if isinstance(D.get("펀더"), dict) else [])}곳')
    return D


def _j(v):
    return json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v


def dossier_md(D):
    L = [f"# 대세 협의체 재료 {D['day']}", f"- 연 까닭: {' / '.join(D.get('why_open') or [])} · 방식: {'어제 판단 유지/수정' if D.get('mode') == 'review' else '전체 판단'}",
         '- 지수: ' + ' · '.join(f"{k} {v.get('chg'):+.2f}%" if v.get('chg') is not None else f'{k} 없음' for k, v in (D.get('moves') or {}).items())]
    if D.get('빈칸'):
        L.append(f"- 비어 있는 칸(근거로 쓰지 않는다): {', '.join(D['빈칸'])}")
    pv = D.get('prev_stance')
    if isinstance(pv, dict) and pv.get('direction'):
        L.append(f"- 지금 대세: {pv.get('phase')} · {pv.get('direction')} · 확신 {pv.get('conf')}% ({pv.get('day')})")
    f = D.get('펀더')
    L.append('\n## 펀더 — 실적 레이더')
    if isinstance(f, dict):
        for r in f.get('reported') or []:
            L.append(f"### {r.get('t')} {r.get('ko') or ''} ({r.get('call_date')}{' · ' + r['출처'] if r.get('출처') == '레이더 묶음' else ''}) 발표 반응 "
                     + (f"{r['발표 반응']:+.2f}% ({r.get('반응일')})" if r.get('발표 반응') is not None else f"없음({r.get('반응일') or '-'})"))
            for x in (r.get('요지') or [])[:5]:
                L.append(f'- {x}')
            for x in (r.get('공시 주목') or []) + (r.get('숫자 카드') or []):
                if x:
                    L.append(f'- 숫자: {x}')
            if r.get('체인 반응'):
                L.append('- 체인 반응: ' + ' · '.join(f'{k} {v}%' for k, v in r['체인 반응'].items() if v is not None))
        L.append(f"- 레이더 대기: {', '.join(f.get('레이더 대기') or []) or '없음'}")
        L.append(f"- 이익 수정 폭: {_j(f.get('eps_revision'))[:300]} · 산업 지도 온도: {_j(f.get('산업 지도 온도'))[:200]}")
    else:
        L.append(f'- {f}')
    for k in ('센티', '매크로', '시장 내부', '우리 해석', '글과 리포트', '상대 강도 안건'):
        L.append(f'\n## {k}')
        v = D.get(k)
        if isinstance(v, dict):
            for kk, vv in v.items():
                L.append(f'- {kk}: {_j(vv)[:400]}')
        else:
            L.append(f'- {v}')
    if D.get('시장국면 기준별 답'):
        L.append(f"\n## 시장국면 기준별 답(대세를 정한 뒤에 본다. 근거로 세지 않는다)\n- {D['시장국면 기준별 답']}")
    b = D.get('장기기억')
    L.append('\n## 장기기억 — 세상을 보는 틀(참고. 근거로 세지 않는다)')
    if isinstance(b, dict):
        sys.path.insert(0, os.path.join(HUB0, 'core', 'thesis'))
        import brain_read
        L.append(f"- {b.get('읽는 법')}")
        L.append('\n'.join(brain_read.md({'pub': 'stance', 'ed': D['day'], 'parts': {k: v for k, v in b.items() if k != '읽는 법'}}).split('\n')[2:]).split('\n\n오늘 소식이')[0])
    else:
        L.append(f'- {b}')
    L.append(f"\n## 다른 앱이 보낸 정보\n- {_j(D.get('다른 앱이 보낸 정보'))}")
    v = D.get('실적 참고')
    if isinstance(v, dict):
        L.append(f"\n## 실적 참고 — {v.get('회사 수')}곳(지난 분기 {v.get('지난 분기 회사 수')}곳)\n- {v.get('읽는 법')}")
        line = radar_ref().line
        L += ['- ' + line(r, short=True) for r in v.get('회사') or []]
    elif v:
        L.append(f'\n## 실적 참고\n- {v}')
    return '\n'.join(L) + '\n'


# ───────────────────────── ask — 세 자리
ROLE = {
    'gpt': '너는 대세 협의체의 아스트라 자리(반론)다. 아래 재료에서 다수가 내릴 결론을 먼저 짐작하고, 그 결론이 틀릴 가장 강한 근거로 네 판단을 세운다.',
    'gemini': '너는 대세 협의체의 네온 자리(매크로·과거 비슷한 국면)다. 금리·달러·유가·스프레드·지표와 지수 움직임을 보고, 지금과 비슷했던 과거 국면(연도·기간)과 그 뒤 1~3개월을 근거로 판단한다.',
    'muse': '너는 대세 협의체의 뮤즈 자리(센티·현장)다. 스레드·X·커뮤니티의 개인 투자자 분위기를 원문으로 확인해 과열·공포·무관심 어디인지와 그것이 앞으로 1~3개월에 주는 뜻으로 판단한다. 근거마다 원문 주소.',
}


def material(D):
    """자리 요청에 넣는 재료 JSON — 앞서 쓰던 재료를 그대로 두고, 남는 글자 안에서만 실적 참고를 맨 뒤에 붙인다(다른 칸을 밀어내지 않게)."""
    out, v = core_material(D), D.get('실적 참고')
    if not isinstance(v, dict) or not v.get('회사') or len(out) >= PROMPT_MAX:
        return out
    room, rs = min(REF_MAX, PROMPT_MAX - len(out)) - 200, []
    line = radar_ref().line
    for r in (line(x, short=True) for x in v['회사']):   # 새 발표부터, 회사마다 짧은 한 줄
        room -= len(json.dumps(r, ensure_ascii=False)) + 2
        if room < 0:
            break
        rs.append(r)
    if not rs:
        return out
    ref = dict(v, 회사=rs, **({'뺀 회사 수(글자 한도)': len(v['회사']) - len(rs)} if len(rs) < len(v['회사']) else {}))
    return out[:-1] + ', "실적 참고": ' + json.dumps(ref, ensure_ascii=False) + '}'


def core_material(D):
    """자리 요청에 넣는 재료 JSON — 한도를 넘으면 오래된 실적 카드부터 요지를 줄이고 빼서 다른 네 칸(센티·매크로…)이 잘리지 않게."""
    M = {k: D.get(k) for k in ('day', 'why_open', '빈칸', 'moves', 'prev_stance', '펀더', '센티', '매크로', '시장 내부', '우리 해석', '글과 리포트', '장기기억')}
    out = json.dumps(M, ensure_ascii=False)
    if len(out) <= PROMPT_MAX or not isinstance(M.get('펀더'), dict):
        return out[:PROMPT_MAX]
    rep = sorted(M['펀더'].get('reported') or [], key=lambda x: str(x.get('call_date') or ''), reverse=True)
    rep = [dict(x, 요지=[str(y)[:200] for y in (x.get('요지') or [])[:3]]) for x in rep]
    n = len(rep)
    while True:
        M['펀더'] = dict(M['펀더'], reported=rep, **({'뺀 카드 수(글자 한도)': n - len(rep)} if n > len(rep) else {}))
        out = json.dumps(M, ensure_ascii=False)
        if len(out) <= PROMPT_MAX or not rep:
            return out[:PROMPT_MAX]
        rep = rep[:-1]


def seat_prompt(who, D):
    mode = ('어제 협의체 판단(재료의 prev_stance)을 유지할지 수정할지만 묻는다 — 수정하면 무엇이 달라졌는지.\n'
            if D.get('mode') == 'review' else '')
    sys.path.insert(0, os.path.join(HUB0, 'core', 'tools'))
    import motto  # 12/23 석스님 기본 모토(core/future/MOTTO.md)
    return (ROLE[who] + motto.guide('stance') + '\n\n' + mode +
            '시장 전체(미국 주식)의 대세만 본다 — 개별 종목 매매 권유·보유 언급 금지. 펀더(실적 레이더)·센티·매크로를 다 본다. '
            '다른 자리 의견은 보지 않는다. invalid_if는 코드로 잴 수 있는 숫자 2~4개(what은 틀의 값 가운데 하나).\n'
            '아래 JSON 틀 그대로 답한다(설명 글 없이 JSON만):\n' + json.dumps(FRAME, ensure_ascii=False) +
            '\n\n[재료]\n' + material(D))


def first_path(day):
    return f'core/stance/first/{day}.json'


def first_task(day, fid):
    """12/25 석스님 "협의체는 아스트라, 페이블, 네온이 각각 의견 내고,, 최종 결정을 페이블이 하는걸로" — 페이블도 다른 의견을 보기 전에 자기 답을 먼저 적는다."""
    title = f'대세 협의체 페이블 의견 {day}'
    return title, (f"# {title} (자동 — 서버 core/stance/stance.py ask)\n- 보낸 곳: hq(서버 코드)\n- 받는 곳: b\n- 급함: 즉시\n- 할 때: 바로\n- 바로 B: 예\n- 모델: top\n"
                   f"- 상한: 웹 검색 2회 · 계정 B 사용량 약 3% 안 · API 0\n"
                   f"- 할 일: {first_how(day, fid)} 최종 결정은 마감 뒤 다른 일감이다.\n"
                   "- 지킬 것: Fable이 안 되면 쓰지 않고 끝낸다. 공개 파일이라 보유·계좌·비중과 비공개 장부의 문장·출처 이름을 쓰지 않는다.\n\n## 막힌 것\n없음\n")


def first_how(day, fid):
    return (f"`core/future/MOTTO.md`와 JUDGE.md 17절을 읽고, 허브 `core/stance/dossier/{day}.md`와 비공개 장부 `wealth/stance/{day}/words.json`·`lane.json`(없으면 없이)만 본 채 Fable의 독립 의견을 "
            f'`{first_path(day)}` 한 파일에 쓴다: {{"who":"fable","id":"{fid}","by":"실제로 쓴 모델","at":"지금 시각(ISO, +09:00)",{json.dumps(FRAME, ensure_ascii=False)[1:]}. '
            f"**다른 자리의 의견(`core/stance/seats/`·`core/agents/tasks/out/`·`core/agents/muse/out/`)은 열지 않는다.** 같은 id로 쓴 파일이 이미 있으면 그대로 두고, id가 다르면 앞 물음의 답이니 새로 쓴다.")


def first_bad(hub, op, lg=None):
    """페이블 첫 의견이 제때, 이번 물음에, 제 모양으로 적혔나 — 틀린 것 목록(빈 목록이면 맞음). 옛 회차(fable_id 없음)는 보지 않음."""
    if not (op or {}).get('fable_id'):
        return []
    f = load(os.path.join(hub, first_path(op['day'])))
    if not isinstance(f, dict):
        return [f"{first_path(op['day'])} 없음·못 읽음"]
    bad = []
    if f.get('id') != op['fable_id']:
        bad.append('페이블 첫 의견 id')
    if 'fable' not in str(f.get('by') or '').lower():
        bad.append('페이블 첫 의견 by(Fable이 아님)')
    if f.get('phase') not in PHASES or f.get('direction') not in DIRS:
        bad.append('페이블 첫 의견 phase·direction')
    try:
        at = dt.datetime.fromisoformat(str(f.get('at')))
        if at < dt.datetime.fromisoformat(op['asked_at']) or (lg or {}).get('at') and at > dt.datetime.fromisoformat(str(lg['at'])):
            bad.append('페이블 첫 의견 at(물은 뒤, 결정 앞이어야 함)')
    except (ValueError, TypeError):
        bad.append('페이블 첫 의견 at')
    if lg and not bad and (f['phase'], f['direction']) != (lg.get('phase'), lg.get('direction')) and not lg.get('turned'):
        bad.append('turned(처음 의견과 최종이 다른 이유)')
    return bad


def ask(hub, day, t=None, dry=False):
    t = t or now()
    D = load(sdir(hub, 'dossier', f'{day}.json')) or dossier(hub, day, t, dry=dry)
    op = opened(hub, day) or {'day': day, 'why': ['손으로'], 'decide_at': stamp(t + dt.timedelta(minutes=ASK_MIN))}
    if op.get('ids') and not dry:
        print(f'대세 협의체 {day}: 이미 요청함')
        return op
    stem = day.replace('-', '')
    ids, reqs = {}, []
    for who, name, role, model in SEATS:
        rid = f'{stem}-stance-{who}'
        if any(glob.glob(os.path.join(hub, 'core', 'agents', *q, f'{h}{rid}.*')) for q, h in ((('tasks', 'req'), ''), (('tasks', 'out'), ''), (('muse', 'req'), 'm-'))):
            rid += f'-{t:%m%d%H%M}'   # 같은 날을 다시 물으면 앞 물음의 답을 새 답으로 읽지 않게
        ids[who] = rid
        r = {'id': rid, 'to': who, 'kind': 'council', 'rules': 'work', 'want': 'json', 'job': 'council_seats',
             'title': f'대세 협의체 {day} — {name} {role}', 'deadline': op.get('decide_at'), 'timeout_min': 40,
             'prompt': seat_prompt(who, D)}
        if model:
            r['model'] = model
        reqs.append(r)
    op['ids'] = ids
    op['asked_at'] = stamp(t)
    op['fable_id'] = f'{stem}-stance-fable-{t:%m%d%H%M}'
    op['paths'] = {'gpt': f'core/agents/tasks/out/{ids["gpt"]}.gpt.json', 'gemini': f'core/agents/tasks/out/{ids["gemini"]}.gemini.json',
                   'muse': f'core/agents/muse/out/m-{ids["muse"]}.md'}
    if dry:
        return op, reqs
    for r in reqs:
        write(os.path.join(hub, 'core', 'agents', 'tasks', 'req', r['id'] + '.json'), r)
    sys.path.insert(0, os.path.join(hub, 'core', 'wealth'))
    import wbase as B  # noqa
    B.task_file(hub, 'b', *first_task(day, op['fable_id']), t)
    write(sdir(hub, 'open', f'{day}.json'), op)
    print(f'대세 협의체 {day}: 세 자리와 페이블 첫 의견 요청 — 결정 {op.get("decide_at")}')
    return op


# ───────────────────────── decide — Fable 일감
def _parse(txt):
    if isinstance(txt, dict):
        return txt
    s = str(txt or '')
    a, b = s.find('{'), s.rfind('}')
    if a < 0 or b <= a:
        return None
    try:
        return json.loads(s[a:b + 1])
    except ValueError:
        pass
    best, dec = None, json.JSONDecoder()   # 앞뒤 설명 글에 중괄호가 섞인 답 — 읽히는 가장 큰 덩어리
    i = a
    while i >= 0:
        try:
            j, end = dec.raw_decode(s, i)
            if isinstance(j, dict) and (best is None or end - i > best[1]):
                best = (j, end - i)
            i = s.find('{', end)
        except ValueError:
            i = s.find('{', i + 1)
    return best[0] if best else None


def collect(hub, op):
    got = {}
    for who, name, role, _ in SEATS:
        src = (op.get('paths') or {}).get(who) or ''
        raw = None
        for cand in (src, src.replace('.json', '.md')):
            fp = os.path.join(hub, cand)
            if cand and os.path.exists(fp):
                raw = open(fp, encoding='utf-8').read()
                break
        j = _parse(raw) if raw else None
        if isinstance(j, dict) and 'result' in j and not j.get('direction'):
            j = _parse(j['result']) or j
        rec = {'who': who, 'name': name, 'role': role, 'src': src}
        if isinstance(j, dict) and j.get('direction'):
            rec.update(state='참석', view={k: j.get(k) for k in FRAME})
        else:
            rec.update(state='불참', why='마감까지 결과 없음' if not raw else '결과를 JSON 틀로 못 읽음')
        got[who] = rec
    return got


def radar_ready(hub, op):
    need = op.get('wait_radar') or []
    if not need:
        return True, []
    d0 = dt.date.fromisoformat(op['day'])
    cards, ev = radar_cards(hub, op['day'], (d0 + dt.timedelta(days=1)).isoformat())   # earn_big과 같은 창(그날~다음 날) — 뒤 회차 카드로 기다림이 풀리지 않게
    have = {x.get('ticker') for x in cards}   # briefs 또는 handoff 카드(12/20 — 판정 한 줄 'call' 이벤트만으로는 기다림을 끝내지 않음)
    miss = [s for s in need if s not in have]
    return not miss, miss


def regime_edge(hub):
    """시장국면이 기준에 따라 답이 갈리는 날이면 {고를 수 있는 답 id: 이름}. 아니면 빈 표(12/25 석스님 "판단이 필요한 부분은 당연히 연산 자원을 적절히 활용해야해")."""
    v = load(os.path.join(hub, 'regime', 'verdict.json'), {}) or {}
    side = [a for a in v.get('alternatives') or [] if a.get('entry') and a['entry'] != (v.get('stance') or {}).get('entry')]
    return {v['verdict']: v['label'], **{a['id']: a['label'] for a in side}} if v.get('usable') and side else {}


def edge_text(hub):
    pick = regime_edge(hub)
    if not pick:
        return ''
    v = load(os.path.join(hub, 'regime', 'verdict.json'), {}) or {}
    ways = [f"정한 기준(하락 10%, 반등 5%) → {v['label']}"] + [f"{a['text']} 바꾸면 → {a['label']}" for a in v['alternatives']]
    return (f"\n- 대세를 **정한 뒤에** 하나 더(대세를 이 답에 맞추지 않는다): 시장국면 앱이 {v['asof']} 종가에서 기준을 조금만 바꿔도 새로 사도 되는지가 달라진다. {' · '.join(ways)}. "
            f"코드로는 어느 쪽인지 정할 수 없으니 위 재료와 자리 의견으로 지금 시장이 어느 쪽에 가까운지 판단해 같은 파일에 "
            f"\"regime_edge\":{{\"pick\":\"{'|'.join(pick)}\",\"conf\":정수,\"why\":\"처음 보는 사람도 알아듣는 한 문장\"}}를 더한다({', '.join(f'{k}={n}' for k, n in pick.items())}). "
            f"가리기 어려우면 앱의 지금 답 {v['verdict']}를 고르고 conf를 50 가까이 적는다. 시장국면의 답은 바뀌지 않고 이 확인이 답 옆에 붙는다.")


def decide(hub, day, t=None, force=False, dry=False):
    t = t or now()
    op = opened(hub, day)
    if not op or not op.get('ids'):
        print(f'{day}: 요청 기록 없음 — decide 건너뜀')
        return None
    if op.get('task') and not force:
        return op
    seats = collect(hub, op)
    came = [r['name'] for r in seats.values() if r['state'] == '참석']
    due = stamp(t) >= str(op.get('decide_at') or '')
    if not force and not due:
        return None   # 다 와도 정한 시각까지 기다림(레이더 카드 — 0512 일감 3)
    ok, miss = radar_ready(hub, op)
    if not dry:   # 실적 레이더가 늦으면 다시 묶음(새 카드 반영) — 콜 풀이 없으면 '콜 풀이 대기'
        dossier(hub, day, t)
        write(sdir(hub, 'seats', f'{day}.json'), {'day': day, 'at': stamp(t), 'seats': seats})
    note = ('' if ok else f"레이더 콜 풀이 대기: {', '.join(miss)} — 숫자·가이던스만으로 정하고 log에 '콜 풀이 대기'로 적는다. ")
    rel = f'core/stance'
    if op.get('fable_id'):
        if first_bad(hub, op):   # 첫 의견 일감이 늦거나 빠졌으면 결정하는 자리가 다른 의견을 열기 전에 먼저 적음
            note += f"**다른 의견을 열기 전에 먼저 할 것**: {first_how(day, op['fable_id'])} 이 파일을 커밋한 다음에 자리 의견을 열고, log에 \"first_late\":true(다른 답이 온 뒤에 적음)를 더한다. "
        note += (f"페이블의 첫 의견 `{first_path(day)}`와 다른 자리 의견을 견주어 최종을 정한다. 최종의 phase나 direction이 첫 의견과 다르면 log와 current에 \"turned\":\"무엇을 보고 바꿨는지 한 줄\"을 반드시 더한다. ")
    gone = [n for w, n, _r, _m in SEATS if w in REQUIRED and (seats.get(w) or {}).get('state') != '참석']
    prov = bool(gone) and not emergency(op)   # 급한 날은 남은 위원끼리 확정(12/24 석스님)
    if gone:   # 잠정으로 가기 전에 다른 PC에서 그 자리를 먼저 다시 불러 봄
        note += ("빠진 자리를 먼저 다시 부른다(seoks-cli-agents): " + ("아스트라는 집 PC → 학교 PC(생명과학연구실) 순서로 codex에 같은 물음(`core/stance/ask/" + day + ".md`)을 하고 "
                 f"답을 `{rel}/seats/{day}.json`의 gpt 칸(state '참석', by 'codex@집|학교')에 넣는다. " if '아스트라' in gone else '')
                 + ("네온은 집 PC agy로만 부른다(학교 PC agy엔 투자 내용을 보내지 않음 — 학교 보안 프로그램). " if '네온' in gone else '')
                 + "다시 불러 모두 앉았으면 잠정이 아니라 평소대로 확정한다. ")
    pv = provisional_before(hub, day)
    if pv and prov:
        note += f"앞 회차의 잠정 결론 `{rel}/log/{pv['day']}.json`이 있지만 이번에도 꼭 앉을 자리가 빠져 **잠정을 이어 간다**(changed에 '잠정 유지 — {pv['day']}부터' 한 줄). "
    elif pv:
        note += f"앞 회차의 다 못 본 결론 `{rel}/log/{pv['day']}.json`을 함께 읽고, 이번에 확정한다(유지·수정 어느 쪽이든 changed에 '잠정 {pv['day']} → 확정' 한 줄). "

    if prov:
        note += (f"**꼭 앉아야 할 자리({', '.join(gone)})가 빠졌다 — 이번 결론은 잠정이다.** `{rel}/current.json`은 고치지 않고 `{rel}/log/{day}.json` 한 파일만 쓰며, "
                 f"거기에 \"provisional\": true, \"missing\": {json.dumps(gone, ensure_ascii=False)}를 더한다. 서버는 잠정 결론을 앱 비중·매수·매도 답에 반영하지 않고, 다음 회차가 다시 열어 확정한다. ")
    if gone and not prov:
        note += (f"다시 불러도 {', '.join(gone)}이 빠지면, 급한 날(지수 ±{BIG}% 또는 무효 조건)이라 **남은 위원끼리 확정한다**(석스님 12/24) — 평소대로 두 파일을 쓰고 "
                 f"\"recheck\": {json.dumps(gone, ensure_ascii=False)}를 더하며, changed 끝에 '(빠진 위원: {', '.join(gone)} — 돌아오면 다시 봄)'을 붙인다. ")
    two = f'`{rel}/log/{day}.json` 한 파일만' if prov else f'`{rel}/current.json`과 `{rel}/log/{day}.json` 두 파일만'
    title = f'대세 협의체 결정 {day}'
    body = f"""# {title} (자동 — 서버 core/stance/stance.py decide)
- 보낸 곳: hq(서버 코드)
- 받는 곳: b
- 급함: 즉시
- 할 때: 바로
- 모델: top
- 상한: 웹 검색 3회 · 계정 B 사용량 약 4% 안 · API 0
- 자리: {', '.join(came) or '없음'} 참석 · {len(SEATS) - len(came)}자리 불참
- 할 일: 먼저 `core/future/MOTTO.md`(석스님의 기본 모토)를 읽는다. JUDGE.md 17절대로 Fable 자리가 시장 대세를 정한다. 허브 `{rel}/dossier/{day}.md`(재료 — 펀더는 실적 레이더 중심)·`{rel}/seats/{day}.json`(자리 의견, '불참'이면 그 자리 없이)·`{rel}/current.json`(지금 대세)과 비공개 장부 seoks-ledger `wealth/stance/{day}/words.json`(텔레그램·X·유료 기사 카드와 리포트 카드의 요지. 없으면 없이)·`lane.json`(다른 앱이 보낸 정보. 참고만)을 읽고, 글 카드는 참고 자료라 출처가 하나뿐인 주장은 확정된 사실로 쓰지 않고 그 요지와 출처 이름을 공개 파일에 옮기지 않는다. 풍향계와 글이 네 결론과 반대면 받아들이지 않은 이유를 why.all에 한 문장 적는다. 자리 의견은 받되 독립으로 판단한다. {note}
  **{two}** 같은 내용으로 쓴다: {{"day":"{day}","at","by":"fable"|"opus×2","phase":"{'|'.join(PHASES)}","direction":"{'|'.join(DIRS)}","conf":정수,"changed":"바뀐 점 한 줄(유지면 '유지 — 까닭')","why":{{"fund","senti","macro","all"}},"valid_until":"YYYY-MM-DD","invalid_if":[{{"what":"SPY|QQQ|^GSPC|^NDX|vix|hy|fg|a50|dgs10","op":"<|>","value":숫자,"text":"쉬운 말"}}],"confirm_if":["…"],"alarm":"","seats":{{"gpt":"한 줄","gemini":"한 줄","muse":"한 줄"}},"next":"다음 협의체(토 07:00 정기 또는 조건)"}}.
  invalid_if는 코드가 재는 숫자 2~4개(stance.py measure_now가 읽는 what만). Fable이 안 되면 Opus 둘을 서로 안 보게 띄워 합치고 by를 'opus×2' — Fable도 꼭 앉는 자리라 이때는 잠정(provisional true, missing에 'Fable', current.json은 그대로). 행동 요령·트리거·알림·화면은 건드리지 않는다 — 반영은 서버 apply가 낸 다음 일감(Opus).{edge_text(hub)}
- 지킬 것: 공개 허브라 보유·계좌·비중을 쓰지 않는다(시장 판단만). 시장 폭 숫자(상승·하락 종목 수·50일선 위 비율)를 글에 쓰면 그 줄의 기준일(dossier '시장 내부' asof)을 함께 적는다 — 판정일보다 앞선 날이면 'MM/DD 기준'으로(12/22 B 지적: 12/18 판정 글에 12/17 줄). **커밋하기 전에** `python3 core/stance/stance.py lint --day {day} --ledger <장부>` 0(비공개 글의 문장이나 출처 이름이 옮겨졌는지도 봄).
- 실적·매크로 발표·지수 종가 같은 사실은 판단 전에 `python3 core/share/facts.py tell --as stance`로 꼭 한 번 본다(의견 없음. 받은 기록 `core/share/seen/told/`도 커밋).
- 결정을 커밋한 **뒤에** 다른 앱이 본 것을 읽는다(`core/share/README.md`): `python3 core/share/board.py read stance --of {rel}/log/{day}.json` → `core/share/seen/` 커밋. 남길 말이 있을 때만 `board.py answer stance …`(`core/share/answers/` 커밋). 이것 때문에 방금 낸 결정을 바꾸지 않는다.
- 장부 `lane.json`에 있는 것마다 어떻게 썼는지 남긴다: `python3 core/share/lane.py used stance <id> --rev <판> --did 반영|참고|안씀 --where <반영이면 어느 칸> --why "한 줄 이유" --ledger <장부>`(off가 true면 자료에서 빼고 답만). 장부 `share/lane`을 커밋한다. 이번 일을 장기기억의 틀로 풀었으면 `python3 core/thesis/brain_read.py interpret --pub stance --ed {day} …`로 세 줄 안에서 남긴다(확인일에 맞았는지 채점. 장부 `frames/reads.jsonl`과 허브 `core/thesis/brain_use.jsonl`도 커밋).

## 막힌 것
없음
"""
    if dry:
        return {'seats': seats, 'task': body}
    sys.path.insert(0, os.path.join(hub, 'core', 'wealth'))
    import wbase as B  # noqa
    p = B.task_file(hub, 'b', title, body, t)
    op['task'] = os.path.relpath(p, hub) if p else op.get('task') or '이미 있음'
    op['decided_ask_at'] = stamp(t)
    op['seats_came'] = came
    if op.get('fable_id'):
        op['first_late'] = bool(first_bad(hub, op))   # 다른 의견을 모은 때에 페이블의 첫 의견이 아직 없었음 — 따로 낸 의견이라고 할 수 없어 기록에 남김
    op['provisional'] = gone if prov else []    # 다시 돌 때마다 새로 적음(옛 잠정 표시가 남지 않게)
    op['recheck'] = gone if (gone and not prov) else []
    # 급한 날 빠진 위원 없이 확정한 결론을, 그 위원이 돌아온 이번 회차가 다시 봄 — 국면·방향이 달라지면 카드가 '[대세 고침]'으로 바로 알림, 같으면 카드 없음
    op['revisit'] = ({'day': pv['day'], 'phase': pv.get('phase'), 'direction': pv.get('direction'), 'missing': pv.get('recheck')}
                     if pv and pv.get('recheck') and not gone else None)
    op['cur_before'] = load(sdir(hub, 'current.json'), {}) or {}   # 잠정 회차에 current가 바뀌면 apply가 되돌림
    write(sdir(hub, 'open', f'{day}.json'), op)
    print(f'{day}: 결정 일감 {"씀" if p else "이미 있음"} · 참석 {len(came)}/{len(SEATS)}')
    return op


# ───────────────────────── lint — 결정 모양 점검
def bad_fields(cur):
    """결정(current·log) 한 장에서 틀린 칸 이름 목록."""
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf')
    cur, bad = cur if isinstance(cur, dict) else {}, []
    if cur.get('phase') not in PHASES:
        bad.append('phase')
    if cur.get('direction') not in DIRS:
        bad.append('direction')
    if not num(cur.get('conf')) or not 0 <= cur['conf'] <= 100:
        bad.append('conf(0~100)')
    try:
        dt.date.fromisoformat(str(cur.get('valid_until')))
    except ValueError:
        bad.append('valid_until(YYYY-MM-DD)')
    al = [c for c in cur.get('invalid_if') or [] if isinstance(c, dict)]
    inv = [c for c in al if c.get('op') in ('<', '>', '<=', '>=') and num(c.get('value')) and str(c.get('what')) in MEASURABLE]
    if not 2 <= len(inv) <= 4:
        bad.append('invalid_if(잴 수 있는 숫자 2~4개)')
    elif len(inv) < len(al):
        bad.append('invalid_if(코드가 못 재는 줄: ' + ', '.join(str(c.get('what')) for c in al if c not in inv) + ')')
    return bad


def leaked(L, day, lg):
    """비공개 글·리포트의 문장이나 출처 이름이 공개 결정문에 옮겨졌나 — 빈칸을 뺀 열다섯 글자가 이어서 같거나 출처 이름이 그대로 있으면 걸림."""
    if not L or not isinstance(lg, dict):
        return []
    d = os.path.join(L, 'wealth', 'stance', str(day))
    w, ln = load(os.path.join(d, 'words.json'), {}) or {}, load(os.path.join(d, 'lane.json'), {}) or {}
    flat = lambda x: re.sub(r'\s+', '', str(x or ''))   # noqa: E731
    pub = flat(json.dumps(lg, ensure_ascii=False))
    said = [c.get('claim') for c in w.get('cards') or []] + [r.get('thesis') for r in w.get('reports') or []] + [x.get('line') for x in ln.get('items') or [] if not x.get('open')]
    hit = [str(x)[:20] for x in said if any(flat(x)[i:i + 15] in pub for i in range(max(0, len(flat(x)) - 14)))]
    names = {n for c in w.get('cards') or [] for n in c.get('rooms') or [] if len(flat(n)) >= 4}   # 언론사와 공개 X 이름은 세지 않음
    return hit + sorted(n for n in names if flat(n) in pub)


def lint(hub, day=None, L=None):
    cur = load(sdir(hub, 'current.json'), {}) or {}
    bad = bad_fields(cur)
    if day:
        lg = load(sdir(hub, 'log', f'{day}.json'))
        if not isinstance(lg, dict):
            bad.append(f'log/{day}.json 없음·못 읽음')
        elif lg.get('provisional'):   # 잠정은 current를 안 바꿈 — log 모양 + 빠진 자리가 기록과 같은지 + current가 그대로인지
            bad = [x for x in bad if x != 'day'] + bad_fields(lg)
            if lg.get('provisional') is not True:
                bad.append('provisional(true)')
            if lg.get('day') != day:
                bad.append('log day')
            want = (opened(hub, day) or {}).get('provisional')
            if not lg.get('missing') or (want and sorted(lg['missing']) != sorted(want)):
                bad.append(f"missing(빠진 자리 {', '.join(want or []) or '?'})")
            before = (opened(hub, day) or {}).get('cur_before')
            if before is not None and before != cur:
                bad.append('잠정인데 current.json이 바뀜')
        elif any(lg.get(k) != cur.get(k) for k in ('day', 'phase', 'direction', 'conf', 'valid_until', 'invalid_if')):
            bad.append(f'current와 log/{day}가 다름')
        bad += first_bad(hub, opened(hub, day), lg) if isinstance(lg, dict) else []
        bad += [f'비공개 글이 옮겨짐: {x}' for x in leaked(L, day, lg)]
        e = lg.get('regime_edge') if isinstance(lg, dict) else None
        if e is not None and not (isinstance(e, dict) and e.get('pick') in REGIMES and e.get('why') and isinstance(e.get('conf'), (int, float)) and 0 <= e['conf'] <= 100):
            bad.append('regime_edge(pick·conf·why)')
        if cur.get('day') != day and not (isinstance(lg, dict) and lg.get('provisional')):
            bad.append('day')
    print('대세 모양: ' + ('좋음' if not bad else '고칠 것 ' + ', '.join(bad)))
    return len(bad)


# ───────────────────────── apply — 결정 → Opus 반영 일감 · 대세 카드
def card_text(cur, todo=None):
    """대세 카드 글 — 틀은 core/wealth/tg_forms.py stance_card(텔레그램 틀 셋, 12/18 05:08)."""
    sys.path.insert(0, os.path.join(HUB0, 'core', 'wealth'))
    import tg_forms as TF  # noqa
    return TF.stance_card(cur, (todo or {}).get('rows'), (todo or {}).get('note'))


def apply(hub, L, day, t=None, dry=False):
    t = t or now()
    op = opened(hub, day) or {}
    dec = load(sdir(hub, 'log', f'{day}.json'))
    if not dec:
        return None
    if not dec.get('provisional') and dec.get('by') not in (None, 'fable') and day >= FABLE_FROM:   # Fable도 꼭 앉는 자리 — Opus 둘이 대신 정한 것은 잠정
        op = dict(op, provisional=list(dict.fromkeys([*(op.get('provisional') or []), 'Fable'])))
    if dec.get('provisional') or op.get('provisional'):   # 잠정 — 앱 비중·매수·매도 답·카드에 반영하지 않음(다음 회차가 확정)
        # 서버가 직접 지킴(12/24 아스트라): 기록(open)이 잠정인데 log에 표시가 빠졌거나, current.json까지 바뀌었으면 되돌리고 경보
        before = op.get('cur_before')
        cur = load(sdir(hub, 'current.json'), {}) or {}
        if not dry and before is not None and before != cur and str(cur.get('day') or '') <= day:   # 그 뒤 회차가 확정한 대세까지 되돌리지 않게(12/25 아스트라)
            write(sdir(hub, 'current.json'), before)
            _alarm(hub, '대세-잠정인데-current-바뀜', f'{day} 잠정 회차에서 current.json이 바뀌어 서버가 되돌림', 'log만 쓰게 한 결정 일감을 다시 보고, 되돌린 current가 맞는지 확인', t)
        if not dry and not dec.get('provisional'):
            _alarm(hub, '대세-잠정표시-빠짐', f"{day} {'·'.join(op.get('provisional') or [])} 자리가 빠진 잠정 회차인데 log에 provisional이 없음 — 반영을 멈춤", f'core/stance/log/{day}.json에 "provisional": true와 missing을 넣음(판단은 바꾸지 않음)', t)
        print(f"{day}: 잠정 결론(빠진 자리 {', '.join(dec.get('missing') or op.get('provisional') or [])}) — 반영·카드 안 함")
        return None
    if {'phase', 'direction'} & set(bad_fields(dec)):   # 국면·방향이 틀이 아니면 행동 요령·카드로 넘기지 않음
        print(f'{day}: 결정 모양이 틀림({", ".join(bad_fields(dec))}) — 반영·카드 멈춤')
        if not dry:
            sys.path.insert(0, os.path.join(hub, 'core', 'wealth'))
            import wbase as B  # noqa
            B.task_file(hub, 'b', f'대세 결정 모양 고침 {day}', f"# 대세 결정 모양 고침 {day}\n- 보낸 곳: 서버 stance-apply(자동) · 받는 곳: b · 급함: 즉시\n- 할 때: 바로\n- 모델: judge\n"
                        f"- 할 일: core/stance/log/{day}.json·current.json의 {', '.join(bad_fields(dec))} 칸을 틀대로 고치고(판단은 바꾸지 않음) `python3 core/stance/stance.py lint --day {day}` 0. 고치면 서버가 반영을 이어 간다.\n\n## 막힌 것\n없음\n", t)
        return None
    if not op.get('apply_task'):
        title = f'대세 반영 {day}'
        body = f"""# {title} (자동 — 서버 core/stance/stance.py apply)
- 보낸 곳: hq(서버 코드)
- 받는 곳: b
- 급함: 즉시
- 할 때: 바로
- 실행: B만
- 모델: judge
- 상한: 웹 검색 0회 · 계정 B 사용량 약 5% 안 · API 0
- 할 일: JUDGE.md 17절 '행동 요령은 대세에서 나온다'대로 Opus가 반영한다(결정은 바꾸지 않음). 허브 `core/stance/log/{day}.json`을 읽고 비공개 장부(seoks-ledger, add_repo push)에서
  ① 계좌 등급별 행동 요령 다시 짜기 — a1 기동 계좌는 대세대로 비중·베타, 가족 장기 계좌(a2~a9)는 바닥·꼭지가 아니면 보유를 팔지 않고 새 납입 방향만.
  ② `wealth/triggers.json` 모든 트리거에 `stance_gate`(살아 있을 대세 방향 목록, 예 ["공격","중립"])를 단다 — 지금 대세와 어긋난 트리거는 trigger_watch가 '대세 대기'로 쉬게 함. 같은 축 반대 방향 공존 금지(4절 린트), 묶음·개별 한 장. 오늘 아침 '행동 요령 충돌' 협의체 결정과 겹치면 그 결정을 따르고 대세는 그 위에.
  ③ 장부 `wealth/stance/{day}/todo.json` = {{"day":"{day}","rows":[{{"account":"계좌 별칭","ticker","from_pct","to_pct","shares","price","why"}}]}} — 계좌 번호·원화 잔고·평가 금액 금지(별칭만). 이 파일이 생기면 서버 stance tick이 텔레그램·앱 푸시로 대세 카드를 본문 그대로 보낸다.
  ④ `python3 core/wealth/judge_lint.py triggers <장부>/wealth/triggers.json` 막음 0.
  ⑤ 보유 종목 상대 강도 안건(17절, 석스님 12/18 05:20) — 장부 `wealth/stance/{day}/relstrength.json`(없으면 `python3 core/wealth/relstrength.py run --ledger <장부> --day {day}`)의 종목마다 원인 셋(회사 소식·업종·시장 요인 성장/가치·금리)을 나누고 산 이유(논리 카드)가 그대로인지 본 뒤 유지·비중 조정·교체(무엇으로) 가운데 하나와 까닭을 같은 파일 `rows[].결론`에 쓴다. 공격 계좌(a1)는 '공격 계좌 기회비용'도 견준다. 이미 걸린 교체 트리거가 있으면 함께 판단(어긋나면 하나로). 비중·교체가 나오면 ③ todo.json 줄로 — 개별 알림은 만들지 않고 대세 카드 한 장에 담는다.
  ⑥ **원칙 계좌(accounts.json `rule` 참)의 포트 v2 자리(축 SMH·QQQ, 회전 3자리, 빈자리 BIL)는 포트 v2 주문표만 따른다**(헌장 1절 — 기준판이 대세보다 위). ①~③·⑤에서 이 자리를 사고파는 줄을 todo.json에 만들지 않는다. 대세와 어긋나면 허브 `core/criteria/log.jsonl`에 `kind: "부딪침"` 한 줄(판단일·기준판 번호·자산, 같은 것은 한 번만).
- 지킬 것: 공개 허브·편지에는 종목·비중·계좌를 쓰지 않는다(줄 수만).

## 막힌 것
없음
"""
        if not dry:
            sys.path.insert(0, os.path.join(hub, 'core', 'wealth'))
            import wbase as B  # noqa
            p = B.task_file(hub, 'b', title, body, t)
            op['apply_task'] = os.path.relpath(p, hub) if p else '이미 있음'
            op['applied_at'] = stamp(t)
            write(sdir(hub, 'open', f'{day}.json'), op)
        print(f'{day}: 반영 일감 씀')
    return card(hub, L, day, t, dry=dry)


def _when(s, t):
    """시각 글 → datetime(KST). 못 읽으면 t."""
    try:
        d = dt.datetime.fromisoformat(str(s))
        return d if d.tzinfo else d.replace(tzinfo=KST)
    except ValueError:
        return t


def card(hub, L, day, t=None, dry=False, force=False):
    """대세 카드 — 장부 alerts.jsonl 한 줄(push.py가 앱 푸시 + 텔레그램 본문 그대로). 표가 오거나 기다림이 끝나면."""
    t = t or now()
    if not L:
        return None
    op = opened(hub, day) or {}
    cur = load(sdir(hub, 'log', f'{day}.json')) or {}
    if not cur:
        return None
    if op.get('no_card') and not force:   # 늦게 정한 지난 판(12/20 — 12/18 회차): 카드·푸시 안 보냄
        return None
    rv = op.get('revisit') or {}
    fixed = bool(rv) and (rv.get('phase'), rv.get('direction')) != (cur.get('phase'), cur.get('direction'))
    if rv and not fixed and not force:   # 빠졌던 위원이 돌아와 다시 봤는데 전체 의견이 같음 — 따로 알리지 않음(석스님 12/24)
        return None
    sent = load(os.path.join(L, 'wealth', 'stance', day, 'card.json'), {}) or {}
    todo = load(os.path.join(L, 'wealth', 'stance', day, 'todo.json'))
    late = stamp(t) >= stamp(_when(op.get('applied_at') or cur.get('at'), t) + dt.timedelta(minutes=CARD_WAIT_MIN))
    if sent.get('full') or (sent.get('first') and not todo):
        return None
    if not (todo or late or force):
        return None
    sys.path.insert(0, os.path.join(hub, 'core', 'wealth'))
    import wbase as B  # noqa
    kind = 'full' if todo else 'first'
    if sent.get('first') and todo:
        kind = 'table'
    text = card_text(cur, todo) if kind != 'table' else '[대세] 계좌별 지금 할 일 (앞 카드에 이어)\n' + card_text(cur, todo).split('계좌별 지금 할 일', 1)[-1]
    if fixed and kind != 'table':
        text = (f"[대세 고침] {rv.get('day')}에 {', '.join(rv.get('missing') or [])} 없이 정한 결론({rv.get('phase')}·{rv.get('direction')})을 "
                f"빠졌던 위원의 의견까지 받아 다시 봤더니 바뀌었습니다. 고친 결론은 아래와 같습니다.\n") + text
    rid = B.alert_id('stance', day, kind)
    rec = {'id': rid, 'at': stamp(t), 'send_at': stamp(t), 'src': 'stance', 'kind': 'stance', 'target': f'stance:{day}',
           'level': 'strong' if fixed or cur.get('alarm') or ('유지' not in str(cur.get('changed') or '')) else 'mid', 'loud': bool(cur.get('alarm')) or fixed,
           'title': (f"[대세 고침] {rv.get('phase')}·{rv.get('direction')} → " if fixed else '') + f"대세 {cur.get('phase')} · {cur.get('direction')} · 확신 {cur.get('conf')}%",
           'push': f"{cur.get('changed') or ''} · 근거 펀더/센티/매크로 · 무효 조건 " + ' / '.join(
               str(c.get('text') or '') for c in cur.get('invalid_if') or [] if isinstance(c, dict))[:150],
           'tg': text, 'url': '/wealth/#act'}
    if dry:
        print(text)
        return rec
    if B.queue_alert(L, rec):
        sent[kind if kind != 'table' else 'full'] = stamp(t)
        if kind == 'full':
            sent['first'] = sent.get('first') or stamp(t)
        write(os.path.join(L, 'wealth', 'stance', day, 'card.json'), sent)
        print(f'{day}: 대세 카드 {kind} 쌓음({len(text)}자)')
    return rec


# ───────────────────────── tick — 서버가 자주
def tick(hub, L=None, t=None, dry=False, only=None):
    """only: None(전부) | 'check' | 'decide' | 'apply' — 서버 작업 stance-check·stance-decide·stance-apply가 나눠 부름."""
    t = t or now()
    P, _ = _mods(hub)
    day = session_of(P, t).isoformat()
    waiting = False
    if only in (None, 'check') and 4 <= t.hour < 12 and t.weekday() in (1, 2, 3, 4, 5) and not opened(hub, day):
        rec = check(hub, t, dry=dry, L=L)   # 화~토 아침 — prices-daily 뒤 잇기로 돎(12/18 시각고침), 예비 07:50·08:10
        waiting = bool(rec and rec.get('wait'))
    for f in sorted(glob.glob(sdir(hub, 'open', '20*.json')))[-3:]:
        d = os.path.basename(f)[:10]
        op = load(f, {}) or {}
        if only in (None, 'check') and d == day and not op.get('ids') and not op.get('task') and not dry:
            print(f'{d}: 열다가 끊긴 회차 — 재료·요청부터 이어 감')   # open만 적고 재료·요청에서 죽으면 다음 회차가 '이미 열림'으로 끝나던 것
            if not load(sdir(hub, 'dossier', f'{d}.json')):
                dossier(hub, d, t, L=L)
            op = ask(hub, d, t) or op
        due = bool(op.get('decide_at')) and stamp(t) >= str(op.get('decide_at'))
        # stance-decide가 창 안에 못 돌면(12/19 08:40~ 서버 멈춤으로 12/18 회차 빠짐) 창이 더 긴 stance-apply가 대신 결정 일감을 냄
        if op.get('ids') and not op.get('task') and (only in (None, 'decide') or (only == 'apply' and due)):
            if due and not dry and not op.get('no_card') and t >= _when(op['decide_at'], t) + dt.timedelta(hours=LATE_H):
                op['no_card'] = f'늦은 결정(마감 +{LATE_H}시간 넘어 냄) — 지난 판이라 대세 카드·푸시 안 보냄'   # 두 번째 시각 12/20
                write(sdir(hub, 'open', f'{d}.json'), op)
            op = decide(hub, d, t, dry=dry) or op
        if only in (None, 'apply') and os.path.exists(sdir(hub, 'log', f'{d}.json')):
            apply(hub, L, d, t, dry=dry)
        if not dry and only in (None, 'decide', 'apply'):
            late_mail(hub, d, op, t)
    return 'wait' if waiting else None


LATE_H = 3   # 결정 마감 + 3시간에 log가 없으면 hq 편지(12/20 깊이 점검 — 12/18 대세가 기록 없이 빠졌던 것)


def late_mail(hub, d, op, t):
    """decide_at + LATE_H시간이 지났는데 core/stance/log/<d>.json이 없으면 hq에 한 번(같은 제목은 task_file이 다시 안 씀)."""
    da = op.get('decide_at')
    if not da or os.path.exists(sdir(hub, 'log', f'{d}.json')):
        return None
    if t < _when(da, t) + dt.timedelta(hours=LATE_H):
        return None
    sys.path.insert(0, os.path.join(hub, 'core', 'wealth'))
    import wbase as B  # noqa
    body = (f"# 대세 결정 기록 빠짐 {d}\n- 보낸 곳: 서버 stance(자동) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보\n"
            f"- 무엇: 대세 협의체 {d} 마감 {da}에서 {LATE_H}시간이 지났는데 `core/stance/log/{d}.json`이 없음 — 그날 대세가 채점에서 빠짐.\n"
            f"- 결정 일감: {op.get('task') or '안 만들어짐(stance-decide가 창 안에 못 돎)'}\n"
            f"- 대안: 일감이 있으면 B가 처리했는지 보고, 없으면 `python3 core/stance/stance.py decide --day {d} --now` 한 번(지난 판이면 open/{d}.json에 no_card 표시 — 카드 안 보냄).\n\n## 막힌 것\n없음\n")
    return B.task_file(hub, 'hq', f'대세 결정 기록 빠짐 {d}', body, t)


# ───────────────────────── watch — '열 조건인데 안 열림' 감시(12/18 시각고침 5)
WATCH_FROM = (8, 20)   # 이 시각(KST) 뒤에도 안 열렸으면 알림 — 예비 07:50·08:10이 다 지난 뒤


def watch(hub, t=None, dry=False):
    """화~토 아침: 마지막 세션 협의체가 '열 조건'(또는 풀 대기 중)인데 open/<날짜>.json이 없으면 hq 텔레그램 한 줄
    (core/notify/out → 서버 notify-relay). 하루 한 번(wait/<날짜>.json alerted). 끝 코드: 0 = 알림 보냄(놓침), 1 = 괜찮음."""
    t = t or now()
    P, LG = _mods(hub)
    if t.weekday() not in (1, 2, 3, 4, 5) or (t.hour, t.minute) < WATCH_FROM or t.hour >= 12:
        return 1
    day = session_of(P, t)
    if opened(hub, day.isoformat()):
        return 1
    wp = sdir(hub, 'wait', f'{day}.json')
    w = load(wp, {}) or {}
    if w.get('alerted'):
        return 1
    rec = check(hub, t, day.isoformat(), dry=True)
    if rec is None:            # 이미 열림·지난 세션
        return 1
    if rec.get('wait'):
        line = f"대세 협의체 {day}: {t:%H:%M}까지 안 열림 — 공동 시세 풀에 지수 종가가 아직 없음(풀 대기 {len(w.get('tries') or [])}번). prices-daily·pool.py를 봐 주세요."
    elif rec.get('why'):
        line = f"대세 협의체 {day}: 열 조건인데 {t:%H:%M}까지 안 열림 — {' / '.join(rec['why'])}. stance-check 실행 기록을 봐 주세요(손으로: stance.py check)."
    else:
        return 1               # 열 조건 아님 — 조용히
    print(line)
    if dry:
        return 0
    os.makedirs(os.path.join(hub, 'core', 'notify', 'out'), exist_ok=True)
    with open(os.path.join(hub, 'core', 'notify', 'out', f'{t:%Y%m%d-%H%M}-대세협의체-안열림.md'), 'w', encoding='utf-8') as f:
        f.write(line + '\n')
    w = load(wp, {}) or {'day': day.isoformat(), 'tries': []}
    w['alerted'] = stamp(t)
    write(wp, w)
    return 0


# ───────────────────────── 시험
def selftest():
    cur = {'day': '2026-12-17', 'phase': '중간(반등/조정)', 'direction': '중립', 'conf': 55, 'changed': '수비 → 중립',
           'why': {'fund': 'MU 가이던스 상향', 'senti': '공포탐욕 22', 'macro': '1월 인상 확률 높음'},
           'invalid_if': [{'what': 'SPY', 'op': '<', 'value': 600, 'text': 'SPY 600 아래'}], 'confirm_if': ['반등 4~7일째 +1.25%']}
    s = card_text(cur, {'rows': [{'account': '기동', 'ticker': 'QQQ', 'from_pct': 20, 'to_pct': 30, 'why': '대세 중립'}]})
    assert '계좌별 지금 할 일' in s and '무효 조건' in s and '펀더' in s
    assert _parse('앞 {"direction":"중립"} 뒤')['direction'] == '중립'
    print('selftest 통과')


def verify(hub, day, t, dry=False):
    """재확정 회차가 끝났는지(12/27 14:55 한 번짜리): 네온 참석 · 확정 log · current 일치 · 반영 일감. 안 됐으면 전략실 경보."""
    op, lg = opened(hub, day) or {}, load(sdir(hub, 'log', f'{day}.json'))
    cur = load(sdir(hub, 'current.json'), {}) or {}
    miss = []
    if '네온' not in (op.get('seats_came') or []):
        miss.append('네온 참석')
    if not isinstance(lg, dict) or lg.get('provisional'):
        miss.append('확정 log')
    elif cur.get('day') != day:
        miss.append('current 일치')
    if not op.get('apply_task'):
        miss.append('반영 일감')
    print(f"대세 재확정 {day}: " + ('끝' if not miss else '안 된 것 ' + ', '.join(miss)))
    if miss and not dry:
        _alarm(hub, '대세-재확정-안끝남', f"{day} 재확정 회차가 안 끝남({', '.join(miss)})", '28일 09:20 가족 계좌 계산 전에 네온을 다시 불러 확정·반영. 안 되면 계산은 앞 확정 판단으로 하고 그 사실을 보고에 적음', t)
    return 1 if miss else 0


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    hub = os.path.abspath(arg('--hub', HUB0))
    L = arg('--ledger')
    dry = '--dry' in sys.argv
    day = arg('--day')
    t = now()
    if cmd == 'check':
        check(hub, t, day, arg('--force'), dry, L=L)
    elif cmd == 'dossier':
        P, _ = _mods(hub)
        dossier(hub, day or session_of(P, t).isoformat(), t, dry, L=L)
    elif cmd == 'ask':
        P, _ = _mods(hub)
        ask(hub, day or session_of(P, t).isoformat(), t, dry)
    elif cmd == 'decide':
        P, _ = _mods(hub)
        decide(hub, day or session_of(P, t).isoformat(), t, '--now' in sys.argv, dry)
    elif cmd == 'apply':
        P, _ = _mods(hub)
        apply(hub, L, day or session_of(P, t).isoformat(), t, dry)
    elif cmd == 'card':
        card(hub, L, day, t, dry, force=True)
    elif cmd == 'lint':
        sys.exit(1 if lint(hub, day, L) else 0)
    elif cmd == 'verify':
        sys.exit(verify(hub, day, t, dry))
    elif cmd == 'tick':
        if tick(hub, L, t, dry, arg('--only')) == 'wait' and not dry:
            sys.exit(75)   # 풀 대기 — 실행기 retry가 15분 뒤 다시(jobs.json stance-check)
    elif cmd == 'watch':
        sys.exit(watch(hub, t, dry))
    elif cmd == 'selftest':
        selftest()
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == '__main__':
    main()
