#!/usr/bin/env python3
"""숫자 끼우기 — 대기판의 ⟦series|measure|fmt⟧ 토큰을 {{nK}}로 바꾸고 nums를 채운다 (계약 CONTRACT.md 2절, S2 1-5).

    python3 core/brief/numfill.py fill <대기판.json> --asof 2026-12-04 [--cards am.json pm.json] [--out 잠근판.json] [--fetch]
    python3 core/brief/numfill.py bare <파일.json>      # 토큰 아닌 숫자 찾기(사실 칸=실패, 의미 칸=경고)
    python3 core/brief/numfill.py selftest

- 풀만 읽는다: 시세 core/data/prices.get_daily(allow_fetch=False), 지표 core/data/ledger.get_series(asof).
  --fetch(또는 NUMFILL_FETCH=1)일 때만 풀에 없는 시세를 야후에서 바로 받는다(클라우드 시험용, 출처에 '직접' 표기).
- 못 찾으면 그 자리를 '[숫자 빠짐]'으로 바꾸고 checks.missing_nums에 토큰을 적는다.
- 코드는 숫자만 넣는다. 문장은 쓰지 않는다.
"""
import argparse, copy, datetime as dt, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
KST = dt.timezone(dt.timedelta(hours=9))
TOK = re.compile(r'⟦([^⟧|]+)\|([^⟧|]+)\|([^⟧|]+)⟧')
CARD_TOK = re.compile(r'⟦card:([^⟧#]+)#(\d+)⟧')
MISSING = '[숫자 빠짐]'
MEASURES = ('last', 'd1', 'd5', 'd20', 'ytd', 'pctile1y', 'date')
FMTS = ('pct1', 'pct2', 'bp', 'num0', 'num1', 'num2', 'usd', 'krw', 'rate2', 'date')
FACT_KEYS = {'fact', 'numrow', 'tape'}            # 사실 칸 — 맨숫자면 실패
WARN_KEYS = {'meaning', 'why', 'line', 'text', 'link', 'would_fail', 'would_show', 'thesis', 'claim', 'summary', 'axes', 'fork'}
SKIP_KEYS = {'_표본', '_설명', 'id', 'pid', 'ed', 'edition', 'asof', 'date', 'by', 'url', 'check', 'base', 'cards', 'card',
             'published_at', 'revisions', 'nums', 'checks', 'event_id'}

_MAP = None


def smap():
    global _MAP
    if _MAP is None:
        _MAP = json.load(open(os.path.join(HERE, 'series_map.json'), encoding='utf-8'))
    return _MAP


def resolve(series):
    """짧은 이름·원 id → (원 id, 출처 표기, 금리 계열인가)."""
    m = smap()
    s = m['series'].get(series)
    if s:
        return s['id'], s.get('src') or m['src_label'].get(s['id'].split(':')[0], ''), bool(s.get('rate'))
    kind = series.split(':')[0]
    rate = any(v['id'] == series and v.get('rate') for v in m['series'].values())
    if kind == 'px':
        sym = series[3:]
        rate = rate or sym in ('^TNX', '^FVX', '^TYX', '^IRX')
    return series, m['src_label'].get(kind, kind), rate


# ── 값 읽기 ──
class Reader:
    def __init__(self, asof, fetch=False, cards=None):
        self.asof = asof if isinstance(asof, dt.date) else dt.date.fromisoformat(asof)
        self.fetch = fetch
        self.cards = cards or {}
        self.cache = {}

    def rows(self, sid):
        """[(date_str, float)] — asof까지, 오래된 것부터."""
        if sid in self.cache:
            return self.cache[sid]
        kind, _, name = sid.partition(':')
        out, src_note = [], ''
        try:
            if kind == 'px':
                import prices
                now = dt.datetime.combine(self.asof + dt.timedelta(days=1), dt.time(9, 0), KST)
                # since=None: 풀 첫 날짜 조건(since+7일)에 걸리지 않게 통째로 받고 여기서 자른다
                r = prices.get_daily([name], since=None, app='brief-numfill', allow_fetch=self.fetch, now=now)
                b = r.get(name)
                if b:
                    src_note = '' if getattr(b, 'src', 'pool') == 'pool' else '직접'
                    out = [(x['date'], x['close']) for x in b if x['date'] <= self.asof.isoformat() and x.get('close') is not None]
            elif kind in ('fred', 'ecos'):
                import ledger
                asof_ts = dt.datetime.combine(self.asof + dt.timedelta(days=1), dt.time(9, 0), KST).isoformat()
                since = (self.asof - dt.timedelta(days=400)).isoformat()
                r = ledger.get_series([sid], since=since, asof=asof_ts).get(sid, [])
                out = [(x['date'], float(x['value'])) for x in r if x['date'] <= self.asof.isoformat() and isinstance(x['value'], (int, float))]
            elif kind == 'json':
                path, _, key = name.partition('#')
                d = json.load(open(os.path.join(HUB, path), encoding='utf-8'))
                v = d
                for k in key.split('.'):
                    v = v[int(k)] if isinstance(v, list) else v[k]
                date = str(d.get('asof') or d.get('date') or d.get('updated') or self.asof.isoformat())[:10]
                out = [(date, float(v))]
        except Exception as e:
            out = []
            src_note = f'오류:{type(e).__name__}'
        self.cache[sid] = (out, src_note)
        return self.cache[sid]


def compute(rows, measure, rate):
    """(값, 기준일) 또는 None."""
    if not rows:
        return None
    last_d, last_v = rows[-1]
    if measure == 'last':
        return last_v, last_d
    if measure == 'date':
        return last_d, last_d
    if measure in ('d1', 'd5', 'd20'):
        n = int(measure[1:])
        if len(rows) <= n:
            return None
        base = rows[-1 - n][1]
    elif measure == 'ytd':
        prev = [v for d, v in rows if d[:4] < last_d[:4]]
        if not prev:
            return None
        base = prev[-1]
    elif measure == 'pctile1y':
        win = [v for _, v in rows[-252:]]
        if len(win) < 120:
            return None
        return 100.0 * sum(1 for v in win if v <= last_v) / len(win), last_d
    else:
        return None
    if rate:
        return (last_v - base) * 100.0, last_d          # bp
    if not base:
        return None
    return (last_v / base - 1) * 100.0, last_d


def fmt_value(v, fmt, measure, rate):
    """(v, unit) — v는 반올림한 수, 날짜면 문자열."""
    if measure == 'date' or fmt == 'date':
        d = dt.date.fromisoformat(str(v)[:10])
        return f'{d.month}/{d.day}', ''
    if fmt in ('pct1', 'pct2'):
        return round(v, 1 if fmt == 'pct1' else 2), '%'
    if fmt == 'bp':
        return round(v), 'bp'
    if fmt == 'rate2':
        return round(v, 2), '%'
    if fmt == 'usd':
        return round(v, 2), '$'
    if fmt == 'krw':
        return round(v, 1), '원'
    if fmt in ('num0', 'num1', 'num2'):
        r = int(fmt[-1])
        return (round(v) if r == 0 else round(v, r)), ''
    return round(v, 2), ''


def value_of(tok_series, measure, fmt, reader):
    """→ dict(v,unit,asof,src,tok) 또는 (None, 이유)."""
    if measure not in MEASURES:
        return None, f'measure 모름({measure})'
    if fmt not in FMTS:
        return None, f'fmt 모름({fmt})'
    sid, src, rate = resolve(tok_series)
    rows, note = reader.rows(sid)
    if not rows:
        return None, f'풀에 없음({sid}{" " + note if note else ""})'
    last_d = rows[-1][0]
    if (reader.asof - dt.date.fromisoformat(last_d)).days > 4:
        return None, f'묵은 값({sid} {last_d})'
    c = compute(rows, measure, rate)
    if c is None:
        return None, f'계산 불가({sid} {measure} 행 {len(rows)})'
    v, d = c
    if rate and measure in ('d1', 'd5', 'd20', 'ytd') and fmt in ('pct1', 'pct2'):
        # 금리 계열에 % 형식을 달면 상대 변화로 다시 계산
        n = {'d1': 1, 'd5': 5, 'd20': 20}.get(measure)
        if n and len(rows) > n and rows[-1 - n][1]:
            v = (rows[-1][1] / rows[-1 - n][1] - 1) * 100.0
    fv, unit = fmt_value(v, fmt, measure, rate)
    return {'v': fv, 'unit': unit, 'asof': d, 'src': src + (f'·{note}' if note else ''), 'tok': f'{tok_series}|{measure}|{fmt}'}, None


# ── 토큰 바꾸기 ──
def _walk(node, fn, path=()):
    if isinstance(node, dict):
        return {k: (v if k in SKIP_KEYS else _walk(v, fn, path + (k,))) for k, v in node.items()}
    if isinstance(node, list):
        return [_walk(v, fn, path + (i,)) for i, v in enumerate(node)]
    if isinstance(node, str):
        return fn(node, path)
    return node


def fill(doc, asof, cards=None, fetch=False, start=1):
    """(새 doc, nums{nK:…}, errors[]) — doc 안 모든 문자열의 토큰을 {{nK}}로."""
    reader = Reader(asof, fetch=fetch, cards=cards)
    nums, by_tok, errors = {}, {}, []
    counter = [start]

    def one(m_full, key_tok, getter):
        if key_tok in by_tok:
            return by_tok[key_tok]
        val, why = getter()
        if val is None:
            errors.append({'tok': key_tok, 'why': why})
            by_tok[key_tok] = MISSING
            return MISSING
        k = f'n{counter[0]}'
        counter[0] += 1
        nums[k] = val
        by_tok[key_tok] = '{{' + k + '}}'
        return by_tok[key_tok]

    def card_get(cid, n):
        def g():
            c = reader.cards.get(cid)
            if not c:
                return None, f'카드 없음({cid})'
            ns = c.get('nums') or []
            if n >= len(ns):
                return None, f'카드 숫자 없음({cid}#{n})'
            x = ns[n]
            try:
                v = float(str(x.get('v')).replace(',', ''))
            except ValueError:
                v = x.get('v')
            src = (c.get('src') or [{}])[x.get('src', 0) if isinstance(x.get('src'), int) and x.get('src', 0) < len(c.get('src') or []) else 0].get('name', '카드') if c.get('src') else '카드'
            return {'v': v, 'unit': x.get('u', ''), 'asof': x.get('date') or '', 'src': src, 'tok': f'card:{cid}#{n}'}, None
        return g

    def rep(s, path):
        if '⟦' not in s:
            return s
        s = CARD_TOK.sub(lambda m: one(m, f'card:{m.group(1)}#{m.group(2)}', card_get(m.group(1), int(m.group(2)))), s)
        s = TOK.sub(lambda m: one(m, f'{m.group(1)}|{m.group(2)}|{m.group(3)}',
                                  lambda: value_of(m.group(1), m.group(2), m.group(3), reader)), s)
        return s

    out = _walk(copy.deepcopy(doc), rep)
    # 숫자 띠: front.tape 짧은 이름마다 last·d1
    front = out.get('front') if isinstance(out.get('front'), dict) else None
    if front and isinstance(front.get('tape'), list):
        for name in front['tape']:
            sid, src, rate = resolve(name)
            for meas, fm in (('last', 'rate2' if rate else 'num2'), ('d1', 'bp' if rate else 'pct2')):
                val, why = value_of(name, meas, fm, reader)
                if val is None:
                    errors.append({'tok': f'tape:{name}|{meas}', 'why': why})
                else:
                    nums[f'tape.{name}.{meas}'] = val
    return out, nums, errors


# ── 맨숫자 찾기 ──
BARE = re.compile(r'(?<![\w.{])([+\-−]?\$?\d[\d,]*(?:\.\d+)?)\s*(%|퍼센트|bp|달러|원|억|조|만|배|포인트|p\b)?')
DATE_LIKE = re.compile(r'\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?!\d)|\d{1,2}월\s*\d{1,2}일|\d{1,2}월|\d{4}년|제\s*\d+\s*호|\d+\s*호|\d+분기|\d+일선|\d+주|\d+개월|\d+년물|\d+년|\d+시|\d+분|\d+일|\d+곳|\d+편|\d+명|\d+건|\d+장|\d+개|\d+단계|\d+위|\d+째|[A-Za-z]+\d+|\d+[A-Za-z]+')


NAMES = re.compile(r'S&P\s*500|나스닥\s*100|러셀\s*2000|닛케이\s*225|코스피\s*200|다우\s*30|TOP\s*\d+|Fortune\s*500|Magnificent\s*7|매그니피센트\s*7')


def bare_numbers(text):
    """토큰·{{n}}·날짜·호수·지수 이름을 뺀 뒤 남은 숫자 표현 목록."""
    t = NAMES.sub(' ', TOK.sub(' ', CARD_TOK.sub(' ', text)))
    t = re.sub(r'\{\{n?[\w.]+\}\}', ' ', t)
    t = DATE_LIKE.sub(' ', t)
    hits = []
    for m in BARE.finditer(t):
        num, unit = m.group(1), m.group(2)
        if not unit and '.' not in num and len(num.replace(',', '').lstrip('+-−$')) <= 1:
            continue  # 한 자리 맨숫자(셋·둘 같은 말)는 넘김
        hits.append((num + (unit or '')).strip())
    return hits


def scan_bare(doc):
    """[{path, text, level: fail|warn}]"""
    found = []

    def fn(s, path):
        hs = bare_numbers(s)
        if hs:
            keys = {p for p in path if isinstance(p, str)}
            level = 'fail' if keys & FACT_KEYS else ('warn' if keys & WARN_KEYS else 'warn')
            found.append({'path': '.'.join(str(p) for p in path), 'nums': hs, 'level': level})
        return s
    _walk(doc, fn)
    return found


def load_cards(paths):
    cards = {}
    for p in paths or []:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        lst = d if isinstance(d, list) else (d.get('cards') or d.get('items') or [])
        for c in lst:
            if isinstance(c, dict) and c.get('event_id'):
                cards[c['event_id']] = c
    return cards


def fill_doc(doc, asof, cards=None, fetch=False):
    """계약 겉봉에 맞춰: nums·checks를 채운 새 doc."""
    bare = scan_bare(doc)
    out, nums, errors = fill(doc, asof, cards=cards, fetch=fetch)
    out['nums'] = {**(doc.get('nums') or {}), **nums}
    ck = dict(doc.get('checks') or {})
    ck['nums'] = 'ok' if not errors else f'missing:{len(errors)}'
    ck['missing_nums'] = [e['tok'] for e in errors]
    ck['missing_why'] = errors
    ck['bare_nums'] = bare
    ck['numfill_at'] = dt.datetime.now(KST).isoformat(timespec='seconds')
    out['checks'] = ck
    return out


def selftest():
    rows = [(f'2026-11-{d:02d}', 100.0 + d) for d in range(1, 31)]
    assert round(compute(rows, 'd1', False)[0], 4) == round((130 / 129 - 1) * 100, 4)
    assert compute(rows, 'd1', True)[0] == 100.0           # 금리: 1.0 차 = 100bp
    assert fmt_value(-4.4678, 'pct2', 'd1', False) == (-4.47, '%')
    assert fmt_value('2026-12-04', 'date', 'date', False) == ('12/4', '')
    assert bare_numbers('반도체가 ⟦sox|d1|pct2⟧ 내렸다') == []
    assert bare_numbers('반도체가 -6.4% 내렸다') == ['-6.4%']
    assert bare_numbers('12월 9일 관문, 150일선, 제1호, 2026-12-08') == []
    assert bare_numbers('{{n3}}에 마감, 10년물 5.02%') == ['5.02%']
    assert bare_numbers('S&P 500은 {{n1}}, 나스닥 100은 {{n2}}') == []
    doc = {'front': {'hot': [{'fact': ['A ⟦x:none|last|num2⟧', 'B ⟦x:none|last|num2⟧'], 'meaning': 'm'}]}}
    out, nums, errs = fill(doc, '2026-12-04')
    assert out['front']['hot'][0]['fact'][0] == 'A ' + MISSING and len(errs) == 1   # 같은 토큰은 한 번
    cards = {'cl:1': {'event_id': 'cl:1', 'nums': [{'v': '23.5', 'u': '%', 'date': '2026-12-07'}], 'src': [{'name': '갑증권'}]}}
    out, nums, errs = fill({'t': 'HBM ⟦card:cl:1#0⟧'}, '2026-12-04', cards=cards)
    assert out['t'] == 'HBM {{n1}}' and nums['n1']['v'] == 23.5 and not errs
    print('numfill.py selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['fill', 'bare', 'selftest'])
    ap.add_argument('path', nargs='?')
    ap.add_argument('--asof')
    ap.add_argument('--cards', nargs='*')
    ap.add_argument('--out')
    ap.add_argument('--fetch', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    doc = json.load(open(a.path, encoding='utf-8'))
    if a.cmd == 'bare':
        b = scan_bare(doc)
        for x in b:
            print(f"[{'실패' if x['level'] == 'fail' else '경고'}] {x['path']}: {', '.join(x['nums'])}")
        print(f'맨숫자 {len(b)}곳(실패 {sum(1 for x in b if x["level"] == "fail")})')
        sys.exit(1 if any(x['level'] == 'fail' for x in b) else 0)
    asof = a.asof or doc.get('asof')
    out = fill_doc(doc, asof, cards=load_cards(a.cards), fetch=a.fetch or os.environ.get('NUMFILL_FETCH') == '1')
    s = json.dumps(out, ensure_ascii=False, indent=1)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, 'w', encoding='utf-8').write(s + '\n')
    else:
        print(s)
    ck = out['checks']
    print(f"숫자 {len(out['nums'])}개 채움, 빠짐 {len(ck['missing_nums'])}, 맨숫자 {len(ck['bare_nums'])}곳", file=sys.stderr)
    for e in ck['missing_why']:
        print(f"  빠짐 {e['tok']}: {e['why']}", file=sys.stderr)
    sys.exit(0 if not ck['missing_nums'] else 2)


if __name__ == '__main__':
    main()
