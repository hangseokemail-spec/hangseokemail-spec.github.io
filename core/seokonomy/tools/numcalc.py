#!/usr/bin/env python3
"""석코노미 계산값을 허브 원자료에서 다시 계산해 공개 전 숫자 대조(numcheck)가 부를 수 있는 파일로 둔다.
2026-12-26, 석스님 "예외는 없어. 그리고 앞으론 이런 일 없게 미리미리 잘하자".

  python3 core/seokonomy/tools/numcalc.py run <토>      spec을 계산해 core/seokonomy/num/<토>.json에 씀. 하나라도 못 구하면 끝 코드 1
  python3 core/seokonomy/tools/numcalc.py check <토>    다시 계산해 num 파일·원고(hold) 숫자와 같은지 봄. 파일은 안 바꿈
  python3 core/seokonomy/tools/numcalc.py est <토> <야후 추정 파일…> --slot now|prev   쓸 회사의 추정 줄만 num/<토>.est.json에 담음

- 부르는 법: 원고 nums 칸의 tok에 json:core/seokonomy/num/<토>.json#items.<칸>.value|last|num1 (소수 자리에 맞춰 num0·num1·num2)
- 계산 줄은 core/seokonomy/num/<토>.spec.json 의 {"items": {"<칸>": {"fn": "...", "date": "기준일", "abs": 참이면 크기만}}}. 값은 적지 않는다.
- 발표 숫자는 여기 적지 않는다. core/data/facts.py에 원문 줄과 함께 넣고 fact:로 바로 부르거나 calc 안에서 fact(id)로 부른다.
함수: ret(T,a,b) rel(T,a,b) med_rel(업종,a,b) beat(업종,a,b) size(업종) est(T,7d|30d|60d) est_prev(T,30d) med_est(업종) up1(업종) down(업종)
      rev_up(T) rev_down(T) scan(업종,칸) scan_prev(업종,칸) scored() streak(300,끝날) fact(id) facthi(id)
      pub(판,칸[,-n]) = 잠근 브리프의 풀·카드 숫자(tok 있는 칸만), -n은 그 칸 최근 21거래일 줄의 뒤에서 n번째 · calc(식)
"""
import csv
import datetime as dt
import json
import math
import os
import re
import statistics as st
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'core', 'data'), os.path.join(ROOT, 'core', 'brief', 'tools')]
EX = {'7d': '7daysAgo', '30d': '30daysAgo', '60d': '60daysAgo'}
SCAN = {'ex4_med': ('price', 'ex4_med'), 'ex4_wo_top': ('spread', 'ex4_med_wo_top'), 'smh_corr': ('flags', 'smh_corr')}


def jl(*p):
    with open(os.path.join(ROOT, *p), encoding='utf-8') as f:
        return json.load(f)


class Calc:
    def __init__(self, sat):
        self.sat, self.c = sat, {}
        self.spec = jl('core', 'seokonomy', 'num', f'{sat}.spec.json')
        self.est_ = jl('core', 'seokonomy', 'num', f'{sat}.est.json')
        self.G = {k: v.split() for k, v in self.spec['groups'].items()}
        self.prev = (dt.date.fromisoformat(sat) - dt.timedelta(days=7)).isoformat()

    def px(self, t):
        if t not in self.c:
            if t.startswith('^') or t == 'RSP':     # 지수와 RSP는 일봉 묶음(시작일 + 날짜 간격)
                j = jl('stock', 'data', 'px', ('IDX_' + t[1:] if t[0] == '^' else t) + '.json')
                d = str(j['d0'])
                cur = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
                ds = [cur] if len(j['dd']) == len(j['c']) - 1 else []
                for x in j['dd']:
                    cur += dt.timedelta(days=x)
                    ds.append(cur)
                self.c[t] = {str(a): v for a, v in zip(ds, j['c'])}
            else:
                j = jl('chart', 'data', 't', f'{t}.json')['chart']
                self.c[t] = dict(zip(j['t'], j['c']))
        return self.c[t]

    def ret(self, t, a, b):
        p = self.px(t)
        return (p[b] / p[a] - 1) * 100

    def rel(self, t, a, b):
        return self.ret(t, a, b) - self.ret('SPY', a, b)

    def med_rel(self, g, a, b):
        return st.median(self.rel(t, a, b) for t in self.G[g])

    def beat(self, g, a, b):
        return sum(self.rel(t, a, b) > 0 for t in self.G[g])

    def size(self, g):
        return len(self.G[g])

    def _e(self, t, k, slot):
        y = self.est_[slot]['data'][t]['eps_trend']
        return (y['current'] - y[EX[k]]) / abs(y[EX[k]]) * 100

    def est(self, t, k):
        return self._e(t, k, 'now')

    def est_prev(self, t, k):
        return self._e(t, k, 'prev')

    def med_est(self, g):
        return st.median(self.est(t, '30d') for t in self.G[g])

    def up1(self, g):
        return sum(self.est(t, '30d') > 1 for t in self.G[g])

    def down(self, g):
        return sum(self.est(t, '30d') < 0 for t in self.G[g])

    def rev_up(self, t):
        return self.est_['now']['data'][t]['eps_revisions']['upLast30days']

    def rev_down(self, t):
        return self.est_['now']['data'][t]['eps_revisions']['downLast30days']

    def _scan(self, g, k, sat):
        r = next(x for x in jl('core', 'seokonomy', 'next', f'{sat}.json')['table'] if x['sub_ko'] == self.spec['scan_name'].get(g, g))
        a, b = SCAN[k]
        return r[a][b]

    def scan(self, g, k):
        return self._scan(g, k, self.sat)

    def scan_prev(self, g, k):
        return self._scan(g, k, self.prev)

    def scored(self):
        return jl('core', 'seokonomy', 'next', f'{self.sat}.json')['counts']['scored']

    def streak(self, n, end):
        """S&P 500 종목 가운데 하루에 n개 넘게 오른 날이 end까지 며칠 이어졌나."""
        with open(os.path.join(ROOT, 'chart', 'db', 'sp500.csv'), encoding='utf-8') as f:
            P = [self.px(r['Symbol'].replace('.', '-')) for r in csv.DictReader(f)]
        days = [d for d in sorted(self.px('SPY')) if d <= end]
        k = 0
        for a, b in zip(days[-2::-1], days[:0:-1]):
            if sum(b in p and a in p and p[b] > p[a] for p in P) <= int(n):
                break
            k += 1
        return k

    def _fact(self, i, col):
        import facts
        x, err = facts.get(i, self.spec['asof'])
        if err or x.get(col) is None:
            raise ValueError(err or f'{i} {col} 없음')
        return x[col]

    def fact(self, i):
        return self._fact(i, 'v')

    def facthi(self, i):
        return self._fact(i, 'hi')

    def pub(self, ed, k, back=None):
        n = jl('core', 'brief', 'locked', f'{ed}.json')['nums'][k]
        if not n.get('tok') or n.get('hold'):
            raise ValueError(f'{ed} {k}는 풀이나 카드에서 온 숫자가 아님')
        return n['mv']['line'][int(back)] if back else float(str(n['v']).replace(',', ''))

    CALL = re.compile(r'\b(ret|rel|med_rel|beat|size|est|est_prev|med_est|up1|down|rev_up|rev_down|scan|scan_prev|scored|streak|fact|facthi|pub)\(([^()]*)\)')

    def run(self, s):
        """바깥 calc(...)는 사칙과 min·max·abs·floor·mean만. 안쪽 함수는 원자료 값으로 바꾼 뒤 셈한다."""
        s = self.CALL.sub(lambda m: repr(float(getattr(self, m[1])(*[x.strip() for x in m[2].split(',') if x.strip()]))), s)
        s = re.sub(r'^calc\((.*)\)$', r'\1', s.strip())
        if re.sub(r'\b(min|max|abs|floor|mean)\b|\d(e-?\d+)?', '', s).strip(' .,+-*/()'):
            raise ValueError(f'못 읽는 식 {s[:80]}')
        return float(eval(s, {'__builtins__': {}}, {'min': min, 'max': max, 'abs': abs, 'floor': math.floor, 'mean': lambda *x: sum(x) / len(x)}))


def compute(sat):
    C, items, bad = Calc(sat), {}, []
    for k, x in C.spec['items'].items():
        try:
            v = C.run(x['fn'])
            items[k] = {'value': round(abs(v) if x.get('abs') else v, 6), 'date': x['date'], 'fn': x['fn']}
        except Exception as e:  # noqa: BLE001 — 못 구한 칸은 이름과 까닭을 남긴다
            bad.append((k, f'{type(e).__name__}: {e}'[:160]))
    return C, items, bad


def main(a):
    if a[:1] == ['est'] and len(a) >= 5:
        sat, files, slot = a[1], a[2:a.index('--slot')], a[a.index('--slot') + 1]
        spec = json.dumps(jl('core', 'seokonomy', 'num', f'{sat}.spec.json'), ensure_ascii=False)
        want, p = set(re.findall(r'[A-Z]{1,5}', spec)), os.path.join(ROOT, 'core', 'seokonomy', 'num', f'{sat}.est.json')
        out, box = (json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}), {'at': [], 'data': {}}
        for f in files:                       # 앞에 준 파일이 먼저(yf_est.json → yf_est_sp500.json)
            d = json.load(open(f, encoding='utf-8'))
            box['at'].append(d['at'])
            for t, x in d['data'].items():
                if t in want and t not in box['data'] and (x.get('eps_trend') or {}).get('+1y'):
                    box['data'][t] = {'eps_trend': x['eps_trend']['+1y'], 'eps_revisions': (x.get('eps_revisions') or {}).get('+1y')}
        out[slot] = box
        json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
        print(f'{slot} {len(box["data"])}곳 {box["at"]}')
        return 0
    if len(a) != 2 or a[0] not in ('run', 'check'):
        sys.exit(__doc__)
    C, items, bad = compute(a[1])
    out = os.path.join(ROOT, 'core', 'seokonomy', 'num', f'{a[1]}.json')
    for k, w in bad:
        print('못 구함', k, w)
    if a[0] == 'run':
        json.dump({'about': '석코노미 계산값. numcalc.py가 허브 원자료로 계산해 씀. 손으로 고치지 않는다', 'date': a[1], 'asof': C.spec['asof'], 'items': items},
                  open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'계산 {len(items)}칸 · 못 구함 {len(bad)}')
        return 1 if bad else 0
    old = json.load(open(out, encoding='utf-8'))['items']
    diff = [k for k in set(old) | set(items) if (old.get(k) or {}).get('value') != (items.get(k) or {}).get('value')]
    hold = os.path.join(ROOT, 'core', 'seokonomy', 'hold', a[1], 'seokonomy.json')
    nums = json.load(open(hold, encoding='utf-8'))['nums'] if os.path.exists(hold) else {}
    for k, n in nums.items():
        m = re.match(rf'json:core/seokonomy/num/{a[1]}\.json#items\.(\w+)\.value\|last\|num(\d)$', n.get('tok') or '')
        if m and (m[1] not in items or round(items[m[1]]['value'], int(m[2])) != n.get('v')):
            diff.append(f'원고 {k}')
    print(f'다시 계산 {len(items)}칸 · 다름 {len(diff)} · 못 구함 {len(bad)}', *sorted(diff)[:20])
    return 1 if diff or bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
