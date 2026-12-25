#!/usr/bin/env python3
"""자산관리사 2판 ② 시험 — 알림·방아쇠·성적표·웹 푸시 (가짜 종목 AAA·BBB·CCC만, 가짜 시세).

  python3 core/wealth/test_alerts.py      # 혼자 돌리기 — '통과 N'
test_wealth.py main()이 끝에 run(tmp)을 부른다.
"""
import datetime as dt, hashlib, hmac, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
_G = os.path.join(tempfile.mkdtemp(), 'gate.json')
open(_G, 'w').write('{"open": true}')
os.environ['WEALTH_GATE_FILE'] = _G   # 옛 흐름 시험은 열린 문으로 — 닫힌 문은 test_gate.py
import wbase as B  # noqa: E402
import test_shim  # noqa: E402,F401  묶음·충돌 흐름만 봄(조건 확인은 test_replay.py)
import turn_alert as T  # noqa: E402
import triggers as G  # noqa: E402
import push as PU  # noqa: E402
import scoreboard as SB  # noqa: E402
import turn_backtest as BT  # noqa: E402

N = 0
KST = B.KST


def ok(cond, what):
    global N
    if not cond:
        raise SystemExit(f'실패: {what}')
    N += 1


def days(n, end=dt.date(2026, 12, 9)):
    out, d = [], end
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= dt.timedelta(days=1)
    return out[::-1]


def bars(closes, vols=None, end=dt.date(2026, 12, 9)):
    ds = days(len(closes), end)
    return [{'date': d, 'close': float(c), 'adjclose': float(c), 'volume': (vols[i] if vols else 1000)} for i, (d, c) in enumerate(zip(ds, closes))]


def fake_hub(h):
    for d in ('core/b/inbox/done', 'core/signal/hq/inbox', 'core/thesis', 'core/data', 'stock/data', 'chart/data'):
        os.makedirs(os.path.join(h, d), exist_ok=True)
    json.dump({'ai': {'watch': ['CCC']}, 'semi': {'watch': ['AAA']}, 'cyber': {'watch': []}}, open(os.path.join(h, 'core/thesis/axes.json'), 'w'))
    json.dump({'axes': {'semi': {'expect': '멀음', 'touched': 0, 'made': '2026-12-10T06:52+09:00'}, 'ai': {'expect': '멀음', 'touched': 0}}},
              open(os.path.join(h, 'core/thesis/status.json'), 'w'))
    json.dump({'items': [{'k': 'BBB', 't': 'etf', 'g': '', 'n': '가짜 지수'}, {'k': 'AAA', 't': 'stock', 'g': '반도체', 'n': '가짜'}]},
              open(os.path.join(h, 'stock/data/universe.json'), 'w'))
    json.dump({'top': {'위험': {'n': 123, 'up20': 69.9, 'avg20': 1.74, 'dd5': 25.2}}, 'all': {'dd5': 16.8}}, open(os.path.join(h, 'chart/data/turn_stats.json'), 'w'))
    json.dump({'data': {'AAA': {'eps_trend': {'0y': {'current': 9.0, '30daysAgo': 10.0}}}}}, open(os.path.join(h, 'core/data/yf_est.json'), 'w'))


def fake_ledger(L):
    os.makedirs(os.path.join(L, 'wealth', 'db'), exist_ok=True)
    json.dump({'accounts': {'acc1': {'rows': [{'ticker': 'AAA', 'qty': 10}, {'ticker': 'BBB', 'qty': 5}, {'ticker': 'CASH_USD', 'qty': 1}]},
                            'acc2': {'rows': [{'ticker': 'CCC', 'qty': 3}]}}}, open(os.path.join(L, 'wealth/db/holdings.json'), 'w'))
    json.dump({'accounts': {'acc1': {'name': '가짜 계좌1'}, 'acc2': {'name': '가짜 계좌2'}}}, open(os.path.join(L, 'wealth/db/accounts.json'), 'w'))


def no_ticker_in_public(hub, what):
    for root, _, fs in os.walk(os.path.join(hub, 'core')):
        for f in fs:
            if f.endswith('.md'):
                s = open(os.path.join(root, f), encoding='utf-8').read()
                ok(not any(t in s for t in ('AAA', 'BBB', 'CCC')), f'{what}: 공개 일감에 티커 없음 ({f})')


# ───────────── 신호 ─────────────
def t_signals(hub):
    th = T.thresholds('/nonexistent')
    today = dt.date(2026, 12, 9)
    st = {}
    R, M = T.evaluate({'a50': 15, 'vix': 32}, {}, st, th, today, hub)
    ok([r['level'] for r in R if r['kind'] == 'bottom'] == ['mid'], '바닥 공포 → 중(팔지 마세요)')
    ok('팔지 마세요' in R[0]['title'] and '과거' in R[0]['push'] and '할 일' in R[0]['push'] and '안 하면' in R[0]['push'], '문구 틀(무엇·왜·과거·할 일·안 하면)')
    R, _ = T.evaluate({'a50': 25, 'vix': 26}, {}, st, th, today + dt.timedelta(days=1), hub)
    ok(not R and st['sig']['bottom_fear']['on'], '켜짐 뒤 중간 값 → 그대로 켜짐(꺼짐 문턱 다름)')
    T.evaluate({'a50': 31, 'vix': 23}, {}, st, th, today + dt.timedelta(days=2), hub)
    ok(not st['sig']['bottom_fear']['on'], '꺼짐 문턱 넘으면 꺼짐')
    R, _ = T.evaluate({'a50': 19, 'vix': 20}, {}, st, th, today + dt.timedelta(days=3), hub)
    ok(len(R) == 1 and R[0]['level'] == 'mid', '다시 켜지면 다시 울림')
    # 바닥 강: 공포 최근 + FTD + 50일선 회복 + VIX 꺾임
    c = [100 - i * 0.5 for i in range(60)] + [70, 69, 68.5, 69, 70.5, 73, 78, 84, 90]
    v = [1000] * len(c)
    v[-3] = 5000
    st2 = {'sig': {'bottom_fear': {'on': True, 'since': '2026-12-01', 'last_fear': '2026-12-08'}}}
    R, M = T.evaluate({'a50': 25, 'vix': 27, 'vix_hist': [40] + [30] * 19, 'spy_bars': bars(c, v)}, {}, st2, th, today, hub)
    ok(M['turn_n'] == 3, f'돌아섬 조건 셋(FTD·50일선·VIX 꺾임) {M["turn_parts"]}')
    ok(any(r['level'] == 'strong' and r['kind'] == 'bottom' and '사세요' in r['title'] for r in R), '바닥 돌아섬 → 강(사세요)')
    # 꼭지 중 + 강(그림자)
    held = {'AAA': {'axes': ['semi'], 'accts': ['acc1'], 'cls': 'stock', 'style': 'cyc', 'bars': []}}
    R, _ = T.evaluate({'top_score': 65, 'top_band': '위험', 'gap200': {'semi': 45}}, held, {}, th, today, hub, {'acc1': '가짜 계좌1'})
    top = [r for r in R if r['kind'] == 'top']
    ok(any(r['level'] == 'mid' and '더 사지' in r['title'] for r in top), '꼭지 중 → 더 사지 마세요')
    s = [r for r in top if r['level'] == 'strong']
    ok(s and s[0]['shadow'] and '가짜 계좌1' in s[0]['push'] and '기준 비중을 넘은' in s[0]['push'], '꼭지 강 → 그림자 + 계좌·넘은 몫')
    ok('69.9' in top[0]['push'] or '70%' in top[0]['push'], '꼭지 문구에 되짚기 숫자(turn_stats)')
    R, _ = T.evaluate({'top_score': 65, 'gap200': {'semi': 45}}, held, {}, th, dt.date(2027, 1, 12), hub)
    ok(any(r['level'] == 'strong' and not r['shadow'] for r in R if r['kind'] == 'top'), '한 달 뒤엔 그림자 풀림')
    # 내 종목: 가격만 → 중, 가격+숫자 → 강+표결
    up = [100 + i * 0.3 for i in range(300)]
    drop = up + [up[-1] * (1 - 0.02 * k) for k in range(1, 26)]
    h = {'AAA': {'axes': ['semi'], 'accts': ['acc1'], 'cls': 'stock', 'style': 'comp', 'bars': bars(drop), 'eps_chg': None}}
    R, _ = T.evaluate({}, h, {}, th, today, hub)
    ok(len(R) == 1 and R[0]['level'] == 'mid' and '점검 질문' in R[0]['push'] and not R[0]['vote'], '내 종목 가격만 → 중(추가 매수 멈춤 + 부검 3문)')
    h['AAA']['eps_chg'] = -6.0
    R, _ = T.evaluate({}, h, {}, th, today, hub)
    ok(len(R) == 1 and R[0]['level'] == 'strong' and R[0]['vote'], '가격 + EPS 하향(P+F2) → 강 + 표결')
    h['AAA'].update(eps_chg=-4.0, style='cyc')
    R, _ = T.evaluate({}, h, {}, th, today, hub)
    ok(R and R[0]['level'] == 'mid', '경기형은 EPS 문턱이 더 깊음(−4%는 복리형만 강)')
    h['AAA'].update(cls='etf')
    R, _ = T.evaluate({}, h, {}, th, today, hub)
    ok(not R, 'ETF는 내 종목 신호에서 뺌')
    # 검토(12/10) 고친 것들
    st = {}
    R, _ = T.evaluate({'top_score': 70}, {}, st, th, today, hub)
    ok(len(R) == 1, '꼭지 중 켜짐')
    R, _ = T.evaluate({'top_score': None}, {}, st, th, today + dt.timedelta(days=1), hub)
    ok(not R and st['sig']['top_mid']['on'], '꼭지 점수 결측 날엔 꺼지지 않음(복구 뒤 중복 알림 없음)')
    st = {}
    T.evaluate({'a50': 15}, {}, st, th, today, hub)
    T.evaluate({}, {}, st, th, today + dt.timedelta(days=1), hub)
    ok(st['sig']['bottom_fear']['on'], '시장 폭·VIX 둘 다 결측이면 공포 그대로')
    hs = {'AAA': {'axes': ['semi'], 'accts': ['acc1'], 'cls': 'stock', 'style': 'comp', 'bars': bars(drop), 'eps_chg': None}}
    st = {}
    T.evaluate({}, hs, st, th, today, hub)
    hs['AAA']['bars'] = []
    T.evaluate({}, hs, st, th, today + dt.timedelta(days=1), hub)
    ok(st['sig']['stock:AAA']['on'], '종목 시세 결측 날엔 꺼지지 않음')
    flat = drop + [drop[-1]] * 8
    hs['AAA']['bars'] = bars(flat)
    T.evaluate({}, hs, st, th, today + dt.timedelta(days=12), hub)
    ok(st['sig']['stock:AAA']['on'], '50일선 아래 머무는 동안은 꺼지지 않음')
    # 그림자·상한에 막힌 신호는 켜진 채 다시 심사 → 풀리면 보냄(run 경로는 t_run에서)
    st = {}
    R, _ = T.evaluate({'top_score': 65, 'gap200': {'semi': 45}}, held, st, th, today, hub)
    st['sig']['top_strong:semi']['fired'] = False   # run()이 그림자를 되돌린 셈
    R, _ = T.evaluate({'top_score': 65, 'gap200': {'semi': 45}}, held, st, th, dt.date(2027, 1, 12), hub)
    ok(any(r['sig'] == 'top_strong:semi' and not r['shadow'] for r in R), '그림자 때 켜진 과열이 이어지면 기간 뒤 실제로 울림')
    ok(not any(r['sig'] == 'top_mid' for r in R), '이미 보낸 꼭지 중은 다시 안 울림')
    # FTD: 거래량 결측이면 인정 안 함
    c2 = [100 - i * 0.5 for i in range(60)] + [70, 69, 68.5, 69, 70.5, 73, 78, 84, 90]
    ok(T.ftd(bars(c2, [None] * len(c2)), th) is None, 'FTD는 거래량 둘 다 있고 늘 때만')


def t_caps():
    th = T.TH
    d = dt.date(2026, 12, 9)
    st = {'sent': [{'day': '2026-12-09', 'level': 'strong', 'kind': 'top', 'target': 'x'}]}
    ok(not T.cap_check(st, 'bottom', 'y', 'strong', d, th)[0], '강 하루 1통')
    ok(T.cap_check(st, 'bottom', 'y', 'mid', d, th)[0], '중은 하루 상한 밖')
    st = {'sent': [{'day': f'2026-12-0{k}', 'level': 'strong', 'kind': 'top', 'target': f't{k}'} for k in (7, 8)] +
          [{'day': '2026-12-08', 'level': 'strong', 'kind': 'top', 'target': 't9'}]}
    ok(T.cap_check(st, 'bottom', 'y', 'strong', d, th)[1] == '강 주 3통', '강 주 3통')
    st = {'sent': [{'day': '2026-11-30', 'level': 'mid', 'kind': 'bottom', 'target': 'market:fear'}]}
    ok(T.cap_check(st, 'bottom', 'market:fear', 'mid', d, th)[1].startswith('같은 대상'), '같은 대상 10거래일 쉼')
    ok(T.cap_check(st, 'bottom', 'market:fear', 'mid', dt.date(2026, 12, 15), th)[0], '10거래일 지나면 다시')
    st = {'sent': [{'day': f'2026-12-0{k}', 'level': 'mid', 'kind': 'stock', 'target': f'stock:Z{k}'} for k in range(1, 5)]}
    ok(T.cap_check(st, 'stock', 'stock:Q', 'mid', d, th)[1] == '종목 경보 월 4회', '종목 경보 월 4')
    st = {'sent': [{'day': '2026-12-09', 'level': 'strong', 'kind': 'pledge', 'target': 'pledge:Q'}] * 5}
    ok(T.cap_check(st, 'pledge', 'pledge:Q', 'strong', d, th)[0], '약정 알림은 상한 밖')
    st = {'sent': [{'day': '2026-12-08', 'level': 'mid', 'kind': 'stock', 'target': 'stock:Q'}]}
    ok(T.cap_check(st, 'stock', 'stock:Q:pf2', 'strong', d, th)[0], '중 뒤 강(P+F2)은 쉼에 안 막힘(대상이 다름)')


def t_run(tmp, hub):
    L = os.path.join(tmp, 'ledger')
    fake_ledger(L)
    up = [100 + i * 0.3 for i in range(300)]
    drop = up + [up[-1] * (1 - 0.02 * k) for k in range(1, 26)]
    keep = T.gather
    T.gather = lambda L_, hub_, H, today, th=None: ({'a50': 15, 'vix': 31, 'top_score': 65, 'top_band': '위험', 'gap200': {'semi': 45}}, {'AAA': bars(drop)})
    try:
        t0 = dt.datetime(2026, 12, 9, 7, 55, tzinfo=KST)
        T.run(L, hub, t=t0)
        A = B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))
        LOG = B.read_jsonl(os.path.join(L, 'wealth', 'turn', 'log.jsonl'))
        ok(all(a['send_at'] == '2026-12-09T08:00+09:00' for a in A), '07:55 계산 → 08:00 보내기')
        ok(any(r['shadow'] and not r['sent'] for r in LOG), '그림자는 기록만(log.jsonl)')
        ok(not any(a['level'] == 'strong' and a['kind'] == 'top' for a in A), '그림자는 알림 줄에 안 쌓임')
        st = [a for a in A if a['kind'] == 'stock']
        ok(st and st[0]['level'] == 'strong', '내 종목 P+F2 강이 알림 줄에')
        ok(os.listdir(os.path.join(L, 'wealth', 'turn', 'vote_req')), '표결 요청이 비공개 장부에(티커)')
        ok(any('표결' in f for f in os.listdir(os.path.join(hub, 'core', 'b', 'inbox'))), '표결 일감이 B inbox에')
        no_ticker_in_public(hub, '신호')
        n = len(A)
        T.run(L, hub, t=t0 + dt.timedelta(days=1))
        ok(len(B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))) == n, '다음 날 같은 상태 → 다시 안 울림(켜짐 유지)')
        LOG2 = B.read_jsonl(os.path.join(L, 'wealth', 'turn', 'log.jsonl'))
        ok(sum(1 for r in LOG2 if r['shadow']) == 1, '그림자 기록은 한 번만(매일 쌓이지 않음)')
        S_ = B.load(os.path.join(L, 'wealth', 'turn', 'state.json'))
        ok(S_['sig']['top_strong:semi']['on'] and not S_['sig']['top_strong:semi']['fired'], '그림자 신호는 켜진 채 안 보낸 것으로 남음')
        T.run(L, hub, t=dt.datetime(2027, 1, 12, 7, 55, tzinfo=KST))
        ok(any(a['kind'] == 'top' and a['level'] == 'strong' for a in B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))), '그림자 끝난 뒤 과열이 이어지면 실제 알림')
        ib = [f for f in os.listdir(os.path.join(hub, 'core', 'b', 'inbox')) if '표결' in f]
        rid = ib[0].rsplit('-', 1)[-1][:-3]
        ok(rid != B.alert_id('vote', 'AAA', '2026-12-09') and os.path.exists(os.path.join(L, 'wealth', 'turn', 'vote_req', rid + '.json')), '공개 요청 id는 티커에서 유도 안 함')
    finally:
        T.gather = keep
    return L


# ───────────── 방아쇠 ─────────────
def t_triggers(tmp, hub):
    L = os.path.join(tmp, 'ledger_t')
    fake_ledger(L)
    cal = {'cols': ['date', 'symbol', 'hour'], 'rows': [['2026-12-10', 'AAA', 'amc'], ['2026-12-10', 'ZZZ', 'amc']]}
    json.dump(cal, open(os.path.join(hub, 'core/data/earnings_cal.json'), 'w'))
    keep = G.last_session
    G.last_session = lambda hub_, t: dt.date(2026, 12, 8)
    try:
        G.run(L, hub, t=dt.datetime(2026, 12, 9, 10, 0, tzinfo=KST))
        ib = os.listdir(os.path.join(hub, 'core/b/inbox'))
        ok(any('실적미리적기' in f for f in ib), '실적 D-1 → 미리 적기 일감')
        ok(not any('실적표결' in f for f in ib), 'D+1 종가 전엔 표결 없음')
        G.run(L, hub, t=dt.datetime(2026, 12, 10, 9, 0, tzinfo=KST))
        A = B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl'))
        e = [a for a in A if a['kind'] == 'earn']
        ok(len(e) == 1 and e[0]['send_at'] == '2026-12-10T21:00+09:00' and '새벽' in e[0]['title'], '발표 날 21:00 알림(한국 새벽 발표)')
        G.last_session = lambda hub_, t: dt.date(2026, 12, 11)
        G.run(L, hub, t=dt.datetime(2026, 12, 12, 7, 0, tzinfo=KST))
        ib = os.listdir(os.path.join(hub, 'core/b/inbox'))
        ok(sum('실적표결' in f for f in ib) == 1, 'D+1 미국 종가 뒤 → 표결 일감 한 번')
        G.run(L, hub, t=dt.datetime(2026, 12, 12, 7, 30, tzinfo=KST))
        ok(sum('실적표결' in f for f in os.listdir(os.path.join(hub, 'core/b/inbox'))) == 1, '30분 뒤 다시 돌아도 한 번만')
        # 약정 — 실제 장부와 같은 칸(state·breaks). 재는 규칙은 test_pledges.py
        os.makedirs(os.path.join(L, 'wealth/why'))
        json.dump({'ticker': 'AAA', 'state': '확정', 'review': '2026-12-11', 'breaks': [{'text': '올해 추정이 5% 넘게 내려감', 'verify': [[{'type': 'eps', 'ticker': 'AAA', 'period': '0y', 'days': 30, 'op': '<=', 'value': -5}]]}]},
                  open(os.path.join(L, 'wealth/why/AAA.json'), 'w'))
        est = B.load(os.path.join(hub, 'core/data/yf_est.json'))
        json.dump({**est, 'at': '2026-12-12'}, open(os.path.join(hub, 'core/data/yf_est.json'), 'w'))
        for m in (0, 30):
            G.run(L, hub, t=dt.datetime(2026, 12, 12, 8, m, tzinfo=KST))
        json.dump(est, open(os.path.join(hub, 'core/data/yf_est.json'), 'w'))
        ok([r['ok'] for r in B.load(os.path.join(L, 'wealth/turn/pledge_state.json'))['rows']] == [True], '실제 모양의 약정을 읽어 닿음을 앎')
        ok(sum('약정닿음' in f for f in os.listdir(os.path.join(hub, 'core/signal/hq/inbox'))) == 1, '약정 닿음 → 전략실 편지는 한 번')
        ok(not any(a['kind'] == 'pledge' for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl'))), '약정 닿음은 휴대폰으로 나가지 않음')
        ok(sum('약정기한' in f for f in os.listdir(os.path.join(hub, 'core/b/inbox'))) == 1, '약정 재검토 기한(review 칸) → 판단 일감 한 번')
        # 표결 2표 → 즉시, 풀림 40%
        os.makedirs(os.path.join(L, 'wealth/votes'))
        vp = os.path.join(L, 'wealth/votes/AAA.json')
        json.dump({'ticker': 'AAA', 'at': '2026-12-12T09:00', 'alt': 'AAA를 빼고 지수 ETF', 'votes': [
            {'who': 'f', 'hold': False, 'prob': 70}, {'who': 't', 'hold': False, 'prob': 60}, {'who': 'c', 'hold': True, 'prob': 30}]}, open(vp, 'w'))
        t1 = dt.datetime(2026, 12, 12, 9, 10, tzinfo=KST)
        G.run(L, hub, t=t1)
        V = [a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if a['kind'] == 'vote']
        ok(len(V) == 1 and V[0]['level'] == 'strong' and V[0]['send_at'] == B.stamp(t1) and '대안' in V[0]['push'], '보유 안 함 2표 → 즉시 강 + 대안')
        json.dump({'ticker': 'AAA', 'at': '2026-12-13T09:00', 'votes': [
            {'hold': False, 'prob': 55}, {'hold': True, 'prob': 30}, {'hold': True, 'prob': 20}]}, open(vp, 'w'))
        G.run(L, hub, t=t1 + dt.timedelta(days=1))
        ok(not B.load(os.path.join(L, 'wealth/turn/trig_state.json'))['votes']['AAA']['on'], '평균 40% 아래 → 풀림')
        json.dump({'ticker': 'AAA', 'at': '2026-12-14T09:00', 'votes': [
            {'hold': False, 'prob': 80}, {'hold': False, 'prob': 75}, {'hold': False, 'prob': 60}]}, open(vp, 'w'))
        G.run(L, hub, t=t1 + dt.timedelta(days=2))
        ok(len([a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if a['kind'] == 'vote']) == 2, '풀린 뒤 다시 2표 → 다시 알림')
        ok(any('판단90일' in f for f in os.listdir(os.path.join(hub, 'core/b/inbox'))), '판단 없음/90일 → 조용히 판단 요청')
        import book as BK
        want = BK.fp_of([{'ticker': 'AAA', 'qty': 10}, {'ticker': 'BBB', 'qty': 5}])
        body = [open(os.path.join(hub, 'core/b/inbox', f), encoding='utf-8').read() for f in os.listdir(os.path.join(hub, 'core/b/inbox')) if '판단90일-acc1-' in f]
        ok(body and all(f'(지문 {want})' in x for x in body), '90일 일감의 지문 = 화면이 견주는 지문(book.fp_of)')
        no_ticker_in_public(hub, '방아쇠')
    finally:
        G.last_session = keep
    return L


# ───────────── 웹 푸시 ─────────────
def t_push(tmp, L):
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization as ser, hashes
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
    ua = ec.generate_private_key(ec.SECP256R1())
    auth = os.urandom(16)
    pub = ua.public_key().public_bytes(ser.Encoding.X962, ser.PublicFormat.UncompressedPoint)
    msg = '{"title":"가짜 AAA 알림"}'.encode()
    body = PU.encrypt(msg, PU.b64u(pub), PU.b64u(auth))
    ok(PU.decrypt(body, ua, auth) == msg, 'aes128gcm 암호화 → 받는 쪽 풀기 같음(RFC 8291)')
    ok(body[16:20] == b'\x00\x00\x10\x00' and body[20] == 65, '머리(rs 4096·키 65바이트)')
    D = os.path.join(tmp, 'data')
    pv, pb = PU.vapid(D)
    ok(PU.public_key(D) == pb and len(PU.ub64(pb)) == 65, 'VAPID 키 스스로 만듦·공개 키 파일')
    ok(oct(os.stat(os.path.join(D, 'wealth/push/vapid.json')).st_mode)[-3:] == '640', '비밀 키 파일 0640')
    ok(PU.vapid(D) == (pv, pb), '두 번째는 같은 키(다시 안 만듦)')
    h = PU.vapid_auth('https://web.push.apple.com/abc', pv, pb)
    jwt = h.split('t=')[1].split(',')[0]
    hd, cl, sg = jwt.split('.')
    claims = json.loads(PU.ub64(cl))
    ok(claims['aud'] == 'https://web.push.apple.com' and claims['sub'].startswith('https://'), 'VAPID aud·sub(https — iOS 받음)')
    raw = PU.ub64(sg)
    k = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), PU.ub64(pb))
    k.verify(encode_dss_signature(int.from_bytes(raw[:32], 'big'), int.from_bytes(raw[32:], 'big')), f'{hd}.{cl}'.encode(), ec.ECDSA(hashes.SHA256()))
    ok(True, 'VAPID 서명 검증')
    for bad in ({'endpoint': 'https://evil.example.com/x', 'keys': {'p256dh': PU.b64u(pub), 'auth': PU.b64u(auth)}},
                {'endpoint': 'http://fcm.googleapis.com/x', 'keys': {'p256dh': PU.b64u(pub), 'auth': PU.b64u(auth)}},
                {'endpoint': 'https://fcm.googleapis.com/x', 'keys': {'p256dh': 'AAAA', 'auth': PU.b64u(auth)}}):
        try:
            PU.check_sub(json.dumps(bad).encode())
            ok(False, '나쁜 구독 거절')
        except PU.Reject:
            ok(True, '나쁜 구독 거절')
    good = lambda ep: PU.check_sub(json.dumps({'endpoint': ep, 'keys': {'p256dh': PU.b64u(pub), 'auth': PU.b64u(auth)}}).encode())  # noqa: E731
    PU.add_sub(D, good('https://web.push.apple.com/ok'))
    PU.add_sub(D, good('https://fcm.googleapis.com/gone'))
    PU.add_sub(D, good('https://updates.push.services.mozilla.com/flaky'))
    S = B.load(PU.subs_path(D))
    S[2]['fails'] = 4
    B.write(PU.subs_path(D), S)

    class R:
        def __init__(s, c):
            s.status = c

        def __enter__(s):
            return s

        def __exit__(s, *a):
            return False
    got = []

    def opener(req, timeout=0):
        got.append(req)
        if 'gone' in req.full_url:
            raise urllib.error.HTTPError(req.full_url, 410, 'gone', {}, None)
        if 'flaky' in req.full_url:
            raise urllib.error.HTTPError(req.full_url, 500, 'x', {}, None)
        return R(201)
    tgs = []
    T0 = dt.datetime(2026, 12, 10, 8, 5, tzinfo=KST)
    before = len(PU.due(L, T0)[0])
    ok(before >= 1, f'보낼 알림이 있음({before})')
    n = PU.send(L, D, opener=opener, tg=lambda s: tgs.append(s) or 'ok (가짜)', t=T0)
    ok(n == before, '안 보낸 알림 모두 보냄')
    ok(got[0].headers.get('Content-encoding') == 'aes128gcm' and got[0].headers.get('Ttl') and got[0].headers.get('Urgency'), '머리 aes128gcm·TTL·Urgency(iOS 필수)')
    left = [s['endpoint'] for s in B.load(PU.subs_path(D))]
    ok(left == ['https://web.push.apple.com/ok'], f'410 구독·5번 실패 구독 자동 정리 ({len(left)})')
    ok(len(tgs) == 1 and not any(t in tgs[0] for t in ('AAA', 'BBB', 'CCC')) and '자산관리사' in tgs[0], '텔레그램 한 통·종목 없음')
    ok(PU.send(L, D, opener=opener, tg=lambda s: 'x', t=T0) == 0, '보낸 것은 다시 안 보냄')
    sh = [a for a in B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl')) if a.get('shadow')]
    ok(not sh, '그림자는 보내기 줄에 없음')
    return D


def t_http(tmp):
    import test_wealth as TW
    D, st = os.path.join(tmp, 'svc2'), os.path.join(tmp, 'svc2_state')
    os.makedirs(D)
    port = TW.free_port()
    p = subprocess.Popen([sys.executable, os.path.join(HUB, 'core', 'radar', 'qa_api.py'), '--ledger', D, '--port', str(port), '--state', st, '--gate'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env={**os.environ, 'ANTHROPIC_API_KEY': ''})
    base = f'http://127.0.0.1:{port}/api'
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(base + '/radar/health', timeout=1)
                break
            except Exception:
                time.sleep(0.1)
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import serialization as ser
        pub = ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(ser.Encoding.X962, ser.PublicFormat.UncompressedPoint)
        sub = json.dumps({'endpoint': 'https://web.push.apple.com/zz', 'keys': {'p256dh': PU.b64u(pub), 'auth': PU.b64u(os.urandom(16))}}).encode()
        c, _, _ = TW.req(base + '/wealth/push/subscribe', sub)
        ok(c == 401, f'쿠키 없이 구독 → 401 ({c})')
        exp = str(int(time.time()) + 3600)
        secret = open(os.path.join(st, 'cookie_secret')).read().strip().encode()
        ck = f'radar_auth={exp}.{hmac.new(secret, exp.encode(), hashlib.sha256).hexdigest()}'
        c, _, _ = TW.req(base + '/wealth/push/key', cookie=ck)
        ok(c == 503, f'키 만들기 전 → 503 ({c})')
        PU.vapid(D)
        c, j, _ = TW.req(base + '/wealth/push/key', cookie=ck)
        ok(c == 200 and j['key'] == PU.public_key(D), '공개 키 GET')
        c, j, _ = TW.req(base + '/wealth/push/subscribe', sub, cookie=ck)
        ok(c == 200 and j['devices'] == 1, f'구독 → 200 ({c})')
        c, _, _ = TW.req(base + '/wealth/push/subscribe', b'{"endpoint":"https://evil.example/x"}', cookie=ck)
        ok(c == 400, f'엉뚱한 주소 구독 → 400 ({c})')
        c, j, _ = TW.req(base + '/wealth/push/unsubscribe', b'{"endpoint":"https://web.push.apple.com/zz"}', cookie=ck)
        ok(c == 200 and j['removed'] == 1 and B.load(PU.subs_path(D)) == [], '구독 풀기')
    finally:
        p.terminate()
        p.wait(5)


# ───────────── 성적표·되짚기 ─────────────
def t_score(tmp):
    spy = bars([100 + i * 0.1 for i in range(120)], end=dt.date(2026, 12, 9))
    aaa = bars([100 - i * 0.2 for i in range(120)], end=dt.date(2026, 12, 9))
    bbb = bars([100 + i * 0.3 for i in range(120)], end=dt.date(2026, 12, 9))
    d0 = spy[0]['date']
    items = [{'group': 'market_bottom', 'day': d0}, {'group': 'market_top', 'day': d0},
             {'group': 'stock_alert', 'day': d0, 'ticker': 'AAA', 'dir': 'sell'},
             {'group': 'judgment', 'day': d0, 'ticker': 'BBB', 'dir': 'buy'},
             {'group': 'alternative', 'day': d0, 'out': ['AAA'], 'in': ['BBB']},
             {'group': 'stock_alert', 'day': spy[-5]['date'], 'ticker': 'AAA', 'dir': 'sell'}]
    sc = SB.score(items, {'SPY': spy, 'AAA': aaa, 'BBB': bbb})
    ok(sc[0]['h'][20] is True and sc[1]['h'][20] is False, '바닥 20일 적중·꼭지 흔들림 없음')
    ok(sc[2]['h'][21] and sc[2]['edge'][21] > 0, '종목 알림: 따랐다면(SPY) > 그대로')
    ok(sc[3]['h'][63] is True, '판단 더 산다 → SPY보다 나음')
    ok(sc[4]['h'][63] is True and sc[4]['h'][252] is None, '대안 3개월 채점·12개월은 아직')
    ok(sc[5]['h'][21] is None, '아직 안 지난 것은 채점 안 함')
    S = SB.summarize(sc, dt.datetime(2026, 12, 10, tzinfo=KST))
    ok(S['ref'] and '참고' in S['line'] and '맞음' in S['line'], '30건 전 → 참고 표시·한 줄')
    L = os.path.join(tmp, 'ledger_s')
    fake_ledger(L)
    os.makedirs(os.path.join(L, 'wealth/judgments/acc1'))
    json.dump({'stocks': [{'ticker': 'AAA', 'me': '뺀다'}], 'alternatives': [{'name': '바벨', 'out': ['AAA'], 'in': ['BBB']}]},
              open(os.path.join(L, 'wealth/judgments/acc1/20261201-0900.json'), 'w'))
    it = SB.items_from(L)
    ok(any(x['group'] == 'judgment' for x in it) and any(x['group'] == 'alternative' for x in it), '장부 판단·대안을 항목으로')


def t_backtest(tmp):
    import random
    random.seed(7)
    n = 900
    c, v, x = [], [], 100.0
    for i in range(n):
        if 400 <= i < 430:
            x *= 0.985
        elif 430 <= i < 470:
            x *= 1.012
        else:
            x *= 1 + random.uniform(-0.008, 0.009)
        c.append(x)
        v.append(36 if 415 <= i < 432 else 16 + random.uniform(-2, 2))
    vol = [1000 + (4000 if i in (436, 437) else 0) for i in range(n)]
    B_ = {'SPY': bars(c, vol), 'QQQ': bars([y * 1.1 for y in c]), '^VIX': bars(v)}
    L = os.path.join(tmp, 'ledger_b')
    doc = BT.run(L, HUB, bars=B_)
    ok(doc and doc['stats']['bottom_fear']['n'] >= 1, '되짚기: VIX 30 돌파 찾음')
    ok(os.path.exists(os.path.join(L, 'wealth/turn/thresholds.json')), '문턱 파일 thresholds.json')
    th = T.thresholds(L)
    ok(th['_stats'].get('bottom_fear') and th['turn_need'] in (2, 3), 'turn_alert가 되짚기 파일을 읽음')


def t_eps(tmp, hub):
    L = os.path.join(tmp, 'ledger_e')
    fake_ledger(L)
    yp = os.path.join(hub, 'core/data/yf_est.json')
    keep = open(yp).read()
    for cur, ago, want in ((-1.2, -1.0, -20.0), (-0.8, -1.0, 20.0), (0.0, 2.0, -100.0)):
        json.dump({'data': {'AAA': {'eps_trend': {'0y': {'current': cur, '30daysAgo': ago}}}}}, open(yp, 'w'))
        ok(T.held_info(L, hub, B.holdings(L), {})['AAA']['eps_chg'] == want, f'EPS 변화 방향({ago}→{cur} = {want}%) — 적자·0도 바르게')
    open(yp, 'w').write(keep)


# ───────────── 걸어 둔 트리거·베타(12/10 13:41 일감) ─────────────
import trigger_watch as TW_  # noqa: E402
import beta as BE  # noqa: E402


def t_live_stage(tmp, hub):
    """12/15 석스님 '시세 빠르게·기준에 따라 말이 달라지게·미리 알리지 말고 선에 오면' — 단계·말·국내 기호·쓰기 줄이기·fresh."""
    m = {'kind': 'price', 'now': 100.0, 'level': 90.0, 'dist_pct': -10.0}
    x = {'id': 's1', 'target': 'AAA', 'cond': {'type': 'price_below', 'value': 90}, 'action': 'AAA 5% 담기', 'side': 'buy', 'state': '대기'}
    ok(TW_.stage_of(x, m) == ('far', 10.0) and '90.00까지 10.0% 더 내려야 — 지금은 아무것도 안 함. 닿으면: AAA 5% 담기' == TW_.say_of(x, m), f'멀리 → far·기본 말 ({TW_.say_of(x, m)})')
    m2 = dict(m, now=92.0, dist_pct=-2.2)
    ok(TW_.stage_of(x, m2)[0] == 'near', '3% 안 → near')
    m3 = dict(m, now=89.0, dist_pct=1.1)
    ok(TW_.stage_of(x, m3)[0] == 'near' and '아직 할 일 아님' in TW_.say_of(dict(x, checks=[{'text': '추정 하향', 'ok': False}]), m3) and '남은 확인: 추정 하향' in TW_.say_of(dict(x, checks=[{'text': '추정 하향', 'ok': False}]), m3), '선만 닿고 발동 전 → 지금 할 일이라고 하지 않음(12/22 페이블)')
    F_ = lambda z: dict(z, state='발동')
    ok(TW_.stage_of(F_(x), m3)[0] == 'hit', '발동하면 → hit')
    m4 = dict(m, now=84.0, dist_pct=7.1)
    ok(TW_.stage_of(F_(x), m4)[0] == 'past', '선 넘어 5% 넘게 더 → past')
    xs = dict(x, say={'far': '아직 — {d}% 남음', 'past': '{d}% 더 빠짐: 남은 몫 나눠 담기'}, past_pct=8)
    ok(TW_.say_of(xs, m) == '아직 — 10.0% 남음', '판단 쪽 say가 기본 말을 대신')
    ok(TW_.stage_of(F_(xs), m4)[0] == 'hit', 'past_pct(8)를 트리거가 정하면 그 기준')
    m5 = dict(m, now=97.0, dist_pct=-7.2)
    ok(TW_.stage_of(dict(x, state='발동'), m5)[0] == 'back', '발동 뒤 선 밖으로 되돌아옴 → back')
    xa = {'cond': {'type': 'price_above', 'value': 110}, 'action': '줄이기', 'state': '대기'}
    ok(TW_.stage_of(F_(xa), {'kind': 'price', 'now': 111.0, 'level': 110.0, 'dist_pct': -0.9})[0] == 'hit', '위로 닿는 조건도 hit')
    xg = {'cond': {'type': 'ma_gap', 'ma': 200, 'op': '<=', 'value': -10}, 'action': 'z', 'state': '대기'}
    ok(TW_.stage_of(F_(xg), {'kind': 'price', 'now': 88.0, 'level': 90.0, 'dist_pct': 2.3})[0] == 'hit', '이격 <= 조건은 아래로 닿음')
    ok(TW_.stage_of(x, {'kind': 'manual'})[0] == 'watch', '글 조건 → watch')
    ok('(a1 0%→5%)' in TW_.say_of(dict(x, account='a1', from_pct=0, to_pct=5), m2), '준비 말에 주문 크기(계좌·몇 %→몇 %)')
    # 국내 6자리 → 풀 기호
    TW_._YMAP = None
    ok(TW_.pool_sym('069500', hub).endswith('.KS') and TW_.pool_sym('SOXX', hub) == 'SOXX', '국내 코드는 풀 기호(.KS), 미국은 그대로')
    # 쓰기 줄이기: 시세 칸만 바뀌면 15분 안엔 안 씀
    L = os.path.join(tmp, 'ledger_s')
    D = os.path.join(tmp, 'data_s')
    fake_ledger(L)
    os.makedirs(os.path.join(L, 'wealth'), exist_ok=True)
    json.dump({'triggers': [dict(x)]}, open(os.path.join(L, 'wealth/triggers.json'), 'w'))
    q = {'px': {'AAA': 100.0}, 'bars': {}, 'ind': {}, 'eps': {}}
    t0 = dt.datetime(2026, 12, 15, 0, 1, tzinfo=KST)
    r1 = TW_.run(L, hub, D, t=t0, q=q)
    r2 = TW_.run(L, hub, D, t=t0 + dt.timedelta(minutes=1), q={'px': {'AAA': 99.5}, 'bars': {}, 'ind': {}, 'eps': {}})
    r3 = TW_.run(L, hub, D, t=t0 + dt.timedelta(minutes=16), q={'px': {'AAA': 99.0}, 'bars': {}, 'ind': {}, 'eps': {}})
    ok(r1['wrote'] and not r2['wrote'] and r3['wrote'], f"시세 칸만 바뀜 → 15분에 한 번만 씀 ({r1['wrote']},{r2['wrote']},{r3['wrote']})")
    r4 = TW_.run(L, hub, D, t=t0 + dt.timedelta(minutes=17), q={'px': {'AAA': 89.0}, 'bars': {}, 'ind': {}, 'eps': {}})
    ok(r4['wrote'] and r4['fired'], '닿으면 바로 씀(발동)')
    A = [a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if a['kind'] == 'trigger']
    ok(A and 'AAA 5% 담기' in (A[0].get('tg') or '') and '사자' in A[0]['tg'], f"발동 tg: 사자·할 일 ({A[0].get('tg') if A else ''})")
    ls = B.load(os.path.join(L, 'wealth/live_syms.json'), {}) or {}
    ok('AAA' in (ls.get('syms') or []), '장중 시세 종목표(비공개 live_syms.json)에 트리거 대상')


def t_trigwatch(tmp, hub):
    L = os.path.join(tmp, 'ledger_w')
    D = os.path.join(tmp, 'data_w')
    fake_ledger(L)
    trs = {'triggers': [
        {'id': 't1', 'target': 'AAA', 'cond': {'type': 'price_below', 'value': 90}, 'action': '가짜 계좌1에서 AAA 10%→5%, BBB 넣기',
         'until': '2027-03-01', 'basis': '가짜 근거', 'level': 'strong', 'state': '대기'},
        {'id': 't2', 'target': 'CCC', 'cond': {'type': 'price_above', 'value': 200}, 'release': {'type': 'price_below', 'value': 50},
         'action': 'x', 'until': '2027-03-01', 'state': '대기'},
        {'id': 't3', 'target': 'vix', 'cond': {'type': 'indicator', 'op': '>=', 'value': 30}, 'action': 'y', 'until': '2026-12-01', 'state': '대기'},
        {'id': 't4', 'target': 'BBB', 'cond': {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 30}, 'action': 'z', 'until': '2027-03-01', 'state': '대기'},
        {'id': 't5', 'target': 'DDD', 'cond': {'type': 'price_below', 'value': 98}, 'action': 'DDD 3% 담기', 'side': 'buy', 'until': '2027-03-01', 'state': '대기'}]}
    os.makedirs(os.path.join(L, 'wealth'), exist_ok=True)
    json.dump(trs, open(os.path.join(L, 'wealth/triggers.json'), 'w'))
    q = {'px': {'AAA': 88.0, 'CCC': 45.0, 'BBB': 100.0, 'DDD': 100.0}, 'bars': {'BBB': bars([80 + i * 0.1 for i in range(80)])}, 'ind': {'vix': 35}, 'eps': {}}
    t0 = dt.datetime(2026, 12, 10, 23, 45, tzinfo=KST)
    r = TW_.run(L, hub, D, t=t0, q=q)
    J = {x['id']: x for x in B.load(os.path.join(L, 'wealth/triggers.json'))['triggers']}
    ok(J['t1']['state'] == '발동' and r['fired'], '가격대 닿음 → 발동')
    ok(J['t2']['state'] == '해제', 'release 닿음 → 해제')
    ok(J['t3']['state'] == '만료', '기한 지남 → 만료')
    ok(J['t4']['state'] == '대기' and J['t4'].get('checked'), '안 닿음 → 대기(확인 시각)')
    m4 = J['t4'].get('measure') or {}
    ok(m4.get('level') and m4.get('ma') and abs(m4['level'] / m4['ma'] - 1.3) < 1e-3 and m4.get('dist_pct') is not None, f'이동평균 조건도 가격 문턱·거리로 바꿈 ({m4})')
    ok(J['t5'].get('near_at') and (J['t5'].get('measure') or {}).get('dist_pct') == -2.0, '문턱 3% 안 → 가까워짐 표시')
    N = [a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if a['kind'] == 'near']
    ok(not N, '가까워짐은 알림 줄 없음 — 화면 표시만(12/15 석스님 "미리 주지 말고 기준선에 오면 연락")')
    ok(J['t5'].get('stage') == 'near' and '선까지 2.0%' in (J['t5'].get('say_now') or '') and 'DDD 3% 담기' in J['t5']['say_now'], f"단계 near·그 단계 말 ({J['t5'].get('say_now')})")
    ok(J['t1'].get('stage') == 'hit' and '지금 할 일' in (J['t1'].get('say_now') or ''), f"발동 → 단계 hit·말 '지금 할 일' ({J['t1'].get('say_now')})")
    TW_.run(L, hub, D, t=t0 + dt.timedelta(minutes=10), q=q)
    ok(not [a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if a['kind'] == 'near'], '다음 회차에도 가까워짐 알림 없음')
    ok(TW_.is_near({'kind': 'price', 'dist_pct': 3.5, 'vol_x': 0.5}) is False, '3% 밖이면 흔들림이 작아도 가까워짐 아님(12/13 H7)')
    A = [a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if a['kind'] == 'trigger' and '다시' not in a['title']]
    ok(len(A) == 1 and A[0]['loud'] and '10%→5%' in A[0]['push'], '발동 알림: 강·웹 푸시 본문에 행동')
    hq = [f for f in os.listdir(os.path.join(hub, 'core/b/inbox')) if '행동알림' in f]
    ok(hq, '세 곳 ③: B inbox 행동알림 편지(B 실행기 깨움)')
    body = open(os.path.join(hub, 'core/b/inbox', hq[0]), encoding='utf-8').read()
    ok('- 실행: B만' in body, '행동알림은 B만(API 실행기는 푸시 못 함 — 12/14 H9)')
    ok('급함: 즉시' in body and 'PushNotification' in body and not any(x in body for x in ('AAA', 'BBB', 'CCC', '가짜 계좌')), '편지엔 id만(종목 0)')
    # 세 곳 ①②: 웹 푸시 + 텔레그램 '행동 알림' + 5분 뒤 한 번 더
    tgs = []
    PU.send(L, D, dry=False, opener=lambda *a, **k: None, tg=lambda s: tgs.append(s) or 'ok', t=t0)
    ok(tgs and '선에 닿음' in tgs[0] and '10%→5%' in tgs[0] and '지금 할 일' in tgs[0], f'텔레그램: 닿은 선과 지금 할 일(개인 채팅, 12/15) ({tgs[:1]})')
    PU.send(L, D, tg=lambda s: tgs.append(s) or 'ok', t=t0 + dt.timedelta(minutes=10))
    ok(len(tgs) == 2 and '다시' in tgs[1], '강하면 텔레그램 한 번 더')
    # 다시 알림: 다음 날 하루 한 번, 봤음이면 멈춤
    TW_.run(L, hub, D, t=t0 + dt.timedelta(days=1, hours=-10), q=q)
    TW_.run(L, hub, D, t=t0 + dt.timedelta(days=1, hours=-9), q=q)
    rep = [a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if '다시 알림' in a.get('title', '')]
    ok(len(rep) == 1, '봤음 전 하루 한 번 다시')
    os.makedirs(os.path.join(D, 'wealth/push'), exist_ok=True)
    json.dump([{'id': 't1'}], open(os.path.join(D, 'wealth/push/ack.json'), 'w'))
    TW_.run(L, hub, D, t=t0 + dt.timedelta(days=2, hours=-10), q=q)
    rep = [a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if '다시 알림' in a.get('title', '')]
    ok(len(rep) == 1, '봤음 누르면 다시 알림 멈춤')
    os.remove(os.path.join(D, 'wealth/push/ack.json'))
    p_ = B.load(os.path.join(L, 'wealth/triggers.json'))   # '봤음' 기록은 트리거에도 남음 — 시험이라 되돌림
    [x.pop('acked', None) for x in p_['triggers']]
    B.write(os.path.join(L, 'wealth/triggers.json'), p_)
    for k in (3, 4):
        TW_.run(L, hub, D, t=t0 + dt.timedelta(days=k, hours=-10), q=q)
    rep = [a for a in B.read_jsonl(os.path.join(L, 'wealth/alerts.jsonl')) if '다시 알림' in a.get('title', '')]
    ok(len(rep) == 2, f'다시 알림은 발동 뒤 3일까지만(4일째 없음) ({len(rep)})')


def t_beta():
    import random
    random.seed(3)
    m, a, lo = [100.0], [50.0], [30.0]
    for i in range(300):
        r = random.gauss(0, 0.01)
        m.append(m[-1] * (1 + r))
        a.append(a[-1] * (1 + 1.5 * r + random.gauss(0, 0.002)))
        lo.append(lo[-1] * (1 + 0.4 * r + random.gauss(0, 0.002)))
    fx = [1300 + i * 0.5 for i in range(301)]
    kr = [x * f / 1000 for x, f in zip(m, fx)]
    kr = kr[:1] + kr[:-1]  # 서울 장은 전날 밤 뉴욕 장을 따라감(1일 시차)
    bt = BE.compute({'QQQ': bars(m), 'SPY': bars(m), 'AAA': bars(a), 'BBB': bars(lo), 'KRW=X': bars(fx), 'CCC.KS': bars(kr)},
                    ['AAA', 'BBB', 'CCC.KS'])
    ok(1.35 <= bt['AAA']['qqq'] <= 1.65, f'고베타 값 범위 ({bt["AAA"]["qqq"]})')
    ok(0.3 <= bt['BBB']['qqq'] <= 0.5 and bt['BBB']['qqq_6m'] is not None, f'저베타·6개월 보조 ({bt["BBB"]["qqq"]})')
    ok(bt['CCC.KS']['basis'] == '원화' and 0.95 <= bt['CCC.KS']['qqq'] <= 1.05, f'국내 상장 원화 기준·1일 시차 ({bt["CCC.KS"]["qqq"]})')
    ok(bt['CCC.KS'].get('lag') == 1 and bt['CCC.KS'].get('qqq_same') is not None and abs(bt['CCC.KS']['qqq_same']) < 0.3,
       f'같은 날짜 베타는 참고로만 ({bt["CCC.KS"].get("qqq_same")})')
    # 시차 맞춤: 미국만 쉰 날·한국만 쉰 날·주말 뒤·첫 미국 값 전·지수 끊김(4일 넘음)
    us = {'2026-03-02': 1.0, '2026-03-03': 2.0, '2026-03-05': 4.0, '2026-03-06': 5.0, '2026-03-20': 9.0}
    kr = {d: 0 for d in ('2026-03-02', '2026-03-03', '2026-03-04', '2026-03-06', '2026-03-09', '2026-03-13', '2026-03-23')}
    got = BE.lag1(kr, us)
    ok(got == {'2026-03-03': 1.0, '2026-03-04': 2.0, '2026-03-06': 4.0, '2026-03-09': 5.0, '2026-03-23': 9.0},
       f'1일 시차: 앞선 마지막 미국 거래일, 4일 넘게 끊기면 뺌 ({got})')
    import ask_api as AA
    da = lambda s: dt.date.fromisoformat(s)  # noqa: E731
    got2 = dict(AA.lag1([(da(d), 0) for d in sorted(kr)], [(da(d), v) for d, v in us.items()]))
    ok({str(k): v for k, v in got2.items()} == got, 'ask_api·beta.py 시차 맞춤이 같음')
    ok(all(AA.is_kr(t) for t in ('CCC.KS', '069500', '0271B0', '005930.KQ')) and not any(AA.is_kr(t) for t in ('AAPL', 'BRK.B', 'QQQ')), '국내 상장 판정')


def t_ack_http(tmp):
    import test_wealth as TW
    D, st = os.path.join(tmp, 'svc3'), os.path.join(tmp, 'svc3_state')
    os.makedirs(D)
    port = TW.free_port()
    p = subprocess.Popen([sys.executable, os.path.join(HUB, 'core', 'radar', 'qa_api.py'), '--ledger', D, '--port', str(port), '--state', st, '--gate'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env={**os.environ, 'ANTHROPIC_API_KEY': ''})
    base = f'http://127.0.0.1:{port}/api'
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(base + '/radar/health', timeout=1)
                break
            except Exception:
                time.sleep(0.1)
        c, _, _ = TW.req(base + '/wealth/ack', b'{"id":"t1"}')
        ok(c == 401, '쿠키 없이 봤음 → 401')
        exp = str(int(time.time()) + 3600)
        secret = open(os.path.join(st, 'cookie_secret')).read().strip().encode()
        ck = f'radar_auth={exp}.{hmac.new(secret, exp.encode(), hashlib.sha256).hexdigest()}'
        c, _, _ = TW.req(base + '/wealth/ack', b'{"id":"t1"}', cookie=ck)
        ok(c == 200 and 't1' in B.acks(D), '봤음 → 자료 폴더 ack.json')
        c, _, _ = TW.req(base + '/wealth/ack', b'{"id":"../x y"}', cookie=ck)
        ok(c == 400, '이상한 id 거절')
    finally:
        p.terminate()
        p.wait(5)


def run(tmp):
    hub = os.path.join(tmp, 'hub2')
    fake_hub(hub)
    t_signals(hub)
    t_caps()
    L = t_run(tmp, hub)
    t_triggers(tmp, hub)
    t_push(tmp, L)
    t_http(tmp)
    t_score(tmp)
    t_backtest(tmp)
    t_eps(tmp, hub)
    t_trigwatch(tmp, hub)
    t_live_stage(tmp, hub)
    t_beta()
    t_ack_http(tmp)
    return N


if __name__ == '__main__':
    import urllib.error  # noqa: F401
    with tempfile.TemporaryDirectory() as d:
        print(f'통과 {run(d)}')
