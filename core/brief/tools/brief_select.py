#!/usr/bin/env python3
"""석스 브리프 선정 — 핫이슈 8·축 밖 최소치·변방 5·반대 리포트 (S2 5절 · CONTRACT 9절, 2026-12-07 B 공정).

CONTRACT 10절의 `select.py`다. 파일 이름이 `select.py`면 같은 폴더 스크립트가 표준 모듈 select를 가릴 수 있어
(파이썬이 select를 내장으로 안 넣은 서버에서는 subprocess가 깨짐) `brief_select.py`로 둔다.

    python3 core/brief/tools/brief_select.py slate  --date D [--root <seoks-ledger>] [--cards am.json] [--out draft/D/slate.json]
    python3 core/brief/tools/brief_select.py check  <slate.json|front.json|판.json> [--min-off N]      # 끝 코드 0 통과·1 실패
    python3 core/brief/tools/brief_select.py fringe --date D [--root …] [--merged …/triage/merged.json] [--out …]
    python3 core/brief/tools/brief_select.py street --date D [--root …] [--cards pm.json …] [--stance bull|bear|neutral]
    python3 core/brief/tools/brief_select.py assemble --draft <draft 폴더> --out <write_root>front.json   # 기자 원고 → 대기판 Front(편집장 칸은 보존)
    python3 core/brief/tools/brief_select.py selftest

규칙(코드가 정함 — 판단 문장은 쓰지 않는다)
- 12/9 14:20 석스님: 순서 = score + 파급력(rules.impact — 시총·업종 범위·지수 영향). 축 밖은 서로 다른 섹터 3개↑(rules.sector_of, 모자라면 바꿔 넣음).
  같은 주인공 티커·같은 카드·같은 실은 merge(합칠 후보)로 표시. check는 판·대기판의 제목 주인공 겹침을 실패로.
- slate: score 순 7~12건(12/8 석스님 — score 60 이상이 12건 넘으면 12건, 모자라도 최소 7건). 축 밖(axis==[])이 min_off(core/brief/balance.json, 없으면 3)보다 적으면 축 안 최하위를 축 밖 상위(score 40↑)로 바꾼다.
  그래도 모자라면 ① 지난 72시간 카드 중 창문 실(thr win-* 또는 window 칸) ② 이번 주 창문 짝(ISO 주로 4주 한 바퀴)의 '창문 메모' 자리.
- 석스님 지정 꼭지(12/10): core/brief/asks/<판>.json이 있으면 그 카드가 핫이슈 한 자리(총 건수 그대로). 빠지면 check 실패.
- 지수 변경(12/12 15:58 석스님 "무조건 실어 줘야 함"): core/data/index_changes.json에서 그 판 기준 36시간 안 발표가 있으면 지수마다 한 자리
  (why '지수 변경', index_change 칸 — 맞는 카드가 없으면 card 없는 자리, major는 8위 자리). slate 맨 위 index_watch에 목록. 빠짐 검사는 checks.py index_check.
- fringe: 변방 5 — 하·중으로 매겨진 축 밖 글에서, 상위 3 출처 밖, 창문(축 이름)·출처가 겹치지 않게.
- street: 72시간 리포트 카드 중 우리 stance와 반대이거나 컨센서스와 다른 것 = 반대 후보. 0이면 '반대 시각 없음(후보 0)'.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import triage  # noqa: E402
import rules  # noqa: E402 — 12/9 14:20 글 규칙(섹터·파급력·합칠 후보)
sys.path.insert(0, os.path.join(HUB, 'core', 'thesis'))
import imp_weights  # noqa: E402 — 12/9 16:52 뇌 로직 순서 섞기(브리프 파급력 50 : 선점 50)
import importance  # noqa: E402 — 뇌 로직 선행·선점 중요도 I(final.md 3-1)
import edrules  # noqa: E402 — 판 날짜별 유효 규칙 한 곳(core/brief/rules_by_date.json, 12/13 GPT 검토 6번)
_ED = [None]   # slate가 도는 판 날짜 — imp_weights.apply_from(12/15, 동결 시작) 전엔 옛 순서
_MODE = ['auto']   # 그림자 계산용: old(옛 순서·구제 없음) · blend(50:50 점수순·구제 없음) · new(새 순서·구제) · auto(날짜대로)
_FILL = [None]     # 그날 계산된 I 중앙값 — I 없는 카드도 이 값으로 섞음(12/10 검수 1, imp_weights.fill_of)

AXES = ('ai', 'semi', 'cyber')
WINDOWS = ('macro', 'policy', 'geo', 'energy', 'consumer', 'bio', 'china', 'eujp')
WIN_THR = {w: f'win-{w}' for w in WINDOWS}
DESK1 = ('macro', 'policy', 'geo', 'energy')          # 창문 기자 1: 매크로·정책
N_MIN = 7           # 12/8 12:25 석스님: 핫이슈 최소 7·최대 12, 우선순위대로
N_MAX = 12
HOT_SCORE = 60      # 이 점수 이상인 카드만 8번째 자리부터 더 싣는다
MIN_OFF = 3
OFF_SCORE = 40
FRINGE_N = 5
BALANCE = os.path.join(HUB, 'core', 'brief', 'balance.json')
CONTRA_NONE = '반대 시각 없음(후보 0)'
ASKS = os.path.join(HUB, 'core', 'brief', 'asks')   # 석스님 지정 꼭지(12/10 07:25) — <판>.json {cards[], asks[{id, card, hot, …}]}
OPP = {'bull': 'bear', 'bear': 'bull'}


LEAD_FROM = edrules.since('lead_mode') or '2026-12-15'   # 날짜 원본은 rules_by_date.json lead_mode — 12/12 12:09 석스님: "핫이슈도 대장 섹터 노출 비중 늘려줘 … 뉴스가 있다면 ai, 반도체, 보안은 1개씩은 실어줘 … 나머지는 대장 섹터로 … 순서는 중요도 순"
LEAD_GROUPS = 3            # 대장 업종 = 1위 + 뒤쫓는 2곳(core/brief/lead — lead_sector.py)
WRITER_DESKS = ('축-ai', '축-semi', '축-cyber', '창문-1', '창문-2')
MACRO_WIN = ('macro', 'policy', 'geo')   # 매크로·정책·지정학 창문


def lead_mode(date):
    return bool(date) and bool(edrules.get('lead_mode', str(date)[:10], False))


_LEAD_CACHE = {}


def lead_groups():
    """→ [{'name', 'members': set, 'words': [이름 낱말]}] — 1위·뒤쫓는 업종. 차트 자료로 바로 계산(slate 05:40엔 전 거래일 자료), 안 되면 latest.json."""
    if 'g' in _LEAD_CACHE:
        return _LEAD_CACHE['g']
    doc = None
    try:
        import lead_sector
        dates, rows, spy, ko, ok = lead_sector.load()
        if rows and ok and spy.get('m1') is not None:
            doc = lead_sector.build(dates['index'], rows, spy, ko)
    except Exception:  # noqa: BLE001
        doc = None
    if not (doc or {}).get('lead'):
        try:
            doc = json.load(open(os.path.join(HUB, 'core', 'brief', 'lead', 'latest.json'), encoding='utf-8'))
        except Exception:  # noqa: BLE001
            doc = {}
    out = []
    for g in ([doc.get('lead')] if doc.get('lead') else []) + list(doc.get('chase') or [])[:LEAD_GROUPS - 1]:
        out.append({'name': g.get('name'), 'members': set(g.get('members') or []),
                    'words': [w for w in re.split(r'[·,\s]+', g.get('name') or '') if len(w) >= 2]})
    _LEAD_CACHE['g'] = out
    return out


def lead_of_card(c, groups=None):
    """카드가 대장 업종(1위·뒤쫓는 2곳) 중 어디에 드나 → 순번(0이 1위) 또는 None. 티커가 먼저, 없으면 업종 이름 낱말."""
    groups = lead_groups() if groups is None else groups
    syms = set(c.get('syms') or []) | ({rules.lead_of(c)} - {None})
    text = ' '.join(str(c.get(k) or '') for k in ('claim', 'title'))
    for i, g in enumerate(groups):
        if syms & g['members'] or any(w in text for w in g['words']):
            return i
    return None


def lead_pick(uniq, n_hot):
    """12/15 판부터 구성: ① AI·반도체·보안 카드가 있으면 축마다 최소 1건(중요도 1위) ①-1 매크로·지정학 중요도 1위 1건(12/12 12:18) ② 나머지는 대장 업종 카드(점수 40↑, 중요도 순) —
    대장 업종이 AI·반도체·보안이면 그 업종 카드도 ②로 더 들어간다(12/12 12:17 석스님 '최소 1건 유지', 포트에서 세 업종이 완전히 빠지면 다시 정함)
    ③ 합쳐 7건이 안 되면 관심 업종 밖 카드 → 그래도 모자라면 남은 카드로 7건까지, 모두 중요도 순. 순서는 뒤에서 중요도(rank_score)로 다시 정렬."""
    groups = lead_groups()
    pick, used = [], set()
    for ax in AXES:
        c = next((c for c in uniq if ax in (c.get('axis') or []) and (c.get('score') or 0) >= OFF_SCORE and c['event_id'] not in used), None)
        if c:
            pick.append(_slot(c, f'관심 업종 {ax}'))
            used.add(c['event_id'])
    # 매크로·지정학 1건(12/12 12:18 석스님 "매크로 쪽 중요한것도 1건은 살려두자.. 지정학이든 매크로든.. 그 외 나머지는 오늘의 의미와 브리프에서")
    mc = next((c for c in uniq if c['event_id'] not in used and (c.get('score') or 0) >= OFF_SCORE
               and (_window_of(c) in MACRO_WIN or c.get('cls') == '매크로')), None)
    if mc:
        pick.append(_slot(mc, '매크로·지정학'))
        used.add(mc['event_id'])
    for c in uniq:
        if len(pick) >= n_hot:
            break
        if c['event_id'] in used or (c.get('score') or 0) < OFF_SCORE:
            continue
        k = lead_of_card(c, groups)
        if k is not None:
            s = _slot(c, '대장 업종')
            s['lead_group'] = groups[k]['name']
            pick.append(s)
            used.add(c['event_id'])
    for extra_axis in (False, True):   # 대장 업종 카드가 모자랄 때만 — 최소 7건(N_MIN)까지 채움, 관심 업종 밖 카드 먼저
        for c in uniq:
            if len(pick) >= min(n_hot, N_MIN):
                break
            if c['event_id'] in used or (not extra_axis and not _off(c)):
                continue
            pick.append(_slot(c, 'score'))
            used.add(c['event_id'])
    # 기자 배정 고르게 — 대장 업종 카드는 맡은 건이 가장 적은 기자에게(축 기자도 한 건만 맡게 되어 손이 남음)
    load = {d: sum(1 for x in pick if x['desk'] == d and x['why'] != '대장 업종') for d in WRITER_DESKS}
    for x in pick:
        if x['why'] == '대장 업종':
            d = min(WRITER_DESKS, key=lambda k: (load[k], WRITER_DESKS.index(k)))
            x['desk'] = d
            load[d] += 1
    return pick


def min_off(ed=None):
    """축 밖 최소 건수 — rules_by_date.json min_off(옛 판은 balance.json min_off가 먼저, 12/15 판부터 0). ed 없으면 옛 기본(3 또는 balance)."""
    if ed:
        try:
            return int(edrules.get('min_off', ed, MIN_OFF))
        except (TypeError, ValueError):
            return MIN_OFF
    try:
        return int(json.load(open(BALANCE, encoding='utf-8')).get('min_off') or MIN_OFF)
    except (OSError, ValueError, TypeError):
        return MIN_OFF


def week_windows(date):
    """ISO 주로 이번 주 창문 짝 둘(4주 한 바퀴)."""
    w = dt.date.fromisoformat(date).isocalendar()[1] % 4
    return [WINDOWS[2 * w], WINDOWS[2 * w + 1]]


def _cards(doc):
    if doc is None:
        return []
    if isinstance(doc, list):
        return doc
    return doc.get('cards') or []


def _load(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return default


def read_input(p):
    """소화 카드 파일을 한 번만 읽어 (카드 목록, {path, state: ok|empty|missing|broken, cards}) — 없음·깨짐을 '카드 0장'과 가름(12/20 점검 F9)."""
    st, cs = 'broken', []
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        if isinstance(d, list) or isinstance(d, dict) and isinstance(d.get('cards'), list):
            cs = _cards(d)
            st = 'ok' if cs else 'empty'
    except FileNotFoundError:
        st = 'missing'
    except (OSError, ValueError):
        pass
    return cs, {'path': os.path.basename(p), 'state': st, 'cards': len(cs)}


def day_cards(root, date, kinds=('am',)):
    out = []
    for k in kinds:
        out += _cards(_load(os.path.join(root, 'digest', 'day', date, f'{k}.json')))
    return out


def recent_cards(root, date, hours=72, kinds=('am', 'pm')):
    d0 = dt.date.fromisoformat(date)
    out = []
    for i in range(0, hours // 24 + 1):
        out += day_cards(root, (d0 - dt.timedelta(days=i)).isoformat(), kinds)
    return out


PM_BLOG_FROM = None   # 저녁 소화의 이웃 블로그 카드를 본 후보로 — 한 달 평가(12/22~1/21) 동안은 비교 기록만. 1/22에 판 날짜('2027-01-22')를 넣고 brain-imp를 --kinds am,pm으로(12/22 다11)


def pm_blog(root, date, cards, now=None):
    """그 판 날짜 pm.json(전날 18:50 저녁 소화가 다음 발행일 이름으로 씀 — CONTRACT 3절)의 blog 카드. 지메일 빼고, am과 겹치는 event_id는 am 우선.
    판 날 06:00 뒤에 만든 것(카드·파일의 made_at·at)은 뺀다. 시각이 안 적힌 카드는 그 판을 만드는 아침에만 믿는다 — 지난 판 재실행에서는 빼서 미래 카드가 안 섞이게."""
    KST_ = dt.timezone(dt.timedelta(hours=9))
    cut = dt.datetime.combine(dt.date.fromisoformat(date), dt.time(6, 0), KST_)
    live = cut - dt.timedelta(hours=12) <= (now or dt.datetime.now(KST_)) <= cut + dt.timedelta(hours=2)   # 전날 18:00부터 — 며칠 앞서 돌리면 시각 없는 카드를 안 믿음
    doc = _load(os.path.join(root, 'digest', 'day', date, 'pm.json')) if root else None

    def early(x):
        s = (x.get('made_at') or x.get('at')) if isinstance(x, dict) else None
        if not s:
            return None
        try:
            t = dt.datetime.fromisoformat(str(s))
        except ValueError:
            return None
        return (t if t.tzinfo else t.replace(tzinfo=KST_)) <= cut
    have, out, whole = {c.get('event_id') for c in cards}, [], early(doc)
    for c in _cards(doc):
        e = early(c)
        e = whole if e is None else e
        if isinstance(c, dict) and c.get('type') == 'blog' and c.get('event_id') and not str(c['event_id']).startswith('gmail:') and c['event_id'] not in have and (live if e is None else e):
            have.add(c['event_id'])
            out.append(c)
    return out


def pm_blog_shadow(extra, cards, date, need_off, recent, led, out):
    """저녁 블로그 카드를 넣고 뽑았다면 — 카드 id만. 공식 결과와 같은 I 중앙값을 써서 차이가 카드에서만 나오게."""
    ids = {c['event_id'] for c in extra}
    import copy   # 비교용 선정에는 독립 사본 — 공식 카드·장부 객체를 건드리지 않게
    cards, extra, recent, led = copy.deepcopy((list(cards), list(extra), list(recent), led))
    alt = slate(list(cards) + extra, date, need_off, [c for c in recent if c.get('event_id') not in ids], led, _fill=(out.get('rank_ctx') or {}).get('fill')) if extra else out
    a, b = [s.get('card') for s in out['items'] if s.get('card')], [s.get('card') for s in alt['items'] if s.get('card')]
    return {'added': len(extra), 'measured': sum(1 for c in extra if has_i(c.get('imp'))), 'items': b, 'in': [x for x in b if x not in a], 'out': [x for x in a if x not in b],
            'note': '비교 기록 — 지면·지표에 안 씀. measured가 0이면 중요도 없이 그날 중앙값으로 줄 세운 것'}


def _off(c):
    return not [a for a in (c.get('axis') or []) if a in AXES]


def _window_of(c):
    w = c.get('window')
    if w in WINDOWS:
        return w
    for t in c.get('thr') or []:
        if isinstance(t, str) and t.startswith('win-') and t[4:] in WINDOWS:
            return t[4:]
    return None


def _desk(c):
    ax = [a for a in (c.get('axis') or []) if a in AXES]
    if ax:
        return f'축-{ax[0]}'
    w = _window_of(c)
    return '창문-1' if (w in DESK1 or w is None and c.get('cls') == '매크로') else '창문-2'


def _slot(c, why):
    return {'card': c.get('event_id'), 'title': c.get('claim') or c.get('title') or '', 'axis': [a for a in (c.get('axis') or []) if a in AXES],
            'off_axis': _off(c), 'window': _window_of(c), 'thr': c.get('thr') or [], 'score': c.get('score'), 'conf': c.get('conf'),
            'research': (c.get('conf') if isinstance(c.get('conf'), (int, float)) else 60) < 80, 'desk': _desk(c), 'why': why,
            'syms': c.get('syms') or [], 'members': c.get('members') or [], 'lead': rules.lead_of(c), 'sector': rules.sector_of(c),
            'impact': rules.impact(c), 'rank_score': _rank(c), 'I': imp_weights.imp_of(c), 'quiet': _quiet(c), 'quiet_loose': _quiet(c, False),
            'cls': c.get('cls'), 'crit': _crit_shadow(c)}


def groups_of(s):
    """자리(또는 카드)가 채우는 필수 구성 — 관심 업종 축(ai·semi·cyber)과 매크로·지정학(12/15 판부터 lead_pick 구성)."""
    g = {ax for ax in AXES if ax in (s.get('axis') or [])}
    if (s.get('why') or '').startswith('매크로') or _window_of(s) in MACRO_WIN or s.get('cls') == '매크로':
        g.add('macro')
    return g


def last_of_group(pick, j, new=None):
    """j 자리를 빼거나 new로 바꾸면 필수 구성 하나가 판에서 사라지나(Astra 검토 ④ — 구제·지정 꼭지가 마지막 보안 기사를 밀어내던 것). 12/15 판부터만."""
    if not lead_mode(_ED[0]):
        return False
    gone = groups_of(pick[j]) - (groups_of(new) if new else set())
    return any(not any(g in groups_of(x) for k, x in enumerate(pick) if k != j) for g in gone)


def required_groups(pick, uniq=()):
    """필수 구성 — slate 'required'. 판 검사가 최종 지면에도 있는지 본다. lead_pick이 자리를 만든 것 + 적격 후보(점수 40↑)가 있던 것:
    AI·보안을 겸한 카드가 AI 자리로 뽑히고 다른 보안 카드가 없으면 보안이 빠져, 뒤에서 그 카드가 사라져도 못 잡던 것(12/20 아스트라 점검 F5)."""
    out = [g for c in uniq if (c.get('score') or 0) >= OFF_SCORE for g in groups_of(c)]
    for s in pick:
        w = s.get('why') or ''
        if w.startswith('관심 업종 '):
            out.append(w.split()[-1])
        elif w == '매크로·지정학':
            out.append('macro')
    return sorted(set(out))


QUIET_L, QUIET_P, QUIET_I, QUIET_MAX = 0.6, 0.6, 70, 3   # 선점 구제(final.md 3-1) — 하루 3건, 1~3위 최소 1건(9절 1)


def _quiet(c, strict=True):
    """조용한 선행 글 — L≥0.6·P≥0.6·I≥70(strict=False면 I 문턱 없이 L·P만, 1~3위 최소 1건을 채울 때)."""
    x = c.get('imp') if isinstance(c, dict) else None
    if not isinstance(x, dict) or x.get('I') is None or x.get('L') is None or x.get('P') is None:
        return False
    return x['L'] >= QUIET_L and x['P'] >= QUIET_P and (x['I'] >= QUIET_I or not strict)


def _crit_bonus(c):
    """기준판 news_weights 가점(12/20 B — core/criteria/engine/news_bonus.py, 켜고 끄기 news_flag.json). 실패해도 고르기를 막지 않음."""
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'criteria', 'engine'))
        import news_bonus
        return news_bonus.rank_bonus(c)
    except Exception:
        return 0.0


def _crit_shadow(c):
    """기준판 가점 그림자 기록(깃발과 상관없이 [점수, 까닭]) — 12/20 협의체: 끊겨도 모르던 것을 판마다 남김."""
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'criteria', 'engine'))
        import news_bonus
        return list(news_bonus.shadow(c))
    except Exception as e:  # noqa: BLE001
        return [None, f'불러오기 실패 {type(e).__name__}']


def _rank(c):
    """순위 점수 = score + 파급력(시총·업종 범위·지수 영향, 0~30) — 12/9 14:20 ② '순서는 파급력 순'.
    적용일 뒤에는 브리프 무게로 섞음: 0.5·min(130, score+파급력)/1.3 + 0.5·I(12/11 검수 8) (core/thesis/imp_weights.json 'brief' — 12/9 16:52 석스님).
    I가 없는 카드는 그날 계산된 I 중앙값(_FILL, 없으면 50)으로 섞는다 — 옛 점수(최대 130) 그대로 두면 I 있는 카드(최대 100)를
    밀어내던 것(12/10 검수 1). 적용일 전·old 모드는 옛 순서 그대로."""
    old = (c.get('score') or 0) + rules.impact(c) + _crit_bonus(c)
    if _MODE[0] == 'old':
        return old
    sh = _MODE[0] in ('new', 'blend')
    return imp_weights.blend('brief', old, imp_weights.imp_of(c), date=None if sh else _ED[0], fill=_FILL[0],
                             shadow=sh)   # 그림자 'new'·'blend'는 비상 전환과 상관없이 새 순서(12/11 검수 4)


def diversify(pick, rest, need=rules.MIN_SECTORS, fixes=None):
    """축 밖 자리의 섹터가 need개 미만이면, 겹치는 섹터의 최하위 축 밖 자리를 새 섹터 축 밖 후보(rest, 점수 순)로 바꾼다."""
    fixes = fixes if fixes is not None else []
    for c in rest:
        offs = [i for i, s in enumerate(pick) if s['off_axis']]
        have = {}
        for i in offs:
            have.setdefault(pick[i].get('sector') or '기타', []).append(i)
        if len([k for k in have if k != '기타']) >= need or not offs:
            break
        sec = rules.sector_of(c)
        if sec in have or sec == '기타' or not _off(c) or any(s.get('card') == c.get('event_id') for s in pick):
            continue
        dup = [i for k, ix in have.items() if len(ix) > 1 or k == '기타' for i in ix]
        if not dup:
            break
        j = min(dup, key=lambda i: (pick[i].get('rank_score') or 0))
        fixes.append({'out': pick[j]['card'], 'in': c.get('event_id'), 'why': f'축 밖 섹터 {len(have)}<{need} — {sec} 더함'})
        pick[j] = _slot(c, '섹터 보정')
    return pick


ASK_ERRS = []


def load_asks(date):
    """그 판의 석스님 지정 꼭지 → (카드 목록, 꼭지 목록). 파일이 없으면 빈 목록(평소)."""
    p = os.path.join(ASKS, f'{date}.json')
    del ASK_ERRS[:]
    if not date or not os.path.exists(p):
        return [], []
    d = _load(p)
    if not isinstance(d, dict) or d.get('ed') != date or not d.get('asks'):
        ASK_ERRS.append(f'지정 꼭지 파일 잘못 — asks/{date}.json(JSON·ed·asks 확인)')
        return [], []
    cs = {c.get('event_id'): c for c in d.get('cards') or [] if isinstance(c, dict)}
    asks = []
    for i, a in enumerate(d['asks']):
        if isinstance(a, dict) and a.get('card') in cs:
            asks.append(a)
        else:   # 잘못된 항목은 알리고 나머지로 간다(발행을 멈추지 않음)
            ASK_ERRS.append(f'지정 꼭지 {i + 1}번째 항목에 맞는 카드 없음 — asks/{date}.json')
    return [cs[a['card']] for a in asks], asks


def put_asks(pick, ask_cards, asks, fixes, need_off=MIN_OFF, date=None):
    """지정 꼭지를 핫이슈 한 자리로 — 총 건수는 그대로, 같은 종류(축 안/밖) 최하위 자리와 바꾼다.
    선점 구제 자리(quiet)·창문 메모 자리는 건드리지 않고, 1~3위의 조용한 선행 글도 밀어내지 않는다. 순서는 rank_score 자리."""
    by = {a['card']: a for a in asks}
    for c in ask_cards:
        eid = c['event_id']
        qq = [i for i, s in enumerate(pick[:3]) if s.get('quiet') or s.get('quiet_loose')]
        had_quiet = bool(qq)
        cur = next((s for s in pick if s.get('card') == eid), None)
        if cur is None:
            off = _off(c)
            new = _slot(c, '석스님 지정')
            slots = [i for i, s in enumerate(pick) if bool(s['off_axis']) == off and s.get('card') and s.get('card') not in by and not s.get('quiet') and '조용한 선행' not in (s.get('why') or '') and qq != [i]
                     and not last_of_group(pick, i, new)]   # 필수 구성의 마지막 한 건은 밀어내지 않음(Astra 검토 ④)
            # 같은 주인공 자리가 있으면 그 자리부터(어차피 한 기사로 합침)
            lead = rules.lead_of(c)
            same = [i for i in slots if lead and pick[i].get('lead') == lead]
            def last_ok(ix):   # 뒤에서부터 — 바꿔도 축 밖 섹터 수가 깨지지 않는 자리 먼저
                was = rules.sector_check(pick)[0]
                return next((i for i in reversed(ix) if not was or rules.sector_check([new if k == i else s for k, s in enumerate(pick)])[0]), ix[-1] if ix else None)
            j = last_ok(same or slots)
            if j is None and (off or sum(1 for s in pick if s['off_axis']) > need_off):   # 카드가 거의 없는 날 — 창문 메모 자리
                j = last_ok([i for i, s in enumerate(pick) if not s.get('card')])
            if j is None:
                # 건수는 늘리지 않는다 — check가 '빠짐'으로 알려 편집 진행이 손으로 바꾼다
                fixes.append({'ask': eid, 'why': '지정 꼭지를 넣을 자리 없음(축 밖 최소치·조용한 선행 보호) — 편집 진행이 손으로'})
                continue
            fixes.append({'out': pick[j]['card'], 'in': eid, 'why': '석스님 지정'})
            pick.pop(j)
            cur = new
            k = next((i for i, s in enumerate(pick) if (s.get('rank_score') or 0) < (cur.get('rank_score') or 0)), len(pick))
            pick.insert(k, cur)
            if had_quiet and not any(s.get('quiet') or s.get('quiet_loose') for s in pick[:3]):
                q = next((i for i, s in enumerate(pick) if s.get('quiet') or s.get('quiet_loose')), None)
                if q is not None:
                    pick.insert(2, pick.pop(q))
        cur['ask'] = by[eid].get('id') or True
        cur['ask_file'] = f'core/brief/asks/{date}.json'
    return pick


# ── 지수 변경 반드시 싣기(석스님 12/12 15:58 "지수 변경 이런 건 무조건 실어 줘야 함") — core/data/index_changes.json(서버 index-watch) ──
INDEX_FILE = os.path.join(HUB, 'core', 'data', 'index_changes.json')
INDEX_WHY = '지수 변경'
_IXMOD = [None]


def _ix():
    """core/data/index_watch.py를 경로로 불러옴(core/data를 sys.path에 넣으면 같은 이름 모듈이 섞일 수 있어서)."""
    if _IXMOD[0] is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location('index_watch', os.path.join(HUB, 'core', 'data', 'index_watch.py'))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _IXMOD[0] = m
    return _IXMOD[0]


def index_groups(date):
    """그 판 기준 36시간 안 지수 변경(지수별 묶음). 파일·모듈이 없거나 깨져도 선정은 멈추지 않음 → []."""
    try:   # 범위 = 36시간 ∪ 직전 성공 잠금 이후 미처리(index_diff — rules_by_date.json index_scope, 12/15 판부터; 그 전은 36시간)
        import index_diff
        if INDEX_FILE == index_diff.INDEX_FILE:
            return index_diff.groups(date)
        return _ix().for_edition(date, path=INDEX_FILE)
    except Exception:  # noqa: BLE001
        try:
            return _ix().for_edition(date, path=INDEX_FILE)
        except Exception:  # noqa: BLE001
            return []


def _ix_text(c):
    return ' '.join(str(c.get(k) or '') for k in ('claim', 'title'))


def _ix_hits(g, c):
    return bool(set(g.get('tickers') or []) & set(c.get('syms') or [])) or _ix().mentions(g, _ix_text(c))


def put_index(pick, groups, cands, fixes, need_off=0, n_max=N_MAX):
    """지수마다 핫이슈 한 자리(why '지수 변경', index_change 칸). 이미 그 지수를 다룬 자리가 있으면 표시만,
    없으면 맞는 소화 카드(점수 순 cands) → 없으면 card 없는 자리. 넣을 곳: major는 8위(격자 끝) 자리, minor는 뒤쪽 —
    12건 미만이면 더하고, 12건이면 지정 꼭지·조용한 선행·다른 지수 자리가 아닌 맨 아래 자리와 바꾼다(축 밖 최소치·섹터 수는 깨지 않게).
    순위는 편집 진행의 판단(RUN-front 맨 위 상자) — 코드는 빠지지 않게만."""
    for g in groups:
        info = {'index': g['index'], 'tier': g['tier'], 'kinds': g['kinds'], 'tickers': g['tickers'], 'n': g['n'], 'rep': g['rep'],
                'file': 'core/data/index_changes.json'}
        # 다른 지수가 이미 차지한 자리는 덮어쓰지 않음 — 같은 종목이 두 지수에 걸리면 두 번째가 첫 표시를 지우던 것(12/20 아스트라 점검 F1)
        have = next((s for s in pick if s.get('card') and _ix_hits(g, s)
                     and (s.get('index_change') or {}).get('index') in (None, g['index'])), None)
        if have is not None:
            have['index_change'] = info
            continue
        used = {s.get('card') for s in pick if s.get('card')}
        c = next((c for c in cands if c.get('event_id') and c['event_id'] not in used and _ix_hits(g, c)), None)
        if c is not None:
            new = _slot(c, INDEX_WHY)
        else:
            new = {'card': None, 'title': g['rep'].get('title') or '', 'axis': [], 'off_axis': True, 'window': None, 'thr': [], 'score': None,
                   'conf': None, 'research': True, 'desk': '창문-1', 'why': INDEX_WHY, 'syms': list(g['tickers']), 'members': [], 'lead': None,
                   'sector': '금융', 'rank_score': None}
        new['index_change'] = info
        at = min(7, len(pick)) if g['tier'] == 'major' else len(pick)
        if len(pick) < n_max:
            pick.insert(at, new)
            fixes.append({'add': new.get('card') or f"지수 변경:{g['index']}", 'why': INDEX_WHY})
            continue
        was_sec = rules.sector_check(pick)[0]
        j = None
        for i in range(len(pick) - 1, -1, -1):
            s = pick[i]
            if s.get('ask') or s.get('quiet') or s.get('quiet_loose') or s.get('index_change') or '조용한 선행' in (s.get('why') or ''):
                continue
            if last_of_group(pick, i, new):   # 필수 구성(관심 업종 축·매크로)의 마지막 한 건은 밀어내지 않음 — 구제·지정 꼭지와 같게(12/20 B 점검 2차)
                continue
            trial = pick[:i] + [new] + pick[i + 1:]
            if sum(1 for x in trial if x['off_axis']) < need_off or (was_sec and need_off and not rules.sector_check(trial)[0]):
                continue
            j = i
            break
        if j is None:
            fixes.append({'index': g['index'], 'why': '지수 변경을 넣을 자리 없음 — 편집 진행이 손으로(RUN-front 맨 위 상자)'})
            continue
        fixes.append({'out': pick[j].get('card') or pick[j].get('why'), 'in': new.get('card') or f"지수 변경:{g['index']}", 'why': INDEX_WHY})
        pick.pop(j)
        pick.insert(min(at, len(pick)), new)
    return pick


def _new_on(date):
    return _MODE[0] == 'new' or (_MODE[0] == 'auto' and imp_weights.applies('brief', date))


def slate(cards, date, need_off=None, recent=None, ledger_threads=None, mode='auto', _inner=False, _fill=None):
    """→ {ed, items[7~12], min_off, off_n, fixes[], week_windows, shadow}
    mode: auto(날짜대로 — 12/15 판부터 새 순서) · old · blend · new. 그림자는 같은 구성 제약으로 old·blend·new를 각각 한 번 더 뽑아 비교."""
    keep = _MODE[0], _ED[0], _FILL[0]
    _MODE[0] = mode
    try:
        return _slate(cards, date, need_off, recent, ledger_threads, _inner, _fill)
    finally:   # 그림자 계산의 중앙값이 남아 얼림 점수가 달라지던 것 — 셋 다 되돌림(12/20 점검 F6)
        _MODE[0], _ED[0], _FILL[0] = keep


def _slate(cards, date, need_off, recent, ledger_threads, _inner, _fill=None):
    _ED[0] = date
    _FILL[0] = imp_weights.fill_of(cards) if _fill is None else _fill   # 그날(오늘 소화 카드) 계산된 I 중앙값 — 검수 1. 그림자는 지면과 같은 값(_fill)
    need_off = min_off(date) if need_off is None else need_off
    ask_cards, asks = load_asks(date)
    if asks:   # 소화 장부로도 들어온 지정 카드는 일반 후보에서 뺀다 — 그림자(옛·새 순서)에 섞이지 않고, 늘 asks 파일의 최신 카드로 한 번만
        aid = {a['card'] for a in asks}
        cards = [c for c in cards if c.get('event_id') not in aid]
        recent = [c for c in (recent or []) if c.get('event_id') not in aid]
    # 'blog'(이웃 블로그·지메일 뉴스레터)도 후보 — 12/9까지 빠져 있어 지메일 카드 15장이 한 번도 못 실림(flow 점검으로 발견, 석스님 18:58 "데이터 활용 잘하자")
    pool = [c for c in cards if c.get('type', 'event') in ('event', 'report', 'blog') and c.get('event_id')]
    # 12/13 지메일 뉴스레터는 핫이슈 후보에서 뺌(석스님 12/13 오전, D-hq-2026-12-13-5 — 해석 글이라 의장 메모·석코노미 인뎁스·Lens·레이더 재료로 자리 옮김, 12/15 판부터)
    pool = [c for c in pool if not (str(c.get('event_id', '')).startswith('gmail:') and date >= '2026-12-15')]
    seen, uniq = set(), []
    for c in sorted(pool, key=lambda c: (-_rank(c), -(c.get('conf') or 0))):
        if c['event_id'] in seen:
            continue
        seen.add(c['event_id'])
        uniq.append(c)
    N_HOT = max(N_MIN, min(N_MAX, sum(1 for c in uniq if (c.get('score') or 0) >= HOT_SCORE)))   # 몇 건 싣나는 score 그대로, 순서는 파급력 더한 점수
    LM = lead_mode(date)
    if LM:   # 12/15 판부터: 관심 업종 1건씩 + 나머지 대장 업종, 축 밖 3건·다른 섹터 3개 규칙은 쓰지 않음(석스님 12/12 12:09)
        need_off = 0
        pick = lead_pick(uniq, N_HOT)
        req = required_groups(pick, uniq)   # 적격 후보가 있어 자리를 만든 필수 구성 — 최종 지면에도 있어야 함(Astra 검토 ④)
        N_HOT = max(N_MIN, len(pick))   # 대장 업종 카드가 적은 날은 억지로 12건 채우지 않음(최소 7건만)
    else:
        pick = [_slot(c, 'score') for c in uniq[:N_HOT]]
        req = []
    fixes = []
    off_n = sum(1 for s in pick if s['off_axis'])
    rest_off = [c for c in uniq[N_HOT:] if _off(c) and (c.get('score') or 0) >= OFF_SCORE]
    while off_n < need_off and rest_off:
        on = [i for i, s in enumerate(pick) if not s['off_axis']]
        if not on and len(pick) >= N_HOT:
            break
        c = rest_off.pop(0)
        if len(pick) < N_HOT:
            pick.append(_slot(c, '축 밖 보정'))
            fixes.append({'add': c['event_id']})
        else:
            j = on[-1]
            fixes.append({'out': pick[j]['card'], 'in': c['event_id'], 'why': f'축 밖 {off_n}<{need_off}'})
            pick[j] = _slot(c, '축 밖 보정')
        off_n += 1
    if off_n < need_off:  # ① 72시간 창문 실 카드
        have = {s['card'] for s in pick}
        wins = [c for c in (recent or []) if c.get('event_id') and c.get('event_id') not in have and _off(c) and _window_of(c)]
        wins.sort(key=lambda c: -(c.get('score') or 0))
        for c in wins:
            if off_n >= need_off:
                break
            if c['event_id'] in have:   # 같은 사건의 am·pm 사본이 두 자리를 차지하던 것(12/20 점검 F10)
                continue
            have.add(c['event_id'])
            on = [i for i, s in enumerate(pick) if not s['off_axis']]
            s = _slot(c, '창문 실 72시간')
            if len(pick) < N_HOT:
                pick.append(s)
            elif on:
                fixes.append({'out': pick[on[-1]]['card'], 'in': c['event_id'], 'why': '창문 실 72시간'})
                pick[on[-1]] = s
            else:
                break
            off_n += 1
    if off_n < need_off:  # ② 창문 메모 자리(기자가 실 장부 next_check로 씀)
        ww = week_windows(date)
        k = 0
        while off_n < need_off:
            w = ww[k % 2]
            k += 1
            nxt = (ledger_threads or {}).get(WIN_THR[w], {}).get('next_check') if isinstance(ledger_threads, dict) else None
            s = {'card': None, 'title': '', 'axis': [], 'off_axis': True, 'window': w, 'thr': [WIN_THR[w]], 'score': None, 'conf': None,
                 'research': True, 'desk': '창문-1' if w in DESK1 else '창문-2', 'why': '창문 메모', 'next_check': nxt, 'sector': rules.WINDOW_SECTOR.get(w, '기타')}
            on = [i for i, x in enumerate(pick) if not x['off_axis']]
            if len(pick) < N_HOT:
                pick.append(s)
            elif on:
                fixes.append({'out': pick[on[-1]]['card'], 'in': f'창문 메모:{w}', 'why': '축 밖 후보 모자람'})
                pick[on[-1]] = s
            else:
                break
            off_n += 1
    # ② 축 밖 최소 3건은 서로 다른 섹터(12/9 14:20) — 남은 축 밖 후보(점수 40↑) → 72시간 창문 카드 순서로 바꿔 넣는다
    have_ids = {s['card'] for s in pick}
    more = [c for c in uniq if c['event_id'] not in have_ids and _off(c) and (c.get('score') or 0) >= OFF_SCORE]
    more += sorted([c for c in (recent or []) if c.get('event_id') and c.get('event_id') not in have_ids and c.get('type', 'event') != 'gist' and _off(c)
                    and ((c.get('score') or 0) >= OFF_SCORE or _window_of(c))], key=lambda c: -_rank(c))
    if not LM:
        diversify(pick, more, fixes=fixes)
    while len(pick) < N_HOT:  # 카드가 7장도 안 되는 날 — 이번 주 창문 메모로 채움(억지 기사 대신)
        w = week_windows(date)[len(pick) % 2]
        pick.append({'card': None, 'title': '', 'axis': [], 'off_axis': True, 'window': w, 'thr': [WIN_THR[w]], 'score': None, 'conf': None,
                     'research': True, 'desk': '창문-1' if w in DESK1 else '창문-2', 'why': '카드 모자람 — 창문 메모', 'sector': rules.WINDOW_SECTOR.get(w, '기타')})
        off_n += 1
    pick.sort(key=lambda s: (s['why'] in ('창문 메모', '카드 모자람 — 창문 메모'), -(s.get('rank_score') or s['score'] or 0)))
    if _new_on(date):
        used = set(importance.selected_days((dt.date.fromisoformat(date) - dt.timedelta(days=4)).isoformat(),
                                            (dt.date.fromisoformat(date) - dt.timedelta(days=1)).isoformat()))
        rc = [c for c in (recent or []) if c.get('event_id') and c.get('type', 'event') in ('event', 'report', 'blog') and c['event_id'] not in used and not (str(c.get('event_id', '')).startswith('gmail:') and date >= '2026-12-15')]
        rescue(pick, uniq + rc, fixes)
    if asks and not _inner:   # 그림자(old·new) 비교에는 넣지 않음 — 측정이 섞이지 않게
        put_asks(pick, ask_cards, asks, fixes, need_off, date)
    ixg = [] if _inner else index_groups(date)   # 그림자(old·new) 비교에는 넣지 않음 — 지정 꼭지와 같게
    if ixg:
        rc = [c for c in (recent or []) if c.get('type', 'event') in ('event', 'report', 'blog') and not (str(c.get('event_id', '')).startswith('gmail:') and date >= '2026-12-15')]
        put_index(pick, ixg, uniq + sorted(rc, key=lambda c: -_rank(c)), fixes, need_off)
    for i, s in enumerate(pick, 1):
        s['rank'] = i
    # ① 겹침 — 같은 주인공 티커·같은 카드·같은 실을 한 묶음 '합칠 후보'로 표시(편집 진행이 한 기사로 합침)
    merge = rules.merge_groups(pick)
    for g in merge:
        for r in g['ranks']:
            pick[r - 1]['merge_with'] = [x for x in g['ranks'] if x != r]
            pick[r - 1]['merge_strong'] = bool(g.get('strong_pairs', {}).get(r))
    offs = [s for s in pick if s['off_axis']]
    sh = None if _inner else shadows(cards, uniq, pick, date, need_off, recent, ledger_threads)
    if sh is not None:
        sh['asks'] = [a['card'] for a in asks]   # 지정 꼭지 — 지표 M1~M4 'new'에서 뺌(12/11 검수 5)
    return {'ed': date, 'rank_ctx': {'mode': _MODE[0], 'fill': _FILL[0]},   # 순위 점수를 낸 문맥 — 얼림(freeze)이 같은 값을 적게
            'asks': [a['card'] for a in asks],
            'index_watch': [{k: g[k] for k in ('index', 'tier', 'kinds', 'n', 'tickers', 'rep')} for g in ixg],   # 그 판 범위(36시간 ∪ 직전 잠금 이후 미처리) 지수 변경 — 반드시 싣기
            'index_ids': sorted({i for g in ixg for i in (g.get('ids') or []) if i}),   # 선정 때 본 발표 식별자 — 06:20·07:40 뒤 index_diff.py diff가 차집합(결정 8번)
            'index_ids_at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'),
            'items': pick, 'min_off': need_off, 'off_n': len(offs), 'fixes': fixes, 'shadow': sh, 'required': req,
            'off_sectors': sorted({s.get('sector') or '기타' for s in offs}), 'merge': merge,
            'week_windows': week_windows(date),
            '_설명': '선정 코드 결과(편집 진행이 바꿔도 select check는 통과해야 함). desk=기자 배정, research=확신 80 미만이라 재조사 대상. '
                     'merge=합칠 후보(strong=같은 주인공·같은 카드라 꼭 합침, 아니면 같은 실이라 겹치는지 볼 것), sector=축 밖 섹터(서로 다른 3개↑), rank_score=score+파급력(적용일 뒤 0.5·min(130,score+파급력)/1.3+0.5·I, I 없으면 그날 I 중앙값 — core/thesis/imp_weights.json brief).'}


FREEZE_KEYS = ('event_id', 'type', 'axis', 'window', 'cls', 'score', 'conf', 'grade', 'thr', 'syms', 'members', 'claim', 'title',
               'src', 'url', 'date', 'pub', 'imp', 'by')   # 보유·비중 칸은 처음부터 고르지 않는다(카드에 없지만 화이트리스트로 막음)
VAULT_SLATE = os.path.join(HUB, 'core', 'brief', 'vault', 'slate')


def _sha(p):
    import hashlib
    h = hashlib.sha256()
    try:
        with open(p, 'rb') as fh:
            for blk in iter(lambda: fh.read(1 << 20), b''):
                h.update(blk)
        return h.hexdigest()[:16]
    except OSError:
        return None


def freeze(date, cards, recent, out, root=None, rehearsal=False, inputs=(), vault=None):
    """결정 21번 — 05:40 슬레이트의 후보 전부(오늘 카드 + 72시간 카드)·입력 버전(파일 지문)·순위 산정 시각·결과 순위를 그대로 얼림.
    실전 core/brief/vault/slate/<판>.json, 시험 core/brief/rehearsal/<판>/slate-frozen.json. 이미 있으면 덮지 않고 <판>-HHMM.json으로 더 남김.
    보유·비중은 FREEZE_KEYS 화이트리스트로 아예 고르지 않는다. → 쓴 경로 또는 None(적용일 전)."""
    if not edrules.get('slate_freeze', date, False):
        return None
    keep, cx = (_ED[0], _FILL[0], _MODE[0]), out.get('rank_ctx') or {}
    _ED[0], _FILL[0], _MODE[0] = date, cx.get('fill', _FILL[0]), cx.get('mode') or _MODE[0]   # 선정 때와 같은 문맥으로 점수를 적음
    try:
        return _freeze(date, cards, recent, out, root, rehearsal, inputs, vault)
    finally:
        _ED[0], _FILL[0], _MODE[0] = keep


def _freeze(date, cards, recent, out, root, rehearsal, inputs, vault):
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))

    def slim(c):
        d = {k: c[k] for k in FREEZE_KEYS if k in c}
        for k in ('claim', 'title'):
            if isinstance(d.get(k), str):
                d[k] = d[k][:200]
        d['rank_score'] = _rank(c)
        return d
    doc = {'ed': date, 'frozen_at': now.isoformat(timespec='seconds'), 'rehearsal': bool(rehearsal),
           'inputs': [{'path': os.path.relpath(p, root) if root and os.path.abspath(p).startswith(os.path.abspath(root)) else os.path.relpath(p, HUB), 'sha': _sha(p)} for p in inputs],
           'versions': {'rules_by_date': _sha(edrules.FILE), 'imp_weights': _sha(os.path.join(HUB, 'core', 'thesis', 'imp_weights.json')),
                        'index_changes': _sha(INDEX_FILE), 'brief_select': _sha(os.path.abspath(__file__)), 'importance': _sha(importance.__file__),
                        'lead': [g.get('name') for g in lead_groups()] if lead_mode(date) else None},
           'mode': 'new' if _new_on(date) else 'old', 'lead_mode': lead_mode(date),
           'cands': [slim(c) for c in cards if isinstance(c, dict) and c.get('event_id')],
           'recent': [slim(c) for c in (recent or []) if isinstance(c, dict) and c.get('event_id')],
           'picked': [{'rank': s.get('rank'), 'card': s.get('card'), 'why': s.get('why'), 'rank_score': s.get('rank_score')} for s in out.get('items') or []],
           'index_ids': out.get('index_ids') or [],
           'top3': {k: list(((out.get('shadow') or {}).get(k) or [])[:3]) for k in ('old', 'new', 'used')},   # 옛 순서·현행 점수순·실제 배치순
           '_설명': '결정 21번(GPT 검토 12/13) — 같은 후보로 옛 순서·현행 점수순·실제 배치순 상위 3건을 그림자 재생(재생 코드는 1/10 월간 판정 전까지). 보유·비중 없음.'}
    d = vault or (os.path.join(HUB, 'core', 'brief', 'rehearsal', date) if rehearsal else VAULT_SLATE)
    base = os.path.join(d, 'slate-frozen' if rehearsal and not vault else date)
    os.makedirs(d, exist_ok=True)
    body = (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    tmp = os.path.join(d, f'.{os.path.basename(base)}.{os.getpid()}.tmp')
    with open(tmp, 'wb') as fh:   # 완성본을 임시 파일에 쓴 뒤 덮어쓰지 않는 이름으로 건다(두 번째 시각 8 — 같은 분·동시 실행에도 앞 기록 보존)
        fh.write(body)
    try:
        for k in range(100):
            p = base + ('.json' if k == 0 else f'-{now:%H%M}' + ('' if k == 1 else f'-{k}') + '.json')
            try:
                os.link(tmp, p)
                return p
            except FileExistsError:
                continue
        raise OSError('얼림 파일 이름 100개 모두 있음')
    finally:
        os.unlink(tmp)


def rescue(pick, cands, fixes):
    """선점 구제(final.md 3-1·9절 1) — L≥0.6·P≥0.6·I≥70 카드를 하루 3건까지 아래 자리와 바꾸고, 1~3위에 조용한 선행 글이 최소 1건.
    바꿀 자리는 아래에서부터 같은 종류(관심 업종 안/밖)로 고르되, 그 자리가 필수 구성(관심 업종 축·매크로)의 마지막 한 건이면 건너뛴다(Astra 검토 ④).
    12/15 판부터(대장 업종 구성)는 축 밖 섹터 다양성 검사를 쓰지 않는다. 그 전 판은 축 밖 섹터 3개↑가 깨지지 않을 때만 바꾼다. 건수는 그대로.
    1~3위 최소 건수는 imp_weights.json brief.quiet_top3_min(0이면 끌어올리지 않음)."""
    LM = lead_mode(_ED[0])

    def ok_slot(j, new):
        if last_of_group(pick, j, new):
            return False
        if LM:
            return True
        if new['off_axis']:   # 옛 구성(12/14 판까지): 축 밖 섹터 3개↑ 규칙을 깨지 않게
            others = {x.get('sector') for k, x in enumerate(pick) if x['off_axis'] and k != j}
            if new['sector'] != pick[j].get('sector') and new['sector'] in others:
                return False
        was = rules.sector_check(pick)[0]
        return not was or rules.sector_check([new if k == j else x for k, x in enumerate(pick)])[0]

    def put(c, why, skip_quiet=True):
        off = _off(c)
        new = _slot(c, why)
        for j in reversed([i for i, s in enumerate(pick) if s.get('card') and bool(s['off_axis']) == bool(off) and not (skip_quiet and s.get('quiet'))]):
            if ok_slot(j, new):
                fixes.append({'out': pick[j]['card'], 'in': c['event_id'], 'why': why})
                pick[j] = new
                return j
        return None

    have = {s['card'] for s in pick if s.get('card')}
    pool = sorted([c for c in cands if c.get('event_id') not in have and _quiet(c)], key=lambda c: -c['imp']['I'])
    done, seen = 0, set()
    for c in pool:
        if done >= QUIET_MAX or c['event_id'] in seen:
            continue
        seen.add(c['event_id'])
        if put(c, '선점 구제') is not None:
            done += 1
    pick.sort(key=lambda s: (s['why'] in ('창문 메모', '카드 모자람 — 창문 메모'), -(s.get('rank_score') or s['score'] or 0)))
    if int(imp_weights.load('brief').get('quiet_top3_min') or 0) < 1:
        return pick
    if any(s.get('quiet') or s.get('quiet_loose') for s in pick[:3]):   # L·P만 맞는 글이 이미 1~3위면 그대로
        return pick
    qi = [i for i, s in enumerate(pick) if i >= 3 and s.get('quiet')]
    if not qi:   # 엄격 문턱(I≥70)을 넘는 글이 없으면 L·P만 맞는 가장 높은 I 한 건 — 매일 최소 1건
        qi = [i for i, s in enumerate(pick) if i >= 3 and s.get('card') and s.get('quiet_loose')]
    if not qi:   # 판 안에도 없으면 후보에서 L·P 맞는 가장 높은 I 한 건을 아래 같은 종류 자리와 바꿔 넣음
        have = {s['card'] for s in pick if s.get('card')}
        lp = sorted([c for c in cands if c.get('event_id') not in have and _quiet(c, False)], key=lambda c: -c['imp']['I'])
        for c in lp:
            j = put(c, '선점 구제(L·P)', skip_quiet=False)
            if j is not None:
                fixes[-1]['why'] = '선점 구제(L·P) — 1~3위 최소 1건'
                qi = [j]
                break
    if qi and len(pick) >= 3:
        j = max(qi, key=lambda i: pick[i].get('I') or 0)
        s = pick.pop(j)
        s['why'] = s['why'] + ' · 1~3위 조용한 선행'
        pick.insert(2, s)
        fixes.append({'move': s['card'], 'to': 3, 'why': '1~3위 조용한 선행 최소 1건'})
    return pick


def shadows(cards, uniq, pick, date, need_off, recent, ledger_threads):
    """그림자(final.md 3-1·5절) — old·new는 같은 축 밖·섹터 제약으로 다시 뽑은 판(old=구제 없음), 확산순(dup·views)·무작위는 후보 상위.
    지면엔 안 씀, imp.json에 남김. 창문 메모 자리(card 없음)는 뺀다."""
    import random
    ids = lambda doc: [x['card'] for x in doc['items'] if x.get('card')]
    rep = {id(c) for c in uniq}   # 같은 사건 사본이 여럿이면 지면이 고른 사본으로 — 순서식 차이만 남게(12/20 점검 F7). 들어온 순서는 그대로
    same = [c for c in cards if id(c) in rep]
    old = ids(slate(same, date, need_off, recent, ledger_threads, mode='old', _inner=True, _fill=_FILL[0]))
    blend = ids(slate(same, date, need_off, recent, ledger_threads, mode='blend', _inner=True, _fill=_FILL[0]))   # 점수식만의 효과(구제 전) — Astra 검토 위험 ③
    new_run = ids(slate(same, date, need_off, recent, ledger_threads, mode='new', _inner=True, _fill=_FILL[0]))
    spread = [c['event_id'] for c in sorted(uniq, key=lambda c: (-(c.get('dup') or len(c.get('members') or []) or 1), -(c.get('views') or 0)))]
    rnd = [c['event_id'] for c in uniq]
    random.Random(str(date)).shuffle(rnd)
    n = len(pick)
    return {'used': [s.get('card') for s in pick if s.get('card')], 'new': new_run, 'blend': blend, 'old': old, 'spread': spread[:n], 'random': rnd[:n],
            'applied': imp_weights.applies('brief', date), 'scored': sum(1 for c in uniq if imp_weights.imp_of(c) is not None),
            'cands': len(uniq)}   # 후보 수 — brain_metrics가 scored/cands 50% 미만이면 hq 편지(12/11 검수 11)


def has_i(x):
    return isinstance(x, dict) and isinstance(x.get('I'), (int, float))


def attach_imp(root, date, cards, recent=()):
    """오늘 카드: imp.json(서버 brain-imp 05:42가 서버 자료·sel_ctx로 씀)을 붙인다. 빠진 카드는 서버(시세 풀·사건 장부가 있는 곳)에서만
    판 날짜 06:00에서 자른 맥락(sel_ctx)으로 계산해 오늘 imp.json에 덧붙이고(다른 칸 보존), 클라우드 세션에서는 계산하지 않고
    비운다 — 그날 I 중앙값으로 섞인다(12/10 검수 1·2: 클라우드 server_ctx는 풀·장부가 없어 I가 틀림).
    지난 카드(recent): 그 날짜들의 imp.json에서 읽어 붙이고, 거기도 없으면 서버에서만 이 판 날짜로 자른 맥락으로 계산해
    메모리에만 붙인다(지난 날 imp.json엔 쓰지 않음 — 검수 1). 실패하면 옛 붙임 그대로."""
    try:
        ready = bool(root) and importance.server_ready()
        ctx = [None]

        def sel():
            if ctx[0] is None:
                ctx[0] = importance.sel_ctx(date, got=dt.datetime.now(importance.KST).isoformat(timespec='seconds'))
            return ctx[0]
        imp = importance.load_day(date, root)
        sha = {importance.card_key(c): importance.card_sha(c) for c in cards if isinstance(c, dict)}
        sha.update({c.get('event_id'): importance.card_sha(c) for c in cards if isinstance(c, dict) and c.get('event_id')})
        old = [k for k, v in imp.items() if isinstance(v, dict) and v.get('sha') and k in sha and v['sha'] != sha[k]]
        for k in old:   # 같은 id라도 글이 바뀐 카드 — 앞에 잰 I를 버리고 서버면 다시, 클라우드면 중앙값
            imp.pop(k)
        miss = [c for c in cards if isinstance(c, dict) and importance.card_key(c)
                and not has_i(imp.get(importance.card_key(c))) and not has_i(imp.get(c.get('event_id')))]   # 키가 있어도 I가 비었으면 빠진 것(검수 2차 3)
        if miss and ready:
            new = {k: v for k, v in importance.compute(sel(), importance.fill_known(miss, date, 'am', sel().cut)).items() if has_i(v) or k not in imp}
            imp.update(new)
            importance.merge_day(date, root, new)
        elif miss:
            print(f'imp 빠진 카드 {len(miss)}장 — 시세 풀·사건 장부가 없는 곳이라 계산하지 않음(그날 I 중앙값으로 섞임)', file=sys.stderr)
        importance.attach(cards, imp)
        if recent:
            past = {}
            d0 = dt.date.fromisoformat(date)
            for i in range(1, 4):
                past.update(importance.load_day((d0 - dt.timedelta(days=i)).isoformat(), root))
            importance.attach(list(recent), past)
            rmiss = [c for c in recent if isinstance(c, dict) and importance.card_key(c) and imp_weights.imp_of(c) is None]
            if rmiss and ready:   # 카드마다 제 묶음 날짜로 알려진 시각을 채움(전날 pm이면 전날 18:20 — 검수 2차 5)
                where = {}
                for i in range(0, 4):
                    day = (d0 - dt.timedelta(days=i)).isoformat()
                    for k in ('pm', 'am'):
                        for c in day_cards(root, day, (k,)):
                            where[importance.card_key(c)] = (day, k)
                filled = [importance.fill_known([c], *(where.get(importance.card_key(c)) or (date, 'am')), sel().cut)[0] for c in rmiss]
                importance.attach(rmiss, importance.compute(sel(), filled))
    except Exception as e:  # noqa: BLE001
        print(f'imp 붙이기 실패(옛 순서로): {e}', file=sys.stderr)
    return cards


IMP_WAIT_HM = (5, 55)   # 서버 brain-imp 05:42·05:47(늦으면 05:51~05:55 끝) 뒤 — slate는 이 시각까지 새 imp.json을 기다린다(12/10 검수 2차 2)


def imp_fresh(root, date):
    """day/<날짜>/imp.json이 '지금 am.json'으로 잰 것인가. ① imp.json에 적힌 am.json 지문(am_sha)이 지금 파일과 같으면 참
    ② 지문이 없는 옛 파일이면 계산 시각(cards_at·at)이 am.json 마지막 커밋(없으면 파일 수정) 시각보다 뒤일 때만 참."""
    import subprocess
    doc = _load(importance.day_path(date, root), None)
    if not isinstance(doc, dict) or not doc.get('cards'):
        return False
    rel = os.path.join('digest', 'day', date, 'am.json')
    am = os.path.join(root, rel)
    if not os.path.exists(am):
        return False   # 아직 안 당겨진 것 — 한 번은 당겨 본다
    if doc.get('am_sha'):
        return doc['am_sha'] == importance.file_sha(am)
    made = importance._dtm(doc.get('cards_at') or doc.get('at'))
    t = None
    try:
        dirty = subprocess.run(['git', '-C', root, 'status', '--porcelain', '--', rel], timeout=20, capture_output=True, text=True)
        if dirty.returncode == 0 and not dirty.stdout.strip():
            r = subprocess.run(['git', '-C', root, 'log', '-1', '--format=%cI', '--', rel], timeout=20, capture_output=True, text=True)
            t = importance._dtm(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:  # noqa: BLE001
        pass
    t = t or dt.datetime.fromtimestamp(os.path.getmtime(am), importance.KST)
    return bool(made and made >= t)


def wait_imp(root, date, now=None, sleep=30):
    """실전(판 날짜 = 오늘 KST)인데 지금 am.json으로 잰 day/<날짜>/imp.json이 아직 없으면 장부를 당기며 05:55까지 기다린다. 그 뒤면 한 번만 당김.
    끝내 없으면 그대로 간다 — attach_imp가 서버면 빠진 카드만 계산, 클라우드면 비우고 그날 중앙값으로 섞음. → 찾았나(bool)
    당기기가 실패하면 까닭(stderr)을 남긴다. 카드·장부를 읽기 전에 부른다(당기면서 바뀐 am.json을 읽게)."""
    import subprocess
    import time
    if not root:
        return False
    if imp_fresh(root, date):
        return True
    n = now or dt.datetime.now(importance.KST)
    if n.date().isoformat() != date or not os.path.isdir(os.path.join(root, '.git')):
        return False   # 지난 판·.git 없는 곳: 위 imp_fresh가 이미 거짓 — 파일이 있기만 해도 '입력 지문 일치'로 세던 것(12/20 아스트라 점검 F8)
    end = n.replace(hour=IMP_WAIT_HM[0], minute=IMP_WAIT_HM[1], second=0, microsecond=0)
    t0, last = time.monotonic(), None
    left = lambda: (end - n).total_seconds() - (time.monotonic() - t0)
    while True:
        try:
            r = subprocess.run(['git', '-C', root, 'pull', '-q', '--ff-only'], timeout=max(5, min(60, left())), capture_output=True, text=True)
            err = (r.stderr or '').strip()[-300:] if r.returncode else None
        except Exception as e:  # noqa: BLE001
            err = str(e)[:300]
        if err and err != last:
            print(f'장부 당기기 실패(imp 기다림): {err}', file=sys.stderr)
            last = err
        if imp_fresh(root, date):
            return True
        if left() <= 0:
            old = os.path.exists(importance.day_path(date, root))
            print(f'{"옛 카드로 잰 imp.json뿐" if old else "imp.json 없음"}({date}) — 서버 brain-imp 새 결과를 못 받음, 빠진 카드는 그날 중앙값으로 섞음', file=sys.stderr)
            return False
        time.sleep(max(1, min(sleep, left())))


def imp_status(root, date, cards, out, fresh):
    """그 판에 새 순서가 '정상 적용'됐나(Astra 검토 ⑤) — 실제로 잰 I 수·중앙값으로 메운 수·1~3위 실측 여부·입력 지문 대조.
    ok = 적용일 & 실측 1장 이상 & (05:42 계산이 지금 am.json 지문과 같음 또는 후보 절반 이상을 실제로 잼). ok가 아니면 그 판은 정상 적용으로 세지 않는다."""
    pool = [c for c in cards if isinstance(c, dict) and c.get('event_id') and c.get('type', 'event') in ('event', 'report', 'blog')]
    meas = sum(1 for c in pool if has_i(c.get('imp')))
    by = {c.get('event_id'): c for c in pool}
    top = [x.get('card') for x in (out.get('items') or [])[:3] if x.get('card')]
    top_m = sum(1 for k in top if has_i((by.get(k) or {}).get('imp')) or isinstance(next((x.get('I') for x in out['items'] if x.get('card') == k), None), (int, float)))
    match = bool(fresh) or (bool(root) and imp_fresh(root, date))
    applied = imp_weights.applies('brief', date)
    ok = bool(applied and meas > 0 and (match or meas >= IMP_OK_MIN * max(1, len(pool))))
    why = None if ok else ('적용일 아님·비상 전환' if not applied else ('실측 I 0장' if meas == 0 else '입력 지문 불일치 & 실측 절반 미만'))
    return {'ok': ok, 'why': why, 'measured': meas, 'filled': len(pool) - meas, 'cands': len(pool), 'top3_measured': top_m, 'top3': len(top),
            'input_match': match, 'applied': applied}


IMP_OK_MIN = 0.5   # 입력 지문이 안 맞아도 후보의 이만큼을 실제로 쟀으면 적용으로 봄(brain_metrics IMP_COVER_MIN과 같은 값)


def attach_recall(root, date, items, recs=None):
    """뇌 로직 6(final.md 3-3): 항목마다 recall[] — 오늘 단서에 닿는 지난 카드(활성도 순 3장 + 반대 1장). 기자 재료일 뿐 지면 칸 아님.
    순위·건수는 건드리지 않는다. recall.json(importance.py recall)이 없으면 서버에서 그 자리에서 만들고, 실패하면 빈 칸."""
    try:
        if recs is None:
            recs = importance.load_recall(date, root)
            if recs is None and root:
                recs = importance.recall_day(date, root)
        for it in items:
            if it.get('card'):
                it['recall'] = importance.for_item(it, recs or [])
    except Exception as e:  # noqa: BLE001
        print(f'다시 꺼내기 붙이기 실패(빈 칸): {e}', file=sys.stderr)
    return items


def check(doc, need_off=None, ed=None):
    """slate·front·판 어느 쪽이든 → (ok, msgs)"""
    if isinstance(doc, dict) and 'front' in doc:
        doc = doc['front']
    items = doc.get('items') if isinstance(doc, dict) and 'items' in doc else (doc or {}).get('hot') or []
    need_off = min_off(ed or (doc or {}).get('ed')) if need_off is None else need_off
    LM = lead_mode(ed or (doc or {}).get('ed'))
    if LM:   # 12/15 판부터 축 밖 최소치·다른 섹터 규칙 없음(대장 업종 구성)
        need_off = 0
    msgs = []
    if not N_MIN <= len(items) <= N_MAX:
        msgs.append(f'핫이슈 {len(items)}건({N_MIN}~{N_MAX}건)')
    off = sum(1 for s in items if not [a for a in (s.get('axis') or []) if a in AXES])
    if off < need_off:
        msgs.append(f'축 밖 {off}건 < {need_off}건')
    cards = [s.get('card') for s in items if s.get('card')]
    if len(cards) != len(set(cards)):
        msgs.append('같은 카드가 두 자리에')
    ed = ed or (doc or {}).get('ed')   # 석스님 지정 꼭지(asks/<판>.json)가 있으면 빠지면 안 됨
    asks, used = load_asks(ed)[1], set()
    msgs += ASK_ERRS
    for a in asks:   # 꼭지마다 다른 자리 하나 — slate는 그 자리의 주 카드, 판·대기판은 근거 카드 첫째이면서 지정 축
        ax = set(a.get('axis') or [])
        j = next((i for i, s in enumerate(items) if i not in used and (a['card'] == s.get('card') or a['card'] == (s.get('cards') or [None])[0] or s.get('ask') and a['card'] in (s.get('cards') or []))
                  and (not ax or ax & set(s.get('axis') or []))), None)
        if j is not None:
            used.add(j)
        else:
            msgs.append(f"석스님 지정 꼭지 빠짐 — {a.get('id')}({a['card']})")
    if 'hot' in (doc or {}):   # 판·대기판: 제목 주인공 겹침 = 실패(slate는 합칠 후보 표시만)
        msgs += [m for _, m in rules.overlap_check(items)[0]]
        msgs += freeze_check(items, ed)
    if 'hot' not in (doc or {}) and isinstance(doc, dict):   # slate — 입력 파일을 못 읽었으면 건수가 맞아도 실패
        msgs += [f"입력 파일 {'없음' if x.get('state') == 'missing' else '깨짐'} — {x.get('path')}" for x in ((doc.get('input_status') or {}).get('files') or [])
                 if x.get('state') in ('missing', 'broken')]
    if 'hot' not in (doc or {}) and LM and isinstance(doc, dict) and doc.get('items'):   # slate 자체 — 필수 구성
        msgs += [f'필수 구성 빠짐 — {g}' for g in doc.get('required') or [] if not any(g in groups_of(s) for s in items)]
    ok_sec, secs = rules.sector_check(items)
    if not ok_sec and off >= need_off and not LM:
        msgs.append(f'축 밖 섹터 {len(secs)}개({"·".join(sorted(secs))}) < {rules.MIN_SECTORS}')
    return not msgs, msgs


FREEZE_CHECK_FROM = edrules.since('brain_freeze', 'freeze') or '2026-12-15'   # 뇌 로직 동결 시작(rules_by_date brain_freeze) — 이 판부터 판·대기판을 slate 원본과 대조


def _primary(s):
    """지면 꼭지의 대표 카드 — card, 없으면 cards[0]."""
    return s.get('card') or (list(s.get('cards') or []) or [None])[0]


def freeze_check(items, ed, slate_doc=None):
    """동결 중 판·대기판 검사(Astra 검토 ④, RUN-front 2절) — 실패 문구 목록.
    ① 선정 원본(draft/<판>/slate.json)이 없으면 실패 ② slate 1~3위 조용한 선행 카드가 지면 1~3위 꼭지의 대표 카드여야 함(다른 꼭지 보조 근거로 들어가면 실패)
    ③ slate가 자리를 만든 필수 구성(관심 업종 축·매크로)이 지면에 남아 있어야 함 ④ 합침 뒤에도 slate 순서를 지켜야 함(꼭지마다 slate 최소 순위가 오름차순)."""
    if not ed or str(ed)[:10] < FREEZE_CHECK_FROM:
        return []
    if slate_doc is None:
        slate_doc = _load(os.path.join(HUB, 'core', 'brief', 'draft', str(ed)[:10], 'slate.json'), None)
    if not isinstance(slate_doc, dict) or not slate_doc.get('items'):
        return [f'선정 원본 없음 — core/brief/draft/{str(ed)[:10]}/slate.json(동결 중엔 원본 없이 통과하지 않음)']
    msgs = []
    sl = [x for x in slate_doc.get('items') or [] if isinstance(x, dict)]
    rank = {x['card']: (x.get('rank') or i + 1) for i, x in enumerate(sl) if x.get('card')}
    grp = {x['card']: groups_of(x) for x in sl if x.get('card')}
    hot = sorted([s for s in items or [] if isinstance(s, dict)], key=lambda s: s.get('rank') or 99)
    top_primary = {_primary(s) for s in hot[:3]}
    for x in sl[:3]:
        if x.get('card') and (x.get('quiet') or x.get('quiet_loose')) and x['card'] not in top_primary:
            msgs.append(f"slate 1~3위 조용한 선행이 지면 1~3위 꼭지의 대표 카드가 아님 — {x['card']}")
    for g in slate_doc.get('required') or []:
        if not any(g in groups_of(s) or g in grp.get(_primary(s), set()) for s in hot):
            msgs.append(f'필수 구성 빠짐 — {g}(slate에 적격 후보가 있었음)')
    seq = []
    for s in hot:
        rs = [rank[c] for c in [s.get('card')] + list(s.get('cards') or []) if c in rank]
        if rs:
            seq.append((min(rs), s.get('rank')))
    for (a, ra), (b, rb) in zip(seq, seq[1:]):
        if b < a:
            msgs.append(f'slate 순서가 바뀜 — 지면 {ra}위(slate {a}위) 뒤에 slate {b}위(지면 {rb}위) · 동결 중엔 합침만 허용')
            break
    return msgs


def fringe(merged, n=FRINGE_N):
    """변방 n건 — 축 밖·하/중·상위 3 출처 밖·창문·출처 다양하게. → [{id,axis,topic,rank,src,ch,title,link}]"""
    src_count = {}
    for x in (merged.get('low') or []) + (merged.get('mid_off') or []):
        k = x.get('ch') or x.get('src') or '?'
        src_count[k] = src_count.get(k, 0) + 1
    top3 = {k for k, _ in sorted(src_count.items(), key=lambda kv: -kv[1])[:3]} if len(src_count) > 5 else set()
    allc = [x for x in (merged.get('mid_off') or []) + (merged.get('low') or [])
            if x.get('axis') not in AXES and x.get('rank') in ('하', '중', '버림?')]
    key = lambda x: ({'중': 0, '하': 1}.get(x.get('rank'), 2), -(x.get('dup') or 1), -(x.get('views') or 0))
    outer = sorted([x for x in allc if (x.get('ch') or x.get('src') or '?') not in top3], key=key)
    inner = sorted([x for x in allc if (x.get('ch') or x.get('src') or '?') in top3], key=key)
    seen_id, out, used_ax, used_ch = set(), [], set(), set()
    for strict, cand in ((2, outer), (1, outer), (0, outer), (2, inner), (1, inner), (0, inner)):
        # 상위 3 출처 밖에서 창문·출처 둘 다 새것 → 하나만 새것 → 아무거나, 그래도 모자라면 상위 3 출처 안에서 같은 순서
        for x in cand:
            if len(out) >= n:
                break
            if x['id'] in seen_id:
                continue
            new_ax, new_ch = x.get('axis') not in used_ax, (x.get('ch') or x.get('src')) not in used_ch
            if (strict == 2 and new_ax and new_ch) or (strict == 1 and (new_ax or new_ch)) or strict == 0:
                out.append({k: x.get(k) for k in ('id', 'axis', 'topic', 'rank', 'src', 'ch', 'title', 'link')})
                seen_id.add(x['id'])
                used_ax.add(x.get('axis'))
                used_ch.add(x.get('ch') or x.get('src'))
    return out


def street(cards, stance=None, date=None, hours=72):
    """리포트 카드 → {candidates, contra, contra_n, contra_none}. 공개 칸 이름(CONTRACT 3절 street)으로 미리 채움(목표가 숫자 없음)."""
    reps = [c for c in cards if c.get('type') == 'report' or c.get('kind') == 'report' or c.get('report')]
    if date:
        lo = (dt.date.fromisoformat(date) - dt.timedelta(hours=hours)).isoformat()
        reps = [c for c in reps if str((c.get('report') or {}).get('date') or c.get('made_at') or date)[:10] >= lo[:10]]

    def view_of(c):
        v = (c.get('report') or {}).get('view')
        if isinstance(v, dict):
            return v.get('target') or v.get('rating') or 'none'
        return v or 'none'

    def is_contra(c):
        vc = str((c.get('report') or {}).get('vs_consensus') or c.get('vs_consensus') or '').strip()
        diff_cons = bool(vc) and vc != '같음'
        opp = stance in OPP and c.get('stance') == OPP[stance]
        return opp or diff_cons

    rows = []
    for c in sorted(reps, key=lambda c: ({'A': 0, 'B': 1}.get(c.get('grade') or (c.get('report') or {}).get('grade'), 2), -(c.get('conf') or 0))):
        r = c.get('report') or {}
        rows.append({'card': c.get('event_id'), 'broker': r.get('broker'), 'title': r.get('title') or c.get('title'), 'url': r.get('url') or c.get('link') or '',
                     'grade': c.get('grade') or r.get('grade'), 'thesis': c.get('claim'), 'view': (r.get('view') or {}).get('rating') if isinstance(r.get('view'), dict) else view_of(c),
                     'target_dir': view_of(c), 'target_chg_pct': ('⟦card:%s|target_chg_pct|pct1⟧' % c.get('event_id')) if isinstance(r.get('target_chg_pct'), (int, float)) else None,
                     'stance': c.get('stance'), 'contra': is_contra(c)})
    contra = [x for x in rows if x['contra']]
    return {'candidates': rows, 'contra': contra, 'contra_n': len(contra), 'contra_none': None if contra else CONTRA_NONE,
            '_설명': 'same_as_us는 증권가 기자가 판단해 정한다(contra=true면 반대 후보). 목표가 숫자는 싣지 않는다 — 변화율 토큰만.'}


# ── 대기판 Front 합치기(코드 — 문장을 쓰지 않고 모으기만) ──
def assemble(draft, out_path):
    """draft/hot-N.json(핫이슈 한 건, 선택 칸 pred) + street.json({street, contra, contra_none}) + ticker.json(선택)
    → 대기판 front.json(계약 3절, 잠금 전 모양). 이미 있는 front.json의 summary·meaning·preds(편집장 몫)는 지킨다."""
    old = _load(out_path, {}) or {}
    hots = []
    for f in sorted(glob.glob(os.path.join(draft, 'hot-*.json')), key=lambda x: int(''.join(c for c in os.path.basename(x) if c.isdigit()) or 0)):
        h = _load(f)
        if isinstance(h, dict) and h.get('title'):
            hots.append(h)
    preds = [p for p in (old.get('preds') or []) if isinstance(p, dict)]
    have = {p.get('id') for p in preds}
    for h in hots:
        p = h.pop('pred', None)
        if isinstance(p, dict) and p.get('id') not in have:
            preds.append(p)
            have.add(p.get('id'))
        h['axis'] = [a for a in (h.get('axis') or []) if a in AXES]
        h['off_axis'] = not h['axis']
    hots.sort(key=lambda h: h.get('rank') or 99)
    for i, h in enumerate(hots, 1):
        h['rank'] = i
    st = _load(os.path.join(draft, 'street.json'), {}) or {}
    front = {
        'summary': old.get('summary') or '',
        'meaning': old.get('meaning') or {},
        'hot': hots,
        'street': st.get('street') or old.get('street') or [],
        'contra': st.get('contra') or old.get('contra') or {},
        'preds': preds,
    }
    if st.get('contra_none') or old.get('contra_none'):
        front['contra_none'] = st.get('contra_none') or old.get('contra_none')
    # 12/8 구성 개편(석스님 10:21): 논쟁은 증권가 기자(street.json), 일정 한 줄·Desk 읽기는 편집장(front.json) — 있으면 그대로 싣는다
    # 12/12 석스님 단순화(12/15판부터): 오늘의 논쟁(debate)과 사건 확률 풀이(desk_reads.odds)는 싣지 않는다 — 기자가 습관대로 써도 여기서 걸러짐
    # 12/20 석스님 결정(B): 실적 한 줄(earn)은 싣지 않는다 — Front는 화면 코드가 '최근 7일 어닝콜 N건 ›' 링크만 단다(brief/desk.js earnCards)
    for k in ('cal_look', 'desk_reads'):
        v = st.get(k) or old.get(k)
        if v:
            front[k] = v
    if isinstance(front.get('desk_reads'), dict):
        front['desk_reads'] = {k: v for k, v in front['desk_reads'].items() if k != 'odds'}
    tk = _load(os.path.join(draft, 'ticker.json')) or old.get('ticker')
    if tk:
        front['ticker'] = tk.get('ticker') if isinstance(tk, dict) else tk
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + '.tmp'
    open(tmp, 'w', encoding='utf-8').write(json.dumps(front, ensure_ascii=False, indent=1) + '\n')
    os.replace(tmp, out_path)
    return {'hot': len(hots), 'off_axis': sum(1 for h in hots if h['off_axis']), 'street': len(front['street']), 'preds': len(preds),
            'kept_meaning': bool(old.get('meaning'))}


# ── 시험 ──
def _imp_selftest():
    """imp 기다림·붙임(12/10 검수 2차 2·3·5): 옛 카드로 잰 imp.json은 안 받고, I가 빈 카드는 다시 재고, 지난 저녁 카드는 전날 18:20으로 잰다."""
    import tempfile
    root, day = tempfile.mkdtemp(prefix='impst-'), '2026-12-11'
    old = importance.server_ctx, importance.server_ready
    seen = []

    def put(d, k, cards):
        p = os.path.join(root, 'digest', 'day', d, f'{k}.json')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump({'cards': cards}, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
        return p
    try:
        am = [{'event_id': 'cl:a', 'type': 'event', 'claim': '수주가 늘었다'}, {'event_id': 'cl:b', 'type': 'event', 'claim': '재고가 줄었다'}]
        p = put(day, 'am', am)
        pm = [{'event_id': 'cl:p', 'type': 'event', 'claim': '저녁 소식'}]
        put('2026-12-10', 'pm', pm)
        assert imp_fresh(root, day) is False and wait_imp(root, day, now=dt.datetime(2026, 12, 12, 5, 50, tzinfo=importance.KST)) is False   # 지난 날짜는 안 기다림
        importance.merge_day(day, root, {'cl:a': {'I': 40.0}, 'cl:b': {'I': None, 'err': 'x'}}, am_sha=importance.file_sha(p))
        assert imp_fresh(root, day) is True
        put(day, 'am', am + [{'event_id': 'cl:c', 'type': 'event', 'claim': '새 카드'}])
        assert imp_fresh(root, day) is False   # 카드가 바뀜 → 옛 카드로 잰 것
        importance.server_ready = lambda: True
        importance.server_ctx = lambda d: importance.Ctx(d, closes=lambda s: [], news=lambda s, a, b: [], eps=lambda s: [], history=lambda d, n: [], hot_thr=set())
        real = importance.compute
        importance.compute = lambda ctx, cs: (seen.extend((c['event_id'], c.get('known_at')) for c in cs), real(ctx, cs))[1]
        cards, recent = _cards(_load(p)), day_cards(root, '2026-12-10', ('pm',))
        attach_imp(root, day, cards, recent)
        importance.compute = real
        assert dict(seen).keys() == {'cl:b', 'cl:c', 'cl:p'}, seen   # 값이 있는 a는 그대로, I가 빈 b는 다시
        assert dict(seen)['cl:p'] == '2026-12-10T18:20:00+09:00' and dict(seen)['cl:b'] == '2026-12-11T05:50:00+09:00', seen
        assert all(imp_weights.imp_of(c) is not None for c in cards + recent) and cards[0]['imp']['I'] == 40.0
        assert 'cl:p' not in importance.load_day('2026-12-10', root)   # 지난 날 파일엔 안 씀
        importance.server_ready = lambda: False   # 클라우드: 글이 바뀐 카드는 앞에 잰 I를 붙이지 않고 비움
        chg = [dict(am[1], claim='재고가 도로 늘었다'), dict(am[1])]
        attach_imp(root, day, chg[:1]); attach_imp(root, day, chg[1:])
        assert imp_weights.imp_of(chg[0]) is None and imp_weights.imp_of(chg[1]) is not None, chg
    finally:
        importance.server_ctx, importance.server_ready = old
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def selftest():
    """시험은 옛 적용일(12/12)을 기준으로 짠 사례가 많아 imp_weights 적용일만 시험 동안 12/12로 둔다(실제 파일은 12/15)."""
    keep = imp_weights._doc
    imp_weights._doc = lambda: dict(keep(), apply_from={'brief': '2026-12-12', 'seokonomy': '2026-12-12'})
    try:
        return _selftest()
    finally:
        imp_weights._doc = keep


def _pm_blog_selftest():
    """12/22 다11 — 저녁 블로그 비교: 미래 카드·지메일·겹침을 빼고 공식 결과는 그대로."""
    import tempfile
    root, D = tempfile.mkdtemp(), '2026-12-23'
    K = dt.timezone(dt.timedelta(hours=9))
    os.makedirs(os.path.join(root, 'digest', 'day', D))
    b = lambda i, **k: {'event_id': i, 'type': 'blog', 'claim': i, 'score': 95, 'axis': ['semi'], 'conf': 85, **k}   # noqa: E731
    p = os.path.join(root, 'digest', 'day', D, 'pm.json')
    json.dump({'cards': [b('blog:1'), b('gmail:1'), b('am'), b('blog:late', made_at='2026-12-23T18:50+09:00'), b('blog:2', made_at='2026-12-22T18:55+09:00'), {**b('r'), 'type': 'report'}]}, open(p, 'w'))
    am = [{'event_id': 'am', 'type': 'blog'}]
    ids = lambda h, m=0: [c['event_id'] for c in pm_blog(root, D, am, dt.datetime(2026, 12, 23, h, m, tzinfo=K))]   # noqa: E731
    assert ids(5, 45) == ['blog:1', 'blog:2'], ids(5, 45)
    assert ids(20) == ['blog:2'], '지난 판 재실행에서는 시각이 적힌 것만'
    at = lambda *a: [c['event_id'] for c in pm_blog(root, D, am, dt.datetime(*a, tzinfo=K))]   # noqa: E731  카드·문서 둘 다 시각이 없는 blog:1로 live 양 끝을 봄
    assert at(2026, 12, 20, 12, 0) == ['blog:2'] and at(2026, 12, 22, 17, 59) == ['blog:2'], '며칠 앞서(전날 18:00 전) 돌리면 시각 없는 카드는 안 믿음'
    assert at(2026, 12, 22, 18, 0) == ['blog:1', 'blog:2'] and at(2026, 12, 23, 8, 0) == ['blog:1', 'blog:2'] and at(2026, 12, 23, 8, 1) == ['blog:2'], '전날 18:00~판 날 08:00에만 믿음'
    json.dump({'made_at': '2026-12-22T19:00+09:00', 'cards': [b('blog:1')]}, open(p, 'w'))
    assert 'blog:1' in ids(20) and len(pm_blog(root, D, am, dt.datetime(2026, 12, 20, 12, 0, tzinfo=K))) <= len(ids(20)), '며칠 앞서 돌리면 시각 없는 카드는 안 믿음'
    assert ids(20) == ['blog:1'] and pm_blog(root, '2026-12-24', am) == [] and pm_blog(None, D, am) == []
    cs = [{'event_id': f'cl:{i}', 'type': 'event', 'claim': f'사건 {i}', 'score': 90 - i, 'axis': ['semi'] if i % 2 else ['ai'], 'conf': 85, 'thr': []} for i in range(12)]
    o = slate(cs, D, 0)
    before = json.dumps(o, ensure_ascii=False, sort_keys=True, default=str)
    r = pm_blog_shadow([b('blog:1')], cs, D, 0, [], {}, o)
    assert before == json.dumps(o, ensure_ascii=False, sort_keys=True, default=str) and r['added'] == 1 and r['in'] == ['blog:1'], r
    assert pm_blog_shadow([], cs, D, 0, [], {}, o)['in'] == [] and PM_BLOG_FROM is None


def _selftest():
    _pm_blog_selftest()
    _imp_selftest()
    global ASKS, INDEX_FILE
    import tempfile
    keep_asks, ASKS = ASKS, tempfile.mkdtemp()   # 실제 지정 꼭지 파일이 시험에 섞이지 않게
    keep_ix, INDEX_FILE = INDEX_FILE, os.path.join(ASKS, 'no_index_changes.json')   # 실제 지수 변경 파일도
    def card(i, score, axis, window=None, thr=None, conf=85):
        return {'event_id': f'cl:{i}', 'type': 'event', 'claim': f'사건 {i}', 'score': score, 'axis': axis, 'window': window, 'thr': thr or [], 'conf': conf}
    # 축 밖 2건짜리 가짜 입력 → 3건으로 고쳐짐
    cards = [card(i, 90 - i, ['semi'] if i % 2 else ['ai']) for i in range(6)] + \
            [card(10, 70, [], 'macro'), card(11, 65, [], 'energy'), card(12, 55, [], 'geo'), card(13, 30, [], 'bio')]
    s = slate(cards, '2026-12-08', need_off=3)
    assert N_MIN <= len(s['items']) <= N_MAX and s['off_n'] >= 3, s
    assert any(f.get('in') == 'cl:12' for f in s['fixes']), s['fixes']
    assert check(s, 3)[0]
    # Astra 검토 ④(12/13): 동결 판 검사 — 1~3위 조용한 선행은 지면 1~3위 꼭지의 대표 카드여야(보조 근거로 합쳐지면 실패),
    # 필수 구성 유지, 합침 뒤 순서 보존, 선정 원본 없으면 실패
    _sl = {'items': [{'card': 'q1', 'quiet': True, 'rank': 1}, {'card': 'n2', 'rank': 2}, {'card': 'n3', 'quiet_loose': True, 'rank': 3},
                     {'card': 'cy', 'axis': ['cyber'], 'why': '관심 업종 cyber', 'rank': 4}, {'card': 'n5', 'rank': 5}], 'required': ['cyber']}
    E = '2026-12-15'
    ok_hot = [{'rank': 1, 'cards': ['q1']}, {'rank': 2, 'cards': ['n2', 'n5']}, {'rank': 3, 'cards': ['n3']}, {'rank': 4, 'cards': ['cy'], 'axis': ['cyber']}]
    assert freeze_check(ok_hot, E, _sl) == [], freeze_check(ok_hot, E, _sl)                       # 합침(5위를 2위에)은 통과
    m_ = freeze_check([{'rank': 1, 'cards': ['n2', 'q1']}, {'rank': 2, 'cards': ['n3']}, {'rank': 3, 'cards': ['cy'], 'axis': ['cyber']}], E, _sl)
    assert any('대표 카드가 아님' in x and 'q1' in x for x in m_), m_                              # 1위 선행이 2위 꼭지의 보조 근거로만
    m_ = freeze_check([{'rank': 1, 'cards': ['q1']}, {'rank': 2, 'cards': ['n2']}, {'rank': 3, 'cards': ['n3', 'cy']}, {'rank': 4, 'cards': ['n5']}], E, _sl)
    assert any('필수 구성 빠짐 — cyber' in x for x in m_), m_                                       # 보안 카드가 남의 꼭지 보조 근거로만 남으면 빠진 것
    m_ = freeze_check([{'rank': 1, 'cards': ['q1']}, {'rank': 2, 'cards': ['n2']}, {'rank': 3, 'cards': ['n3']}, {'rank': 4, 'cards': ['n5']}], E, _sl)
    assert any('필수 구성 빠짐 — cyber' in x for x in m_), m_                                       # 마지막 보안 기사가 사라짐
    m_ = freeze_check([{'rank': 1, 'cards': ['q1']}, {'rank': 2, 'cards': ['n3']}, {'rank': 3, 'cards': ['n2']}, {'rank': 4, 'cards': ['cy'], 'axis': ['cyber']}], E, _sl)
    assert any('순서가 바뀜' in x for x in m_), m_                                                  # 2·3위 뒤바꿈
    assert freeze_check(ok_hot, '2026-12-12', _sl) == []                                            # 동결 전 판은 대조 안 함
    assert any('선정 원본 없음' in x for x in freeze_check(ok_hot, E, {}))
    # 구제가 필수 구성의 마지막 한 건을 밀어내지 않음(보안 1건뿐인 판에 AI 선행 후보 구제)
    _ED[0] = E
    keep_lm = edrules.get
    edrules.get = lambda k, d, dflt=None: True if k == 'lead_mode' else keep_lm(k, d, dflt)
    try:
        pk = [_slot(dict(card(i, 90 - i, ['ai']), imp={'I': 50, 'L': 0.1, 'P': 0.1}), 'score') for i in range(6)]
        pk.append(_slot(dict(card(40, 45, ['cyber']), imp={'I': 30, 'L': 0.1, 'P': 0.1}), '관심 업종 cyber'))
        qc = dict(card(41, 41, ['ai']), imp={'I': 90, 'L': 0.9, 'P': 0.9})
        fx = []
        rescue(pk, [qc], fx)
        assert any(x['card'] == 'cl:40' for x in pk) and any(x['card'] == 'cl:41' for x in pk), [(x['card'], x['why']) for x in pk]
        assert next(f for f in fx if f.get('in') == 'cl:41')['out'] == 'cl:5', fx                   # 보안 대신 그 위 AI 자리와 바꿈
    finally:
        edrules.get = keep_lm
        _ED[0] = None
    # Astra 검토 ⑤: 중요도 계산이 비면 정상 적용으로 세지 않음
    keep_ap = imp_weights.applies
    imp_weights.applies = lambda p_, d_=None: True
    try:
        st_ = imp_status(None, E, [{'event_id': 'a', 'type': 'event'}, {'event_id': 'b', 'type': 'event'}], {'items': [{'card': 'a'}]}, True)
        assert not st_['ok'] and st_['why'] == '실측 I 0장' and st_['filled'] == 2, st_
        st_ = imp_status(None, E, [{'event_id': 'a', 'type': 'event', 'imp': {'I': 40}}, {'event_id': 'b', 'type': 'event'}], {'items': [{'card': 'a'}]}, False)
        assert st_['ok'] and st_['top3_measured'] == 1 and not st_['input_match'], st_   # 지문은 안 맞아도 절반을 실제로 잼
        st_ = imp_status(None, E, [{'event_id': k, 'type': 'event', 'imp': {'I': 40} if k == 'a' else None} for k in 'abc'], {'items': []}, False)
        assert not st_['ok'] and '불일치' in st_['why'], st_
    finally:
        imp_weights.applies = keep_ap
    # 축 밖 후보가 모자라면(score 40 미만만) 창문 실 72시간 → 창문 메모
    cards2 = [card(i, 90 - i, ['semi']) for i in range(9)] + [card(13, 30, [], 'bio')]
    recent = [card(20, 50, [], 'china', ['win-china'])]
    s2 = slate(cards2, '2026-12-08', need_off=3, recent=recent)
    whys = [x['why'] for x in s2['items']]
    assert s2['off_n'] == 3 and '창문 실 72시간' in whys and whys.count('창문 메모') == 2, whys
    assert {x['window'] for x in s2['items'] if x['why'] == '창문 메모'} <= set(week_windows('2026-12-08'))
    ok, msgs = check({'hot': [{'axis': ['ai']}] * 6 + [{'axis': []}] * 2}, 3)
    assert not ok and any('축 밖 2건' in m for m in msgs)
    # 카드 4장뿐인 날
    s3 = slate(cards[:4], '2026-12-08', need_off=3)
    assert len(s3['items']) == N_MIN and s3['off_n'] >= 3
    # 점수 60 이상이 14장인 날 → 12건에서 자름
    s4 = slate([card(i, 95 - i, ['ai']) for i in range(10)] + [card(30 + i, 80, [], 'macro') for i in range(4)], '2026-12-08', need_off=3)
    assert len(s4['items']) == N_MAX, len(s4['items'])
    # 뇌 로직(12/10부터 — 12/9 18:41 당김): 조용한 선행 글 구제·1~3위 최소 1건, 그 전날은 옛 순서 그대로(그림자만)
    def imp(c, I, L=0.4, P=0.3):
        return dict(c, imp={'I': I, 'L': L, 'P': P})
    base = [imp(card(i, 95 - i, ['ai']), 20) for i in range(8)] + [imp(card(30 + i, 70, [], w), 20) for i, w in enumerate(['macro', 'energy', 'bio'])]
    quiet = imp(card(50, 62, ['semi']), 78, 0.8, 0.9)
    old10 = slate(base + [quiet], '2026-12-11', need_off=3)
    assert 'cl:50' not in [x['card'] for x in old10['items'][:3]] and not old10['shadow']['applied']
    new11 = slate(base + [quiet], '2026-12-12', need_off=3)   # 적용 첫날(12/12 — 12/11 안전장치 오작동으로 하루 밀림) 경계 — 제미나이 검토 12/9 채택
    assert 'cl:50' in [x['card'] for x in new11['items'][:3]], [(x['card'], x['rank_score']) for x in new11['items']]
    assert len(new11['items']) == len(old10['items']) and new11['off_n'] >= 3 and check(new11, 3)[0]
    assert set(new11['shadow']) >= {'new', 'old', 'spread', 'random'}
    loose = imp(card(51, 90, ['semi']), 55, 0.7, 0.7)   # I<70이지만 L·P 맞음 → 1~3위에 끌어올림
    s6 = slate([imp(card(i, 99 - i, ['ai']), 20) for i in range(8)] + [loose] + base[8:], '2026-12-12', need_off=3)
    assert any(x.get('quiet_loose') for x in s6['items'][:3]), [(x['card'], x.get('quiet_loose')) for x in s6['items']]
    # 검토 12/9 반영: 구제는 하루 3건까지(한 건에서 멈추지 않음), 판 밖 L·P 글도 1~3위로, 그림자 old·new는 같은 제약
    qs = [imp(card(60 + i, 5, ['semi']), 72 + i, 0.8, 0.8) for i in range(4)]   # 옛 점수 아주 낮아 스스로는 못 듦
    s7 = slate(base + qs, '2026-12-12', need_off=3)
    assert sum(1 for f in s7['fixes'] if f.get('why') == '선점 구제') == 3, s7['fixes']
    assert s7['off_n'] >= 3 and check(s7, 3)[0]
    out_lp = imp(card(70, 30, ['semi']), 50, 0.7, 0.7)
    s8 = slate(base + [out_lp], '2026-12-12', need_off=3)
    assert s8['items'][2]['card'] == 'cl:70', [(x['card'], x['why']) for x in s8['items']]
    sh = s7['shadow']
    assert 'cl:63' not in sh['old'] and 'cl:63' in sh['new'] and len(sh['old']) == len(sh['new'])
    # 12/10 검수 1: I 없는 카드는 그날 I 중앙값으로 섞음 — 옛 점수(최대 130) 그대로 1위를 차지하지 않음
    noI = card(80, 99, ['semi'])
    s9 = slate([imp(card(i, 60, ['ai']), 90) for i in range(8)] + [noI] + base[8:], '2026-12-12', need_off=3)
    x9 = next(x for x in s9['items'] if x['card'] == 'cl:80')
    assert x9['rank_score'] == imp_weights.blend('brief', 99 + rules.impact(noI), None, date='2026-12-12', fill=90) <= 100, x9['rank_score']
    assert s9['items'][0]['card'] != 'cl:80' or x9['rank_score'] >= max(x['rank_score'] for x in s9['items'] if x['card'] != 'cl:80')
    old9 = slate([imp(card(i, 60, ['ai']), 90) for i in range(8)] + [noI] + base[8:], '2026-12-09', need_off=3)   # 적용 전 — 옛 점수 그대로
    assert next(x for x in old9['items'] if x['card'] == 'cl:80')['rank_score'] == 99 + rules.impact(noI)
    # 검수 3: 선점 구제가 '기타' 섹터 카드를 넣어 축 밖 서로 다른 섹터 3개를 깨지 않음
    q_etc = imp(card(81, 5, [], 'china'), 85, 0.8, 0.8)
    s10 = slate(base + [q_etc], '2026-12-12', need_off=3)
    assert rules.sector_check(s10['items'])[0] and 'cl:81' not in [x['card'] for x in s10['items']], [(x['card'], x.get('sector')) for x in s10['items']]
    # 검수 9: L·P만 맞는 글이 이미 1위면 3위로 끌어내리지 않음
    top_loose = imp(card(82, 99, ['semi']), 55, 0.7, 0.7)
    s11 = slate([top_loose] + base, '2026-12-12', need_off=3)
    assert s11['items'][0]['card'] == 'cl:82', [(x['card'], x['why']) for x in s11['items'][:4]]
    assert not any(f.get('move') for f in s11['fixes']), s11['fixes']
    # 변방 5: 축 밖·출처·창문 다양하게, 상위 3 출처 밖
    low = [{'id': f'x{i}', 'axis': ax, 'rank': '하', 'src': 'tg', 'ch': ch, 'dup': 1, 'views': 100 - i, 'title': f't{i}'}
           for i, (ax, ch) in enumerate([('bio', '큰방'), ('bio', '큰방'), ('china', '큰방'), ('geo', '둘방'), ('geo', '둘방'), ('energy', '셋방'),
                                         ('energy', '셋방'), ('eujp', 'a'), ('consumer', 'b'), ('policy', 'c'), ('ai', 'd'), ('macro', 'e')])]
    fr = fringe({'topics': [], 'low': low, 'mid_off': []})
    assert len(fr) == 5 and len({x['axis'] for x in fr}) == 5 and all(x['axis'] != 'ai' for x in fr), fr
    assert len([x for x in fr if x['ch'] in ('큰방', '둘방', '셋방')]) == 1, fr  # 상위 3 출처 밖이 4건뿐이라 1건만 안에서
    # 반대 리포트 1편
    reps = [{'event_id': 'r1', 'type': 'report', 'grade': 'A', 'claim': '메모리 좋다', 'stance': 'bull', 'report': {'broker': '갑', 'view': {'target': 'up'}, 'target_chg_pct': 10}},
            {'event_id': 'r2', 'type': 'report', 'grade': 'B', 'claim': '메모리 고점', 'stance': 'bear', 'report': {'broker': '을', 'view': 'down'}},
            {'event_id': 'r3', 'type': 'report', 'grade': 'B', 'claim': '보안 무난', 'stance': 'neutral', 'report': {'broker': '병', 'vs_consensus': '같음'}}]
    st = street(reps, stance='bull')
    assert st['contra_n'] == 1 and st['contra'][0]['card'] == 'r2' and st['candidates'][0]['target_chg_pct'].startswith('⟦card:r1')
    assert street(reps[:1], stance='bull')['contra_none'] == CONTRA_NONE
    # 합치기: 편집장 칸 보존, pred 모음, off_axis 다시 셈
    import tempfile
    tmp = tempfile.mkdtemp()
    dr = os.path.join(tmp, 'draft')
    os.makedirs(dr)
    for i in range(1, 4):
        json.dump({'rank': i, 'title': f'제목 {i}', 'axis': ['ai'] if i == 1 else [], 'off_axis': False, 'fact': ['a', 'b', 'c'],
                   'pred': {'id': f'P-brief-2026-12-08-{i}'}}, open(os.path.join(dr, f'hot-{i}.json'), 'w'), ensure_ascii=False)
    json.dump({'street': [{'broker': '갑'}], 'contra': {'text': 't', 'would_show': 'w', 'target': 'meaning'}}, open(os.path.join(dr, 'street.json'), 'w'))
    outp = os.path.join(tmp, 'hold', 'front.json')
    os.makedirs(os.path.dirname(outp))
    json.dump({'summary': '편집장 문장', 'meaning': {'line': 'x'}, 'preds': [{'id': 'P-brief-2026-12-08-9'}]}, open(outp, 'w'), ensure_ascii=False)
    r = assemble(dr, outp)
    fr2 = json.load(open(outp, encoding='utf-8'))
    assert r['hot'] == 3 and r['off_axis'] == 2 and fr2['summary'] == '편집장 문장' and len(fr2['preds']) == 4 and 'pred' not in fr2['hot'][0]
    # 12/9: 축 밖 섹터가 겹치면(정책 셋) 다른 섹터 후보로 바꿈 · 같은 주인공은 합칠 후보
    c5 = [card(i, 90 - i, ['ai']) for i in range(5)] + [dict(card(40, 70, [], 'policy'), claim='관세 발표'), dict(card(41, 69, [], 'policy'), claim='셧다운 시한'),
                                                       dict(card(42, 68, [], 'policy'), claim='예산안 표결'), dict(card(43, 50, [], 'energy'), claim='유가 급등'),
                                                       dict(card(44, 45, [], 'bio'), claim='비만약 임상')]
    c5[0]['claim'] = '엔비디아 10-Q 제출'
    c5[1]['claim'] = '엔비디아 이사회 소송'
    s5 = slate(c5, '2026-12-08', need_off=3)
    assert len(s5['off_sectors']) >= 3 and any('섹터' in (f.get('why') or '') for f in s5['fixes']), (s5['off_sectors'], s5['fixes'])
    assert any(g['strong'] and set(g['ranks']) >= {1, 2} for g in s5['merge']), s5['merge']
    ok5, m5 = check({'hot': [{'title': '엔비디아 a', 'axis': ['ai']}, {'title': '엔비디아 b', 'axis': ['ai']}] + [{'axis': [], 'title': t} for t in ('관세', '유가', '비만약 임상')] + [{'axis': ['ai']}] * 2}, 3)
    assert not ok5 and any('NVDA' in m for m in m5), m5
    # 뇌 로직 6: 항목 recall[] — 순위·건수 그대로, 단서 겹치는 지난 카드만
    sr = slate(c5, '2026-12-08', need_off=3)
    before = [(x['card'], x['rank']) for x in sr['items']]
    recs = [{'kind': 'crowd', 'cues': ['NVDA'], 'cards': [{'card': 'old:1', 'date': '2026-11-01', 'claim': '옛 카드', 'opposite': False, 'A': 0.3, 'cues': ['NVDA']},
                                                          {'card': 'old:2', 'date': '2026-10-01', 'claim': '반대 카드', 'opposite': True, 'A': -0.2, 'cues': ['NVDA']}]}]
    attach_recall(None, '2026-12-08', sr['items'], recs)
    assert [(x['card'], x['rank']) for x in sr['items']] == before
    hit = [x for x in sr['items'] if 'NVDA' in (x.get('syms') or []) or x.get('lead') == 'NVDA']
    assert hit and all([r['card'] for r in x['recall']] == ['old:1', 'old:2'] for x in hit), [x.get('recall') for x in hit]
    assert all(x.get('recall') == [] for x in sr['items'] if x not in hit and x.get('card'))
    # 석스님 지정 꼭지: 총 건수·축 밖·조용한 선행 그대로, 그림자에는 없음, 빠지면 check 실패
    ac = dict(card(90, 88, ['ai']), event_id='cl:ask', syms=['NVDA'], claim='엔비디아 10-Q 속 우려 점검')
    json.dump({'ed': '2026-12-12', 'cards': [ac], 'asks': [{'id': 'nvda-10q', 'card': 'cl:ask'}]}, open(os.path.join(ASKS, '2026-12-12.json'), 'w'))
    for pool_ in (base + qs, base + [out_lp], cards[:4], [], base + [dict(ac, score=99)]):
        b0 = (slate(pool_, '2026-12-12', need_off=3, _inner=True), slate(pool_, '2026-12-12', need_off=3))
        assert len(b0[0]['items']) == len(b0[1]['items']) and b0[1]['off_n'] >= 3, b0[1]['fixes']
        assert [m for m in check(b0[0], 3)[1] if '지정 꼭지' not in m] == check(b0[1], 3)[1], (b0[1]['fixes'], check(b0[1], 3))   # 꼭지가 새 실패를 만들지 않음
        assert [x for x in b0[1]['items'] if x.get('ask')] and [x['rank'] for x in b0[1]['items']] == list(range(1, len(b0[1]['items']) + 1))
        assert 'cl:ask' not in b0[1]['shadow']['old'] + b0[1]['shadow']['new']
        if any(x.get('quiet') or x.get('quiet_loose') for x in b0[0]['items'][:3]):
            assert any(x.get('quiet') or x.get('quiet_loose') for x in b0[1]['items'][:3])
    no = slate(base, '2026-12-12', need_off=3)
    no['items'] = [x for x in no['items'] if not x.get('ask')]
    assert any('지정 꼭지 빠짐' in m for m in check(no, 3)[1])
    json.dump({'ed': '2026-12-12', 'cards': [], 'asks': [{'id': 'x', 'card': 'cl:none'}]}, open(os.path.join(ASKS, '2026-12-12.json'), 'w'))
    bad_ask = slate(base, '2026-12-12', need_off=3)   # 망가진 지정 파일이 선정을 멈추지 않고 check가 알림
    assert len(bad_ask['items']) == len(slate(base, '2026-12-12', need_off=3, _inner=True)['items']) and any('맞는 카드 없음' in m for m in check(bad_ask, 3)[1])
    # 지수 변경 반드시 싣기(12/12 15:58): 36시간 안 발표가 있으면 지수마다 한 자리 — 건수 상한·지정 꼭지·조용한 선행·축 밖 최소치 그대로
    os.remove(os.path.join(ASKS, '2026-12-12.json'))
    INDEX_FILE = os.path.join(ASKS, 'index_changes.json')
    json.dump({'v': 1, 'items': [
        {'id': 'ix:a', 'index': 'Nasdaq-100', 'indexes': ['Nasdaq-100'], 'tier': 'major', 'kind': '정기 변경', 'title': 'Nasdaq Announces Annual Reconstitution of the Nasdaq-100 Index',
         'link': 'https://x/a', 'src': 'GlobeNewswire', 'pub': '2026-12-12T01:00+09:00', 'tickers': []},
        {'id': 'ix:b', 'index': 'S&P SmallCap 600', 'indexes': ['S&P SmallCap 600'], 'tier': 'minor', 'kind': '편입', 'title': 'Perimeter Group Set to Join S&P SmallCap 600',
         'link': 'https://x/b', 'src': 'PR Newswire', 'pub': '2026-12-11T23:00+09:00', 'tickers': ['PRM']},
        {'id': 'ix:old', 'index': 'S&P 500', 'indexes': ['S&P 500'], 'tier': 'major', 'kind': '편입', 'title': 'Old Co Set to Join S&P 500',
         'link': 'https://x/c', 'src': 'PR Newswire', 'pub': '2026-12-09T07:00+09:00', 'tickers': ['OLD']}]}, open(INDEX_FILE, 'w'))
    for pool_, ed_, nm in ((base, '2026-12-12', 3), (base + qs, '2026-12-12', 3), (cards[:4], '2026-12-12', 3), ([imp(card(i, 95 - i, ['ai']), 20) for i in range(14)], '2026-12-12', 0)):
        ix0, ix1 = slate(pool_, ed_, need_off=nm, _inner=True), slate(pool_, ed_, need_off=nm)
        got = [x for x in ix1['items'] if x.get('index_change')]
        assert sorted(x['index_change']['index'] for x in got) == ['Nasdaq-100', 'S&P SmallCap 600'], [(x['card'], x['why']) for x in ix1['items']]
        assert [g['index'] for g in ix1['index_watch']] == ['Nasdaq-100', 'S&P SmallCap 600'] and not ix0['index_watch']
        assert N_MIN <= len(ix1['items']) <= N_MAX and [x['rank'] for x in ix1['items']] == list(range(1, len(ix1['items']) + 1))
        kinds_ = lambda d: {re.sub(r'\s*\d.*', '', m) for m in check(d, nm, ed_)[1]}   # 실패 종류(숫자 앞까지)
        assert kinds_(ix1) <= kinds_(ix0), (check(ix1, nm, ed_), check(ix0, nm, ed_), ix1['fixes'])   # 새 실패를 만들지 않음
        assert ix1['off_n'] >= nm and not any(x.get('card') in ix1['shadow']['old'] for x in got if x.get('card') is None)
        if any(x.get('quiet') or x.get('quiet_loose') for x in ix0['items'][:3]):
            assert any(x.get('quiet') or x.get('quiet_loose') for x in ix1['items'][:3])
        nd = next(x for x in got if x['index_change']['index'] == 'Nasdaq-100')
        assert nd['why'] == INDEX_WHY and nd['card'] is None and ix1['items'].index(nd) <= 7 and nd['index_change']['rep']['src'] == 'GlobeNewswire'
    full = slate([imp(card(i, 95 - i, ['ai']), 20) for i in range(14)], '2026-12-12', need_off=0)
    assert len(full['items']) == N_MAX and sum(1 for f in full['fixes'] if f.get('why') == INDEX_WHY and f.get('out')) == 2   # 12건 꽉 찬 날은 맨 아래와 바꿔 넣음
    # 12/15 판부터(대장 업종 구성)도 같게 — 12/14 22:00 다우 발표만 36시간 안
    ixd = json.load(open(INDEX_FILE))
    ixd['items'].append({'id': 'ix:dow', 'index': 'Dow Jones Industrial Average', 'tier': 'major', 'kind': '편입·편출', 'title': 'Acme to join the Dow, replacing Intel',
                         'link': 'https://x/d', 'src': 'PR Newswire', 'pub': '2026-12-14T22:00+09:00', 'tickers': ['ACME', 'INTC']})
    json.dump(ixd, open(INDEX_FILE, 'w'))
    lm = slate(base, '2026-12-15')
    assert [x['index_change']['index'] for x in lm['items'] if x.get('index_change')] == ['Dow Jones Industrial Average'] and check(lm, None, '2026-12-15')[0], lm['fixes']
    # 이미 그 지수를 다룬 소화 카드가 있으면 그 카드에 표시만(자리 더 쓰지 않음), 판 밖 카드면 card 자리로
    nc = dict(imp(card(95, 50, []), 20), claim='나스닥100 정기 변경 — 앤트로픽 편입, 코어위브 빠져')
    s_in = slate(base + [dict(nc, score=99)], '2026-12-12', need_off=3)
    hit = [x for x in s_in['items'] if (x.get('index_change') or {}).get('index') == 'Nasdaq-100']
    assert len(hit) == 1 and hit[0]['card'] == 'cl:95', [(x['card'], x['why']) for x in s_in['items']]
    s_out = slate(base + [dict(nc, score=1)], '2026-12-12', need_off=3)
    assert [x['card'] for x in s_out['items'] if (x.get('index_change') or {}).get('index') == 'Nasdaq-100'] == ['cl:95']
    pk = slate(base + [dict(card(96, 55, ['ai']), syms=['PRM'], claim='페리미터 실적')], '2026-12-12', need_off=3)
    assert any(x['card'] == 'cl:96' and (x.get('index_change') or {}).get('index') == 'S&P SmallCap 600' for x in pk['items'])   # 티커로 맞춤
    assert not slate(base, '2026-12-17', need_off=3)['index_watch']   # 36시간 지나면 없음
    # 12/20 B 점검 2차: 12자리가 찬 판에서 지수 자리가 필수 구성(보안)의 마지막 한 건을 밀어내지 않음
    _ED[0] = '2026-12-16'
    fl = [_slot(dict(card(200 + i, 80 - i, ['ai'] if i == 0 else []), syms=[f'ZQ{i}']), '대장 업종') for i in range(11)]
    fl.append(_slot(dict(card(299, 41, ['cyber']), syms=['ZQC']), '관심 업종 cyber'))
    put_index(fl, [{'index': 'S&P 500', 'tier': 'major', 'kinds': ['add'], 'tickers': ['ZZZZ'], 'n': 1, 'rep': {'title': '편입'}, 'aliases': []}], [], [], 0)
    assert len(fl) == 12 and any('cyber' in x['axis'] for x in fl) and any(x.get('index_change') for x in fl), [(x['card'], x['why']) for x in fl]
    # 12/20 아스트라 점검 F1: 같은 종목이 두 지수에 걸려도 지수마다 자리가 하나씩(두 번째가 첫 표시를 덮어쓰지 않음)
    fl2 = [_slot(dict(card(400 + i, 70 - i, []), syms=['ZDUP' if i == 0 else f'ZW{i}']), '대장 업종') for i in range(5)]
    two = [{'index': nm, 'tier': 'major', 'kinds': ['add'], 'tickers': ['ZDUP'], 'n': 1, 'rep': {'title': '편입'}, 'aliases': []}
           for nm in ('S&P 500', 'Nasdaq-100')]
    put_index(fl2, two, [], [], 0)
    got = sorted((x.get('index_change') or {}).get('index') for x in fl2 if x.get('index_change'))
    assert got == ['Nasdaq-100', 'S&P 500'], got
    os.remove(INDEX_FILE)
    # 12/20 아스트라 점검 3차 — F5 겸용 카드도 두 축 모두 필수로 남음
    D = '2026-12-16'
    I = lambda c, v, **k: dict(c, imp=dict(I=v, L=0, P=0), **k)   # noqa: E731
    dual = slate([card(500, 90, ['ai', 'cyber'])] + [card(501 + i, 80 - i, ['ai']) for i in range(8)], D)
    assert dual['required'] == ['ai', 'cyber'] and check(dual, None, D)[0], dual['required']
    gone = dict(dual, items=[x for x in dual['items'] if 'cyber' not in x['axis']])
    assert any('필수 구성 빠짐 — cyber' in m for m in check(gone, None, D)[1])
    # F6·F7 — 그림자·얼림이 지면과 같은 중앙값·같은 사본을 씀, 끝나면 문맥을 되돌림
    json.dump({'ed': D, 'cards': [I(card(600, 99, ['ai']), 100)], 'asks': [{'id': 'a1', 'card': 'cl:600', 'hot': True, 'axis': ['ai']}]}, open(os.path.join(ASKS, f'{D}.json'), 'w'))
    cs = [I(card(600, 99, ['ai']), 100), I(card(601, 70, ['semi']), 10), I(card(602, 69, ['cyber']), 20)] + [card(610 + i, 68 - i, [], 'energy') for i in range(8)] \
        + [I(card(603, 90, [], 'bio'), 65, dup_='a'), I(card(603, 50, [], 'bio'), 100, dup_='b')]
    seen_fill, seen_rep, rank0, ctx0 = [], [], globals()['_rank'], (_MODE[0], _ED[0], _FILL[0])

    def spy(c):
        seen_fill.append(_FILL[0])
        if c.get('event_id') == 'cl:603' and _MODE[0] == 'old':
            seen_rep.append(c.get('dup_'))
        return rank0(c)
    globals()['_rank'] = spy
    try:
        sh = slate(cs, D)
    finally:
        globals()['_rank'] = rank0
    assert len(set(seen_fill)) == 1 and len(set(seen_rep)) == 1 and (_MODE[0], _ED[0], _FILL[0]) == ctx0, (set(seen_fill), set(seen_rep))
    fz = json.load(open(freeze(D, cs, [], sh, vault=tempfile.mkdtemp())))
    got = {x['card']: x['rank_score'] for x in sh['items'] if x.get('card')}
    assert all(got[x['event_id']] == x['rank_score'] for x in fz['cands'] if x['event_id'] in got and x['event_id'] not in ('cl:600', 'cl:603'))
    for md in ('old', 'blend', 'new'):   # 다른 모드로 뽑은 판도 그 모드 점수로 얼림, 사이에 같은 날 다른 판을 뽑아도
        o_ = slate(cs, D, mode=md)
        slate(cs[:5], D)
        fz = {x['event_id']: x['rank_score'] for x in json.load(open(freeze(D, cs, [], o_, vault=tempfile.mkdtemp())))['cands']}
        assert all(fz[x['card']] == x['rank_score'] for x in o_['items'] if x.get('card') in fz and x['card'] not in ('cl:600', 'cl:603')), md
    os.remove(os.path.join(ASKS, f'{D}.json'))
    # F9 — 파일 없음·깨짐·정상 빈 목록·정상
    for body, st, good in ((None, 'missing', False), ('{"cards": [', 'broken', False), ('{"x": 1}', 'broken', False), ('{"cards": []}', 'empty', True), (json.dumps({'cards': [card(1, 50, ['ai'])]}), 'ok', True)):
        fp = os.path.join(ASKS, 'am.json')
        if body is not None:
            open(fp, 'w').write(body)
        got_c, x = read_input(fp)
        doc = slate(got_c, D)
        doc['input_status'] = {'files': [x]}
        assert x['state'] == st and check(doc, None, D)[0] is good, (st, check(doc, None, D))
        if body is not None:
            os.remove(fp)
    # F10 — 72시간 창문 보충: 같은 사건 사본은 한 자리, 번호 없는 카드는 안 받음
    rc = [card(700, 60, [], 'bio'), dict(card(700, 59, [], 'bio'), claim='저녁 사본'), {k: v for k, v in card(701, 58, [], 'china').items() if k != 'event_id'}]
    w = slate([card(i, 90 - i, ['semi']) for i in range(8)], '2026-12-08', need_off=3, recent=rc)
    assert [x['card'] for x in w['items'] if x['why'] == '창문 실 72시간'] == ['cl:700'] and w['off_n'] == 3, [(x['card'], x['why']) for x in w['items']]
    INDEX_FILE = keep_ix
    ASKS = keep_asks
    print('select selftest 통과 — 축 밖 2→3 보정:', s['fixes'], '· 섹터:', s5['off_sectors'])


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('slate'); p.add_argument('--date', required=True); p.add_argument('--root'); p.add_argument('--cards', nargs='*'); p.add_argument('--out'); p.add_argument('--min-off', type=int)
    c = sub.add_parser('check'); c.add_argument('file'); c.add_argument('--min-off', type=int); c.add_argument('--date', help='판 날짜(지정 꼭지 검사 — 없으면 경로에서)')
    f = sub.add_parser('fringe'); f.add_argument('--date', required=True); f.add_argument('--root'); f.add_argument('--merged'); f.add_argument('--out')
    s = sub.add_parser('street'); s.add_argument('--date', required=True); s.add_argument('--root'); s.add_argument('--cards', nargs='*'); s.add_argument('--stance'); s.add_argument('--out')
    m = sub.add_parser('assemble'); m.add_argument('--draft', required=True); m.add_argument('--out', required=True)
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'assemble':
        print(json.dumps(assemble(a.draft, a.out), ensure_ascii=False))
        return
    if a.cmd == 'check':
        doc = _load(a.file, {})   # 판 날짜: --date > 문서 안 ed·edition > 경로(draft/<판>/·hold/<판>/·editions/<판>.json)의 마지막 날짜
        m = re.findall(r'/(20\d\d-\d\d-\d\d)(?=/|\.json$)', os.path.abspath(a.file))
        in_doc = (doc.get('ed') or doc.get('edition')) if isinstance(doc, dict) else None
        ok, msgs = check(doc, a.min_off, a.date or in_doc or (m[-1] if m else None))
        print('통과' if ok else '실패: ' + ' / '.join(msgs))
        sys.exit(0 if ok else 1)
    root = triage.ledger_root(getattr(a, 'root', None))
    out = None
    if a.cmd == 'slate':
        cards = []
        _reh = os.path.join(root, 'digest', 'rehearsal', a.date, 'am.json')  # 시험 모드 소화물(RUN-front 0절)
        # 12/8 Front 편지(20261208-0553): ON 파일이 남아 있기만 해도 시험 카드를 읽던 것 → today.py 판정(until 지나면 실전)을 그대로 쓴다
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import today as _T
            import datetime as _dt
            _on = bool(_T.rehearsal(_dt.datetime.now(_T.KST)))
        except Exception:  # noqa: BLE001
            _on = False
        _rh = _on and os.path.exists(_reh)
        fresh = False
        if not _rh:
            fresh = wait_imp(root, a.date)   # 카드·장부를 읽기 전에 — 기다리며 당긴 새 am.json을 읽는다. 결과는 imp_status에 남김(Astra 검토 ⑤)
        ins = []
        for pth in a.cards or [_reh if _rh else os.path.join(root, 'digest', 'day', a.date, 'am.json')]:
            cs, ist = read_input(pth)
            cards += cs
            ins.append(ist)
        led = _load(os.path.join(root, 'digest', 'threads', 'ledger.json'), {})
        try:   # 다11 — 저녁 카드 읽기부터 격리(공식이 되기 전에는 깨져도 선정 그대로)
            extra = [] if _rh or a.cards else pm_blog(root, a.date, cards)
        except Exception as e:  # noqa: BLE001
            if PM_BLOG_FROM and a.date >= PM_BLOG_FROM:
                raise
            print(f'저녁 블로그 카드 읽기 실패(선정은 그대로): {type(e).__name__}', file=sys.stderr)
            extra = []
        pmb = None
        if PM_BLOG_FROM and a.date >= PM_BLOG_FROM:
            cards, extra = cards + extra, None
        recent = [c for c in recent_cards(root, a.date) if c not in cards]
        if not _rh:
            attach_imp(root, a.date, cards, recent)
        out = slate(cards, a.date, a.min_off, recent, led)
        if extra is not None and out.get('shadow') is not None and not _rh:
            try:   # 다11 비교 — 깨져도 선정은 그대로
                xi = {c['event_id'] for c in extra}
                seen_ = {}
                for c in recent:   # 중요도가 붙은 같은 카드로
                    if c.get('event_id') in xi and c.get('type') == 'blog':
                        seen_.setdefault(c['event_id'], c)
                pmb = pm_blog_shadow([seen_.get(c['event_id'], c) for c in extra], cards, a.date, a.min_off, recent, led, out)
            except Exception as e:  # noqa: BLE001
                print(f'저녁 블로그 비교 실패: {type(e).__name__}', file=sys.stderr)
        out['input_status'] = {'files': ins, 'cards': sum(1 for s in out['items'] if s.get('card')), 'memos': sum(1 for s in out['items'] if not s.get('card'))}
        bad_in = [f"{x['path']} {'없음' if x['state'] == 'missing' else '깨짐'}" for x in ins if x['state'] in ('missing', 'broken')]
        if bad_in:
            print('입력 파일 ' + ', '.join(bad_in) + ' — 창문 메모만으로 찬 판일 수 있음(check가 실패로 냄)', file=sys.stderr)
        if not _rh:
            st = imp_status(root, a.date, cards, out, fresh)
            out['imp_status'] = st
            if out.get('shadow') is not None:
                out['shadow']['imp_status'] = st
            if not st['ok'] and st['applied']:
                print(f"새 순서 정상 적용 아님 — {st['why']}(실측 {st['measured']}/{st['cands']}, 1~3위 실측 {st['top3_measured']}/{st['top3']}) — 이 판은 지표에서 '적용 실패'로 셈", file=sys.stderr)
        if not _rh and (imp_weights.applies('brief', a.date) or os.environ.get('BRAIN_FORCE')):   # 적용일(12/15) 전엔 붙이지 않음(지면 재료 그대로)
            attach_recall(root, a.date, out['items'])
        if not _rh and root:
            try:   # 그림자 셋을 imp.json에(지면 미사용, 다른 칸 보존·바꿔 끼워 쓰기)
                importance.merge_day(a.date, root, None, shadow=out.get('shadow'))
            except Exception as e:  # noqa: BLE001
                print(f'그림자 저장 실패: {e}', file=sys.stderr)
        if pmb is not None and root:
            try:   # 다11 비교 기록은 slate.json·imp.json(공식 결과·상태) 밖 따로 — 편집 진행·지표가 읽는 객체에 안 섞이게
                importance.save_json(os.path.join(root, 'digest', 'day', a.date, 'pm_blog_shadow.json'), {'ed': a.date, **pmb})
            except Exception as e:  # noqa: BLE001
                print(f'저녁 블로그 비교 기록 못 씀: {type(e).__name__}', file=sys.stderr)
        try:   # 기자가 받는 자료에 되풀이된 실수와 고친 예를 저절로 붙인다(12/27 석스님 "같은 실수 하지 않게 글 쓸때 그거 보게해")
            sys.path.insert(0, os.path.join(HUB, 'core', 'polish'))
            import plain
            out['_writing'] = plain.guide()
        except Exception as e:  # noqa: BLE001
            print(f'글 기준 못 붙임: {type(e).__name__}', file=sys.stderr)
        print(f'핫이슈 {len(out["items"])} · 축 밖 {out["off_n"]}/{out["min_off"]} · 보정 {len(out["fixes"])}', file=sys.stderr)
        try:   # 결정 21번 — 후보 전부·입력 버전·산정 시각을 판마다 얼림(12/15 판부터, 재생 비교는 1/10 전까지)
            fz = freeze(a.date, cards, recent, out, root, rehearsal=_rh,
                        inputs=a.cards or [_reh if _rh else os.path.join(root, 'digest', 'day', a.date, 'am.json')])
            if fz:
                print(f'후보 얼림 {os.path.relpath(fz, HUB)}', file=sys.stderr)
        except Exception as e:  # noqa: BLE001 — 얼림이 깨져도 선정은 그대로
            print(f'후보 얼림 실패: {type(e).__name__}: {e}', file=sys.stderr)
    elif a.cmd == 'fringe':
        m = _load(a.merged or os.path.join(root, 'digest', 'day', a.date, 'triage', 'merged.json'), {})
        out = {'ed': a.date, 'fringe': fringe(m)}
        print(f'변방 {len(out["fringe"])}건', file=sys.stderr)
    elif a.cmd == 'street':
        cards = []
        for pth in a.cards or []:
            cards += _cards(_load(pth))
        if not a.cards:
            cards = recent_cards(root, a.date, kinds=('pm',))
        out = street(cards, a.stance, a.date)
        print(f'리포트 후보 {len(out["candidates"])} · 반대 {out["contra_n"]}', file=sys.stderr)
    s = json.dumps(out, ensure_ascii=False, indent=1)
    if getattr(a, 'out', None):
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, 'w', encoding='utf-8').write(s + '\n')
    else:
        print(s)


if __name__ == '__main__':
    main()
