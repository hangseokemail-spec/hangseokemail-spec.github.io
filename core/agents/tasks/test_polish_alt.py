#!/usr/bin/env python3
"""윤문 대체 길 시험(12/12 B 일감) — agy 한도 바닥·두 번 실패면 제미나이 채팅 대신 GPT 검수 + 뮤즈 윤문.
가짜 agy·가짜 폴더. python3 core/agents/tasks/test_polish_alt.py → '통과 N'"""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run as R  # noqa: E402

N = 0


def ok(c, w):
    global N
    if not c:
        raise SystemExit('실패: ' + w)
    N += 1


def main():
    with tempfile.TemporaryDirectory() as T:
        R.REQ, R.MUSE_REQ, R.CHAT_REQ, R.OUT = (os.path.join(T, d) for d in ('req', 'muse', 'chat', 'out'))
        os.makedirs(R.OUT)
        R.ROUTING = os.path.join(T, 'routing.json')
        json.dump({'jobs': {'polish': {'alt': 'gpt(검수)+muse(윤문)'}}}, open(R.ROUTING, 'w'))
        R.left = lambda: 9999
        req = {'id': 't1-polish', 'to': 'gemini', 'rules': 'polish', 'title': '시험 윤문', 'prompt': '초고를 다듬어라', 'want': 'md', 'model': 'neon'}

        # ① agy 주간 한도 바닥 → 제미나이를 돌리지 않고 대체 길
        R.agy_gem_low = lambda req=None: True
        R.run_gemini = lambda *a, **k: (_ for _ in ()).throw(AssertionError('제미나이를 돌리면 안 됨'))
        R.run_gpt = lambda *a, **k: (_ for _ in ()).throw(AssertionError('GPT를 바로 돌리면 안 됨(일감으로)'))
        res = R._run_one('gemini', None, dict(req), 60)
        ok(res.get('chat') and res.get('route', '').startswith('muse'), '한도 바닥: route muse+gpt')
        g = json.load(open(os.path.join(R.REQ, 't1-polish-gpt-check.json'), encoding='utf-8'))
        ok(g['to'] == 'gpt' and g['rules'] == 'polish' and '초고를 다듬어라' in g['prompt'] and 'model' not in g, 'GPT 검수 일감: 같은 지시·to gpt')
        ok(os.path.exists(os.path.join(R.MUSE_REQ, 'm-t1-polish.md')), '뮤즈 윤문 일감 파일')
        ok(not os.path.exists(R.CHAT_REQ), '제미나이 채팅으로 안 넘김')

        # ② 한도는 남았지만 두 번째 실패 → 대체 길
        R.agy_gem_low = lambda req=None: False
        R.run_gemini = lambda *a, **k: {'error': 'agy rc=1 fail: 시험', 'why': 'fail'}
        r2 = dict(req, id='t2-polish')
        json.dump({'error': 'x', 'tries': 1}, open(R.err_path('t2-polish', 'gemini'), 'w'))
        res = R._run_one('gemini', None, r2, 60)
        ok(res.get('route', '').startswith('muse') and os.path.exists(os.path.join(R.REQ, 't2-polish-gpt-check.json')), '두 번 실패: 대체 길')

        # ③ 윤문이 아닌 일감은 예전대로 제미나이 채팅
        r3 = {'id': 't3-sum', 'to': 'gemini', 'kind': 'summary', 'prompt': '요약', 'want': 'md'}
        json.dump({'error': 'x', 'tries': 1}, open(R.err_path('t3-sum', 'gemini'), 'w'))
        res = R._run_one('gemini', None, r3, 60)
        ok('제미나이 채팅' in res['error'] and os.path.exists(os.path.join(R.CHAT_REQ, 't-t3-sum.md')), '윤문 아님: 채팅 그대로')
        # ④ 배치표 alt에 muse가 없거나 배치표가 깨지면 대체 길 끔
        r4 = dict(req, id='t4-polish')
        json.dump({'jobs': {'polish': {'alt': 'gpt'}}}, open(R.ROUTING, 'w'))
        ok(not R.polish_alt_on(r4), 'alt에 muse 없음 → 끔')
        open(R.ROUTING, 'w').write('{깨짐')
        ok(not R.polish_alt_on(r4), '배치표 깨짐 → 끔')
        ok('다시 쓰지 않는다' in g['prompt'] and g['prompt'].startswith('[GPT 검수'), 'GPT 지시: 검수 머리·꼬리')
        ok(len(R.POLISH_NEW) == 4, '이번 실행이 만든 파일 4개만 기록')
        # ⑤ 배치표 alt에 gpt가 없는 지금(muse → pickle)도 한도 바닥의 윤문은 GPT로 새지 않는다 — 12/27부터 뮤즈 우편함(안 읽음) 대신 제미나이 채팅
        json.dump({'jobs': {'polish': {'alt': 'muse → pickle'}}}, open(R.ROUTING, 'w'))
        R.agy_gem_low = lambda req=None: True
        res = R._run_one('gemini', None, dict(req, id='t5-polish'), 60)
        ok(res.get('chat') and res.get('route') == 'gemchat(윤문)' and os.path.exists(os.path.join(R.CHAT_REQ, 't-t5-polish.md')), '윤문: GPT 아닌 제미나이 채팅')
    print('통과', N)


if __name__ == '__main__':
    main()
