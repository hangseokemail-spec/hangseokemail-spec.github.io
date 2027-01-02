<!-- 일감 20270102-gem-formula-eval · gemini · 모델 agy:gemini-4-hydrogen-high · 2027-01-02T08:54:02+09:00 → 2027-01-02T09:02:25+09:00 · home-desktop-knu9eat -->
# 지표 식을 셈하는 부품

python
"""안전하고 빠른 일봉 주가 조건식 DSL."""

from __future__ import annotations

import ast
import datetime as dt
import functools
import keyword
import math
import re
from bisect import bisect_right
from typing import Any

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view


class Bad(ValueError):
    """잘못된 식이나 인자를 거절할 때 내는 오류."""


MAX_EXPR_LEN = 1500
MAX_AST_NODES = 400
MAX_LET = 12
MAX_PERIOD = 1260

SYMBOL_RE = re.compile(r"^[A-Z0-9^.=-]{1,15}$")
LET_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{0,23}$")

MARKET_ALIASES: dict[str, tuple[str, str]] = {
    "spy": ("ext", "SPY"),
    "vix": ("ext", "^VIX"),
    "vix3m": ("ext", "^VIX3M"),
    "tnx": ("ext", "^TNX"),
}

BUILTIN_NAMES: frozenset[str] = frozenset(
    {
        "o",
        "h",
        "l",
        "c",
        "v",
        "ret",
        "spy",
        "vix",
        "vix3m",
        "tnx",
        "sector",
        "dow",
        "month",
        "tdom",
        "tdleft",
        "er_ago",
        "er_jump",
    }
)

# (인자 규격 목록, 반환 참거짓 여부: 'bool' | 'num' | 'same0' | 'same1')
# 인자 규격: 'num', 'any'(숫자 또는 조건), 'cond', 'int1', 'int0', 'pos', 'sym'
FUNC_SPECS: dict[str, tuple[tuple[str, ...], str]] = {
    "ext": (("sym",), "num"),
    "fred": (("sym",), "num"),
    "lag": (("any", "int0"), "same0"),
    "chg": (("num", "int1"), "num"),
    "diff": (("num", "int1"), "num"),
    "sma": (("any", "int1"), "num"),
    "ema": (("any", "int1"), "num"),
    "wilder": (("any", "int1"), "num"),
    "std": (("any", "int1"), "num"),
    "maxn": (("num", "int1"), "num"),
    "minn": (("num", "int1"), "num"),
    "sumn": (("any", "int1"), "num"),
    "medn": (("num", "int1"), "num"),
    "rank": (("num", "int1"), "num"),
    "zs": (("num", "int1"), "num"),
    "corr": (("num", "num", "int1"), "num"),
    "beta": (("num", "num", "int1"), "num"),
    "slope": (("num", "int1"), "num"),
    "r2": (("num", "int1"), "num"),
    "skew": (("num", "int1"), "num"),
    "kurt": (("num", "int1"), "num"),
    "argmaxago": (("num", "int1"), "num"),
    "argminago": (("num", "int1"), "num"),
    "absn": (("num",), "num"),
    "log": (("num",), "num"),
    "sqrt": (("num",), "num"),
    "sign": (("num",), "num"),
    "maxof": (("num", "num"), "num"),
    "minof": (("num", "num"), "num"),
    "where": (("cond", "any", "any"), "same1"),
    "count": (("cond", "int1"), "num"),
    "anyin": (("cond", "int1"), "bool"),
    "allin": (("cond", "int1"), "bool"),
    "streak": (("cond",), "num"),
    "since": (("cond",), "num"),
    "valuewhen": (("cond", "any"), "same1"),
    "crossup": (("num", "num"), "bool"),
    "crossdn": (("num", "num"), "bool"),
    "rsi": (("num", "int1"), "num"),
    "atr": (("int1",), "num"),
    "tr": ((), "num"),
    "adx": (("int1",), "num"),
    "pdi": (("int1",), "num"),
    "mdi": (("int1",), "num"),
    "mfi": (("int1",), "num"),
    "stoch": (("int1",), "num"),
    "cci": (("int1",), "num"),
    "obv": ((), "num"),
    "bbpos": (("int1", "pos"), "num"),
    "bbwidth": (("int1", "pos"), "num"),
    "macd": (("int1", "int1"), "num"),
    "macdsig": (("int1", "int1", "int1"), "num"),
    "supertrend": (("int1", "pos"), "num"),
    "psar": (("pos", "pos"), "num"),
    "kama": (("num", "int1"), "num"),
    "vwap": (("int1",), "num"),
}

DOC = """[규칙]
- 식은 최대 1500자, 구문 마디는 400개까지 허용한다.
- 산술(+ - * / **), 비교(< <= > >= == !=, 연쇄 비교 포함), 논리(and, or, not), 상수(숫자, True, False)만 쓸 수 있다.
- 거듭제곱(**)의 지수는 -4 이상 4 이하 숫자 상수만 허용한다.
- 기간(n) 인자는 1 이상 1260 이하 정수 상수만 허용한다(lag만 0 이상 1260 이하).
- k와 psar의 인자는 양수 상수만 허용한다.
- let은 [["이름", "식"], ...] 형태로 12개까지 정의하며, 이름은 소문자로 시작하는 24자 이내 식별자여야 하고 기존 이름과 겹칠 수 없다.
- 빈 값(결측·0 나눗셈·무한대)이 재료에 있으면 결과도 빈 값이며, not/and/or 역시 한쪽이라도 비면 빈 값이다.
- 마지막 식의 결과는 반드시 참·거짓 조건이어야 하며, 최종적으로 1인 날만 True가 된다.

[기본 이름]
o: 당일 시가
h: 당일 고가
l: 당일 저가
c: 당일 종가
v: 당일 거래량
ret: 일간 수익률(c/lag(c,1)-1)
spy: market('ext','SPY') 종가
vix: market('ext','^VIX') 종가
vix3m: market('ext','^VIX3M') 종가
tnx: market('ext','^TNX') 종가
sector: 업종 ETF 종가(없으면 오류)
dow: 요일(월=0 .. 금=4)
month: 월(1 .. 12)
tdom: 해당 월의 거래일 순번(1부터 시작)
tdleft: 해당 월에 오늘 이후 남은 미국 증시 거래일 수(달력 기준)
er_ago: 가장 최근 실적 반응일 이후 지난 거래일 수(당일 0, 이전은 빈 값)
er_jump: 가장 최근 실적 반응일의 일간 수익률(종가/전일 종가-1)

[함수]
ext("기호"): 외부 시장 지수·ETF 시계열을 불러온다(기호는 대문자·숫자·^·.·=·- 조합 1~15자).
fred("기호"): FRED 거시 지표 시계열을 불러온다(기호 규칙은 ext와 같음).
lag(x, n): n거래일 전의 x 값(n은 0~1260).
chg(x, n): n거래일 전 대비 변화율(x/lag(x,n)-1).
diff(x, n): n거래일 전과의 차이(x-lag(x,n)).
sma(x, n): 최근 n일 단순이동평균.
ema(x, n): 최근 n일 지수이동평균(span=n, adjust=False, 앞 n-1일은 빈 값).
wilder(x, n): 와일더 평활 이동평균(alpha=1/n, 앞 n-1일은 빈 값).
std(x, n): 최근 n일 표본 표준편차.
maxn(x, n): 최근 n일 최댓값.
minn(x, n): 최근 n일 최솟값.
sumn(x, n): 최근 n일 합계.
medn(x, n): 최근 n일 중간값.
rank(x, n): 최근 n일 안에서 오늘 x 값의 백분위 순위(0~1).
zs(x, n): 최근 n일 Z-점수((x-sma(x,n))/std(x,n)).
corr(x, y, n): 최근 n일 x와 y의 피어슨 상관계수.
beta(x, y, n): 최근 n일 y에 대한 x의 회귀 기울기(cov(x,y)/var(y)).
slope(x, n): 최근 n일 선형회귀 직선의 하루당 기울기.
r2(x, n): 최근 n일 선형회귀 직선의 결정계수.
skew(x, n): 최근 n일 왜도.
kurt(x, n): 최근 n일 첨도.
argmaxago(x, n): 최근 n일 내 최고값이 며칠 전인지 반환(오늘이면 0).
argminago(x, n): 최근 n일 내 최저값이 며칠 전인지 반환(오늘이면 0).
absn(x): x의 절댓값.
log(x): x의 자연로그(0 이하는 빈 값).
sqrt(x): x의 제곱근(음수는 빈 값).
sign(x): x의 부호(양수 1, 0은 0, 음수 -1).
maxof(a, b): 같은 날 a와 b 중 큰 값(한쪽이 비면 빈 값).
minof(a, b): 같은 날 a와 b 중 작은 값(한쪽이 비면 빈 값).
where(cond, a, b): 조건 cond가 참이면 a, 거짓이면 b, 비면 빈 값.
count(cond, n): 최근 n일 동안 조건 cond가 참이었던 날 수.
anyin(cond, n): 최근 n일 중 하루라도 조건 cond가 참이었는지 여부.
allin(cond, n): 최근 n일 모두 조건 cond가 참이었는지 여부.
streak(cond): 오늘까지 연속으로 조건 cond가 참인 날 수.
since(cond): 마지막으로 조건 cond가 참이었던 날부터 지난 거래일 수(오늘 0, 없으면 빈 값).
valuewhen(cond, x): 마지막으로 조건 cond가 참이었던 날의 x 값.
crossup(x, y): 어제 x<=y이고 오늘 x>y인 상향 돌파 여부(숫자 상수 가능).
crossdn(x, y): 어제 x>=y이고 오늘 x<y인 하향 돌파 여부(숫자 상수 가능).
rsi(x, n): n일 와일더 RSI(0~100).
atr(n): n일 평균진폭(wilder(tr(), n)).
tr(): 당일 진폭(True Range).
adx(n): n일 평균방향성지수(ADX).
pdi(n): n일 상승방향지표(+DI).
mdi(n): n일 하락방향지표(-DI).
mfi(n): n일 자금흐름지수(MFI).
stoch(n): n일 스토캐스틱(%K).
cci(n): n일 상품채널지수(CCI).
obv(): 거래량균형지표(OBV).
bbpos(n, k): 볼린저밴드 내 위치((c-하단)/(상단-하단)).
bbwidth(n, k): 볼린저밴드 폭((상단-하단)/중심선).
macd(a, b): 단기 a일과 장기 b일 EMA 차이(ema(c,a)-ema(c,b)).
macdsig(a, b, s): macd(a,b)의 s일 EMA 시그널 선.
supertrend(n, k): ATR 기간 n, 배수 k인 슈퍼트렌드 선 값.
psar(step, max_step): 파라볼릭 SAR 값(보통 step=0.02, max_step=0.2).
kama(x, n): 카우프만 적응이동평균(효율비율 기간 n).
vwap(n): 최근 n일 거래량 가중 평균가격(대표가격 (h+l+c)/3 기준)."""


# ---------------------------------------------------------------------------
# 미국 증시 휴장일 달력 (모두 과거·당일 달력만으로 계산)
# ---------------------------------------------------------------------------

def _easter_sunday(year: int) -> dt.date:
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def _observed_standard(d: dt.date) -> dt.date:
    wd = d.weekday()
    if wd == 5:
        return d - dt.timedelta(days=1)
    if wd == 6:
        return d + dt.timedelta(days=1)
    return d


def _nth_weekday(year: int, month: int, weekday: int, nth: int) -> dt.date:
    first = dt.date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + dt.timedelta(days=offset + 7 * (nth - 1))


def _last_weekday(year: int, month: int, weekday: int) -> dt.date:
    if month == 12:
        last = dt.date(year, 12, 31)
    else:
        last = dt.date(year, month + 1, 1) - dt.timedelta(days=1)
    offset = (last.weekday() - weekday) % 7
    return last - dt.timedelta(days=offset)


@functools.lru_cache(maxsize=256)
def _us_market_holidays(year: int) -> frozenset[dt.date]:
    holidays: set[dt.date] = set()

    # 새해: 토요일이면 예외로 금요일에 쉬지 않음, 일요일이면 월요일
    nyd = dt.date(year, 1, 1)
    if nyd.weekday() == 6:
        holidays.add(dt.date(year, 1, 2))
    elif nyd.weekday() < 5:
        holidays.add(nyd)

    # 마틴 루터 킹(1월 셋째 월요일), 대통령의 날(2월 셋째 월요일)
    holidays.add(_nth_weekday(year, 1, 0, 3))
    holidays.add(_nth_weekday(year, 2, 0, 3))

    # 성금요일
    holidays.add(_easter_sunday(year) - dt.timedelta(days=2))

    # 현충일(5월 마지막 월요일)
    holidays.add(_last_weekday(year, 5, 0))

    # 준틴스(2022년부터)
    if year >= 2022:
        holidays.add(_observed_standard(dt.date(year, 6, 19)))

    # 독립기념일(7월 4일)
    holidays.add(_observed_standard(dt.date(year, 7, 4)))

    # 노동절(9월 첫째 월요일)
    holidays.add(_nth_weekday(year, 9, 0, 1))

    # 추수감사절(11월 넷째 목요일)
    holidays.add(_nth_weekday(year, 11, 3, 4))

    # 성탄(12월 25일)
    holidays.add(_observed_standard(dt.date(year, 12, 25)))

    return frozenset(holidays)


@functools.lru_cache(maxsize=4096)
def _month_trading_days(year: int, month: int) -> tuple[dt.date, ...]:
    holidays = _us_market_holidays(year)
    first = dt.date(year, month, 1)
    if month == 12:
        next_first = dt.date(year + 1, 1, 1)
    else:
        next_first = dt.date(year, month + 1, 1)
    days: list[dt.date] = []
    cur = first
    while cur < next_first:
        if cur.weekday() < 5 and cur not in holidays:
            days.append(cur)
        cur += dt.timedelta(days=1)
    return tuple(days)


_TD_START_DAY = (dt.date(1950, 1, 1) - dt.date(1970, 1, 1)).days
_TD_END_DAY = (dt.date(2100, 12, 31) - dt.date(1970, 1, 1)).days


@functools.lru_cache(maxsize=1)
def _tdleft_table() -> np.ndarray:
    size = _TD_END_DAY - _TD_START_DAY + 1
    table = np.empty(size, dtype=np.float64)
    pos = 0
    for year in range(1950, 2101):
        for month in range(1, 13):
            tdays = _month_trading_days(year, month)
            first = dt.date(year, month, 1)
            next_first = dt.date(year + 1, 1, 1) if month == 12 else dt.date(year, month + 1, 1)
            ndays = (next_first - first).days
            cur = first
            for _ in range(ndays):
                table[pos] = float(len(tdays) - bisect_right(tdays, cur))
                pos += 1
                cur += dt.timedelta(days=1)
    return table


def _compute_tdleft(idx: pd.DatetimeIndex) -> np.ndarray:
    n = len(idx)
    if n == 0:
        return np.empty(0, dtype=np.float64)
    if idx.tz is None:
        days = idx.to_numpy(dtype="datetime64[D]").astype(np.int64)
        if days.min() >= _TD_START_DAY and days.max() <= _TD_END_DAY:
            return _tdleft_table()[days - _TD_START_DAY].copy()
    out = np.empty(n, dtype=np.float64)
    for i, d in enumerate(idx.date):
        tdays = _month_trading_days(d.year, d.month)
        out[i] = float(len(tdays) - bisect_right(tdays, d))
    return out


# ---------------------------------------------------------------------------
# AST 검증 및 정적 검사 (eval / exec / compile 미사용)
# ---------------------------------------------------------------------------

def _extract_number_const(node: ast.AST) -> float | None:
    if isinstance(node, ast.Constant):
        val = node.value
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            return None
        fval = float(val)
        return fval if math.isfinite(fval) else None
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        inner = node.operand
        if isinstance(inner, ast.Constant):
            val = inner.value
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                return None
            fval = float(val)
            if not math.isfinite(fval):
                return None
            return -fval if isinstance(node.op, ast.USub) else fval
    return None


def _extract_int_const(node: ast.AST, lo: int, hi: int, fn_name: str) -> int:
    if isinstance(node, ast.Constant):
        val = node.value
        if type(val) is int and lo <= val <= hi:
            return val
    raise Bad(f"{fn_name}의 기간 인자는 {lo}~{hi} 정수 상수여야 한다")


def _extract_pos_const(node: ast.AST, fn_name: str) -> float:
    fval = _extract_number_const(node)
    if fval is None or fval <= 0.0:
        raise Bad(f"{fn_name}의 배수 인자는 0보다 큰 숫자 상수여야 한다")
    return fval


def _validate_ast(
    node: ast.AST,
    known_names: frozenset[str],
    name_is_bool: dict[str, bool],
    used_ext: set[tuple[str, str]],
) -> bool:
    """AST를 검증하며 반환값이 조건(bool)인지 여부를 돌려준다."""
    if isinstance(node, ast.Expression):
        return _validate_ast(node.body, known_names, name_is_bool, used_ext)

    if isinstance(node, ast.Constant):
        val = node.value
        if isinstance(val, bool):
            return True
        if isinstance(val, (int, float)):
            if not math.isfinite(float(val)):
                raise Bad("유한한 숫자 상수만 쓸 수 있다")
            return False
        if isinstance(val, str):
            raise Bad("문자열은 ext와 fred 인자로만 쓸 수 있다")
        raise Bad("허용되지 않은 상수 형태다")

    if isinstance(node, ast.Name):
        ident = node.id
        if ident not in known_names:
            raise Bad(f"알 수 없는 이름이다: {ident}")
        if ident in MARKET_ALIASES:
            used_ext.add(MARKET_ALIASES[ident])
        return name_is_bool.get(ident, False)

    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.Not):
            is_b = _validate_ast(node.operand, known_names, name_is_bool, used_ext)
            if not is_b:
                raise Bad("not 뒤에는 조건만 쓸 수 있다")
            return True
        if isinstance(node.op, (ast.UAdd, ast.USub)):
            is_b = _validate_ast(node.operand, known_names, name_is_bool, used_ext)
            if is_b:
                raise Bad("부호 연산은 숫자에만 쓸 수 있다")
            return False
        raise Bad("허용되지 않은 단항 연산자다")

    if isinstance(node, ast.BoolOp):
        if not isinstance(node.op, (ast.And, ast.Or)):
            raise Bad("허용되지 않은 논리 연산자다")
        for v in node.values:
            if not _validate_ast(v, known_names, name_is_bool, used_ext):
                raise Bad("and와 or에는 조건만 쓸 수 있다")
        return True

    if isinstance(node, ast.BinOp):
        if not isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
            raise Bad("허용되지 않은 산술 연산자다")
        left_b = _validate_ast(node.left, known_names, name_is_bool, used_ext)
        if isinstance(node.op, ast.Pow):
            if left_b:
                raise Bad("거듭제곱의 밑은 숫자여야 한다")
            exp_val = _extract_number_const(node.right)
            if exp_val is None or not (-4.0 <= exp_val <= 4.0):
                raise Bad("거듭제곱 지수는 -4~4 숫자 상수만 쓸 수 있다")
            return False
        _validate_ast(node.right, known_names, name_is_bool, used_ext)
        return False

    if isinstance(node, ast.Compare):
        types = [_validate_ast(node.left, known_names, name_is_bool, used_ext)]
        for comp in node.comparators:
            types.append(_validate_ast(comp, known_names, name_is_bool, used_ext))
        has_order = False
        for op in node.ops:
            if isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
                has_order = True
            elif not isinstance(op, (ast.Eq, ast.NotEq)):
                raise Bad("허용되지 않은 비교 연산자다")
        if has_order:
            if any(types):
                raise Bad("크기 비교는 숫자끼리만 가능하다")
        else:
            for i in range(len(node.ops)):
                if types[i] != types[i + 1]:
                    raise Bad("같은 종류끼리만 비교할 수 있다")
        return True

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise Bad("속성 호출이나 동적 호출은 쓸 수 없다")
        if node.keywords:
            raise Bad("키워드 인자는 쓸 수 없다")
        for arg in node.args:
            if isinstance(arg, ast.Starred):
                raise Bad("별표(*) 인자는 쓸 수 없다")
        fn_name = node.func.id
        if fn_name not in FUNC_SPECS:
            raise Bad(f"허용되지 않은 함수다: {fn_name}")

        arg_specs, ret_kind = FUNC_SPECS[fn_name]
        if len(node.args) != len(arg_specs):
            raise Bad(f"{fn_name} 함수는 인자 {len(arg_specs)}개가 필요하다")

        arg_is_bool: list[bool] = []
        for arg_node, spec in zip(node.args, arg_specs):
            if spec == "sym":
                if not isinstance(arg_node, ast.Constant) or type(arg_node.value) is not str:
                    raise Bad(f"{fn_name} 인자는 문자열 상수여야 한다")
                sym = arg_node.value
                if not SYMBOL_RE.fullmatch(sym):
                    raise Bad(f"{fn_name} 기호 형식이 맞지 않는다: {sym}")
                used_ext.add((fn_name, sym))
                arg_is_bool.append(False)
            elif spec == "int0":
                _extract_int_const(arg_node, 0, MAX_PERIOD, fn_name)
                arg_is_bool.append(False)
            elif spec == "int1":
                _extract_int_const(arg_node, 1, MAX_PERIOD, fn_name)
                arg_is_bool.append(False)
            elif spec == "pos":
                _extract_pos_const(arg_node, fn_name)
                arg_is_bool.append(False)
            elif spec == "cond":
                is_b = _validate_ast(arg_node, known_names, name_is_bool, used_ext)
                if not is_b:
                    raise Bad(f"{fn_name}의 조건 인자는 참·거짓 식이어야 한다")
                arg_is_bool.append(True)
            elif spec == "num":
                is_b = _validate_ast(arg_node, known_names, name_is_bool, used_ext)
                if is_b:
                    raise Bad(f"{fn_name}의 숫자 인자에는 숫자 식을 넣어야 한다")
                arg_is_bool.append(False)
            elif spec == "any":
                is_b = _validate_ast(arg_node, known_names, name_is_bool, used_ext)
                arg_is_bool.append(is_b)
            else:
                raise Bad("알 수 없는 인자 규격이다")

        if fn_name == "where":
            if arg_is_bool[1] != arg_is_bool[2]:
                raise Bad("where의 두 갈래는 모두 숫자이거나 모두 조건이어야 한다")

        if ret_kind == "bool":
            return True
        if ret_kind == "num":
            return False
        if ret_kind == "same0":
            return arg_is_bool[0]
        if ret_kind == "same1":
            return arg_is_bool[1]
        raise Bad("알 수 없는 반환 규격이다")

    raise Bad(f"허용되지 않은 구문이다: {type(node).__name__}")


def _parse_single(text: str) -> ast.Expression:
    if not isinstance(text, str):
        raise Bad("식은 문자열이어야 한다")
    if not text.strip():
        raise Bad("빈 식은 쓸 수 없다")
    if len(text) > MAX_EXPR_LEN:
        raise Bad(f"식 하나는 {MAX_EXPR_LEN}자를 넘을 수 없다")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise Bad(f"식 문법이 잘못됐다: {exc.msg}") from exc
    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        raise Bad(f"식의 마디가 {MAX_AST_NODES}개를 넘는다")
    return tree


@functools.lru_cache(maxsize=2048)
def _compile_cached(
    expr: str, let_tuple: tuple[tuple[str, str], ...]
) -> tuple[tuple[tuple[str, ast.Expression, bool], ...], ast.Expression, bool, frozenset[tuple[str, str]]]:
    reserved = BUILTIN_NAMES | frozenset(FUNC_SPECS) | frozenset({"True", "False", "None"})
    known = set(BUILTIN_NAMES)
    name_is_bool: dict[str, bool] = {}
    used_ext: set[tuple[str, str]] = set()
    parsed_lets: list[tuple[str, ast.Expression, bool]] = []

    for name, rhs in let_tuple:
        if not LET_NAME_RE.fullmatch(name) or keyword.iskeyword(name):
            raise Bad(f"let 이름 형식이 잘못됐다: {name}")
        if name in reserved or name in known:
            raise Bad(f"이미 있는 이름과 겹친다: {name}")
        tree = _parse_single(rhs)
        is_b = _validate_ast(tree, frozenset(known), name_is_bool, used_ext)
        known.add(name)
        name_is_bool[name] = is_b
        parsed_lets.append((name, tree, is_b))

    main_tree = _parse_single(expr)
    main_is_bool = _validate_ast(main_tree, frozenset(known), name_is_bool, used_ext)
    return tuple(parsed_lets), main_tree, main_is_bool, frozenset(used_ext)


def _compile_program(
    expr: str, let: list[list[str]] | None
) -> tuple[tuple[tuple[str, ast.Expression, bool], ...], ast.Expression, bool, frozenset[tuple[str, str]]]:
    if not isinstance(expr, str):
        raise Bad("식은 문자열이어야 한다")
    if let is None:
        let_items: list[Any] = []
    elif isinstance(let, (list, tuple)):
        let_items = list(let)
    else:
        raise Bad("let은 목록이어야 한다")

    if len(let_items) > MAX_LET:
        raise Bad(f"let 정의는 {MAX_LET}개까지 허용된다")

    normalized: list[tuple[str, str]] = []
    for entry in let_items:
        if not isinstance(entry, (list, tuple)) or len(entry) != 2:
            raise Bad("let 항목은 [이름, 식] 두 칸이어야 한다")
        name, rhs = entry
        if not isinstance(name, str) or not isinstance(rhs, str):
            raise Bad("let 이름과 식은 모두 문자열이어야 한다")
        normalized.append((name, rhs))

    return _compile_cached(expr, tuple(normalized))


def used(expr: str, let: list[list[str]] | None = None) -> set[tuple[str, str]]:
    """식을 계산하지 않고 AST만 읽어 쓰인 ('ext', 기호), ('fred', 기호) 집합을 돌려준다."""
    _, _, _, used_ext = _compile_program(expr, let)
    return set(used_ext)


# ---------------------------------------------------------------------------
# 고속 벡터 연산 커널
# ---------------------------------------------------------------------------

def _sanitize(arr: np.ndarray) -> np.ndarray:
    if arr.dtype != np.float64:
        arr = arr.astype(np.float64, copy=False)
    return np.where(np.isfinite(arr), arr, np.nan)


def _lag(arr: np.ndarray, n: int) -> np.ndarray:
    if n == 0:
        return arr
    m = len(arr)
    out = np.empty(m, dtype=np.float64)
    if n >= m:
        out.fill(np.nan)
        return out
    out[:n] = np.nan
    out[n:] = arr[:-n]
    return out


def _sma(arr: np.ndarray, n: int) -> np.ndarray:
    if n == 1:
        return arr.copy()
    m = len(arr)
    if m < n:
        return np.full(m, np.nan, dtype=np.float64)
    w = sliding_window_view(arr, n)
    out = np.empty(m, dtype=np.float64)
    out[: n - 1] = np.nan
    out[n - 1 :] = w.mean(axis=1)
    return _sanitize(out)


def _sumn(arr: np.ndarray, n: int) -> np.ndarray:
    if n == 1:
        return arr.copy()
    m = len(arr)
    if m < n:
        return np.full(m, np.nan, dtype=np.float64)
    w = sliding_window_view(arr, n)
    out = np.empty(m, dtype=np.float64)
    out[: n - 1] = np.nan
    out[n - 1 :] = w.sum(axis=1)
    return _sanitize(out)


def _maxn(arr: np.ndarray, n: int) -> np.ndarray:
    if n == 1:
        return arr.copy()
    m = len(arr)
    if m < n:
        return np.full(m, np.nan, dtype=np.float64)
    w = sliding_window_view(arr, n)
    out = np.empty(m, dtype=np.float64)
    out[: n - 1] = np.nan
    out[n - 1 :] = w.max(axis=1)
    return _sanitize(out)


def _minn(arr: np.ndarray, n: int) -> np.ndarray:
    if n == 1:
        return arr.copy()
    m = len(arr)
    if m < n:
        return np.full(m, np.nan, dtype=np.float64)
    w = sliding_window_view(arr, n)
    out = np.empty(m, dtype=np.float64)
    out[: n - 1] = np.nan
    out[n - 1 :] = w.min(axis=1)
    return _sanitize(out)


def _ema(arr: np.ndarray, n: int) -> np.ndarray:
    res = pd.Series(arr).ewm(span=n, adjust=False, min_periods=n).mean().to_numpy(dtype=np.float64)
    return _sanitize(res)


def _wilder(arr: np.ndarray, n: int) -> np.ndarray:
    res = pd.Series(arr).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().to_numpy(dtype=np.float64)
    return _sanitize(res)


def _std(arr: np.ndarray, n: int) -> np.ndarray:
    if n <= 1 or len(arr) < n:
        return np.full(len(arr), np.nan, dtype=np.float64)
    res = pd.Series(arr).rolling(n, min_periods=n).std(ddof=1).to_numpy(dtype=np.float64)
    return _sanitize(res)


def _medn(arr: np.ndarray, n: int) -> np.ndarray:
    if len(arr) < n:
        return np.full(len(arr), np.nan, dtype=np.float64)
    res = pd.Series(arr).rolling(n, min_periods=n).median().to_numpy(dtype=np.float64)
    return _sanitize(res)


def _rank(arr: np.ndarray, n: int) -> np.ndarray:
    if len(arr) < n:
        return np.full(len(arr), np.nan, dtype=np.float64)
    res = pd.Series(arr).rolling(n, min_periods=n).rank(pct=True).to_numpy(dtype=np.float64)
    return _sanitize(res)


def _corr(x: np.ndarray, y: np.ndarray, n: int) -> np.ndarray:
    if n <= 1 or len(x) < n:
        return np.full(len(x), np.nan, dtype=np.float64)
    res = pd.Series(x).rolling(n, min_periods=n).corr(pd.Series(y)).to_numpy(dtype=np.float64)
    return _sanitize(res)


def _beta(x: np.ndarray, y: np.ndarray, n: int) -> np.ndarray:
    if n <= 1 or len(x) < n:
        return np.full(len(x), np.nan, dtype=np.float64)
    sx = pd.Series(x)
    sy = pd.Series(y)
    cov_xy = sx.rolling(n, min_periods=n).cov(sy).to_numpy(dtype=np.float64)
    var_y = sy.rolling(n, min_periods=n).var(ddof=1).to_numpy(dtype=np.float64)
    with np.errstate(all="ignore"):
        out = np.where(var_y == 0.0, np.nan, cov_xy / var_y)
    return _sanitize(out)


def _slope_r2(arr: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    m = len(arr)
    if n <= 1 or m < n:
        nan_arr = np.full(m, np.nan, dtype=np.float64)
        return nan_arr, nan_arr.copy()
    w = sliding_window_view(arr, n)
    t = np.arange(n, dtype=np.float64) - 0.5 * (n - 1)
    sum_t2 = n * (n * n - 1.0) / 12.0
    slope_tail = (w @ t) / sum_t2
    mean = w.mean(axis=1)
    with np.errstate(all="ignore"):
        ss_tot = np.sum((w - mean[:, None]) ** 2, axis=1)
        ss_reg = (slope_tail ** 2) * sum_t2
        r2_tail = np.where(ss_tot == 0.0, np.nan, np.clip(ss_reg / ss_tot, 0.0, 1.0))
    slope = np.empty(m, dtype=np.float64)
    r2 = np.empty(m, dtype=np.float64)
    slope[: n - 1] = np.nan
    r2[: n - 1] = np.nan
    slope[n - 1 :] = slope_tail
    r2[n - 1 :] = r2_tail
    return _sanitize(slope), _sanitize(r2)


def _skew(arr: np.ndarray, n: int) -> np.ndarray:
    if n < 3 or len(arr) < n:
        return np.full(len(arr), np.nan, dtype=np.float64)
    res = pd.Series(arr).rolling(n, min_periods=n).skew().to_numpy(dtype=np.float64)
    return _sanitize(res)


def _kurt(arr: np.ndarray, n: int) -> np.ndarray:
    if n < 4 or len(arr) < n:
        return np.full(len(arr), np.nan, dtype=np.float64)
    res = pd.Series(arr).rolling(n, min_periods=n).kurt().to_numpy(dtype=np.float64)
    return _sanitize(res)


def _argextreme_ago(arr: np.ndarray, n: int, find_max: bool) -> np.ndarray:
    m = len(arr)
    if m < n:
        return np.full(m, np.nan, dtype=np.float64)
    w_rev = sliding_window_view(arr, n)[:, ::-1]
    has_nan = np.isnan(w_rev).any(axis=1)
    safe = np.where(has_nan[:, None], 0.0, w_rev)
    idx = np.argmax(safe, axis=1) if find_max else np.argmin(safe, axis=1)
    tail = np.where(has_nan, np.nan, idx.astype(np.float64))
    out = np.empty(m, dtype=np.float64)
    out[: n - 1] = np.nan
    out[n - 1 :] = tail
    return out


def _cci(tp: np.ndarray, n: int) -> np.ndarray:
    m = len(tp)
    if m < n:
        return np.full(m, np.nan, dtype=np.float64)
    w = sliding_window_view(tp, n)
    ma = w.mean(axis=1)
    md = np.abs(w - ma[:, None]).mean(axis=1)
    with np.errstate(all="ignore"):
        tail = (tp[n - 1 :] - ma) / (0.015 * md)
    out = np.empty(m, dtype=np.float64)
    out[: n - 1] = np.nan
    out[n - 1 :] = tail
    return _sanitize(out)


def _supertrend(h: np.ndarray, l: np.ndarray, c: np.ndarray, atr_arr: np.ndarray, k: float) -> np.ndarray:
    m = len(c)
    out = np.full(m, np.nan, dtype=np.float64)
    hl2 = 0.5 * (h + l)
    valid = np.isfinite(atr_arr) & np.isfinite(hl2) & np.isfinite(c)
    if not valid.any():
        return out
    i0 = int(np.argmax(valid))
    basic_upper = hl2 + k * atr_arr
    basic_lower = hl2 - k * atr_arr
    fu = float(basic_upper[i0])
    fl = float(basic_lower[i0])
    c0 = float(c[i0])
    if c0 > fu:
        trend = 1
    elif c0 < fl:
        trend = -1
    else:
        trend = 1 if c0 >= float(hl2[i0]) else -1
    out[i0] = fl if trend == 1 else fu

    for i in range(i0 + 1, m):
        bu = float(basic_upper[i])
        bl = float(basic_lower[i])
        ci = float(c[i])
        c_prev = float(c[i - 1])
        if not (math.isfinite(bu) and math.isfinite(bl) and math.isfinite(ci)):
            out[i] = np.nan
            continue
        if bu < fu or c_prev > fu:
            fu = bu
        if bl > fl or c_prev < fl:
            fl = bl
        if trend == 1:
            if ci < fl:
                trend = -1
                out[i] = fu
            else:
                out[i] = fl
        else:
            if ci > fu:
                trend = 1
                out[i] = fl
            else:
                out[i] = fu
    return out


def _psar(h: np.ndarray, l: np.ndarray, c: np.ndarray, step: float, max_step: float) -> np.ndarray:
    m = len(c)
    out = np.full(m, np.nan, dtype=np.float64)
    if m < 2:
        return out
    init_af = step if step < max_step else max_step
    bull = bool(c[1] >= c[0])
    sar = float(l[0] if bull else h[0])
    ep = float(h[1] if bull else l[1])
    af = init_af
    out[1] = sar

    for i in range(2, m):
        sar_cand = sar + af * (ep - sar)
        hi = float(h[i])
        li = float(l[i])
        if bull:
            low_cap = float(l[i - 1]) if l[i - 1] < l[i - 2] else float(l[i - 2])
            if sar_cand > low_cap:
                sar_cand = low_cap
            if li < sar_cand:
                bull = False
                sar = ep
                ep = li
                af = init_af
            else:
                sar = sar_cand
                if hi > ep:
                    ep = hi
                    af = af + step
                    if af > max_step:
                        af = max_step
        else:
            high_cap = float(h[i - 1]) if h[i - 1] > h[i - 2] else float(h[i - 2])
            if sar_cand < high_cap:
                sar_cand = high_cap
            if hi > sar_cand:
                bull = True
                sar = ep
                ep = hi
                af = init_af
            else:
                sar = sar_cand
                if li < ep:
                    ep = li
                    af = af + step
                    if af > max_step:
                        af = max_step
        out[i] = sar
    return _sanitize(out)


def _kama(x: np.ndarray, n: int) -> np.ndarray:
    m = len(x)
    out = np.full(m, np.nan, dtype=np.float64)
    if m <= n:
        return out
    fast_sc = 2.0 / 3.0
    slow_sc = 2.0 / 31.0
    change = np.abs(x - _lag(x, n))
    vol = _sumn(np.abs(x - _lag(x, 1)), n)
    with np.errstate(all="ignore"):
        er = np.where(np.isnan(change) | np.isnan(vol), np.nan, np.where(vol == 0.0, 0.0, change / vol))
        sc = (er * (fast_sc - slow_sc) + slow_sc) ** 2

    prev = math.nan
    for i in range(n, m):
        sci = float(sc[i])
        xi = float(x[i])
        if not (math.isfinite(sci) and math.isfinite(xi)):
            prev = math.nan
            continue
        if not math.isfinite(prev):
            x_prev = float(x[i - 1])
            seed = x_prev if math.isfinite(x_prev) else xi
            prev = seed + sci * (xi - seed)
        else:
            prev = prev + sci * (xi - prev)
        out[i] = prev
    return out


# ---------------------------------------------------------------------------
# 실행기
# ---------------------------------------------------------------------------

class _Runner:
    def __init__(self, env: dict[str, Any]) -> None:
        if not isinstance(env, dict):
            raise Bad("env는 사전이어야 한다")
        for key in ("o", "h", "l", "c", "v"):
            if key not in env or not isinstance(env[key], pd.Series):
                raise Bad(f"env에 {key} Series가 있어야 한다")

        base_idx = env["c"].index
        if not isinstance(base_idx, pd.DatetimeIndex):
            try:
                base_idx = pd.DatetimeIndex(base_idx)
            except Exception as exc:
                raise Bad("주식의 날짜 색인이 올바르지 않다") from exc

        for key in ("o", "h", "l", "c", "v"):
            if not env[key].index.equals(env["c"].index):
                raise Bad("o, h, l, c, v의 날짜 색인이 서로 같아야 한다")

        self.index = base_idx
        self.length = len(base_idx)
        self.env = env
        self.names: dict[str, np.ndarray] = {
            key: _sanitize(env[key].to_numpy(dtype=np.float64, copy=False))
            for key in ("o", "h", "l", "c", "v")
        }
        self.market_cache: dict[tuple[str, str], np.ndarray] = {}
        self.fn_cache: dict[tuple[Any, ...], np.ndarray] = {}
        self._keepalive: list[np.ndarray] = list(self.names.values())

    def _keep(self, arr: np.ndarray) -> np.ndarray:
        self._keepalive.append(arr)
        return arr

    def _align_series(self, s: pd.Series, label: str) -> np.ndarray:
        if not isinstance(s, pd.Series):
            raise Bad(f"{label} 자료는 pandas Series여야 한다")
        if s.index.equals(self.env["c"].index):
            arr = s.to_numpy(dtype=np.float64, copy=False)
        else:
            arr = s.reindex(self.env["c"].index).to_numpy(dtype=np.float64, copy=False)
        return self._keep(_sanitize(arr))

    def _get_market(self, kind: str, symbol: str) -> np.ndarray:
        key = (kind, symbol)
        cached = self.market_cache.get(key)
        if cached is not None:
            return cached
        mfn = self.env.get("market")
        if not callable(mfn):
            raise Bad("env에 market 함수가 없다")
        series = mfn(kind, symbol)
        if series is None:
            raise Bad(f"외부 자료를 찾을 수 없다: {kind}({symbol})")
        arr = self._align_series(series, f"{kind}({symbol})")
        self.market_cache[key] = arr
        return arr

    def _get_name(self, name: str) -> np.ndarray:
        if name in self.names:
            return self.names[name]

        if name in MARKET_ALIASES:
            kind, sym = MARKET_ALIASES[name]
            arr = self._get_market(kind, sym)
            self.names[name] = arr
            return arr

        if name == "sector":
            sec = self.env.get("sector")
            if sec is None:
                raise Bad("업종 자료 없음")
            arr = self._align_series(sec, "sector")
            self.names[name] = arr
            return arr

        if name == "ret":
            c = self.names["c"]
            with np.errstate(all="ignore"):
                arr = _sanitize(c / _lag(c, 1) - 1.0)
            self.names[name] = self._keep(arr)
            return arr

        if name == "dow":
            arr = self.index.day_of_week.to_numpy(dtype=np.float64)
            self.names[name] = self._keep(arr)
            return arr

        if name == "month":
            arr = self.index.month.to_numpy(dtype=np.float64)
            self.names[name] = self._keep(arr)
            return arr

        if name == "tdom":
            s = pd.Series(np.ones(self.length, dtype=np.float64), index=self.index)
            arr = (s.groupby([self.index.year, self.index.month]).cumcount() + 1).to_numpy(dtype=np.float64)
            self.names[name] = self._keep(arr)
            return arr

        if name == "tdleft":
            arr = _compute_tdleft(self.index)
            self.names[name] = self._keep(arr)
            return arr

        if name in ("er_ago", "er_jump"):
            self._compute_er()
            return self.names[name]

        raise Bad(f"알 수 없는 이름이다: {name}")

    def _compute_er(self) -> None:
        er_raw = self.env.get("er")
        if er_raw is None:
            nan_arr = self._keep(np.full(self.length, np.nan, dtype=np.float64))
            self.names["er_ago"] = nan_arr
            self.names["er_jump"] = nan_arr
            return
        if not isinstance(er_raw, pd.Series):
            raise Bad("er은 bool Series 또는 None이어야 한다")
        if er_raw.index.equals(self.env["c"].index):
            er_bool = er_raw.fillna(False).to_numpy(dtype=bool)
        else:
            er_bool = er_raw.reindex(self.env["c"].index).fillna(False).to_numpy(dtype=bool)

        idx = np.arange(self.length, dtype=np.float64)
        last_pos = np.maximum.accumulate(np.where(er_bool, np.arange(self.length), -1))
        has_er = last_pos >= 0
        er_ago = np.where(has_er, idx - last_pos, np.nan)
        ret = self._get_name("ret")
        safe_pos = np.where(has_er, last_pos, 0)
        er_jump = np.where(has_er, ret[safe_pos], np.nan)
        self.names["er_ago"] = self._keep(er_ago)
        self.names["er_jump"] = self._keep(er_jump)

    def _tri_not(self, a: np.ndarray) -> np.ndarray:
        return np.where(np.isnan(a), np.nan, np.where(a == 1.0, 0.0, 1.0))

    def _tri_and(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        valid = (~np.isnan(a)) & (~np.isnan(b))
        return np.where(valid, ((a == 1.0) & (b == 1.0)).astype(np.float64), np.nan)

    def _tri_or(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        valid = (~np.isnan(a)) & (~np.isnan(b))
        return np.where(valid, ((a == 1.0) | (b == 1.0)).astype(np.float64), np.nan)

    def _cmp_pair(self, op: ast.cmpop, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        valid = (~np.isnan(a)) & (~np.isnan(b))
        with np.errstate(all="ignore"):
            if isinstance(op, ast.Lt):
                res = a < b
            elif isinstance(op, ast.LtE):
                res = a <= b
            elif isinstance(op, ast.Gt):
                res = a > b
            elif isinstance(op, ast.GtE):
                res = a >= b
            elif isinstance(op, ast.Eq):
                res = a == b
            elif isinstance(op, ast.NotEq):
                res = a != b
            else:
                raise Bad("허용되지 않은 비교 연산자다")
        return np.where(valid, res.astype(np.float64), np.nan)

    def _call(self, fn: str, raw_args: list[ast.AST]) -> np.ndarray:
        if fn in ("ext", "fred"):
            sym = raw_args[0].value  # type: ignore[attr-defined]
            return self._get_market(fn, sym)

        arg_specs, _ = FUNC_SPECS[fn]
        eval_vals: list[Any] = []
        cache_key_parts: list[Any] = [fn]

        for arg_node, spec in zip(raw_args, arg_specs):
            if spec == "int0":
                v = _extract_int_const(arg_node, 0, MAX_PERIOD, fn)
                eval_vals.append(v)
                cache_key_parts.append(("i", v))
            elif spec == "int1":
                v = _extract_int_const(arg_node, 1, MAX_PERIOD, fn)
                eval_vals.append(v)
                cache_key_parts.append(("i", v))
            elif spec == "pos":
                v = _extract_pos_const(arg_node, fn)
                eval_vals.append(v)
                cache_key_parts.append(("f", v))
            else:
                arr = self.eval(arg_node)
                eval_vals.append(arr)
                cache_key_parts.append(("a", id(arr)))

        ckey = tuple(cache_key_parts)
        cached = self.fn_cache.get(ckey)
        if cached is not None:
            return cached

        res = self._compute_func(fn, eval_vals)
        res = self._keep(_sanitize(res))
        self.fn_cache[ckey] = res
        return res

    def _compute_func(self, fn: str, args: list[Any]) -> np.ndarray:
        if fn == "lag":
            return _lag(args[0], args[1])
        if fn == "chg":
            x, n = args
            with np.errstate(all="ignore"):
                return x / _lag(x, n) - 1.0
        if fn == "diff":
            x, n = args
            with np.errstate(all="ignore"):
                return x - _lag(x, n)
        if fn == "sma":
            return _sma(args[0], args[1])
        if fn == "ema":
            return _ema(args[0], args[1])
        if fn == "wilder":
            return _wilder(args[0], args[1])
        if fn == "std":
            return _std(args[0], args[1])
        if fn == "maxn":
            return _maxn(args[0], args[1])
        if fn == "minn":
            return _minn(args[0], args[1])
        if fn == "sumn":
            return _sumn(args[0], args[1])
        if fn == "medn":
            return _medn(args[0], args[1])
        if fn == "rank":
            return _rank(args[0], args[1])
        if fn == "zs":
            x, n = args
            ma = self._call_cached("sma", x, n)
            sd = self._call_cached("std", x, n)
            with np.errstate(all="ignore"):
                return np.where(sd == 0.0, np.nan, (x - ma) / sd)
        if fn == "corr":
            return _corr(args[0], args[1], args[2])
        if fn == "beta":
            return _beta(args[0], args[1], args[2])
        if fn == "slope":
            slope, _ = self._slope_r2_cached(args[0], args[1])
            return slope
        if fn == "r2":
            _, r2 = self._slope_r2_cached(args[0], args[1])
            return r2
        if fn == "skew":
            return _skew(args[0], args[1])
        if fn == "kurt":
            return _kurt(args[0], args[1])
        if fn == "argmaxago":
            return _argextreme_ago(args[0], args[1], True)
        if fn == "argminago":
            return _argextreme_ago(args[0], args[1], False)
        if fn == "absn":
            return np.abs(args[0])
        if fn == "log":
            with np.errstate(all="ignore"):
                return np.log(args[0])
        if fn == "sqrt":
            with np.errstate(all="ignore"):
                return np.sqrt(args[0])
        if fn == "sign":
            return np.sign(args[0])
        if fn == "maxof":
            return np.maximum(args[0], args[1])
        if fn == "minof":
            return np.minimum(args[0], args[1])
        if fn == "where":
            cond, a, b = args
            return np.where(np.isnan(cond), np.nan, np.where(cond == 1.0, a, b))
        if fn == "count":
            cond, n = args
            return _sumn(cond, n)
        if fn == "anyin":
            cond, n = args
            cnt = _sumn(cond, n)
            return np.where(np.isnan(cnt), np.nan, (cnt >= 1.0).astype(np.float64))
        if fn == "allin":
            cond, n = args
            cnt = _sumn(cond, n)
            return np.where(np.isnan(cnt), np.nan, (cnt == float(n)).astype(np.float64))
        if fn == "streak":
            cond = args[0]
            m = self.length
            idx = np.arange(m)
            reset = cond != 1.0
            last_reset = np.maximum.accumulate(np.where(reset, idx, -1))
            return np.where(np.isnan(cond), np.nan, (idx - last_reset).astype(np.float64))
        if fn == "since":
            cond = args[0]
            m = self.length
            idx = np.arange(m)
            last_on = np.maximum.accumulate(np.where(cond == 1.0, idx, -1))
            valid = (last_on >= 0) & (~np.isnan(cond))
            return np.where(valid, (idx - last_on).astype(np.float64), np.nan)
        if fn == "valuewhen":
            cond, x = args
            m = self.length
            idx = np.arange(m)
            last_on = np.maximum.accumulate(np.where(cond == 1.0, idx, -1))
            valid = (last_on >= 0) & (~np.isnan(cond))
            safe_idx = np.maximum(last_on, 0)
            return np.where(valid, x[safe_idx], np.nan)
        if fn == "crossup":
            x, y = args
            px = _lag(x, 1)
            py = _lag(y, 1)
            valid = (~np.isnan(x)) & (~np.isnan(y)) & (~np.isnan(px)) & (~np.isnan(py))
            with np.errstate(all="ignore"):
                res = (px <= py) & (x > y)
            return np.where(valid, res.astype(np.float64), np.nan)
        if fn == "crossdn":
            x, y = args
            px = _lag(x, 1)
            py = _lag(y, 1)
            valid = (~np.isnan(x)) & (~np.isnan(y)) & (~np.isnan(px)) & (~np.isnan(py))
            with np.errstate(all="ignore"):
                res = (px >= py) & (x < y)
            return np.where(valid, res.astype(np.float64), np.nan)
        if fn == "rsi":
            x, n = args
            d = x - _lag(x, 1)
            nan_d = np.isnan(d)
            gain = np.where(nan_d, np.nan, np.maximum(d, 0.0))
            loss = np.where(nan_d, np.nan, np.maximum(-d, 0.0))
            ag = _wilder(gain, n)
            al = _wilder(loss, n)
            denom = ag + al
            with np.errstate(all="ignore"):
                return np.where(np.isnan(denom), np.nan, np.where(denom == 0.0, 50.0, 100.0 * ag / denom))
        if fn == "tr":
            h = self.names["h"]
            l = self.names["l"]
            pc = _lag(self.names["c"], 1)
            return np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
        if fn == "atr":
            n = args[0]
            tr_val = self._call("tr", [])
            return _wilder(tr_val, n)
        if fn in ("pdi", "mdi", "adx"):
            n = args[0]
            pdi, mdi, adx = self._dmi_cached(n)
            if fn == "pdi":
                return pdi
            if fn == "mdi":
                return mdi
            return adx
        if fn == "mfi":
            n = args[0]
            tp = (self.names["h"] + self.names["l"] + self.names["c"]) / 3.0
            rmf = tp * self.names["v"]
            d = tp - _lag(tp, 1)
            nan_d = np.isnan(d)
            pos = np.where(nan_d, np.nan, np.where(d > 0.0, rmf, 0.0))
            neg = np.where(nan_d, np.nan, np.where(d < 0.0, rmf, 0.0))
            ps = _sumn(pos, n)
            ns = _sumn(neg, n)
            denom = ps + ns
            with np.errstate(all="ignore"):
                return np.where(np.isnan(denom), np.nan, np.where(denom == 0.0, 50.0, 100.0 * ps / denom))
        if fn == "stoch":
            n = args[0]
            c = self.names["c"]
            ll = self._call_cached("minn", self.names["l"], n)
            hh = self._call_cached("maxn", self.names["h"], n)
            with np.errstate(all="ignore"):
                return 100.0 * (c - ll) / (hh - ll)
        if fn == "cci":
            n = args[0]
            tp = (self.names["h"] + self.names["l"] + self.names["c"]) / 3.0
            return _cci(tp, n)
        if fn == "obv":
            c = self.names["c"]
            v = self.names["v"]
            d = c - _lag(c, 1)
            step = np.where(np.isnan(d), 0.0, np.sign(d) * v)
            return np.cumsum(step)
        if fn == "bbpos":
            n, k = args
            c = self.names["c"]
            ma = self._call_cached("sma", c, n)
            sd = self._call_cached("std", c, n)
            lower = ma - k * sd
            upper = ma + k * sd
            with np.errstate(all="ignore"):
                return (c - lower) / (upper - lower)
        if fn == "bbwidth":
            n, k = args
            c = self.names["c"]
            ma = self._call_cached("sma", c, n)
            sd = self._call_cached("std", c, n)
            with np.errstate(all="ignore"):
                return (2.0 * k * sd) / ma
        if fn == "macd":
            a, b = args
            c = self.names["c"]
            return self._call_cached("ema", c, a) - self._call_cached("ema", c, b)
        if fn == "macdsig":
            a, b, s = args
            c = self.names["c"]
            m_val = self._call_cached("ema", c, a) - self._call_cached("ema", c, b)
            return _ema(m_val, s)
        if fn == "supertrend":
            n, k = args
            atr_val = self._call_cached("atr_n", self.names["c"], n)
            return _supertrend(self.names["h"], self.names["l"], self.names["c"], atr_val, k)
        if fn == "psar":
            step, max_step = args
            return _psar(self.names["h"], self.names["l"], self.names["c"], step, max_step)
        if fn == "kama":
            return _kama(args[0], args[1])
        if fn == "vwap":
            n = args[0]
            v = self.names["v"]
            tp = (self.names["h"] + self.names["l"] + self.names["c"]) / 3.0
            num = _sumn(tp * v, n)
            den = self._call_cached("sumn", v, n)
            with np.errstate(all="ignore"):
                return num / den
        raise Bad(f"알 수 없는 함수다: {fn}")

    def _call_cached(self, kind: str, arr: np.ndarray, n: int) -> np.ndarray:
        ckey = (kind, ("a", id(arr)), ("i", n))
        cached = self.fn_cache.get(ckey)
        if cached is not None:
            return cached
        if kind == "sma":
            res = _sma(arr, n)
        elif kind == "ema":
            res = _ema(arr, n)
        elif kind == "std":
            res = _std(arr, n)
        elif kind == "maxn":
            res = _maxn(arr, n)
        elif kind == "minn":
            res = _minn(arr, n)
        elif kind == "sumn":
            res = _sumn(arr, n)
        elif kind == "atr_n":
            res = _wilder(self._call("tr", []), n)
        else:
            raise Bad(f"내부 오류: {kind}")
        res = self._keep(_sanitize(res))
        self.fn_cache[ckey] = res
        return res

    def _slope_r2_cached(self, arr: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
        ckey_s = ("slope", ("a", id(arr)), ("i", n))
        ckey_r = ("r2", ("a", id(arr)), ("i", n))
        if ckey_s in self.fn_cache and ckey_r in self.fn_cache:
            return self.fn_cache[ckey_s], self.fn_cache[ckey_r]
        s, r = _slope_r2(arr, n)
        s = self._keep(s)
        r = self._keep(r)
        self.fn_cache[ckey_s] = s
        self.fn_cache[ckey_r] = r
        return s, r

    def _dmi_cached(self, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        ck_p = ("pdi", ("i", n))
        ck_m = ("mdi", ("i", n))
        ck_a = ("adx", ("i", n))
        if ck_p in self.fn_cache and ck_m in self.fn_cache and ck_a in self.fn_cache:
            return self.fn_cache[ck_p], self.fn_cache[ck_m], self.fn_cache[ck_a]
        h = self.names["h"]
        l = self.names["l"]
        up = h - _lag(h, 1)
        dn = _lag(l, 1) - l
        nan_m = np.isnan(up) | np.isnan(dn)
        plus_dm = np.where(nan_m, np.nan, np.where((up > dn) & (up > 0.0), up, 0.0))
        minus_dm = np.where(nan_m, np.nan, np.where((dn > up) & (dn > 0.0), dn, 0.0))
        atr_val = self._call_cached("atr_n", self.names["c"], n)
        p_s = _wilder(plus_dm, n)
        m_s = _wilder(minus_dm, n)
        with np.errstate(all="ignore"):
            pdi = _sanitize(100.0 * p_s / atr_val)
            mdi = _sanitize(100.0 * m_s / atr_val)
            sum_di = pdi + mdi
            dx = np.where(np.isnan(sum_di), np.nan, np.where(sum_di == 0.0, 0.0, 100.0 * np.abs(pdi - mdi) / sum_di))
        adx = _sanitize(_wilder(dx, n))
        pdi = self._keep(pdi)
        mdi = self._keep(mdi)
        adx = self._keep(adx)
        self.fn_cache[ck_p] = pdi
        self.fn_cache[ck_m] = mdi
        self.fn_cache[ck_a] = adx
        return pdi, mdi, adx

    def eval(self, node: ast.AST) -> np.ndarray:
        if isinstance(node, ast.Expression):
            return self.eval(node.body)

        if isinstance(node, ast.Constant):
            val = node.value
            if isinstance(val, bool):
                return self._keep(np.full(self.length, 1.0 if val else 0.0, dtype=np.float64))
            return self._keep(np.full(self.length, float(val), dtype=np.float64))

        if isinstance(node, ast.Name):
            return self._get_name(node.id)

        if isinstance(node, ast.UnaryOp):
            v = self.eval(node.operand)
            if isinstance(node.op, ast.Not):
                return self._keep(self._tri_not(v))
            if isinstance(node.op, ast.USub):
                return self._keep(_sanitize(-v))
            if isinstance(node.op, ast.UAdd):
                return v
            raise Bad("허용되지 않은 단항 연산자다")

        if isinstance(node, ast.BoolOp):
            acc = self.eval(node.values[0])
            is_and = isinstance(node.op, ast.And)
            for nxt_node in node.values[1:]:
                nxt = self.eval(nxt_node)
                acc = self._tri_and(acc, nxt) if is_and else self._tri_or(acc, nxt)
            return self._keep(acc)

        if isinstance(node, ast.BinOp):
            a = self.eval(node.left)
            if isinstance(node.op, ast.Pow):
                exp_val = _extract_number_const(node.right)
                assert exp_val is not None
                with np.errstate(all="ignore"):
                    res = np.power(a, exp_val)
                return self._keep(_sanitize(res))
            b = self.eval(node.right)
            with np.errstate(all="ignore"):
                if isinstance(node.op, ast.Add):
                    res = a + b
                elif isinstance(node.op, ast.Sub):
                    res = a - b
                elif isinstance(node.op, ast.Mult):
                    res = a * b
                elif isinstance(node.op, ast.Div):
                    res = a / b
                else:
                    raise Bad("허용되지 않은 산술 연산자다")
            return self._keep(_sanitize(res))

        if isinstance(node, ast.Compare):
            left = self.eval(node.left)
            acc: np.ndarray | None = None
            for op, comp_node in zip(node.ops, node.comparators):
                right = self.eval(comp_node)
                part = self._cmp_pair(op, left, right)
                acc = part if acc is None else self._tri_and(acc, part)
                left = right
            assert acc is not None
            return self._keep(acc)

        if isinstance(node, ast.Call):
            fn_name = node.func.id  # type: ignore[attr-defined]
            return self._call(fn_name, node.args)

        raise Bad("허용되지 않은 구문이다")


def run(expr: str, let: list[list[str]], env: dict[str, Any]) -> np.ndarray:
    """주가 조건식을 안전하게 계산해 날짜별 bool 배열을 돌려준다."""
    parsed_lets, main_tree, main_is_bool, _ = _compile_program(expr, let)
    if not main_is_bool:
        raise Bad("맨 끝은 조건이어야 함")

    runner = _Runner(env)
    for name, tree, _ in parsed_lets:
        runner.names[name] = runner.eval(tree)
    result = runner.eval(main_tree)
    return (result == 1.0).astype(bool)


# ---------------------------------------------------------------------------
# 자체 점검
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    rng = np.random.default_rng(42)
    N = 1500
    dates = pd.bdate_range("2019-01-02", periods=N)
    ret_sim = rng.normal(0.0005, 0.015, N)
    close_arr = 100.0 * np.cumprod(1.0 + ret_sim)
    open_arr = close_arr * (1.0 + rng.normal(0.0, 0.004, N))
    spread = np.abs(rng.normal(0.01, 0.005, N))
    high_arr = np.maximum(open_arr, close_arr) * (1.0 + spread)
    low_arr = np.minimum(open_arr, close_arr) * (1.0 - spread * 0.9)
    vol_arr = rng.uniform(1e5, 5e6, N)

    er_arr = np.zeros(N, dtype=bool)
    er_arr[30::63] = True

    spy_arr = 300.0 * np.cumprod(1.0 + rng.normal(0.0004, 0.01, N))
    vix_arr = 18.0 + np.cumsum(rng.normal(0.0, 0.4, N))
    vix_arr = np.clip(vix_arr, 10.0, 60.0)
    vix3m_arr = vix_arr * 1.08 + rng.normal(0.0, 0.5, N)
    tnx_arr = np.clip(2.5 + np.cumsum(rng.normal(0.0, 0.03, N)), 0.5, 6.0)
    sec_arr = 80.0 * np.cumprod(1.0 + rng.normal(0.0004, 0.012, N))
    smh_arr = 120.0 * np.cumprod(1.0 + rng.normal(0.0006, 0.016, N))
    dgs10_arr = np.clip(2.4 + np.cumsum(rng.normal(0.0, 0.02, N)), 0.4, 5.5)

    ext_series = {
        ("ext", "SPY"): pd.Series(spy_arr, index=dates),
        ("ext", "^VIX"): pd.Series(vix_arr, index=dates),
        ("ext", "^VIX3M"): pd.Series(vix3m_arr, index=dates),
        ("ext", "^TNX"): pd.Series(tnx_arr, index=dates),
        ("ext", "SMH"): pd.Series(smh_arr, index=dates),
        ("fred", "DGS10"): pd.Series(dgs10_arr, index=dates),
    }

    def _make_env(end: int | None = None) -> dict[str, Any]:
        sl = slice(None, end)
        d = dates[sl]
        return {
            "o": pd.Series(open_arr[sl], index=d),
            "h": pd.Series(high_arr[sl], index=d),
            "l": pd.Series(low_arr[sl], index=d),
            "c": pd.Series(close_arr[sl], index=d),
            "v": pd.Series(vol_arr[sl], index=d),
            "er": pd.Series(er_arr[sl], index=d),
            "sector": pd.Series(sec_arr[sl], index=d),
            "market": lambda kind, sym, s=sl: ext_series[(kind, sym)].iloc[s],
        }

    env_full = _make_env()

    # ① 모든 이름(17개)과 모든 함수(56개)를 한 번 이상 호출하는 식
    let_all = [
        ["a1", "sma(c,20) + ema(o,10) + wilder(h,14) + std(l,20) + maxn(h,20)"],
        ["a2", "minn(l,20) + sumn(v,10) + medn(c,15) + rank(c,20) + zs(c,20)"],
        ["a3", "corr(c,spy,20) + beta(ret,spy,20) + slope(c,20) + r2(c,20) + skew(ret,20)"],
        ["a4", "kurt(ret,20) + argmaxago(h,20) + argminago(l,20) + absn(diff(c,5)) + log(c)"],
        ["a5", "sqrt(v) + sign(ret) + maxof(c,o) + minof(c,o) + chg(c,5) + lag(c,2)"],
        ["a6", "rsi(c,14) + atr(14) + tr() + adx(14) + pdi(14) + mdi(14) + mfi(14)"],
        ["a7", "stoch(14) + cci(20) + obv() + bbpos(20,2) + bbwidth(20,2) + macd(12,26)"],
        ["a8", "macdsig(12,26,9) + supertrend(10,3) + psar(0.02,0.2) + kama(c,10) + vwap(20)"],
        ["a9", "ext('SMH') + fred('DGS10') + spy + vix + vix3m + tnx + sector"],
        ["a10", "dow + month + tdom + tdleft + er_ago + er_jump"],
        ["cond1", "c > sma(c,20) and crossup(c, sma(c,10)) or crossdn(c, sma(c,10))"],
    ]
    expr_all = (
        "(where(cond1, a1, a2) + a3 + a4 + a5 + a6 + a7 + a8 + a9 + a10) > -1e12 "
        "and count(cond1, 5) >= 0 and anyin(cond1, 5) or (not allin(cond1, 5)) "
        "and streak(cond1) >= 0 and since(cond1) >= 0 and valuewhen(cond1, c) > 0"
    )
    assert used(expr_all, let_all) == {
        ("ext", "SMH"),
        ("fred", "DGS10"),
        ("ext", "SPY"),
        ("ext", "^VIX"),
        ("ext", "^VIX3M"),
        ("ext", "^TNX"),
    }
    res_all = run(expr_all, let_all, env_full)
    assert res_all.dtype == bool and len(res_all) == N

    # ② 뒤에서 1, 7, 300일 잘라 셈해도 남은 날의 값이 똑같은지 확인 (개별 지표·달력 포함)
    check_exprs = [
        (let_all, expr_all),
        ([], "c > supertrend(10, 3) and c > psar(0.02, 0.2) and c > kama(c, 10)"),
        ([], "rsi(c, 14) > 45 and adx(14) > 15 and pdi(14) > mdi(14) and mfi(14) > 40"),
        ([], "slope(c, 20) > 0 and r2(c, 20) > 0.1 and rank(c, 20) > 0.5 and zs(c, 20) > -1"),
        ([], "corr(c, spy, 20) > -1 and beta(ret, spy, 20) > -5 and skew(ret, 20) < 5 and kurt(ret, 20) < 20"),
        ([], "obv() > sma(obv(), 20) and vwap(20) > 0 and stoch(14) > 20 and cci(20) > -200"),
        ([], "bbpos(20, 2) > 0 and bbwidth(20, 2) > 0 and macd(12, 26) > macdsig(12, 26, 9)"),
        ([], "argmaxago(h, 20) <= 10 and argminago(l, 20) >= 0 and medn(c, 15) > 0"),
        ([], "tdom >= 1 and tdleft >= 0 and dow <= 4 and month >= 1 and er_ago >= 0 and er_jump > -1"),
        ([], "streak(c > o) >= 0 and since(c > sma(c, 20)) >= 0 and valuewhen(c > o, c) > 0"),
    ]
    for c_let, c_expr in check_exprs:
        full_r = run(c_expr, c_let, env_full)
        for cut in (1, 7, 300):
            env_cut = _make_env(N - cut)
            cut_r = run(c_expr, c_let, env_cut)
            assert np.array_equal(full_r[: N - cut], cut_r), f"미래 참조 의심: cut={cut}, expr={c_expr}"

    # ③ 거절해야 하는 식들
    bad_cases = [
        ("lag(c,-1)", []),
        ("c.shift(-1)", []),
        ("__import__('os')", []),
        ("sma(c,n)", []),
        ("c>1 if o>1 else 0", []),
        ("lag(c,-1) > 0", []),
        ("c.shift(-1) > 0", []),
        ("__import__('os') == 1", []),
        ("sma(c,n) > 0", []),
        ("(c>1 if o>1 else 0) > 0", []),
        ("sma(c, 20)", []),  # 맨 끝이 조건이 아님
        ("c ** 5 > 0", []),
        ("c ** -5 > 0", []),
        ("sma(c, 0) > 0", []),
        ("sma(c, 1261) > 0", []),
        ("lag(c, 1261) > 0", []),
        ("ext('bad') > 0", []),
        ("c > sma(c, 20)", [["c", "o"]]),  # 이름 겹침
        ("c > sma(c, 20)", [["BadName", "o"]]),  # 대문자 시작
        ("c > 0", [[f"v{i}", "c"] for i in range(13)]),  # 13개 초과
    ]
    for b_expr, b_let in bad_cases:
        raised = False
        try:
            run(b_expr, b_let, env_full)
        except Bad:
            raised = True
        assert raised, f"거절되지 않음: {b_expr}"

    # sector가 None일 때 거절 확인
    env_no_sec = dict(env_full)
    env_no_sec["sector"] = None
    try:
        run("sector > 0", [], env_no_sec)
        raise AssertionError("업종 자료 없음이 거절되지 않음")
    except Bad as exc:
        assert "업종 자료 없음" in str(exc)

    # ④ not에서 앞쪽 빈 값이 켜지지 않는지 확인 + 삼값 논리·0 나눗셈
    r_not1 = run("not (sma(c, 20) > 0)", [], env_full)
    assert not r_not1[:19].any()
    assert not r_not1.any()

    r_not2 = run("not (sma(c, 20) < 0)", [], env_full)
    assert not r_not2[:19].any()
    assert r_not2[19:].all()

    r_and_nan = run("(sma(c, 20) > 0) and (c > 0)", [], env_full)
    assert not r_and_nan[:19].any()
    assert r_and_nan[19:].all()

    r_or_nan = run("(sma(c, 20) > 0) or (c > 0)", [], env_full)
    assert not r_or_nan[:19].any()
    assert r_or_nan[19:].all()

    r_div0 = run("(c / (c - c)) > 0", [], env_full)
    assert not r_div0.any()

    print("통과")


[dsl.py](file:///C:/Users/Public/Documents/ESTsoft/CreatorTemp/seoks-agy-26m7amnk/dsl.py)는 `ast` 검증으로 허용된 연산과 상수 기간만 통과시킨 뒤 나무를 직접 순회해 일별 참·거짓 배열을 계산한다.
비교와 논리는 1·0·빈 값 삼값 연산으로 처리하고 롤링 지표와 미국 증시 휴장일 달력을 벡터화·캐시해 반복 실행 속도를 높였다.
자체 점검을 실행해 전체 함수와 이름의 미래 참조 차단 및 금지 식 거절과 결측 `not` 동작이 통과함을 확인했다.
