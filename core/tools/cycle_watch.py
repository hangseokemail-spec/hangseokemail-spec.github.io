#!/usr/bin/env python3
"""금융 순환 3시간 점검을 서버가 스스로 — 점검(cycle_check)·깊이(depth_check)를 돌리고, 두 번 연속(3시간) 안 고쳐진 빈 곳만 B 일감 한 장으로.
(12/20 a-takeover 「석스 금융 앱 정보 연계 점검」 — 계정 A 순환 관리실 예약 「금융 순환 3시간 점검」·매일 11:43 깊이 점검을 서버 작업으로 옮김.
 석스님 12/20 "실적 레이더부터 시작하는 실적 결과가 모든 금융앱에 잘 들어갈 수 있도록 관리 잘해줘. 정보 연계도 꼼꼼하게")

  python3 core/tools/cycle_watch.py run   --ledger <seoks-ledger> [--hub .] [--depth] [--dry]
  python3 core/tools/cycle_watch.py selftest

- 결과: core/ops/cycle_check/latest.{md,json} · 레이더 고리(core/ops/radar_flow.json의 끊김) radar_gaps.json · (--depth) core/ops/depth_check/latest.{md,json} — runs(연속 횟수)는 두 도구가 센다.
- 일감: runs ≥ 2인 빈 곳 중 오늘 아직 일감에 안 적은 것만 core/b/inbox/<YYYYMMDD-HHMM>-a-takeover-금융순환-남은빈곳.md 한 장
  (보낸 곳 a-takeover · 실행: API — 서버 기록이 필요한 몫이 대부분). 하루 최대 3장. 기억: core/ops/cycle_check/letters.json.
- 공개 저장소: 작업 이름·파일 이름·시각만 — 종목·비중·계좌·키는 쓰지 않는다(두 점검 도구가 이미 그렇게 씀).
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
MAX_LETTERS = 3


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def last_miss(g, now):
    """정시 칸 빈 곳(slot:*)의 '마지막 MM-DD HH:MM' — 2일 창에 남은 지난 놓침이 고친 뒤에도 일감이 되지 않게."""
    m = re.search(r'마지막 (\d\d)-(\d\d) (\d\d):(\d\d)', g.get('what') or '')
    if not m:
        return None
    mo, d, h, mi = map(int, m.groups())
    t = dt.datetime(now.year - (1 if mo > now.month else 0), mo, d, h, mi, tzinfo=KST)
    return t


def pick(gaps, sent, today, now=None):
    """runs ≥ 2이고 오늘 일감에 아직 안 적은 빈 곳. 정시 칸 놓침은 마지막 놓친 칸이 6시간 안일 때만(고친 뒤 남은 옛 놓침은 뺌)."""
    now = now or dt.datetime.now(KST)
    done = set((sent.get('keys') or {}).get(today, []))
    out = []
    for g in gaps:
        if g.get('runs', 1) < 2 or g.get('key') in done:
            continue
        if str(g.get('key', '')).startswith('slot:'):
            t = last_miss(g, now)
            if t and now - t > dt.timedelta(hours=6):
                continue
        out.append(g)
    return out


def letter(now, rows, src):
    hm = now.strftime('%Y%m%d-%H%M')
    L = [f'# 금융 순환 — 3시간 넘게 안 고쳐진 빈 곳 {len(rows)} ({now:%m/%d %H:%M}, 서버 cycle-watch)',
         '- 보낸 곳: a-takeover(계정 B 「계정 A 업무 이어받기」 — 「석스 금융 앱 정보 연계 점검」 스레드가 만든 서버 점검)',
         '- 받는 곳: b · 할 때: 바로 · 급함: 다음 정기',
         '- 실행: API (서버 state·기록이 필요한 몫 — B 클라우드는 서버를 못 봄)',
         '- 모델: work · 상한: 웹 검색 0 · API 2달러 안',
         f'- 결과 둘 곳: core/b/results/{now:%Y%m%d}/금융순환-남은빈곳-{now:%H%M}.md (공개 — 종목·비중·계좌 쓰지 않음)',
         f'- 근거: {", ".join(src)} (연속 횟수 = 3시간 점검에서 몇 번 연속 보였나)', '',
         '## 할 일', '- 빈 곳마다 원인 한 줄 → 고침 → 다음 점검에서 사라지는지. 끈 작업이면 jobs.json에 off와 까닭. 못 고치면 \'남김 + 대안\'.',
         '- 실행기 칸 놓침은 runner.py cron_aged(정시 칸 끌어올리기, 12/20)·starve_min이 이미 있는지 먼저 본다 — 같은 덧댐을 겹쳐 넣지 않는다.', '']
    L += [f'{i}. **{g.get("what")}** → {g.get("fix")} · 연속 {g.get("runs")}회' for i, g in enumerate(rows, 1)]
    L += ['', '## 끝', '- 항목마다 \'전 → 후 · 확인한 파일과 시각\'. 석스님 손이 필요하거나 같은 빈 곳을 두 번 고쳐도 안 되면 hq 편지.']
    return f'{hm}-a-takeover-금융순환-남은빈곳.md', '\n'.join(L) + '\n'


def radar_gaps(hub, now):
    """실적 레이더 → 브리프·석코노미·TOP100 고리(core/ops/radar_flow.json, 서버 radar-flow-check)의 끊김(bad)과, 그 점검이 36시간 넘게 안 돈 것.
    연속 횟수는 지난 cycle_check 결과의 radarflow:* 줄을 이어 셈."""
    rf = jload(os.path.join(hub, 'core/ops/radar_flow.json'))
    prev = {g.get('key'): g.get('runs', 1) for g in ((jload(os.path.join(hub, 'core/ops/cycle_check/radar_gaps.json'), {}) or {}).get('gaps') or [])}
    out = []
    if not rf:
        out.append({'key': 'radarflow:none', 'what': 'core/ops/radar_flow.json 없음 — 레이더 고리 점검(radar-flow-check)이 서버에서 한 번도 안 돎',
                    'fix': 'radar-flow-check 실행 기록·state 확인, 깨우기 core/runner/kick/radar-flow-check.txt'})
    else:
        try:
            age = (now - dt.datetime.fromisoformat(rf.get('at'))).total_seconds() / 3600
        except (TypeError, ValueError):
            age = 999
        if age > 36:
            out.append({'key': 'radarflow:stale', 'what': f'레이더 고리 점검 결과가 {age:.0f}시간 묵음', 'fix': 'radar-flow-check(07:10·21:10·레이더 갱신 뒤) 실행 기록 확인'})
        for c in rf.get('checks') or []:
            if c.get('state') == 'bad':
                out.append({'key': f"radarflow:{c.get('key')}", 'what': f"레이더 고리 끊김 — {c.get('name')}: {str(c.get('detail') or '')[:160]}", 'fix': c.get('fix') or 'core/radar/flow_check.py 설명대로'})
    for g in out:
        g['runs'] = prev.get(g['key'], 0) + 1
    try:
        json.dump({'at': now.isoformat(timespec='minutes'), 'gaps': out}, open(os.path.join(hub, 'core/ops/cycle_check/radar_gaps.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    except OSError:
        pass
    return out


def run(A):
    hub = os.path.abspath(A.hub)
    now = dt.datetime.now(KST)
    cj, cm = 'core/ops/cycle_check/latest.json', 'core/ops/cycle_check/latest.md'
    cmds = [[sys.executable, os.path.join(HERE, 'cycle_check.py'), '--ledger', A.ledger, '--hub', hub, '--json', cj, '--md', cm]]
    src = [cm]
    if A.depth:
        dj, dm = 'core/ops/depth_check/latest.json', 'core/ops/depth_check/latest.md'
        cmds.append([sys.executable, os.path.join(HERE, 'depth_check.py'), '--ledger', A.ledger, '--hub', hub, '--json', dj, '--md', dm])
        src.append(dm)
    gaps = []
    for c in cmds:
        r = subprocess.run(c, cwd=hub, capture_output=True, text=True, timeout=900)
        if r.returncode not in (0, 1):
            print('점검 실패', os.path.basename(c[1]), (r.stderr or '')[-400:])
            continue
        out = jload(os.path.join(hub, c[c.index('--json') + 1]), {}) or {}
        gaps += out.get('gaps') or []
    gaps += radar_gaps(hub, now)
    sp = os.path.join(hub, 'core/ops/cycle_check/letters.json')
    sent = jload(sp, {}) or {}
    today = now.date().isoformat()
    rows = pick(gaps, sent, today, now)
    n_today = (sent.get('n') or {}).get(today, 0)
    print(f'빈 곳 {len(gaps)} · 연속 2회 넘은 새 것 {len(rows)} · 오늘 일감 {n_today}장')
    if not rows or n_today >= MAX_LETTERS or A.dry:
        return 0
    name, body = letter(now, rows, src)
    p = os.path.join(hub, 'core/b/inbox', name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(body)
    sent = {'keys': {today: sorted(set((sent.get('keys') or {}).get(today, []) + [g['key'] for g in rows]))},
            'n': {today: n_today + 1}}
    json.dump(sent, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('일감', name)
    return 0


def selftest():
    g = [{'key': 'a', 'runs': 1, 'what': 'A', 'fix': 'x'}, {'key': 'b', 'runs': 2, 'what': 'B', 'fix': 'y'}, {'key': 'c', 'runs': 3, 'what': 'C', 'fix': 'z'}]
    t0 = dt.datetime(2026, 12, 20, 13, 0, tzinfo=KST)
    r = pick(g, {'keys': {'2026-12-20': ['c']}}, '2026-12-20', t0)
    assert [x['key'] for x in r] == ['b'], r
    assert [x['key'] for x in pick(g, {}, '2026-12-21', t0)] == ['b', 'c']
    old = [{'key': 'slot:x', 'runs': 2, 'what': 'x 놓침 3 (마지막 12-19 22:05)'}, {'key': 'slot:y', 'runs': 2, 'what': 'y 놓침 1 (마지막 12-20 09:05)'}]
    assert [x['key'] for x in pick(old, {}, '2026-12-20', t0)] == ['slot:y']
    n, body = letter(dt.datetime(2026, 12, 20, 13, 0, tzinfo=KST), r, ['core/ops/cycle_check/latest.md'])
    assert n.startswith('20261220-1300-a-takeover') and '실행: API' in body and '1. **B**' in body
    print('통과 4')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'selftest'])
    ap.add_argument('--ledger')
    ap.add_argument('--hub', default='.')
    ap.add_argument('--depth', action='store_true')
    ap.add_argument('--dry', action='store_true')
    A = ap.parse_args()
    sys.exit(selftest() if A.cmd == 'selftest' else run(A))
