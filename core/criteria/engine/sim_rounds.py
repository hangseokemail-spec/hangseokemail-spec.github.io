#!/usr/bin/env python3
"""포트 v2 가상 회차 시험 — 12/24(목, 그 주 마지막 거래일·조기 마감) 앞뒤를 서버 순서대로 끝까지 돌려 본다(2026-12-22).

    python3 core/criteria/engine/sim_rounds.py      # 모든 장면 통과면 끝 코드 0

얼린 시세(fixtures, 12/18까지)를 /tmp에 풀어 가상 종가(12/21~12/24)를 덧붙이고, judge.py main을 --now·--px·--out·--notify-dir로 부른다.
실제 state.json·notify/out은 건드리지 않는다. 장면: 정상 · 자료 늦음 → 들어옴 · 한 자산 빠짐 · 하루 50% 튐 · 장중(확정 전) · 주중 회차.
"""
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
V2 = os.path.join(HUB, 'core', 'criteria', 'versions', '2026-12-v2.json')
V1 = os.path.join(HUB, 'core', 'criteria', 'versions', '2026-12-council.json')
cfg = json.load(open(V2, encoding='utf-8'))['portfolio_v2']
NAMES = sorted(set(cfg['rotation']['universe'] + cfg['core']['assets'] + ['BIL', 'SPY']))
DAYS = ['2026-12-21', '2026-12-22', '2026-12-23', '2026-12-24']
sys.path.insert(0, HERE)
import port_v2 as P  # noqa: E402
import fixtures as FX  # noqa: E402
PX = '/tmp/simv2/px0'
shutil.rmtree(PX, ignore_errors=True)
FX.unpack(PX)
DIV_1222 = {t for t in NAMES if P.div_overdue(t, dt.date(2026, 12, 24), PX)[0]}


def make_px(root, upto, skip=(), mult=None, drift=None, nodiv=False):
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
            if day == '2026-12-22' and not nodiv and t in DIV_1222:   # 12월 배당락(지난해와 같은 때) — 자료에 들어온 것으로
                d.setdefault('dv', []).append([20261222, round(c0 * 0.004, 4)])
        json.dump(d, open(f, 'w'))


def add_days(px, gaps):
    # 마지막 종가를 그대로 이어 붙임(gaps = 앞 날과의 날 수)
    for t in NAMES:
        f = os.path.join(px, f'{t}.json'); x = json.load(open(f))
        for g in gaps:
            x['dd'].append(g); x['c'].append(x['c'][-1])
        json.dump(x, open(f, 'w'))


# 다른 원천(토스) 대조는 진짜 오늘 값을 읽음 — 가상 종가와 다르니 시험에서는 비워 둠(12/25, 첫 표 뒤 진짜 12/24 값이 생겨 깨짐)
SIM_ENV = {k: v for k, v in os.environ.items() if k not in ('GITHUB_TOKEN', 'GH_TOKEN', 'TOSS_LEDGER')}
SIM_ENV['TOSS_SHARE'] = '/tmp/simv2/no-toss'
# 옛 장면은 v2 규칙으로 고정 — 실제 current.json에 v2.1(12/31부터)이 들어가도 12/31을 넘는 장면이 바뀌지 않게. v2.1 장면은 cur21()로 따로
CUR_V2 = '/tmp/simv2/cur-v2.json'
os.makedirs('/tmp/simv2', exist_ok=True)
_c = json.load(open(os.path.join(HUB, 'core', 'criteria', 'current.json'), encoding='utf-8'))
_c['portfolio_v2'].pop('v21', None)
json.dump(_c, open(CUR_V2, 'w'), ensure_ascii=False)


def run(px, now, out, nd, cur=None):
    r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--now', now, '--px', px, '--out', out, '--notify-dir', nd]
                       + ['--cur', cur or CUR_V2], capture_output=True, text=True, env=SIM_ENV)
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
    # 시작점: 얼린 12/18 상태(v2, 12/18 판, 전환 대기) — 실제 state.json이 바뀌어도 그대로
    start = '/tmp/simv2/start.json'
    shutil.copy(FX.STATE, start)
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
        assert sheets(nd) == [], '미국 동부 18:00 전에는 자료 늦음을 알리지 않고 기다림'
        run(b + '/px', '2026-12-25T08:10', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '확인 중' in sh[0] and '사고팔지 마세요' in sh[0] and '[바꿈]' not in sh[0] and '[축]' not in sh[0], sh
        s = json.load(open(out))
        assert s['주문'] == [] and s.get('확인 중'), s.get('확인 중')
        run(b + '/px', '2026-12-25T08:40', out, nd)
        assert len(sheets(nd)) == 1, '같은 까닭 확인 중은 한 번만'
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T09:20', out, nd)
        sh = sheets(nd)
        assert len(sh) == 2 and sh[1].startswith('[전환]') and '확인 중' not in sh[1], sh[-1]

    def next_day_late():
        # 표를 보낸 뒤 다음 거래일(12/28) 종가가 늦은 화요일 아침 — 지난 점검일을 다시 막지 않음(오퍼스 1 재현). 기준 판이 어긋나면 그래도 막음
        b, out, nd = fresh('nextlate', start)
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T06:55', out, nd)
        for t in ('2026-12-29T06:55', '2026-12-29T08:10', '2026-12-29T12:00'):
            run(b + '/px', t, out, nd)
        s = json.load(open(out))
        assert len(sheets(nd)) == 1 and not s.get('확인 중') and s['보낸 점검일']['asof'] == '2026-12-24', sheets(nd)[-1]
        s['기준 판']['판']['held'] = ['XLE', 'XLP', 'USMV']; json.dump(s, open(out, 'w'), ensure_ascii=False)
        run(b + '/px', '2026-12-29T12:30', out, nd)
        assert '확인 중' in sheets(nd)[-1] and '점검일에 알린 판' in sheets(nd)[-1], '기준 판 대조는 계속'

    def before_first_check():
        # 지금(12/22 아침) 장면: v2 첫 판(12/18, 전환 대기)에서 12/21 종가가 늦음 — 아무것도 안 나감
        b, out, nd = fresh('firstlate', start)
        for t in ('2026-12-22T06:55', '2026-12-22T09:30'):
            run(PX, t, out, nd)
        assert sheets(nd) == [] and json.load(open(out)).get('전환 대기'), sheets(nd)

    def broken_then_fixed():
        # 자료 파일이 깨진 날·시험이 실패한 날 → '확인 중'이 하루 한 번, 전환 대기·기준 판은 그대로, 풀리면 한 줄
        b, out, nd = fresh('broken', start)
        make_px(b + '/px', '2026-12-22')
        good = open(b + '/px/XLV.json').read()
        open(b + '/px/XLV.json', 'w').write(good[:200])
        cmd = [sys.executable, os.path.join(HERE, 'judge.py'), '--cur', CUR_V2, '--px', b + '/px', '--out', out, '--notify-dir', nd, '--now']
        for t in ('2026-12-23T06:55', '2026-12-23T07:10'):
            assert subprocess.run(cmd + [t], capture_output=True, env=SIM_ENV).returncode == 1
        for t in ('2026-12-23T07:20', '2026-12-23T07:35'):
            assert subprocess.run(cmd + [t, '--hold', '경계 사례 시험 실패'], capture_output=True, env=SIM_ENV).returncode == 1
        sh = sheets(nd); s = json.load(open(out))
        assert len(sh) == 2 and '판정 코드 오류' in sh[0] and '경계 사례 시험 실패' in sh[1] and all('[바꿈]' not in x for x in sh), sh
        assert s.get('전환 대기') and s['기준 판'] == json.load(open(start))['기준 판'], '--hold가 옛 칸을 지우지 않음'
        open(b + '/px/XLV.json', 'w').write(good)
        run(b + '/px', '2026-12-23T08:10', out, nd)
        run(b + '/px', '2026-12-23T09:10', out, nd)
        s = json.load(open(out))
        assert len(sheets(nd)) == 3 and '오류가 풀렸습니다' in sheets(nd)[-1] and s.get('전환 대기') and not s.get('판정 오류'), sheets(nd)

    def trip_midweek():
        # 주중 급락으로 '평시 −30%'(실전 시작 12/21 종가 뒤 고점부터, 12/24 석스님)가 새로 켜짐 → 한 줄 한 번, 그 주 주문표에도 같은 줄
        b, out, nd = fresh('trip', start)
        drop = {t: -0.14 for t in ('SMH', 'QQQ', 'XLV', 'XLP', 'USMV')}
        make_px(b + '/px', '2026-12-22', drift=drop)
        run(b + '/px', '2026-12-23T06:55', out, nd)
        x = json.load(open(out))['v2']['틀릴 조건']
        sh = sheets(nd)     # 이만큼 빠지면 ②(SPY보다 뒤짐)는 켜져 한 줄 나감 — ①은 아직
        assert len(sh) == 1 and '새로 켜짐: ②' in sh[0] and '①' not in sh[0] and x['모델 고점 대비 %'] < -30 < x['실전 시작 뒤 모델 낙폭 %'], ('전체 고점 −30%로는 안 켜짐', sh, x)
        make_px(b + '/px', '2026-12-23', drift=drop)
        run(b + '/px', '2026-12-24T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 2 and '새로 켜짐: ①' in sh[1] and '주문 아님' in sh[1], sh
        make_px(b + '/px', '2026-12-24', drift=drop, mult={(t, '2026-12-24'): 0.58 / 0.44 for t in drop})   # 12/24는 제자리
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 3 and '틀릴 조건 켜짐: ①' in sh[2] and '축 70' not in sh[2], sh[-1]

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
        # 전환 주는 증감 줄 없이 맞출 몫 표 한 장(아스트라 12/25 ⑤ — 새 규칙으로 다시 돌린 '지난 몫'은 사람이 받은 목표가 아님)
        assert '맞출 몫' in sh[0] and '\n  SMH 40\n' in sh[0] and '\n  QQQ 40\n' in sh[0] and '[축]' not in sh[0] and '[유지]' not in sh[0], sh[0]
        w = s['v2']['모델 몫']['규칙']
        assert abs(w['SMH'] - 0.4) < 1e-6 and abs(w['QQQ'] - 0.4) < 1e-6 and abs(sum(w.values()) - 1) < 1e-3, w

    def path_changed():
        # 지난 회차가 알린 판과 오늘 다시 돌린 판이 다르면(과거 자료 수정) 확인 중
        b, out, nd = fresh('path', start)
        make_px(b + '/px', '2026-12-23')
        run(b + '/px', '2026-12-24T06:55', out, nd)
        s = json.load(open(out))
        s['기준 판']['판']['held'] = ['XLE', 'XLP', 'USMV']     # 과거 자료가 바뀌어 다시 돌린 12/18 판이 달라진 것과 같은 장면
        json.dump(s, open(out, 'w'), ensure_ascii=False)
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '확인 중' in sh[0] and '점검일에 알린 판' in sh[0], sh
        run(b + '/px', '2026-12-25T07:40', out, nd)
        run(b + '/px', '2026-12-26T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and json.load(open(out)).get('확인 중'), '사람이 확인할 때까지 저절로 안 풀림'
        r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--cur', CUR_V2, '--now', '2026-12-26T09:00', '--px', b + '/px', '--out', out, '--accept-board'],
                           capture_output=True, env=SIM_ENV, text=True)
        assert r.returncode == 0, r.stderr[-400:]
        s = json.load(open(out))
        assert s.get('맞춤 대기') and s.get('사람 풂') and s.get('전환 대기'), (s.get('맞춤 대기'), s.get('사람 풂'))
        # 사람이 푼 뒤 다음 회차 — 12/24 점검일 표(전환표)를 그제야 보냄, 계좌 표는 '맞춤'
        run(b + '/px', '2026-12-26T09:30', out, nd)
        sh = sheets(nd); s = json.load(open(out))
        assert len(sh) == 2 and '[전환]' in sh[-1] and ('맞출 몫' in sh[-1] or '맞춘 뒤 몫' in sh[-1]) and '[유지]' not in sh[-1], sh[-1]
        assert s['v2'].get('맞춤') and s['보낸 점검일']['asof'] == '2026-12-24' and not s.get('맞춤 대기') and not s.get('전환 대기'), s.get('보낸 점검일')
        assert '점검일 판' not in s['v2'], '공개 파일에 옛 판 싣지 않음'
        run(b + '/px', '2026-12-26T10:00', out, nd)
        assert len(sheets(nd)) == 2, '한 번만'

    def accept_after_transition():
        # 전환표를 보낸 뒤 판이 어긋나 사람이 풀면, 다음 점검일은 변화가 없어도 [맞춤] 표
        b, out, nd = fresh('accept2', start)
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T06:55', out, nd)
        s = json.load(open(out)); s['기준 판']['판']['held'] = ['XLE', 'XLP', 'USMV']; json.dump(s, open(out, 'w'), ensure_ascii=False)
        add_days(b + '/px', [4, 1, 1, 1])
        for t in NAMES:
            if t not in DIV_1222 and P.div_overdue(t, dt.date(2026, 12, 31), PX)[0]:
                f = os.path.join(b + '/px', f'{t}.json'); x = json.load(open(f))
                x.setdefault('dv', []).append([20261224, round(x['c'][-1] * 0.004, 4)]); json.dump(x, open(f, 'w'))
        run(b + '/px', '2027-01-01T07:00', out, nd)
        assert json.load(open(out)).get('확인 중') and '확인 중' in sheets(nd)[-1]
        r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--cur', CUR_V2, '--now', '2027-01-01T09:00', '--px', b + '/px', '--out', out, '--accept-board'],
                           capture_output=True, env=SIM_ENV, text=True)
        assert r.returncode == 0, r.stderr[-400:]
        run(b + '/px', '2027-01-01T09:30', out, nd)   # 체결(1/4) 전에 풀었으니 이 점검일 표를 바로 [맞춤]으로
        sh = sheets(nd)[-1]; s = json.load(open(out))
        assert '[맞춤]' in sh and '맞출 몫' in sh and '[유지]' not in sh and '[전환] 기준판 v1' not in sh, sh
        assert not s.get('맞춤 대기') and s['v2'].get('맞춤') and s['보낸 점검일']['asof'] == '2026-12-31', s

    def broken_files():
        # --no-notify로 점검일을 돌려도 '보냄'이 안 남고 다음 정식 회차가 전환표를 냄 · 상태 파일 깨짐·SPY 깨짐은 '확인 중'
        b, out, nd = fresh('broken', start)
        make_px(b + '/px', '2026-12-24')
        r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--cur', CUR_V2, '--now', '2026-12-25T06:55', '--px', b + '/px', '--out', out, '--no-notify'],
                           capture_output=True, env=SIM_ENV, text=True)
        assert r.returncode == 0 and not json.load(open(out)).get('보낸 점검일') or json.load(open(out))['보낸 점검일']['asof'] != '2026-12-24', r.stdout
        run(b + '/px', '2026-12-25T07:00', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '[전환]' in sh[0], sh
        good = open(out).read()
        open(out, 'w').write(good[:200])   # 깨진 상태 파일
        r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--cur', CUR_V2, '--now', '2026-12-25T07:40', '--px', b + '/px', '--out', out, '--notify-dir', nd],
                           capture_output=True, env=SIM_ENV, text=True)
        sh = sheets(nd)
        assert r.returncode == 1 and len(sh) == 2 and '확인 중' in sh[-1] and '상태 파일' in sh[-1] and open(out).read() == good[:200], (r.stdout, sh[-1])
        open(out, 'w').write(good)
        spy = b + '/px/SPY.json'; ok = open(spy).read(); open(spy, 'w').write('{')
        r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--cur', CUR_V2, '--now', '2026-12-25T08:00', '--px', b + '/px', '--out', out, '--notify-dir', nd],
                           capture_output=True, env=SIM_ENV, text=True)
        sh = sheets(nd)
        assert r.returncode != 0 and len(sh) == 3 and '확인 중' in sh[-1], (r.returncode, sh[-1])
        open(spy, 'w').write(ok)

    def crash_and_reread():
        # 표를 쓰고 상태 저장 전에 멈춤 → 다시 돌아도 같은 표 한 장 · 첫 표 뒤 상태 파일 잠깐 깨짐 → 확인 중 → 풀리면 '앞서 보낸 주문표 그대로'
        b, out, nd = fresh('crash', start)
        make_px(b + '/px', '2026-12-24')
        before = open(out).read()
        run(b + '/px', '2026-12-25T06:55', out, nd)
        after = open(out).read()
        open(out, 'w').write(before)   # 상태 저장 전에 멈춘 것과 같음
        run(b + '/px', '2026-12-25T07:10', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '[전환]' in sh[0], [x[:60] for x in sh]
        open(out, 'w').write(after)
        open(out, 'w').write(after[:100])
        r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--cur', CUR_V2, '--now', '2026-12-25T07:40', '--px', b + '/px', '--out', out, '--notify-dir', nd],
                           capture_output=True, env=SIM_ENV, text=True)
        assert r.returncode == 1 and json.load(open(os.path.join(b, 'hold.json')))['확인 중']
        open(out, 'w').write(after)
        run(b + '/px', '2026-12-25T08:00', out, nd)
        sh = sheets(nd)
        assert len(sh) == 3 and '확인 중' in sh[1] and '앞서 보낸 이 점검일 주문표 그대로' in sh[2], [x[:80] for x in sh]
        assert not json.load(open(os.path.join(b, 'hold.json')))['확인 중']
        run(b + '/px', '2026-12-25T08:30', out, nd)
        assert len(sheets(nd)) == 3

    def repeat_hold_and_back():
        # 같은 까닭의 '확인 중'이 풀렸다 또 나도 다시 알림 · 자료가 보낸 점검일보다 앞으로 되돌아가면 확인 중·계좌 표 거둠 · div_ok가 목록 모양이어도 말없이 안 죽음
        b, out, nd = fresh('repeat', start)
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T06:55', out, nd)
        for i, tm in enumerate(('07:10', '07:20', '07:30', '07:40')):
            make_px(b + '/px', '2026-12-24', skip={('XLV', '2026-12-24')} if i % 2 == 0 else ())
            run(b + '/px', f'2026-12-25T{tm}', out, nd)
        sh = sheets(nd)
        assert len(sh) == 5 and sum('확인 중' in x for x in sh) == 2 and sum('확인 끝' in x for x in sh) == 2, [x[:50] for x in sh]
        make_px(b + '/px', '2026-12-23')   # 자료가 12/23으로 되돌아감
        run(b + '/px', '2026-12-25T08:00', out, nd)
        st = json.load(open(out))
        assert st.get('확인 중') and '되돌아감' in sheets(nd)[-1], sheets(nd)[-1][:200]
        d = os.path.join(HUB, 'core', 'criteria', 'div_ok.json'); keep = open(d).read() if os.path.exists(d) else None
        try:
            open(d, 'w').write('["DBC"]')
            b2, out2, nd2 = fresh('divlist', start)
            make_px(b2 + '/px', '2026-12-24')
            run(b2 + '/px', '2026-12-25T06:55', out2, nd2)
            assert len(sheets(nd2)) == 1
        finally:
            if keep is None:
                os.unlink(d)
            else:
                open(d, 'w').write(keep)

    def missed_check():
        # 12/24 점검일 자료가 12/28까지 안 오다 한꺼번에 들어오면 → 지나간 점검일 확인 중
        b, out, nd = fresh('missed', start)
        make_px(b + '/px', '2026-12-23')
        run(b + '/px', '2026-12-24T06:55', out, nd)
        make_px(b + '/px', '2026-12-24')
        d = json.load(open(b + '/px/SPY.json'))
        add_days(b + '/px', [4])   # 12/28
        run(b + '/px', '2026-12-29T07:00', out, nd)
        sh = sheets(nd)
        assert sh and '확인 중' in sh[-1] and '보내지 못한 채 지나감' in sh[-1] and '[바꿈]' not in sh[-1], sh
        # 다음 점검일(12/31)이 와도 저절로 안 풀림
        add_days(b + '/px', [1, 1, 1])   # 12/29·30·31
        run(b + '/px', '2027-01-01T07:00', out, nd)
        s = json.load(open(out))
        assert s.get('확인 중') and '[바꿈]' not in sheets(nd)[-1] and '[유지]' not in sheets(nd)[-1], sheets(nd)[-1]
        assert '점검일 판' not in s['v2']

    def ledger_tables():
        # 전환 주 계좌 표 = 맞춤, 원화 현금 있는 가짜 계좌 = 표 못 만듦
        b = '/tmp/simv2/ledger'
        shutil.rmtree(b, ignore_errors=True)
        os.makedirs(b + '/wealth/db')
        json.dump({'accounts': [{'id': 'x1', 'rule': True}, {'id': 'x2', 'rule': True}]}, open(b + '/wealth/db/accounts.json', 'w'))
        json.dump({'accounts': {'x1': {'updated': '2026-12-22T06:00', 'cash': {'USD': 1000}, 'holdings': [{'ticker': 'XLV', 'qty': 10.5, 'cur': 'USD'}, {'ticker': 'XLK', 'qty': 7, 'cur': 'USD'}, {'ticker': 'GLD', 'qty': 3, 'cur': 'USD'}]},
                                'x2': {'updated': '2026-12-22T06:00', 'cash': {'KRW': 500000}, 'holdings': [{'ticker': 'XLV', 'qty': 10, 'cur': 'USD'}]}}},
                  open(b + '/wealth/db/holdings.json', 'w'))
        hub = b + '/hub'
        os.makedirs(hub + '/stock/data', exist_ok=True)
        PXN = '/tmp/simv2/normal/px'
        os.makedirs(hub + '/core/criteria', exist_ok=True)
        shutil.copy(V2, hub + '/core/criteria/current.json')
        if not os.path.exists('/tmp/simv2/normal/state.json'):
            normal()
        shutil.copytree(PXN, hub + '/stock/data/px')
        shutil.copy(PXN + '/XLV.json', hub + '/stock/data/px/XLK.json')     # 규칙 밖 종목(AI 묶음이라 회전에서 뺀 것)도 그날 종가가 있게
        r = subprocess.run([sys.executable, os.path.join(HERE, 'ledger_orders.py'), '--ledger', b, '--hub', hub, '--state', '/tmp/simv2/normal/state.json'],
                           capture_output=True, env=SIM_ENV, text=True)
        assert r.returncode == 0, r.stderr[-400:]
        o = json.load(open(b + '/wealth/db/criteria_orders/2026-12-24.json'))
        t = {x['account']: x for x in o['표']}
        assert '맞춤' in o['뜻'] and '참고만' not in o['뜻'], o['뜻']
        assert 'rows' in t['x1'] and t['x1']['평가액(달러)'] > 1000 and any(r['지금 수량'] == 10.5 for r in t['x1']['rows'])
        assert '표 못 만듦' in t['x2'] and 'rows' not in t['x2'], t['x2']
        x = {r['ticker']: r for r in t['x1']['rows']}; tb = t['x1']
        assert x['XLK']['목표 수량'] == 0 and x['XLK']['목표 수량(규칙 밖 유지)'] == 7 and x['XLK']['차이(규칙 밖 유지)'] == 0 and '규칙 밖' in x['XLK']['note'], x['XLK']
        assert x['GLD']['차이'] == x['GLD']['차이(규칙 밖 유지)'] == -3 and '규칙 밖' not in x['GLD']['note'], ('v2 자산인데 몫 0이면 두 쪽 다 덜기', x['GLD'])
        assert abs(tb['규칙 자금(규칙 밖 유지, 달러)'] + 7 * x['XLK']['종가'] - tb['평가액(달러)']) < 0.02
        assert sum(r['목표 수량(규칙 밖 유지)'] * r['종가'] for r in tb['rows']) <= tb['평가액(달러)'], '규칙 밖을 두고도 자금 안'
        # 잔고 캡처만 새로 와도 표를 다시 만듦, 그대로면 안 건드림
        h = json.load(open(b + '/wealth/db/holdings.json')); h['accounts']['x1']['holdings'][0]['qty'] = 12
        json.dump(h, open(b + '/wealth/db/holdings.json', 'w'))
        args = [sys.executable, os.path.join(HERE, 'ledger_orders.py'), '--ledger', b, '--hub', hub, '--state', '/tmp/simv2/normal/state.json']
        r = subprocess.run(args, capture_output=True, env=SIM_ENV, text=True); assert r.returncode == 0, r.stderr[-400:]
        o = json.load(open(b + '/wealth/db/criteria_orders/2026-12-24.json'))
        assert any(x['지금 수량'] == 12 for x in {x['account']: x for x in o['표']}['x1']['rows']), '새 잔고 반영'
        r = subprocess.run(args, capture_output=True, env=SIM_ENV, text=True)
        assert '그대로' in r.stdout, r.stdout
        # 종가 파일이 바뀌면(늦은 정정) 다시 만듦
        f = hub + '/stock/data/px/XLV.json'; x = json.load(open(f)); x['c'][-1] = round(x['c'][-1] * 1.01, 4); json.dump(x, open(f, 'w'))
        r = subprocess.run(args, capture_output=True, env=SIM_ENV, text=True)
        assert '그대로' not in r.stdout, r.stdout
        # 판정이 '확인 중'이 되면 옛 표를 거둠
        st = json.load(open('/tmp/simv2/normal/state.json')); st['확인 중'] = {'날': st['asof'], '까닭': ['시험']}
        json.dump(st, open(b + '/hold_state.json', 'w'), ensure_ascii=False)
        r = subprocess.run(args[:-1] + [b + '/hold_state.json'], capture_output=True, env=SIM_ENV, text=True)
        o = json.load(open(b + '/wealth/db/criteria_orders/2026-12-24.json'))
        assert '거둠' in o['뜻'] and o['표'] == [], o
        # 상태 파일이 깨져 '확인 중'(hold.json)이면 마지막 표를 거둠
        r = subprocess.run(args, capture_output=True, env=SIM_ENV, text=True)   # 정상 state로 다시 만듦
        assert json.load(open(b + '/wealth/db/criteria_orders/2026-12-24.json'))['표']
        os.makedirs(b + '/brk', exist_ok=True)
        open(b + '/brk/state.json', 'w').write('{')
        json.dump({'확인 중': True, '갈래': 'early', '까닭': '시험', '날': '20261225'}, open(b + '/brk/hold.json', 'w'), ensure_ascii=False)
        r = subprocess.run(args[:-1] + [b + '/brk/state.json'], capture_output=True, env=SIM_ENV, text=True)
        o = json.load(open(b + '/wealth/db/criteria_orders/2026-12-24.json'))
        assert '거둠' in o['뜻'] and o['표'] == [], (r.stdout, r.stderr[-300:])

    def hold_after_send():
        # 주문표를 보낸 뒤 확인이 막혔다 풀리면 → '확인 중' 한 장, '확인 끝' 한 줄, 주문표 다시 안 보냄
        b, out, nd = fresh('holdsend', start)
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T06:55', out, nd)
        make_px(b + '/px', '2026-12-24', skip={('XLV', '2026-12-24')})
        run(b + '/px', '2026-12-25T07:40', out, nd)
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T08:20', out, nd)
        sh = sheets(nd); s = json.load(open(out))
        assert len(sh) == 3 and '[전환]' in sh[0] and '확인 중' in sh[1] and '확인 끝' in sh[2] and '[유지]' not in sh[2], sh
        assert s['보낸 점검일']['asof'] == '2026-12-24' and s['v2'].get('맞춤') and not s.get('확인 중'), s.get('보낸 점검일')
        run(b + '/px', '2026-12-25T09:00', out, nd)
        assert len(sheets(nd)) == 3

    def early_jump():
        # 점검일 앞 주중(12/22)에 하루 50% 튄 값 → 12/25 아침 확인 중
        b, out, nd = fresh('earlyjump', start)
        make_px(b + '/px', '2026-12-24', mult={('USO', '2026-12-22'): 1.5})
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '확인 중' in sh[0] and '지난 점검일 뒤' in sh[0] and 'USO' in sh[0], sh

    def second_run_same_day():
        b, out, nd = fresh('second', start)
        make_px(b + '/px', '2026-12-24')
        run(b + '/px', '2026-12-25T06:55', out, nd)
        run(b + '/px', '2026-12-25T06:56', out, nd)
        s = json.load(open(out))
        assert len(sheets(nd)) == 1 and s['기준 판']['asof'] == '2026-12-24', s.get('기준 판')

    def div_missing():
        b, out, nd = fresh('div', start)
        make_px(b + '/px', '2026-12-24', nodiv=True)
        run(b + '/px', '2026-12-25T06:55', out, nd)
        sh = sheets(nd)
        assert len(sh) == 1 and '배당 반영 확인 중' in sh[0] and '[전환]' not in sh[0], sh

    def cur21(on_from):
        # current.json에 v2.1 칸을 넣은 가짜 기준판(실제 파일은 그대로) — on_from 날 자료부터 v2.1
        c = json.load(open(os.path.join(HUB, 'core', 'criteria', 'current.json'), encoding='utf-8'))
        c['portfolio_v2']['v21'] = {'on_from': on_from, 'defense': ['TLT', 'IEF', 'LQD', 'TIP', 'GLD'], 'removed': ['USO', 'DBC', 'SLV', 'HYG'],
                                    'equity_filler': 'SPY', 'stages': [[-0.12, -0.04], [-0.17, -0.08], [-0.22, -0.12]]}
        f = f'/tmp/simv2/cur21-{on_from}.json'
        tmp = f'{f}.{os.getpid()}.{threading.get_ident()}'
        json.dump(c, open(tmp, 'w'), ensure_ascii=False)
        os.replace(tmp, f)   # 나란히 도는 장면이 반쯤 쓴 파일을 읽지 않게
        return f

    def v21_switch():
        # 12/31 점검일부터 v2.1 — 12/25 v2 표 뒤 12/28~31 → 1/1 아침 [전환] v2 → v2.1 한 장, 체결 1/4(새해 휴장 넘김), 옛 기준 판 대조 건너뜀
        if not os.path.exists('/tmp/simv2/normal/state.json'):
            normal()
        b, out, nd = fresh('v21switch', '/tmp/simv2/normal/state.json')
        shutil.copytree('/tmp/simv2/normal/px', b + '/px')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1])   # 12/28·29 — 아직 v2
        run(b + '/px', '2026-12-30T06:55', out, nd, cur)
        s = json.load(open(out))
        assert s['v2'].get('규칙') == 'v2' and sheets(nd) == [], (s['v2'].get('규칙'), sheets(nd))
        add_days(b + '/px', [1, 1])   # 12/30·31
        run(b + '/px', '2027-01-01T06:55', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert s['asof'] == '2026-12-31' and s['v2'].get('규칙') == 'v2.1' and s['v2']['점검일'] and s['v2']['확인']['통과'], s['v2'].get('확인')
        assert len(sh) == 1 and sh[0].startswith('[전환] 포트 v2 → v2.1') and '2026-12-31 종가 판정 → 2027-01-04 종가 체결' in sh[0], sh
        assert '규칙 바뀜(v2 → v2.1)' in sh[0] and '[단계] 0/3' in sh[0] and 'USO' not in sh[0].split('후보에서 빠짐')[1], sh[0]
        assert s['기준 판']['규칙'] == 'v2.1' and s['체결일'] == '2027-01-04', (s['기준 판'].get('규칙'), s.get('체결일'))
        run(b + '/px', '2027-01-02T06:55', out, nd, cur)   # 다시 돌려도(재시작) 같은 판은 한 번만, 체결일 그대로
        s = json.load(open(out))
        assert len(sheets(nd)) == 1 and s['체결일'] == '2027-01-04' and not s.get('전환 대기'), (len(sheets(nd)), s.get('체결일'))

    def v21_missed():
        # 규칙이 바뀌는 12/31이어도 못 보낸 점검일(12/24) 확인은 그대로 — 판 대조만 건너뜀
        b, out, nd = fresh('v21missed', start)
        make_px(b + '/px', '2026-12-23')
        run(b + '/px', '2026-12-24T06:55', out, nd)
        make_px(b + '/px', '2026-12-24')
        add_days(b + '/px', [4, 1, 1, 1])   # 12/28~31
        run(b + '/px', '2027-01-01T07:00', out, nd, cur21('2026-12-31'))
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and sh and '2026-12-24 점검일 주문표를 보내지 못한 채 지나감' in sh[-1] and '[전환]' not in sh[-1], sh

    def from_normal(tag):
        if not os.path.exists('/tmp/simv2/normal/state.json'):
            normal()
        b, out, nd = fresh(tag, '/tmp/simv2/normal/state.json')
        shutil.copytree('/tmp/simv2/normal/px', b + '/px')
        return b, out, nd

    def drop_last(px, t):
        # 한 자산의 마지막 종가 한 줄을 뺌(늦게 들어오는 것처럼) — 돌려 넣을 값을 돌려줌
        f = os.path.join(px, f'{t}.json'); x = json.load(open(f))
        keep = (x['dd'].pop(), x['c'].pop())
        json.dump(x, open(f, 'w'))
        return keep

    def put_back(px, t, keep):
        f = os.path.join(px, f'{t}.json'); x = json.load(open(f))
        x['dd'].append(keep[0]); x['c'].append(keep[1])
        json.dump(x, open(f, 'w'))

    def v21_hold_then_fix():
        # 아스트라 12/25 시험 1: 12/31 XLV 빠짐 → 확인 중 → 들어옴 → 같은 날 다시: 전환표 한 장([유지] 없음), 맞춤, 1/4 체결
        b, out, nd = from_normal('v21hold')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1])
        keep = drop_last(b + '/px', 'XLV')
        run(b + '/px', '2027-01-01T08:10', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and len(sh) == 1 and '확인 중' in sh[0] and 'XLV' in sh[0], sh
        assert s['기준 판']['asof'] == '2026-12-24' and s['기준 판'].get('규칙', 'v2') == 'v2' and s['보낸 점검일']['asof'] == '2026-12-24', (s['기준 판'], s.get('보낸 점검일'))
        put_back(b + '/px', 'XLV', keep)
        run(b + '/px', '2027-01-01T08:40', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert len(sh) == 2 and sh[1].startswith('[전환] 포트 v2 → v2.1') and '[유지]' not in sh[1] and '맞출 몫' in sh[1], sh[-1]
        assert s['v2']['맞춤'] and s['체결일'] == '2027-01-04' and s['기준 판']['규칙'] == 'v2.1' and not s.get('전환 대기'), s.get('기준 판')
        run(b + '/px', '2027-01-01T09:10', out, nd, cur)
        assert len(sheets(nd)) == 2, '더 보내지 않음'

    def v21_skip_first():
        # 아스트라 12/25 시험 2: 12/31 회차를 건너뛰고 1/4 종가 뒤 재시작 → 12/31 못 보냄으로 막힘, 기준 판 v2 그대로, 다음 점검일에도 안 풀림
        b, out, nd = from_normal('v21skip')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1, 4])   # 12/28~31, 1/4
        run(b + '/px', '2027-01-05T08:10', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and sh and '2026-12-31 점검일 주문표를 보내지 못한 채 지나감' in sh[-1] and '[전환]' not in sh[-1], sh
        assert s['기준 판']['asof'] == '2026-12-24' and s['기준 판'].get('규칙', 'v2') == 'v2', s['기준 판']
        add_days(b + '/px', [1, 1, 1, 1])   # 1/5~8(1/8 = 주 마지막)
        run(b + '/px', '2027-01-09T08:10', out, nd, cur)
        s = json.load(open(out))
        assert s.get('확인 중') and '[전환]' not in sheets(nd)[-1] and s['기준 판']['asof'] == '2026-12-24', sheets(nd)[-1]

    def v21_skip_accept():
        # 아스트라 3차 시험 3: 12/31 못 보냄 → 1/5 아침 사람이 --accept-board → 09:20 '확인 끝 — 맞춤표는 다음 점검일' 한 장 → 1/8 점검일에 [전환] 맞출 몫
        b, out, nd = from_normal('v21skipacc')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1, 4])   # 12/28~31, 1/4
        run(b + '/px', '2027-01-05T08:10', out, nd, cur)
        assert json.load(open(out)).get('확인 중')
        r = subprocess.run([sys.executable, os.path.join(HERE, 'judge.py'), '--cur', cur, '--now', '2027-01-05T09:00', '--px', b + '/px', '--out', out, '--accept-board'],
                           capture_output=True, env=SIM_ENV, text=True)
        assert r.returncode == 0, r.stderr[-400:]
        n = len(sheets(nd))
        run(b + '/px', '2027-01-05T09:20', out, nd, cur)
        sh = sheets(nd)[n:]
        assert len(sh) == 1 and '확인 끝' in sh[0] and '다음 점검일' in sh[0] and '맞출 몫(규칙 값' not in sh[0], sh
        run(b + '/px', '2027-01-05T09:50', out, nd, cur)
        assert len(sheets(nd)) == n + 1 and not json.load(open(out)).get('사람 풂'), '한 번만'
        add_days(b + '/px', [1, 1, 1, 1])   # 1/5~8
        run(b + '/px', '2027-01-09T08:10', out, nd, cur)
        sh = sheets(nd); s = json.load(open(out))
        assert sh[-1].startswith('[전환] 포트 v2 → v2.1') and '맞출 몫' in sh[-1] and s['v2']['맞춤'] and s['보낸 점검일']['규칙'] == 'v2.1', sh[-1]

    def judge_cmd(b, out, cur, now, *extra, nd=None, env=None):
        cmd = [sys.executable, os.path.join(HERE, 'judge.py'), '--cur', cur, '--now', now, '--px', b + '/px', '--out', out] + (['--notify-dir', nd] if nd else []) + list(extra)
        return subprocess.run(cmd, capture_output=True, env={**SIM_ENV, **(env or {})}, text=True)

    def proj_copy(tag, add=(), drop=()):
        # 휴장 달력을 잘못 적은 사본(실제 projects.json은 건드리지 않음)
        j = json.load(open(os.path.join(HUB, 'projects.json'), encoding='utf-8'))
        c = [d for d in j['usMarketClosed'] if d not in drop] + list(add)
        f = f'/tmp/simv2/proj-{tag}.json'
        json.dump({'usMarketClosed': c}, open(f, 'w'))
        return {'JUDGE_PROJECTS': f}

    def held_why(out):
        return ' '.join((json.load(open(out)).get('확인 중') or {}).get('까닭') or [])

    def sent_1231(tag):
        # 12/31 전환표를 정상으로 보낸 상태(체결 1/4)
        b, out, nd = from_normal(tag)
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1])
        run(b + '/px', '2027-01-01T08:10', out, nd, cur)
        assert json.load(open(out))['보낸 점검일']['asof'] == '2026-12-31'
        return b, out, nd, cur

    def v21_hold_no_false_ok():
        # 3차 시험 1: 전환표 보냄 → XLV 빠짐 → 확인 중 → --hold → XLV 여전히 없음 → '확인 끝'이 나가면 안 됨
        b, out, nd, cur = sent_1231('v21nofalse')
        keep = drop_last(b + '/px', 'XLV')
        run(b + '/px', '2027-01-01T09:00', out, nd, cur)
        assert judge_cmd(b, out, cur, '2027-01-01T09:10', '--hold', '경계 사례 시험 실패', nd=nd).returncode == 1
        n = len(sheets(nd))
        run(b + '/px', '2027-01-01T09:20', out, nd, cur)
        sh = sheets(nd)[n:]
        assert not any('확인 끝' in x for x in sh) and json.load(open(out)).get('확인 중'), sh
        put_back(b + '/px', 'XLV', keep)

    def v21_prefill_hold():
        # 3차 시험 2: 전환표 보냄 → 체결(1/4) 전 막힘 → 1/4 지난 뒤 풀려도 실제 체결 확인 전엔 막음([유지] 금지) → --fill-ok 뒤 확인 끝
        b, out, nd, cur = sent_1231('v21prefill')
        keep = drop_last(b + '/px', 'XLV')
        run(b + '/px', '2027-01-01T09:00', out, nd, cur)
        assert json.load(open(out)).get('체결 확인 대기', {}).get('체결일') == '2027-01-04'
        put_back(b + '/px', 'XLV', keep)
        add_days(b + '/px', [4])   # 1/4
        run(b + '/px', '2027-01-05T08:10', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and '실제 계좌 체결 여부 확인 필요' in sh[-1] and '[유지]' not in sh[-1], sh[-1]
        assert judge_cmd(b, out, cur, '2027-01-05T09:00', '--fill-ok').returncode == 0
        run(b + '/px', '2027-01-05T09:20', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert not s.get('확인 중') and not s.get('체결 확인 대기') and '확인 끝' in sh[-1], sh[-1]

    def v21_prefill_cmd_hold():
        # 4차 G: 전환표 뒤 체결 전 --hold(시험 실패) → 1/4 지난 뒤 [유지]·'새 주문 없음' 금지, 실제 체결 확인까지 막음
        b, out, nd, cur = sent_1231('v21g')
        assert judge_cmd(b, out, cur, '2027-01-04T10:00', '--hold', '경계 사례 시험 실패', nd=nd).returncode == 1
        assert json.load(open(out)).get('체결 확인 대기', {}).get('체결일') == '2027-01-04'
        add_days(b + '/px', [4])
        run(b + '/px', '2027-01-05T08:30', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and '체결 여부 확인 필요' in sh[-1] and '새 주문 없음' not in sh[-1], sh[-1]

    def v21_prefill_early():
        # 4차 H: 체결 전 설정 파일을 못 읽은 날(early_hold, 상태 안 건드림)도 같음
        b, out, nd, cur = sent_1231('v21h')
        broken = b + '/broken.json'
        open(broken, 'w').write('{')
        assert judge_cmd(b, out, broken, '2027-01-04T10:00', nd=nd).returncode != 0
        add_days(b + '/px', [4])
        run(b + '/px', '2027-01-05T08:30', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and '체결 여부 확인 필요' in sh[-1] and '새 주문 없음' not in sh[-1], sh[-1]

    def v21_fill_missed():
        # 4차 I: 안 샀으면 --fill-missed → 확인 끝 한 줄(넣지 않음) → 다음 점검일에 [맞춤] 규칙 몫([유지] 아님)
        b, out, nd, cur = sent_1231('v21i')
        keep = drop_last(b + '/px', 'XLV')
        run(b + '/px', '2027-01-01T09:00', out, nd, cur)
        put_back(b + '/px', 'XLV', keep)
        add_days(b + '/px', [4])
        run(b + '/px', '2027-01-05T08:10', out, nd, cur)
        assert judge_cmd(b, out, cur, '2027-01-05T09:00', '--fill-ok', '--fill-missed').returncode != 0
        assert judge_cmd(b, out, cur, '2027-01-05T09:00', '--fill-missed').returncode == 0
        assert judge_cmd(b, out, cur, '2027-01-05T09:01', '--fill-missed').returncode == 1   # 두 번은 없음
        run(b + '/px', '2027-01-05T09:20', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert not s.get('확인 중') and '미체결 또는 일부 체결' in sh[-1] and '다음 점검일' in sh[-1], sh[-1]
        add_days(b + '/px', [1, 1, 1, 1])
        run(b + '/px', '2027-01-09T08:30', out, nd, cur)
        sh = sheets(nd)
        assert '[맞춤]' in sh[-1] and '미체결 또는 일부 체결' in sh[-1] and '[유지]' not in sh[-1], sh[-1]
        assert not json.load(open(out)).get('맞춤 대기')

    def v21_early_repeat():
        # 4차 시험 3: 체결 전 설정 오류 → 체결일 뒤에도 오류 → --hold로 갈래 바뀜 → 복구: 처음 막힌 시각을 기억해 체결 확인
        b, out, nd, cur = sent_1231('v21p')
        broken = b + '/broken.json'
        open(broken, 'w').write('{')
        assert judge_cmd(b, out, broken, '2027-01-04T10:00', nd=nd).returncode != 0
        add_days(b + '/px', [4])
        assert judge_cmd(b, out, broken, '2027-01-05T08:10', nd=nd).returncode != 0
        assert judge_cmd(b, out, cur, '2027-01-05T08:20', '--hold', '경계 사례 시험 실패', nd=nd).returncode == 1
        run(b + '/px', '2027-01-05T09:00', out, nd, cur)
        assert '체결 전에' in held_why(out) and '새 주문 없음' not in sheets(nd)[-1], sheets(nd)[-1]

    def v21_hold_ok_before_cut():
        # 4차 시험 4: 체결 전 --hold → 체결 마감 전 정상 복구 → '앞서 보낸 표 그대로' 한 번, 대기 없음
        b, out, nd, cur = sent_1231('v21g4')
        assert judge_cmd(b, out, cur, '2027-01-04T10:00', '--hold', '경계 사례 시험 실패', nd=nd).returncode == 1
        run(b + '/px', '2027-01-04T11:00', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert not s.get('확인 중') and not s.get('체결 확인 대기') and '앞서 보낸 이 점검일 주문표 그대로' in sh[-1], sh[-1]
        n = len(sh)
        run(b + '/px', '2027-01-04T11:30', out, nd, cur)
        assert len(sheets(nd)) == n

    def v21_fill_ok_no_revive():
        # 4차 시험 5: 설정 오류(보류 기록만) → 체결일 뒤 막힘 → --fill-ok → 다음 회차들에 같은 대기가 되살아나지 않음
        b, out, nd, cur = sent_1231('v21q')
        broken = b + '/broken.json'
        open(broken, 'w').write('{')
        judge_cmd(b, out, broken, '2027-01-04T10:00', nd=nd)
        add_days(b + '/px', [4])
        run(b + '/px', '2027-01-05T08:30', out, nd, cur)
        assert '체결 전에' in held_why(out)
        assert judge_cmd(b, out, cur, '2027-01-05T09:00', '--fill-ok').returncode == 0
        run(b + '/px', '2027-01-05T09:20', out, nd, cur)
        s = json.load(open(out))
        assert not s.get('확인 중') and not s.get('체결 확인 대기') and '확인 끝' in sheets(nd)[-1], sheets(nd)[-1]
        add_days(b + '/px', [1])
        run(b + '/px', '2027-01-06T08:30', out, nd, cur)
        assert not json.load(open(out)).get('확인 중')

    def v21_fill_ok_refused():
        # 4차 시험 7: 대기 없음·체결일 종가 확정 전 --fill-ok는 실패, 상태 그대로
        b, out, nd, cur = sent_1231('v21r')
        s0 = open(out).read()
        assert judge_cmd(b, out, cur, '2027-01-01T09:00', '--fill-ok').returncode == 1 and open(out).read() == s0
        assert judge_cmd(b, out, cur, '2027-01-04T10:00', '--hold', '경계 사례 시험 실패', nd=nd).returncode == 1
        s1 = open(out).read()
        assert judge_cmd(b, out, cur, '2027-01-04T10:10', '--fill-ok').returncode == 1 and open(out).read() == s1
        assert judge_cmd(b, out, cur, '2027-01-05T06:10', '--fill-missed').returncode == 1   # 동부 16:10 — 종가 확정(16:15) 전
        assert json.load(open(out)).get('체결 확인 대기')

    def v21_after_cut():
        # 4차 시험 8·9·11: 동부 16:05(한국 1/5 06:05) — 체결 마감 뒤 복구는 '앞서 보낸 표 그대로' 금지, 첫 전환표도 금지, 보류표에 체결일 약속 없음
        b, out, nd, cur = sent_1231('v21l')
        keep = drop_last(b + '/px', 'XLV')
        run(b + '/px', '2027-01-01T09:30', out, nd, cur)
        put_back(b + '/px', 'XLV', keep)
        run(b + '/px', '2027-01-05T06:05', out, nd, cur)
        sh = sheets(nd)
        assert json.load(open(out)).get('확인 중') and '앞서 보낸 이 점검일' not in sh[-1] and '체결 예정' not in sh[-1] and '아직 사고팔지 마세요' in sh[-1], sh[-1]
        b, out, nd = from_normal('v21l2')
        add_days(b + '/px', [4, 1, 1, 1])
        run(b + '/px', '2027-01-05T06:05', out, nd, cur)
        sh = sheets(nd)
        assert json.load(open(out)).get('확인 중') and '체결 시각' in held_why(out) and not any(x.startswith('[전환]') or '[전환]' in x.split('\n')[0] for x in sh[-1:]), sh[-1]

    def v21_state_gone():
        # 4차 시험 10: 정식 상태 파일이 사라짐 → 전환표·일반 표 모두 금지, 되살리라는 한 장
        b, out, nd = from_normal('v21m')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1])
        os.remove(out)
        r = judge_cmd(b, out, cur, '2027-01-01T08:30', nd=nd, env={'JUDGE_STATE_REQUIRED': '1'})
        sh = sheets(nd)
        assert r.returncode == 1 and not os.path.exists(out) and '상태 파일' in sh[-1] and '[전환]' not in sh[-1], (r.returncode, sh[-1:])

    def v21_bad_calendar():
        # 4차 시험 12·15: 12/31을 휴장으로 잘못 적음, 2027-01-01만 빠짐 → 달력 확인으로 막음
        for tag, kw in (('v21o', {'add': ['2026-12-31']}), ('v21o2', {'drop': ['2027-01-01']})):
            b, out, nd = from_normal(tag)
            cur = cur21('2026-12-31')
            add_days(b + '/px', [4, 1, 1, 1])
            r = judge_cmd(b, out, cur, '2027-01-01T08:30', nd=nd, env=proj_copy(tag, **kw))
            assert r.returncode == 0 and '휴장 달력' in held_why(out), (tag, r.stdout[-300:], r.stderr[-300:])

    def v21_old_sent_unknown():
        # 4차 시험 13(3차 6): 옛 상태 — 보낸 기록에 규칙 없음, 기준 판과 보낸 판이 다름 → 일반 표 금지
        b, out, nd = from_normal('v21old')
        cur = cur21('2026-12-31')
        x = json.load(open(out))
        x['보낸 점검일'].pop('규칙', None)
        x['기준 판'] = {**x['기준 판'], 'asof': '2026-12-17'}
        json.dump(x, open(out, 'w'), ensure_ascii=False)
        add_days(b + '/px', [4, 1, 1, 1])
        run(b + '/px', '2027-01-01T08:30', out, nd, cur)
        assert '규칙을 알 수 없음' in held_why(out), held_why(out)

    def v21_prefill_ok_before():
        # 체결 전에 풀리면 '확인 끝 — 앞서 보낸 표 그대로'가 나가고 체결 확인 대기는 사라짐
        b, out, nd, cur = sent_1231('v21prefok')
        keep = drop_last(b + '/px', 'XLV')
        run(b + '/px', '2027-01-01T09:00', out, nd, cur)
        put_back(b + '/px', 'XLV', keep)
        run(b + '/px', '2027-01-01T09:30', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert not s.get('체결 확인 대기') and '앞서 보낸 이 점검일 주문표 그대로' in sh[-1], sh[-1]

    def v21_accept_refused():
        # 3차 시험 4·5: 12/31 XLV 빈 줄이 남았거나, v2.1 보낸 뒤 v2로 되돌린 설정이면 --accept-board를 받아들이지 않음
        b, out, nd = from_normal('v21accno')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1])
        f = os.path.join(b + '/px', 'XLV.json'); x = json.load(open(f)); x['c'][-1] = None; json.dump(x, open(f, 'w'))   # 12/31 XLV 빈칸
        add_days(b + '/px', [4])
        x = json.load(open(f)); x['c'][-1] = x['c'][-3]; json.dump(x, open(f, 'w'))
        run(b + '/px', '2027-01-05T08:10', out, nd, cur)
        r = judge_cmd(b, out, cur, '2027-01-05T09:00', '--accept-board')
        assert r.returncode == 1 and 'XLV' in r.stderr and json.load(open(out))['기준 판']['asof'] == '2026-12-24', r.stderr[-300:]
        b, out, nd, cur = sent_1231('v21accrev')
        add_days(b + '/px', [4])
        r = judge_cmd(b, out, CUR_V2, '2027-01-05T09:00', '--accept-board')
        assert r.returncode == 1 and '예정하지 않은 규칙 바뀜' in r.stderr and json.load(open(out))['기준 판']['규칙'] == 'v2.1', r.stderr[-300:]

    def v21_past_asof_and_print():
        # 3차 시험 7·10: 1/4 종가 뒤 --asof 2026-12-31 정식 실행은 막음, 막힌 날 --print는 맞출 몫을 보이지 않음
        b, out, nd = from_normal('v21pastasof')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1, 4])
        r = judge_cmd(b, out, cur, '2027-01-05T08:10', '--asof', '2026-12-31', nd=nd)
        sh = sheets(nd)
        assert sh and '지난 판정 주문표는 내지 않음' in sh[-1] and not any(x.startswith('[전환]') for x in sh), sh
        b, out, nd = from_normal('v21print')
        add_days(b + '/px', [4, 1, 1, 1])
        drop_last(b + '/px', 'XLV')
        r = judge_cmd(b, out, cur, '2027-01-01T08:10', '--print')
        assert r.returncode == 1 and '확인 중' in r.stdout and '맞출 몫' not in r.stdout, r.stdout[-400:]

    def v21_spy_zero_midweek():
        # 3차 시험 8: 주중에 SPY 날짜는 있는데 값이 0 → 그날 막음
        b, out, nd, cur = sent_1231('v21spy0')
        add_days(b + '/px', [4])
        f = os.path.join(b + '/px', 'SPY.json'); x = json.load(open(f)); x['c'][-1] = 0; json.dump(x, open(f, 'w'))
        run(b + '/px', '2027-01-05T08:10', out, nd, cur)
        s = json.load(open(out))
        assert s.get('확인 중') and 'SPY 2027-01-04' in sheets(nd)[-1], sheets(nd)[-1]

    def v21_nonotify_then_live():
        # 3차 시험 12: 풀린 회차를 --no-notify로 먼저 돌려도 다음 정식 회차에 '확인 끝' 한 장
        b, out, nd, cur = sent_1231('v21nonot')
        keep = drop_last(b + '/px', 'XLV')
        run(b + '/px', '2027-01-01T09:00', out, nd, cur)
        put_back(b + '/px', 'XLV', keep)
        judge_cmd(b, out, cur, '2027-01-01T09:10', '--no-notify')
        assert json.load(open(out)).get('확인 중'), '--no-notify가 풀림을 저장하면 안 됨'
        n = len(sheets(nd))
        run(b + '/px', '2027-01-01T09:20', out, nd, cur)
        sh = sheets(nd)[n:]
        assert len(sh) == 1 and '확인 끝' in sh[0], sh

    def v21_old_board_changed():
        # 아스트라 12/25 시험 4: 전환 전 기준 판이 옛 설정으로 다시 돌려도 안 나오면(과거 자료 바뀜) 막음 — 전환표 없음, 기준 판 그대로
        b, out, nd = from_normal('v21oldb')
        s = json.load(open(out)); s['기준 판']['판']['held'] = ['XLE', 'XLP', 'USMV']; json.dump(s, open(out, 'w'), ensure_ascii=False)
        add_days(b + '/px', [4, 1, 1, 1])
        run(b + '/px', '2027-01-01T08:10', out, nd, cur21('2026-12-31'))
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and sh and '옛 설정으로 다시 돌린 판' in sh[-1] and '[전환]' not in sh[-1], sh
        assert s['기준 판']['판']['held'] == ['XLE', 'XLP', 'USMV'], s['기준 판']

    def v21_spy_late_midweek():
        # 아스트라 12/25 시험 3: v2.1은 주중에도 SPY 종가 늦음을 알림, 중간 거래일 한 줄이 빠진 채 다음 날이 오면 막음
        b, out, nd = fresh('v21late', start)
        cur = cur21('2026-12-21')
        make_px(b + '/px', '2026-12-21')
        run(b + '/px', '2026-12-22T06:55', out, nd, cur)
        run(b + '/px', '2026-12-23T07:30', out, nd, cur)   # 12/22 미국 동부 17:30 — 아직 기다림
        assert not json.load(open(out)).get('확인 중') and sheets(nd) == [], sheets(nd)
        run(b + '/px', '2026-12-23T08:30', out, nd, cur)   # 18:30 — 12/22 종가 없음
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and len(sh) == 1 and '종가 자료 늦음' in sh[0], sh
        make_px(b + '/px', '2026-12-23', skip={(t, '2026-12-22') for t in ('SPY',)})
        run(b + '/px', '2026-12-24T07:00', out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and '거래일 종가가 빠진 자산' in sh[-1] and 'SPY 2026-12-22' in sh[-1], sh[-1]

    def v21_regress_restore():
        # 아스트라 2차 시험 3: 12/31 전환표 보냄 → 자료가 12/29로 되돌아감 → 복구 → 1/8 점검일까지: 전환표는 모두 한 장, 전환 대기 없음
        b, out, nd = from_normal('v21regress')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1])
        run(b + '/px', '2027-01-01T08:10', out, nd, cur)
        good = {t: open(os.path.join(b + '/px', f'{t}.json')).read() for t in NAMES}
        for t in NAMES:
            drop_last(b + '/px', t); drop_last(b + '/px', t)   # 12/31·12/30 빠짐 → 12/29까지
        run(b + '/px', '2027-01-01T08:40', out, nd, cur)
        assert json.load(open(out)).get('확인 중') and '되돌아감' in sheets(nd)[-1], sheets(nd)[-1]
        for t, x in good.items():
            open(os.path.join(b + '/px', f'{t}.json'), 'w').write(x)
        run(b + '/px', '2027-01-01T09:10', out, nd, cur)
        add_days(b + '/px', [4, 1, 1, 1, 1])   # 1/4~8
        for now in ('2027-01-05T08:10', '2027-01-09T08:10'):
            run(b + '/px', now, out, nd, cur)
        s = json.load(open(out)); sh = sheets(nd)
        assert sum(x.startswith('[전환]') for x in sh) == 1 and not s.get('전환 대기') and not s.get('확인 중'), [x[:60] for x in sh]
        assert s['보낸 점검일']['asof'] == '2027-01-08' and s['보낸 점검일']['규칙'] == 'v2.1' and not s['v2']['맞춤'], s['보낸 점검일']

    def v21_first_row_gone():
        # 아스트라 2차 시험 5: SPY 자료에서 12/31 줄만 사라진 채 1/4가 들어옴 → 막음
        b, out, nd = from_normal('v21gone')
        add_days(b + '/px', [4, 1, 1, 1, 4])
        f = os.path.join(b + '/px', 'SPY.json'); x = json.load(open(f))
        x['dd'][-1] += x['dd'].pop(-2); x['c'].pop(-2)   # 12/31 줄을 빼고 1/4를 12/30 다음으로
        json.dump(x, open(f, 'w'))
        run(b + '/px', '2027-01-05T08:10', out, nd, cur21('2026-12-31'))
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and sh and '[전환]' not in sh[-1] and ('2026-12-31' in sh[-1]), sh[-1]

    def v21_back_to_v2():
        # 아스트라 2차 시험 6: v2.1 표를 보낸 뒤 설정에서 v21을 빼면 → 예정하지 않은 규칙 바뀜으로 막음
        b, out, nd = from_normal('v21back')
        add_days(b + '/px', [4, 1, 1, 1])
        run(b + '/px', '2027-01-01T08:10', out, nd, cur21('2026-12-31'))
        assert json.load(open(out))['보낸 점검일']['규칙'] == 'v2.1'
        add_days(b + '/px', [4, 1])   # 1/4·5
        run(b + '/px', '2027-01-06T08:10', out, nd)   # v2 설정
        s = json.load(open(out)); sh = sheets(nd)
        assert s.get('확인 중') and '예정하지 않은 규칙 바뀜(v2.1 → v2' in sh[-1], sh[-1]

    def v21_late_then_ok():
        # 아스트라 2차 시험 7: 주중 SPY 늦음 → 들어옴, 단계 그대로 → 확인 중 한 장, 확인 끝 한 장, 주문표 없음
        b, out, nd = from_normal('v21lateok')
        cur = cur21('2026-12-31')
        add_days(b + '/px', [4, 1, 1, 1])
        run(b + '/px', '2027-01-01T08:10', out, nd, cur)
        n0 = len(sheets(nd))
        add_days(b + '/px', [4])   # 1/4
        keep = drop_last(b + '/px', 'SPY')
        run(b + '/px', '2027-01-05T08:10', out, nd, cur)
        put_back(b + '/px', 'SPY', keep)
        run(b + '/px', '2027-01-05T08:40', out, nd, cur)
        sh = sheets(nd)[n0:]
        assert len(sh) == 2 and '확인 중' in sh[0] and '종가 자료 늦음' in sh[0] and '확인 끝' in sh[1] and '단계가 바뀐 날' in sh[1], sh
        assert not json.load(open(out)).get('확인 중')

    def v21_spy_div_edge():
        # 아스트라 2차 시험 8: 점검일 아닌 날 SPY가 단계 경계(−12% 근처)인데 SPY 배당이 늦음 → 배당 확인으로 막음
        b, out, nd = fresh('v21spydiv', start)
        make_px(b + '/px', '2026-12-21', drift={**{t: 0.002 for t in NAMES}, 'SPY': -0.05})
        f = os.path.join(b + '/px', 'SPY.json'); x = json.load(open(f)); x['dv'] = x['dv'][:-1]; json.dump(x, open(f, 'w'))
        run(b + '/px', '2026-12-22T08:10', out, nd, cur21('2026-12-21'))
        s = json.load(open(out)); sh = sheets(nd)
        assert not s['v2']['점검일'] and s['v2']['국면']['단계'] == 0 and -14 < s['v2']['국면']['단계 재는 값 %'] < -10, s['v2']['국면']
        assert s.get('확인 중') and sh and '배당' in sh[-1] and 'SPY' in sh[-1], sh
        # 4차 시험 14: 다음 날 SPY가 경계에서 멀어져도 지난 날짜의 배당 확인은 남음
        add_days(b + '/px', [1])
        f = os.path.join(b + '/px', 'SPY.json'); x = json.load(open(f)); x['c'][-1] = round(x['c'][-1] * 1.12, 4); json.dump(x, open(f, 'w'))
        run(b + '/px', '2026-12-23T08:10', out, nd, cur21('2026-12-21'))
        s = json.load(open(out))
        assert s.get('확인 중') and '2026-12-21' in (s.get('SPY 단계 배당 확인 대기') or []), (s.get('SPY 단계 배당 확인 대기'), s.get('확인 중'))

    def v21_bear_limit_alert():
        # 12/25 석스님 카드 '−40%로 두기' — 대세 하락 중 모델 낙폭(실전 시작 뒤)이 −40%에 닿으면 알림이 실제로 나가는지
        b, out, nd = fresh('v21bear', start)
        cur = cur21('2026-12-21')
        drift = {t: -0.12 for t in NAMES}
        for day, now in (('2026-12-21', '2026-12-22T08:10'), ('2026-12-22', '2026-12-23T08:10'), ('2026-12-23', '2026-12-24T08:10'), ('2026-12-24', '2026-12-25T08:10')):
            make_px(b + '/px', day, drift=drift)
            run(b + '/px', now, out, nd, cur)
        s = json.load(open(out))
        assert s['v2']['국면']['대세 하락(사전 정의)'] and s['v2']['국면']['낙폭 한도'] == '−40%' and not s.get('확인 중'), (s['v2']['국면'], s.get('확인 중'))
        assert s['v2']['틀릴 조건']['④ 대세 하락 중 −40% 이하'] and s['v2']['틀릴 조건']['실전 시작 뒤 모델 낙폭 %'] <= -40, s['v2']['틀릴 조건']
        sh = sheets(nd)
        assert any('④ 대세 하락 중 −40% 이하' in x for x in sh), [x[:200] for x in sh]

    def v21_stage_days():
        # 주식 ETF가 날마다 5%씩 빠짐 → 단계가 주중에 오르는 날마다 다음 종가 체결 표, 점검일에 방어판(채권)으로
        b, out, nd = fresh('v21stage', start)
        cur = cur21('2026-12-21')
        dfn = {'TLT', 'IEF', 'LQD', 'TIP', 'GLD', 'BIL', 'SLV', 'DBC', 'USO', 'HYG'}
        drift = {t: (0.02 if t in dfn else -0.05) for t in NAMES}
        got = []
        for day, now in (('2026-12-21', '2026-12-22T06:55'), ('2026-12-22', '2026-12-23T06:55'), ('2026-12-23', '2026-12-24T06:55'), ('2026-12-24', '2026-12-25T06:55')):
            make_px(b + '/px', day, drift=drift)
            run(b + '/px', now, out, nd, cur)
            s = json.load(open(out))
            got.append((s['asof'], s['v2']['점검일'], s['v2']['국면']['단계'], s.get('체결일')))
            assert not s.get('확인 중'), s.get('확인 중')
        assert [g[1:3] for g in got] == [(False, 0), (True, 1), (True, 2), (True, 3)], got
        assert [g[3] for g in got[1:]] == ['2026-12-23', '2026-12-24', '2026-12-28'], got
        sh = sheets(nd)
        assert len(sh) == 3 and sh[0].startswith('[전환] 포트 v2 → v2.1') and '맞출 몫' in sh[0] and '[유지]' not in sh[0] and sh[0].count('\n  QQQ 20\n') == 1, sh
        assert '[단계] 2/3' in sh[1] and '-8% 위로 오르면 2단계 풀림' in sh[1], sh[1]
        w = s['v2']['모델 몫']['규칙']
        assert '[단계] 3/3' in sh[2] and '비주식 100%' in sh[2] and set(w) <= {'TLT', 'IEF', 'LQD', 'TIP', 'GLD', 'BIL'} and abs(sum(w.values()) - 1) < 1e-3, (w, sh[2])
        assert '[들기]' in sh[2] and '단계 2→3' in sh[2] and not any(t in sh[2] for t in ('USO', 'DBC', 'SLV', 'HYG')), sh[2]

    scenes = [('포트 v2.1 — 주중 단계 오름·방어판', v21_stage_days), ('포트 v2.1 — 규칙 바뀌어도 못 보낸 점검일은 막음', v21_missed), ('포트 v2.1 — 주중 SPY 늦음·중간 거래일 빠짐 → 막음', v21_spy_late_midweek), ('포트 v2.1 — 점검일 아닌 날 단계 경계 SPY 배당(2차 8)', v21_spy_div_edge), ('포트 v2.1 — 대세 하락 −40% 닿으면 알림(12/25 석스님 −40% 유지)', v21_bear_limit_alert), ('틀릴 조건이 주중에 켜짐 → 한 줄, 주문표에도', trip_midweek), ('자료 깨짐·시험 실패 → 확인 중 → 풀림 한 줄', broken_then_fixed), ('다음 거래일 자료 늦음 → 지난 점검일을 다시 막지 않음', next_day_late), ('첫 점검일 전 자료 늦음 → 조용', before_first_check), ('경계 자산 배당 자료 없음 → 확인 중', div_missing), ('지난 점검일 못 보냄 → 확인 중, 다음 점검일에도 안 풀림', missed_check), ('같은 날 두 번째 회차', second_run_same_day), ('알림 없는 회차·상태·SPY 파일 깨짐', broken_files), ('저장 전 멈춤·상태 잠깐 깨짐 → 표 한 장·확인 끝', crash_and_reread), ('같은 까닭 또 막힘·자료 되돌아감·div_ok 목록 모양', repeat_hold_and_back), ('보낸 뒤 막혔다 풀림 → 확인 끝 한 줄', hold_after_send), ('점검일 앞 주중 튐 → 확인 중', early_jump), ('전환 뒤 막힘을 사람이 풀면 그 점검일 맞춤표', accept_after_transition),
                 ('기준 판과 어긋남 → 확인 중 → 사람 확인 뒤 그 점검일 전환표', path_changed), ('정상 — 주중 조용, 12/25 아침 전환표 한 장', normal), ('자료 늦음 → 확인 중 → 들어오면 주문표', late),
                 ('한 자산 종가 빠짐 → 확인 중', missing_one), ('하루 50% 튐 → 확인 중', jump), ('장중·조기 마감 직후는 확정 전', intraday),
                 ('축 다시 전부로 — 주문 문구·몫 합 1', big_move), ('계좌 표 — 전환 맞춤·원화 막음·새 잔고면 다시', ledger_tables)]
    # 장면마다 폴더가 따로라 나란히 돎 — 계좌 표만 '정상' 장면 결과를 읽어 마지막에
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        list(ex.map(lambda x: check(*x), [x for x in scenes if x[1] is not ledger_tables]))
    for fn, name in ((v21_switch, '포트 v2.1 — 12/31 점검일 전환표·1/4 체결·재시작'), (v21_hold_then_fix, '포트 v2.1 — 전환 날 막혔다 풀리면 전환표(시험 1)'),
                     (v21_skip_first, '포트 v2.1 — 첫 전환 점검일 건너뛰면 막음(시험 2)'), (v21_skip_accept, '포트 v2.1 — 못 보낸 뒤 사람이 풀면 확인 끝 한 줄·다음 점검일 전환표(3차 3)'), (v21_old_board_changed, '포트 v2.1 — 옛 판 다시 돌려 다르면 막음(시험 4)'),
                     (v21_regress_restore, '포트 v2.1 — 보낸 뒤 자료 되돌아감·복구 → 1/8까지 전환표 한 장(2차 3)'), (v21_first_row_gone, '포트 v2.1 — SPY 12/31 줄 빠짐 → 막음(2차 5)'),
                     (v21_back_to_v2, '포트 v2.1 — 보낸 뒤 v2로 되돌리면 막음(2차 6)'), (v21_late_then_ok, '포트 v2.1 — 주중 SPY 늦음 → 확인 끝 한 줄(2차 7)'),
                     (v21_hold_no_false_ok, '포트 v2.1 — 아직 막혔는데 확인 끝 안 냄(3차 1)'), (v21_prefill_hold, '포트 v2.1 — 체결 전 막힘 뒤 체결 확인 전엔 막음(3차 2)'),
                     (v21_prefill_ok_before, '포트 v2.1 — 체결 전에 풀리면 앞서 보낸 표 그대로'), (v21_prefill_cmd_hold, '포트 v2.1 — 체결 전 --hold 뒤에도 체결 확인(4차 G)'), (v21_prefill_early, '포트 v2.1 — 체결 전 설정 못 읽음 뒤에도 체결 확인(4차 H)'), (v21_fill_missed, '포트 v2.1 — 안 샀으면 --fill-missed → 다음 점검일 맞춤표(4차 I)'), (v21_early_repeat, '포트 v2.1 — 오류가 이어져도 처음 막힌 시각 기억(4차 3)'), (v21_hold_ok_before_cut, '포트 v2.1 — 체결 마감 전 복구는 앞서 보낸 표 그대로(4차 4)'), (v21_fill_ok_no_revive, '포트 v2.1 — --fill-ok 뒤 대기 안 되살아남(4차 5)'), (v21_fill_ok_refused, '포트 v2.1 — 대기 없음·종가 확정 전 --fill-ok 거절(4차 7)'), (v21_after_cut, '포트 v2.1 — 체결 마감 뒤 지난 표 안내·첫 표 금지(4차 8·9·11)'), (v21_state_gone, '포트 v2.1 — 정식 상태 파일 없음 → 막음(4차 10)'), (v21_bad_calendar, '포트 v2.1 — 12/31 휴장 잘못·1/1 빠짐 → 막음(4차 12·15)'), (v21_old_sent_unknown, '포트 v2.1 — 옛 보낸 기록 규칙 모름 → 막음(4차 13)'), (v21_accept_refused, '포트 v2.1 — 빈 줄·역전환은 사람 풂도 거절(3차 4·5)'),
                     (v21_past_asof_and_print, '포트 v2.1 — 지난 판정 정식 실행·막힌 날 미리보기(3차 7·10)'), (v21_spy_zero_midweek, '포트 v2.1 — 주중 SPY 값 0 → 막음(3차 8)'),
                     (v21_nonotify_then_live, '포트 v2.1 — 알림 없는 회차 뒤 정식 회차에 확인 끝(3차 12)')):
        check(name, fn)   # '정상' 장면 결과(12/25 v2 표)에서 이어 감
    check(*next(x for x in scenes if x[1] is ledger_tables))
    print(f'{len(scenes) + 27 - bad}/{len(scenes) + 27} 통과')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
