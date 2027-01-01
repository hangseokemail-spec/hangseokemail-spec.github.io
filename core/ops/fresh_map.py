#!/usr/bin/env python3
"""노선도 자리마다 '화면이 쓰는 자료의 마지막 기준일이 있어야 할 날과 맞는가'를 한 번에 훑는다(12/25 석스님 "데이터 신선도 생명이야").

계기: 하이일드 가산금리가 12/9부터 '자료 없음', 원유 재고가 11번 실패하면서도 만든 시각만 새로 찍혀 아무도 몰랐다.
그래서 작업이 '성공'했는지가 아니라 결과 파일 안의 기준일·건수·멈춤 칸을 본다.

  python3 core/ops/fresh_map.py run --hub . [--ledger <seoks-ledger>] [--root $RUNNER_ROOT] [--health <health.json>] [--now ISO]
  python3 core/ops/fresh_map.py check --hub .     # 쓰지 않고 표만 찍음

나오는 것
- core/ops/fresh_map.json (공개): 자리마다 state(정상·늦음·고장·모름)·what(한 줄)·checks(무엇을 봤나·받은 날짜·있어야 할 날). 값·보유·계좌 없음.
- --health: 노선도 화면이 읽는 {at, every_min, items:[{id, state, what}]}(서버 /srv/seoks/state/radar-data/finance-map/health.json).

판정: 기준일이 한 거래일 늦으면 늦음, 두 거래일 넘게면 고장 · 나이 한도를 넘으면 늦음, 두 배면 고장 · 파일·칸이 없거나 깨지면 고장 ·
작업이 3번 잇달아 실패하면 고장 · 볼 것이 하나도 없으면 모름. 자리 상태는 그 자리 검사 가운데 가장 나쁜 것.
쉼: 만드는 작업이 석스님 말씀으로 멈춰 있으면(작업표의 fin_stop, 12/28) 낡아도 고장이 아니라 쉼이고 문제 목록에 넣지 않는다. 다시 켜면 저절로 원래 판정으로 돌아온다.
표준 라이브러리만, 토큰 0, 늘 끝 코드 0(감시는 멈추지 않는다).
"""
import datetime as dt
import glob
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
EVERY_MIN = 10
RANK = {'쉼': -1, '정상': 0, '모름': 1, '늦음': 2, '고장': 3}

# 자리 id → 검사들. f=파일(h 허브·l 장부), k=날짜 칸(점으로), want: us(직전 미국 거래일, due 시각 전엔 그 전날 몫)·age_h·until(오늘 이후여야)
# j=작업(실행기 상태의 last_ok 나이·잇단 실패), pool=서버 지표 풀 계열의 마지막 날 나이(일), stop=그 칸이 true면 고장
# 쉼을 가릴 때 보는 만드는 작업: mk → j → jb → RAN 차례(maker)
SPEC = {
    'brief':    [dict(n='석스 브리프 최신 판', glob='h:core/brief/editions/20??-*.json', want='brief')],
    'seoko':    [dict(n='석스코노미 최신 호', f='h:core/seokonomy/issues/index.json', k='updated', age_h=8 * 24)],
    'research': [dict(n='글로벌 리서치 모으기', j='research-hub', age_h=30)],
    'future':   [dict(n='이미 와 있는 미래 지도', f='h:core/future/map.json', k='locked', age_h=9 * 24),
                 dict(n='먼저 본 변화 일감', j='future-first', age_h=30),          # 12/25 매크로 뷰 스레드
                 dict(n='먼저 본 변화 답', mk='future-first', kind='first'), dict(n='매크로 뷰 점검', mk='future-look', kind='view_health')],
    'radar':    [dict(n='실적 레이더 화면', f='h:radar/latest.json', k='built', age_h=26), dict(n='레이더 다시 만들기', j='radar-rebuild', age_h=26)],
    'fund':     [dict(n='펀더멘털 저울 가격 기준일', f='h:fund/index.json', k='price_d', want='us', due='09:30')],
    'ta':       [dict(n='타점 기준일', f='h:ta/data/index.json', k='asof', want='us', due='08:15')],
    'chart':    [dict(n='차트 시그널 기준일', f='h:chart/data/top10.json', k='asof', want='us', due='08:00')],
    'top100':   [dict(n='기업 TOP100 첫 화면 자료', j='firm-front', age_h=30), dict(n='최근 어닝콜 읽기', j='top100-call-key', age_h=30)],
    'tech':     [dict(n='주가 흐름 기준일', f='h:tech/data/index.json', k='asof', want='us', due='07:10', mk='tech-build')],
    'wealth':   [dict(n='자산 장부', j='wealth-book', age_h=2), dict(n='계좌 성적', j='wealth-perf', age_h=30), dict(n='추천 포트와 견주기', j='wealth-duel', age_h=30)],
    'etf':      [dict(n='액티브 ETF 판', jb='etf-board', f='h:core/etf/board.json', k='updated', age_h=30)],
    'guru':     [dict(n='구루 13F 빈칸 채우기', j='gaps-fill-13f', age_h=8 * 24)],
    'regime':   [dict(n='시장국면 기준일', f='h:regime/verdict.json', k='asof', want='us', due='08:00')],
    'stance':   [dict(n='대세 판정 유효 기한', f='h:core/stance/current.json', k='valid_until', want='until')],
    'criteria': [dict(n='판단 기준 판정', f='h:core/criteria/current.json', k='made', age_h=8 * 24)],
    'wind':     [dict(n='매크로판(풍향계 재료)', jb='macro-us', f='h:core/series/us_macro_board.json', k='updated', age_h=30),
                 dict(n='풍향계 전파', j='fresh-propagate-wind', age_h=30)],
    'pb':       [dict(n='석스 콜 기준일', f='h:pb/board.json', k='asof', want='us', due='09:55'),
                 dict(n='석스 콜 더 보기 기준일', f='h:pb/extra.json', k='asof', want='us', due='09:55'),
                 dict(n='석스 콜 미래 그림 기준일', f='h:pb/future.json', k='asof', want='us', due='09:55')],
    'ports':    [dict(n='추천 포트 매일 판단', j='wealth-ports-daily', age_h=30), dict(n='추천 포트 지켜보기', j='wealth-ports-watch', age_h=30)],
    'acct':     [dict(n='계좌별 추천 화면 자료', mk='wealth-acct', f='l:wealth/acct/view.json', k='made', age_h=5), dict(n='계좌별 추천 계산', j='wealth-acct', age_h=3)],
    'alert':    [dict(n='매수·매도 알림 감시', j='wealth-trigger-watch', age_h=2), dict(n='산 이유 약정 상태', mk='wealth-triggers', f='l:wealth/turn/pledge_state.json', k='at', age_h=3)],
    's_text':   [dict(n='텔레그램 글 받기', j='nd-telegram', age_h=30), dict(n='블로그 글 받기', j='feed-blogs', age_h=16), dict(n='회사별 큰 소식', mk='share-news', f='l:share/news.json', k='made', age_h=26), dict(n='소식 AI 판단', jb='share-news', f='l:share/news.json', stop='feeds.judge.stop')],
    's_rep':    [dict(n='오늘의 리포트 고르기', j='report-pick', age_h=30), dict(n='세계 리포트 받기', j='report-global', age_h=30), dict(n='리포트 소화 묶음', j='digest-build', age_h=30), dict(n='리포트 받아 오기', j='report-sync', age_h=30)],
    's_earn':   [dict(n='실적 녹취 모으기', j='earnings-collect', age_h=30), dict(n='실적 일정·숫자(핀허브)', j='fh-earnings', age_h=30)],
    's_px':     [dict(n='미국 종가', f='h:core/data/prices/status.json', k='daily.us.asof', want='us', due='07:05')],
    's_mac':    [dict(n='매크로판', jb='macro-us', f='h:core/series/us_macro_board.json', k='updated', age_h=30),
                 dict(n='시장 폭', jb='macro-more-daily', f='h:core/series/us_breadth.json', k='data.@max', want='us', due='08:00'),
                 dict(n='원유 재고', jb='macro-eia', f='h:core/series/us_eia.json', k='last_week', age_h=13 * 24),
                 dict(n='하이일드 가산금리', jb='feed-macro', pool='fred:BAMLH0A0HYM2', lag=3),
                 dict(n='연결 고리 판정', jb='lines-daily', f='h:core/thesis/lines_status.json', k='updated', age_h=4 * 24)],
    's_big':    [dict(n='임원과 큰손 공시', j='sec-boards', age_h=100), dict(n='ETF가 사고판 것', j='etf-us-changes', age_h=80)],
    'score':    [dict(n='날마다 채점', f='h:core/evo/status.json', k='made', age_h=26)],
    'evo':      [dict(n='자연선택 후보 찾기', j='evo-find', age_h=8 * 24)],
    'mem':      [dict(n='장기기억 밤 재생', f='h:core/thesis/memory/long.json', k='updated', age_h=26)],
}


# 마지막으로 돈 시각을 볼 작업(노선도 map.json nodes.jobs와 같은 이름) — 검사에 j가 있으면 그것도 씀
RAN = {'brief': 'brief-lock', 'seoko': 'seokonomy-lock', 'fund': 'fund-daily', 'ta': 'ta-build', 'chart': 'chart-daily', 'regime': 'regime-daily',
       'stance': 'stance-watch', 'criteria': 'criteria-judge', 'pb': 'pb-board', 'etf': 'etf-board', 'future': 'future-week', 'wind': 'fresh-propagate-wind',
       'mem': 'memory-replay', 'score': 'evo-daily', 's_px': 'prices-daily', 's_mac': 'macro-us', 's_text': 'nd-telegram', 's_rep': 'report-pick', 'radar': 'radar-rebuild', 'top100': 'firm-front', 'tech': 'tech-build', 'wealth': 'wealth-book'}
URGENT = {'acct', 'alert', 'ports', 'pb', 'brief', 's_px', 'stance', 'regime', 'ta', 'chart', 'fund'}   # 석스님이 보는 답·알림이 바로 기대는 곳
WATCH = {'evo', 'mem', 'guru', 'seoko', 'future', 'criteria', 'score'}                                  # 늦어도 오늘 답이 바뀌지 않는 곳


def josa(w, a, b):
    """받침 있으면 a(이·은·을), 없으면 b(가·는·를)."""
    c = (w or ' ').rstrip(')')[-1]
    return a if '가' <= c <= '힣' and (ord(c) - 0xAC00) % 28 else b


def _field(spec, lo, hi):
    out = set()
    for part in spec.split(','):
        step = 1
        if '/' in part:
            part, st = part.split('/')
            step = int(st)
        a, b = (lo, hi) if part == '*' else (map(int, part.split('-')) if '-' in part else (int(part), int(part)))
        out.update(range(a, b + 1, step))
    return out


def cron_sets(job):
    cs = []
    for e in (job or {}).get('cron') or []:
        try:
            m, h, dom, mon, dow = e.split()
            dw = _field(dow, 0, 7)
            cs.append((_field(m, 0, 59), _field(h, 0, 23), _field(dom, 1, 31), _field(mon, 1, 12), dw | ({0} if 7 in dw else set()), dom != '*', dow != '*'))
        except ValueError:
            pass
    return cs


def on_slot(cs, t):
    for mi, ho, dm, mo, dw, rd, rw in cs:
        if t.minute in mi and t.hour in ho and t.month in mo:
            d_ok, w_ok = t.day in dm, ((t.weekday() + 1) % 7) in dw
            if (d_ok or w_ok) if (rd and rw) else (d_ok and w_ok):
                return True
    return False


def next_run(job, now):
    """작업표 cron으로 다음 정시(2일 안). 없으면 None."""
    cs = cron_sets(job)
    t = now.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    for _ in range(2 * 24 * 60):
        if on_slot(cs, t):
            return t
        t += dt.timedelta(minutes=1)
    return None


def resting(job, last, now):
    """마지막 성공 뒤로 지금까지 돌 차례(줍는 시간까지 지난 정시)가 한 번도 없었나 — 주말에 칸이 없는 작업을 늦었다고 하지 않게.
    12/26: 추천 포트 감시는 화~금 아침과 월~금 밤에만 돌고 토요일은 wealth-ports-weekly가 대신하는데, 빈 토·일을 고장으로 읽어 헛수리를 맡길 뻔했다."""
    cs = cron_sets(job)
    if not cs or len(cs) != len((job or {}).get('cron') or []) or now - last > dt.timedelta(days=8):
        return False
    t, end = last.replace(second=0, microsecond=0) + dt.timedelta(minutes=1), now - dt.timedelta(minutes=(job or {}).get('late_ok_min') or 90)
    while t <= end:
        if on_slot(cs, t):
            return False
        t += dt.timedelta(minutes=1)
    return True


_JOBS = {}


def jobs_of(hub):
    if hub not in _JOBS:
        _JOBS[hub] = {j['name']: j for j in (jload(os.path.join(hub, 'core', 'runner', 'jobs.json'), {}) or {}).get('jobs') or []}
    return _JOBS[hub]


def rest_since(hub, name):
    """일부러 멈춘 작업이면 멈춘 시각(글자), 아니면 None. fin_stop 없이 꺼진 작업은 멈춤으로 보지 않는다(실수로 꺼진 것일 수 있음)."""
    j = jobs_of(hub).get(name) or {}
    return str(j['fin_stop']) if j.get('fin_stop') and not j.get('enabled', True) else None


def maker(nid, c):
    return c.get('mk') or c.get('j') or c.get('jb') or RAN.get(nid)


def md(v):
    t = ts(v)
    return f'{t.month}/{t.day}' if t else ''


FIN = re.compile(r'^(wealth|prices|macro|feed-|fund|ta-|chart|pb|regime|stance|criteria|radar|earnings|report|digest|brief|etf|top100|share|evo|memory|alpaca|kiwoom|kr-|fh-|sec|stock|seokonomy|lines|thesis|future|research|grok|toss|kis|cycle|app-fresh|fresh)')
URGENT_JOB = re.compile(r'^(wealth|prices|pb|brief|stance|regime|ta-|chart-daily|fund|stock-data|alpaca|kiwoom|toss|kis)')


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def ts(v):
    """'2026-12-25T10:25+09:00'·'2026-12-25 07:28 KST'·'2026-12-24'·20261224 → aware datetime(KST)."""
    if v is None:
        return None
    s = str(v).strip()
    if re.fullmatch(r'\d{8}', s):
        s = f'{s[:4]}-{s[4:6]}-{s[6:]}'
    s = s.replace(' KST', '').replace('Z', '+00:00')
    m = re.match(r'(\d{4}-\d\d-\d\d)(?:[T ](\d\d:\d\d(?::\d\d)?))?([+-]\d\d(?::?\d\d)?)?', s)
    if not m:
        return None
    tz = m[3] or '+09:00'
    if re.fullmatch(r'[+-]\d\d', tz):
        tz += ':00'
    try:
        d = dt.datetime.fromisoformat(f"{m[1]}T{m[2] or '00:00'}{tz}")
    except ValueError:
        return None
    return d.astimezone(KST)


def dig(d, key):
    for k in key.split('.'):
        if k == '@max':   # 날짜를 열쇠로 쌓는 표 — 가장 늦은 열쇠
            d = max(d) if isinstance(d, dict) and d else None
            continue
        d = d.get(k) if isinstance(d, dict) else None
    return d


def us_expected(hub, now, due):
    """그 자리가 지금 갖고 있어야 할 미국 거래일. 마감(due) 전이면 하루 앞 시각의 몫."""
    hh, mm = (int(x) for x in (due or '10:00').split(':'))
    base = now if now.time() >= dt.time(hh, mm) else now - dt.timedelta(days=1)
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as P  # noqa
        return P.last_us_session(base.replace(hour=23, minute=59) if base is not now else base)
    except Exception:  # noqa: BLE001 — 달력을 못 읽으면 평일 셈
        d = (base - dt.timedelta(hours=7)).date()
        while d.weekday() >= 5:
            d -= dt.timedelta(days=1)
        return d


def us_lag(hub, got, exp):
    """got(날짜)가 exp보다 몇 거래일 늦은가."""
    if got >= exp:
        return 0
    n, d = 0, exp
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as P  # noqa
        while d > got and n < 30:
            d = P.last_us_session(dt.datetime.combine(d, dt.time(12, 0), KST))  # 그날 낮 = 전 거래일. 새벽 5시는 겨울에 미국장이 아직 열려 있어 하루를 건너뛰었다(12/29)
            n += 1
        return n
    except Exception:  # noqa: BLE001
        return sum(1 for i in range((exp - got).days) if (got + dt.timedelta(days=i + 1)).weekday() < 5)


def brief_day(d):
    """그날 브리프가 나오는가. 화~토이고 전날 미국장이 열린 날(발행 달력과 같은 셈, core/brief/tools/today.py)."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'brief', 'tools'))
        import today as T  # noqa
        return T.is_publish(d)
    except Exception:  # noqa: BLE001 — 달력을 못 읽으면 요일만
        return d.weekday() in (1, 2, 3, 4, 5)


def brief_expected(now):
    """브리프는 화~토 08:30 발행(미국장이 쉰 다음 날은 없음). 그 시각 전이면 앞 발행일."""
    d = now.date() if now.time() >= dt.time(8, 45) else now.date() - dt.timedelta(days=1)
    while not brief_day(d):
        d -= dt.timedelta(days=1)
    return d


def job_state(root, hub, name):
    """(last_ok datetime|None, fail_streak) — 서버 실행기 상태, 없으면 허브 runner_log."""
    best, streak = None, 0
    for p in glob.glob(os.path.join(root, 'state', 'state-*.json')) if root else []:
        js = ((jload(p, {}) or {}).get('jobs') or {}).get(name) or {}
        t = ts(js.get('last_ok'))
        if t and (not best or t > best):
            best = t
        streak = max(streak, int(js.get('fail_streak') or 0))
    if best or streak:
        return best, streak
    try:
        with open(os.path.join(hub, 'core', 'ops', 'runner_log.jsonl'), encoding='utf-8') as f:
            rows = [r for r in (json.loads(x) for x in f if f'"{name}"' in x) if r.get('job') == name]
    except (OSError, ValueError):
        return None, 0
    for r in rows:
        if r.get('status') in ('ok', 'skip'):
            best, streak = ts(r.get('end')), 0
        elif r.get('status') == 'fail':
            streak += 1
    return best, streak


def job_failed(root, hub, name):
    """마지막 회차가 실패였나. 앞 회차가 빈손으로 성공해 둔 시각이 있어도 가려지지 않게(작업표 fail_is_late)."""
    got = []
    for p in glob.glob(os.path.join(root, 'state', 'state-*.json')) if root else []:
        js = (((jload(p, {}) or {}).get('jobs') or {}).get(name)) or {}
        if js.get('last_end'):
            got.append((ts(js['last_end']), js.get('last_status')))
    if not got:
        js = (((jload(os.path.join(hub, 'core', 'ops', 'runner_status.json'), {}) or {}).get('jobs') or {}).get(name)) or {}
        got = [(None, js.get('last_status'))]
    return max(got, key=lambda g: g[0])[1] in ('fail', 'oom')


def pool_last(name):
    try:
        import ledger  # noqa — core/data
        if not os.path.isdir(os.path.join(ledger.root(), 'series')):
            return 'no_pool'
        rows = ledger.get_series([name]).get(name) or []
        return rows[-1]['date'] if rows else None
    except Exception:  # noqa: BLE001
        return 'no_pool'


def age_state(age_h, lim):
    return '정상' if age_h <= lim else ('늦음' if age_h <= 2 * lim else '고장')


def fmt_age(h):
    return f'{h:.0f}시간' if h < 48 else f'{h / 24:.1f}일'


def check_one(c, hub, ledger, root, now):
    """→ dict(n, state, got, want, why)"""
    r = dict(n=c['n'], jb=c.get('jb'))
    if c.get('kind') == 'first':      # 장부 wealth/bigview/first/in/<날짜>.json — 어제 몫이 오늘 09:00까지(첫 회차 12/26 18:40)
        if not ledger:
            return dict(r, state='모름', why=f"{c['n']}: 장부를 붙이지 않은 자리")
        day = (now - dt.timedelta(hours=33)).date()     # 09:00 전엔 그저께 몫, 뒤엔 어제 몫
        if day < dt.date(2026, 12, 25):
            return dict(r, state='정상', why=f"{c['n']}: 첫 회차 전")
        p = os.path.join(ledger, 'wealth', 'bigview', 'first', 'in', f'{day.isoformat()}.json')
        r.update(got=None, want=f'{day.isoformat()} 답', since=f'{(day + dt.timedelta(days=1)).isoformat()}T09:00+09:00')
        if not os.path.exists(p):
            return dict(r, state='늦음', why=f"{c['n']}: {day.isoformat()} 답 파일이 없음", plain=f"{c['n']}{josa(c['n'], '이', '가')} {day.isoformat()[5:].replace('-', '/')} 몫이 아직 없습니다.")
        d = jload(p)
        if not isinstance(d, dict):
            return dict(r, state='늦음', why=f"{c['n']}: {day.isoformat()} 답이 JSON이 아님", plain=f"{c['n']}{josa(c['n'], '이', '가')} 깨져 있습니다.")
        if not d.get('items') and not d.get('none'):
            return dict(r, state='고장', why=f"{c['n']}: {day.isoformat()} 답의 items·none이 둘 다 빔", plain=f"{c['n']}{josa(c['n'], '이', '가')} 비어 있습니다.")
        return dict(r, got=day.isoformat(), state='정상', why=f"{c['n']}: {day.isoformat()} 답 있음")
    if c.get('kind') == 'view_health':   # 12/25 매크로 뷰 스레드: core/future/view.py health(아침 12:30·저녁 21:30·전날 맺음 09:00·매주 8일)
        if not ledger:
            return dict(r, state='모름', why=f"{c['n']}: 장부를 붙이지 않은 자리")
        try:
            import importlib.util
            sp = importlib.util.spec_from_file_location('future_view', os.path.join(hub, 'core', 'future', 'view.py'))
            V = importlib.util.module_from_spec(sp)
            sp.loader.exec_module(V)
            bad = V.health(ledger, now)
        except Exception as e:  # noqa: BLE001
            return dict(r, state='모름', why=f"{c['n']}: 점검을 못 돌림({type(e).__name__}: {str(e)[:80]})")
        return dict(r, state='늦음' if bad else '정상', why=f"{c['n']}: " + (' · '.join(bad) if bad else '멈춘 곳 없음'),
                    **({'plain': f"매크로 뷰 점검이 멈췄습니다: {bad[0]}" + (f" 외 {len(bad) - 1}건" if len(bad) > 1 else '')} if bad else {}))
    if 'j' in c:
        last, streak = job_state(root, hub, c['j'])
        r['got'] = last.isoformat(timespec='minutes') if last else None
        r['want'] = f"{c['age_h']}시간 안 성공"
        r['job'] = c['j']
        if last:
            r['since'] = (last + dt.timedelta(hours=c['age_h'])).isoformat(timespec='minutes')
        r['plain'] = f"{c['n']}{josa(c['n'], '이', '가')} " + (f'{streak}번 잇달아 실패했습니다.' if streak >= 3 else
                                                          f"{fmt_age((now - last).total_seconds() / 3600)} 동안 성공하지 못했습니다." if last else '성공 기록이 없습니다.')
        if streak >= 3:
            r.update(state='고장', why=f"{c['n']}: 작업 {c['j']}가 {streak}번 잇달아 실패")
        elif not last:
            r.update(state='모름', why=f"{c['n']}: 작업 {c['j']} 성공 기록을 못 찾음")
        elif (jobs_of(hub).get(c['j']) or {}).get('fail_is_late') and job_failed(root, hub, c['j']):
            r.update(state='늦음', why=f"{c['n']}: 작업 {c['j']}의 마지막 회차가 실패(빈손)", plain=f"{c['n']}{josa(c['n'], '이', '가')} 마지막 회차에서 실패했습니다.")
        else:
            a = (now - last).total_seconds() / 3600
            r.update(state=age_state(a, c['age_h']), why=f"{c['n']}: 마지막 성공 {fmt_age(a)} 전(한도 {fmt_age(c['age_h'])})")
            if r['state'] != '정상' and resting(jobs_of(hub).get(c['j']), last, now):
                r.update(state='정상', why=f"{c['n']}: 마지막 성공 {fmt_age(a)} 전, 그 뒤로 도는 날이 없었음(작업표 요일)")
        return r
    if 'pool' in c:
        last = pool_last(c['pool'])
        if last == 'no_pool':
            return dict(r, state='모름', why=f"{c['n']}: 지표 풀이 없는 자리(서버에서만 봄)")
        if not last:
            return dict(r, state='고장', why=f"{c['n']}: 풀에 값이 없음")
        if 'lag' in c:   # 미국 휴장일과 주말은 빼고 거래일로 센다. 12/29: 성탄절과 주말이 낀 나흘을 늦었다고 하던 것
            exp = us_expected(hub, now, '07:00')
            n = us_lag(hub, dt.date.fromisoformat(last[:10]), exp)
            return dict(r, got=last, want=f"{c['lag']}거래일 안", state=age_state(n, c['lag']), why=f"{c['n']}: 마지막 값 {last}, {n}거래일 전" if n else f"{c['n']}: 마지막 값 {last}",
                        since=(ts(last) + dt.timedelta(days=c['lag'])).isoformat(timespec='minutes'), plain=f"{c['n']}{josa(c['n'], '이', '가')} {last[5:].replace('-', '/')} 값에 멈춰 있습니다.")
        a = (now - ts(last)).total_seconds() / 3600
        return dict(r, got=last, want=f"{c['age_h'] // 24}일 안", state=age_state(a, c['age_h']), why=f"{c['n']}: 마지막 값 {last}",
                    since=(ts(last) + dt.timedelta(hours=c['age_h'])).isoformat(timespec='minutes'), plain=f"{c['n']}{josa(c['n'], '이', '가')} {last[5:].replace('-', '/')} 값에 멈춰 있습니다.")
    if 'glob' in c:
        side, pat = c['glob'].split(':', 1)
        base = hub if side == 'h' else ledger
        fs = sorted(glob.glob(os.path.join(base or '', pat)))
        got = ts(os.path.basename(fs[-1])[:10]) if fs else None
        exp = brief_expected(now)
        r.update(got=got.date().isoformat() if got else None, want=exp.isoformat())
        if not got:
            return dict(r, state='고장', why=f"{c['n']}: 판이 하나도 없음")
        lag = sum(1 for i in range((exp - got.date()).days) if brief_day(got.date() + dt.timedelta(days=i + 1)))
        st = '정상' if lag <= 0 else ('늦음' if lag == 1 else '고장')
        return dict(r, state=st, why=f"{c['n']}: {r['got']}(있어야 할 판 {r['want']})", since=f"{r['want']}T08:30+09:00",
                    plain=f"{c['n']}{josa(c['n'], '이', '가')} {r['got'][5:].replace('-', '/')} 판에 멈춰 있습니다.")
    side, path = c['f'].split(':', 1)
    base = hub if side == 'h' else ledger
    if not base:
        return dict(r, state='모름', why=f"{c['n']}: 장부를 붙이지 않은 자리")
    d = jload(os.path.join(base, path))
    if d is None:
        return dict(r, state='고장', why=f"{c['n']}: {path} 없음·깨짐")
    if 'stop' in c:
        v = dig(d, c['stop'])
        r['since'] = str(dig(d, c['stop'].rsplit('.', 1)[0] + '.asof') or '')[:16] or None
        r['plain'] = f"{c['n']}{josa(c['n'], '이', '가')} 멈춰 있습니다."
        return dict(r, got=v, want='false', state='늦음' if v is True else '정상',   # 밀린 글을 읽는 동안에도 true — 늦음으로만(게시판 스레드 12/25)
                    why=f"{c['n']}: 멈춤" + (f"({dig(d, c['stop'].rsplit('.', 1)[0] + '.bad')})" if v is True else ' 없음'))
    raw = dig(d, c['k'])
    t = ts(raw)
    if not t:
        return dict(r, state='고장', why=f"{c['n']}: {path}에 {c['k']} 칸이 없음")
    w = c.get('want')
    if w == 'us':
        exp = us_expected(hub, now, c.get('due'))
        lag = us_lag(hub, t.date(), exp)
        r.update(got=t.date().isoformat(), want=exp.isoformat(), since=f"{(t.date() + dt.timedelta(days=1)).isoformat()}T{c.get('due') or '10:00'}+09:00",
                 plain=f"{c['n']}{josa(c['n'], '이', '가')} {t.date().isoformat()[5:].replace('-', '/')}에서 멈췄습니다. {lag}거래일 밀렸습니다.")
        return dict(r, state='정상' if lag == 0 else ('늦음' if lag == 1 else '고장'),
                    why=f"{c['n']}: {r['got']}" + (f"(있어야 할 날 {r['want']}, {lag}거래일 늦음)" if lag else ''))
    if w == 'until':
        r.update(got=t.date().isoformat(), want=f'{now.date()} 이후', until=True, since=f'{t.date().isoformat()}T23:59+09:00',
                 plain=f"{c['n']}{josa(c['n'], '이', '가')} {t.date().isoformat()[5:].replace('-', '/')}에 끝났습니다.")
        late = (now.date() - t.date()).days
        return dict(r, state='정상' if late <= 0 else ('늦음' if late <= 2 else '고장'),
                    why=f"{c['n']}: {r['got']}까지" + (f'(기한 {late}일 지남)' if late > 0 else ''))
    a = (now - t).total_seconds() / 3600
    r.update(got=t.isoformat(timespec='minutes'), want=f"{fmt_age(c['age_h'])} 안", since=(t + dt.timedelta(hours=c['age_h'])).isoformat(timespec='minutes'),
             plain=f"{c['n']}{josa(c['n'], '이', '가')} " + (f"{str(raw)[5:10].replace('-', '/')} 값에 멈춰 있습니다." if re.fullmatch(r'\d{4}-\d\d-\d\d', str(raw))
                                                       else f"{fmt_age(max(a, 0))} 동안 새로 되지 않았습니다."))
    if a > c['age_h'] and c.get('jb') and resting(jobs_of(hub).get(c['jb']), t, now):   # 12/27: 주말에 돌 차례가 없는 판을 늦었다고 하던 것
        return dict(r, state='정상', why=f"{c['n']}: {fmt_age(a)} 전, 그 뒤로 돌 차례가 없었음(작업표 요일)")
    return dict(r, state=age_state(a, c['age_h']), why=f"{c['n']}: {fmt_age(max(a, 0))} 전(한도 {fmt_age(c['age_h'])})")


def grown(ledger, hub):
    """저절로 생긴 노선도 칸(core/map/auto.py가 만든 새 앱)의 점검. 손으로 적은 SPEC에 없으면 그 칸을 만드는 작업이 제때 성공했는지를 본다."""
    out = {}
    for n in (jload(os.path.join(ledger, 'finance-map', 'map.json'), {}) or {}).get('nodes') or [] if ledger else []:
        if n.get('by') != 'auto' or n['id'] in SPEC:
            continue
        J = [r[0] for r in n.get('run') or [] if jobs_of(hub).get(r[0], {}).get('enabled', True) and r[0] in jobs_of(hub)]
        J = [j for j in J if jobs_of(hub)[j].get('cron')] or J     # 정해진 때가 없는 작업은 잇단 실패만 잡힌다
        out[n['id']] = [dict(n=f"{n['name']} 만들기", j=j, age_h=30 if jobs_of(hub)[j].get('cron') else 366 * 24) for j in J[:3]]
    return out


def sweep(hub, ledger, root, now, spec=SPEC):
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    out = []
    for nid, cs in spec.items():
        rs = []
        for c in cs:
            try:
                x = check_one(c, hub, ledger, root, now)
                off = rest_since(hub, maker(nid, c))
                if off:
                    x = dict({k: v for k, v in x.items() if k != 'plain'}, state='쉼', since=off, why=f"{c['n']}: {md(off)}부터 쉬는 중")
                rs.append(x)
            except Exception as e:  # noqa: BLE001 — 검사 코드가 틀려도 다른 자리는 계속
                rs.append(dict(n=c['n'], state='모름', why=f"{c['n']}: 검사 오류 {type(e).__name__}"))
        worst = max(rs, key=lambda x: RANK[x['state']]) if rs else dict(state='모름', why='볼 것이 없음')
        bad = [x['why'] for x in rs if x['state'] in ('고장', '늦음')]
        jn = RAN.get(nid) or next((c['j'] for c in cs if 'j' in c), None)
        off = rest_since(hub, jn)
        if off and not bad:    # 앱을 만드는 작업이 멈췄으면 곁의 재료가 멀쩡해도 앱은 쉼. 도는 재료의 고장은 그대로 드러낸다
            worst = next((x for x in rs if x['state'] == '쉼'), dict(state='쉼', want=None, why=f'{md(off)}부터 쉬는 중'))
        days = [x['got'][:10] for x in rs if x.get('got') and re.match(r'\d{4}-\d\d-\d\d', str(x['got'])) and 'want' in x and '시간 안 성공' not in str(x['want']) and not x.get('until')]
        if bad and worst.get('job'):    # 고장이나 늦음이면 그렇게 된 작업의 마지막 성공을 적는다. 곁의 다른 작업이 성공한 때를 적으면 '40시간 실패'와 어긋난다
            jn = worst['job']
        ran = job_state(root, hub, jn)[0] if jn else None
        out.append(dict(id=nid, state=worst['state'], day=min(days) if days else None, want=worst.get('want'), ran=ran.isoformat(timespec='minutes') if ran else None,
                        next=(lambda t: t.isoformat(timespec='minutes') if t else None)(next_run(jobs_of(hub).get(jn), now)) if jn and not off else None, what=' · '.join(bad) if bad else worst['why'], checks=rs))
    return out


def lv_of(nid, state):
    if nid in URGENT and state == '고장':
        return '급함'
    if nid in WATCH:
        return '지켜봄'
    return '오늘' if state in ('고장', '늦음') else '지켜봄'


def by_of(hub, job, state, now):
    """누가·언제 고치나 — 늦음이고 작업이 있으면 다음 정시, 아니면 전략팀."""
    t = next_run(jobs_of(hub).get(job), now) if job else None
    if state == '늦음' and t:
        return f"서버가 {t:%H:%M}에 다시 합니다" if t.date() == now.date() else f"서버가 {t:%m/%d %H:%M}에 다시 합니다"
    return '전략팀'


def key_down(hub, now):
    """서버 Claude 키가 모두 막혔나(api_budget.json의 api_down 칸이 살아 있거나, keyhealth.json에서 두 키가 다 blocked·bad). 그동안 판독·리포트 읽기 서버 작업이 멈춘다(12/25 계정 A 편지 1925)"""
    kh = (jload(os.path.join(hub, 'core', 'ops', 'keyhealth.json'), {}) or {}).get('keys') or {}
    ks = {k: (kh.get(k) or {}) for k in ('ANTHROPIC_API_KEY', 'ANTHROPIC_API_KEY_B')}
    dead = [k for k, v in ks.items() if v.get('status') in ('blocked', 'bad')]
    d = (jload(os.path.join(hub, 'core', 'agents', 'api_budget.json'), {}) or {}).get('api_down') or {}
    try:
        live = bool(d) and now < dt.datetime.fromisoformat(d['until'])
    except (KeyError, ValueError, TypeError):
        live = False
    if not live and len(dead) < len(ks):
        return []
    until = d.get('until') if live else max((ks[k].get('until') or '') for k in dead) or None
    why = (d.get('why') or '') if live else ', '.join(f"{k} {ks[k].get('why') or ks[k].get('status')}" for k in dead)
    return [dict(key='server-ai-key-down', id='server', lv='오늘', by='금융 연계 스레드',
                 what='서버 AI 키 막힘 — 리포트 읽기·소식 판독 같은 서버 AI 작업이 멈춰 있고, API 일감은 계정 B가 대신 잡습니다.',
                 why=f"{why}. 풀리는 때 {str(until or '모름')[:16]}.", since=now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat(timespec='seconds'))]


def other_watchers(hub, now):
    """이미 있는 감시가 찾은 문제 → issues 줄. 서버 밀림은 금융 작업만 세고, 답·알림에 닿는 작업이 45분 넘게 밀릴 때만 급함."""
    out = []
    sl = jload(os.path.join(hub, 'core', 'ops', 'seat_lag.json'), {}) or {}
    J = jobs_of(hub)
    lt = [x for x in sl.get('late') or [] if x.get('min', 0) < 24 * 60]   # 하루 넘은 기다림은 실행기가 잊은 옛 표시(따로 정리)
    fin = [x for x in lt if FIN.match(x['job']) and J.get(x['job'], {}).get('enabled', True)]
    if sl.get('state') in ('늦음', '고장') and lt:
        urg = [x for x in fin if URGENT_JOB.match(x['job']) and x['min'] >= 45]
        top = max(fin or lt, key=lambda x: x['min'])
        if fin:
            out.append(dict(key='server-seat-lag', id='server', lv='급함' if urg else '오늘',
                            what=f"서버에서 금융 작업 {len(fin)}개가 차례를 기다리고 있습니다.",
                            why=f"가장 오래 기다린 것은 {top['job']} {top['min']}분입니다. " + ', '.join(f"{x['job']} {x['min']}분" for x in sorted(fin, key=lambda x: -x['min'])[:6]),
                            since=min(x['since'] for x in fin), by='전략팀'))
        rest = [x for x in lt if x not in fin]
        if rest:
            out.append(dict(key='server-seat-lag-other', id='server', lv='지켜봄', what=f"서버에서 금융이 아닌 작업 {len(rest)}개가 밀려 있습니다.",
                            why=', '.join(f"{x['job']} {x['min']}분" for x in sorted(rest, key=lambda x: -x['min'])[:6]),
                            since=min(x['since'] for x in rest), by='전략팀'))
    af = jload(os.path.join(hub, 'core', 'ops', 'app_fresh.json'), {}) or {}
    amap = {'시세 풀(브리프)': 's_px', '석스 브리프': 'brief', 'Stock 시세': 's_px', '시장국면': 'regime', '차트 시그널': 'chart', '타점': 'ta',
            '펀더멘털 저울': 'fund', '석스 콜': 'pb', '석스 콜 더 보기': 'pb', '석스 콜 미래 그림': 'pb'}
    if af.get('day') == now.date().isoformat():
        for r in af.get('apps') or []:
            if not r.get('ok') and r.get('late') and not rest_since(hub, r.get('job')):
                out.append(dict(key=f"app-fresh-{r.get('job')}", id=amap.get(r.get('app'), 'server'), lv='급함',
                                what=f"{r.get('app')}{josa(r.get('app'), '이', '가')} 마감 {r.get('due')}을 넘겼습니다.",
                                why=f"받은 날 {r.get('got')}, 있어야 할 날 {af.get('expected')}." + (f" {r['why']}" if r.get('why') else ''),
                                since=f"{af['day']}T{r.get('due')}+09:00", by='전략팀'))
    out += key_down(hub, now)
    cc = jload(os.path.join(hub, 'core', 'ops', 'copy_check.json'), {}) or {}
    for r in (cc.get('rows') or cc.get('items') or []):
        if isinstance(r, dict) and r.get('state') == '고장':
            nm = r.get('name') or r.get('job')
            out.append(dict(key=f"copy-{nm}", id='server', lv='지켜봄', what='계정 B로 넘긴 지시문이 원본과 어긋납니다.', why=str(nm), by='전략팀'))
    return out


def merge_issues(items, extra, prev, now, hub='.'):
    """지금 문제(검사 하나하나 + 다른 감시) → issues(열림)·done(오늘 닫힘). since는 실제로 시작한 때, 없으면 앞 회차에서 이어 받음."""
    at = now.isoformat(timespec='minutes')
    cur = {}
    for x in items:
        for i, c in enumerate(x.get('checks') or []):
            if c['state'] in ('고장', '늦음'):
                k = f"fresh-{x['id']}-{i}"
                job = c.get('job') or c.get('jb') or RAN.get(x['id'])
                cur[k] = dict(key=k, id=x['id'], lv=lv_of(x['id'], c['state']), what=c.get('plain') or c['why'], why=c['why'],
                              since=c.get('since'), held=None, by=by_of(hub, job, c['state'], now), you=None)
    for e in extra:
        cur[e['key']] = dict(held=None, you=None, **e)
    # 멈춰서 빠진 문제는 풀린 것이 아니다. '오늘 풀린 문제'와 풀림 기록에 넣지 않는다
    rest = {f"fresh-{x['id']}-{i}" for x in items for i, c in enumerate(x.get('checks') or []) if c['state'] == '쉼'}
    rest |= {f'{h}-{n}' for n in jobs_of(hub) if rest_since(hub, n) for h in ('app-fresh', 'watch')}
    old = {i['key']: i for i in prev.get('issues') or [] if i['key'] not in rest}
    issues = []
    for k, v in cur.items():
        v.setdefault('why', v['what'])
        v['since'] = v.get('since') or (old.get(k) or {}).get('since') or at
        issues.append(v)
    done = [d for d in prev.get('done') or [] if str(d.get('until', ''))[:10] == now.date().isoformat() and d['key'] not in cur]
    for k, v in old.items():
        if k not in cur:
            done.append(dict(v, until=at))
    order = {'급함': 0, '오늘': 1, '지켜봄': 2}
    issues.sort(key=lambda i: (order.get(i['lv'], 9), str(i['since'])))
    LOG.extend([dict(ev='open', key=k, id=v.get('id'), what=v.get('what'), since=v.get('since'), until=None, by=v.get('by')) for k, v in cur.items() if k not in old] +
               [dict(ev='close', key=k, id=v.get('id'), what=v.get('what'), since=v.get('since'), until=at, by=v.get('by')) for k, v in old.items() if k not in cur])
    return issues, done


LOG = []   # 열리고 풀린 문제 — health.json 옆 health_log.jsonl에 한 줄씩(노선도가 고장 기록을 날짜별로, 12/25 노선도 스레드). 값·계좌 없음


WATCHERS = {'cycle-watch': '금융 순환 점검', 'app-fresh': '앱 마감 지킴이', 'seat-lag': '자리 밀림 감시', 'fin-watch': '금융 아침 확인 마감',
            'key-health': '키 상태', 'a-copy-check': 'B 넘김 지시문 대조', 'wealth-triggers': '산 이유 약정 감시', 'share-drill': '게시판 고장 연습',
            'deploy-watch': '배포 감시', 'log-tail': '서버 로그 올리기', 'data-normal': '금융 자료 정상 검사'}


def watcher_issues(hub, root, now):
    """감시의 감시(12/25: 순환 점검이 세 번 연달아 실패하는 동안 아무도 몰랐다 — 실패를 보는 곳이 없었음). 2번 잇달아 실패하면 문제로."""
    out = []
    for j, nm in WATCHERS.items():
        last, streak = job_state(root, hub, j)
        if streak >= 2 and not rest_since(hub, j):
            out.append(dict(key=f'watch-{j}', id='server', lv='오늘', by='전략팀',
                            since=last.isoformat(timespec='minutes') if last else None,
                            what=f"감시 '{nm}'{josa(nm, '이', '가')} {streak}번 잇달아 실패해 그 감시가 보던 것은 지금 알 수 없습니다.",
                            why=f"{j} 잇단 실패 {streak}번, 마지막 성공 {last.isoformat(timespec='minutes') if last else '기록 없음'}."))
    return out


KIND_NAME = {'집 PC': '집 PC', '노트북': '노트북', '학교 PC': '학교 PC'}


def devices(hub, root, now):
    """노선도 '켜진 컴퓨터' 칸 — PC 켜짐 기록(core/home/alive, 14분 안이면 켜짐)과 서버. 기기 고유 이름·폴더는 안 넣음."""
    try:
        J = {j['name']: j for j in json.load(open(os.path.join(hub, 'core', 'runner', 'jobs.json'), encoding='utf-8'))['jobs']}
    except (OSError, ValueError, KeyError):
        J = {}
    label = lambda n: (J.get(n) or {}).get('label') or n
    out = []
    for p in sorted(glob.glob(os.path.join(hub, 'core', 'home', 'alive', '*.json'))):
        a = jload(p, {}) or {}
        t = ts(a.get('at'))
        on = bool(t and now - t < dt.timedelta(minutes=14))
        note = '전원이 안 꽂혀 쉼' if a.get('paused') else ('공개 자료 계산만 맡음' if a.get('public_only') else '')
        if not on:
            note = f'{t:%m/%d %H:%M}부터 꺼짐' if t else '꺼짐'
        out.append({'name': KIND_NAME.get(a.get('kind'), 'PC'), 'on': on and not a.get('paused'), 'at': a.get('at'),
                    'busy': [label(b) for b in a.get('busy') or []] if on else [], 'note': note})
    out.sort(key=lambda d: ({'집 PC': 0, '노트북': 1, '학교 PC': 2}.get(d['name'], 3), d['name']))
    run = []
    for sp in glob.glob(os.path.join(root, 'state', 'state-*.json')) if root else []:
        for n, js in ((jload(sp, {}) or {}).get('jobs') or {}).items():
            if js.get('last_start') and (not js.get('last_end') or js['last_end'] < js['last_start']) and not js.get('home_run'):
                st = ts(js['last_start'])
                if st and now - st < dt.timedelta(hours=2):
                    run.append(label(n))
    pcs_on = any(d['on'] for d in out)
    out.append({'name': '서버', 'on': True, 'at': now.isoformat(timespec='minutes'), 'busy': sorted(run)[:8],
                'note': '켜진 PC가 먼저 맡고 서버는 나머지' if pcs_on else 'PC가 모두 꺼져 서버가 맡음'})
    return out


def main():
    a = sys.argv[1:]
    opt = (lambda k, d=None: a[a.index(k) + 1] if k in a else d)
    mode = a[0] if a else 'check'
    hub = os.path.abspath(opt('--hub', '.'))
    ledger = opt('--ledger') or os.environ.get('LEDGER_DIR')
    root = opt('--root', os.environ.get('RUNNER_ROOT', ''))
    now = dt.datetime.fromisoformat(opt('--now')).astimezone(KST) if opt('--now') else dt.datetime.now(KST)
    items = sweep(hub, ledger, root, now, {**SPEC, **grown(ledger, hub)})
    at = now.isoformat(timespec='minutes')
    n = {s: sum(1 for x in items if x['state'] == s) for s in RANK}
    if mode == 'run':
        doc = {'_설명': '노선도 자리마다 화면 자료의 마지막 기준일 점검(core/ops/fresh_map.py). 날짜만, 값·보유·계좌 없음', 'at': at,
               'count': n, 'items': items}
        p = os.path.join(hub, 'core', 'ops', 'fresh_map.json')
        old = jload(p, {}) or {}
        if [(x['id'], x['state'], x['what']) for x in old.get('items') or []] != [(x['id'], x['state'], x['what']) for x in items] \
                or (now - (ts(old.get('at')) or now - dt.timedelta(days=1))).total_seconds() > 3 * 3600:
            json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)   # 바뀌었거나 3시간마다만 커밋되게
        hp = opt('--health')
        if hp:
            os.makedirs(os.path.dirname(hp), exist_ok=True)
            prev = jload(hp, {}) or {}
            issues, done = merge_issues(items, other_watchers(hub, now) + watcher_issues(hub, root, now), prev, now, hub)
            # 최근 이레 동안 풀린 문제(노선도 '바뀐 것'에 날짜별로 남김, 12/25 노선도 스레드) — 앞 회차 recent + 이번에 풀린 것, 최대 100건
            cut = (now - dt.timedelta(days=7)).isoformat()
            fresh = [dict(id=e.get('id'), what=e.get('what'), since=e.get('since'), until=e.get('until') or at, by=e.get('by'), key=e.get('key'))
                     for e in LOG if e.get('ev') == 'close'] if prev else []
            if prev and 'recent' not in prev:     # 처음 한 번은 서버의 health_log.jsonl에 쌓인 풀림 기록으로 채움
                try:
                    for ln in open(os.path.join(os.path.dirname(hp), 'health_log.jsonl'), encoding='utf-8'):
                        e = json.loads(ln)
                        if e.get('ev') == 'close':
                            fresh.append(dict(id=e.get('id'), what=e.get('what'), since=e.get('since'), until=e.get('until') or e.get('at'), by=e.get('by'), key=e.get('key')))
                except (OSError, ValueError):
                    pass
            seen, recent = set(), []
            for r in fresh + list(prev.get('recent') or []):
                k = (r.get('key') or r.get('id'), str(r.get('until')))
                if k not in seen and str(r.get('until') or '') >= cut:
                    seen.add(k)
                    recent.append(r)
            recent = sorted(recent, key=lambda r: str(r.get('until')), reverse=True)[:100]
            tmp = hp + '.tmp'
            json.dump({'at': at, 'every_min': EVERY_MIN, 'src': 'core/ops/fresh_map.py',
                       'items': [{k: x[k] for k in ('id', 'state', 'day', 'want', 'ran', 'next', 'what')} for x in items],
                       'issues': issues, 'done': done, 'recent': recent, 'devices': devices(hub, root, now)},
                      open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
            os.replace(tmp, hp)
            if LOG and prev:      # 첫 회차(앞 기록 없음)는 모두 '열림'으로 쌓지 않음
                with open(os.path.join(os.path.dirname(hp), 'health_log.jsonl'), 'a', encoding='utf-8') as f:
                    for e in LOG:
                        f.write(json.dumps(dict(at=at, **e), ensure_ascii=False) + '\n')
            print(f"health.json: 문제 {len(issues)} · 오늘 풀림 {len(done)} · 기록 {len(LOG)}줄")
    print(f"자료 기준일 점검 {at} — " + ' · '.join(f'{k} {v}' for k, v in n.items()))
    for x in sorted(items, key=lambda x: -RANK[x['state']]):
        if x['state'] != '정상' or mode == 'check':
            print(f"  {x['state']:3} {x['id']:9} {x['what']}")
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print('자료 기준일 점검 실패:', type(e).__name__, str(e)[:200])
        sys.exit(0)
