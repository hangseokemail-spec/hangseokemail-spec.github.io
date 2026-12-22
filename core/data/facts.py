#!/usr/bin/env python3
"""회사 원문 숫자 공동 풀(facts) — 회사 보도자료·공시·실적 설명회·운용사 전망 숫자를 한 번 넣고 모두가 부른다.
2026-12-22, 일감 20261220-1130(전략실 제 안 A 채택 — 석코노미 제2호 274칸 중 180칸이 어느 풀에도 없었음, 12/20 석스님 "이미 있는거에서 가져와야지").

파일  core/data/facts/<KEY>.json = {"key", "name", "items": [항목]}      KEY = 티커(ORCL) 또는 출처 id(goldman)
항목  {"id": "ORCL.fy27q2.prepaid", "v": 400, "hi": null, "unit": "억 달러", "asof": "2026-11-30", "pub": "2026-12-14", "label": "고객 선급금 계약",
       "kind": "press", "src": {"name": "오라클", "doc": "2027 회계연도 2분기 실적 발표", "url": "https://…"}, "quote": "… $40 billion …", "at": 넣은 시각}
  · asof = 숫자의 기준일(분기 말 등, 전망이면 발표일) · pub = 세상에 나온 날. 부를 때 pub이 판 기준일 뒤면 거절한다(미래 값 막기 — radar:와 같은 규칙).
  · v~hi = 범위("900억~950억 달러"). 부호는 v에 그대로.
  · 원문 한 줄(quote)에 그 숫자가 실제로 있는지 코드가 확인하고, 없으면 넣지 않는다. 추정·계산값은 여기 넣지 않는다(원고에 '석코노미 계산').
  · kind press(보도자료)·filing(공시)만 원문 줄을 공개 파일에 남긴다(300자까지). call(설명회 녹취)·research(증권사·운용사)는 확인만 하고
    줄은 버린 뒤 "quote_sha"만 남긴다 — 공개 저장소에 녹취·유료 글을 싣지 않는 규칙.
  · 같은 id를 다른 값으로 다시 넣으면 거절. 회사가 고쳐 발표했을 때만 --revise(옛 값은 hist에 남고, 그 전 판은 옛 값을 부른다).

  python3 core/data/facts.py add 넣을것.json [--revise]     # {"key","name","items":[…]} 또는 그 목록. 하나라도 틀리면 틀린 것만 빼고 끝 코드 1
  python3 core/data/facts.py check                          # 전체 다시 확인
  python3 core/data/facts.py list ORCL · find 선급금
  python3 core/data/facts.py selftest
글에서 부르기: ⟦fact:<id>|fmt⟧ (core/brief/tools/numfill.py) — fmt num0·num1·num2·pct1·pct2, 안 쓰면 num1.
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, 'facts')
KST = dt.timezone(dt.timedelta(hours=9))
ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9.\-]*\.[a-z0-9][a-z0-9_.\-]*$')
DAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')
KINDS = {'press': True, 'filing': True, 'call': False, 'research': False}   # 원문 줄을 공개로 남기나
QUOTE_MAX = 300
SCALE = {'trillion': 1e12, 'tn': 1e12, 'billion': 1e9, 'bn': 1e9, 'b': 1e9, 'million': 1e6, 'mn': 1e6, 'm': 1e6, 'thousand': 1e3, 'k': 1e3,
         '조': 1e12, '천억': 1e11, '백억': 1e10, '억': 1e8, '백만': 1e6, '만': 1e4, '천': 1e3}
NUM = re.compile(r'(?<![\w.])([-−–(]?)\s*[$€£¥₩]?\s*(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*'
                 r'(trillion|billion|million|thousand|tn|bn|mn|천억|백억|백만|조|억|만|천|[bmk](?![a-z]))?\s*(%p|%|percentage points?|percent|per cent|basis points|bps?|퍼센트포인트|퍼센트|배|x(?![a-z]))?', re.I)


def unit_parts(unit):
    """'억 달러' → (1e8, '달러') · '%' → (1, '%')"""
    u = (unit or '').strip()
    for k in ('천억', '백억', '백만', '조', '억', '만', '천'):
        if u.startswith(k):
            return SCALE[k], u[len(k):].strip()
    return 1.0, u


def kind_of(suffix):
    s = (suffix or '').lower()
    if s in ('%p', 'percentage point', 'percentage points', '퍼센트포인트'):
        return '%p'
    if s in ('%', 'percent', 'per cent', '퍼센트'):
        return '%'
    if s.startswith('b') and s:
        return 'bp'
    return 'x' if s in ('배', 'x') else ''


def in_quote(v, unit, quote, table_scale=1.0):
    """원문 줄에 이 숫자가 있나. 단위(조·억·billion …)는 맞춰서, %는 %끼리만 견준다. 표에서 옮긴 줄은 table_scale(예 백만 = 1e6)을 곱해 본다."""
    sc, base = unit_parts(unit)
    want, uk = abs(float(v)) * sc, base if base in ('%', '%p', 'bp') else ('x' if base == '배' else '')
    for m in NUM.finditer(quote or ''):
        n = float(m.group(2).replace(',', ''))
        k = kind_of(m.group(4))
        if (uk or k) and uk != k:
            continue
        word = (m.group(3) or '').lower()
        got = n * (SCALE[word] if word else 1.0)
        for x in {got, got * table_scale if not word and not k else got}:
            if want == x or (want and abs(x - want) / want < 1e-9):
                return True
    return False


def path(key):
    return os.path.join(DIR, re.sub(r'[^A-Za-z0-9.\-]', '-', key) + '.json')


def load(key):
    try:
        with open(path(key), encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) and isinstance(d.get('items'), list) else None
    except (OSError, ValueError):
        return None


def problem(x, key, stored=False):
    """항목 하나가 틀린 까닭(없으면 None). stored = 이미 파일에 든 것(줄을 버린 종류는 sha로 봄)."""
    if not isinstance(x, dict):
        return '항목이 객체가 아님'
    i = str(x.get('id') or '')
    if not ID.match(i) or not i.startswith(key + '.'):
        return f'id는 "{key}.<이름>" 꼴(영문 소문자·숫자·_.-)'
    for c in ('v', 'hi'):
        if (c == 'v' or x.get(c) is not None) and (not isinstance(x.get(c), (int, float)) or isinstance(x.get(c), bool)):
            return f'{c}가 숫자가 아님'
    if x.get('hi') is not None and x['hi'] <= x['v']:
        return '범위의 hi가 v보다 커야 함'
    if not str(x.get('unit') or '').strip() or not str(x.get('label') or '').strip():
        return 'unit·label이 비었음'
    for c in ('asof', 'pub'):
        if not DAY.match(str(x.get(c) or '')):
            return f'{c}는 YYYY-MM-DD'
        try:
            dt.date.fromisoformat(x[c])
        except ValueError:
            return f'{c} 날짜가 없음'
    if x['asof'] > x['pub']:
        return '기준일(asof)이 발표일(pub) 뒤 — 전망이면 asof를 발표일로 하고 대상 기간은 label에'
    if x['pub'] > dt.datetime.now(KST).date().isoformat():
        return '발표일이 앞날'
    if x.get('kind') not in KINDS:
        return 'kind는 ' + '·'.join(KINDS)
    s = x.get('src') if isinstance(x.get('src'), dict) else {}
    if not s.get('name') or not s.get('doc'):
        return 'src.name·src.doc(문서 이름)이 비었음'
    if KINDS[x['kind']] and not str(s.get('url') or '').startswith('https://'):
        return '보도자료·공시는 src.url(https)이 있어야 함'
    q = x.get('quote')
    if stored and not KINDS[x['kind']]:
        return '공개 파일에 녹취·유료 글 줄이 남아 있음' if q else None if x.get('quote_sha') else 'quote_sha 없음'
    if not isinstance(q, str) or not q.strip():
        return '원문 한 줄(quote)이 없음'
    if len(q) > QUOTE_MAX:
        return f'원문 줄이 {QUOTE_MAX}자를 넘음 — 숫자가 든 문장만'
    ts = x.get('table_scale') or 1.0
    if ts not in (1.0, 1e3, 1e6, 1e8, 1e9):
        return 'table_scale은 1000·1000000·100000000·1000000000 가운데'
    for c in ('v', 'hi'):
        if x.get(c) is not None and not in_quote(x[c], x['unit'], q, ts):
            return f'원문 줄에 {x[c]}{x["unit"]}이(가) 없음'
    return None


SAME = ('v', 'hi', 'unit', 'asof')


def add(doc, revise=False, say=print):
    """→ (넣은 수, 그대로 수, [(id, 까닭)])"""
    n = same = 0
    bad = []
    for box in doc if isinstance(doc, list) else [doc]:
        key = str((box or {}).get('key') or '')
        if not re.match(r'^[A-Za-z0-9][A-Za-z0-9.\-]*$', key):
            bad.append((key or '?', 'key는 티커나 출처 id(영문·숫자)'))
            continue
        cur = load(key)
        if cur is None:
            if os.path.exists(path(key)):
                bad.append((key, '있는 파일을 못 읽음 — 덮지 않음'))
                continue
            cur = {'key': key, 'name': box.get('name') or key, 'items': []}
        have = {x['id']: x for x in cur['items']}
        changed = False
        for x in box.get('items') or []:
            why = problem(x, key)
            if why:
                bad.append((str((x or {}).get('id') if isinstance(x, dict) else x), why))
                continue
            x = {k: x[k] for k in ('id', 'v', 'hi', 'unit', 'asof', 'pub', 'label', 'kind', 'src', 'quote', 'table_scale') if x.get(k) is not None}
            if not KINDS[x['kind']]:
                x['quote_sha'] = hashlib.sha256(x.pop('quote').encode()).hexdigest()[:16]
            x['at'] = dt.datetime.now(KST).isoformat(timespec='minutes')
            old = have.get(x['id'])
            if old and all(old.get(c) == x.get(c) for c in SAME):
                same += 1
                continue
            if old:
                if not revise:
                    bad.append((x['id'], f'이미 {old["v"]}{old["unit"]}({old["asof"]})로 있음 — 회사가 고쳐 발표했으면 --revise'))
                    continue
                if x['pub'] <= old['pub']:
                    bad.append((x['id'], '고친 값의 발표일이 옛 값보다 늦어야 함'))
                    continue
                x['hist'] = (old.get('hist') or []) + [{k: v for k, v in old.items() if k != 'hist'}]
                cur['items'][cur['items'].index(old)] = x
            else:
                cur['items'].append(x)
            have[x['id']] = x
            n, changed = n + 1, True
        if changed:
            os.makedirs(DIR, exist_ok=True)
            tmp = path(key) + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(cur, f, ensure_ascii=False, indent=1)
                f.write('\n')
            os.replace(tmp, path(key))
    say(f'넣음 {n} · 이미 있음 {same} · 안 넣음 {len(bad)}')
    for i, w in bad:
        say(f'  안 넣음 {i}: {w}')
    return n, same, bad


def get(fid, asof=None):
    """→ (항목, None) 또는 (None, 까닭). asof(판 기준일)까지 나온 값만."""
    if not ID.match(fid or ''):
        return None, f'facts id 모양이 틀림 {fid}'
    p = fid.split('.')
    doc = next((d for d in (load('.'.join(p[:i])) for i in range(len(p) - 1, 0, -1)) if d), None)   # BRK.B 처럼 점이 든 티커도
    x = next((x for x in (doc or {}).get('items', []) if x.get('id') == fid), None)
    if not x:
        return None, f'facts에 없음 {fid} — 먼저 core/data/facts.py add'
    if asof:
        L = [y for y in (x.get('hist') or []) + [x] if y['pub'] <= asof]
        if not L:
            return None, f'facts {fid} 발표일 {x["pub"]}가 기준일 {asof} 뒤'
        x = L[-1]
    return x, None


def show(x, fmt='num1'):
    """표시 글자 — 범위면 '900~950억 달러'."""
    nd = {'num0': 0, 'num1': 1, 'num2': 2, 'pct1': 1, 'pct2': 2}[fmt]
    u = x['unit'].strip()
    sign = '+' if fmt.startswith('pct') and x['v'] > 0 else ''
    body = f'{sign}{x["v"]:,.{nd}f}' + (f'~{x["hi"]:,.{nd}f}' if x.get('hi') is not None else '')
    return body + u


def every():
    for p in sorted(glob.glob(os.path.join(DIR, '*.json'))):
        yield p, load(os.path.basename(p)[:-5])


def check(say=print):
    n = bad = 0
    for p, d in every():
        if not d:
            say(f'못 읽음 {os.path.basename(p)}')
            bad += 1
            continue
        seen = set()
        for x in d['items']:
            for y in [x] + (x.get('hist') or []):
                n += 1
                w = problem(y, d['key'], stored=True)
                if w:
                    say(f'{y.get("id")}: {w}')
                    bad += 1
            if x.get('id') in seen:
                say(f'{x["id"]}: 두 번 있음')
                bad += 1
            seen.add(x.get('id'))
    say(f'facts {n}개 · 틀림 {bad}')
    return bad


def selftest():
    global DIR
    import tempfile
    old, DIR = DIR, tempfile.mkdtemp()
    q = lambda *a: None   # noqa: E731
    try:
        iq = in_quote
        assert iq(400, '억 달러', 'prepayments of $40 billion') and not iq(400, '억 달러', 'prepayments of $4 billion')
        assert iq(63.6, '%', 'up 63.6% from a year ago') and not iq(63.6, '%', 'revenue of $63.6 billion')
        assert not iq(63.6, '억 달러', 'up 63.6% from a year ago') and iq(20, '%', 'new orders decreased 20 percent')
        assert iq(266.9, '억 달러', 'Customer prepayments 26,690 8,120', 1e6) and not iq(266.9, '억 달러', 'Customer prepayments 26,690')
        assert not iq(4, '억 달러', 'Q4 revenue of $1.4 billion') and iq(1.5, '조 원', '영업이익 1.5조원') and iq(-0.05, '%p', '0.05%p 내렸다')
        assert not iq(5, '%', 'grew 25%') and iq(2.5, '배', 'a 2.5x increase') and not iq(25, '%', 'up 25 percentage points') and iq(25, 'bp', 'cut by 25 basis points')
        b = {'id': 'ORCL.fy27.capex', 'v': 900, 'hi': 950, 'unit': '억 달러', 'asof': '2026-11-30', 'pub': '2026-12-14', 'label': '설비투자 계획', 'kind': 'press',
             'src': {'name': '오라클', 'doc': '2분기 실적 발표', 'url': 'https://example.com/a'}, 'quote': 'we expect capex of $90 billion to $95 billion'}
        n, s, bad = add({'key': 'ORCL', 'name': '오라클', 'items': [b, dict(b, id='ORCL.x', v=9), dict(b, id='ORCL.y', pub='2999-01-01'), dict(b, id='MU.z'),
                                                              dict(b, id='ORCL.call', kind='call'), dict(b, id='ORCL.nourl', src={'name': 'a', 'doc': 'b'})]}, say=q)
        assert (n, s, len(bad)) == (2, 0, 4), bad
        assert add({'key': 'ORCL', 'items': [b]}, say=q)[:2] == (0, 1)
        raw = open(path('ORCL'), encoding='utf-8').read()
        assert raw.count('$90 billion') == 1 and 'quote_sha' in raw            # 녹취 줄은 공개 파일에 없음
        assert get('ORCL.fy27.capex', '2026-12-19')[0]['v'] == 900 and '뒤' in get('ORCL.fy27.capex', '2026-12-12')[1] and '없음' in get('ORCL.zz')[1]
        assert show(get('ORCL.fy27.capex')[0], 'num0') == '900~950억 달러'
        r = dict(b, v=1000, hi=None, pub='2026-12-20', quote='now $100 billion')
        assert add({'key': 'ORCL', 'items': [r]}, say=q)[0] == 0 and add({'key': 'ORCL', 'items': [r]}, revise=True, say=q)[0] == 1
        assert get('ORCL.fy27.capex', '2026-12-19')[0]['v'] == 900 and get('ORCL.fy27.capex', '2026-12-26')[0]['v'] == 1000   # 고치기 전 판은 옛 값
        assert check(say=q) == 0
        t = json.load(open(path('ORCL'), encoding='utf-8'))
        t['items'][0]['v'] = 1001
        json.dump(t, open(path('ORCL'), 'w', encoding='utf-8'))
        assert check(say=q) == 1                                               # 손으로 바꾼 값은 원문 줄과 어긋나 걸림
        open(path('BAD'), 'w').write('{')
        assert add({'key': 'BAD', 'items': []}, say=q)[2]                       # 깨진 파일은 덮지 않음
        assert add({'key': 'BRK.B', 'items': [dict(b, id='BRK.B.cash')]}, say=q)[0] == 1 and get('BRK.B.cash')[0]
    finally:
        DIR = old
    print('facts selftest 통과')
    return 0


def main(a):
    if a[:1] == ['selftest']:
        return selftest()
    if a[:1] == ['check']:
        return 1 if check() else 0
    if a[:1] == ['add'] and len(a) > 1:
        with open(a[1], encoding='utf-8') as f:
            return 1 if add(json.load(f), '--revise' in a)[2] else 0
    if a[:1] in (['list'], ['find']) and len(a) > 1:
        for _, d in every():
            for x in (d or {}).get('items', []):
                if (a[0] == 'list' and d['key'] == a[1]) or (a[0] == 'find' and a[1].lower() in json.dumps([d['name'], x['id'], x['label']], ensure_ascii=False).lower()):
                    print(f"fact:{x['id']} · {d['name']} {x['label']} · {show(x)} · 기준 {x['asof']} · 발표 {x['pub']} · {x['src']['doc']}")
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
