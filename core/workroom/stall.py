#!/usr/bin/env python3
"""작업실 멈춤 스스로 풀기(서버 workroom-stall, 10분마다, 모델 0) — 석스님 12/20 06:57 "이런일 생기지 않게".

  python3 core/workroom/stall.py idle --data <자료 폴더> --state <state>           할 일 없으면 0(실행기 skip_if)
  python3 core/workroom/stall.py run  --data <자료 폴더> --state <state> --hub . [--dry]
  python3 core/workroom/stall.py selftest

① 일감 통로 멈춤(build_state의 pipe.down — 마지막 결과 뒤 60분 넘게 하나도 안 나옴)
   · 바로: 깨우기 파일 core/runner/kick/agent-tasks.txt를 새로 씀(60분에 한 번).
   · 깨운 지 30분이 지나도 그대로: 기다리는 일감을 API 실행기에 넘김 — core/b/inbox/<시각>-통로대신-N건.md(실행: API) 한 장에 셋까지,
     일감에는 "sub":{by,at,until}을 적어 run.py(서버·집 PC 공통 todo)가 3시간 동안 건너뛰게(겹침 막기). 3시간에 한 번.
   · 넘기지 않는 것: 다른 회사 눈이 목적인 일감(협의체 자리·코드 검토·교차 — 클로드가 대신하면 뜻이 없음), 아침 발행용, not_before 전, 집 PC가 잡은 것.
② '결과를 못 올림'으로 막힌 줄(wait + 푸시·권한·add_repo): 드라이브 지시함에서 그 뒤에 들어온 [보고] 문서가 서버 장부(drive_inbox.json)에 있으면
   '끝 — 드라이브 지시함으로 받음'으로 닫고, 없으면 전략실 편지 한 장(같은 줄은 한 번만). 받은 증거 없이 '받음'으로 바꾸지 않는다.
장부: <state>/workroom_stall.json
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
KICK_GAP, HAND_AFTER, HAND_GAP, SUB_H, MAX_HAND = 60, 30, 180, 3, 3
PUSH_PAT = re.compile(r'푸시|push|add_repo|저장소.{0,12}(권한|못|안)|권한.{0,12}(없|막|거부)|못 ?올', re.I)
PEER = re.compile(r'협의체|교차|비교|두 번째 시각|반론|검토|review|council', re.I)
MORNING = re.compile(r'polish|brief|front|judge|seokonomy|wind|fresh', re.I)
PRIV = re.compile(r'보유|비중|계좌|잔고|평단|손익|가족|아이|wealth', re.I)


def now():
    return dt.datetime.now(KST)


def ts(x):
    try:
        t = dt.datetime.fromisoformat(str(x).replace('Z', '+00:00'))
        return (t if t.tzinfo else t.replace(tzinfo=KST)).astimezone(KST)
    except Exception:  # noqa: BLE001
        return None


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def mins(t):
    t = ts(t)
    return (now() - t).total_seconds() / 60 if t else 1e9


def pipe(data):
    """작업실 상태의 통로 칸 — 상태 파일이 15분 넘게 묵었으면 믿지 않음."""
    p = os.path.join(data, 'workroom', 'state.json')
    s = load(p, {}) or {}
    if not s or dt.datetime.now().timestamp() - os.path.getmtime(p) > 900:
        return {}
    return s.get('pipe') or {}


def stuck_beats(data, hub):
    out = []
    for p in glob.glob(os.path.join(data, 'workroom-beats', 'beat-*.json')) + glob.glob(os.path.join(hub, 'core', 'workroom', 'live', '*.json')):
        b = load(p, {}) or {}
        txt = ' '.join(str(b.get(k) or '') for k in ('task', 'why', 'result', 'doing'))
        if b.get('state') == 'wait' and 10 < mins(b.get('at')) < 12 * 60 and PUSH_PAT.search(txt) and '석스님' not in txt:
            b.setdefault('who', os.path.basename(p).split('.')[0].split('-')[0])
            out.append((p, b))
    return out


def key_of(b):
    return '|'.join(str(b.get(k) or '') for k in ('who', 'project', 'sid', 'at'))


def waiting(hub):
    """통로에서 기다리는 일감 중 클로드가 대신해도 되는 것 — 오래된 것부터."""
    T, out = os.path.join(hub, 'core', 'agents', 'tasks'), []
    for p in sorted(glob.glob(os.path.join(T, 'req', '*.json'))):
        r = load(p, {}) or {}
        rid, m = r.get('id') or os.path.basename(p)[:-5], re.match(r'20\d{6}', os.path.basename(p))
        to = r.get('to')
        if not m or (now().date() - dt.datetime.strptime(m.group(), '%Y%m%d').date()).days > 1 or to not in ('gpt', 'gemini') or not r.get('prompt') or r.get('sub'):
            continue
        txt = ' '.join(str(r.get(k) or '') for k in ('id', 'title', 'kind', 'job', 'rules'))
        if PEER.search(txt) or MORNING.search(txt) or r.get('morning') or PRIV.search(txt) or (r.get('not_before') and (ts(r['not_before']) or now()) > now()):
            continue
        if glob.glob(os.path.join(glob.escape(os.path.join(T, 'out', rid)) + '.*')):
            continue
        c = load(os.path.join(hub, 'core', 'claims', f'agent-task-run-{rid}-{to}.json'))
        if c and (ts(c.get('until')) or now()) > now():
            continue
        out.append((p, r, rid, to))
    return out


def letter(hub, name, title, body):
    p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now():%Y%m%d-%H%M}-workroom-{name}.md')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(f'# {title}\n- 보낸 곳: workroom(서버 workroom-stall)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 알림\n\n{body}\n')
    return os.path.relpath(p, hub)


def plan(a, st):
    """지금 할 일 — idle과 run이 같은 판정을 쓴다."""
    P, do = pipe(a.data), []
    if P.get('down') and mins(P.get('last_out')) >= 60:
        if mins(st.get('kick')) >= KICK_GAP:
            do.append('kick')
        if st.get('kick_for') == P.get('last_out') and mins(st.get('kick0')) >= HAND_AFTER and mins(st.get('hand')) >= HAND_GAP:
            do.append('hand')
    seen = st.get('push') or {}
    rows = [(p, b) for p, b in stuck_beats(a.data, a.hub) if key_of(b) not in seen]
    if rows:
        do.append('push')
    return P, do, rows


def got_by_drive(a, b):
    """그 줄 뒤에 드라이브 지시함에서 들어온 [보고] 문서 — drive-inbox 장부 seen{id: dispatch/…/<시각>-…보고….md}."""
    s = load(os.path.join(a.state, 'drive_inbox.json'), {}) or {}
    t0 = ts(b.get('at')) - dt.timedelta(minutes=30)
    word = [w for w in re.split(r'\W+', f"{b.get('project') or ''} {b.get('task') or ''}") if len(w) >= 2]
    for rel in (s.get('seen') or {}).values():
        n = os.path.basename(str(rel))
        m = re.match(r'(\d{8})-(\d{4})', n)
        if m and '보고' in n and dt.datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M').replace(tzinfo=KST) >= t0 and sum(w in n for w in word) >= 2:
            return n
    return ''


def run(a):
    sp = os.path.join(a.state, 'workroom_stall.json')
    st = load(sp, {}) or {}
    P, do, rows = plan(a, st)
    t, log = now(), []
    iso = t.isoformat(timespec='seconds')
    if 'kick' in do:
        log.append('통로 깨움')
        if st.get('kick_for') != P.get('last_out'):
            st.update(kick_for=P.get('last_out'), kick0=iso)
        st['kick'] = iso
        if not a.dry:
            with open(os.path.join(a.hub, 'core', 'runner', 'kick', 'agent-tasks.txt'), 'a', encoding='utf-8') as f:
                f.write(f'{iso} 일감 통로 {int(mins(P.get("last_out")))}분째 결과 없음 — 서버 workroom-stall이 깨움\n')
    if 'hand' in do:
        W = waiting(a.hub)[:MAX_HAND]
        st['hand'] = iso
        if W:
            stem = f'{t:%Y%m%d-%H%M}-통로대신-{len(W)}건'
            log.append(f'API 실행기로 {len(W)}건')
            if not a.dry:
                for p, r, rid, to in W:
                    r['sub'] = {'by': 'api', 'at': iso, 'until': (t + dt.timedelta(hours=SUB_H)).isoformat(timespec='seconds'), 'task': stem}
                    save(p, r)
                with open(os.path.join(a.hub, 'core', 'b', 'inbox', stem + '.md'), 'w', encoding='utf-8') as f:
                    f.write(f'# 일감 통로가 멈춰 클로드가 대신 — {len(W)}건\n- 보낸 곳: 서버 workroom-stall\n- 할 때: 바로\n- 급함: 즉시\n- 실행: API\n- 모델: work\n- 상한: 웹 검색 0 · API 2달러 안\n'
                            '- 결과 둘 곳: core/agents/tasks/out/<id>.claude.md\n'
                            '- 할 일: 아래 일감마다 `core/agents/tasks/req/<id>.json`의 prompt(와 files)대로 답을 만들어 `core/agents/tasks/out/<id>.claude.md`에 쓴다. 첫 줄은 `<!-- 클로드가 대신 함: 통로 멈춤, finished: <시각> -->`. '
                            '이미 `out/<id>.*`가 있으면 건너뛴다(통로가 살아난 것). GPT·제미나이 이름으로 쓰지 않는다.\n' + ''.join(f'  - {rid} ({to}) {r.get("title", "")}\n' for _, r, rid, to in W)
                            + '- 지킬 것: 보유 종목·계좌·가족·키 0.\n')
    for p, b in rows if 'push' in do else []:
        n = got_by_drive(a, b)
        st.setdefault('push', {})[key_of(b)] = iso
        log.append('드라이브로 받음' if n else '못 올림 편지')
        if a.dry:
            continue
        if n:
            b.update({'state': 'rest', 'step': 'done', 'kind': 'rest', 'at': iso, 'ttl_h': 0.5, 'result': '드라이브 지시함으로 받음'})
            save(p, b)
        else:
            letter(a.hub, '결과-못올림', f"작업실 — {b.get('project') or b['who']} 결과를 못 올리고 멈춤",
                   f"- 누가: {b['who']} · 프로젝트 {b.get('project') or '-'} · {str(b.get('at'))[:16]}부터\n- 드라이브 지시함에 [보고] 문서가 아직 없음\n- 대안: 그 세션이 같은 내용을 드라이브 지시함에 `[보고] <일 이름> <날짜>`로 남기고 done(스킬 seoks-workroom-beat) — 세션이 이미 끝났으면 다음 회차 지시문에 그 줄을 넣는다.")
    st['push'] = dict(sorted((st.get('push') or {}).items(), key=lambda x: x[1])[-60:])
    if not a.dry:
        save(sp, st)
    print(' · '.join(log) or '할 일 없음')
    return 0


def selftest():
    import tempfile
    global now
    D, H, S = (tempfile.mkdtemp() for _ in range(3))
    real, box = now, {'t': now()}
    now = lambda: box['t']   # noqa: E731
    w = lambda p, o: (os.makedirs(os.path.dirname(p), exist_ok=True), save(p, o))   # noqa: E731
    for d in ('core/runner/kick', 'core/b/inbox', 'core/signal/hq/inbox', 'core/agents/tasks/out', 'core/claims'):
        os.makedirs(os.path.join(H, d))
    at = lambda m: (box['t'] - dt.timedelta(minutes=m)).isoformat(timespec='seconds')   # noqa: E731
    day = f"{box['t']:%Y%m%d}"
    sp = os.path.join(D, 'workroom', 'state.json')
    w(sp, {'pipe': {'down': True, 'last_out': at(70)}})
    for n, x in (('a', {'title': '자료 정리'}), ('b', {'title': '협의체 자리'}), ('c', {'title': '자료 둘'}), ('d', {'title': '자료 셋'})):
        w(os.path.join(H, f'core/agents/tasks/req/{day}-{n}.json'), {'id': f'{day}-{n}', 'to': 'gpt', 'prompt': 'p', **x})
    save(os.path.join(H, f'core/claims/agent-task-run-{day}-d-gpt.json'), {'by': 'home-x', 'until': at(-120)})
    a = argparse.Namespace(data=D, state=S, hub=H, dry=False)
    ok = []
    ok.append(plan(a, {})[1] == ['kick'])
    run(a)
    ok.append(plan(a, load(S + '/workroom_stall.json'))[1] == [])
    box['t'] += dt.timedelta(minutes=35)
    ok.append(plan(a, load(S + '/workroom_stall.json'))[1] == ['hand'])
    run(a)
    L = glob.glob(H + '/core/b/inbox/*.md')
    ok.append(len(L) == 1 and f'{day}-a' in open(L[0]).read() and f'{day}-b' not in open(L[0]).read() and f'{day}-d' not in open(L[0]).read())
    ok.append(bool(load(H + f'/core/agents/tasks/req/{day}-a.json').get('sub')) and plan(a, load(S + '/workroom_stall.json'))[1] == [])
    w(sp, {'pipe': {'down': False}})
    w(D + '/workroom-beats/beat-ca-x.json', {'who': 'ca', 'state': 'wait', 'task': '토큰 사용 조사 — 허브 푸시 권한 없음', 'project': '토큰 조사', 'at': at(20)})
    w(D + '/workroom-beats/beat-cb-y.json', {'who': 'cb', 'state': 'wait', 'task': '추억 영상 push 거부', 'project': '앨범', 'at': at(20)})
    save(S + '/drive_inbox.json', {'seen': {'x': f"dispatch/hq/{box['t']:%Y%m%d-%H%M}-ca-보고-토큰-사용-조사.md"}})
    run(a)
    ok.append(load(D + '/workroom-beats/beat-ca-x.json')['state'] == 'rest' and load(D + '/workroom-beats/beat-cb-y.json')['state'] == 'wait')
    ok.append(len(glob.glob(H + '/core/signal/hq/inbox/*.md')) == 1 and plan(a, load(S + '/workroom_stall.json'))[1] == [])
    now = real
    print('통과 %d' % len(ok) if all(ok) else ('틀림', ok))
    return 0 if all(ok) else 1


def main():
    if sys.argv[1:] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['idle', 'run'])
    ap.add_argument('--data', required=True)
    ap.add_argument('--state', required=True)
    ap.add_argument('--hub', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'idle':
        return 1 if plan(a, load(os.path.join(a.state, 'workroom_stall.json'), {}) or {})[1] else 0
    return run(a)


if __name__ == '__main__':
    sys.exit(main())
