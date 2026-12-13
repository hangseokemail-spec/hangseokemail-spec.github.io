"""검증된 보조 신호(xsig) — 석스 차트 전체가 같이 쓰는 한 곳 (2026-12-13 석스님 "내 chart 전체에 일괄 반영되게 … 어딘 되고 어딘 안되게 하지 말고")

흐름(한 길):
  등록부 chart/data/xsig_registry.json  ← 신호마다 상태 shadow(그림자: 계산·기록만) / shown(화면 표시) / retired(내림) / rejected(기각)
  계산      xsig.compute(df, spy)         ← 수식은 백테스트와 같은 함수(chart/tools/tvpicks.py)를 그대로 불러 씀 → 화면 값 = 검증한 값
  쓰는 곳   engine._finish                ← 종목 파일 data/t/<티커>.json 의 'xsig' 칸 + index.json 줄의 'xs'(켜진 shown 신호 id)
            → Picker 종목 화면(chart/app.js)·브리프 Chart 탭(brief/chart.js 가운데 판·TOP10 줄)이 같은 칸을 읽고, 설명 팝업은 등록부 한 곳.
  기록      data/xsig/log/<기준일>.json  (chart-daily가 chart/data를 커밋하므로 따로 경로를 더하지 않음)     ← 그림자·표시 신호가 켜진 종목(실시간 성적 채점용, xsig_track.py)
상태를 바꾸는 규칙(협의 최종안 core/council/2026-12-13-chart-ta/final.md C절) — chart/XSIG.md.
  자동 올림은 '꼬리표·팝업 설명(shown)'까지만, 자동 내림은 언제든. TOP10 순서·판정·모델 특징은 이 길로 바꾸지 않는다.
  끄기: 등록부 맨 위 "display": "off" 한 줄이면 전 화면 꼬리표가 숨는다(신호별은 "hide": true).
"""
import json, os, sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REG = os.path.join(ROOT, 'data', 'xsig_registry.json')
sys.path.insert(0, HERE)
import tvpicks as TV   # 수식 원본(백테스트와 같은 코드)

BARS = 1000   # 계산에 쓰는 최근 봉 수(칼만은 앞쪽 상태에 기대므로 넉넉히 — xsig_check가 전체 계산과 값 일치를 확인)

# 신호 id → (df_ohlcv(o,h,l,c,v), spy) 를 받아 bool Series를 돌려주는 함수. 새 신호는 여기 한 줄 + 등록부 한 덩어리.
IMPL = {
    'tsv_bull': lambda d, spy: TV.ind_tsv(d)['div_bull'],
    'kalman_dn': lambda d, spy: TV.ind_kalman(d)['event_dn'],
}


def impl(sig):
    """등록부 신호 → 계산 함수. IMPL에 있으면 그것, 없으면 등록부 'impl' {func: tvpicks 함수 이름, col: 칸, kwargs, spy}로 만든다
    (월간 관문 xsig_gate.py가 통과시킨 새 신호는 코드 수정 없이 이 길로 바로 계산된다)."""
    if sig['id'] in IMPL:
        return IMPL[sig['id']]
    m = sig.get('impl') or {}
    f = getattr(TV, m.get('func', ''), None)
    if not f:
        return None
    kw, col, use_spy, gt = m.get('kwargs') or {}, m.get('col'), m.get('spy'), m.get('gt')

    def g(d, spy):   # xsig_gate.fn과 같은 규칙(연속값이면 사전 등록한 문턱 gt)
        x = (f(d, spy, **kw) if use_spy else f(d, **kw))[col]
        return x > float(gt) if gt is not None and x.dtype != bool and x.dtype != object else x
    return g


def registry():
    try:
        return json.load(open(REG, encoding='utf-8'))
    except Exception:
        return {'signals': []}


def live_ids(reg=None):
    """계산할 신호(그림자·표시)."""
    reg = reg or registry()
    return [s['id'] for s in reg.get('signals', []) if s.get('status') in ('shadow', 'shown') and impl(s)]


def to_tv(df):
    """engine/load_csv 꼴(open·high·low·close·volume) → tvpicks 꼴(o·h·l·c·v)."""
    return df.rename(columns={'open': 'o', 'high': 'h', 'low': 'l', 'close': 'c', 'volume': 'v'})[['o', 'h', 'l', 'c', 'v']]


def compute(df, spy=None, reg=None, bars=BARS):
    """한 종목. 반환 {id: {'on': 오늘 켜짐, 'last': 마지막으로 켜진 날, 'n60': 최근 60거래일 켜진 날 수, 'status': 상태}}."""
    reg = reg or registry()
    st = {s['id']: s.get('status') for s in reg.get('signals', [])}
    rv = {s['id']: s.get('rev') for s in reg.get('signals', [])}
    d = to_tv(df).iloc[-bars:]
    sp = to_tv(spy).iloc[-bars - 300:] if spy is not None else None
    out = {}
    fs = {s['id']: impl(s) for s in reg.get('signals', [])}
    for sid in live_ids(reg):
        try:
            s = fs[sid](d, sp).fillna(False).astype(bool)
        except Exception as e:
            out[sid] = {'err': type(e).__name__, 'status': st.get(sid)}
            continue
        on = s[s]
        out[sid] = {'on': bool(s.iloc[-1]), 'last': str(on.index[-1].date()) if len(on) else None,
                    'n60': int(s.iloc[-60:].sum()), 'status': st.get(sid), 'rev': rv.get(sid), 'asof': str(d.index[-1].date()),
                    'days': [str(x.date()) for x in s.iloc[-130:][s.iloc[-130:]].index]}   # 차트 표시용(최근 130봉 켜진 날)
    return out


def shown_on(xs, reg=None):
    """index.json 줄에 붙일 짧은 목록 — 화면에 보이는(shown) 신호 중 오늘 켜진 것. 등록부 display:off·신호 hide면 비움."""
    reg = reg or _REG_CACHE.setdefault('r', registry())
    if reg.get('display', 'on') != 'on':
        return []
    hid = {s['id'] for s in reg.get('signals', []) if s.get('hide')}
    return [k for k, v in (xs or {}).items() if v.get('status') == 'shown' and v.get('on') and k not in hid]


_REG_CACHE = {}


def log_day(asof, rows, root=ROOT):
    """rows: {티커: xsig dict}. 켜진 것만 data/xsig/log/<기준일>.json 에(그림자 포함) — 실시간 채점용(xsig_track.py)."""
    day = {}
    for t, xs in rows.items():
        for k, v in (xs or {}).items():
            if v.get('on'):
                day.setdefault(k, []).append(t)
    d = os.path.join(root, 'data', 'xsig', 'log')
    os.makedirs(d, exist_ok=True)
    json.dump({'asof': asof, 'on': day, 'n': len(rows)}, open(os.path.join(d, f'{asof}.json'), 'w'),
              ensure_ascii=False, separators=(',', ':'))
