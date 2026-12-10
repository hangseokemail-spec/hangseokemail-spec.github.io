#!/usr/bin/env python3
"""협의체 제미나이 자리 시험 — 가짜 종목, 가짜 agy·채팅. python3 core/agents/tasks/test_council.py → '통과 N'"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import council as C  # noqa: E402

N = 0


def ok(c, w):
    global N
    if not c:
        raise SystemExit('실패: ' + w)
    N += 1


def main():
    with tempfile.TemporaryDirectory() as L:
        rq, out = C.paths(L)
        os.makedirs(rq)
        for i in ('a1', 'a2', 'a3'):
            json.dump({'id': i, 'to': 'gemini', 'kind': 'council', 'prompt': '가짜 종목 AAA를 보유 안 함 확률로', 'want': 'json'}, open(os.path.join(rq, i + '.json'), 'w'))
        ok(subprocess.run([sys.executable, os.path.join(HERE, 'run.py'), '--council', L, '--check']).returncode == 1, '--check: 할 일 있음 → 1')
        calls = []

        def gem(p, w, t, m):
            calls.append(p)
            if 'a1' in str(len(calls)) or len(calls) == 1:
                return {'data': {'hold': False, 'prob': 66}, 'model': 'agy:fake'}
            return {'error': 'agy rc=1 auth: login', 'why': 'auth'}
        chats = []
        C.run_once(L, gem=gem, chat=lambda rid, r: chats.append(rid) or rid == 'a2', pull=False)
        j = json.load(open(os.path.join(out, 'a1.gemini.json')))
        ok(j['data']['prob'] == 66 and j['route'], 'agy 결과 → council-out/<id>.gemini.json')
        ok('비공개' in calls[0] and '독립' in calls[0], '지시문에 독립·비공개 규칙')
        ok(chats == ['a2', 'a3'], '로그인 문제 → 채팅(2순위)으로')
        ok('a2' in C.load_state(out)['chat'], '채팅으로 넘긴 것 기록')
        ok(os.path.exists(os.path.join(out, 'a3.gemini.err.json')), 'agy·채팅 둘 다 안 됨 → err')
        # 한 번 실패는 다음 회차에 다시, 두 번째면 넘김
        json.dump({'id': 'b1', 'prompt': 'x', 'want': 'md'}, open(os.path.join(rq, 'b1.json'), 'w'))
        C.run_once(L, gem=lambda *a: {'error': 'agy rc=1 fail', 'why': 'fail'}, chat=lambda rid, r: False, pull=False)
        ok(not C.done(out, 'b1') and C.load_state(out)['fails'].get('b1') == 1, '일반 실패 1번 → 다음 회차')
        C.run_once(L, gem=lambda *a: {'text': '# 의견', 'model': 'agy'}, chat=lambda rid, r: False, pull=False)
        ok(os.path.exists(os.path.join(out, 'b1.gemini.md')), '다음 회차에 됨(md)')
        # 채팅 결과 받기(가짜 rclone)
        keep = C.rclone
        C.rclone = lambda args, timeout=120: type('R', (), {'returncode': 0, 'stdout': '{"hold": true, "prob": 20}'})()
        st = C.load_state(out)
        C.chat_pull(out, st)
        C.rclone = keep
        ok(os.path.exists(os.path.join(out, 'a2.gemini.md')) or os.path.exists(os.path.join(out, 'a2.gemini.json')), '채팅 결과 → 장부')
    # 공개 쪽 흔적 0: 허브 out·gemchat에 가짜 종목·id 없음
    for d in ('core/agents/tasks/out', 'core/agents/gemchat/out', 'core/agents/gemchat/req'):
        for f in os.listdir(os.path.join(ROOT, d)):
            p = os.path.join(ROOT, d, f)
            if os.path.isfile(p) and f.startswith(('a1', 'a2', 'a3', 'b1', 'c-')):
                ok(False, f'공개 쪽 흔적: {d}/{f}')
    ok(True, '공개 쪽 흔적 0')
    src = open(os.path.join(ROOT, 'core/agents/gemchat/gemchat.py'), encoding='utf-8').read()
    ok("rid.startswith('c-')" in src, 'gemchat pull이 비공개(c-) 결과를 건너뜀')
    print(f'통과 {N}')


if __name__ == '__main__':
    main()
