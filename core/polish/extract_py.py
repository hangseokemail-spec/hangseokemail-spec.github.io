#!/usr/bin/env python3
"""파이썬 코드가 만드는 화면·알림 글을 뽑고 되돌려 넣는다 — extract.mjs와 같은 모양([{path, text, segs}]). 파이썬 3.12 이상.

  python3 extract_py.py ext <파일…> > items.json
  python3 extract_py.py put <final.json> <items.json>
비교·검색·열쇠·정규식·print·독스트링은 뽑지 않는다. 식({…})과 태그는 ⟦번호⟧로 가린다.
"""
import ast
import json
import re
import sys

KO = re.compile(r'[가-힣]')
SKIP_CALL = {'print', 'compile', 'match', 'search', 'findall', 'finditer', 'fullmatch', 'sub', 'split', 'replace', 'startswith',
             'endswith', 'get', 'pop', 'index', 'find', 'count', 'add_argument', 'open', 'join_path', 'exit', 'SystemExit', 'removeprefix', 'strip',
             'warning', 'info', 'error', 'debug', 'ArgumentParser', 'setdefault', 'RuntimeError', 'ValueError', 'AssertionError'}


def units(file):
    raw = open(file, encoding='utf-8').read()
    b = raw.encode('utf-8')
    off = [0]
    for ln in b.split(b'\n'):
        off.append(off[-1] + len(ln) + 1)
    pos = lambda l, c: off[l - 1] + c  # noqa: E731
    items = []

    def lit(n):          # 문자열 토큰 하나(이어 붙인 것은 제외) → 속 범위
        s, e = pos(n.lineno, n.col_offset), pos(n.end_lineno, n.end_col_offset)
        m = re.match(rb'''([rRbBuUfF]*)("""|\'\'\'|"|')''', b[s:e])
        if not m or b'r' in m[1].lower():
            return None
        q = m[2]
        body = b[s + m.end():e - len(q)]
        if q in body.replace(b'\\' + q[:1], b''):       # 'a' 'b'처럼 이어 붙임
            return None
        return s + m.end(), e - len(q), q.decode()

    def flat(n, a):
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            return flat(n.left, a) and flat(n.right, a)
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            r = lit(n)
            if r is None:
                return False
            a.append(r)
            return True
        if isinstance(n, ast.JoinedStr):
            r = lit(n)
            if r is None:
                return False
            s, e, q = r
            for v in n.values:
                if isinstance(v, ast.FormattedValue):
                    vs = pos(v.lineno, v.col_offset); ve = pos(v.end_lineno, v.end_col_offset)
                    if b[vs:vs + 1] != b'{':
                        return False
                    if vs > s:
                        a.append((s, vs, q))
                    a.append(None); s = ve
            if s < e:
                a.append((s, e, q))
            return True
        a.append(None)
        return True

    def walk(n, bad=False):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            body = n.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                body = body[1:]
            for x in body:
                walk(x)
            return
        if isinstance(n, (ast.Assert, ast.Raise)):
            return
        if isinstance(n, ast.Compare):
            for x in [n.left, *n.comparators]:
                walk(x, True)
            return
        if isinstance(n, ast.Dict):
            for x in n.values:
                walk(x, bad)
            return
        if isinstance(n, ast.Subscript):
            walk(n.value); walk(n.slice, True)
            return
        if isinstance(n, ast.Call):
            nm = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, 'id', '')
            walk(n.func)
            for x in [*n.args, *[k.value for k in n.keywords]]:
                walk(x, nm in SKIP_CALL)
            return
        if isinstance(n, (ast.BinOp, ast.JoinedStr)) or (isinstance(n, ast.Constant) and isinstance(n.value, str)):
            a = []
            good = not bad and flat(n, a)
            if good and any(x and KO.search(b[x[0]:x[1]].decode()) for x in a):
                items.append(a)
            for x in ast.iter_child_nodes(n):         # 식 안의 글도
                if isinstance(x, ast.FormattedValue):
                    walk(x.value)
                elif not isinstance(x, (ast.Constant, ast.operator)) and not (isinstance(x, (ast.BinOp, ast.JoinedStr)) and good):
                    walk(x, bad)
                elif isinstance(x, (ast.BinOp, ast.JoinedStr)):
                    inner(x)
            return
        for x in ast.iter_child_nodes(n):
            walk(x)

    def inner(n):
        for x in ast.iter_child_nodes(n):
            if isinstance(x, ast.FormattedValue):
                walk(x.value)
            elif isinstance(x, (ast.BinOp, ast.JoinedStr)):
                inner(x)
            elif not isinstance(x, (ast.Constant, ast.operator)):
                walk(x)

    walk(ast.parse(raw))
    out = []
    for a in items:
        seq, tag = [], False
        for x in a:
            if not x:
                seq.append(None); continue
            s, e, q = x
            t = b[s:e]
            i = 0
            while i < len(t):
                c = t[i:i + 1]
                if not tag and c == b'<' and re.match(rb'[a-zA-Z/!]', t[i + 1:i + 2]):
                    if s + i > s and x[0] + i > s:
                        seq.append((s, x[0] + i, q))
                    seq.append(None); tag = True
                elif tag and c == b'>':
                    tag = False; s = x[0] + i + 1
                i += 1
            if not tag and s < e:
                seq.append((s, e, q))
        text, segs, k, hole = '', [], 0, False
        for x in seq:
            if not x:
                hole = True; continue
            if hole or segs:
                k += 1; text += f'⟦{k}⟧'
            hole = False
            text += b[x[0]:x[1]].decode(); segs.append({'s': x[0], 'e': x[1], 'q': x[2]})
        if KO.search(text):
            out.append((text, segs))
    return out


def main():
    if sys.argv[1] == 'ext':
        out = []
        for f in sys.argv[2:]:
            for i, (t, s) in enumerate(units(f)):
                out.append({'path': f'{f}#{i}', 'text': t, 'segs': s})
        print(json.dumps(out, ensure_ascii=False))
        return 0
    fin, its = json.load(open(sys.argv[2])), {x['path']: x for x in json.load(open(sys.argv[3]))}
    by, bad = {}, 0
    for x in fin:
        o = its[x['path']]
        A, B = re.split(r'⟦\d+⟧', o['text']), re.split(r'⟦\d+⟧', x['text'])
        if re.findall(r'⟦\d+⟧', o['text']) != re.findall(r'⟦\d+⟧', x['text']):
            bad += 1; continue
        k = len(A) - len(o['segs'])          # 구멍으로 시작하면 앞에 빈 조각이 하나 더 있다
        for sg, p, q in zip(o['segs'], A[k:], B[k:]):
            if p != q:
                by.setdefault(x['path'].rsplit('#', 1)[0], []).append((sg['s'], sg['e'], sg['q'], p, q))
    rc = 0
    for f, rows in by.items():
        b = open(f, 'rb').read()
        last = len(b) + 1
        for s, e, q, p, r in sorted(set(rows), reverse=True):
            if e > last:
                continue          # 겹친 자리는 한 번만
            last = s
            if b[s:e].decode() != p:
                print('파일이 그새 바뀜 — 다시 뽑을 것', f); rc = 1; break
            r = re.sub(r'(?<!\\)' + re.escape(q[0]), '\\\\' + q[0], r) if len(q) == 1 else r
            b = b[:s] + r.encode() + b[e:]
        else:
            try:
                ast.parse(b.decode())
            except SyntaxError as err:
                print('문법 깨짐 — 쓰지 않음', f, err); rc = 1; continue
            open(f, 'wb').write(b); print('고침', f, len(rows))
    if bad:
        print('원문 유지', bad)
    return rc


if __name__ == '__main__':
    sys.exit(main())
