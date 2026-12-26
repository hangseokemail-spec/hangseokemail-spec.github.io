#!/usr/bin/env python3
"""서버 실행기 작업이 쓰는 작은 판정들 — 깃허브 워크플로의 `if:`·`github.event.schedule` 식을 옮긴 것.
작업 폴더(그 저장소 안)에서 부른다. 끝 상태 0 = '예'(건너뜀 판정이면 건너뛴다).

  checks.py chart-asof                 Picker top10.json이 마지막 미국 거래일 종가까지 있나(있으면 0)
  checks.py chart-api-gate <job>       API 키·설정이 켜져 있고 오늘 아직 안 했나 — 건너뛸 때 0 (sayo-auto | weekly)
  checks.py freeze-done                예비 시각이면서 오늘 07:00 뒤 실패 없이 얼렸으면 0(본 시각 07:20·토 08:40·일 12:20은 늘 1)
  checks.py keys-what                  풍향계 신호 파일 중 가장 최근에 커밋된 것의 할 일과 인자를 찍는다(O-hq-20)
  checks.py only-made <파일…>          파일 변화가 "made" 시각 줄뿐이면 되돌림
  checks.py fresh-changed              신선도 상태가 그대로면 status.json·punctuality.jsonl을 되돌림
  checks.py fresh-retry                신선도가 다시 돌리라는 워크플로를 서버 작업으로 줄 세움
  checks.py stance-missed              대세 협의체가 '열 조건인데 안 열림'(또는 풀 대기)이면 0 — 08:20 뒤 화~토(stance.py watch --dry, 12/18 시각고침)
  checks.py us-no-new-close [파일 칸]  아침 정시 칸인데 어젯밤 미국장이 쉬었으면(주말·휴일) 0 — 새 종가가 없는 계산을 건너뜀. 파일의 만든 시각(칸)이 마지막 종가 뒤가 아니면 1(돌림)
  checks.py us-closed                  지금 미국 정규장(개장 5분 전 ~ 마감 20분 뒤) 밖이면 0 — 장중 한 번씩 작업(1GB 때 정함, 2GB 모드도 그대로)의 건너뛰기
"""
import datetime as dt, json, os, subprocess, sys
from zoneinfo import ZoneInfo

HUB = os.environ.get('RUNNER_HUB', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def j(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def chart_asof():
    closed = j('core/calendar.json', {}).get('us', {}).get('closed', [])
    now = dt.datetime.now(ZoneInfo('America/New_York'))
    d = now.date() if now.hour >= 16 else now.date() - dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in closed:
        d -= dt.timedelta(days=1)
    top = j('chart/data/top10.json', {}) or {}
    asof = top.get('asof', '')
    print(f'top10 asof {asof} / 있어야 할 날 {d}')
    if asof < d.isoformat():
        return 1
    # 12/1 사고: 장중(마감 1시간 전)에 코드 푸시로 돈 판이 asof만 그날로 적어 06:35 종가 판을 건너뜀
    # → asof가 그날이어도 만든 시각(made)이 그날 미국 마감 + 20분 전이면(야후 종가 확정·us-closed와 같게, O-hq-시세판정점검) 장중 판으로 보고 다시 돈다.
    if asof == d.isoformat() and top.get('made'):
        cal = j('core/calendar.json', {}).get('us', {})
        ny = ZoneInfo('America/New_York')
        cl = cal.get('half_close', '13:00') if d.isoformat() in (cal.get('half_days') or []) else cal.get('close', '16:00')
        close_at = dt.datetime.combine(d, dt.time(*map(int, cl.split(':'))), ny) + dt.timedelta(minutes=20)
        try:
            made = dt.datetime.fromisoformat(str(top['made']).replace('Z', '+00:00'))
        except ValueError:
            return 0
        if made < close_at:
            print(f'made {top["made"]} — 미국 마감({cl} 뉴욕) 전 장중 판이라 다시 돎')
            return 1
    return 0


def chart_api_gate(job):
    if not os.environ.get('ANTHROPIC_API_KEY'):
        print('API 키 없음 — 예약(Claude)이 맡음')
        return 0
    if job == 'sayo-auto':   # 사요? 마요? 폐지(2026-12-02, O-picker-사요폐지) — 설정과 상관없이 늘 건너뜀
        print('사요? 마요? 폐지 — 건너뜀')
        return 0
    c = j('chart/db/api/config.json', {}) or {}
    if not c.get({'weekly': 'auto_weekly', 'sayo-auto': 'auto_sayo'}[job], True):
        print('설정에서 꺼짐')
        return 0
    if job == 'weekly':
        s = j('chart/db/api/weekly.json', {}) or {}
        today = dt.datetime.now(ZoneInfo('Asia/Seoul')).strftime('%Y-%m-%d')
        if s.get('status') in ('done', 'running', 'started') and str(s.get('at', '')).startswith(today):
            print('오늘 이미 함·하는 중')
            return 0
    return 1


def freeze_done():
    slot, dow = os.environ.get('RUNNER_SLOT', ''), os.environ.get('RUNNER_DOW', '')
    main_slot = slot == '07:20' or (slot == '08:40' and dow == '6') or (slot == '12:20' and dow == '7')
    if main_slot or os.environ.get('RUNNER_WHY') != 'cron':
        return 1
    D = dt.datetime.now(ZoneInfo('Asia/Seoul')).strftime('%Y-%m-%d')
    m = j('snap/_manifest.json', {}) or {}
    ok = m.get('frozen_at_kst', '').startswith(D) and m.get('frozen_at_kst', '') >= f'{D} 07:00' and not m.get('failed')
    print(f'오늘({D}) 이미 얼림 — 예비 실행 건너뜀' if ok else '아직 — 얼림')
    return 0 if ok else 1


SIGNALS = ('auto', 'collect', 'notify', 'check', 'factors')


def _last_commit_ts(path):
    r = subprocess.run(['git', 'log', '-1', '--format=%ct', '--', path], capture_output=True, text=True)
    return int(r.stdout.strip() or 0) if r.returncode == 0 else 0


def keys_what():
    """seoks 신호 파일 다섯과 data/manual.json 가운데 '가장 최근에 커밋된 것'을 고른다(O-hq-20, 11/29).
    RUNNER_CHANGED에는 실제로 바뀐 경로가 아니라 감시 묶음 이름(`seoks@main:<감시 경로 전부>`)이 들어오므로
    이름에 들어 있나로 고르면 늘 맨 앞의 auto가 뽑혔다(증시 풍향계 프로젝트가 찾음 — 11/29 factors 신호 2번이 auto로 처리됨).
    서버 복제본은 처음에 --depth 1로 받으므로, 얕은 경계 커밋에 걸려 시각이 같아지면 조금 더 깊게 받아 다시 센다."""
    paths = {n: f'.github/triggers/{n}' for n in SIGNALS}
    paths['recalc'] = 'data/manual.json'

    def pick():
        cand = {k: _last_commit_ts(v) for k, v in paths.items()}
        top = max(cand.values()) if cand else 0
        best = [k for k, v in cand.items() if v == top and v]
        return best, cand
    best, cand = pick()
    if len(best) > 1:
        sh = subprocess.run(['git', 'rev-parse', '--is-shallow-repository'], capture_output=True, text=True)
        if sh.stdout.strip() == 'true':
            subprocess.run(['git', 'fetch', '-q', '--deepen=200', 'origin'], capture_output=True, text=True, timeout=120)
            best, cand = pick()
    if len(best) == 1:
        trig = best[0]
    else:  # 끝내 가릴 수 없으면 예전 기본값(check) — 무엇이 겹쳤는지 남긴다
        print(f'keys-what: 가장 최근 신호를 가릴 수 없음({",".join(best) or "없음"}) — check', file=sys.stderr)
        trig = 'check'
    if trig == 'recalc':
        print('recalc')
        return 0
    if trig == 'auto':
        print('auto 신호')
        return 0
    try:
        words = open(f'.github/triggers/{trig}', encoding='utf-8').read().split()
    except OSError:
        words = []
    args = [w for w in words[:-1] if w.startswith('--')]  # 마지막 낱말(시각)은 버린다
    print(' '.join([trig] + args))
    return 0


def only_made(files):
    r = subprocess.run(['git', 'diff', '-U0', '--'] + files, capture_output=True, text=True)
    real = [l for l in r.stdout.splitlines() if l[:1] in '+-' and not l.startswith(('+++', '---')) and '"made"' not in l]
    if not real:
        subprocess.run(['git', 'checkout', '--'] + files, capture_output=True)
        print('시각만 바뀜 — 되돌림')
    return 0


def fresh_changed():
    tmp = os.environ.get('RUNNER_TMP', '/tmp')

    def sig(p):
        d = j(p)
        if d is None:
            return None
        return json.dumps([(i.get('id'), i.get('state'), i.get('actual')) for i in d.get('items', [])] +
                          [(x.get('ticker'), x.get('state')) for x in d.get('prices', [])])
    p = 'core/fresh/punctuality.jsonl'
    p_now = sum(1 for _ in open(p)) if os.path.exists(p) else 0
    try:
        p_before = int(open(os.path.join(tmp, 'p_before')).read().strip() or 0)
    except (OSError, ValueError):
        p_before = p_now
    # 정시 기록은 줄 수뿐 아니라 고친 줄(어림 → 실제 배포 시각, O-hq-12월2일준비 ⑧)도 바뀜으로 본다
    p_same = p_now == p_before and subprocess.run(['git', 'diff', '--quiet', '--', p], capture_output=True).returncode == 0
    if sig(os.path.join(tmp, 'old.json')) == sig('core/fresh/status.json') and p_same:
        subprocess.run(['git', 'checkout', '--', 'core/fresh/status.json', p], capture_output=True)
        print('신선도 그대로 — 커밋 안 함')
    return 0


def fresh_retry():
    st = j('core/fresh/status.json', {}) or {}
    wfs = set(st.get('retry') or [])
    if not wfs:
        return 0
    jobs = j(os.path.join(HUB, 'core', 'runner', 'jobs.json'), {}).get('jobs', [])
    for job in jobs:
        if job.get('workflow') in wfs and job.get('enabled', True) and job.get('cmd'):
            subprocess.run([sys.executable, os.path.join(HUB, 'core', 'runner', 'runner.py'), 'queue', job['name'],
                            '--root', os.environ.get('RUNNER_ROOT', '/srv/seoks')])
            print('다시 돌림 줄 세움:', job['name'])
    return 0


def us_closed():
    """core/calendar.json(Seoks 통합 휴장일 표)으로 지금 미국 정규장인지 본다. 밖이면 0(건너뜀)."""
    cal = (j(os.path.join(HUB, 'core', 'calendar.json'), {}) or {}).get('us', {})
    ny = ZoneInfo('America/New_York')
    now = dt.datetime.now(ny)
    if os.environ.get('FAKE_NOW'):
        now = dt.datetime.fromisoformat(os.environ['FAKE_NOW']).astimezone(ny)
    d = now.date().isoformat()
    if now.weekday() >= 5 or d in (cal.get('closed') or {}):
        print('미국 휴장(주말·휴일)')
        return 0
    hm = lambda t: dt.datetime.combine(now.date(), dt.time(*map(int, t.split(':'))), ny)
    op = hm(cal.get('open', '09:30')) - dt.timedelta(minutes=5)
    cl = hm(cal.get('half_close', '13:00') if d in (cal.get('half_days') or []) else cal.get('close', '16:00')) + dt.timedelta(minutes=20)
    if op <= now <= cl:
        return 1
    print(f'장 밖(뉴욕 {now:%H:%M})')
    return 0


def us_no_new_close(path=None, field=None):
    """12/26 듀엣 A: 휴장 다음 날 fund-daily·fund-extra·yf-est가 새 종가 없이 큰 자리를 59분 씀. 정오 전 정시 칸에만(저녁 칸·깨움은 그대로 돎).
    파일을 주면 그 만든 시각이 마지막 거래일 종가 뒤(다음 날 06:20 KST)일 때만 건너뜀 — 앞 회차가 실패했으면 휴장날이라도 돈다."""
    slot = os.environ.get('RUNNER_SLOT', '')
    if not slot or slot >= '12:00':
        return 1
    closed = (j(os.path.join(HUB, 'core', 'calendar.json'), {}) or {}).get('us', {}).get('closed')
    if not closed:
        print('휴장일 표를 못 읽음 — 돌림')
        return 1
    kst = ZoneInfo('Asia/Seoul')
    now = dt.datetime.fromisoformat(os.environ['FAKE_NOW']) if os.environ.get('FAKE_NOW') else dt.datetime.now(kst)
    now = now.astimezone(kst) if now.tzinfo else now.replace(tzinfo=kst)
    try:   # 자정을 넘겨 주운 칸은 돌린 날이 아니라 그 칸의 날로 본다
        day = dt.date.fromisoformat(os.environ['RUNNER_SLOT_DATE'])
    except (KeyError, ValueError):
        day = now.date()
    d = day - dt.timedelta(days=1)
    is_open = lambda x: x.weekday() < 5 and x.isoformat() not in closed
    if is_open(d):
        return 1
    last = d
    while not is_open(last):
        last -= dt.timedelta(days=1)
    if path:
        need = dt.datetime.combine(last + dt.timedelta(days=1), dt.time(6, 20), kst)
        try:
            made = dt.datetime.fromisoformat(str(j(path, {})[field]).replace(' KST', '+09:00').strip())
            made = made if made.tzinfo else made.replace(tzinfo=kst)
        except (KeyError, TypeError, ValueError):
            print(f'{path} 만든 시각을 못 읽음 — 돌림')
            return 1
        if made < need:
            print(f'{path} {made:%m-%d %H:%M} — {last} 종가 전 판이라 돌림')
            return 1
    print(f'{d} 미국 휴장 — {last} 종가 판 그대로')
    return 0


def flow_sync_skip():
    """seoks-flow-sync(O-hq-Flow신선도): 화~토 04:20~08:45 KST(아침 풍향계·브리프 창)엔 건너뜀(0). 그 밖엔 1(돌림)."""
    now = dt.datetime.now(ZoneInfo('Asia/Seoul'))
    hm = now.strftime('%H:%M')
    if now.isoweekday() in (2, 3, 4, 5, 6) and '04:20' <= hm <= '08:45':
        print(f'아침 창({hm}) — 건너뜀(keys-work-auto가 수집)')
        return 0
    print(f'{hm} — 돌림')
    return 1


def stance_missed():
    r = subprocess.run([sys.executable, os.path.join(HUB, 'core', 'stance', 'stance.py'), 'watch', '--hub', HUB, '--dry'])
    return 0 if r.returncode == 0 else 1


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    f = {'chart-asof': chart_asof, 'freeze-done': freeze_done, 'keys-what': keys_what,
         'fresh-changed': fresh_changed, 'fresh-retry': fresh_retry, 'us-closed': us_closed,
         'flow-sync-skip': flow_sync_skip, 'stance-missed': stance_missed}
    if a[0] in f:
        return f[a[0]]()
    if a[0] == 'chart-api-gate':
        return chart_api_gate(a[1])
    if a[0] == 'us-no-new-close':
        return us_no_new_close(*a[1:3])
    if a[0] == 'only-made':
        return only_made(a[1:])
    print('모르는 판정:', a[0])
    return 2


if __name__ == '__main__':
    sys.exit(main())
