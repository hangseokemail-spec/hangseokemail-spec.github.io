#!/usr/bin/env python3
"""AI 작업실 한 줄 — 어느 계정·세션이든 일을 시작·진행·끝낼 때 한 줄 남겨 작업실 화면에 바로 뜨게 (2026-12-18).

석스님 12/18 "언제나 실시간으로 … 각 계정의 연산력으로 뭘 하고 있는지 보는 게 포인트".

  python3 core/workroom/beat.py <계정 id> start "할 일 한 줄" [--project P] [--kind code|research|write|art|archive|meet]
                                            [--ask "받은 지시 요지"] [--repo R] [--files a,b] [--push]
  python3 core/workroom/beat.py <계정 id> doing "지금 하는 단계" [--push]
  python3 core/workroom/beat.py <계정 id> done  "끝낸 일 한 줄" [--result "결과 한 줄"] [--push]
  python3 core/workroom/beat.py <계정 id> wait  "막힌 까닭" [--push]
  --sid <세션 짧은 글자 8자>  같은 계정의 동시 세션(분신 A1·A2)마다 따로 live/<id>-<sid>.json에 씀(12/19 — 없으면 옛 live/<id>.json 하나)
  --model <모델 이름>         화면 사람 칸에 '오퍼스/페이블 B'처럼 보이게
  --goal <목표>              목표 id나 새 목표 이름 — 윗줄 목표와 이름표 도형이 이걸로 같아짐(12/20)
  --by <시킨 동료>            남의 일을 대신 적을 때(지휘 메일·일감을 보낸 쪽이 받는 쪽 이름으로 start) — 넘김 선이 그려짐(12/20)

  --oid <지시 번호>           듀엣 과제 id·스레드 id·작업실 명령 id·B 일감 파일 이름·req id — 넘길 때 받는 쪽도 같은 번호(12/20 '지시 흐름')
  python3 core/workroom/beat.py <계정 id> order "지시 요지" --oid <번호> --push   석스님 지시를 받은 쪽이 맨 먼저 한 줄(공개 허브라 제목 수준만)

계정 id: lead(대장 듀엣 A) ca(클로드 A) bd(듀엣 B) cb(클로드 B) astra gem muse pickle grok dot vooy
쓰는 곳: 허브 core/workroom/live/<id>.json(공개 저장소 — 할 일 한 줄만, 키·비밀번호·보유 종목·비중은 쓰지 않는다).
서버가 1분마다 허브를 당기고 작업실 화면이 8초마다 읽는다. --push면 커밋·푸시까지(허브 클론 안에서).
★ 가장 쉬운 길(12/18): 허브 없이 curl 한 번 — 잠금 없음, 이름표·글자 수만 거름
  curl -s -X POST https://seoks.app/api/workroom/beat -H "content-type: application/json" \
    -d '{"who":"ca","phase":"start","project":"프로젝트 이름","text":"할 일 한 줄"}'
★ curl이 403(프록시 허용 목록에 seoks.app 없음 — claude.ai 클라우드 세션)이나 연결 거부면 허브 길:
  python3 core/workroom/beat.py ca start "할 일 한 줄" --project P --model opus --sid <세션 끝 8자> --push
허브가 없는 계정은 연합 장부 '대화' 탭에 한 줄 쓰면 같은 효과(서버 union-relay가 2분마다 읽음 — 종류 칸에 시작·진행·끝남·막힘).
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

KST = dt.timezone(dt.timedelta(hours=9))
IDS = {'lead', 'ca', 'bd', 'cb', 'astra', 'gem', 'muse', 'pickle', 'grok', 'dot', 'vooy'}
STATE = {'start': 'work', 'doing': 'work', 'done': 'rest', 'wait': 'wait'}
BAD = re.compile(r'(sk-[A-Za-z0-9_-]{8,}|github_pat_\w+|password|비밀번호\s*[:=])', re.I)


def push_main(g):
    """방금 만든 커밋(HEAD) 하나를 main에 올린다. 고치던 파일이 있으면 pull --rebase가 거절되니(12/22 — 그래서 일하는 중인 세션의 보고가 늘 실패),
    그때는 작업 폴더를 건드리지 않고 최신 main 위에 그 커밋만 얹어 올린다. 세션의 파일에는 손대지 않는다."""
    c = g('rev-parse', 'HEAD').stdout.strip()
    dirty = bool(g('status', '--porcelain', '--untracked-files=no').stdout.strip())
    for _ in range(4):
        if not dirty:
            if g('pull', '-q', '--rebase', 'origin', 'main').returncode == 0:
                if g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
                    return True
                continue
            g('rebase', '--abort')
        if g('fetch', '-q', 'origin', 'main').returncode:
            continue
        base = g('rev-parse', 'FETCH_HEAD').stdout.strip()
        t = g('merge-tree', '--write-tree', '--merge-base=' + c + '^', base, c)   # git 2.40+
        if t.returncode:
            continue
        n = g('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com',
              'commit-tree', t.stdout.split()[0], '-p', base, '-m', g('log', '-1', '--format=%B', c).stdout.strip()).stdout.strip()
        if n and g('push', '-q', 'origin', n + ':refs/heads/main').returncode == 0:
            return True
    return False


def push(a, sid, paths):
    h = os.path.abspath(a.hub)
    g = lambda *x: subprocess.run(['git', *x], cwd=h, capture_output=True, text=True)
    g('add', *paths)
    g('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com',
      'commit', '-q', '-m', f'작업실 한 줄: {a.who}{"-" + sid if sid else ""} {a.phase}', '--', *paths)
    if not push_main(g):
        sys.exit('올리기 실패 — 다음에 다시')
    print('올림')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('who'); ap.add_argument('phase', choices=sorted(STATE) + ['order']); ap.add_argument('text')
    for k in ('project', 'kind', 'ask', 'repo', 'files', 'result', 'model'):
        ap.add_argument('--' + k)
    ap.add_argument('--by', default='', help='이 일을 시킨(넘긴) 동료 — 화면에 넘김 선·"← 누구"로 보임(12/20)')
    ap.add_argument('--goal', default='', help='이 일의 목표 — goals.json id 또는 새 목표 이름(없던 이름이면 새 도형이 저절로). 비우면 할 일 글·프로젝트로 맞춤(12/20)')
    ap.add_argument('--sid', default='')
    ap.add_argument('--oid', default='', help='지시 번호 — 지시·실행·결과를 한 흐름으로 묶음(12/20)')
    ap.add_argument('--hub', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    ap.add_argument('--push', action='store_true')
    a = ap.parse_args()
    if a.who not in IDS:
        sys.exit('모르는 계정 id: ' + a.who + ' (' + ' '.join(sorted(IDS)) + ')')
    if any(BAD.search(x or '') for x in (a.text, a.ask, a.result)):
        sys.exit('키·비밀번호로 보이는 글은 남기지 않음')
    sid = re.sub(r'[^0-9A-Za-z_]', '', a.sid or '')[-8:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import track
    oid, fp, now = track.clean_oid(a.oid), '', dt.datetime.now(KST)
    if a.phase == 'order' and not oid:
        oid = f'{now:%Y%m%d-%H%M%S}-{os.urandom(2).hex()}'
    if oid:   # 지시 흐름 장부(하루 한 장, merge=union) — 공개 허브라 제목 수준만
        fp = os.path.join(os.path.abspath(a.hub), 'core', 'workroom', 'flow', f'{now:%Y%m%d}.jsonl')
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        row = {'oid': oid, 'who': {'lead': 'ca'}.get(a.who, a.who), 'step': a.phase, 'task': a.text[:140], 'project': (a.project or '')[:40],
               'result': (a.result or '')[:200], 'asker': a.by.strip()[:40], 'sid': sid, 'at': now.isoformat(timespec='seconds')}
        with open(fp, 'a', encoding='utf-8') as f:
            f.write(json.dumps({k: v for k, v in row.items() if v}, ensure_ascii=False) + '\n')
        print('지시 번호', oid)
    if a.phase == 'order':
        if a.push:
            push(a, sid, [fp])
        return
    p = os.path.join(os.path.abspath(a.hub), 'core', 'workroom', 'live', a.who + ('-' + sid if sid else '') + '.json')
    try:
        old = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    rec = {'state': STATE[a.phase], 'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'ttl_h': 2 if a.phase != 'done' else 0.5}
    if a.phase == 'doing':
        rec.update({k: old[k] for k in ('task', 'project', 'kind', 'ask', 'repo', 'files') if old.get(k)})
        rec['doing'] = a.text[:600]
        rec.setdefault('task', a.text[:200])   # start 없이 doing만 보내도 화면에 할 일이 비지 않게(12/20 '그 밖의 일' 지적)
    else:
        rec['task'] = ('끝냄 — ' if a.phase == 'done' else '') + a.text[:200]
        if a.phase == 'done':
            rec['kind'] = 'rest'
    if sid:   # 서버 beat API와 같은 규칙: 같은 sid는 이 파일 한 줄로 갈음, 사람 칸은 분신으로
        rec.update({'who': a.who, 'sid': sid, 'step': a.phase})
    for k in ('project', 'kind', 'ask', 'repo', 'result', 'model'):
        if getattr(a, k):
            rec[k] = getattr(a, k)[:1200]
    if a.goal or (a.phase == 'doing' and old.get('goal')):
        rec['goal'] = (a.goal.strip() or old.get('goal'))[:40]
    if a.by:
        rec['asker'] = a.by.strip()[:40]
    elif a.phase == 'doing' and old.get('asker'):
        rec['asker'] = old['asker']
    if oid or (a.phase == 'doing' and old.get('oid')):
        rec['oid'] = oid or old['oid']
    if a.files:
        rec['files'] = [f.strip()[:80] for f in a.files.split(',') if f.strip()][:6]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(rec, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('남김', os.path.relpath(p, a.hub), rec['state'], rec.get('task') or rec.get('doing'))
    if a.push:
        push(a, sid, [p] + ([fp] if fp else []))


if __name__ == '__main__':
    main()
