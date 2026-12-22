#!/usr/bin/env python3
"""그림자 트리거 장부 — 유니버스 전체에 매일 가격 트리거를 미리 걸고(사전 등록), 닿으면 5·10·20일 뒤 자동 채점 (첫 판 2026-12-19).

석스님 12/19 13:21 "나는 이걸 하면 할수록 점점 더 나아지는가? 아니면 … 가위바위보 게임을 하고 있는가?" — 실제 콜은 한 달에 몇 번뿐이라
증명에 수년이 걸리니, 같은 규칙의 그림자 콜을 하루 수백 개 걸어 몇 주 안에 실력·운을 가를 표본을 만든다. 공개 허브 — 보유·비중·계좌 없음.

    python3 core/criteria/shadow/shadow.py arm [--date YYYY-MM-DD]   # 그날 종가로 내일 걸 트리거를 등록 → ledger/<날짜>.jsonl
    python3 core/criteria/shadow/shadow.py score                     # 닿은 것 체결·5/10/20일 채점 → scores.jsonl, curve.json
    python3 core/criteria/shadow/shadow.py retro [--since 2025-12-17] # 지난 기간 소급(실력 곡선) → retro.json

규칙(사전 등록 — 결과를 본 뒤 바꾸지 않는다. 바꾸면 RULES_V를 올리고 새 판으로 센다)
- 트리거(사는 쪽, 그날 종가까지로 계산 → 다음 거래일 종가가 닿으면 그 종가 체결): 스윙저점(앞뒤 3일보다 낮은 가장 가까운 종가) ·
  20일 최고 종가 − 1/1.5/2 ATR(|종가 변화| 14일 평균 × 1.25) · 50일선 · 200일선(위에서 내려와 닿음) · 20·50일 최고 종가 돌파.
  같은 종목·같은 트리거는 닿은 뒤 10거래일 쉼.
- 예상 확률 p = '10거래일 뒤 SPY보다 나음'일 확률. 칸(트리거 × 종목 200일선 위/아래 × 시장 200일선 위 비율 ≥60/미만)마다
  그때까지 채점된 사건의 맞은 비율을 기준률 쪽으로 줄임: p = (맞음 + 50·기준률) / (건수 + 50). 매달 첫 거래일에 다시 셈(학습형).
- 채점: 브라이어 점수 (p − y)², y = 10일 시장 대비 > 0. 견줄 것: 기준률(전체 맞은 비율만 쓰는 예측)·동전(0.5). 실력 = 1 − 브라이어/기준률 브라이어(BSS).
- 할 일(그림자): 닿으면 1단위 ÷ 종목 60일 베타(0.3~1.5단위 안, 베타 0 이하면 크기 없음 — 12/22)를 산 것으로 본다. 틀리면 나올 숫자: 20일 안 더 빠진 깊이(같은 칸 중앙값)를 함께 적음.
"""
import argparse
import datetime as dt
import glob
import json
import math
import os
import sys
import tempfile

import warnings

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

warnings.filterwarnings('ignore', category=RuntimeWarning)

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PX = os.path.join(HUB, 'stock', 'data', 'px')
RULES_V = 1
SCORE_V = 2    # 채점 판(규칙 아님) 2 = 10거래일 쉼을 등록 규칙과 같게 · 정답은 반올림 전 값 · 닿은 날 기준 월 · 분할 맞춤(12/22, 첫 채점 전)
SPLITS = [x for k in (1.25, 1.5, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 50) for x in (k, 1 / k)]
KINDS = ['스윙저점', 'ATR1', 'ATR1.5', 'ATR2', '50일선', '200일선', '돌파20', '돌파50']
COOL, H = 10, (5, 10, 20, 120)   # 120일은 12/20 B 실행기 더함(채점 칸만 — 트리거·p 규칙 그대로라 RULES_V 1 유지)
SHRINK = 50


def load_px(t):
    f = os.path.join(PX, f'{t}.json')
    if not os.path.exists(f):
        return None
    d = json.load(open(f))
    s = str(d['d0'])
    x = dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    ds = [x]
    for k in d['dd']:
        ds.append(ds[-1] + dt.timedelta(days=k))
    return dict(zip(ds, d['c']))


def universe():
    u = json.load(open(os.path.join(HERE, 'universe.json'), encoding='utf-8'))
    return u['tickers']


class Data:
    def __init__(self, start=dt.date(2019, 1, 2)):
        spy = load_px('SPY')
        self.dates = sorted(d for d in spy if d >= start)
        self.N = len(self.dates)
        idx = {d: i for i, d in enumerate(self.dates)}
        self.px = {}
        for t in universe() + ['SPY']:
            m = load_px(t)
            if not m:
                continue
            a = np.full(self.N, np.nan)
            for d, v in m.items():
                i = idx.get(d)
                if i is not None and v:
                    a[i] = v
            ok = np.where(~np.isnan(a))[0]
            if len(ok) < 260:
                continue
            for i in range(ok[0] + 1, self.N):
                if np.isnan(a[i]):
                    a[i] = a[i - 1]
            self.px[t] = a
        self.spy = self.px.pop('SPY')
        # 자료 시각 넷(GPT 반론석 ⑦): 관측일(obs=종가 날짜) · 공개일(pub=미국 장 마감 16:00 ET를 KST로) · 수집일(got=허브 시세 파일 마지막 수정) · 등록(reg=등록 시각)
        last = self.dates[-1]
        self.pub = (dt.datetime.combine(last, dt.time(16, 0)) + dt.timedelta(hours=14)).strftime('%Y-%m-%dT%H:%M+09:00')
        try:
            self.got = dt.datetime.fromtimestamp(os.path.getmtime(os.path.join(PX, 'SPY.json')), dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes')
        except OSError:
            self.got = None
        b = json.load(open(os.path.join(HUB, 'core', 'series', 'us_breadth.json')))['data']
        bk = sorted(b)
        self.breadth = np.full(self.N, np.nan)
        j, cur = 0, np.nan
        for i, d in enumerate(self.dates):
            while j < len(bk) and dt.date.fromisoformat(bk[j]) <= d:
                cur = (b[bk[j]].get('spx') or {}).get('a200', np.nan); j += 1
            self.breadth[i] = cur


def sma(a, n):
    c = np.cumsum(np.r_[0, np.nan_to_num(a)])
    out = np.full(len(a), np.nan)
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def rmax(a, n):
    out = np.full(len(a), np.nan)
    if len(a) >= n:
        out[n - 1:] = np.nanmax(sliding_window_view(a, n), axis=1)
    return out


def levels(a):
    d = np.abs(np.diff(a, prepend=np.nan))
    at = sma(np.nan_to_num(d), 14) * 1.25
    h20, h50 = rmax(a, 20), rmax(a, 50)
    # 스윙저점: i에서 거슬러 i−3…i−59 가운데 앞뒤 3일 최저이면서 아직 안 깨진(a[j] < a[i]) 가장 가까운 종가 (12/22 반복문 → 배열, 141종목 값 같음)
    N = len(a)
    sw = np.full(N, np.nan)
    if N > 70:
        m = np.full(N, np.nan)
        m[3:N - 3] = sliding_window_view(a, 7).min(axis=1)
        idx = np.arange(70, N)
        J = idx[:, None] - np.arange(3, 60)[None, :]
        ok = (a == m)[J] & (a[J] < a[idx][:, None])
        k, hit = ok.argmax(1), ok.any(1)
        sw[idx[hit]] = a[J[hit, k[hit]]]
    return {'스윙저점': ('down', sw), 'ATR1': ('down', h20 - at), 'ATR1.5': ('down', h20 - 1.5 * at), 'ATR2': ('down', h20 - 2 * at),
            '50일선': ('down', sma(a, 50)), '200일선': ('down', sma(a, 200)), '돌파20': ('up', h20), '돌파50': ('up', h50)}


def beta60(a, spy, i):
    r = np.diff(a[i - 60:i + 1]) / a[i - 60:i]
    m = np.diff(spy[i - 60:i + 1]) / spy[i - 60:i]
    v = np.var(m, ddof=1)
    return float(np.cov(r, m)[0, 1] / v) if v > 0 else 1.0


def cell(k, up200, br):
    return f"{k}|{'위' if up200 else '아래'}|{'폭넓음' if (br or 0) >= 60 else '폭좁음'}"


def touches(D):
    """쉼을 적용하기 전의 모든 닿음: 트리거가 i에 걸리고 i+1에 닿음"""
    out = []
    for t, a in D.px.items():
        L = levels(a)
        s200 = sma(a, 200)
        first = int(np.where(~np.isnan(a))[0][0]) + 210   # 종목마다 상장 뒤 210거래일부터
        for k, (side, lv) in L.items():
            for i in range(max(210, first), D.N - 1):
                x, y, l = a[i], a[i + 1], lv[i]
                if np.isnan(l):
                    continue
                hit = (side == 'down' and x > l >= y) or (side == 'up' and x <= l < y)
                if not hit:
                    continue
                e = i + 1
                ev = {'sym': t, 'kind': k, 'level': round(float(l), 4), 'i': i, 'date': D.dates[i].isoformat(),
                      'cell': cell(k, a[i] > s200[i], D.breadth[i]), 'fill': round(float(y), 4)}
                for h in H:
                    if e + h < D.N:
                        ev[f'xs{h}'] = float(a[e + h] / y - 1 - (D.spy[e + h] / D.spy[e] - 1))
                if e + 20 < D.N:
                    ev['mae20'] = float(np.nanmin(a[e:e + 21]) / y - 1)
                out.append(ev)
    out.sort(key=lambda r: (r['i'], r['sym'], r['kind']))
    return out


def events(D):
    """모든 사건(소급·채점 공용) = 닿음에 같은 종목·같은 트리거 10거래일 쉼을 적용한 것"""
    out, last = [], {}
    for r in touches(D):
        k = (r['sym'], r['kind'])
        if r['i'] + 1 - last.get(k, -999) >= COOL:
            out.append(r)
            last[k] = r['i'] + 1
    return out


class Model:
    """칸별 맞은 비율(기준률 쪽으로 줄임). fit(지난 사건) → p(칸)"""
    def __init__(self, hist):
        ys = [r['xs10'] > 0 for r in hist if 'xs10' in r]
        self.base = float(np.mean(ys)) if ys else 0.5
        self.c = {}
        for r in hist:
            if 'xs10' in r:
                n, h = self.c.get(r['cell'], (0, 0))
                self.c[r['cell']] = (n + 1, h + (r['xs10'] > 0))

    def p(self, c):
        n, h = self.c.get(c, (0, 0))
        return (h + SHRINK * self.base) / (n + SHRINK)


def retro(D, since, train_from='2021-01-01'):
    ev = events(D)
    ev = [r for r in ev if r['date'] >= train_from]
    test = [r for r in ev if r['date'] >= since and 'xs10' in r]
    fixed = Model([r for r in ev if r['date'] < '2025-01-01'])
    months = sorted({r['date'][:7] for r in test})
    rows, per = [], []
    for m in months:
        # 학습형: 그 달 첫날 전까지 10일 채점이 끝난(체결 뒤 11거래일 지난) 사건만으로 다시 셈 — 미래 값 안 씀
        cutoff_i = min(r['i'] for r in test if r['date'][:7] == m) - 11
        learn = Model([r for r in ev if r['i'] <= cutoff_i])
        for r in (x for x in test if x['date'][:7] == m):
            y = 1.0 if r['xs10'] > 0 else 0.0
            pl, pf, pb = learn.p(r['cell']), fixed.p(r['cell']), learn.base
            per.append({'m': m, 'i': r['i'], 'y': y, 'pl': pl, 'pf': pf, 'pb': pb, 'kind': r['kind'], 'cell': r['cell'],
                        'xs10': r['xs10'], 'xs20': r.get('xs20'), 'mae20': r.get('mae20'), 'sym': r['sym'], 'date': r['date']})
    for m in months:
        c = [x for x in per if x['m'] == m]
        y = np.array([x['y'] for x in c])
        b = {k: float(np.mean((np.array([x[k] for x in c]) - y) ** 2)) for k in ('pl', 'pf', 'pb')}
        b['coin'] = float(np.mean((0.5 - y) ** 2))
        rows.append({'월': m, '건수': len(c), '맞은 비율%': round(float(y.mean()) * 100, 1),
                     '브라이어 학습형': round(b['pl'], 4), '브라이어 고정형': round(b['pf'], 4), '브라이어 기준률': round(b['pb'], 4),
                     '브라이어 동전': round(b['coin'], 4), 'BSS 학습형%': round((1 - b['pl'] / b['pb']) * 100, 2),
                     '높은 칸(p≥0.55) 10일 시장 대비%': round(float(np.mean([x['xs10'] for x in c if x['pl'] >= .55])) * 100, 2) if any(x['pl'] >= .55 for x in c) else None,
                     '낮은 칸(p<0.5) 10일 시장 대비%': round(float(np.mean([x['xs10'] for x in c if x['pl'] < .5])) * 100, 2) if any(x['pl'] < .5 for x in c) else None})
    # 보정: 예상 확률 칸별 실제 맞은 비율
    cal = []
    for lo, hi in ((0, .46), (.46, .49), (.49, .52), (.52, .55), (.55, 1)):
        c = [x for x in per if lo <= x['pl'] < hi]
        if c:
            cal.append({'예상': f'{lo:.2f}~{hi:.2f}', '건수': len(c), '예상 평균%': round(float(np.mean([x['pl'] for x in c])) * 100, 1),
                        '실제%': round(float(np.mean([x['y'] for x in c])) * 100, 1)})
    # 운·실력 문턱: 사건마다 (기준률 브라이어 − 학습형 브라이어)의 날짜 묶음(5거래일) 부트스트랩
    d = np.array([(x['pb'] - x['y']) ** 2 - (x['pl'] - x['y']) ** 2 for x in per])
    g = np.array([x['i'] // 5 for x in per])
    u, inv = np.unique(g, return_inverse=True)
    s, cnt = np.bincount(inv, d), np.bincount(inv)
    rng = np.random.default_rng(1219)
    k = rng.integers(0, len(u), (3000, len(u)))
    bm = s[k].sum(1) / cnt[k].sum(1)
    mean = float(d.mean())
    sd_block = float(np.std(s / np.maximum(cnt, 1)) * math.sqrt(np.mean(cnt)))   # 묶음 안 상관을 반영한 사건당 표준편차
    deff = float(np.var(bm) * len(d) / max(np.var(d), 1e-12))                     # 설계 효과(같은 주 사건끼리 닮음)
    need = lambda delta: int(math.ceil((2 * math.sqrt(np.var(d)) / delta) ** 2 * deff)) if delta > 0 else None
    hit = np.array([x['y'] for x in per])
    # 맞은 비율의 설계 효과: 같은 달(21거래일) 사건끼리 시장·테마를 같이 타므로 달 묶음으로 잰다
    g2 = np.array([x['i'] // 21 for x in per])
    u2, inv2 = np.unique(g2, return_inverse=True)
    s2, c2 = np.bincount(inv2, hit), np.bincount(inv2)
    k2 = rng.integers(0, len(u2), (3000, len(u2)))
    deff_hit = float(np.var(s2[k2].sum(1) / c2[k2].sum(1)) * len(hit) / max(np.var(hit), 1e-12))
    thr = {'사건 수': len(per), '묶음(5거래일) 수': int(len(u)), '설계 효과(같은 주 사건이 닮은 정도)': round(deff, 1),
           '브라이어 개선(기준률−학습형) 평균': round(mean, 5), '90% 구간': [round(float(np.percentile(bm, 5)), 5), round(float(np.percentile(bm, 95)), 5)],
           '운이 아니려면(브라이어 개선 0.002를 2σ로 가르는 데 필요한 사건 수)': need(0.002),
           '맞은 비율 설계 효과(달 묶음)': round(deff_hit, 1),
           '운이 아니려면(맞은 비율 +3%p를 2σ로, 달 묶음 설계 효과 반영)': int(math.ceil((2 * 0.5 / 0.03) ** 2 * deff_hit)),
           '운이 아니려면(맞은 비율 +5%p를 2σ로)': int(math.ceil((2 * 0.5 / 0.05) ** 2 * deff_hit)),
           '실제 맞은 비율%': round(float(hit.mean()) * 100, 1)}
    return {'since': since, 'rules_v': RULES_V, 'months': rows, 'calibration': cal, 'threshold': thr}, per


REG_AT = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes')


def result_out(day):
    """그날 트리거의 결과(다음 거래일 종가)가 이미 확정됐나 — 확정 뒤에 건 것은 사전 등록이 아니다."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'criteria', 'engine'))
    import port_v2 as V
    closed = set(json.load(open(os.path.join(HUB, 'projects.json'), encoding='utf-8')).get('usMarketClosed', []))
    return V.last_confirmed_day(dt.datetime.now(dt.timezone.utc), closed) > day


def arm(D, day=None, force=False):
    """그날 종가로 다음 거래일에 걸 트리거 등록(사전 등록) — ledger/<날짜>.jsonl
    한 번 등록한 날은 다시 쓰지 않고, 결과가 나온 뒤에는 새로 걸지 않는다(12/22 — 12/18분의 등록 시각이 결과 뒤로 덮이던 것). --force로 손수 걸면 결과 뒤 등록은 late로 표시돼 채점에서 빠짐."""
    i = D.N - 1 if not day else max(j for j, d in enumerate(D.dates) if d <= dt.date.fromisoformat(day))
    p = os.path.join(HERE, 'ledger', f"{D.dates[i].isoformat()}.jsonl")
    late = result_out(D.dates[i])
    if not force and (os.path.exists(p) or late):
        return p, 0
    if os.path.exists(p):   # 손수 다시 걸어도 첫 등록부는 덮지 않음 — 따로 두고 채점은 첫 등록부만
        os.makedirs(os.path.join(HERE, 'ledger', 'forced'), exist_ok=True)
        fd, p = tempfile.mkstemp('.jsonl', f"{D.dates[i].isoformat()}.{REG_AT[:16].replace(':', '')}.", os.path.join(HERE, 'ledger', 'forced'))
        os.close(fd)   # 이름 끝이 늘 달라 같은 분에 두 번 걸어도 앞 기록을 덮지 않음(가2 M3)
        os.chmod(p, 0o644)
    hist = [r for r in events(D) if r['i'] + 11 <= i]
    mdl = Model(hist)
    mae = {}
    for r in hist:
        if 'mae20' in r and r['i'] + 21 <= i:   # 닿은 날 + 20거래일이 등록일까지 끝난 것만(지난 날짜로 다시 걸 때 뒤 값 샘 막음)
            mae.setdefault(r['cell'], []).append(r['mae20'])
    out = []
    for t, a in D.px.items():
        L = levels(a)
        s200 = sma(a, 200)
        b = beta60(a, D.spy, i)
        size = float(np.clip(1 / b, 0.3, 1.5)) if np.isfinite(b) and b > 0 else None
        for k, (side, lv) in L.items():
            l = lv[i]
            if np.isnan(l) or (side == 'down' and not a[i] > l) or (side == 'up' and not a[i] <= l):
                continue
            c = cell(k, a[i] > s200[i], D.breadth[i])
            out.append({'v': RULES_V, 'date': D.dates[i].isoformat(), 'obs': D.dates[i].isoformat(), 'pub': D.pub, 'got': D.got, 'reg': REG_AT, 'sym': t, 'kind': k, 'side': '내려와 닿음' if side == 'down' else '위로 넘음',
                        'level': round(float(l), 2), 'level_raw': float(l), 'close': float(a[i]),
                        'beta': round(float(b), 4) if np.isfinite(b) else None, 'size': None if size is None else round(size, 4),
                        'dist%': round(float(l / a[i] - 1) * 100, 2), 'cell': c, 'p10': round(mdl.p(c), 3),
                        'action': f'닿으면 1단위 ÷ 베타 {b:.2f} → {size:.2f}단위(0.3~1.5 안, 그림자)' if size is not None else f'베타 {b:.2f} — 크기 없음(사건·확률만 채점)',
                        'if_wrong': f"20일 안 더 빠진 깊이 중앙값 {np.median(mae.get(c, [np.nan])) * 100:.1f}%"})
    if late:
        for r in out:
            r['late'] = True
    os.makedirs(os.path.join(HERE, 'ledger'), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return p, len(out)


def eff_level(r, c):
    """등록 level을 지금 시세 단위로 → (아래, 위, 분할 비율 또는 None, 못 쓰는 까닭 또는 None). 참 level은 [아래, 위] 안에 있음.
    새 줄은 level_raw라 폭이 없고(분할이면 시세 반올림만큼), 옛 줄은 소수 둘째 자리로 줄인 level·dist%가 함께 허락하는 폭.
    시세 c는 분할만 과거로 고쳐지고 배당은 따로(dv)라, 등록일 종가가 달라지는 길은 분할과 자료 정정뿐."""
    good = lambda x: isinstance(x, (int, float, np.floating)) and np.isfinite(x) and x > 0   # noqa: E731
    old = r.get('close') is None
    lv = r['level'] if old else r.get('level_raw', r['level'])
    if not good(c) or not good(lv) or not (good(r['close']) if not old else np.isfinite(r['dist%']) and r['dist%'] > -100):
        return None, None, None, '값 없음'
    c0 = lv / (1 + r['dist%'] / 100) if old else r['close']   # 종가를 안 적던 옛 줄은 거꾸로 어림(오차 0.04% 안)
    ratio = c / c0
    x = 1.0
    if abs(ratio - 1) > 0.002:
        x = min(SPLITS, key=lambda k: abs(ratio / k - 1))
        if abs(ratio / x - 1) > 0.005:
            return None, None, None, f'분할 목록에 없는 종가 변화 {ratio:.4f}배(자료 정정이거나 드문 분할)'
    if not old:
        if x == 1.0:
            return lv, lv, None, None
        return lv * min(ratio, x), lv * max(ratio, x), round(ratio, 6), None
    # 옛 줄: level은 ±0.005(분할 앞 단위), dist%는 ±0.005%p로 줄여 적힘. 분할 뒤 c는 넷째 자리 반올림이 있어 그만큼 넓힘
    pad = 1e-9 + (0.0 if x == 1.0 else 0.00005 / c)
    lo = max((lv - 0.005) * x, c * (1 + (r['dist%'] - 0.005) / 100)) * (1 - pad)
    hi = min((lv + 0.005) * x, c * (1 + (r['dist%'] + 0.005) / 100)) * (1 + pad)
    if lo > hi:
        return None, None, None, '등록 level과 지금 종가가 안 맞음(자료 정정)'
    return lo, hi, None if x == 1.0 else round(ratio, 6), None


def reached(side, y, lo, hi):
    """닿았나 — True·False, 참 level이 폭 안 어디냐에 따라 갈리면 None."""
    a, b = (y <= lo, y <= hi) if side == '내려와 닿음' else (y > hi, y > lo)
    return bool(a) if a == b else None


def score(D):
    """등록부를 실제 다음 날 종가에 대 보고 닿은 것만 5/10/20일 채점 → scores.jsonl(덮어씀)·curve.json"""
    idx = {d.isoformat(): j for j, d in enumerate(D.dates)}
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, 'ledger', '*.jsonl'))):
        for ln in open(f, encoding='utf-8'):
            r = json.loads(ln)
            if not r.get('late') and r['date'] in idx:   # late = 결과가 나온 뒤 등록된 것 — 사전 등록이 아니라 채점하지 않음
                rows.append(r)
    days = {r['date'] for r in rows}
    # 쉼은 한 번만: 등록부가 있는 날은 등록부로, 없는 날(첫 등록 앞·빠진 날·late 날)은 쉼을 적용하기 전 닿음(touches)으로 닿음을 정하고
    # 둘을 한 줄로 이어 여기서만 쉼을 적용한다(12/22 가2 5번 — 전엔 이미 쉼을 적용한 events()를 섞어 빠진 날의 닿음을 놓침)
    walk = [(idx[r['date']], 1, r) for r in rows] + [(r['i'], 0, r) for r in touches(D) if r['date'] not in days]
    walk.sort(key=lambda x: x[:2])
    # last[key] = 마지막으로 받은 닿음의 날일 수 있는 값들. 보류가 없으면 늘 하나, 닿았는지 모르는 줄이 끼면 둘 이상 —
    # 어느 쪽이냐에 따라 받을지 쉴지 갈리는 뒤 닿음도 보류한다(보류를 '안 닿음'으로 치지 않음)
    res, last, cooled, held = [], {}, 0, []
    for i, mine, r in walk:
        key, e = (r['sym'], r['kind']), i + 1
        a = D.px.get(r['sym'])
        if a is None or e >= D.N:
            continue
        y, why, adj, hit = a[e], None, None, True
        if mine:
            lo, hi, adj, why = eff_level(r, a[i])
            if not why and not (np.isfinite(y) and y > 0):
                why = '닿은 날 종가 없음'
            hit = None if why else reached(r['side'], y, lo, hi)
            if hit is None and not why:
                why = '반올림 오차 안에서 갈림'
        if hit is False:
            continue
        was = last.get(key, {-999})
        free = {x for x in was if e - x >= COOL}   # events()와 같은 비교 — 닿은 날부터 10번째 거래일에 다시 받음
        if not free:   # 닿았든 아니든 쉼 안
            cooled += bool(mine and hit)
            continue
        last[key] = (was - free) | {e} | (free if hit is None else set())
        if not mine:
            continue
        if hit is None or free != was:
            held.append({'sym': r['sym'], 'kind': r['kind'], 'date': r['date'], '까닭': why or '앞선 보류 때문에 쉼인지 모름'})
            continue
        s = dict(r, fill=round(float(y), 4), touch=D.dates[e].isoformat(), score_v=SCORE_V)
        if adj:
            s['split_adj'] = adj
        for h in H:
            if e + h < D.N:
                x = float(a[e + h] / y - 1 - (D.spy[e + h] / D.spy[e] - 1))
                if not np.isfinite(x):   # 만기 값이 없으면 '틀림'이 아니라 채점 안 함
                    continue
                s[f'xs{h}'] = round(x, 5)
                if h == 10:
                    s['y10'] = int(x > 0)   # 정답은 반올림 전 값으로
        if 'y10' in s:
            s['brier10'] = round((r['p10'] - s['y10']) ** 2, 5)
        res.append(s)
    with open(os.path.join(HERE, 'scores.jsonl'), 'w', encoding='utf-8') as f:
        for s in res:
            f.write(json.dumps(s, ensure_ascii=False) + '\n')
    done = [s for s in res if 'brier10' in s]
    by = {}
    for s in done:
        by.setdefault(s['touch'][:7], []).append(s)
    curve = {'rules_v': RULES_V, 'score_v': SCORE_V, '월 기준': '닿은 날', '쉼으로 뺀 닿음': cooled, '보류': len(held), '보류 줄': held[-100:], 'made': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'),
             'months': [{'월': m, '건수': len(c), '브라이어': round(float(np.mean([x['brier10'] for x in c])), 4),
                         '맞은 비율%': round(float(np.mean([x['y10'] for x in c])) * 100, 1)} for m, c in sorted(by.items())],
             'touched': len(res), 'scored10': len(done)}
    curve['weeks'] = skill_weeks(done)
    curve['판정'] = verdict(done)
    curve['120일 채점'] = sum(1 for s in res if 'xs120' in s)
    json.dump(curve, open(os.path.join(HERE, 'curve.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return curve


def _block_ci(vals, groups, n=3000, q=(2.5, 97.5), seed=1219):
    vals = np.asarray(vals, float); g = np.asarray(groups)
    if len(vals) < 8:
        return None
    u, inv = np.unique(g, return_inverse=True)
    if len(u) < 3:
        return None
    s, c = np.bincount(inv, vals), np.bincount(inv)
    k = np.random.default_rng(seed).integers(0, len(u), (n, len(u)))
    m = s[k].sum(1) / c[k].sum(1)
    return [round(float(np.percentile(m, q[0])), 5), round(float(np.percentile(m, q[1])), 5)]


def verdict(done):
    """판정 유보 규칙(GPT 반론석 ⑥): 브라이어 개선(기준률 − 등록 p)의 95% 구간(5거래일 묶음 부트스트랩)이 0을 품으면 '유보'.
    기준률 = 그 사건 등록 전까지 맞은 비율 — 여기서는 채점된 사건 전체 비율을 같이 씀(보수적)."""
    if not done:
        return {'상태': '유보', '까닭': '채점된 사건 없음', '건수': 0}
    y = np.array([float(s['y10']) for s in done]); p = np.array([s['p10'] for s in done]); base = float(y.mean())
    d = (base - y) ** 2 - (p - y) ** 2
    days = sorted({s['date'] for s in done}); di = {x: i for i, x in enumerate(days)}
    ci = _block_ci(d, [di[s['date']] // 5 for s in done])
    st = '유보' if ci is None or ci[0] <= 0 <= ci[1] else ('실력' if ci[0] > 0 else '역실력(기준률보다 나쁨)')
    return {'상태': st, '건수': len(done), '브라이어 개선 평균': round(float(d.mean()), 5), '95% 구간': ci,
            '규칙': '95% 구간이 0을 품으면 유보 — 결과를 보고 규칙을 바꾸지 않음'}


def skill_weeks(done):
    """주간 실력 곡선: 브라이어·기준률·동전·BSS·보정(예상 칸별 실제)·상승 포착률·무작위 기준 대비."""
    by = {}
    for s in done:
        y, w, _ = dt.date.fromisoformat(s['date']).isocalendar()
        by.setdefault(f'{y}-W{w:02d}', []).append(s)
    out = []
    rng = np.random.default_rng(1220)
    for wk, c in sorted(by.items()):
        y = np.array([float(x['y10']) for x in c]); p = np.array([x['p10'] for x in c]); xs = np.array([x['xs10'] for x in c])
        base = float(y.mean())
        bp, bb, bc = float(np.mean((p - y) ** 2)), float(np.mean((base - y) ** 2)), float(np.mean((0.5 - y) ** 2))
        cal = []
        for lo, hi in ((0, .46), (.46, .49), (.49, .52), (.52, .55), (.55, 1)):
            m = (p >= lo) & (p < hi)
            if m.any():
                cal.append({'예상': f'{lo:.2f}~{hi:.2f}', '건수': int(m.sum()), '예상%': round(float(p[m].mean()) * 100, 1), '실제%': round(float(y[m].mean()) * 100, 1)})
        big = xs >= 0.05   # 상승 포착: 10일 시장 대비 +5%↑ 사건 중 p가 그 주 기준률 이상이던 비율
        top = p >= np.median(p)
        sel = float(xs[top].mean()) if top.any() else None
        rnd = [float(xs[rng.choice(len(xs), int(top.sum()), replace=False)].mean()) for _ in range(500)] if top.any() and len(xs) > 1 else []
        out.append({'주': wk, '건수': len(c), '브라이어': round(bp, 4), '브라이어 기준률': round(bb, 4), '브라이어 동전': round(bc, 4),
                    'BSS%': round((1 - bp / bb) * 100, 2) if bb > 0 else None, '보정': cal,
                    '상승 포착률%': round(float((p[big] >= base).mean()) * 100, 1) if big.any() else None,
                    'p 위쪽 절반 10일 시장 대비%': round(sel * 100, 2) if sel is not None else None,
                    '무작위 기준 대비 자리%': round(float(np.mean([sel > r for r in rnd])) * 100, 1) if rnd else None})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['arm', 'score', 'retro'])
    ap.add_argument('--date')
    ap.add_argument('--force', action='store_true', help='이미 등록한 날을 다시 쓰거나 결과가 나온 뒤에 등록(뒤 등록은 late)')
    ap.add_argument('--since', default='2025-12-17')
    ap.add_argument('--dump', help='retro 사건별 파일 경로(깃 밖에)')
    a = ap.parse_args()
    D = Data()
    if a.cmd == 'arm':
        p, n = arm(D, a.date, a.force)
        print(f'등록 {n}개 → {os.path.relpath(p, HUB)}')
    elif a.cmd == 'score':
        c = score(D)
        print(f"닿음 {c['touched']} · 10일 채점 {c['scored10']}")
    else:
        r, per = retro(D, a.since)
        json.dump(r, open(os.path.join(HERE, 'retro.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if a.dump:   # 사건별(5MB 안팎) — 깃에 올리지 않음
            json.dump(per, open(a.dump, 'w', encoding='utf-8'), ensure_ascii=False)
        print(json.dumps(r['threshold'], ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
