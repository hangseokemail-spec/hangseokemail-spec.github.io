#!/usr/bin/env python3
"""포트 v2 가상 회차 시험 — 12/24(목, 그 주 마지막 거래일·조기 마감) 앞뒤를 서버 순서대로 끝까지 돌려 본다(2026-12-22).

    python3 core/criteria/engine/sim_rounds.py      # 모든 장면 통과면 끝 코드 0

허브 stock/data/px를 /tmp로 복사해 가상 종가(12/21~12/24)를 덧붙이고, judge.py main을 --now·--px·--out·--notify-dir로 부른다.
실제 state.json·notify/out은 건드리지 않는다. 장면: 정상 · 자료 늦음 → 들어옴 · 한 자산 빠짐 · 하루 50% 튐 · 장중(확정 전) · 주중 회차.
"""
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PX = os.path.join(HUB, 'stock', 'data', 'px')
V2 = os.path.join(HUB, 'core', 'criteria', 'versions', '2026-12-v2.json')
V1 = os.path.join(HUB, 'core', 'criteria', 'versions', '2026-12-council.json')
cfg = json.load(open(V2, encoding='utf-8'))['portfolio_v2']
NAMES = sorted(set(cfg['rotation']['universe'] + cfg['core']['assets'] + ['BIL', 'SPY']))
DAYS = ['2026-12-21', '2026-12-22', '2026-12-23', '2026-12-24']


def make_px(root, upto, skip=(), mult=None, drift=None):
    """upto까지 가상 종가: 마지막 실제 종가 × (1 + drift[티커] × n). skip = {(티커, 날)} 빠뜨림, mult = {(티커, 날): 배}."""
    if os.path.exists(root):
        shutil.rmtree(root)
    shutil.copytree(PX, root)
    for t in NAMES:
        f = os.path.join(root, f'{t}.json')
        d = json.load(open(f))
        s = str(d['d0'])
        last = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])) + dt.timedelta(days=sum(d['dd']))
        c0 = d['c'][-1]
        for n, day in enumerate(DAYS, 1):
            x = dt.date.fromisoformat(day)
            if x > dt.date.fromisoformat(upto) or (t, day) in skip or x <= last:
                continue
            v = round(c0 * (1 + (drift or {}).get(t, 0.002) * n) * (mult or {}).get((t, day), 1.0), 4)
            d['dd'].append((x - last).days)
            d['c'].append(v)
            last = x
        json.dump(d, open(f, 'w'))


def run(px, now, out, nd):
    r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--now', now, '--px', px, '--out', out, '--notify-dir', nd],
                       capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(r.stderr[-800:])
    return r.stdout


def sheets(nd):
    return [open(f, encoding='utf-8').read() for f in sorted(glob.glob(os.path.join(nd, '*.md')))]


def fresh(tag, prev_state):
    base = f'/tmp/simv2/{tag}'
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base + '/nd')
    out = base + '/state.json'
    shutil.copy(prev_state, out)
    return base, out, base + '/nd'


def main():
    os.makedirs('/tmp/simv2', exist_ok=True)
    # 시작점: 지금 서버와 같은 상태(v2, 12/18 판, 전환 대기)
    start = '/tmp/simv2/start.json'
    shutil.copy(os.path.join(HUB, 'core', 'criteria', 'state.json'), start)
    st0 = json.load(open(start))
    assert st0.get('v') == 2 and st0.get('전환 대기'), '시작 상태가 v2·전환 대기여야 함'
    bad = 0

    def check(name, fn):
        nonlocal bad
        try:
            fn()
            print('통과', name)
        except AssertionError as e:
            bad += 1
            print('실패', name, e)

    def normal():
        b, out, nd = fresh('normal', start)
        for day, now in (('2026-12-21', '2026-12-22T06:55'), ('2026-12-22', '2026-12-23T06:55'), ('2026-12-23', '2026-12-24T06:55')):
            make_px(b + '/px', day)
            run(b + '/px', now, out, nd)
            s = json.load(open(out))
            assert s['asof'] == day and not s['v2']['점검일'] and s['주문'] == [] and s.get('전환 대기'), (day, s['asof'], s.get('전환 대기'))
        assert sheets(nd) == [], '주중엔 주문표 없음'
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T06:55', out, nd)
        s = json.load(open(out))
        sh = sheets(nd)
        assert s['asof'] == '2026-12-24' and s['v2']['점검일'] and s['v2']['확인']['통과'], s['v2'].get('확인')
        assert len(sh) == 1 and sh[0].startswith('[전환]') and '2026-12-28 종가 체결' in sh[0] and '확인: 종가 날짜 2026-12-24' in sh[0], sh
        run(b + '/px', '2026-12-25T07:40', out, nd)
        assert len(sheets(nd)) == 1, '같은 판은 한 번만'
        run(b + '/px', '2026-12-26T06:55', out, nd)
        assert len(sheets(nd)) == 1, '토요일 회차도 같은 판'

    def late():
        b, out, nd = fresh('late', start)
        make_px(b + '/px', '2026-12-23')
        run(b + '/px', '2026-12-24T06:55', out, nd)
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '확인 중' in sh[0] and '사고팔지 마세요' in sh[0] and '[바꿈]' not in sh[0] and '[축]' not in sh[0], sh
        s = json.load(open(out))
        assert s['주문'] == [] and s.get('확인 중'), s.get('확인 중')
        run(b + '/px', '2026-12-25T07:20', out, nd)
        assert len(sheets(nd)) == 1, '같은 까닭 확인 중은 한 번만'
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T07:40', out, nd)
        sh = sheets(nd)
        assert len(sh) == 2 and sh[1].startswith('[전환]') and '확인 중' not in sh[1], sh[-1]

    def missing_one():
        b, out, nd = fresh('miss', start)
        make_px(b + '/px', '2026-12-24', skip={('XLV', '2026-12-24')})
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '확인 중' in sh[0] and 'XLV' in sh[0], sh

    def jump():
        b, out, nd = fresh('jump', start)
        make_px(b + '/px', '2026-12-24', mult={('XLP', '2026-12-24'): 1.5})
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '확인 중' in sh[0] and 'XLP' in sh[0], sh

    def intraday():
        b, out, nd = fresh('intraday', start)
        make_px(b + '/px', '2026-12-24')     # 12/24 장중 값이 들어와 있어도
        run(b + '/px', '2026-12-24T23:30', out, nd)     # 미국 동부 09:30 — 확정 전
        s = json.load(open(out))
        assert s['asof'] == '2026-12-23' and sheets(nd) == [], (s['asof'], sheets(nd))
        run(b + '/px', '2026-12-25T03:10', out, nd)     # 동부 13:10 — 조기 마감 직후, 16:20 전이라 아직 기다림
        assert sheets(nd) == [], '16:15 전엔 확정으로 보지 않음'
        run(b + '/px', '2026-12-25T06:30', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and sh[0].startswith('[전환]'), sh

    def big_move():
        # 축이 바뀌는 판: SMH·QQQ가 크게 올라 200일선 위로 → [축] 절반 → 전부 둘
        b, out, nd = fresh('big', start)
        make_px(b + '/px', '2026-12-24', drift={'SMH': 0.04, 'QQQ': 0.01})
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        s = json.load(open(out))
        assert s['v2']['확인']['통과'] and len(sh) == 1, s['v2'].get('확인')
        assert '[축] SMH 절반 → 전부' in sh[0] and '[축] QQQ 절반 → 전부' in sh[0], sh[0]
        w = s['v2']['모델 몫']['규칙']
        assert abs(w['SMH'] - 0.4) < 1e-6 and abs(w['QQQ'] - 0.4) < 1e-6 and abs(sum(w.values()) - 1) < 1e-3, w

    def path_changed():
        # 지난 회차가 알린 판과 오늘 다시 돌린 판이 다르면(과거 자료 수정) 확인 중
        b, out, nd = fresh('path', start)
        make_px(b + '/px', '2026-12-23')
        run(b + '/px', '2026-12-24T06:55', out, nd)
        s = json.load(open(out))
        s['v2']['판']['held'] = ['XLE', 'XLP', 'USMV']
        json.dump(s, open(out, 'w'), ensure_ascii=False)
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '확인 중' in sh[0] and '지난 회차가 알린 판' in sh[0], sh

    for n, f in (('지난 판과 어긋남 → 확인 중', path_changed), ('정상 — 주중 조용, 12/25 아침 전환표 한 장', normal), ('자료 늦음 → 확인 중 → 들어오면 주문표', late),
                 ('한 자산 종가 빠짐 → 확인 중', missing_one), ('하루 50% 튐 → 확인 중', jump), ('장중·조기 마감 직후는 확정 전', intraday),
                 ('축 다시 전부로 — 주문 문구·몫 합 1', big_move)):
        check(n, f)
    print(f'{7 - bad}/7 통과')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
