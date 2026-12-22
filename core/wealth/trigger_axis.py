#!/usr/bin/env python3
"""트리거 축·충돌 규칙 (2026-12-18 석스님 "사자, 팔자가 한꺼번에 오면 이상한거 아냐?? 행동요령 로직 수정 요망" — 협의체 결정 K1~K11·린트 L1~L18).

정본: 비공개 장부 wealth/council-out/20261218-trigger-logic/decision.md · 원칙 요약 JUDGE.md 9절 '한 축 한 방향'.
쓰는 곳: judge_lint.py triggers(만들 때 막기) · trigger_watch.py(같은 날 반대 방향 묶음 알림·보류·다시 볼 조건) · 화면 wealth/panels.js(카드 한 장).

  - 축(axis): 같은 기초 묶음. 반도체 = SOXX·SMH·390390·381180(핵심, 노출 1). 개별주 MU·NVDA·AMD·AVGO·TSM·MRVL은 넓은 묶음(경고만).
  - 계좌 등급: 빠른 = a1 하나, 느린 = a2~a9.
  - 충돌은 '같은 날'이 아니라 조건 구간(축 기준 지수 가격)의 겹침 + 기간 겹침 + 방향 반대. 구간으로 못 바꾸면 겹치는 것으로 본다.
출력에 종목·비중을 찍지 않는다(id·규칙 번호만) — 공개 저장소 코드.
"""
import datetime as dt
import json
import math
import os
import re

AXES = {'semi': {'core': ('SOXX', 'SMH', '390390', '381180'), 'wide': ('MU', 'NVDA', 'AMD', 'AVGO', 'TSM', 'MRVL'), 'index': 'SOXX'}}
FAST = ('a1',)
SLOW = tuple(f'a{i}' for i in range(2, 10))
LIVE = ('대기', '발동', '확인 필요')
PRICE_CONDS = ('price_above', 'price_below', 'price_range', 'ma_gap', 'from_high')
# 가족 띠 문(band_hi)·계좌 상한(acct_cap) 숫자는 공개 코드에 두지 않는다 — 비공개 장부 wealth/axis_rules.json만(12/18 B 제안 A).
# 장부에 없으면 L8은 판정 보류(경고) + hq 편지(rules_letter).
RULE_KEYS = ('band_hi', 'acct_cap')
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOP_GAP, BOTTOM_GAP, BOTTOM_DD, TOP_SCORE = 15.0, -20.0, 40.0, 85.0
BAD_SAY = re.compile(r'아래.*위로|넘어 더 감')


def tick(s):
    """'KRX:390390' · 'MU 실적(한국 …)' → '390390' · 'MU'."""
    # 앞머리 거래소 표시(KRX:)만 떼고 맨 앞 종목만 — 설명 속 시각 'MU 실적(한국 07:00)'의 ':'에 속지 않게(두 번째 시각 044158)
    m = re.match(r'\s*(?:[A-Za-z]{2,8}:\s*)?([A-Za-z0-9.^-]+)', str(s or ''))
    return re.sub(r'^(\d[0-9A-Z]{5})\.K[SQ]$', r'\1', m.group(1).upper()) if m else ''   # 390390.KS도 같은 종목(cond_check.norm과 같게)


def axis_of(x):
    """→ (축, 'core'|'wide') 또는 (None, None). 장부 axis 칸이 우선, 없으면 대상(target) 종목으로(행동 글은 안 봄 — 옮기기 글에 축 종목이 섞여 헛 충돌)."""
    if x.get('axis') in AXES:
        return x['axis'], 'core'
    for ax, d in AXES.items():
        if tick(x.get('target')) in d['core']:
            return ax, 'core'
        if tick(x.get('target')) in d['wide']:
            return ax, 'wide'
    return None, None


def dir_of(x):
    """축 방향 +1(늘림)·−1(줄임)·0(같은 계좌 안 옮기기·확인)."""
    v = x.get('axis_dir')
    if v in (1, -1, 0):
        return v
    s = x.get('side')
    return {'buy': 1, 'sell': -1}.get(s, 0)


def accounts_of(x):
    a = x.get('accounts')
    if isinstance(a, list) and a:
        return [str(v) for v in a]
    return [str(x['account'])] if x.get('account') else []


def is_slow(a):
    return str(a) in SLOW


def fix_axis(x):
    """축 칸 채우기(--fix) — 대상·행동으로 알 수 있으면 axis·axis_dir를 적는다. 고친 칸 이름 목록."""
    if not isinstance(x, dict):
        return []
    ax, kind = axis_of(x)
    out = []
    if ax and kind == 'core':
        if x.get('axis') not in AXES:
            x['axis'] = ax
            out.append('axis')
        if x.get('axis_dir') not in (1, -1, 0) and x.get('side') in ('buy', 'sell', 'switch'):
            x['axis_dir'] = dir_of(x)
            out.append('axis_dir')
    return out


# ───────────── 조건 → 축 기준 지수 가격 구간 ─────────────
def interval(x, ref=None):
    """조건을 축 기준 지수(SOXX) 가격 구간 (lo, hi)로. 못 바꾸면 None(= 겹치는 것으로 침).
    ref = {'ma': {50: 값, 200: 값}, 'high': 52주 고점} — 없으면 이평·고점 조건은 None."""
    c = x.get('cond') if isinstance(x.get('cond'), dict) else None
    ax, _ = axis_of(x)
    if not c or not ax or tick(x.get('target')) != AXES[ax]['index']:
        return None
    ty, v = c.get('type'), c.get('value')
    ref = ref or {}
    try:
        if ty == 'price_below':
            return (float('-inf'), float(v))
        if ty == 'price_above':
            return (float(v), float('inf'))
        if ty == 'price_range':
            return (float(c['lo']), float(c['hi']))
        if ty == 'ma_gap':
            ma = (ref.get('ma') or {}).get(int(c.get('ma') or 200))
            if ma is None:
                return None
            lv = float(ma) * (1 + float(v) / 100)
            return (lv, float('inf')) if str(c.get('op', '>=')) in ('>=', '>', 'ge', '이상') else (float('-inf'), lv)
        if ty == 'from_high':
            hi = ref.get('high')
            return None if hi is None else (float('-inf'), float(hi) * (1 - float(v) / 100))
    except (TypeError, ValueError, KeyError):
        return None
    return None


def _overlap(a, b):
    if a is None or b is None:
        return True
    return max(a[0], b[0]) <= min(a[1], b[1])


def _span(x):
    s = str(x.get('made') or '')[:10] or '0000-00-00'
    e = str(x.get('until') or '')[:10] or '9999-12-31'
    return s, e


def _period_overlap(a, b):
    (s1, e1), (s2, e2) = _span(a), _span(b)
    return max(s1, s2) <= min(e1, e2)


def conflicts(trs, ref=None, only=None):
    """K1·K2 — 살아 있는 트리거 쌍 중 같은 축·반대 방향·기간 겹침·구간 겹침.
    → [(id1, id2, '차단'|'경고')]. only = 새로 만든 id 집합(있으면 그 id가 낀 쌍만)."""
    live = [x for x in trs if isinstance(x, dict) and (x.get('state') or '대기') in LIVE and axis_of(x)[0]]
    out = []
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            if only and a.get('id') not in only and b.get('id') not in only:
                continue
            if axis_of(a)[0] != axis_of(b)[0] or dir_of(a) * dir_of(b) != -1:
                continue
            s_, b_ = (a, b) if dir_of(a) == -1 else (b, a)
            if s_.get('thesis') is True and b_.get('funding') == 'new_cash':
                continue   # K7 — 논리 깨짐 줄이기가 울리면 감시가 그 축 새 납입 사자를 보류로 돌림(겹쳐도 한 방향)
            if not _period_overlap(a, b) or not _overlap(interval(a, ref), interval(b, ref)):
                continue
            A, Bc = accounts_of(a), accounts_of(b)
            same = bool(set(A) & set(Bc))
            both_slow = any(is_slow(v) for v in A) and any(is_slow(v) for v in Bc)   # 묶음에 빠른 계좌가 섞여도 느린 계좌끼리 부딪히면 차단
            wide = 'wide' in (axis_of(a)[1], axis_of(b)[1])
            out.append((a.get('id'), b.get('id'), '차단' if (same or both_slow) and not wide else '경고'))
    return out


def regime_of(cond):
    """트리거 조건선이 어느 구간인가(K3) — 모르면 None."""
    if not isinstance(cond, dict):
        return None
    ty, v = cond.get('type'), cond.get('value')
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    if ty == 'ma_gap' and int(cond.get('ma') or 200) == 200:
        if v >= TOP_GAP and str(cond.get('op', '>=')) in ('<=', '<', 'le', '이하'):
            return 'mid'   # '+15% 이하'는 꼭지가 아니라 그 아래(중간·바닥)에서 울리는 조건
        return 'top' if v >= TOP_GAP else 'bottom' if v <= BOTTOM_GAP else 'mid'
    if ty == 'from_high':
        return 'bottom' if v >= BOTTOM_DD else 'mid'
    if ty == 'indicator' and str(cond.get('what') or cond.get('key') or '') == 'top_score':
        return 'top' if v >= TOP_SCORE else 'mid'
    return None


# ───────────── 가족 축 비중(장부 db/daily 가장 새 날 — 느린 계좌만, 원화) ─────────────
CARRY_FILES, OLD_DAYS = 10, 14   # 빈 시세를 메울 때 뒤질 하루 한 장 수 · 종가가 이보다 묵으면 없는 셈


def _num(x):
    """유한한 수만 — 글자·NaN·무한대·참거짓은 None."""
    try:
        x = None if isinstance(x, bool) else float(x)
    except (TypeError, ValueError):
        return None
    return x if x is not None and math.isfinite(x) else None


def _val(r, day):
    """그 줄의 평가액 — 숫자가 아니거나 0 이하면 None(0으로 치지 않음). 수량 0은 0, 수량이 적혀 있는데 수가 아니거나 음수면 None.
    종가 날짜(px_date)가 없거나·못 읽거나·기준일보다 뒤거나·2주 넘게 묵었으면 None — 0~OLD_DAYS일만 믿는다(12/22 다10 두 번째)."""
    q = _num(r.get('qty'))
    if r.get('qty') is not None and (q is None or q < 0):
        return None
    if q == 0:
        return 0.0
    v = _num(r.get('value'))
    try:
        age = (dt.date.fromisoformat(str(day)[:10]) - dt.date.fromisoformat(str(r.get('px_date'))[:10])).days
    except ValueError:
        return None
    return v if v is not None and v > 0 and 0 <= age <= OLD_DAYS else None


def _last_unit(d, files, day, ticker, cur=None):
    """앞선 하루 한 장들(새것부터)에서 그 종목의 1주 평가액(평가액 ÷ 수량 — 통화 단위가 그대로) — 참고 비중용. 없으면 None."""
    for n in files:
        try:
            with open(os.path.join(d, n), encoding='utf-8') as fh:
                j = json.load(fh)
        except (OSError, ValueError):
            continue
        acc = j.get('accounts') if isinstance(j, dict) else None
        for a in acc.values() if isinstance(acc, dict) else []:
            rows = a.get('holdings') if isinstance(a, dict) else None
            for r in rows if isinstance(rows, list) else []:
                if isinstance(r, dict) and r.get('ticker') == ticker and (cur is None or r.get('cur') == cur):
                    v, q = _val(r, day), _num(r.get('qty'))
                    if v and q and q > 0:   # 수량이 빠졌거나 0·음수·글자면 1주 값을 못 냄 → 다음 줄·다음 장
                        return v / q
    return None


def family_weights(L, ax='semi', hub=None):
    """→ {'family': %, 'acct': {계좌: %}, 'value': {계좌: 평가액}, 'date': 날짜, 'band_hi', 'acct_cap'} 또는 None. 값이 없으면 None(0으로 치지 않음).
    'unsure' = 시세가 빈 줄이 있는 느린 계좌(12/22 다10). 최근 10장의 마지막 종가 × 지금 수량으로 메운 비중은 참고일 뿐이고, 메울 값도 없으면 그 계좌는 acct에서 뺀다 — 둘 다 한도를 지켰다는 근거가 못 되어 L8이 사자를 막는다.
    hub를 주면(서버 판정 경로) 장부 axis_rules가 비었을 때 hq 편지를 하루 한 번 쓴다."""
    if hub and not has_rules(axis_rules(L, ax)):
        rules_letter(hub, ax)
    d = os.path.join(L, 'wealth', 'db', 'daily')
    try:
        fs = sorted((n for n in os.listdir(d) if n.endswith('.json')), reverse=True)
        f = fs[0]
        with open(os.path.join(d, f), encoding='utf-8') as fh:
            j = json.load(fh)
    except (OSError, IndexError, ValueError):
        return None
    core = AXES[ax]['core']
    acct, val, tot, axv, unsure, gone = {}, {}, 0.0, 0.0, [], False
    if not isinstance(j, dict) or not isinstance(j.get('accounts'), dict):   # 파일은 있는데 모양이 깨짐(accounts가 없거나 null·[]도 — 기본값 {}로 바꾸기 전에 자료형부터, 12/22 다10 세 번째) → 모름(막음). 파일이 아예 없으면 위에서 None(경고)
        return {'family': None, 'acct': {}, 'value': {}, 'date': f[:-5], 'unsure': ['?'], **axis_rules(L, ax)}
    day = f[:10]
    for aid, a in j['accounts'].items():
        if not is_slow(aid):
            continue
        rows, cash = (a.get('holdings'), a.get('cash', {})) if isinstance(a, dict) else (None, None)   # 기본값을 넣지 않고 그대로 — holdings는 목록(빈 목록은 정상), cash는 칸이 아예 없거나 dict
        cs = [_num(c) for k, c in cash.items() if str(k).upper() in ('KRW', 'KRW_CASH', 'CASH')] if isinstance(cash, dict) else [None]   # 0은 정상, null·False·빈 글자는 모름
        if not isinstance(rows, list) or None in cs:   # 계좌·보유·현금 모양이 깨짐 → 그 계좌를 빼고 모름
            unsure.append(aid)
            gone = True
            continue
        v = s = 0.0
        lost = held = False
        for r in rows:
            if not isinstance(r, dict):
                lost = True
                continue
            x = _val(r, day)
            if x is None:
                if aid not in unsure:
                    unsure.append(aid)
                c = _last_unit(d, fs[1:1 + CARRY_FILES], day, r.get('ticker'), r.get('cur'))
                try:
                    x = c * float(r['qty']) if c else None
                except (KeyError, TypeError, ValueError):
                    x = None
                if x is None or not math.isfinite(x):
                    lost = True
                    continue
            v += x
            held = held or x > 0
            if tick(r.get('ticker')) in core:
                s += x
        v += sum(cs)
        if lost or v < 0 or (v == 0 and held):   # v < 0 = 현금이 보유보다 크게 음수 — 비중을 못 냄. 보유가 있는데 음수 현금과 딱 상쇄된 0도 같은 모름(빈 계좌가 아님)
            if aid not in unsure:
                unsure.append(aid)
            gone = True
            continue
        if v == 0:
            continue
        acct[aid], val[aid] = round(s / v * 100, 1), v
        tot, axv = tot + v, axv + s
    if tot <= 0:
        return {'family': None, 'acct': {}, 'value': {}, 'date': f[:-5], 'unsure': unsure, **axis_rules(L, ax)} if unsure else None
    return {'unsure': unsure, 'family': None if gone else round(axv / tot * 100, 1), 'acct': acct, 'value': val, 'date': f[:-5], **axis_rules(L, ax)}


def family_now(L, ax='semi'):
    """울릴 때 보는 가족 축 비중 — 하루 한 장의 1주 값에 지금 장부 수량·현금을 곱해 다시 셈(아침 표 뒤에 다른 느린 계좌에서 산 것이 빠지지 않게, 12/22 아스트라 8차).
    값 모르는 종목·원화가 아닌 줄·묵은 표·빠진 계좌가 있으면 'unsure'. 반올림하지 않음."""
    base = os.path.join(L, 'wealth', 'db')
    try:
        f = max(n for n in os.listdir(os.path.join(base, 'daily')) if n.endswith('.json'))
        with open(os.path.join(base, 'daily', f), encoding='utf-8') as fh:
            day = json.load(fh)['accounts']
        with open(os.path.join(base, 'holdings.json'), encoding='utf-8') as fh:
            now = json.load(fh)['accounts']
        old = (dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date() - dt.date.fromisoformat(f[:10])).days > 5
        unit, lo = {}, {}
        for a in day.values():
            for r in a.get('holdings') or []:
                v = _val(r, f[:10])
                if v and str(r.get('cur') or 'KRW').upper() == 'KRW':
                    k, u = tick(r.get('ticker')), v / float(r['qty'])
                    lo[k], unit[k] = min(lo.get(k, u), u), max(unit.get(k, u), u)
                    if unit[k] / lo[k] - 1 > .005:   # 같은 종목인데 1주 값이 다름 — 어느 쪽인지 모름
                        return None
        acct, val, tot, axv, unsure = {}, {}, 0.0, 0.0, [a for a in day if is_slow(a) and a not in now]
        for aid, a in now.items():
            if not is_slow(aid):
                continue
            v = s = 0.0
            for r in a.get('holdings') or []:
                k, q = tick(r.get('ticker')), float(r['qty'])
                if q == 0:
                    continue
                if q < 0 or k not in unit or str(r.get('cur') or 'KRW').upper() != 'KRW':
                    unsure.append(aid)
                    continue
                v += q * unit[k]
                s += q * unit[k] if k in AXES[ax]['core'] else 0.0
            for k, c in (a.get('cash') or {}).items():
                if float(c or 0) and str(k).upper() not in ('KRW', 'KRW_CASH', 'CASH'):
                    unsure.append(aid)
                else:
                    v += float(c or 0)
            if v > 0:
                acct[aid], val[aid] = s / v * 100, v
                tot, axv = tot + v, axv + s
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ZeroDivisionError):
        return None
    return {'unsure': sorted(set(unsure)) or (['묵은 평가표'] if old else []), 'family': axv / tot * 100 if tot > 0 else None, 'acct': acct, 'value': val, 'date': f[:-5], **axis_rules(L, ax)}


def axis_rules(L, ax='semi'):
    """비공개 장부 wealth/axis_rules.json {"semi": {"band_hi": 숫자, "acct_cap": 숫자}} — 있으면 이 파일의 첫 값 대신 쓴다(숫자는 장부에 두는 게 원칙, JUDGE.md 9절)."""
    try:
        with open(os.path.join(L, 'wealth', 'axis_rules.json'), encoding='utf-8') as fh:
            r = json.load(fh).get(ax) or {}
        return {k: float(r[k]) for k in RULE_KEYS if r.get(k) is not None}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def has_rules(fw):
    return bool(fw) and all(isinstance(fw.get(k), (int, float)) for k in RULE_KEYS)


def rules_letter(hub, ax='semi'):
    """장부 axis_rules가 없거나 칸이 빠짐 → 공개 hq inbox에 편지(숫자 없이, 같은 날 한 번). → 쓴 경로 또는 None."""
    try:
        import wbase as B
    except ImportError:
        return None
    t = B.now()
    return B.task_file(hub, 'hq', f'wealth-축상한-장부값없음-{ax}-{t:%m%d}', f"""# 자산관리사 — 축 상한 장부값 없음 ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버 자산관리사 축 린트(자동) · 받는 곳: hq · 급함: 다음 정기 · 종류: 알림
- 무엇: 비공개 장부 `wealth/axis_rules.json`의 `{ax}` 칸에 {'·'.join(RULE_KEYS)} 중 빠진 것이 있어 L8(가족 띠·계좌 상한) 판정을 보류함 — 사자 트리거는 막지도 통과시키지도 않고 경고로만 남김.
- 할 일: 장부에 그 칸을 채운다(숫자는 장부에만 — 공개 허브에 쓰지 않음).

## 막힌 것
없음
""", t)


def needs_band(x):
    """가족 띠를 보고 울리는 사자인가 — 느린 계좌 전부의 비중에 달려 있음."""
    return axis_of(x)[0] is not None and dir_of(x) == 1 and any(is_slow(a) for a in accounts_of(x))


def band_gate(x, fw):
    """울릴 때 보는 가족 띠·계좌 상한 문(JUDGE.md 9절 '사자를 막는 문', 린트 L8과 같은 기준) → 막는 까닭 또는 ''. 12/22 — 걸 때만 보고 울릴 때는 안 보던 것. 모르면 막음."""
    if not needs_band(x):
        return ''
    if not has_rules(fw) or fw.get('unsure') or fw.get('family') is None:
        return '가족 띠·계좌 상한 — 평가액이나 상한 값이 비어 확인 못 함'
    if fw['family'] > fw['band_hi'] or any(_over_cap(x, a, fw) for a in accounts_of(x) if is_slow(a)):
        return '가족 띠·계좌 상한을 넘어 지금은 쉼'
    return ''


def _over_cap(x, a, fw):
    """계좌 a가 이 사자를 받으면 계좌 상한을 넘나 — 묶음(children)이면 그 계좌 줄의 from·to로."""
    now = fw['acct'].get(a)
    if now is None:
        return True
    rows = [r for r in (x.get('children') or []) if isinstance(r, dict) and str(r.get('account')) == a] if isinstance(x.get('children'), list) else []
    r = rows[0] if rows else x
    try:
        add = max(0.0, float(r.get('to_pct') or 0) - float(now if r.get('from_pct') is None else r['from_pct']))
    except (TypeError, ValueError):
        add = 0.0   # 숫자가 아니면 지금 비중만으로 본다(예전엔 검사를 통째로 건너뜀)
    return now + add > fw['acct_cap']


def net_pp(xs, fw):
    """같은 원인으로 울린 트리거들의 가족 축 순변화(%p) — 기존 보유를 덜거나 더하는 칸(from_pct·to_pct, 묶음은 children)만.
    새 납입(funding=new_cash)은 금액을 몰라 따로 셈. → (순변화 %p 또는 None, 새 납입 장 수)."""
    if not fw:
        return None, 0
    tot = sum(fw['value'].values())
    if not tot or any(a not in fw['value'] for a in fw.get('unsure') or []):
        return None, sum(x.get('funding') == 'new_cash' for x in xs)   # 분모를 모름
    s, n_new, known = 0.0, 0, False
    for x in xs:
        if x.get('funding') == 'new_cash':
            n_new += 1
            continue
        rows = x.get('children') if isinstance(x.get('children'), list) and x['children'] else [x]
        for r in rows:
            a, f, t_ = str(r.get('account') or x.get('account') or ''), r.get('from_pct'), r.get('to_pct')
            if a not in fw['value'] or f is None or t_ is None:
                continue
            try:
                s += (float(t_) - float(f)) / 100 * fw['value'][a]
                known = True
            except (TypeError, ValueError):
                pass
    return (round(s / tot * 100, 1) if known else None), n_new


# ───────────── 린트(L1~L18 중 코드로 잴 수 있는 것) ─────────────
def lint(trs, ref=None, fw=None, only=None):
    """→ (막음 목록, 경고 목록) — 글은 'L번호 id(…)'만(종목·비중 없음). only = 새로 만든 id 집합."""
    block, warn = [], []
    ids = {x.get('id'): x for x in trs if isinstance(x, dict)}
    mine = (lambda x: x.get('id') in only) if only else (lambda x: True)
    for x in trs:
        if not isinstance(x, dict) or not mine(x):
            continue
        tid, st = x.get('id'), x.get('state') or ''
        alive = st in LIVE or st == '보류'
        ax, kind = axis_of(x)
        accs, d = accounts_of(x), dir_of(x)
        slow = any(is_slow(a) for a in accs)   # 묶음에 느린 계좌가 하나라도 있으면 느린 계좌 규칙을 적용
        c = x.get('cond') if isinstance(x.get('cond'), dict) else {}
        if st == '보류' and isinstance(x.get('rearm'), dict) and x['rearm'].get('type') != 'manual':
            c = x['rearm']   # 보류는 다시 볼 조건이 실제 문턱
        if not st or (not accs and alive and ax):
            block.append(f'L13 {tid}(상태·계좌 빈칸)')
        if x.get('merged_into'):
            p = ids.get(x['merged_into'])
            if not p or p is x or p.get('merged_into') or st != '대체됨':
                block.append(f'L10 {tid}(합침 꼬임)')
        if isinstance(x.get('children'), list) and x['children'] and (x.get('from_pct') is not None or x.get('to_pct') is not None):
            block.append(f'L10 {tid}(묶음에 따로 숫자)')
        if isinstance(x.get('children'), list) and '절반' in str(x.get('action') or ''):
            for r in x['children']:
                try:
                    if abs(float(r['to_pct']) - float(r['from_pct']) / 2) > 0.3:
                        warn.append(f'L11 {tid}(절반과 표 숫자 다름)')
                        break
                except (KeyError, TypeError, ValueError):
                    pass
        if st == '보류' and not x.get('rearm') and not x.get('release_note'):
            warn.append(f'L18 {tid}(보류에 다시 볼 조건 없음)')
        for k in ('say', 'label'):
            v = x.get(k)
            if BAD_SAY.search(json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else str(v or '')):
                block.append(f'L16 {tid}(어려운 말 — "무엇이 · 어느 선(가격)을 · 어느 쪽으로 — 지금 값")')
        if alive and x.get('side') == 'switch' and not (isinstance(x.get('legs'), list) and x['legs']):
            warn.append(f'L12 {tid}(옮기자에 판 것·산 것 칸 legs 없음)')
        if not alive or not ax:
            continue
        if kind == 'core' and (x.get('axis') not in AXES or x.get('axis_dir') not in (1, -1, 0)):
            block.append(f'L1 {tid}(축 칸 빠짐 — --fix로 채움)')
        elif x.get('axis_dir') in (1, -1) and {'buy': 1, 'sell': -1}.get(x.get('side'), x['axis_dir']) != x['axis_dir']:
            block.append(f'L1 {tid}(side와 axis_dir 방향이 반대)')
        if slow and d == -1 and c.get('type') in PRICE_CONDS and x.get('thesis') is not True:
            if c.get('type') == 'ma_gap' and int(c.get('ma') or 0) == 50:
                block.append(f'L5 {tid}(느린 계좌 50일선 매도)')
            if regime_of(c) != 'top':
                block.append(f'L4 {tid}(느린 계좌 가격 매도는 꼭지에서만)')
        if slow and d == 1:
            if x.get('funding') != 'new_cash':
                block.append(f'L6 {tid}(느린 계좌 사자는 새 납입)')
            rg = x.get('regime') or regime_of(c)
            if rg == 'top':
                block.append(f'L7 {tid}(꼭지 구간 사자)')
            elif rg == 'mid' and (x.get('level') or 'strong') != 'low':
                block.append(f'L7 {tid}(중간 구간 사자는 level low)')
            if st in LIVE and fw is None:
                warn.append(f'L8 {tid}(가족 띠를 잴 장부 평가액 없음 — 사람이 확인)')
            elif st in LIVE and fw.get('unsure'):   # 모르면 막는다 — 가족 띠의 분모에 느린 계좌가 다 들어가므로 한 계좌라도 비면 모름. 상한 장부값이 없어도 이쪽이 먼저(12/22 다10 두 번째)
                block.append(f'L8 {tid}(시세 빈 줄이 있어 가족 띠·계좌 상한을 확인 못 함 — 보류여야 함)')
            elif st in LIVE and not has_rules(fw):
                warn.append(f'L8 {tid}(축 상한 장부값 없음 — 판정 보류)')
            elif st in LIVE:
                over = fw['family'] > fw['band_hi']
                cap = any(_over_cap(x, a, fw) for a in accs if is_slow(a))   # 묶음은 계좌마다
                if over or cap:
                    block.append(f'L8 {tid}(가족 띠·계좌 상한 — 보류여야 함)')
        if x.get('side') == 'switch' and isinstance(x.get('legs'), list):
            la = {str(g.get('account') or x.get('account')) for g in x['legs'] if isinstance(g, dict)}
            if len(la) > 1 or x.get('axis_delta_pp') is None:
                block.append(f'L12 {tid}(옮기자는 한 계좌 안·순변화 칸)')
    # L9 같은 원인·같은 방향 여러 장(묶음 한 장 — K8)
    seen = {}
    for x in trs:
        if not isinstance(x, dict) or (x.get('state') or '대기') not in LIVE or not axis_of(x)[0]:
            continue
        c = x.get('cond') if isinstance(x.get('cond'), dict) else {}
        if not c or c.get('type') in ('manual', 'event') or dir_of(x) == 0:
            continue   # 글·사건 조건과 확인·옮기기는 묶음 판정 안 함
        # 조건 전체(가격 범위 lo·hi, 지표 what·series, 묶음 conds까지)로 본다 — 원인 이름(cause_key)은 화면 묶음용이라 여기 안 씀
        ck = [tick(x.get('target')), {a: float(v) if isinstance(v, (int, float)) else v for a, v in c.items() if a not in ('text', 'note', 'label')}]
        k = (axis_of(x)[0], json.dumps(ck, ensure_ascii=False, sort_keys=True), dir_of(x), x.get('funding') or '')
        seen.setdefault(k, []).append(x)
    for k, xs in seen.items():
        if len(xs) >= 2 and (not only or any(x.get('id') in only for x in xs)):
            (warn if any(x.get('cause_key') for x in xs) else block).append(f"L9 {','.join(str(x.get('id')) for x in xs)}(같은 조건 여러 장 — 묶음 한 장)")
    for a, b, lv in conflicts(trs, ref, only):
        (block if lv == '차단' else warn).append(f'{"L2" if lv == "차단" else "L3"} {a}↔{b}(같은 축 반대 방향 겹침)')
    return block, warn


def ref_from_ma(L, ax='semi'):
    """장부 wealth/ma_levels.json(서버 wealth-ma-levels) → 축 기준 지수의 {'ma': {50: 선, 200: 선}, 'high': None}. 없으면 {}."""
    try:
        with open(os.path.join(L, 'wealth', 'ma_levels.json'), encoding='utf-8') as fh:
            r = (json.load(fh).get('tickers') or {}).get(AXES[ax]['index']) or {}
    except (OSError, ValueError, AttributeError):
        return {}
    ma = {}
    for k in (50, 200):
        v = ((r.get('ma') or {}).get(str(k)) or {}).get('level')
        if v is not None:
            ma[k] = float(v)
    return {'ma': ma, 'high': r.get('high_52w')}


def today_kst():
    return (dt.datetime.utcnow() + dt.timedelta(hours=9)).date().isoformat()
