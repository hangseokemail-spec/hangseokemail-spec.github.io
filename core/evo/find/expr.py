#!/usr/bin/env python3
"""새 기준 후보를 적는 말(식). 과거 시험과 날마다의 기록이 같은 이 파일로 셈한다. 표준 라이브러리만.

식은 그날 종가까지의 값만 볼 수 있다. 앞날을 보는 말은 아예 없다(며칠 앞 = 0 이상의 정수만 받는다).
숫자가 클수록 '좋다'(종목: 앞으로 더 오른다 · 시장: 더 들어도 된다 · 국면: 바닥이다 · 움직임: 더 크게 움직인다)가 되게 적는다.

  줄(series)   종목: c(그 회사 종가) v(거래량) 그리고 ETF · 국면: c(그 나라 지수)만
               시장: ETF 와 vix irx(석 달 금리) usdkrw sox(반도체 지수) ndx ks11(코스피)
               ETF: spy qqq iwm rsp dia xlk xlf xle xlv xly xlp xli xlu xlb smh soxx igv ita gld slv uso dbc tlt ief shy lqd hyg tip vnq eem efa
               rel(a,b) = a÷b 로 만든 줄 · dv = c×v · 줄 이름만 적으면 오늘 값
  셈           last(s,k) 며칠 전 값 · ret(s,n) n일 수익 · ma(s,n) 평균 · hi(s,n) lo(s,n) 최고·최저 · sd(s,n) 하루 수익의 표준편차
               skew(s,n) 치우침 · up(s,n) 오른 날 비율 · best(s,n) worst(s,n) 가장 큰 하루 상승·하락 · corr(a,b,n) beta(a,b,n)
               rank(s,n) 지난 n일 안에서 지금 값의 자리(0~1) · since_hi(s,n) since_lo(s,n) 최고·최저가 며칠 전인가 · path(s,n) 곧게 갔나(0~1)
               rank 안에는 시세로 셈한 값도 넣을 수 있다: rank(sd(c,20),120)
  실적(종목)   q(항목,k) k분기 전 분기 값 · ttm(항목,k) 그때까지 네 분기 합 · yoy(항목,k) 한 해 전 같은 분기와의 성장률
               항목: 'rev' 'oi' 'ni' 'gp' 'cfo' 'capex' 'ta' 'eq' 'bb' 'div' (공시된 날 뒤에만 보인다)
  국면         depth 고점에서 저점까지 하락 폭 · days_lo 저점 뒤 며칠 · days_hi 고점 뒤 며칠 · pos 저점과 회복선 사이 자리(0~1)
  기록         f('재료') 그 앱이 그날 적은 재료. 어떤 재료가 있는지는 core/evo/README.md
  그 밖        + - * / ** · min max abs log sqrt sign · 비교(참 1, 거짓 0) · and or · a if 조건 else b
"""
import ast
import bisect
import math
import operator as op

ETF = 'spy qqq iwm rsp dia xlk xlf xle xlv xly xlp xli xlu xlb smh soxx igv ita gld slv uso dbc tlt ief shy lqd hyg tip vnq eem efa'.split()
MARKET = ETF + 'vix irx usdkrw sox ndx ks11'.split()
SERIES = {'stock': ['c', 'v', 'dv'] + ETF, 'move': ['c', 'v', 'dv'] + ETF, 'market': MARKET, 'regime': ['c'], 'record': []}
ITEMS = ('rev', 'oi', 'ni', 'gp', 'cfo', 'capex', 'ta', 'eq', 'bb', 'div')
SCALAR = {'regime': ('depth', 'days_lo', 'days_hi', 'pos')}
LONGEST = 756


class Missing(Exception):
    """그날 셈할 자료가 없다"""


class Bad(Exception):
    """식을 받을 수 없다"""


def _mean(v):
    return sum(v) / len(v)


def _sd(v):
    m = _mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / len(v))


class Day:
    """어느 하루. S = {이름: 값의 줄}(모두 같은 날짜 줄, 없으면 None), i = 오늘 자리"""
    __slots__ = ('S', 'i', 'fund', 'scalar', 'field', 'today')

    def __init__(self, S, i, fund=None, scalar=None, field=None, today=None):
        self.S, self.i, self.fund, self.scalar, self.field, self.today = S, i, fund, scalar or {}, field or {}, today

    def win(self, s, n, k=0):
        a = self.S.get(s) if isinstance(s, str) else None
        e = self.i - k + 1
        if isinstance(s, tuple):                                # rel(a,b)
            x, y = self.win(s[0], n, k), self.win(s[1], n, k)
            if min(y) <= 0:
                raise Missing
            return [p / q for p, q in zip(x, y)]
        if s == 'dv':
            return [p * q for p, q in zip(self.win('c', n, k), self.win('v', n, k))]
        if a is None or e - n < 0:
            raise Missing
        w = a[e - n:e]
        if len(w) < n or any(x is None or x != x for x in w):
            raise Missing
        return w

    def rets(self, s, n):
        w = self.win(s, n + 1)
        if min(w) <= 0:
            raise Missing
        return [math.log(w[j + 1] / w[j]) for j in range(n)]


def _corr(d, a, b, n):
    x, y = d.rets(a, n), d.rets(b, n)
    mx, my = _mean(x), _mean(y)
    return _mean([(p - mx) * (q - my) for p, q in zip(x, y)]), _sd(x), _sd(y)


def _skew(v):
    m, s = _mean(v), _sd(v)
    return _mean([((x - m) / s) ** 3 for x in v]) if s else 0.0


def _path(w):
    t = sum(abs(w[j + 1] - w[j]) for j in range(len(w) - 1))
    return abs(w[-1] - w[0]) / t if t else 0.0


FN = {  # 이름: (줄 몇 개, 날 수 몇 개, 셈)
    'last': (1, 1, lambda d, s, k: d.win(s, 1, k)[0]),
    'ret': (1, 1, lambda d, s, n: (lambda w: w[-1] / w[0] - 1)(d.win(s, n + 1))),
    'ma': (1, 1, lambda d, s, n: _mean(d.win(s, n))),
    'hi': (1, 1, lambda d, s, n: max(d.win(s, n))),
    'lo': (1, 1, lambda d, s, n: min(d.win(s, n))),
    'sd': (1, 1, lambda d, s, n: _sd(d.rets(s, n))),
    'skew': (1, 1, lambda d, s, n: _skew(d.rets(s, n))),
    'up': (1, 1, lambda d, s, n: _mean([x > 0 for x in d.rets(s, n)])),
    'best': (1, 1, lambda d, s, n: max(d.rets(s, n))),
    'worst': (1, 1, lambda d, s, n: min(d.rets(s, n))),
    'rank': (1, 1, lambda d, s, n: (lambda w: (sum(x < w[-1] for x in w) + sum(x == w[-1] for x in w) / 2) / n)(d.win(s, n))),
    'since_hi': (1, 1, lambda d, s, n: (lambda w: n - 1 - max(range(n), key=lambda j: (w[j], j)))(d.win(s, n))),
    'since_lo': (1, 1, lambda d, s, n: (lambda w: n - 1 - max(range(n), key=lambda j: (-w[j], j)))(d.win(s, n))),
    'path': (1, 1, lambda d, s, n: _path(d.win(s, n + 1))),
    'corr': (2, 1, lambda d, a, b, n: (lambda t: t[0] / (t[1] * t[2]) if t[1] and t[2] else 0.0)(_corr(d, a, b, n))),
    'beta': (2, 1, lambda d, a, b, n: (lambda t: t[0] / t[2] ** 2 if t[2] else 0.0)(_corr(d, a, b, n))),
}


class Fund:
    """한 회사의 분기 실적. rows = [(분기 끝 날, 공시된 날, {항목: 값})] 날은 'YYYY-MM-DD'"""

    def __init__(self, rows):
        self.rows = sorted(rows, key=lambda r: r[0])
        self.memo = (None, None)

    def seen(self, today):
        if self.memo[0] != today:
            self.memo = (today, [r for r in self.rows if r[1] and r[1] < today])
        return self.memo[1]

    def q(self, today, name, k):
        r = self.seen(today)
        if len(r) <= k:
            raise Missing
        a, b = r[-1 - k], r[-1]
        if not 80 * k <= _gap(a[0], b[0]) <= 103 * k or a[2].get(name) is None or _gap(b[0], today) > 200:     # 빠진 분기나 묵은 실적
            raise Missing
        return a[2][name]

    def ttm(self, today, name, k):
        return sum(self.q(today, name, j) for j in range(k, k + 4))

    def yoy(self, today, name, k):
        old = self.q(today, name, k + 4)
        if old <= 0:
            raise Missing
        return self.q(today, name, k) / old - 1


def _gap(a, b):
    f = lambda s: (int(s[:4]) * 1461 // 4) + (0, 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)[int(s[5:7])] + int(s[8:10])  # noqa: E731
    return f(b) - f(a)


def _fund(kind):
    def go(d, name, k):
        if d.fund is None:
            raise Missing
        return getattr(d.fund, kind)(d.today, name, k)
    return go


BIN = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Pow: op.pow}
CMP = {ast.Gt: op.gt, ast.Lt: op.lt, ast.GtE: op.ge, ast.LtE: op.le}
MATH = {'abs': (1, abs), 'log': (1, math.log), 'sqrt': (1, math.sqrt), 'sign': (1, lambda x: (x > 0) - (x < 0)), 'min': (2, min), 'max': (2, max)}


def compile_(text, track):
    """식 → 하루를 받아 숫자를 내는 함수. 못 받는 식은 Bad(이유)"""
    if track not in SERIES:
        raise Bad(f'모르는 갈래 {track}')
    if len(text) > 400:
        raise Bad('식이 너무 길다(400자까지)')
    try:
        tree = ast.parse(text, mode='eval').body
    except (SyntaxError, ValueError) as e:
        raise Bad(f'식을 읽지 못함: {e}')
    used = []

    def whole(n, lo, what):
        if isinstance(n, ast.Constant) and type(n.value) is int and lo <= n.value <= LONGEST:
            return n.value
        raise Bad(f'{what}은 {lo}~{LONGEST} 사이의 정수로 바로 적는다')

    def series(n):
        if isinstance(n, ast.Name) and n.id in SERIES[track]:
            used.append(n.id)
            return n.id
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'rel' and len(n.args) == 2 and not n.keywords:
            return series(n.args[0]), series(n.args[1])
        raise Bad(f'이 갈래에 없는 줄: {ast.unparse(n)}')

    def place(n, m):
        """rank(셈, n): 지난 n일 날마다의 셈한 값 가운데 오늘 값의 자리. 하루하루 다시 셈하지 않게 그 회사의 줄 묶음(S)에 적어 둔다"""
        for q in ast.walk(n):
            if isinstance(q, ast.Call) and getattr(q.func, 'id', '') in ('rank', 'q', 'ttm', 'yoy', 'f') or isinstance(q, ast.Name) and q.id in SCALAR.get(track, ()):
                raise Bad('rank 안에는 시세로 셈한 값만 넣고, rank를 겹치지 않는다')
        g, key = go(n), '#' + ast.unparse(n)

        def f(d):
            if d.i - m + 1 < 0:
                raise Missing
            memo, w = d.S.setdefault(key, {}), []
            for i in range(d.i - m + 1, d.i + 1):
                if i not in memo:
                    try:
                        memo[i] = g(Day(d.S, i))
                    except (Missing, ZeroDivisionError, ValueError, OverflowError):
                        memo[i] = None
                if memo[i] is None:
                    raise Missing
                w.append(memo[i])
            return (sum(x < w[-1] for x in w) + sum(x == w[-1] for x in w) / 2) / m
        return f

    def go(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return lambda d, v=float(n.value): v
        if isinstance(n, ast.Name):
            if n.id in SCALAR.get(track, ()):
                used.append(n.id)
                return lambda d, k=n.id: d.scalar[k]
            if n.id not in SERIES[track]:
                raise Bad(f'모르는 이름 {n.id}')
            s = series(n)
            return lambda d: d.win(s, 1)[0]
        if isinstance(n, ast.BinOp) and type(n.op) in BIN:
            a, b, f = go(n.left), go(n.right), BIN[type(n.op)]
            return lambda d: f(a(d), b(d))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            a = go(n.operand)
            return lambda d: -a(d)
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and type(n.ops[0]) in CMP:
            a, b, f = go(n.left), go(n.comparators[0]), CMP[type(n.ops[0])]
            return lambda d: float(f(a(d), b(d)))
        if isinstance(n, ast.BoolOp):
            g, f = [go(x) for x in n.values], all if isinstance(n.op, ast.And) else any
            return lambda d: float(f(x(d) for x in g))
        if isinstance(n, ast.IfExp):
            t, a, b = go(n.test), go(n.body), go(n.orelse)
            return lambda d: a(d) if t(d) else b(d)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
            k, A = n.func.id, n.args
            if k in FN:
                ns, _, f = FN[k]
                if len(A) != ns + 1:
                    raise Bad(f'{k}에는 줄 {ns}개와 날 수 하나')
                if k == 'rank' and not isinstance(A[0], ast.Name) and getattr(getattr(A[0], 'func', None), 'id', '') != 'rel':
                    return place(A[0], whole(A[1], 5, 'rank의 날 수'))
                s, m = [series(x) for x in A[:ns]], whole(A[ns], 0 if k == 'last' else 1 if k in ('ret', 'ma', 'hi', 'lo', 'path') else 5, k + '의 날 수')
                return lambda d: f(d, *s, m)
            if k in ('q', 'ttm', 'yoy') and track in ('stock', 'move'):
                if len(A) != 2 or not isinstance(A[0], ast.Constant) or A[0].value not in ITEMS:
                    raise Bad(f"{k}('항목', k) 꼴로. 항목은 {', '.join(ITEMS)}")
                f, name, m = _fund(k), A[0].value, whole(A[1], 0, '분기')
                used.append(name)
                return lambda d: f(d, name, m)
            if k == 'f' and track == 'record':
                if len(A) != 1 or not isinstance(A[0], ast.Constant) or not isinstance(A[0].value, str):
                    raise Bad("f('재료') 꼴로")
                used.append(A[0].value)
                name = A[0].value

                def pick(d):
                    x = d.field.get(name)
                    if x is None or isinstance(x, str):
                        raise Missing
                    return float(x)
                return pick
            if k in MATH:
                want, f = MATH[k]
                if len(A) != want:
                    raise Bad(f'{k}에는 값 {want}개')
                g = [go(x) for x in A]
                return lambda d: f(*(x(d) for x in g))
        raise Bad(f'쓸 수 없는 말: {ast.unparse(n)[:60]}')

    f = go(tree)
    if not used:
        raise Bad('자료를 하나도 보지 않는 식')

    def value(d):
        """그날의 값. 셈할 수 없으면 None"""
        try:
            x = f(d)
        except (Missing, ZeroDivisionError, ValueError, OverflowError, KeyError, TypeError):
            return None
        return float(x) if isinstance(x, (int, float)) and math.isfinite(x) else None
    value.used = sorted(set(used))
    return value


def align(days, other_days, values):
    """다른 줄의 값을 이 날짜 줄에 맞춘다. 그날 값이 없으면 닷새 안의 앞 값, 그것도 없으면 None"""
    out, j = [], bisect.bisect_right
    for d in days:
        k = j(other_days, d) - 1
        out.append(values[k] if k >= 0 and _gap(other_days[k], d) <= 7 else None)
    return out
