#!/usr/bin/env python3
"""수집·계산 코드에서 '실패해도 새 시각을 찍는 곳'과 '날짜를 잘못 넘겨 늘 0건인 곳'을 찾는다(표준 라이브러리 ast, 토큰 0).

계기 12/25: feed_eia.py가 여섯 계열이 모두 실패해도 made를 새로 찍었고, lines.py가 load_rows(…, '9999-12-31')로 늘 0건을 읽었다.

  A   넓은 except(Exception·연결 오류)가 실패를 삼키고 넘어간 뒤, 같은 함수가 made·at·updated·asof 같은 칸에 지금 시각을 조건 없이 적는다
      봐주는 것: 그 사이에 if로 감싸거나 if …: return으로 빠지는 자리가 있음 · 값이 'a if 성공 else 옛값' 꼴 · 같은 묶음에 ok 칸이 있는 상태 기록
  B1  읽기 함수(load_rows·get_series·get_daily·get_events·raw_rows)나 since·asof·until 인자에 '9999-…'·빈 문자열을 넘긴다
  B2  since 인자를 '받은 날짜 − 며칠'로 셈하면서 오늘로 자르지 않는다(받은 날짜가 앞날이면 늘 0건)

  python3 core/ops/normal/lint_fresh.py [--hub .] [--all] [파일…]
    그냥 돌리면 이미 본 것(lint_fresh_known.json) 말고 새로 생긴 것만 알리고, 있으면 끝 코드 1. --all은 이미 본 것까지.
    확인해서 괜찮은 줄은 그 줄이나 바로 윗줄에 `fresh-ok: 까닭`을 적는다.
  python3 core/ops/normal/lint_fresh.py --write-known    지금 걸리는 것을 모두 '이미 본 것'으로 적음

모양만 보는 검사라 걸렸다고 다 고장은 아니고, 안 걸렸다고 다 괜찮은 것도 아니다(함수를 건너가는 흐름은 못 본다).
"""
import argparse
import ast
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KNOWN = os.path.join(HERE, 'lint_fresh_known.json')
DIRS = ['core/data', 'core/thesis', 'core/brief/tools', 'core/radar', 'core/wealth', 'core/pb', 'core/etf', 'core/regime', 'core/earnings', 'core/share',
        'core/toss', 'core/stance', 'fund', 'ta', 'chart/tools', 'stock/tools']
SKIP = re.compile(r'(^|/)(test_[^/]*|[^/]*_test|probe[^/]*|[^/]*_probe|[^/]*(backtest|_bt\d*))\.py$|/(tests|research|probe|golden)/')
STAMPS = {'made', 'made_at', 'at', 'updated', 'updated_at', 'asof', 'as_of', 'generated', 'built', 'built_at', 'checked', 'fetched'}
NOW = re.compile(r'(^|_)(now|today|utcnow|stamp)(_|$)', re.I)
BROAD = {'Exception', 'BaseException', 'URLError', 'HTTPError', 'TimeoutError', 'RuntimeError', 'ConnectionError', 'RequestException'}
READERS = {'load_rows', 'get_series', 'get_daily', 'get_events', 'raw_rows'}
WINDOW = {'since', 'asof', 'until', 'start', 'end'}
SAVERS = re.compile(r'dump|save|write|replace|put_part', re.I)


def last_name(n):
    return n.attr if isinstance(n, ast.Attribute) else n.id if isinstance(n, ast.Name) else ''


def own(fn):
    """함수 안의 마디 — 안쪽 함수는 따로 보므로 뺀다."""
    todo = list(ast.iter_child_nodes(fn))
    while todo:
        n = todo.pop()
        yield n
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            todo.extend(ast.iter_child_nodes(n))


def leaves(body):
    """이 묶음이 함수를 끝내나(return·raise·sys.exit)."""
    for s in body:
        for n in ast.walk(s):
            if isinstance(n, (ast.Return, ast.Raise)) or isinstance(n, ast.Call) and last_name(n.func) in ('exit', 'done', '_exit'):
                return True
    return False


def swallows(t):
    for h in t.handlers:
        kinds = [h.type] if h.type is not None and not isinstance(h.type, ast.Tuple) else list(h.type.elts) if h.type is not None else []
        if (h.type is None or any(last_name(k) in BROAD for k in kinds)) and not leaves(h.body):
            return True
    return False


def is_now(v, names):
    """값이 '지금 시각'에서 나왔나. 날짜 셈(어제·창 시작)은 뺀다."""
    if isinstance(v, ast.IfExp) or any(isinstance(n, ast.BinOp) and isinstance(n.op, ast.Sub) for n in ast.walk(v)):
        return False
    for n in ast.walk(v):
        if isinstance(n, ast.Call) and NOW.search(last_name(n.func)) or isinstance(n, ast.Name) and n.id in names:
            return True
    return False


def shape_a(fn):
    nodes = list(own(fn))
    if not any(isinstance(n, ast.Call) and SAVERS.search(last_name(n.func)) for n in nodes):
        return
    tries = [n for n in nodes if isinstance(n, ast.Try) and swallows(n)]
    if not tries:
        return
    names = set()
    for _ in range(2):
        for n in nodes:
            if not isinstance(n, ast.Assign) or len(n.targets) != 1:
                continue
            x, v = n.targets[0], n.value
            pairs = zip(x.elts, v.elts) if isinstance(x, ast.Tuple) and isinstance(v, ast.Tuple) and len(x.elts) == len(v.elts) else [(x, v)]
            names |= {t.id for t, y in pairs if isinstance(t, ast.Name) and not isinstance(y, (ast.Dict, ast.List, ast.Tuple)) and is_now(y, names)}
    ifs = [n for n in nodes if isinstance(n, ast.If)]
    marks = []
    for n in nodes:
        if isinstance(n, ast.Dict):
            keys = {k.value for k in n.keys if isinstance(k, ast.Constant)}
            if 'ok' not in keys:
                marks += [(k.value, k.lineno, v) for k, v in zip(n.keys, n.values) if isinstance(k, ast.Constant) and k.value in STAMPS]
        elif isinstance(n, ast.Assign):
            marks += [(t.slice.value, n.lineno, n.value) for t in n.targets
                      if isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) and t.slice.value in STAMPS]
        elif isinstance(n, ast.Call) and last_name(n.func) in ('update', 'dict'):
            if 'ok' not in {k.arg for k in n.keywords}:
                marks += [(k.arg, k.value.lineno, k.value) for k in n.keywords if k.arg in STAMPS]
    for key, line, v in sorted(marks, key=lambda m: m[1]):
        if not is_now(v, names):
            continue
        before = [t for t in tries if t.end_lineno < line]
        if not before:
            continue
        end = min(t.end_lineno for t in before)
        guarded = any(i.lineno > end and (i.lineno <= line <= i.end_lineno or i.end_lineno < line and leaves(i.body)) for i in ifs)
        if not guarded:
            yield 'A', line, key, f"실패를 삼킨 뒤 '{key}' 칸에 새 시각을 조건 없이 적음 — 받은 것이 있을 때만 찍고, 해 본 시각은 tried로"


def shape_b(fn):
    args = {a.arg for a in fn.args.args + fn.args.kwonlyargs} if hasattr(fn, 'args') else set()
    for n in own(fn):
        if not isinstance(n, ast.Call):
            continue
        name = last_name(n.func)
        vals = [(None, a) for a in n.args] if name in READERS else []
        vals += [(k.arg, k.value) for k in n.keywords if k.arg in WINDOW]
        for kw, v in vals:
            if isinstance(v, ast.Constant) and isinstance(v.value, str) and (re.match(r'9999-', v.value) or kw and v.value == ''):
                yield 'B1', v.lineno, name, f"{name}에 {v.value!r}을 넘김 — 원천에 따라 창 시작이 앞날이 되어 0건"
        for k in n.keywords:
            if k.arg != 'since' or name not in READERS:
                continue
            for b in ast.walk(k.value):
                if isinstance(b, ast.BinOp) and isinstance(b.op, ast.Sub):
                    src = {x.id for x in ast.walk(b.left) if isinstance(x, ast.Name)}
                    if src & args and any(isinstance(x, ast.Call) and last_name(x.func) == 'fromisoformat' for x in ast.walk(b.left)) \
                            and not any(isinstance(x, ast.Call) and last_name(x.func) == 'min' for x in ast.walk(k.value)):
                        yield 'B2', b.lineno, name, f"{name} since를 받은 날짜({', '.join(sorted(src & args))})에서 바로 뺌 — 앞날이 오면 늘 0건이니 min(…, 오늘)로 자름"


def scan(src, path='<글>'):
    """소스 글 → [{file, line, rule, func, key, why}]"""
    lines, out = src.splitlines(), []
    tree = ast.parse(src)
    for fn in [tree] + [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        name = getattr(fn, 'name', '<바깥>')
        if 'selftest' in name or 'self_test' in name:
            continue
        for rule, line, key, why in [*shape_a(fn), *shape_b(fn)]:
            if any('fresh-ok:' in x for x in lines[max(0, line - 2):line]):
                continue
            out.append(dict(file=path, line=line, rule=rule, func=name, key=key, why=why))
    return sorted(out, key=lambda x: x['line'])


def files(hub):
    for d in DIRS:
        for p in sorted(glob.glob(os.path.join(hub, d, '**', '*.py'), recursive=True)):
            rel = os.path.relpath(p, hub).replace(os.sep, '/')
            if not SKIP.search(rel):
                yield rel


def ident(x):
    return ' '.join((x['file'], x['func'], x['rule'], x['key']))   # 줄 번호는 자꾸 바뀌어 빼고 셈


def run(hub, only=None):
    got, bad = [], []
    for rel in only or files(hub):
        try:
            with open(os.path.join(hub, rel), encoding='utf-8') as f:
                got += scan(f.read(), rel)
        except (OSError, SyntaxError, ValueError) as e:
            bad.append(f'{rel}: {type(e).__name__}')
    return got, bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--write-known', action='store_true')
    a = ap.parse_args(argv)
    got, bad = run(a.hub, a.files or None)
    count = {}
    for x in got:
        count[ident(x)] = count.get(ident(x), 0) + 1
    if a.write_known:
        with open(KNOWN, 'w', encoding='utf-8') as f:
            json.dump({'_설명': 'lint_fresh.py가 이미 본 자리(12/25 훑기 core/b/results/20261225/수집코드-헛시각.md) — 고치면 --write-known으로 줄인다. 늘리는 것은 까닭을 확인한 뒤에만',
                       'known': dict(sorted(count.items()))}, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print(f'이미 본 것으로 {len(got)}건 적음')
        return 0
    try:
        with open(KNOWN, encoding='utf-8') as f:
            left = dict(json.load(f)['known'])
    except (OSError, ValueError, KeyError):
        left = {}
    new = []
    for x in got:
        if left.get(ident(x), 0) > 0:
            left[ident(x)] -= 1
        else:
            new.append(x)
    for x in got if a.all else new:
        print(f"{x['file']}:{x['line']} [{x['rule']}] {x['func']} — {x['why']}")
    for b in bad:
        print('못 읽음', b)
    print(f'헛시각 검사: 새로 걸린 것 {len(new)} · 이미 본 것 {len(got) - len(new)} · 못 읽은 파일 {len(bad)}')
    return 1 if new or bad else 0


if __name__ == '__main__':
    sys.exit(main())
