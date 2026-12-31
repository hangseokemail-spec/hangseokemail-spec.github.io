#!/usr/bin/env python3
"""석스 브리프 숫자 끼우기 (S2 1-5 · RUNBOOK 판정 7, 2026-12-07 B 공정).

AI는 숫자를 치지 않는다. 글에는 토큰만 쓴다:
    ⟦series|measure|fmt⟧     예 ⟦spx|d1|pct1⟧ · ⟦px:MU|last|usd⟧ · ⟦us10y|d1|bp⟧ · ⟦json:us_vol#move|last|num1⟧
    ⟦card:<event_id>#N⟧ · ⟦card:<event_id>|nN|fmt⟧ · ⟦card:<event_id>|target_chg_pct|pct1⟧
                             소화 카드 nums의 N번째(1부터, 원문 숫자 그대로) 또는 report{} 칸
    ⟦radar:<티커>|<칸>|fmt⟧ · ⟦radar:<티커>@<콜 날짜>|<칸>|fmt⟧
                             실적 레이더 넘김 묶음(radar/handoff.json) 숫자 — 칸 revenue(백만 달러)·rev_yoy·rev_yoy_prev·gm·op_margin·eps·d1·d5·d1_excess
                             묶음(최근 30일)에 없는 회사는 회사마다 가장 새 콜(radar/latest.json)에서 찾고, 출처에 발표일과 90일 넘은 '지난 분기'를 붙임
                             (12/20 석스님 "이미 있는거에서 가져와야지" — 실적 숫자는 레이더 값을 부름, 손으로 다시 적지 않음)
    ⟦fact:<id>|fmt⟧          회사 원문 숫자 공동 풀(core/data/facts/<KEY>.json) — 보도자료·공시·설명회·운용사 전망(12/22). 발표일이 기준일 뒤면 거절
    (⟦model:…⟧ 계열은 2026-12-08 석스님 '모델 셋 폐지'로 없앰 — 만나면 '모델 셋 폐지(12/8)'로 거절)
08:20 잠금 때 fill()이 토큰을 {{n1}}·{{n2}}…로 바꾸고 doc['nums']['n1'] = {v, unit, asof, src, d(표시 문자열), fmt, tok, stale}를 채운다.
화면은 {{nN}} 자리에 nums.nN.d(없으면 v+unit)를 넣는다. 못 찾은 토큰은 '[숫자 빠짐]'으로 바꾸고 errors에 남긴다(지어내지 않음).

읽는 곳(풀만, 그 자리에서 받지 않음):
    px:   core/data/prices.get_daily(allow_fetch=False)   — 공동 시세 풀
    fred: core/data/ledger.get_series(asof=...)            — 서버 장부
    ecos: 허브 core/series/ecos_<이름>.json rows
    json: 허브 core/series/<이름>.json (rows 또는 board[키]+hist[키], 점 경로 board.wti.value 도 됨)
    그 밖의 '원천:이름'이 core/series/registry.json에 있으면 서버 장부(ledger) — 단 series_map private_src(예 dram)는 거절(값은 서버에만).
계열 별칭·단위·출처 표기는 core/brief/series_map.json(CONTRACT 1절).

    python3 core/brief/tools/numfill.py fill  doc.json --asof 2026-12-04 [--cards am.json …] [--out filled.json]
    python3 core/brief/tools/numfill.py scan  doc.json            # 토큰 아닌 손 숫자 찾기(checks.py와 같은 함수)
    python3 core/brief/tools/numfill.py list  doc.json --asof D   # 글에 든 토큰과 채운 값(풀 있는 자리)
    python3 core/brief/tools/numfill.py lint  hot-1.json …        # 기자 자기 점검: 토큰 모양·계열·풀 존재 + 손 숫자(풀 없는 클라우드에서도 됨)
    python3 core/brief/tools/numfill.py fixture --asof 2026-12-04 --dir /tmp/pool   # 서버 밖 시험용 풀(야후·FRED에서 받아 둠)
    python3 core/brief/tools/numfill.py selftest
"""
import argparse
import bisect
import datetime as dt
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))

MAP_PATH = os.path.join(HUB, 'core', 'brief', 'series_map.json')
REGISTRY = os.path.join(HUB, 'core', 'series', 'registry.json')
INLINE = ()  # 칸 값 전체를 숫자로 바꿔 넣는 경로(옛 brief.exposure — 12/8 모델 셋 폐지로 비움)
MODEL_GONE = '모델 셋 폐지(12/8) — model: 토큰은 쓰지 않음'
SERIES_DIR = os.path.join(HUB, 'core', 'series')
MISSING = '[숫자 빠짐]'
TOK_RE = re.compile(r'⟦([^⟦⟧]{1,160})⟧')
PH_RE = re.compile(r'\{\{n(\d+)\}\}')
SER_RE = re.compile(r'\{\{\s*series:([^{}]{1,160}?)\s*\}\}')  # 12/9 수치 자동화 — 앱 공통 자리표 {{series:계열|measure|fmt}} = ⟦계열|measure|fmt⟧


def series_to_tok(s):
    """{{series:X}} → ⟦X⟧ (measure·fmt를 빼면 last·num2 — core/tools/numcheck.py norm_tok과 같음)."""
    if not isinstance(s, str) or '{{' not in s:
        return s
    def one(m):
        parts = [x.strip() for x in m.group(1).split('|')]
        if not parts[0].startswith('card:'):
            parts += ['last', 'num2'][len(parts) - 1:] if len(parts) < 3 else []
        return '⟦' + '|'.join(parts) + '⟧'
    return SER_RE.sub(one, s)
MEASURES = ('last', 'prev', 'd1', 'd5', 'd20', 'ytd', 'pctile1y', 'date')   # prev = 바로 전 거래일 값(12/10 석스님 '회의 전 수준(이게 얼마??)' — 기준 값을 숫자로)
CHG = {'d1': 1, 'd5': 5, 'd20': 20}
FMTS = ('pct1', 'pct2', 'bp', 'num0', 'num1', 'num2', 'usd', 'krw', 'date')
STALE_DAYS = {'d': 1, 'w': 10, 'm': 45}  # CONTRACT 6절: 기준일이 asof보다 하루 넘게 밀리면 stale

_MAP = None


def smap():
    global _MAP
    if _MAP is None:
        _MAP = json.load(open(MAP_PATH, encoding='utf-8'))
    return _MAP


# ── 계열 정의 ──
def spec_of(name):
    """별칭 또는 원천:이름 → {series, label, unit, chg, freq, src, kr}. 모르는 원천이면 None."""
    m = smap()
    if name in m['series']:
        d = dict(m['series'][name])
        d['alias'] = name
        return d
    src, _, rest = name.partition(':')
    if not rest:
        return None
    if src not in ('px', 'fred', 'ecos', 'json'):
        reg = registry().get(name)
        if not reg:
            return None
        return {'series': name, 'label': rest, 'unit': reg.get('unit') or '', 'chg': 'pct', 'freq': 'd', 'src': reg.get('src'),
                'private': src in (m.get('private_src') or [])}
    for k, v in m['series'].items():  # 원천 이름으로 써도 별칭의 단위·표기를 씀
        if v['series'] == name:
            d = dict(v)
            d['alias'] = k
            return d
    if src == 'px':
        d = {k: v for k, v in m['default_px'].items() if not k.startswith('_')}
        d['series'] = name
        d['label'] = rest
        if rest.endswith(('.KS', '.KQ')):
            d['unit'], d['kr'] = '원', True
        return d
    return {'series': name, 'label': rest, 'unit': json_unit(rest) if src == 'json' else '', 'chg': 'diff', 'freq': 'd', 'src': {'fred': 'FRED', 'ecos': '한국은행', 'json': '허브 자료'}[src]}


def json_unit(rest):
    """허브 자료의 계기판 줄에 적힌 단위가 %면 '%', 아니면 ''. 12/25 판에서 실질금리가 '2.86로'로 나갔다."""
    f, _, key = rest.partition('#')
    try:
        d = json.load(open(os.path.join(HUB, 'core', 'series', f'{f}.json'), encoding='utf-8'))
        return '%' if (((d.get('board') or {}).get(key) or {}).get('unit')) == '%' else ''
    except (OSError, ValueError, AttributeError):
        return ''


_REG = None


def registry():
    global _REG
    if _REG is None:
        try:
            _REG = {x['id']: x for x in json.load(open(REGISTRY, encoding='utf-8')).get('series') or []}
        except (OSError, ValueError):
            _REG = {}
    return _REG


# ── 풀 읽기: [(date, value)] 오름차순 ──
_CACHE = {}


def _rows_json(rest):
    fname, _, key = rest.partition('#')
    path = os.path.join(HUB, fname) if '/' in fname else os.path.join(SERIES_DIR, fname + ('' if fname.endswith('.json') else '.json'))
    d = json.load(open(path, encoding='utf-8'))
    if key and '.' in key:  # 점 경로: board.<k>.value → hist[k] 전체, 그 밖의 칸은 값 하나(날짜는 같은 덩이의 date)
        parts = key.split('.')
        if len(parts) == 3 and parts[0] == 'board' and parts[2] == 'value' and parts[1] in (d.get('hist') or {}):
            key = parts[1]
        else:
            node, parent = d, {}
            for k in parts:
                parent, node = node, (node.get(k) if isinstance(node, dict) else None)
            if isinstance(node, (int, float)) and isinstance(parent, dict) and parent.get('date'):
                return [(str(parent['date'])[:10], float(node))], {'scalar': True}
            return [], {}
    if key:
        hist = (d.get('hist') or {}).get(key)
        rows = [(str(r[0])[:10], float(r[1])) for r in hist or [] if r and r[1] is not None]
        b = (d.get('board') or {}).get(key) or {}
        if b.get('date') and isinstance(b.get('value'), (int, float)):
            if not rows or rows[-1][0] < b['date']:
                rows.append((b['date'][:10], float(b['value'])))
        return rows, b
    rows = d.get('rows') or d.get('data') or []
    out = []
    for r in rows:
        if isinstance(r, (list, tuple)) and len(r) >= 2 and r[1] is not None:
            out.append((str(r[0])[:10], float(r[1])))
        elif isinstance(r, dict) and r.get('date') and r.get('value') is not None:
            out.append((str(r['date'])[:10], float(r['value'])))
    return out, {}


def load_rows(series, asof):
    """asof(YYYY-MM-DD)까지의 값. 없으면 []. 풀 밖에서 받지 않는다."""
    ck = (series, asof)
    if ck in _CACHE:
        return _CACHE[ck]
    src, _, rest = series.partition(':')
    rows, extra, known = [], {}, None
    try:
        if src == 'px':
            import prices
            r = prices.get_daily([rest], allow_fetch=False)  # since를 주면 풀 시작이 늦은 종목을 '없음'으로 봄 — 통째로 읽고 아래서 자름
            b = r.get(rest) or []
            rows = [(x['date'], float(x['close'])) for x in b if x.get('close') is not None]
        elif src == 'fred':
            import ledger
            # 12/25: asof가 '9999-12-31'처럼 앞날이면 창 시작도 앞날이 되어 늘 0건이었다(연결 고리 '자료 없음') — 창 시작은 오늘보다 뒤로 가지 않게
            end = min(dt.date.fromisoformat(asof), dt.date.today() + dt.timedelta(days=1))
            got = ledger.get_series([series], since=(end - dt.timedelta(days=420)).isoformat())[series]
            rows = []
            for x in got:
                try:
                    rows.append((x['date'], float(x['value'])))
                except (TypeError, ValueError):
                    pass
                known = x.get('known_at')
        elif src == 'ecos':
            rows, extra = _rows_json('ecos_' + rest)
        elif src == 'json':
            rows, extra = _rows_json(rest)
        elif series in registry():
            import ledger
            for x in ledger.get_series([series])[series]:
                try:
                    rows.append((x['date'], float(x['value'])))
                except (TypeError, ValueError):
                    pass
    except (OSError, ValueError, KeyError):
        rows = []
    allrows = rows
    rows = sorted({d: v for d, v in rows if d <= asof}.items())
    if not rows and allrows and extra.get('scalar'):
        extra = dict(extra, after=True)  # 기준일 뒤 값만 있음
    _CACHE[ck] = (rows, extra, known)
    return _CACHE[ck]


# ── 값 계산 ──
def compute(spec, measure, asof):
    """→ (value, data_date, err). value는 표시 전 숫자(chg diff면 원 단위 차, pct면 %)."""
    rows, extra, _ = load_rows(spec['series'], asof)
    if measure not in MEASURES:
        if measure in extra and isinstance(extra[measure], (int, float)):  # 보드 칸 그대로(예 chg_1w_pct)
            return float(extra[measure]), extra.get('date'), None
        return None, None, f'모르는 measure {measure}'
    if spec.get('private'):
        return None, None, f'공개 금지 계열(값은 서버에만) {spec["series"]}'
    if not rows:
        return None, None, ('기준일 뒤 값만 있음(이력 없는 칸) ' if extra.get('after') else '풀에 없음 ') + spec['series']
    if extra.get('scalar') and measure not in ('last', 'date'):
        return None, None, f'이력 없는 칸이라 {measure} 못 셈 — last만'
    d, last = rows[-1]
    if measure == 'last':
        return last * spec.get('scale', 1), d, None
    if measure == 'date':
        return None, d, None
    if measure == 'prev':
        if len(rows) < 2:
            return None, d, 'prev에 값 모자람'
        return rows[-2][1] * spec.get('scale', 1), rows[-2][0], None
    if measure in CHG:
        n = CHG[measure]
        if len(rows) <= n:
            return None, d, f'{measure}에 값 모자람'
        base = rows[-1 - n][1]
    elif measure == 'ytd':
        prev = [v for dd, v in rows if dd[:4] < d[:4]]
        if not prev:
            return None, d, 'ytd 기준 없음(작년 값)'
        base = prev[-1]
    else:  # pctile1y
        win = [v for _, v in rows[-252:]]
        if len(win) < 120:
            return None, d, '1년 값 모자람'
        s = sorted(win)
        return 100.0 * bisect.bisect_right(s, last) / len(s), d, None
    if spec.get('chg', 'pct') == 'diff':
        return (last - base) * spec.get('scale', 1), d, None
    if not base:
        return None, d, '기준값 0'
    return (last / base - 1) * 100, d, None


def _num(x, nd):
    return f'{x:,.{nd}f}'


def _glue(unit):
    """한 글자 단위·%p·bp는 붙이고, '억 달러'처럼 긴 단위는 한 칸 띄운다."""
    return unit if len(unit) <= 2 or unit in ('%p', 'bp') else ' ' + unit


def fmt_value(v, d, measure, fmt, spec):
    """→ (text, v_shown, unit_shown)"""
    if measure == 'date' or fmt == 'date':
        dd = _date(d)
        return (f'{dd.month}/{dd.day}' if len(str(d)) == 10 else f'{dd.month}월'), d, ''
    chg = measure in CHG or measure == 'ytd'
    diff = chg and spec.get('chg') == 'diff'
    nd0 = {'pct1': 1, 'pct2': 2, 'num0': 0, 'num1': 1, 'num2': 2, 'usd': 2, 'krw': 1, 'bp': 0}.get(fmt, 2)
    if fmt == 'bp':
        v0 = v * 100 if spec.get('unit') == '%' else v
        v = 0.0 if round(v0) == 0 else v
    elif round(v, nd0) == 0:
        v = 0.0  # -0.0% 막기
    sign = '+' if (chg and v > 0) else ''
    if fmt == 'bp':
        x = v * 100 if (diff and spec.get('unit') == '%') or not chg and spec.get('unit') == '%' else v
        x = round(x)
        return f'{"+" if chg and x > 0 else ""}{x:,}bp', x, 'bp'
    if fmt in ('pct1', 'pct2'):
        nd = 1 if fmt == 'pct1' else 2
        x = round(v, nd)
        if measure == 'pctile1y':
            return f'{x:.{nd}f}%', x, '백분위'
        unit = '%p' if diff and spec.get('unit') == '%' else ('%' if not diff else spec.get('unit') or '')
        if not chg:
            unit = '%' if spec.get('unit') in ('%', '') else spec.get('unit')
        return f'{sign}{x:.{nd}f}{_glue(unit)}', x, unit
    nd = {'num0': 0, 'num1': 1, 'num2': 2, 'usd': 2, 'krw': 1}.get(fmt, 2)
    x = round(v, nd)
    body = _num(abs(x) if sign or x < 0 else x, nd)
    neg = '-' if x < 0 else ''
    if fmt == 'usd':
        return f'{sign}{neg}${body}', x, '$'
    if fmt == 'krw':
        return f'{sign}{neg}{body}원', x, '원'
    unit = '%' if (chg and not diff) else '%p' if diff and spec.get('unit') == '%' else ('' if spec.get('unit') in ('pt', '$') else spec.get('unit') or '')
    return f'{sign}{neg}{body}{_glue(unit)}', x, unit or spec.get('unit') or ''


def _date(d):
    """'YYYY-MM-DD'·'YYYY-MM'(월 자료)·'YYYY' → date(월·연 자료는 첫날)."""
    d = str(d)
    return dt.date.fromisoformat(d if len(d) == 10 else (d + '-01' if len(d) == 7 else d[:4] + '-01-01'))


def stale(spec, d, asof):
    if not d:
        return True
    lag = (dt.date.fromisoformat(asof) - _date(d)).days
    return lag > STALE_DAYS.get(spec.get('freq', 'd'), 4)


# ── 카드 숫자 ──
def card_index(cards):
    idx = {}
    for c in cards or []:
        if not isinstance(c, dict):  # hot[].cards는 event_id 문자열 목록(계약 3절) — 색인할 카드 본문이 아님
            continue
        for k in (c.get('id'), c.get('event_id')):
            if k:
                idx[k] = c
                idx[k if str(k).startswith('card:') else 'card:' + str(k)] = c
    return idx


def resolve_card(body, idx):
    """card:<id>#N | card:<id>|nN|fmt | card:<id>|<report 칸>|fmt — N은 1부터."""
    parts = [x.strip() for x in body[len('card:'):].split('|')]
    head, sel, fmt = parts[0], (parts[1] if len(parts) > 1 else ''), (parts[2] if len(parts) > 2 else '')
    if '#' in head and not sel:
        head, _, sel = head.rpartition('#')
    if not head or not sel:
        return None, '카드 토큰 모양 ⟦card:<id>#N⟧ 또는 ⟦card:<id>|nN|fmt⟧'
    c = idx.get(head) or idx.get('card:' + head)
    if not c:
        return None, f'카드 없음 {head}'
    src = None
    if isinstance(c.get('src'), list) and c['src']:
        src = c['src'][0].get('name') or c['src'][0].get('src_key')
    src = src or (c.get('report') or {}).get('broker') or c.get('src_key') or '소화 카드'
    m = re.fullmatch(r'n?(\d+)', sel)
    if m:
        i = int(m.group(1)) - 1
        nums = c.get('nums') or []
        if i < 0 or i >= len(nums):
            return None, f'카드 숫자 {sel} 없음'
        x = nums[i] if isinstance(nums[i], dict) else {'v': nums[i]}
        v, u, d, what = x.get('v', x.get('value')), x.get('u', x.get('unit')) or '', x.get('date', x.get('asof')), x.get('what', x.get('label'))
        src = x.get('src') or src   # 숫자마다 제 출처(12/29 카드의 첫 출처가 모든 숫자에 붙던 것)
    else:
        rep = c.get('report') or {}
        v = rep.get(sel, c.get(sel))
        u, d, what = ('%' if sel.endswith('pct') else ''), rep.get('date') or c.get('date'), sel
    if v in (None, ''):
        return None, f'카드 값 {sel} 비었음'
    try:
        fv = float(str(v).replace(',', ''))
    except ValueError:
        fv = None
    if fv is not None and fmt in FMTS and fmt != 'date':
        if fmt in ('pct1', 'pct2'):
            nd = 1 if fmt == 'pct1' else 2
            text = f'{"+" if fv > 0 else ""}{fv:.{nd}f}%'
            v, u = round(fv, nd), '%'
        else:
            nd = {'num0': 0, 'num1': 1, 'num2': 2, 'usd': 2, 'krw': 1, 'bp': 0}[fmt]
            text = f'{fv:,.{nd}f}{u}'
            v = round(fv, nd)
    else:
        text = f'{v}{u}'
    return {'v': v, 'unit': u, 'asof': d, 'src': src, 'label': what, 'd': text, 'fmt': fmt or None}, None


# ── 실적 레이더 숫자(radar/handoff.json) ──
RADAR_PATH = os.path.join(HUB, 'radar', 'handoff.json')
RADAR_WIDE = os.path.join(HUB, 'radar', 'latest.json')   # 회사마다 가장 새 콜. 30일 묶음에 없을 때만 봄
RADAR_OLD = 90   # 발표 뒤 이 날수가 넘으면 '지난 분기'(core/share/radar_ref.py OLD와 같음)
RADAR_NUM = {'revenue': ('numbers', '백만 달러'), 'rev_yoy': ('numbers', '%'), 'rev_yoy_prev': ('numbers', '%'), 'gm': ('numbers', '%'),
             'op_margin': ('numbers', '%'), 'eps': ('numbers', '달러'), 'd1': ('reaction', '%'), 'd5': ('reaction', '%'), 'd1_excess': ('reaction', '%')}
_RADAR = {}


def radar_items(path=None):
    """→ (items, err). 정상으로 읽은 목록만 기억(읽기·형식 오류는 토큰 오류로 — 두 번째 시각 12/20)."""
    path = path or RADAR_PATH
    if path in _RADAR:
        return _RADAR[path], None
    try:
        doc = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError) as e:
        return [], f'레이더 묶음 못 읽음 {os.path.basename(path)} {type(e).__name__}'
    its = doc.get('items') if isinstance(doc, dict) else None
    if not isinstance(its, list):
        return [], f'레이더 묶음 모양이 틀림 {os.path.basename(path)}'
    _RADAR[path] = [x for x in its if isinstance(x, dict)]
    return _RADAR[path], None


def _radar_pick(head, asof=None, path=None):
    """콜 날짜를 주면 그 날짜만, 안 주면 기준일(asof) 이하 콜 가운데 가장 최근."""
    t, _, day = head.partition('@')
    its, err = radar_items(path)
    if err:
        return None, err
    its = [x for x in its if x.get('t') == t.strip().upper() and (not day or x.get('call_date') == day.strip())]
    if not day and asof:
        its = [x for x in its if str(x.get('call_date') or '') <= asof] or its
    return (max(its, key=lambda x: x.get('call_date') or '') if its else None), None


def _radar_src(it, wide, asof):
    """출처 표기. 넓은 묶음에서 온 값은 오늘 소식으로 읽히지 않게 발표일을 붙인다. 30일 묶음의 표기는 그대로."""
    s = f"실적 레이더 {it.get('ko') or it.get('t')} {it.get('period') or ''}".strip()
    if not wide:
        return s
    call = str(it.get('call_date') or '')
    try:
        old = (dt.date.fromisoformat(asof[:10] if asof else dt.date.today().isoformat()) - dt.date.fromisoformat(call)).days > RADAR_OLD
    except ValueError:
        old = False
    return f"{s}({call} 발표{', 지난 분기' if old else ''})"


def _later(day, n):
    """평일 n일 뒤. 미국 휴장일은 모르므로 부르는 쪽이 여유를 둔다. 날짜를 못 읽으면 None."""
    try:
        d = dt.date.fromisoformat(str(day))
    except ValueError:
        return None
    while n:
        d += dt.timedelta(days=1)
        n -= d.weekday() < 5
    return d.isoformat()


def resolve_radar(body, asof=None, path=None, wide=None):
    """radar:<티커>[@콜 날짜]|<칸>|fmt → num. 콜 날짜가 asof 뒤면 거절(미래 값 안 새게)."""
    parts = [x.strip() for x in body[len('radar:'):].split('|')]
    if len(parts) not in (2, 3) or not parts[0] or parts[1] not in RADAR_NUM:
        return None, f"레이더 토큰 모양 ⟦radar:<티커>|<칸>|fmt⟧ — 칸은 {'·'.join(RADAR_NUM)}"
    head, field, fmt = parts[0], parts[1], (parts[2] if len(parts) > 2 else 'num1')
    if fmt not in FMTS or fmt == 'date':
        return None, f'모르는 fmt {fmt}'
    it, err = _radar_pick(head, asof, path)
    if err:
        return None, err
    far = False
    if not it and (wide or not path):   # 30일 묶음에 없는 회사·콜
        it, err = _radar_pick(head, asof, wide or RADAR_WIDE)
        far = bool(it)
        if err:
            return None, f'레이더 카드 없음 {head}({err})'
    if not it:
        return None, f'레이더 카드 없음 {head}'
    if far and not isinstance(it.get('call_date'), str):
        return None, f'레이더 카드 {head} 발표일이 없음'
    if asof and str(it.get('call_date') or '') > asof:
        return None, f"레이더 카드 {head} 콜 날짜 {it.get('call_date')}가 기준일 {asof} 뒤"
    box, unit = RADAR_NUM[field]
    if far and field == 'eps':   # 달러가 아닌 회사의 EPS에 '달러'를 붙이지 않는다
        sp = importlib.util.spec_from_file_location('radar_ref', os.path.join(HUB, 'core', 'share', 'radar_ref.py'))   # 길에 넣으면 core/share/facts.py가 core/data/facts.py를 가린다
        radar_ref = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(radar_ref)
        if not radar_ref.usd_eps(it):
            return None, f'레이더 값 {head}.eps는 달러가 아닌 보고 통화 — 쓰지 않음'
    b = it.get(box) if isinstance(it.get(box), dict) else {}
    if box == 'reaction' and asof:   # 발표 뒤의 주가는 그날이 지나야 쓴다(11/17 판에 11/18의 등락이 채워지던 틈)
        d1 = b.get('d1_date')                                     # 첫날 날짜가 없으면 휴장일을 모르므로 쓰지 않는다
        seen = d1 if field != 'd5' else _later(d1, 5)             # 다섯째 거래일 = 첫날 뒤 네 거래일 + 휴장 하루 여유
        if not isinstance(seen, str) or seen > asof:
            return None, f'레이더 값 {head}.{field}는 {seen or "날짜 모름"}의 주가 — 기준일 {asof}에는 아직 없던 값이라 쓰지 않음'
    v = b.get(field)
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return None, f'레이더 값 {head}.{field} 비었음'
    d = b.get('period_end') if box == 'numbers' else it.get('call_date')
    if fmt in ('pct1', 'pct2'):
        nd = 1 if fmt == 'pct1' else 2
        text, shown, unit = f'{"+" if v > 0 else ""}{v:.{nd}f}%', round(v, nd), '%'
    else:
        nd = {'num0': 0, 'num1': 1, 'num2': 2, 'usd': 2, 'krw': 1, 'bp': 0}.get(fmt, 1)
        shown = round(v, nd)
        text = f'{v:,.{nd}f}' + ('%' if unit == '%' else '')
    return {'v': shown, 'unit': unit, 'asof': d, 'src': _radar_src(it, far, asof),
            'label': f"{it.get('t')} {field}", 'd': text, 'fmt': fmt, 'call_date': it.get('call_date')}, None


# ── 회사 원문 숫자(core/data/facts) ──
FACT_FMT = ('num0', 'num1', 'num2', 'pct1', 'pct2')


def resolve_fact(body, asof=None):
    """fact:<id>[|fmt] → num. 발표일(pub)이 asof 뒤면 거절(radar:와 같은 규칙)."""
    import facts
    parts = [x.strip() for x in body[len('fact:'):].split('|')]
    fmt = parts[1] if len(parts) > 1 else 'num1'
    if len(parts) > 2 or not parts[0]:
        return None, '원문 숫자 토큰 모양 ⟦fact:<id>|fmt⟧'
    if fmt not in FACT_FMT:
        return None, f"fact fmt는 {'·'.join(FACT_FMT)}"
    x, err = facts.get(parts[0], asof)
    if err:
        return None, err
    if fmt.startswith('pct') and x['unit'] not in ('%', '%p'):
        return None, f"{parts[0]} 단위가 {x['unit']} — pct로 못 씀"
    nd = {'num0': 0, 'num1': 1, 'num2': 2, 'pct1': 1, 'pct2': 2}[fmt]
    if any(x.get(c) is not None and abs(round(x[c], nd) - x[c]) > 1e-9 for c in ('v', 'hi')):
        return None, f"{parts[0]} 값 {x['v']}이(가) {fmt}로 잘림 — 자리수를 늘릴 것"
    s = x['src']
    return {'v': x['v'], 'unit': x['unit'], 'asof': x['asof'], 'src': f"{s['name']} 「{s['doc']}」({int(x['pub'][5:7])}/{int(x['pub'][8:])})",
            'label': x['label'], 'd': facts.show(x, fmt), 'fmt': fmt, 'pub': x['pub']}, None


# ── 토큰 하나 ──
def resolve(tok_body, asof, idx=None):
    """→ (num 또는 None, err)"""
    body = tok_body.strip()
    if not body:
        return None, '빈 토큰'
    if body.startswith('card:'):
        return resolve_card(body, idx or {})
    if body.startswith('radar:'):
        return resolve_radar(body, asof)
    if body.startswith('fact:'):
        return resolve_fact(body, asof)
    if body.startswith('model:'):
        return None, MODEL_GONE
    parts = [p.strip() for p in body.split('|')]
    if len(parts) == 2:
        parts.append('num2')
    if len(parts) != 3:
        return None, '토큰 모양 ⟦series|measure|fmt⟧'
    name, measure, fmt = parts
    spec = spec_of(name)
    if not spec:
        return None, f'모르는 계열 {name}'
    if fmt not in FMTS:
        return None, f'모르는 fmt {fmt}'
    v, d, err = compute(spec, measure, asof)
    if err:
        return None, err
    aligned = None
    if name in WIND_ALIGN and measure in ('last', 'd1', 'd5', 'd20', 'ytd'):
        v, aligned = wind_align(name, spec, measure, v, d, asof)
    text, shown, unit = fmt_value(v, d, measure, fmt, spec)
    num = {'v': shown, 'unit': unit, 'asof': d, 'src': spec.get('src'), 'd': text, 'fmt': fmt,
           'label': spec.get('label'), 'stale': stale(spec, d, asof)}
    if aligned:
        num['aligned'] = aligned
        num['src'] = 'CBOE 공식 종가(시세 풀과 달라 맞춤)'
    return num, None


# 12/10 수신기 판정 1(B 그림 전수 점검): 같은 날 VIX가 두 숫자(Front 20.6 = 야후 시세 풀 vs Desk·Brief 20.73 = 풍향계 CBOE 종가).
# 같은 날 값이 0.3% 넘게 다르면 잠금 때 풍향계 값으로 맞춘다 — 판 안의 VIX는 한 값만. 변화(d1·d5…)는 끝 값만 옮긴 만큼 같이 옮긴다.
# 맞춘 칸은 num['aligned']에 남기고 lock.py가 '고칠 것'에 한 줄 적는다. 원천 교체(numfill vix → CBOE)는 별도 일감.
WIND_ALIGN = {'vix': ('core', 'series', 'us_vol.json', 'vix')}
ALIGN_TOL = 0.003
CBOE_ALIGN = {'vix': 'vix'}   # us_cboe.json data[날짜] 칸 — CBOE 공식 종가가 먼저, 없으면 WIND_ALIGN


def wind_value(name, d, with_src=False):
    """날짜 d의 CBOE 공식 종가 — 먼저 core/series/us_cboe.json data[d].vix(CBOE VIX_History, 12/10 B 일감 '원천 CBOE로'),
    없으면 None(12/12부터 풍향계 계열 대체 없음 — core/data/VIX.md)."""
    base = os.path.join(HERE, '..', '..', '..')
    if name in CBOE_ALIGN:
        try:
            with open(os.path.join(base, 'core', 'series', 'us_cboe.json'), encoding='utf-8') as fh:
                x = ((json.load(fh).get('data') or {}).get(d) or {}).get(CBOE_ALIGN[name])
            if isinstance(x, (int, float)):
                return (float(x), 'cboe') if with_src else float(x)
        except (OSError, ValueError):
            pass
    # 12/12 석스님 "VIX 받아오는 곳 통일": 풍향계 계열(us_vol hist) 대체는 없앴다 — 12/11 장 전 값 26.95가 '공식 대체'로 읽혀
    # 풀의 정산값 23.25를 덮은 사고. 판 안 VIX는 풀(=core/data/vix.py가 정산·CBOE 공식으로 맞춘 값) 하나, 맞춤 기준은 CBOE 공식만.
    return (None, None) if with_src else None


def wind_align(name, spec, measure, v, d, asof):
    """→ (맞춘 v, 한 줄 또는 None). 차 계열(chg diff)만 — 끝 값이 옮겨 간 만큼 변화도 옮긴다."""
    if spec.get('chg') != 'diff' or v is None or not d:
        return v, None
    last, _, err = compute(spec, 'last', asof)
    w, wsrc = wind_value(name, d, with_src=True)
    # 12/11 외부 검수(GPT): Front·레이더 26.30(야후) vs Desk 26.23(CBOE) — 0.19%라 허용폭 안이어서 안 맞췄다.
    # CBOE 공식 종가가 있으면 허용폭 없이 늘 그 값(공식 값이 정답), 풍향계 계열로 맞출 때만 0.3% 허용폭.
    tol = 0.0 if wsrc == 'cboe' else ALIGN_TOL
    if err or last in (None, 0) or w is None or abs(w - last) / abs(last) <= tol + 1e-12:
        return v, None
    delta = w - last
    return v + delta, f'{spec.get("label") or name} {d} 시세 풀 {last:g} → CBOE 종가 {w:g}(차 {abs(delta) / abs(last) * 100:.1f}%) — 판 안 값 하나로 맞춤'


# ── 풀 없이 토큰 검사(클라우드 기자용) ──
def pool_here():
    """이 자리에 시세 풀이 있나(서버·시험 풀). 없으면 클라우드 — 값은 못 채우고 lint만."""
    import prices
    return bool(prices.pool_dir())


def lint_token(body):
    """값을 읽지 않고 모양·계열 존재만 → 오류 문자열 또는 None. 카드 토큰은 모양만."""
    body = body.strip()
    if not body:
        return '빈 토큰'
    if body.startswith('card:'):
        parts = body[5:].split('|')
        head = parts[0]
        ok = ('#' in head and len(parts) == 1) or (len(parts) >= 2 and parts[1].strip())
        return None if ok and head.strip('#') else '카드 토큰 모양 ⟦card:<id>#N⟧ 또는 ⟦card:<id>|nN|fmt⟧'
    if body.startswith('radar:'):
        return resolve_radar(body)[1]   # 허브 파일이라 클라우드에서도 실제로 풀어 봄
    if body.startswith('fact:'):
        return resolve_fact(body)[1]
    parts = [x.strip() for x in body.split('|')]
    if body.startswith('model:'):
        return MODEL_GONE
    if len(parts) == 2:
        parts.append('num2')
    if len(parts) != 3:
        return '토큰 모양 ⟦series|measure|fmt⟧'
    name, measure, fmt = parts
    spec = spec_of(name)
    if not spec:
        return f'모르는 계열 {name}'
    if spec.get('private'):
        return f'공개 금지 계열(값은 서버에만) {name}'
    if measure not in MEASURES:
        return f'measure는 {MEASURES}'
    if fmt not in FMTS:
        return f'fmt는 {FMTS}'
    import predict
    ok, how = predict.in_pool(spec['series'])
    return None if ok else f'풀에 없음({how}) {spec["series"]}'


def voice_lines(doc):
    """말투 막음(core/polish/voice.py) — 긴 문장·'바로잡는다'류·되풀이된 실수. 못 읽으면 빈 목록."""
    try:
        sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'polish')))
        import voice
        return voice.lines(doc)
    except Exception as e:  # noqa: BLE001
        print(f'말투 검사 못 돎: {type(e).__name__}', file=sys.stderr)
        return []


def lint(doc):
    """→ [(path, tok, 오류)] — 풀이 있으면 실제로 풀어 보고, 없으면 모양·계열만."""
    out = []
    idx = card_index(doc.get('cards') if isinstance(doc, dict) else None)
    live = pool_here()
    for path, t in tokens(doc):
        if live and not t.startswith('card:'):
            _, err = resolve(t, dt.date.today().isoformat(), idx)
        else:
            err = lint_token(t)
        if err:
            out.append((path, t, err))
    return out


# ── 숫자 뒤 조사 ──
JOSA_RE = re.compile(r'\{\{(n\d+)\}\}(이|가|은|는|을|를|과|와|으로|로)(?![가-힣A-Za-z0-9])')
JOSA = {'이': ('이', '가'), '가': ('이', '가'), '은': ('은', '는'), '는': ('은', '는'), '을': ('을', '를'), '를': ('을', '를'), '과': ('과', '와'), '와': ('과', '와'), '으로': ('으로', '로'), '로': ('으로', '로')}


def josa(d, j):
    """화면에 찍힐 값 d 뒤에 맞는 조사. 끝소리를 모르면(영어 단위, 괄호) 쓴 그대로. 12/25 판의 '1,050억달러이'."""
    d = d.strip()
    if not d:
        return j
    c = d[-1]
    if d.lstrip('+-−').startswith('$') or c == '%' or d.endswith(('%p', 'bp')):   # 달러·퍼센트·퍼센트포인트·비피
        end = 0
    elif c.isdigit():
        end = {'0': 21, '1': 8, '3': 16, '6': 1, '7': 8, '8': 8}.get(c, 0)
    elif '가' <= c <= '힣':
        end = (ord(c) - 0xAC00) % 28
    else:
        return j
    a, b = JOSA[j]
    return b if not end or (end == 8 and a == '으로') else a


# ── 문서 전체 ──
def _walk(x, path, fn):
    if isinstance(x, dict):
        return {k: _walk(v, f'{path}.{k}' if path else k, fn) for k, v in x.items()}
    if isinstance(x, list):
        return [_walk(v, f'{path}[{i}]', fn) for i, v in enumerate(x)]
    if isinstance(x, str):
        return fn(x, path)
    return x


SKIP_KEYS = ('nums', 'checks', 'revisions')
LINT_META = re.compile(r'(^|\.)(id|pid|check|by|url|link|src|tok|asof)(\[|\.|$)')


def tokens(doc):
    """[(path, token_body)] — nums·checks 칸은 빼고."""
    out = []
    def fn(s, path):
        s = series_to_tok(s)
        for m in TOK_RE.finditer(s):
            out.append((path, m.group(1)))
        return s
    _walk({k: v for k, v in doc.items() if k not in SKIP_KEYS and not k.startswith('_')} if isinstance(doc, dict) else doc, '', fn)
    return out


def attach_moves(nums, asof):
    """12/10 석스님 '지수 누르면 1일·1주·1개월' — 시세 계열 숫자마다 mv={d1,d5,d20,u,line,from}을 판에 미리 넣는다.
    화면(brief lib.js numPop)은 이 값만 그린다(외부 호출 없음). 카드·모델·비공개·이력 없는 칸은 넣지 않는다."""
    for n in nums.values():
        if not isinstance(n, dict) or n.get('mv'):
            continue
        parts = [p.strip() for p in str(n.get('tok') or '').split('|')]
        if len(parts) < 2 or parts[0].startswith(('card:', 'model:', 'radar:', 'fact:')) or parts[1] not in MEASURES or parts[1] in ('date', 'pctile1y'):
            continue
        try:
            spec = spec_of(parts[0])
            if not spec or spec.get('private'):
                continue
            rows, extra, _ = load_rows(spec['series'], asof)
            if not rows or extra.get('scalar') or len(rows) < 3:
                continue
            mv = {}
            for m in ('d1', 'd5', 'd20'):
                v, _, err = compute(spec, m, asof)
                if not err and v is not None:
                    mv[m] = round(v * (100 if spec.get('chg') == 'diff' and spec.get('unit') == '%' else 1), 2)
            sc = spec.get('scale', 1)
            mv['u'] = 'bp' if spec.get('chg') == 'diff' and spec.get('unit') == '%' else ('' if spec.get('chg') == 'diff' else '%')
            mv['line'] = [round(v * sc, 4) for _, v in rows[-21:]]
            mv['from'] = rows[-21:][0][0]
            if n.get('aligned') and parts[0] in WIND_ALIGN and spec.get('chg') == 'diff':   # 맞춘 값이면 팝업 선 끝·변화도 같은 값으로
                w = wind_value(parts[0], rows[-1][0])
                if w is not None:
                    delta = w - rows[-1][1] * sc
                    mv['line'][-1] = round(w, 4)
                    for m in ('d1', 'd5', 'd20'):
                        if m in mv:
                            mv[m] = round(mv[m] + delta, 2)
            n['mv'] = mv
        except Exception:  # noqa: BLE001 — 덤 칸이라 실패해도 판은 그대로
            continue


def fill(doc, asof_us, cards=None, inline=INLINE):
    """doc 안 모든 ⟦⟧ 토큰 → {{nN}}(등장 순서, 같은 토큰은 같은 nN). → (새 doc, nums{nN:{v,unit,asof,src,d,fmt,tok,stale}}, errors[{tok,path,why}])
    inline 경로(지금 없음 — 옛 brief.exposure) 아래에서 칸 값 전체가 토큰 하나면 숫자를 그대로 넣는다."""
    idx = card_index(cards if cards is not None else doc.get('cards') if isinstance(doc, dict) else None)
    nums = dict(doc.get('nums') or {}) if isinstance(doc, dict) else {}
    used = [int(k[1:]) for k in nums if re.fullmatch(r'n\d+', k)]
    nxt = [max(used) + 1 if used else 1]
    by_tok = {v.get('tok'): k for k, v in nums.items() if isinstance(v, dict) and v.get('tok')}
    errors, inlined = [], []

    def fn(s, path):
        s = series_to_tok(s)
        if any(path.startswith(x) for x in inline):
            m = TOK_RE.fullmatch(s.strip())
            if m:
                num, err = resolve(m.group(1), asof_us, idx)
                if err:
                    errors.append({'tok': m.group(1), 'path': path, 'why': err})
                    return None
                inlined.append({'path': path, 'tok': m.group(1), 'v': num.get('v'), 'asof': num.get('asof'), 'src': num.get('src')})
                return num.get('v')

        def rep(m):
            body = m.group(1)
            if body in by_tok:
                return '{{' + by_tok[body] + '}}'
            num, err = resolve(body, asof_us, idx)
            if err:
                errors.append({'tok': body, 'path': path, 'why': err})
                return MISSING
            key = f'n{nxt[0]}'
            nxt[0] += 1
            num['tok'] = body
            nums[key] = num
            by_tok[body] = key
            return '{{' + key + '}}'
        r = TOK_RE.sub(rep, s)

        def dedup(m):  # 기자가 토큰 뒤에 단위를 또 쓴 경우(⟦us10y|last|num2⟧% → 5.02%%) 겹친 단위를 뺀다 — 12/7 시험판
            d = str((nums.get(m.group(1)) or {}).get('d') or '')
            return '{{' + m.group(1) + '}}' if d.endswith(m.group(2)) or (d.endswith('%p') and m.group(2) == '%') else m.group(0)
        r = re.sub(r'\{\{(n\d+)\}\}(%p|%|bp|원|달러)', dedup, r)
        return JOSA_RE.sub(lambda m: '{{' + m.group(1) + '}}' + josa(str((nums.get(m.group(1)) or {}).get('d') or ''), m.group(2)), r)

    out = {}
    for k, v in doc.items():
        out[k] = v if k in SKIP_KEYS or k.startswith('_') else _walk(v, k, fn)
    attach_moves(nums, asof_us)
    out['nums'] = nums
    ch = dict(out.get('checks') or {})
    ch['numfill'] = {'asof_us': asof_us, 'filled': len(nums), 'inlined': len(inlined), 'missing': len(errors),
                     'stale': sorted(k for k, v in nums.items() if isinstance(v, dict) and v.get('stale'))}
    out['checks'] = ch
    return out, nums, errors


def render(doc):
    """{{nN}} → nums.nN.d (화면·시험용 미리 보기)."""
    nums = doc.get('nums') or {}
    def fn(s, path):
        return PH_RE.sub(lambda m: str((nums.get('n' + m.group(1)) or {}).get('d', MISSING)), s)
    return {k: (v if k in SKIP_KEYS else _walk(v, k, fn)) for k, v in doc.items()}


# ── 손 숫자 (CONTRACT 6절 '손 숫자 판별') ──
_U = r'(?:%p|％|%|bps|bp|만\s?달러|억\s?달러|조\s?달러|달러|억|조|만|원|배|pt|포인트)'
UNIT_RE = re.compile(r'[+\-−±]?\$\s?\d[\d,]*(?:\.\d+)?|[+\-−±]?\d[\d,]*(?:\.\d+)?\s?' + _U + r'(?![가-힣A-Za-z])|[+\-−±]?\d[\d,]*(?:\.\d+)?\s?' + _U)
# 허용(숫자로 치지 않음) — 날짜·시각·서수·만기·기간·제품 이름. 순서대로 지운다.
ALLOW_RES = [re.compile(x) for x in (
    r'[“"「『‘\'][^”"」』’\']{1,40}[”"」』’\']',                        # 인용 부호 안 고유명
    r'\d{4}[-./]\d{1,2}[-./]\d{1,2}', r'\d{1,2}/\d{1,2}(?!\d)', r'\d{1,2}월\s?\d{1,2}일', r'\d{1,2}:\d{2}',
    r'\(\d{6}\)|\b\d{6}\.K[SQ]\b',                                            # 국내 종목 코드
    r'S&P\s?500', r'(?:나스닥|러셀|코스피|코스닥|닛케이|다우)\s?\d+',
    r'제\s?\d+\s?호',
    r'\d+\s?(?:년물|주물|개월물|일선|거래일|개월|분기|번째|째|호|건|편|곳|명|개|가지|차례|차|회|단계|단|위|종|장|줄|년|월|일|주|시간|시|분|초|세대|nm|G|F|K|k|H|D)(?![A-Za-z0-9])',
    r'\b(?:Q|FY|CY|H|M|B|H|GB|Gb|TB)\d+[A-Za-z0-9]*', r'\b\d+H\d+\b', r'\b\d+-[A-Z](?![A-Za-z0-9])',   # 10-Q·10-K·8-K(뒤에 한글 조사가 붙어도 — 12/9 수치 코드화)
    r'\b[A-Za-z][A-Za-z]*-?\d+[A-Za-z0-9]*',                                  # H100·B200·HBM3E·GPT-5·M7
)]
PLAIN_RE = re.compile(r'(?<![\w.])[+\-−]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])[+\-−]?\d+\.\d+|(?<![\w.])(?<!\d,)\d{2,}(?![A-Za-z0-9_.]|,\d)')   # 뒤에 한글 조사가 붙어도 잡음('6800으로' — 12/9 두 번째 시각)


def bare_numbers(text):
    """토큰 밖 숫자 중 거부 대상 → [찾은 문자열]. 거부: 단위(% %p bp $ 달러 원 억 조 만 배 pt 포인트)가 붙은 숫자,
    소수, 천 단위 쉼표 숫자, 허용 목록에 없는 맨 숫자 두 자리 이상. 허용: 날짜·시각·서수·호수·만기·기간·제품 이름·인용 고유명."""
    if not isinstance(text, str) or not text:
        return []
    s = TOK_RE.sub(' ', series_to_tok(text))
    s = PH_RE.sub(' ', s)
    out = []
    # 단위 숫자는 날짜·제품 지우기 전에 먼저(‘10bp’가 제품 이름으로 지워지지 않게) — 단 인용·날짜는 먼저 지움
    for rx in ALLOW_RES[:6]:
        s = rx.sub(' ', s)
    def take(m):
        out.append(m.group(0).strip())
        return ' '
    s = UNIT_RE.sub(take, s)
    for rx in ALLOW_RES[6:]:
        s = rx.sub(' ', s)
    s = PLAIN_RE.sub(take, s)
    return out


# ── 서버 밖 시험 풀 ──
def build_fixture(asof, root, docs=()):
    """시험용: series_map의 px·fred 계열을 야후·FRED에서 받아 root/prices/bars·root/data/series에 둔다(서버 풀과 같은 모양)."""
    import urllib.request
    import prices
    import ledger
    pdir = os.path.join(root, 'prices', 'bars')
    sdir = os.path.join(root, 'data')
    os.makedirs(pdir, exist_ok=True)
    m = smap()
    since = (dt.date.fromisoformat(asof) - dt.timedelta(days=430)).isoformat()
    pxs = {v['series'][3:] for v in m['series'].values() if v['series'].startswith('px:')} | set(m['px'])
    for p in docs:  # 시험 판에 든 px 토큰도
        for _, t in tokens(json.load(open(p, encoding='utf-8'))):
            sp = spec_of(t.split('|')[0])
            if sp and sp['series'].startswith('px:'):
                pxs.add(sp['series'][3:])
    pxs = sorted(pxs)
    got = prices.get_daily(pxs, since=since, allow_fetch=True)
    n = 0
    for t, b in got.items():
        rows = [r for r in b if r['date'] <= asof]
        if rows:
            prices.write_bars(os.path.join(pdir, prices.fname(t) + '.csv'), rows)
            n += 1
    os.environ['SEOKS_DATA_DIR'] = sdir
    f = 0
    for v in m['series'].values():
        if not v['series'].startswith('fred:'):
            continue
        sid = v['series'][5:]
        url = f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={since}&coed={asof}'
        try:
            txt = urllib.request.urlopen(url, timeout=30).read().decode()
        except Exception:
            continue
        rows = []
        for line in txt.splitlines()[1:]:
            d, _, val = line.partition(',')
            if val and val != '.':
                rows.append({'date': d, 'value': val, 'known_at': d + 'T20:00:00+09:00', 'src': 'fred'})
        if rows:
            ledger.put_series(v['series'], rows)
            f += 1
    return {'px': n, 'px_want': len(pxs), 'fred': f, 'root': root}


def use_fixture(root):
    os.environ['PRICE_POOL_DIR'] = os.path.join(root, 'prices')
    os.environ['SEOKS_DATA_DIR'] = os.path.join(root, 'data')
    _CACHE.clear()


# ── 시험 ──
def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    pdir = os.path.join(tmp, 'prices', 'bars')
    os.makedirs(pdir)
    import prices
    import ledger
    base = dt.date(2025, 11, 1)
    rows, d, i = [], base, 0
    while d <= dt.date(2026, 12, 4):
        if d.weekday() < 5:
            i += 1
            rows.append({'date': d.isoformat(), 'open': None, 'high': None, 'low': None, 'close': 100.0 + i, 'adjclose': 100.0 + i, 'volume': 1, 'div': 0, 'split': 0})
        d += dt.timedelta(days=1)
    prices.write_bars(os.path.join(pdir, '_GSPC.csv'), rows)
    prices.write_bars(os.path.join(pdir, '_TNX.csv'), [dict(r, close=4.0 + 0.01 * k) for k, r in enumerate(rows)])
    use_fixture(tmp)
    ledger.put_series('fred:DGS2', [{'date': '2026-12-03', 'value': '4.10', 'known_at': '2026-12-04T06:00:00+09:00'},
                                   {'date': '2026-12-04', 'value': '4.05', 'known_at': '2026-12-05T06:00:00+09:00'}])
    last = rows[-1]['close']
    doc = {'ed': '2026-12-08', 'hot': [{'fact': 'S&P는 ⟦spx|d1|pct2⟧, 종가 ⟦spx|last|num2⟧(⟦spx|date|date⟧). 다시 ⟦spx|d1|pct2⟧.',
                                        'numrow': [{'label': '10년물', 'tok': '⟦us10y|d1|bp⟧'}, {'label': '2년물', 'tok': '⟦us2y|last|pct2⟧'}],
                                        'meaning': '없는 ⟦px:ZZZZ|d1|pct1⟧ 와 카드 ⟦card:report:x#1⟧'}],
           'brief': {'regime': {'name': '시험', 'why': '모델 ⟦model:Keel|rule|num0⟧'}},
           'nums': {}}
    cards = [{'id': 'card:report:x', 'nums': [{'v': '23.5', 'u': '%', 'what': 'HBM', 'date': '2026-12-07'}], 'src': [{'name': '갑증권'}]}]
    out, nums, errs = fill(doc, '2026-12-04', cards)
    assert len(errs) == 2 and errs[0]['tok'] == 'px:ZZZZ|d1|pct1' and errs[1]['why'] == MODEL_GONE, errs   # 모델 토큰은 거절(12/8 폐지)
    assert len(nums) == 6, nums
    assert MISSING in out['brief']['regime']['why'] and lint_token('model:Keel|rule|num0') == MODEL_GONE
    assert out['checks']['numfill']['inlined'] == 0
    f = out['hot'][0]['fact']
    assert f.count('{{n1}}') == 2 and '⟦' not in f, f
    assert nums['n1']['d'] == f'+{(last / (last - 1) - 1) * 100:.2f}%', nums['n1']
    assert nums['n2']['d'] == f'{last:,.2f}' and nums['n3']['d'] == '12/4'
    assert nums['n4']['d'] == '+1bp' and nums['n4']['unit'] == 'bp', nums['n4']
    assert nums['n5']['d'] == '4.05%' and nums['n5']['asof'] == '2026-12-04' and not nums['n5']['stale']
    assert nums['n6']['d'] == '23.5%' and nums['n6']['src'] == '갑증권'
    assert nums['n1']['mv']['u'] == '%' and len(nums['n1']['mv']['line']) == 21 and 'd20' in nums['n1']['mv'], nums['n1'].get('mv')   # 12/10 지수 클릭 판
    assert nums['n4']['mv']['u'] == 'bp' and nums['n4']['mv']['d1'] == 1.0 and 'mv' not in nums['n6'], nums['n4'].get('mv')
    _, n7, e7 = fill({'x': '⟦card:report:x|n1|pct1⟧ ⟦dram:128gb_tlc|d20|pct1⟧'}, '2026-12-04', cards)
    assert n7['n1']['d'] == '+23.5%' and len(e7) == 1 and '공개 금지' in e7[0]['why'], (n7, e7)
    assert MISSING in out['hot'][0]['meaning'] and out['checks']['numfill']['missing'] == 2
    # 기준일 자르기: 12/3로 채우면 12/3 값
    _CACHE.clear()
    o2, n2, _ = fill({'x': '⟦spx|last|num0⟧ ⟦us2y|last|pct2⟧'}, '2026-12-03')
    assert n2['n1']['asof'] == '2026-12-03' and n2['n2']['d'] == '4.10%'
    r = render(out)
    assert '{{' not in r['hot'][0]['fact']
    assert bare_numbers('반도체가 3.2% 올랐고 $120을 넘었다') == ['3.2%', '$120']
    assert bare_numbers('2026-12-04 08:30 제1호, 12/4 ⟦spx|d1|pct1⟧ {{n3}} 3건') == []
    assert bare_numbers('삼성전자 영업익 12조, 10bp, 1.5배') == ['12조', '10bp', '1.5배']
    assert bare_numbers('S&P 500이 6,870선, VIX 25, 200일선과 10년물, HBM3E 12단, GPT-5, 3nm, 13F, Q3, 1H26') == ['6,870', '25']
    assert bare_numbers('나스닥100과 러셀2000, 12월 4일, 2026년 3분기, 9시, 3번째, "Project 2025", 삼성전자(005930)') == []
    assert bare_numbers('금리가 0.25%p 내렸고 3만 명이 늘었다, 4.5') == ['0.25%p', '3만', '4.5']
    rp = os.path.join(tmp, 'handoff.json')
    json.dump({'items': [{'t': 'MU', 'ko': '마이크론', 'call_date': '2026-12-17', 'period': 'FY2027 1분기',
                          'numbers': {'revenue': 63613.0, 'rev_yoy': 366.3, 'gm': 86.7, 'period_end': '2026-12-03'}, 'reaction': {'d1': -6.2, 'd1_date': '2026-12-18'}}]}, open(rp, 'w'))
    rn, re_ = resolve_radar('radar:MU|rev_yoy|pct1', '2026-12-19', rp)
    assert not re_ and rn['d'] == '+366.3%' and rn['asof'] == '2026-12-03' and '마이크론' in rn['src'], (rn, re_)
    assert resolve_radar('radar:MU|revenue|num0', '2026-12-19', rp)[0]['d'] == '63,613'
    assert resolve_radar('radar:MU|d1|pct1', '2026-12-19', rp)[0]['asof'] == '2026-12-17'
    assert resolve_radar('radar:MU|d1|pct1', '2026-12-17', rp)[0] is None and resolve_radar('radar:MU|gm|pct1', '2026-12-17', rp)[0]   # 발표 날 판에 다음 날 주가를 싣지 않는다
    json.dump({'items': [{'t': 'MU', 'call_date': '2026-12-24', 'reaction': {'d1': -6.2}}]}, open(rp + 'nd', 'w'))
    assert '날짜 모름' in resolve_radar('radar:MU|d1|pct1', '2026-12-25', rp + 'nd')[1]      # 첫날 날짜가 없으면 휴장일을 첫 거래일로 세지 않고 거절
    assert '뒤' in resolve_radar('radar:MU|gm|pct1', '2026-12-10', rp)[1]          # 미래 값 거절
    assert resolve_radar('radar:MU|bogus|pct1', None, rp)[1] and resolve_radar('radar:ZZ|gm|pct1', None, rp)[1]
    assert resolve_radar('radar:MU|gm|pct1|x', None, rp)[1]                         # 칸 넷 이상 거절
    json.dump({'items': [{'t': 'MU', 'call_date': '2026-09-30', 'numbers': {'gm': 50.0}},
                         {'t': 'MU', 'call_date': '2026-12-17', 'numbers': {'gm': 86.7}}]}, open(rp + '2', 'w'))
    assert resolve_radar('radar:MU|gm|num1', '2026-12-01', rp + '2')[0]['v'] == 50.0   # 기준일 이하 가장 최근 콜
    assert '못 읽음' in resolve_radar('radar:MU|gm|num1', None, rp + 'none')[1]
    json.dump({'items': [{'t': 'MU', 'call_date': '2026-12-17', 'numbers': {'gm': 1.0}},
                         {'t': 'KO', 'ko': '코카콜라', 'call_date': '2026-10-20', 'period': '2026 3분기', 'numbers': {'gm': 61.5}}]}, open(rp + 'w', 'w'))
    wide = lambda b, d: resolve_radar(b, d, rp, rp + 'w')   # noqa: E731
    assert wide('radar:MU|gm|num1', '2026-12-19') == resolve_radar('radar:MU|gm|num1', '2026-12-19', rp)   # 30일 묶음에 있으면 값과 출처 그대로
    assert wide('radar:KO|gm|num1', '2026-12-19')[0]['v'] == 61.5 and wide('radar:KO|gm|num1', '2026-12-19')[0]['src'] == '실적 레이더 코카콜라 2026 3분기(2026-10-20 발표)'
    assert wide('radar:KO|gm|num1', '2027-01-18')[0]['src'].endswith('(2026-10-20 발표)') and wide('radar:KO|gm|num1', '2027-01-19')[0]['src'].endswith('지난 분기)')   # 90일까지는 최근
    json.dump({'items': [{'t': 'SAP', 'call_date': '2026-10-21', 'numbers': {'eps': 1.94}}, {'t': 'V', 'call_date': '2026-10-27', 'numbers': {'eps': 3.1, 'revenue': 9}}]}, open(rp + 'e', 'w'))
    assert '보고 통화' in resolve_radar('radar:SAP|eps|usd', '2026-12-19', rp, rp + 'e')[1] and resolve_radar('radar:V|eps|usd', '2026-12-19', rp, rp + 'e')[0]['v'] == 3.1
    assert '뒤' in wide('radar:KO|gm|num1', '2026-10-01')[1] and '없음' in wide('radar:ZZ|gm|num1', None)[1]
    assert '없음' in resolve_radar('radar:ZZ|gm|num1', None, rp, rp + 'none')[1]
    import facts
    fdir, facts.DIR = facts.DIR, os.path.join(tmp, 'facts')
    try:
        assert facts.add({'key': 'ORCL', 'name': '오라클', 'items': [{'id': 'ORCL.fy27q2.prepaid', 'v': 400, 'unit': '억 달러', 'asof': '2026-11-30', 'pub': '2026-12-14', 'label': '고객 선급금 계약',
            'kind': 'press', 'src': {'name': '오라클', 'doc': '2분기 실적 발표', 'url': 'https://example.com'}, 'quote': 'prepayments of $40 billion'}]}, say=lambda *a: None)[0] == 1
        o3, n3, e3 = fill({'x': '⟦fact:ORCL.fy27q2.prepaid|num0⟧'}, '2026-12-18')
        assert not e3 and n3['n1']['d'] == '400억 달러' and n3['n1']['asof'] == '2026-11-30' and n3['n1']['src'] == '오라클 「2분기 실적 발표」(12/14)' and 'mv' not in n3['n1'], (n3, e3)
        assert '뒤' in resolve('fact:ORCL.fy27q2.prepaid|num0', '2026-12-11')[1]   # 미래 값 거절
        assert 'facts에 없음' in lint_token('fact:ORCL.none|num0') and 'pct' in lint_token('fact:ORCL.fy27q2.prepaid|pct1') and lint_token('fact:ORCL.fy27q2.prepaid') is None
    finally:
        facts.DIR = fdir
    assert [josa(d, j) for d, j in (('1,050억달러', '이'), ('2.86%', '으로'), ('2.86', '로'), ('14.8', '로'), ('$12.3', '은'), ('83.3조원', '를'), ('8GW', '로'), ('20', '가'))] == ['가', '로', '으로', '로', '는', '을', '로', '이']
    assert not JOSA_RE.search('{{n1}}이다') and JOSA_RE.search('{{n1}}이, ')
    assert spec_of('json:us_infl#dfii10')['unit'] == '%' and fmt_value(0.07, '2026-12-24', 'd5', 'num2', spec_of('json:us_infl#dfii10'))[0] == '+0.07%p'
    print('numfill selftest 통과 —', tmp)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('fill'); f.add_argument('doc'); f.add_argument('--asof', required=True); f.add_argument('--cards', nargs='*'); f.add_argument('--out'); f.add_argument('--fixture')
    s = sub.add_parser('scan'); s.add_argument('doc')
    l = sub.add_parser('list'); l.add_argument('doc'); l.add_argument('--asof', required=True); l.add_argument('--fixture')
    t = sub.add_parser('lint'); t.add_argument('doc', nargs='+'); t.add_argument('--fixture')
    x = sub.add_parser('fixture'); x.add_argument('--asof', required=True); x.add_argument('--dir', required=True); x.add_argument('--doc', nargs='*', default=[])
    sub.add_parser('selftest')
    a = ap.parse_args()
    if getattr(a, 'fixture', None):
        use_fixture(a.fixture)
    if a.cmd == 'fill':
        doc = json.load(open(a.doc, encoding='utf-8'))
        cards = None
        if a.cards:
            cards = []
            for p in a.cards:
                d = json.load(open(p, encoding='utf-8'))
                cards += d.get('cards', []) if isinstance(d, dict) else d
        out, nums, errs = fill(doc, a.asof, cards)
        s = json.dumps(out, ensure_ascii=False, indent=1)
        (open(a.out, 'w', encoding='utf-8').write(s + '\n') if a.out else print(s))
        print(f'채움 {len(nums)} · 빠짐 {len(errs)}', file=sys.stderr)
        for e in errs:
            print(f'  빠짐 {e["path"]}: ⟦{e["tok"]}⟧ — {e["why"]}', file=sys.stderr)
        sys.exit(1 if errs else 0)
    elif a.cmd == 'scan':
        doc = json.load(open(a.doc, encoding='utf-8'))
        hits = []
        _walk(doc, '', lambda t, p: (hits.extend((p, h) for h in bare_numbers(t)) or t))
        for p, h in hits:
            print(f'{p}: {h}')
        print(f'손 숫자 {len(hits)}', file=sys.stderr)
    elif a.cmd == 'list':
        doc = json.load(open(a.doc, encoding='utf-8'))
        for p, t in tokens(doc):
            num, err = resolve(t, a.asof, card_index(doc.get('cards')))
            print(f'{p}: ⟦{t}⟧ → {num["d"] if num else "빠짐: " + err}')
    elif a.cmd == 'lint':
        bad = 0
        for pth in a.doc:
            doc = json.load(open(pth, encoding='utf-8'))
            for p_, t_, e_ in lint(doc):
                print(f'{pth} {p_}: ⟦{t_}⟧ — {e_}')
                bad += 1
            hits = []
            _walk({k: v for k, v in doc.items() if not k.startswith('_')} if isinstance(doc, dict) else doc, '',
                  lambda x, q: (hits.extend((q, h) for h in bare_numbers(x)) or x))
            for p_, h_ in hits:
                if LINT_META.search(p_):  # 예측 id(P-brief-…-11)·check·by 날짜 칸은 손 숫자로 세지 않음 — lock.py META_KEYS와 같은 뜻(12/7 시험판 편지)
                    continue
                fact = bool(re.search(r'(hot\[\d+\]\.)?(fact|numrow)', p_)) and 'label' not in p_
                print(f'{pth} {p_}: 손 숫자 {h_}' + (' — 사실 칸이라 잠금 실패' if fact else ' — 경고'))
                bad += fact
            for ln in voice_lines(doc):   # 12/27 석스님 "매번 똑같게 하지 말고" — 쓴 기자가 넘기기 전에 스스로 고친다
                print(f'{pth} {ln}')
                bad += 1
        print(f'토큰 검사 {"(풀 있음 — 실제 값)" if pool_here() else "(풀 없음 — 모양·계열만)"} · 문제 {bad}', file=sys.stderr)
        sys.exit(1 if bad else 0)
    elif a.cmd == 'fixture':
        print(json.dumps(build_fixture(a.asof, a.dir, a.doc), ensure_ascii=False))
    else:
        selftest()


if __name__ == '__main__':
    main()
