#!/usr/bin/env python3
"""금융 순환 3시간 점검을 서버가 스스로 — 점검(cycle_check)·깊이(depth_check)를 돌리고, 두 번 연속(3시간) 안 고쳐진 빈 곳만 B 일감 한 장으로.
(12/20 a-takeover 「석스 금융 앱 정보 연계 점검」 — 계정 A 순환 관리실 예약 「금융 순환 3시간 점검」·매일 11:43 깊이 점검을 서버 작업으로 옮김.
 석스님 12/20 "실적 레이더부터 시작하는 실적 결과가 모든 금융앱에 잘 들어갈 수 있도록 관리 잘해줘. 정보 연계도 꼼꼼하게")

  python3 core/tools/cycle_watch.py run   --ledger <seoks-ledger> [--hub .] [--depth] [--dry]
  python3 core/tools/cycle_watch.py selftest

- 결과: core/ops/cycle_check/latest.{md,json} · 레이더 고리(core/ops/radar_flow.json의 끊김) radar_gaps.json · (--depth) core/ops/depth_check/latest.{md,json} — runs(연속 횟수)는 두 도구가 센다.
- 일감: runs ≥ 2인 빈 곳 중 오늘 아직 일감에 안 적은 것만 core/b/inbox/<YYYYMMDD-HHMM>-a-takeover-금융순환-남은빈곳.md 한 장
  (보낸 곳 a-takeover · 실행: API — 서버 기록이 필요한 몫이 대부분). 하루 최대 3장(18시 뒤 새 빈 곳이 있으면 한 장 더). 기억: core/ops/cycle_check/letters.json.
- 공개 저장소: 작업 이름·파일 이름·시각만 — 종목·비중·계좌·키는 쓰지 않는다(두 점검 도구가 이미 그렇게 씀).
"""
import argparse, datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
MAX_LETTERS = 3
EVENING = 18   # 이 시각 뒤엔 한 장 더 — 새벽·오전에 석 장을 다 쓰면 저녁 새 빈 곳이 묻힘(12/21 순환 관리실 일감 2340). 일감 한 장이 새 빈 곳을 모두 묶음


class Broken(Exception):
    pass


def jload(p, d=None, strict=False):
    """없는 파일만 기본값. strict면 깨진 JSON·권한 오류는 Broken(상태 파일 — 조용히 초기화하면 중복 일감이 남)."""
    try:
        return json.load(open(p, encoding='utf-8'))
    except FileNotFoundError:
        return d
    except (OSError, ValueError) as e:
        if strict:
            raise Broken(f'{p}: {e}')
        return d


def wjson(p, o):
    """같은 폴더 임시 파일 → os.replace(반쯤 쓴 상태 파일이 남지 않게)."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(t, p)


def ts(v):
    """ISO 시각 → KST aware. 'Z'·시간대 없음(=KST) 받음, 못 읽으면 None."""
    try:
        t = dt.datetime.fromisoformat(str(v).strip().replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def last_miss(g, now):
    """정시 칸 빈 곳(slot:*)의 '마지막 MM-DD HH:MM' — 2일 창에 남은 지난 놓침이 고친 뒤에도 일감이 되지 않게."""
    m = re.search(r'마지막 (\d\d)-(\d\d) (\d\d):(\d\d)', g.get('what') or '')
    if not m:
        return None
    mo, d, h, mi = map(int, m.groups())
    best = None
    for y in (now.year - 1, now.year, now.year + 1):   # 연말·연초 경계 — now에 가장 가까운 해
        try:
            t = dt.datetime(y, mo, d, h, mi, tzinfo=KST)
        except ValueError:
            continue
        if best is None or abs((now - t).total_seconds()) < abs((now - best).total_seconds()):
            best = t
    return best


def pick(gaps, sent, today, now=None):
    """runs ≥ 2이고 오늘 일감에 아직 안 적은 빈 곳. 정시 칸 놓침은 마지막 놓친 칸이 6시간 안일 때만(고친 뒤 남은 옛 놓침은 뺌)."""
    now = now or dt.datetime.now(KST)
    done = set((sent.get('keys') or {}).get(today, []))
    cool = sent.get('last') or {}
    out, seen = [], set()
    for g in gaps:
        k = g.get('key')
        if not isinstance(k, str) or not k or k in seen or k in done or g.get('ack'):   # ack = 고침 끝, 지난 기록만 남음(depth_check)
            continue
        try:
            runs = int(g.get('runs') or 0)
        except (TypeError, ValueError):
            runs = 0
        if runs < 2:
            continue
        lt = ts(cool.get(k))
        if lt and now - lt < dt.timedelta(hours=12):   # 자정 넘어 같은 빈 곳을 또 쓰지 않게(12시간)
            continue
        if k.startswith('slot:'):
            t = last_miss(g, now)
            if t is None or not (dt.timedelta(0) <= now - t <= dt.timedelta(hours=6)):
                continue
        seen.add(k)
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


def golden_gaps(hub, dry=False):
    """실적 레이더 정답표 두 엔진 검사(core/radar/golden/check.py run — 파이썬·자바스크립트가 같은 정답표로, 석스님 12/20 "1,2번만 넣자").
    엔진끼리 다르거나 한 엔진이 못 돌면 그것부터, 아니면 규칙별 틀린 곳 묶음 한 줄씩. 결과 core/ops/radar_golden.json."""
    out_rel = None if dry else 'core/ops/radar_golden.json'
    cmd = [sys.executable, os.path.join(HERE, '..', 'radar', 'golden', 'check.py'), 'run', '--hub', hub] + (['--out', out_rel] if out_rel else [])
    try:
        r = subprocess.run(cmd, cwd=hub, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return [{'key': 'radargold:fail', 'what': f'정답표 검사가 못 돎 — {str(e)[:120]}', 'fix': 'python3 core/radar/golden/check.py run --hub . 를 손으로'}]
    if r.returncode == 0:
        return []
    out = []
    if r.returncode == 2 or 'Traceback' in (r.stderr or ''):   # 엔진 문제는 따로 한 줄 — 파이썬이 찾은 규칙별 틀림은 아래에서 같이(12/20 CLI 검토: 전엔 가려짐)
        head = ((r.stdout or '').strip().splitlines() or [''])[0] or (r.stderr or '')[-200:]
        out.append({'key': 'radargold:engine', 'what': '정답표 두 엔진(파이썬·자바스크립트) 결과가 다르거나 한쪽이 실패 — ' + head[:200].replace('\n', ' '),
                    'fix': 'core/ops/radar_golden.json engine_diff·js_err 확인 — 화면 f0·pct와 빌드(v3/gen.py fm)가 갈라졌는지, 서버에 node가 있는지'})
    for line in (r.stdout or '').splitlines()[1:]:
        m = re.match(r'\s+(\w+): (\d+) — (.*)', line)
        if m:
            out.append({'key': f'radargold:{m.group(1)}', 'what': f'레이더 화면 숫자 정답표 틀림 — {m.group(1)} {m.group(2)}곳: {m.group(3)[:140]}',
                        'fix': f'core/radar/golden/golden.json 규칙 {m.group(1)} — anchor면 원천 숫자, yoy·seq면 분기 줄(v3/gen.py Q), kt면 v3/gen.py fm, handoff면 events.py 묶음'})
    return out


def radar_gaps(hub, now, dry=False):
    """실적 레이더 → 브리프·석코노미·TOP100 고리(core/ops/radar_flow.json, 서버 radar-flow-check)의 끊김(bad)과, 그 점검이 36시간 넘게 안 돈 것.
    연속 횟수는 지난 cycle_check 결과의 radarflow:* 줄을 이어 셈."""
    rf = jload(os.path.join(hub, 'core/ops/radar_flow.json'))
    rp = os.path.join(hub, 'core/ops/cycle_check/radar_gaps.json')
    old = jload(rp, {}) or {}
    prev = {g.get('key'): g.get('runs', 1) for g in (old.get('gaps') or [])}
    same_rf = bool(rf) and rf.get('at') and rf.get('at') == old.get('rf_at')   # 같은 점검 결과를 두 번 읽은 것 — 끊김 연속 횟수는 그대로
    out = []
    if not rf:
        out.append({'key': 'radarflow:none', 'what': 'core/ops/radar_flow.json 없음 — 레이더 고리 점검(radar-flow-check)이 서버에서 한 번도 안 돎',
                    'fix': 'radar-flow-check 실행 기록·state 확인, 깨우기 core/runner/kick/radar-flow-check.txt'})
    else:
        at = ts(rf.get('at'))
        age = (now - at).total_seconds() / 3600 if at else None
        if at is None:
            out.append({'key': 'radarflow:badtime', 'what': f"core/ops/radar_flow.json at 칸을 못 읽음({str(rf.get('at'))[:30]})", 'fix': 'core/radar/flow_check.py가 시간대 붙은 ISO 시각을 쓰는지'})
        elif age > 36:
            out.append({'key': 'radarflow:stale', 'what': f'레이더 고리 점검 결과가 {age:.0f}시간 묵음', 'fix': 'radar-flow-check(07:10·21:10·레이더 갱신 뒤) 실행 기록 확인'})
        for c in rf.get('checks') or []:
            if c.get('state') == 'bad':
                out.append({'key': f"radarflow:{c.get('key')}", 'what': f"레이더 고리 끊김 — {c.get('name')}: {str(c.get('detail') or '')[:160]}", 'fix': c.get('fix') or 'core/radar/flow_check.py 설명대로'})
    out += golden_gaps(hub, dry)
    for g in out:
        k = g['key']
        stay = same_rf and k.startswith('radarflow:') and k not in ('radarflow:none', 'radarflow:stale', 'radarflow:badtime')
        g['runs'] = max(1, prev.get(k, 0)) if stay else prev.get(k, 0) + 1
    if not dry:
        wjson(rp, {'at': now.isoformat(timespec='minutes'), 'rf_at': (rf or {}).get('at'), 'gaps': out})
    return out


def run(A):
    if not A.ledger:
        print('--ledger가 없음')
        return 2
    hub = os.path.abspath(A.hub)
    tmp = tempfile.mkdtemp(prefix='cyclewatch-') if A.dry else None

    def out_path(rel):
        """dry면 지난 결과를 임시 폴더에 복사해 거기에 씀 — 실제 연속 횟수를 건드리지 않음."""
        if not tmp:
            return rel
        q = os.path.join(tmp, os.path.basename(os.path.dirname(rel)) + '-' + os.path.basename(rel))
        if os.path.exists(os.path.join(hub, rel)):
            shutil.copy(os.path.join(hub, rel), q)
        return q

    checks = [('cycle_check.py', 'core/ops/cycle_check/latest.json', 'core/ops/cycle_check/latest.md')]
    if A.depth:
        checks.append(('depth_check.py', 'core/ops/depth_check/latest.json', 'core/ops/depth_check/latest.md'))
    gaps, src, failed = [], [], []
    t_end = time.time() + 480   # 서버 제한 10분 안에 레이더·일감까지 끝나게
    for script, rj, rm in checks:
        jp, mp = out_path(rj), out_path(rm)
        before = os.path.getmtime(os.path.join(hub, jp)) if os.path.exists(os.path.join(hub, jp)) else None
        left = int(t_end - time.time())
        try:
            if left < 30:
                raise subprocess.TimeoutExpired(script, 0)
            r = subprocess.run([sys.executable, os.path.join(HERE, script), '--ledger', A.ledger, '--hub', hub, '--json', jp, '--md', mp],
                               cwd=hub, capture_output=True, text=True, timeout=min(240, left))
            fresh = os.path.exists(os.path.join(hub, jp)) and os.path.getmtime(os.path.join(hub, jp)) != before
            if r.returncode not in (0, 1) or not fresh or 'Traceback' in (r.stderr or ''):
                raise RuntimeError(f'끝 코드 {r.returncode}' + ('' if fresh else ' · 새 결과 없음') + ' · ' + (r.stderr or '')[-200:].replace('\n', ' '))
            out = jload(os.path.join(hub, jp), None, strict=True)
            if not isinstance(out, dict) or not isinstance(out.get('gaps'), list):
                raise RuntimeError('결과 모양이 다름(gaps 목록 없음)')
            gaps += out['gaps']
            src.append(rm)
        except (subprocess.TimeoutExpired, RuntimeError, Broken, OSError) as e:
            print('점검 실패', script, str(e)[:300])
            failed.append(script)
            gaps.append({'key': f'watchfail:{script}', 'runs': 2, 'what': f'점검 도구 {script}가 실패 — {str(e)[:160]}',
                         'fix': f'python3 core/tools/{script} --ledger <장부> --hub . 를 손으로 돌려 오류 확인'})
    now = dt.datetime.now(KST)    # 점검이 끝난 뒤 시각(자정·연말 경계)
    gaps += radar_gaps(hub, now, dry=A.dry)
    src.append('core/ops/radar_flow.json')
    sp = os.path.join(hub, 'core/ops/cycle_check/letters.json')
    try:
        sent = jload(sp, {}, strict=True) or {}
    except Broken as e:
        print('일감 기록을 못 읽어 새 일감 보류', e)
        return 1
    today = now.date().isoformat()
    rows = pick(gaps, sent, today, now)
    n_today = (sent.get('n') or {}).get(today, 0)
    print(f'빈 곳 {len(gaps)} · 연속 2회 넘은 새 것 {len(rows)} · 오늘 일감 {n_today}장' + (f' · 점검 실패 {failed}' if failed else ''))
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    if not rows or n_today >= cap(now) or A.dry:
        return 1 if failed else 0
    name, body = letter(now, rows, src)
    last = {k: v for k, v in (sent.get('last') or {}).items() if (ts(v) and now - ts(v) < dt.timedelta(days=2))}
    last.update({g['key']: now.isoformat(timespec='minutes') for g in rows})
    new = {'keys': {today: sorted(set((sent.get('keys') or {}).get(today, []) + [g['key'] for g in rows]))},
           'n': {today: n_today + 1}, 'last': last}
    wjson(sp, new)    # 기록 먼저 — 일감만 남고 기록이 빠지지 않게
    p = os.path.join(hub, 'core/b/inbox', name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(body)
    print('일감', name)
    return 0   # 12/25: 점검 실패도 일감에 적혀 있다. 1로 끝내면 실행기가 커밋하지 않아 그 일감이 사라졌다(12/25 0155·0811). 일감이 안 나가는 회차는 위에서 1


def cap(now, lean=None):
    """하루 일감 장수. 예산판 lean 칸에 그 달 장수가 있으면 그것(일감 한 장이 API 0.5달러쯤)."""
    if lean is None:
        b = jload(os.path.join(HERE, '..', 'agents', 'api_budget.json'), {}) or {}
        lean = (b.get('lean') or {}).get(now.strftime('%Y-%m')) or {}
    return lean.get('cycle_letters_day') or MAX_LETTERS + (now.hour >= EVENING)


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
    # 잘못된 키·runs·중복·미래 시각·쿨다운
    bad = [{'key': None, 'runs': 3}, {'key': 'd', 'runs': None}, {'key': 'e', 'runs': '2'}, {'key': 'e', 'runs': 2},
           {'key': 'slot:f', 'runs': 2, 'what': 'f (마지막 12-20 14:00)'}, {'key': 'slot:g', 'runs': 2, 'what': 'g (마지막 02-30 10:00)'}]
    assert [x['key'] for x in pick(bad, {}, '2026-12-20', t0)] == ['e']
    assert pick([{'key': 'e', 'runs': 2}], {'last': {'e': '2026-12-20T02:00+09:00'}}, '2026-12-20', t0) == []
    assert pick([{'key': 'h', 'runs': 27, 'ack': '고침 끝'}], {}, '2026-12-20', t0) == []
    ny = dt.datetime(2027, 1, 1, 0, 30, tzinfo=KST)
    assert last_miss({'what': '(마지막 12-31 23:55)'}, ny).year == 2026
    assert ts('2026-12-20T10:00') and ts('2026-12-20T01:00Z').hour == 1 and ts('x') is None
    assert [cap(t0.replace(hour=h), {}) for h in (0, 17, 18, 23)] == [3, 3, 4, 4]
    print('통과 9')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'selftest'])
    ap.add_argument('--ledger')
    ap.add_argument('--hub', default='.')
    ap.add_argument('--depth', action='store_true')
    ap.add_argument('--dry', action='store_true')
    A = ap.parse_args()
    sys.exit(selftest() if A.cmd == 'selftest' else run(A))
