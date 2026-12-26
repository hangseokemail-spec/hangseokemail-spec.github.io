#!/usr/bin/env python3
"""자산관리사 재료 신선도 — 판단·추천이 읽는 파일이 '지금 있어야 할 때' 것인지 코드로 본다 (B 일감 20261214-0937 덧붙임 B,
석스님 12/14 09:39 "자산관리사는 언제나 최신 정보들이 갖춰져야 하고 … 어디 비어 있는 곳은 없는지 체크").

파일마다 시각 칸(made·at·asof — 없으면 파일 수정 시각)과 허용 나이(시간). 주말·미국 휴장을 생각해 넉넉히 잡았다.
늦은 것이 있으면 그날 한 번 hq에 경보 편지(파일 이름·나이·만드는 작업만 — 보유·숫자 없음). 포트 원본과 파생본(port.json)이 다르면 같이 경보.

  python3 core/wealth/fresh_inputs.py run --ledger <seoks-ledger> --hub <허브> [--dry]
  python3 core/wealth/fresh_inputs.py test
표준 라이브러리만, 토큰 0.
"""
import argparse, datetime as dt, glob, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

# (어디 L=장부·H=허브, 경로(glob이면 가장 새것), 허용 시간, 만드는 작업)
INPUTS = [
    ('L', 'wealth/feed.json', 30, 'wealth-score(30분마다 — 판단 재료)'),
    ('L', 'wealth/beta.json', 30, 'wealth-beta(매일 07:35)'),
    ('L', 'wealth/scoreboard.json', 30, 'wealth-scoreboard(매일 07:40)'),
    ('L', 'wealth/cal.json', 30, 'wealth-perf(매일 07:50)'),
    ('L', 'wealth/model/summary.json', 30, 'wealth-perf(매일 07:50)'),
    ('L', 'wealth/etf_look.json', 24 * 8, 'wealth-etf-look(일 23:40·화~토 07:55)'),
    ('L', 'wealth/db/daily/*.json', 80, 'wealth-daily(화~토 07:30 · 포트 바뀌면 바로)'),
    ('H', 'core/data/earnings_cal.json', 36, '실적 일정 수집(보유 종목 실적 방아쇠 재료)'),
    ('H', 'core/thesis/status.json', 36, 'thesis-status(논리 카드 — 판단 기준)'),
    ('H', 'core/wealth/ports/picks.json', 80, 'wealth-ports-track(화~토 — 브리프 Model Port)'),
    ('H', 'core/wealth/ports/track.json', 80, 'wealth-ports-track(화~토 — 추천 포트 운용 기록)'),
]

# 포트가 바뀌면(port.json at) 다시 만들어져야 하는 파생 파일 — 12/14 금융고리 2차 ④(페이블 7: 신선도가 파일 나이만 봄).
# 포트가 바뀐 지 PORT_GRACE분이 지났는데 파일 시각이 그보다 앞이면 '포트 바뀐 뒤 안 따라옴'.
PORT_DEP = [
    ('wealth/feed.json', 'wealth-score(after wealth-port-sync)'),
    ('wealth/beta.json', 'wealth-beta(after wealth-port-sync)'),
    ('wealth/etf_look.json', 'wealth-etf-look(after wealth-port-sync)'),
    ('wealth/db/daily/*.json', 'wealth-daily(after wealth-port-sync)'),
]
PORT_GRACE = 90


def _has_time(p):
    """시각 칸이 시:분까지 있나(날짜만이면 23:59로 어림돼 포트 변경과 견줄 수 없음 — 아스트라 2차 6)."""
    j = B.load(p) if p.endswith('.json') else None
    if isinstance(j, dict):
        for k in ('made', 'at', 'updated', 'asof', 'date'):
            v = j.get(k)
            if isinstance(v, str) and len(v) >= 10:
                return len(v) > 10
    return False


def _when(p):
    """파일 안 시각 칸(made·at·updated·asof) → aware datetime. 없으면 수정 시각."""
    j = B.load(p) if p.endswith('.json') else None
    if isinstance(j, dict):
        for k in ('made', 'at', 'updated', 'asof', 'date'):
            v = j.get(k)
            if isinstance(v, str) and len(v) >= 10:
                s = v.replace(' KST', '+09:00').replace(' ', 'T')
                try:
                    t = dt.datetime.fromisoformat(s if len(s) > 10 else s + 'T23:59+09:00')
                    return t if t.tzinfo else t.replace(tzinfo=B.KST)
                except ValueError:
                    continue
    return dt.datetime.fromtimestamp(os.path.getmtime(p), B.KST)


def check(L, hub, t=None):
    """→ [(경로, 나이 시간 또는 None(없음), 허용, 작업)] 늦은 것만."""
    t = t or B.now()
    bad = []
    for where, rel, mx, job in INPUTS:
        base = L if where == 'L' else hub
        fs = sorted(glob.glob(os.path.join(base, rel)))
        if not fs:
            bad.append((rel, None, mx, job))
            continue
        age = (t - _when(fs[-1])).total_seconds() / 3600
        if age > mx or age < -1:          # 미래 시각도 잘못(12/14 아스트라 9)
            bad.append((rel, round(age), mx, job))
    try:
        pa = (B.load(os.path.join(L, 'wealth', 'db', 'port.json'), {}) or {}).get('at')
        pat = dt.datetime.fromisoformat(str(pa).replace(' KST', '+09:00').replace(' ', 'T')) if pa else None
        if pat and pat.tzinfo is None:
            pat = pat.replace(tzinfo=B.KST)
        if os.path.exists(os.path.join(L, 'wealth', 'db', 'port.json')) and (pat is None or pat > t + dt.timedelta(hours=1)):
            bad.append(('wealth/db/port.json', None, 0, 'port.json 변경 시각(at)이 없거나 미래 — 포트 연동 시각 검사를 못 함(아스트라 2차 7)'))
        elif pat and (t - pat).total_seconds() > PORT_GRACE * 60:
            pv = (B.load(os.path.join(L, 'wealth', 'db', 'port.json'), {}) or {}).get('v')
            fv = (B.load(os.path.join(L, 'wealth', 'feed.json'), {}) or {}).get('port_v')
            if pv is not None and fv is not None and fv != pv:   # 버전 도장이 있으면 시각보다 먼저 본다
                bad.append(('wealth/feed.json', None, 0, f'wealth-score — 판단 재료가 옛 포트 버전(v{fv}, 지금 v{pv})을 봄'))
            for rel, job in PORT_DEP:
                fs = sorted(glob.glob(os.path.join(L, rel)))
                if fs and _has_time(fs[-1]) and _when(fs[-1]) < pat - dt.timedelta(minutes=1):
                    bad.append((rel, round((t - _when(fs[-1])).total_seconds() / 3600), 0, f'{job} — 포트가 바뀐 뒤 다시 안 만들어짐'))
    except Exception as e:
        bad.append(('wealth/db/port.json', None, 0, f'포트 변경 시각 못 봄 {type(e).__name__}'))
    try:
        import port_sync
        p = B.load(os.path.join(L, 'wealth', 'db', 'port.json'), {}) or {}
        if not os.path.exists(os.path.join(L, 'wealth', 'db', 'holdings.json')):
            bad.append(('wealth/db/holdings.json', None, 0, '포트 원본 없음(wealth-book)'))
        elif p.get('fp') != port_sync.snapshot(L)[0] or sorted(p.get('tickers') or []) != port_sync.snapshot(L)[2]:
            bad.append(('wealth/db/port.json', None, 0, 'wealth-port-sync(포트 원본과 파생본이 다름 — 연동 작업이 옛 포트를 봄)'))
    except Exception as e:
        # 12/26: 집 PC(윈도우)엔 fcntl이 없어 port_sync를 못 부름 — 자료가 늦은 것이 아니므로 빈 곳으로 세지 않음(서버 회차가 견줌)
        if getattr(e, 'name', None) != 'fcntl':
            bad.append(('wealth/db/port.json', None, 0, f'포트 지문 못 봄 {type(e).__name__}'))
    return bad


def run(L, hub, dry=False):
    bad = check(L, hub)
    if not bad:
        return None, '자산관리사 재료 모두 제때'
    lines = '\n'.join(f"- `{r}` — {'없음/다름' if a is None else f'{a}시간 전'}(허용 {m}시간) · 만드는 곳 {j}" for r, a, m, j in bad)
    body = f"""# 자산관리사 재료 늦음 경보 ({B.now():%Y-%m-%d})
- 보낸 곳: 서버 wealth-fresh(자동, core/wealth/fresh_inputs.py) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보
- 판단·추천이 읽는 재료 {len(bad)}개가 늦었거나 없음 — 만드는 작업의 마지막 실행·실패를 보고 다시 돌린다.
{lines}

## 막힌 것
없음
"""
    if dry:
        return None, body
    import hashlib   # 같은 날이라도 늦은 목록이 달라지면 새 경보(12/14 아스트라 9)
    key = hashlib.sha1('|'.join(sorted(r for r, *_ in bad)).encode()).hexdigest()[:6]
    p = B.task_file(hub, 'hq', f'wealth-재료늦음-{B.now():%m%d}-{key}', body)
    return p, f'늦은 재료 {len(bad)}개' + (' — 경보 편지 씀' if p else ' — 오늘 경보는 이미 씀')


def _selftest():
    d = tempfile.mkdtemp(prefix='fresh_in_')
    L, H = os.path.join(d, 'L'), os.path.join(d, 'H')
    t = B.now()
    for where, rel, mx, _ in INPUTS:
        p = os.path.join(L if where == 'L' else H, rel.replace('*', t.strftime('%Y-%m-%d')))
        B.write(p, {'made': B.stamp(t)})
    B.write(os.path.join(L, 'wealth', 'beta.json'), {'made': B.stamp(t - dt.timedelta(hours=50))})
    B.write(os.path.join(L, 'wealth', 'db', 'holdings.json'), {'accounts': {'t1': {'holdings': [{'ticker': 'AAA', 'qty': 1}]}}})
    import port_sync
    port_sync.run(L, use_owner=False)
    bad = check(L, H, t)
    assert [b[0] for b in bad] == ['wealth/beta.json'], bad
    # ④ 포트가 바뀐 뒤 안 따라온 파생 파일: port.json at을 파일보다 뒤(2시간 전)로, 파일은 3시간 전
    pj = B.load(os.path.join(L, 'wealth', 'db', 'port.json'))
    pj['at'] = B.stamp(t - dt.timedelta(hours=2)); B.write(os.path.join(L, 'wealth', 'db', 'port.json'), pj)
    B.write(os.path.join(L, 'wealth', 'feed.json'), {'made': B.stamp(t - dt.timedelta(hours=3))})
    bad2 = check(L, H, t)
    assert any(b[0] == 'wealth/feed.json' and '포트가 바뀐 뒤' in b[3] for b in bad2), bad2
    B.write(os.path.join(L, 'wealth', 'feed.json'), {'made': B.stamp(t)})
    p, msg = run(L, H)
    assert p and run(L, H)[0] is None, msg        # 같은 날 두 번째는 안 씀
    print('fresh_inputs 자체 시험 통과 — 늦은 재료 1개 찾음 · 경보 하루 한 번')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--ledger', required=True); r.add_argument('--hub', default=B.HUB); r.add_argument('--dry', action='store_true')
    sub.add_parser('test')
    a = ap.parse_args()
    if a.cmd == 'test':
        return _selftest()
    print(run(os.path.realpath(a.ledger), os.path.realpath(a.hub), a.dry)[1])


if __name__ == '__main__':
    main()
