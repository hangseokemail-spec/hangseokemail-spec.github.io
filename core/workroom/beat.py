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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('who'); ap.add_argument('phase', choices=sorted(STATE)); ap.add_argument('text')
    for k in ('project', 'kind', 'ask', 'repo', 'files', 'result', 'model'):
        ap.add_argument('--' + k)
    ap.add_argument('--by', default='', help='이 일을 시킨(넘긴) 동료 — 화면에 넘김 선·"← 누구"로 보임(12/20)')
    ap.add_argument('--goal', default='', help='이 일의 목표 — goals.json id 또는 새 목표 이름(없던 이름이면 새 도형이 저절로). 비우면 할 일 글·프로젝트로 맞춤(12/20)')
    ap.add_argument('--sid', default='')
    ap.add_argument('--hub', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    ap.add_argument('--push', action='store_true')
    a = ap.parse_args()
    if a.who not in IDS:
        sys.exit('모르는 계정 id: ' + a.who + ' (' + ' '.join(sorted(IDS)) + ')')
    if any(BAD.search(x or '') for x in (a.text, a.ask, a.result)):
        sys.exit('키·비밀번호로 보이는 글은 남기지 않음')
    sid = re.sub(r'[^0-9A-Za-z_]', '', a.sid or '')[-8:]
    p = os.path.join(os.path.abspath(a.hub), 'core', 'workroom', 'live', a.who + ('-' + sid if sid else '') + '.json')
    try:
        old = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    rec = {'state': STATE[a.phase], 'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'ttl_h': 2 if a.phase != 'done' else 0.5}
    if a.phase == 'doing':
        rec.update({k: old[k] for k in ('task', 'project', 'kind', 'ask', 'repo', 'files') if old.get(k)})
        rec['doing'] = a.text[:600]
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
    if a.files:
        rec['files'] = [f.strip()[:80] for f in a.files.split(',') if f.strip()][:6]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(rec, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('남김', os.path.relpath(p, a.hub), rec['state'], rec.get('task') or rec.get('doing'))
    if a.push:
        h = os.path.abspath(a.hub)
        g = lambda *x: subprocess.run(['git', *x], cwd=h, capture_output=True, text=True)
        g('add', p)
        g('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com',
          'commit', '-q', '-m', f'작업실 한 줄: {a.who}{"-" + sid if sid else ""} {a.phase}')
        for _ in range(4):
            if g('pull', '-q', '--rebase', 'origin', 'main').returncode == 0 and g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
                print('올림'); break
        else:
            print('올리기 실패 — 다음에 다시', file=sys.stderr)


if __name__ == '__main__':
    main()
