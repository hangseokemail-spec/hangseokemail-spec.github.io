#!/usr/bin/env python3
"""GPT(아스트라)·제미나이(네온)를 CLI로 바로 부른다 — 석스님 12/20 10:54 절대 규칙 "gpt, 제미나이는 무조건 cli로 불러".

서버 일감 통로(core/agents/tasks/req → 서버 agent-tasks)로 보내지 않고, 지금 이 컴퓨터에 깔린 CLI를 그 자리에서 돌린다.
  GPT     = codex exec (읽기 전용·셸 끔 — core/home/cli.py CODEX_SAFE)
  제미나이 = agy -p (Antigravity CLI, 빈 임시 폴더·권한 자동 거부 — core/home/cli.py)
결과 모양은 통로와 똑같이 core/agents/tasks/out/<id>.<gpt|gemini>.json(.md) — 그래서 second_opinion.py wait·show·decide,
협의체 의장 코드가 그대로 읽는다. 보낸 일의 기록은 core/agents/tasks/cli/<id>.json(서버는 이 폴더를 보지 않음).

  끝 코드(ask): 0 = 모두 옴 · 2 = 이 세션에 CLI 없음 · 3 = 한쪽이라도 실패(.err.json)
  python3 core/agents/cli_now.py check                                  # 이 컴퓨터에 codex·agy가 있나(0=둘 다, 1=하나, 2=없음)
  python3 core/agents/cli_now.py ask --to gpt,gemini --id <id> --prompt-file p.md [--want json|md] [--model m]
                                     [--gmodel neon] [--timeout 15] [--title 글] [--job 이름] [--kind council] [--push]
  (지시문은 --prompt-file 또는 표준 입력)

  python3 core/agents/cli_now.py left                                   # 네온이 지금 답할 수 있나(남은 한도, 0=됨, 3=막힘). 모델을 부르지 않는다

네온이 막히면(한도, 로그인, 시간 넘음) 까닭을 적고 제미나이 채팅창에 붙여 넣을 글을 이 컴퓨터에 둔다. 부른 세션이 석스님 크롬의
gemini.google.com이나 제미나이 앱에 바로 붙여 넣는다(12/29 01:10 석스님 "네온 cli 연락 없으면 바로 직접 채팅창에 입력해").
--push로 부른 일은 이미 공개되는 글이라 채팅 통로(core/agents/gemchat)로도 저절로 넘어간다.

CLI가 없는 세션(클라우드 등): 서버로 돌려 보내지 않고 끝 코드 2와 함께 "석스님 PC(Remote Control)에서 같은 명령"이라고 알린다.
--push: 결과 파일만 허브에 커밋·푸시(다른 바뀐 파일은 건드리지 않음).
"""
import datetime as dt, json, os, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
HOME = os.path.join(HUB, 'core', 'home')
CLI_DIR = os.path.join(HUB, 'core', 'agents', 'tasks', 'cli')
OUT = os.path.join(HUB, 'core', 'agents', 'tasks', 'out')
KST = dt.timezone(dt.timedelta(hours=9))
WHO = ('gpt', 'gemini')
NO_CLI = ('이 세션에는 {miss} CLI가 없습니다. 서버 통로로 돌려 보내지 않습니다(석스님 12/20 "무조건 cli"). '
          '켜져 있는 석스님 PC(집 또는 학교 컴퓨터, Remote Control)에서 허브 폴더를 열고 같은 명령을 돌리세요: python {args}')


def _mods():
    sys.path[:0] = [HOME]
    import cli, tasks  # noqa: E401 — core/home(집 PC 일꾼)의 CLI 부르기를 그대로 씀
    return cli, tasks, tasks.R()


def have():
    cli = _mods()[0]
    return {'gpt': bool(cli.codex_exe()), 'gemini': bool(cli.agy_exe())}


def now():
    return dt.datetime.now(KST)


def run(req, who, push=False):
    """req(통로 req와 같은 모양) → {who: 결과 메시지}. CLI 없는 쪽은 부르지 않고 'no-cli'."""
    cli, tasks, R = _mods()
    ok = {'gpt': bool(cli.codex_exe()), 'gemini': bool(cli.agy_exe())}
    os.makedirs(CLI_DIR, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    rec = dict(req, to=list(who), via='cli', made=req.get('made') or now().isoformat(timespec='minutes'))
    with open(os.path.join(CLI_DIR, f'{req["id"]}.json'), 'w', encoding='utf-8', errors='replace') as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    R.OUT = OUT
    msgs = {}

    def one(w):
        if not ok[w]:
            msgs[w] = 'no-cli'
            return
        t0 = R.now()
        tmo = int(req.get('timeout_min', 15)) * 60
        try:
            r = dict(req)
            if w == 'gemini':       # 제미나이 자리 모델은 gmodel(예 neon) — 없으면 배치표 기본
                r.pop('model', None)
                if req.get('gmodel'):
                    r['model'] = req['gmodel']
            if w == 'gemini' and req.get('gmodel') and (not R.gemini_model(r) or ((R.gem_cfg().get('names') or []) and R.gemini_model(r) not in R.gem_cfg()['names'])):
                res = {'error': f'제미나이 모델 이름 {req["gmodel"]!r}을 모름 — 기본 모델로 몰래 돌리지 않음(이름 확인: run.py gemini_model)'}
            else:
                res = {'gpt': tasks.gpt, 'gemini': tasks.gemini}[w](R, r, tmo)
        except subprocess.TimeoutExpired:
            res = {'error': f'{tmo}초 넘음'}
        except Exception as e:  # noqa: BLE001
            res = {'error': f'{type(e).__name__}: {str(e)[:200]}'}
        res['where'] = 'cli-now'
        res['route'] = res.get('route') or 'cli'
        try:
            msgs[w] = R.write_result(req, w, res, t0)
        except Exception as e:  # noqa: BLE001 — 기록 중 넘어져도 그쪽을 결과에서 빠뜨리지 않음
            msgs[w] = f'기록 실패 {type(e).__name__}: {str(e)[:120]}'

    th = [threading.Thread(target=one, args=(w,)) for w in who]
    for t in th:
        t.start()
    for t in th:
        t.join()
    if push and 'gemini' in who and os.path.exists(os.path.join(OUT, f'{req["id"]}.gemini.err.json')) and req.get('chat_fallback', True):
        R.to_gemchat(req, str(msgs.get('gemini'))[:80])
    if push:
        _push(req['id'], who)
    return msgs


def _push(rid, who):
    rel = [os.path.relpath(os.path.join(CLI_DIR, f'{rid}.json'), HUB)]
    ev = os.path.join(OUT, '_eval.jsonl')
    if os.path.exists(ev):
        rel.append(os.path.relpath(ev, HUB))   # 평가 기록도 같이
    for w in who:
        for ext in ('json', 'md', 'err.json'):
            p = os.path.join(OUT, f'{rid}.{w}.{ext}')
            if os.path.exists(p):
                rel.append(os.path.relpath(p, HUB))
    chat = os.path.join(HUB, 'core', 'agents', 'gemchat', 'req', f't-{rid}.md')
    if os.path.exists(chat):
        rel.append(os.path.relpath(chat, HUB))
    g = lambda *a: subprocess.run(['git', *a], cwd=HUB, capture_output=True, text=True)
    g('add', '--', *rel)
    if g('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com',
         'commit', '-q', '-m', f'CLI 바로 부르기 결과 {rid}', '--', *rel).returncode:
        print('커밋할 것 없음')
        return
    for _ in range(4):
        if g('pull', '-q', '--rebase', '--autostash', 'origin', 'main').returncode == 0 and g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
            print('결과 올림')
            return
        time.sleep(4)
    print('올리기 실패 — 손으로 git push')


def arg(name, d=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else d


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'check':
        h = have()
        print(' · '.join(f'{w} {"있음" if v else "없음"}' for w, v in h.items()))
        return 0 if all(h.values()) else (1 if any(h.values()) else 2)
    if cmd == 'left':
        cli = _mods()[0]
        ws = cli.neon_windows()
        no = cli.neon_blocked(ws)
        print(no or ('네온: ' + ' · '.join(f"{w['name']} {w['left_pct']:g}% 남음" for w in ws) if ws else '네온: 남은 한도를 읽지 못함'))
        return 3 if no else 0
    if cmd != 'ask':
        print(__doc__)
        return 1
    who = [w for w in (arg('--to') or 'gpt,gemini').replace(' ', '').split(',') if w in WHO]
    rid = arg('--id') or f'{now():%Y%m%d-%H%M%S}-cli'
    pf = arg('--prompt-file')
    prompt = open(pf, encoding='utf-8').read() if pf else sys.stdin.buffer.read().decode('utf-8', 'replace')   # 윈도우 기본 인코딩으로 읽지 않게(12/20 PC 시험)
    if not prompt.strip() or not who:
        print('지시문(--prompt-file 또는 표준 입력)과 --to gpt|gemini 필요')
        return 1
    h = have()
    miss = [w for w in who if not h[w]]
    if len(miss) == len(who):
        print(NO_CLI.format(miss='·'.join({'gpt': 'codex', 'gemini': 'agy'}[w] for w in miss), args='core/agents/cli_now.py ' + ' '.join(sys.argv[1:])))
        return 2
    req = {'id': rid, 'to': who, 'rules': arg('--rules', 'review'), 'want': arg('--want', 'json'), 'timeout_min': int(arg('--timeout', '15')),
           'title': arg('--title') or f'CLI 바로 부르기 {rid}', 'prompt': prompt, 'kind': arg('--kind'), 'job': arg('--job')}
    if arg('--model'):
        req['model'] = arg('--model')       # GPT 쪽 모델(예 gpt-6.3-astra)
    if arg('--gmodel'):
        req['gmodel'] = arg('--gmodel')
    req = {k: v for k, v in req.items() if v is not None}
    t = time.time()
    msgs = run(req, who, push='--push' in sys.argv)
    bad = [w for w in who if w not in msgs or msgs[w] == 'no-cli' or str(msgs[w]).startswith('기록 실패') or os.path.exists(os.path.join(OUT, f'{rid}.{w}.err.json'))]
    for w, m in msgs.items():
        print(f'{w}: {m}' + (' (실패 — .err.json)' if w in bad else ''))
    if 'gemini' in bad:
        p = _mods()[0].to_chat(rid, prompt, msgs.get('gemini'))
        print(f'네온이 답하지 못했습니다. 다시 부르지 말고 석스님 크롬의 gemini.google.com 새 대화나 제미나이 앱에 이 글을 그대로 붙여 넣고 답을 받으세요: {p}\n'
              '답을 받은 뒤 gemini.google.com/usage 의 두 칸(현재, 주간)을 보고 python3 core/runner/ai_usage.py told --who neon-chat --window 5시간 --used <쓴 %> --reset <시각> 과 --window 주간 을 적으세요(안티그래비티와 한도가 따로입니다).'
              + (f'\n채팅 통로에도 넘겼습니다(일감 t-{rid}). 지메일이 있으면 [제미나이깨움] t-{rid} 메일을 석스님 주소로 한 통 보내면 빨라집니다.' if '--push' in sys.argv else ''))
    if miss:
        print(NO_CLI.format(miss='·'.join({'gpt': 'codex', 'gemini': 'agy'}[w] for w in miss), args='core/agents/cli_now.py ' + ' '.join(sys.argv[1:])))
    print(f'{time.time() - t:.0f}초')
    return 3 if bad else 0   # 3 = 한쪽이라도 실패


if __name__ == '__main__':
    sys.exit(main())
