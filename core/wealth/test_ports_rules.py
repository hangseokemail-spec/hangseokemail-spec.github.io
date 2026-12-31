#!/usr/bin/env python3
"""추천 포트 종목 '빼는 조건'(break_rule)·P9·비중 되돌리기 시험 (12/16 석스님 01:44).
가짜 허브(px·yf_est·실적 달력)와 가짜 장부로 ports_watch.run을 돌려 P9가 울리는지, 둘 이상이면 '교체 우선'인지 본다.
  python3 core/wealth/test_ports_rules.py   → 실패가 있으면 끝 코드 1"""
import datetime as dt
import glob
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import break_rules as BR  # noqa: E402
import ports_watch as PW  # noqa: E402
import ports_track as PT  # noqa: E402

FAIL = []


def ok(c, what):
    if not c:
        FAIL.append(what)
        print('실패:', what)


def px_file(hub, t, closes, d0=dt.date(2025, 1, 2)):
    p = os.path.join(hub, 'stock', 'data', 'px', f'{t}.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump({'d0': int(d0.strftime('%Y%m%d')), 'dd': [1] * (len(closes) - 1), 'c': closes}, open(p, 'w'))


def make(bad_eps=True, bad_trend=True):
    hub, L = tempfile.mkdtemp(), tempfile.mkdtemp()
    n = 300
    days = [(dt.date(2025, 1, 2) + dt.timedelta(days=i)).isoformat() for i in range(n)]
    px_file(hub, 'SPY', [100 + i * 0.1 for i in range(n)])
    px_file(hub, 'QQQ', [100 + i * 0.1 for i in range(n)])
    px_file(hub, 'SGOV', [100.0 * 1.00016 ** i for i in range(n)])
    px_file(hub, 'AAA', [200 - i * 0.4 for i in range(n)] if bad_trend else [100 + i * 0.2 for i in range(n)])
    px_file(hub, 'BBB', [100 + i * 0.2 for i in range(n)])
    os.makedirs(os.path.join(hub, 'core', 'data'))
    Y = {'AAA': {'eps_trend': {'+1y': {'current': 9.0 if bad_eps else 10.1, '60daysAgo': 10.0}}, 'revenue_estimate': {'+1y': {'avg': 100.0}}},
         'BBB': {'eps_trend': {'+1y': {'current': 11.0, '60daysAgo': 10.0}}, 'revenue_estimate': {'+1y': {'avg': 100.0}}}}
    json.dump({'at': days[-1] + ' 09:00 KST', 'data': Y}, open(os.path.join(hub, 'core', 'data', 'yf_est.json'), 'w'))
    json.dump({'cols': ['date', 'symbol'], 'rows': []}, open(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), 'w'))
    os.makedirs(os.path.join(L, 'wealth', 'judgments', 'all'))
    fill = (dt.date.fromisoformat(days[-30]) + dt.timedelta(days=1)).isoformat() + 'T05:00+09:00'
    j = {'at': fill, 'picks': [{'direction': '공격', 'break': '말로 된 까닭', 'holdings': [{'ticker': 'AAA', 'weight': 50, 'kind': '기업'}, {'ticker': 'BBB', 'weight': 40, 'kind': '기업'}, {'ticker': 'SGOV', 'weight': 10, 'kind': 'ETF'}]}],
         'model_ports': [{'direction': '공격', 'fill_at': fill, 'holdings': [{'ticker': 'AAA', 'weight': 50}, {'ticker': 'BBB', 'weight': 40}, {'ticker': 'SGOV', 'weight': 10}]}]}
    BR.fill_doc(j)
    json.dump(j, open(os.path.join(L, 'wealth', 'judgments', 'all', '20250101-0000.json'), 'w'), ensure_ascii=False)
    return hub, L


def req_of(L):
    fs = glob.glob(os.path.join(L, 'wealth', 'ports', 'req', '*.json'))
    return json.load(open(fs[0])) if fs else None


def t_fill():
    _, L = make()
    j = json.load(open(glob.glob(os.path.join(L, 'wealth', 'judgments', 'all', '*.json'))[0]))
    hs = j['picks'][0]['holdings'] + j['model_ports'][0]['holdings']
    ok(all(h.get('break_rule') and len(h['break_rule']['rules']) >= 2 for h in hs), '모든 종목 break_rule 둘 이상')
    ok(j['model_ports'][0]['holdings'][0]['break_rule']['why'] == '말로 된 까닭', '말로 된 까닭은 why에')
    ok(all(h['break_rule'].get('line') for h in hs), '화면 한 줄 line')


def t_p9_two():
    hub, L = make(bad_eps=True, bad_trend=True)
    os.environ['SEOKS_NO_PUSH'] = '1'
    PW.run(L, hub, dry=False)
    r = req_of(L)
    trig = [c for h in (r or {}).get('hits', []) for c in h['trig']]
    p9 = [c for c in trig if c['code'] == 'P9']
    ok(len(p9) == 1 and p9[0]['why'].startswith('AAA: 교체 우선'), f'P9 둘 깨짐 → 교체 우선 ({p9})')
    ok(not any('BBB' in c['why'] for c in p9), '멀쩡한 BBB는 안 울림')
    ok(os.path.exists(os.path.join(L, 'wealth', 'ports', 'est_snap.json')), '내년 매출 추정 스냅 기록')
    # 12/16 석스님 01:53 — 교체 우선도 급한 일감 대신 다음 토요일 협의체 안건 맨 앞(JUDGE 14절)
    inbox = glob.glob(os.path.join(hub, 'core', 'b', 'inbox', '*.md'))
    ok(not inbox, f'주중 방아쇠는 B 일감을 안 냄 ({inbox})')
    qs = glob.glob(os.path.join(L, 'wealth', 'ports', 'council', '*', 'queue.jsonl'))
    ok(qs and 'AAA: 교체 우선' in open(qs[0]).read(), '다음 토요일 안건 queue.jsonl에 쌓임')
    ok(r and r.get('queued') is True, '요청 기록에 queued 표시')
    shutil.rmtree(hub); shutil.rmtree(L)


def t_p4_v2():
    """12/22 다2 — 금요일·휴장 전날 발표가 다음 거래일에. 공식(v1)은 그대로, v2는 그림자 파일에만."""
    hub, L = tempfile.mkdtemp(), tempfile.mkdtemp()
    os.makedirs(os.path.join(hub, 'core', 'data'))
    json.dump({'us': {'closed': {'2026-12-25': 'x', '2026-11-26': 'x'}}}, open(os.path.join(hub, 'core', 'calendar.json'), 'w'))
    json.dump({'cols': ['date', 'symbol'], 'rows': [['2026-12-10', 'THU'], ['2026-12-11', 'FRI'], ['2026-12-14', 'MON'], ['2026-12-24', 'EVE'], ['2026-12-11', 'FRI'], ['2026-11-25', 'WED'], ['2026-11-27', 'HALF']]},
              open(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), 'w'))
    T = {'THU', 'FRI', 'MON', 'EVE', 'WED', 'HALF'}
    D = dt.date.fromisoformat
    us = ['2026-11-25', '2026-11-27', '2026-11-30', '2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14', '2026-12-15', '2026-12-24', '2026-12-28']
    v2 = lambda d, u=us: [t for t, _ in PW.earnings_hits_v2(hub, T, D(d), u)]   # noqa: E731
    ok(v2('2026-12-11') == ['THU'] and v2('2026-12-15') == ['MON'], '화~금은 옛 규칙과 같음')
    ok(v2('2026-12-14') == ['FRI'] and PW.earnings_hits(hub, T, D('2026-12-14')) == [], '금요일 발표는 월요일에(중복 줄도 하나)')
    ok(v2('2026-12-28') == ['EVE'], '성탄절+주말 앞 발표는 월요일에')
    ok(v2('2026-11-27') == ['WED'] and v2('2026-11-30') == ['HALF'], '휴장 다음 반일장도 거래일')
    ok(v2('2026-12-15', [d for d in us if d != '2026-12-14']) == ['MON'], 'SPY 봉이 하루 비어도 이미 처리한 금요일이 다시 안 걸림')
    ok(PW.P4_RULE == 'v1', '한 달 평가 동안 공식은 옛 규칙(1/22에 바꿈)')
    shutil.rmtree(hub); shutil.rmtree(L)
    # run: 그림자는 한 번만, 공식 방아쇠엔 없음
    hub, L = make(bad_eps=False, bad_trend=False)
    last = max(PW.series(hub, 'SPY'))
    k = (D(last) - dt.timedelta(days=D(last).weekday())).isoformat()   # 마지막 봉을 월요일로 자름
    n = (D(k) - dt.date(2025, 1, 2)).days + 1
    for t in ('SPY', 'QQQ', 'SGOV', 'AAA', 'BBB'):
        px_file(hub, t, json.load(open(os.path.join(hub, 'stock', 'data', 'px', f'{t}.json')))['c'][:n])
        p = os.path.join(hub, 'stock', 'data', 'px', f'{t}.json'); o = json.load(open(p))
        days = [dt.date(2025, 1, 2) + dt.timedelta(days=i) for i in range(n)]; keep = [i for i, d in enumerate(days) if d.weekday() < 5]
        json.dump({'d0': int(days[keep[0]].strftime('%Y%m%d')), 'dd': [(days[b] - days[a]).days for a, b in zip(keep, keep[1:])], 'c': [o['c'][i] for i in keep]}, open(p, 'w'))
    json.dump({'cols': ['date', 'symbol'], 'rows': [[(D(k) - dt.timedelta(days=3)).isoformat(), 'BBB']]}, open(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), 'w'))
    for _ in range(3):
        PW.run(L, hub, dry=False)
    f = os.path.join(L, 'wealth', 'ports', 'shadow', 'p4_v2.jsonl')
    ok(os.path.exists(f) and len(open(f).readlines()) == 1, '그림자는 발표마다 한 줄')
    ok('P4' not in json.dumps(req_of(L) or {}), '공식 방아쇠에는 안 들어감')
    shutil.rmtree(hub); shutil.rmtree(L)


def t_p9_one():
    hub, L = make(bad_eps=True, bad_trend=False)
    PW.run(L, hub, dry=False)
    p9 = [c for h in (req_of(L) or {}).get('hits', []) for c in h['trig'] if c['code'] == 'P9']
    ok(len(p9) == 1 and '교체 우선' not in p9[0]['why'] and '60일' in p9[0]['why'], f'P9 하나 깨짐 → 점검만 ({p9})')
    shutil.rmtree(hub); shutil.rmtree(L)


def t_p9_none():
    hub, L = make(bad_eps=False, bad_trend=False)
    PW.run(L, hub, dry=False)
    p9 = [c for h in (req_of(L) or {}).get('hits', []) for c in h['trig'] if c['code'] == 'P9']
    ok(not p9, f'멀쩡하면 P9 없음 ({p9})')
    shutil.rmtree(hub); shutil.rmtree(L)


def t_guide():
    class C(BR.Ctx):
        def __init__(self):
            self.hub, self._px, self._rate, self.spy = '/nope', {}, (4.0, 4.0), {}
            self.Y = {'AAA': {'revenue_estimate': {'+1y': {'avg': 96.0}}}}
            self.snap = {'AAA': {'2026-12-01': 100.0, '2026-12-10': 99.0}}
            self.today = '2026-12-14'

        def last_earn(self, t):
            return '2026-12-11'
    res = BR.evaluate({'rules': [{'kind': 'guide', 'le': -3, 'text': 'g'}]}, 'AAA', C())
    ok(res[0]['hit'] and round(res[0]['val'], 2) == -3.03, f'가이던스 뒤 추정 −3% ({res})')
    c = C(); c.today = '2026-12-30'
    ok(not BR.evaluate({'rules': [{'kind': 'guide', 'le': -3, 'text': 'g'}]}, 'AAA', c)[0]['hit'], '발표 7일 지나면 guide 안 봄')


def t_rebal():
    d = ['2027-03-30', '2027-03-31', '2027-04-01', '2027-04-02']
    reb = []
    PT.simulate([('2027-03-30', {'AAA': .6, 'BBB': .4}, 'x')], {'AAA': dict(zip(d, [10, 13, 13, 13])), 'BBB': dict(zip(d, [10] * 4))}, d, reb)
    ok(len(reb) == 1 and reb[0]['d'] == '2027-04-01' and '목표 비중 복귀' in reb[0]['why'], f'분기 첫 거래일 되돌림 ({reb})')
    L = tempfile.mkdtemp()
    os.makedirs(os.path.join(L, 'wealth', 'judgments', 'all'))
    json.dump({'at': 'x'}, open(os.path.join(L, 'wealth', 'judgments', 'all', '1.json'), 'w'))
    ok(PT.record_rebal(L, {'공격': reb}) == 1 and PT.record_rebal(L, {'공격': reb}) == 0, '장부 port_changes rebalance 한 번만')
    j = json.load(open(os.path.join(L, 'wealth', 'judgments', 'all', '1.json')))
    ok(j['port_changes'][0]['kind'] == 'rebalance', 'kind rebalance')
    shutil.rmtree(L)


def t_council():
    """12/16 주간 협의체 — 쌓인 방아쇠로 안건 묶음, P9 둘 이상 포트가 안건 맨 앞 '교체 검토', 마감 뒤 tick이 결정 일감(티커 없음)."""
    import ports_council as PC
    import wbase as B
    hub, L = make(bad_eps=True, bad_trend=True)
    PW.run(L, hub, dry=False)
    t = B.now()
    t -= dt.timedelta(days=max(0, t.weekday() - 4))   # 주말에 돌리면 여드레 뒤 tick이 같은 주를 새로 열어 결정 일감이 비켜 감 — 금요일로 맞춤
    key = PC.week_key(PC.saturday_for(t))
    r = PC.dossier(L, hub, key, t)
    ok(r and r[0]['ports'][0]['p9_count'] == 1 and any(c['code'] == 'P9' for c in r[0]['ports'][0]['triggers']), '안건 ⑤에 P9')
    ok(PC.agenda(r[0])[0]['head'] == '교체 검토', 'P9 둘 이상 → 안건 맨 앞 교체 검토')
    PC.ask(L, hub, key, t)
    ok(os.path.exists(os.path.join(L, 'wealth', 'council-req', f"ports-{key.replace('-', '').lower()}-gem.json")), '제미나이 자리 요청(장부)')
    mreq = open(os.path.join(PC.cdir(L, key), 'ask_muse.txt')).read()
    ok('AAA' in mreq and '%)' not in mreq, '뮤즈에게 보낼 글엔 종목만, 비중 없음')
    asked = {os.path.basename(f) for f in glob.glob(os.path.join(hub, 'core', 'b', 'inbox', '*.md'))}
    ok(len(asked) == 2 and not any('AAA' in open(os.path.join(hub, 'core', 'b', 'inbox', f)).read() for f in asked), '페이블 의견·다른 AI 의견 일감(티커 없음)')
    # 다시 묻기 — 같은 날 같은 안건은 그대로, 안건이 바뀌면 새 번호·새 일감이고 앞 회차 파일은 비켜 둔다
    d, box = PC.cdir(L, key), os.path.join(hub, 'core', 'b', 'inbox')
    first = json.load(open(os.path.join(d, 'ask.json')))
    ok(PC.ask(L, hub, key, t) is None and json.load(open(os.path.join(d, 'ask.json'))) == first, '같은 날 같은 안건은 다시 묻지 않음')
    ok(all('claim.py take' in open(os.path.join(box, f)).read() and 'sent_' in open(os.path.join(box, f)).read() for f in asked if '다른-AI' in f), '메일은 차례를 잡은 실행기만 보냄')
    for f in ('agenda.json', 'decision.json', 'plan.json', 'applied.json', 'seat_gpt.json'):
        B.write(os.path.join(d, f), {'old': 1}, mode=0o644)
    PC.queue(L, [{'port': r[0]['ports'][0]['port'], 'trig': [{'code': 'X1', 'why': '새 사고'}]}], t, key)
    PC.dossier(L, hub, key, t)
    PC.ask(L, hub, key, t)
    again = json.load(open(os.path.join(d, 'ask.json')))
    ok(again['round'] == 2 and not set(again['ids'].values()) & set(first['ids'].values()), '안건이 바뀌면 새 번호')
    ok(not any(os.path.exists(os.path.join(d, f)) for f in ('agenda.json', 'decision.json', 'plan.json', 'applied.json', 'seat_gpt.json'))
       and glob.glob(os.path.join(d, 'before-*', 'decision.json')) and glob.glob(os.path.join(d, 'before-*', 'ask.json')), '앞 회차 파일은 옆 폴더로')
    ok(len(glob.glob(os.path.join(box, '*2회차*'))) == 2, '새 회차 일감 두 장')
    ad = PC.ask(L, hub, t=t + dt.timedelta(days=5), adhoc='시험', week=key)[0]
    ok(ad['week'].startswith(key + '-adhoc-') and json.load(open(os.path.join(L, 'wealth/ports/council', ad['week'], 'dossier.json')))['us_window'] == r[0]['us_window'], '다시 여는 회의는 원래 주의 자료 창')
    shutil.rmtree(PC.cdir(L, ad['week']))
    PC.tick(L, hub, t=t + dt.timedelta(days=8))
    inbox = [f for f in glob.glob(os.path.join(hub, 'core', 'b', 'inbox', '*.md')) if '협의체-결정' in f]
    ok(len(inbox) == 1 and '모델: top' in open(inbox[0]).read() and 'AAA' not in open(inbox[0]).read(), '마감 뒤 결정 일감(top, 티커 없음)')
    seats = [json.load(open(f))['state'] for f in glob.glob(os.path.join(PC.cdir(L, key), 'seat_*.json'))]
    ok(seats.count('불참') == 6, '안 온 자리는 불참')
    sat = dt.datetime(2027, 1, 9, 9, 15, tzinfo=B.KST)
    B.write(os.path.join(L, 'wealth/ports/council', PC.week_key(sat.date()), 'ask.json'), ['x'], mode=0o644)
    PC.tick(L, hub, t=sat)
    ok(True, '깨진 ask.json이 있어도 차례가 끝까지 돎')
    shutil.rmtree(hub); shutil.rmtree(L)


def t_p4_shadow_isolated():
    """12/22 다2 — P4 v2 비교를 끈 판·켠 판·쓰기 실패·계산 실패에서 공식 상태(seen·요청·안건·스냅)와 출력이 같고, 섞여 든 그림자 키는 옮겨진다."""
    import contextlib, glob, io, re   # noqa: E401
    real, keep_loop = PW.earnings_hits_v2, os.environ.get('SEOKS_NO_PUSH')
    os.environ['SEOKS_NO_PUSH'] = '1'

    def one(v2, block=False, pre=None, pre2=None):
        hub, L = make(bad_eps=True, bad_trend=True)
        P_ = lambda *a: os.path.join(L, 'wealth', 'ports', *a)   # noqa: E731
        os.makedirs(P_(), exist_ok=True)
        if block:
            open(P_('shadow'), 'w').close()   # 폴더 자리에 파일 — 쓰기 실패
        if pre2 is not None:
            os.makedirs(P_('shadow'))
            json.dump(pre2, open(P_('shadow', 'p4_v2_seen.json'), 'w'))   # 깨진(배열) 그림자 중복 기록
        if pre:
            json.dump(pre, open(P_('seen.json'), 'w'), ensure_ascii=False)
        day = dt.date.fromisoformat(max(PW.series(hub, 'SPY'))) + dt.timedelta(days=1)
        PW.earnings_hits_v2, buf = v2, io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                PW.run(L, hub, dry=False, t=dt.datetime.combine(day, dt.time(7, 20), dt.timezone(dt.timedelta(hours=9))))
        finally:
            PW.earnings_hits_v2 = real
        rd = lambda p: re.sub(r'"(id|req)": ?"[^"]+"', '', open(p, encoding='utf-8').read()) if os.path.isfile(p) else None   # noqa: E731
        off = [rd(P_('seen.json')), rd(P_('est_snap.json')), [rd(p) for p in sorted(glob.glob(P_('req', '*')))],
               [rd(p) for p in sorted(glob.glob(P_('council', '*', '*')))], buf.getvalue()]
        got = off, rd(P_('shadow', 'p4_v2.jsonl')), json.loads(rd(P_('shadow', 'p4_v2_seen.json')) or '{}')
        shutil.rmtree(hub), shutil.rmtree(L)
        return got

    def boom(*a):
        raise ValueError('일부러')
    hit = lambda *a: [('BBB', '2026-01-01')]   # noqa: E731
    base, sh0, _ = one(lambda *a: [])
    on, sh, sn = one(hit)
    ok(base[0] and 'v2|' not in on[0], '공식 seen에 그림자 키 없음')
    ok(sh0 is None and sh and 'BBB' in sh and sn, '비교는 그림자 파일에만')
    ok(base == on == one(hit, block=True)[0] == one(boom)[0], '끔 = 켬 = 쓰기 실패 = 계산 실패')
    mix, _, sn = one(lambda *a: [], pre={'v2|공격|BBB|2026-01-01': '2026-01-02'})
    ok('v2|' not in mix[0] and sn == {'공격|BBB|2026-01-01': '2026-01-02'}, '섞여 든 키는 그림자 파일로 옮김')
    # 12/22 다4 재검증: 그림자 중복 기록이 배열이어도 공식 실행은 끝까지, 이관 저장이 실패하면 공식 seen에서 지우지 않음
    try:
        arr, sh, sn = one(hit, pre2=[1])
    except Exception as e:  # noqa: BLE001
        arr, sh, sn = [type(e).__name__], None, None
    ok(arr == base and sh and list(sn or {}) == ['공격|BBB|2026-01-01'], f'그림자 중복 기록이 배열이어도 공식은 같고 비교는 새로 시작 {arr[-1:] if arr != base else ""}')
    lost, _, sn = one(lambda *a: [], block=True, pre={'v2|공격|BBB|2026-01-01': '2026-01-02'})
    ok('v2|공격|BBB|2026-01-01' in lost[0] and not sn, '이관 저장이 실패하면 섞인 키를 공식 seen에 남김(기록이 사라지지 않음)')
    drop = lambda o: [re.sub(r'\s*"v2\|[^"]+": ?"[^"]+",?', '', o[0])] + o[1:]   # noqa: E731
    ok(drop(lost) == drop(mix), '남긴 키 말고는 공식 상태·요청·안건·출력이 같음')
    os.environ.pop('SEOKS_NO_PUSH') if keep_loop is None else None


def t_nav_start():
    """12/20 점검 2차: 묵은 시세 날 가짜 낙폭 없음 · 체결일 = trade_day(판단 시각 뒤 첫 미국 종가) · 선행 PER 음수는 PEG 점수 0."""
    S = {'AAA': {'2026-12-10': 10, '2026-12-11': 13, '2026-12-14': 13}, 'BBB': {'2026-12-10': 10, '2026-12-11': 13, '2026-12-14': 13, '2026-12-15': 13}}
    keep, PW.series = PW.series, (lambda hub, t: S.get(t, {}))
    try:
        nav = PW.port_nav('x', {'holdings': [{'ticker': 'AAA', 'weight': 50}, {'ticker': 'BBB', 'weight': 50}]}, '2026-12-10')
    finally:
        PW.series = keep
    ok(round(PW.dd_now(nav), 1) == 0.0, '묵은 시세 날 가짜 낙폭 없음(전 -11.5%)')
    # 12/21 아스트라 재검토: 체결일 시세 결측 두 경우 — 감시(port_nav)와 운용 기록(simulate)의 일별 값이 같아야 함
    import ports_track as PT
    d4 = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']
    for name, S4 in (('앞 종가 있음', {'AAA': {'2026-12-09': 100, '2026-12-11': 70, '2026-12-14': 80}, 'BBB': dict(zip(d4, [20] * 4))}),
                     ('앞 종가도 없음', {'AAA': {'2026-12-11': 50, '2026-12-14': 40}, 'BBB': dict(zip(d4, [20] * 4))})):
        keep, PW.series = PW.series, (lambda hub, t, S4=S4: S4.get(t, {}))
        try:
            wn = PW.port_nav('x', {'holdings': [{'ticker': 'AAA', 'weight': 50}, {'ticker': 'BBB', 'weight': 50}]}, '2026-12-10')
        finally:
            PW.series = keep
        tr = PT.simulate([('2026-12-10', {'AAA': .5, 'BBB': .5}, 'x')], S4, d4)
        ok([round(v * 100, 2) for _, v in wn] == [round(v, 2) for _, v in tr], f'체결일 시세 결측({name}) 감시 = 운용 기록 {wn} {tr}')
    ok(round(PW.dd_now(wn), 1) == -10.0, '앞 종가도 없을 때 첫 시세 뒤 낙폭(50→40, 반 몫 -10%)을 감시가 잡음')
    days = ['2026-12-10', '2026-12-11', '2026-12-15', '2026-12-16', '2026-12-18', '2026-12-21']
    ok(PW.start_of('2026-12-11T05:00+09:00', days) == '2026-12-10' and PW.start_of('2026-12-16T10:00+09:00', days) == '2026-12-16'
       and PW.start_of('2026-12-19T19:40+09:00', days) == '2026-12-21', '체결일 = 판단 뒤 첫 미국 종가(전 12/15·12/18)')
    import types
    import ports_council as PC
    P = types.SimpleNamespace(prof={'X1': {'t': 'X1', 'income': 5, 'country': 'USA', 'mcap': 10, 'eps_next_y': 16.56, 'sales_yoy': 10}},
                              val=lambda t: (-20, 10), px=lambda t: {'d': 1}, est=lambda t, w: 0.0, ma_pos=lambda t: (False, False), beta=lambda t: 1.0)
    keep_sp, PC.sp500_now = PC.sp500_now, lambda: {'X1'}
    c = PC.cands_of(P, {'port': '올라운드', 'holdings': []})
    P.val = lambda t: (17.6, 16.0)
    c2 = PC.cands_of(P, {'port': '올라운드', 'holdings': []})
    ok(c2 and c2[0]['peg'] == 1.1, 'PEG = 선행 PER ÷ 내년 이익 증가율(%), 달러 칸(16.56)을 쓰지 않음')
    PC.sp500_now = lambda: {'X2'}
    ok(PC.cands_of(P, {'port': '올라운드', 'holdings': []}) == [], 'S&P 500 밖의 회사는 대체 후보에 없음')
    PC.sp500_now = keep_sp
    ok(c and c[0]['parts']['peg'] == 0 and c[0]['peg'] is None, '선행 PER 음수 PEG 0점(전 25점)')


if __name__ == '__main__':
    for f in (t_fill, t_p9_two, t_p4_v2, t_p4_shadow_isolated, t_p9_one, t_p9_none, t_guide, t_rebal, t_council, t_nav_start):
        f()
    print('실패', len(FAIL)) if FAIL else print('시험 모두 통과')
    sys.exit(1 if FAIL else 0)
