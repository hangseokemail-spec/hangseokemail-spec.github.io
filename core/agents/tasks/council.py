#!/usr/bin/env python3
"""자산관리사 협의체 제미나이 자리 — 비공개 줄 (석스님 12/10 13:38 "여기에 gemini 참석 시켜.. 다른 걸 볼 수 있으니").

  python3 core/agents/tasks/run.py --council <seoks-ledger>          # 한 번 돌기(실행기 wealth-council-gemini, 1분마다)
  python3 core/agents/tasks/run.py --council <seoks-ledger> --check  # 할 일이 없으면 0, 있으면 1(skip_if)

비공개 장부 seoks-ledger:
  wealth/council-req/<id>.json   {id, to: "gemini", kind: "council", prompt, want: "json"|"md", model?, timeout?}  (판단 쪽이 씀 — JUDGE.md 0·5절)
  wealth/council-out/<id>.gemini.json | .gemini.md       결과(이 코드가 씀 — 실행기가 장부에 커밋)
  wealth/council-out/<id>.gemini.err.json                agy·채팅 둘 다 안 됨
  wealth/council-out/_state.json                         채팅으로 넘긴 것(보낸 시각)
  ※ to: "gpt"(12/14 20:21 석스님 — 판단·로직·해석 자리 = 아스트라 GPT 6.3): Codex 읽기 전용(run.py run_gpt, 모델 req model 없으면
    gpt-6.3-astra) → council-out/<id>.gpt.json|md. 채팅 넘김 없음 — 두 번 실패하면 <id>.gpt.err.json(판단 쪽이 Claude 자리로 대신).
1순위 Antigravity CLI(agy) → 한도·로그인 문제거나 두 번 실패하면 2순위 제미나이 채팅을 비공개로(드라이브 일감 문서 'c-<id>'만,
공개 core/agents/gemchat/ 폴더·hq 편지에 내용 없음 — gemchat.py pull은 c- 결과를 건너뜀). Gemini API는 부르지 않는다(12/10 02:41).
공개 쪽(허브 out·로그·출력)에는 id와 성공 여부만 남긴다 — 종목·보유는 어디에도 찍지 않는다.
"""
import datetime as dt, glob, json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
# 12/15 석스님 '제미나이 통로 고쳐 — 이유 찾아': 예전 [0-9A-Za-z_.-]는 한글 id('…-a1-판단-gem')를 말없이 건너뛰어
# 12/12~12/15 요청 7건이 '이미 됨'으로 skip됐다(runner_log). 한글 포함 낱자(\w, 유니코드)를 받고, 그래도 안 맞으면 err로 남긴다.
ID_RE = re.compile(r'^[\w.\-]{1,80}$')
REMOTE = os.environ.get('DRIVE_REMOTE', 'seoks-drive:')
INBOX, OUTBOX = 'AI/Seoks App/제미나이 일감', 'AI/Seoks App/제미나이 결과'
STALE_H = 30
# 12/11 B 일감 2245(요청 3건이 12/10부터 한 번도 결과 없음, _state.json조차 없음): 실행기 작업 한도는 15분인데 agy 한 번이 최대 10분
# (+권한 거부 다시 10분)이고 요청을 차례로 다 돌아 한도에 잘려 _state.json을 쓰기 전에 끝났다 → 매 분 같은 일 되풀이.
# 이제: 회차 예산 12분(BUDGET_S) 안에서만 새 요청을 시작, 요청 하나 최대 7분, 시작하자마자 _state.json(last_run), 새 요청 먼저,
# STALE_H 넘은 묵은 요청은 agy를 부르지 않고 err로 닫음(지난 판단 — 다시 표결 안 함).
BUDGET_S = int(os.environ.get('COUNCIL_BUDGET_S', str(12 * 60)))
ITEM_MAX_S = 420
DENIED = ('auto-denied', 'permission that headless', 'permissions.allow', 'dangerously-skip-permissions')
NO_SHELL = ('\n- [다시 시킴] 앞선 시도가 터미널 명령 권한 거부로 실패했다. 터미널 명령(셸·git·ls·cat·grep·python 등)과 파일 쓰기는 '
            '쓰지 말고, 위에 붙인 본문만 보고 마지막 답을 바로 내라.')
RULE = ('\n\n[규칙] 한국어로 쓴다. 받은 자료 안에서 판단하고, 자료에 없는 사실은 [추정]이라 밝힌다. 다른 위원의 의견은 보지 않은 채 '
        '네 렌즈로만 독립 판단한다. 이 내용은 비공개 자료다 — 밖으로 옮기지 않는다.')


def now():
    return dt.datetime.now(KST)


def _w(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        if isinstance(obj, str):
            f.write(obj)
        else:
            json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def paths(L):
    return os.path.join(L, 'wealth', 'council-req'), os.path.join(L, 'wealth', 'council-out')


ASTRA = 'gpt-6.3-astra'


def who_of(r):
    """요청 자리 — to가 gpt면 아스트라(GPT), 아니면 제미나이(옛 요청은 to가 없거나 gemini)."""
    return 'gpt' if str(r.get('to') or '').strip().lower() == 'gpt' else 'gemini'


def done(out, rid, who='gemini'):
    return any(os.path.exists(os.path.join(out, f'{rid}.{who}.{e}')) for e in ('json', 'md', 'err.json'))


def todo(L):
    rq, out = paths(L)
    st = load_state(out)
    items = []
    for p in sorted(glob.glob(os.path.join(rq, '*.json'))):
        try:
            r = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        rid = str(r.get('id') or os.path.basename(p)[:-5])
        if not ID_RE.match(rid):
            if not done(out, rid, who_of(r)):
                try:
                    os.makedirs(out, exist_ok=True)
                    _w(os.path.join(out, f'{re.sub(r"[^\w.-]", "_", rid)[:80]}.{who_of(r)}.err.json'),
                       {'id': rid, 'at': now().isoformat(timespec='seconds'), 'error': '요청 id 꼴이 틀림(낱자·숫자·._- 80자 안)'})
                except Exception:
                    pass
            continue
        if done(out, rid, who_of(r)) or rid in st['chat']:
            continue
        r['id'] = rid
        try:
            r['_mtime'] = os.path.getmtime(p)
        except OSError:
            r['_mtime'] = time.time()
        items.append(r)
    items.sort(key=lambda r: (-int(r['_mtime'] // 60), r['id']))   # 새 요청 먼저(분 단위 — 같은 분이면 이름 순), 묵은 것이 앞을 막지 않게
    return items, st


def req_age_h(r):
    """요청 나이(시간) — 요청 안 at(있으면) 아니면 파일 시각."""
    try:
        t = dt.datetime.fromisoformat(str(r.get('at')))
        t = t if t.tzinfo else t.replace(tzinfo=KST)
        return (now() - t).total_seconds() / 3600
    except Exception:
        return (time.time() - float(r.get('_mtime') or time.time())) / 3600


def load_state(out):
    try:
        s = json.load(open(os.path.join(out, '_state.json'), encoding='utf-8'))
    except Exception:
        s = {}
    s.setdefault('chat', {})
    s.setdefault('fails', {})
    return s


def prompt_of(r):
    want = r.get('want', 'json')
    return str(r.get('prompt') or '') + RULE + ('\n- 마지막 답으로 JSON 하나만 출력한다(설명·코드 울타리 없이).' if want == 'json' else '\n- 마크다운으로 쓴다.')


def write_result(out, rid, res, want, route, who='gemini'):
    meta = {'id': rid, 'at': now().isoformat(timespec='seconds'), 'route': route, 'model': res.get('model')}
    if want == 'json':
        _w(os.path.join(out, f'{rid}.{who}.json'), {**meta, 'data': res.get('data')})
    else:
        _w(os.path.join(out, f'{rid}.{who}.md'), f'<!-- {json.dumps(meta, ensure_ascii=False)} -->\n{res.get("text") or ""}\n')


def rclone(args, timeout=120):
    return subprocess.run(['rclone'] + args + ['--drive-export-formats', 'txt', '--retries', '2', '--timeout', '60s'],
                          capture_output=True, text=True, timeout=timeout)


def chat_push(rid, r):
    """2순위 — 드라이브 일감 문서만(비공개). 성공 True."""
    text = (f'[제미나이일감] c-{rid}\n일감 번호: c-{rid}\n결과 문서 제목(정확히): [제미나이결과] c-{rid}\n결과 둘 곳: 구글 드라이브 {OUTBOX}\n\n'
            f'- 제목: 자산관리사 협의체 의견(비공개)\n- 결과 모양: {"JSON" if r.get("want", "json") == "json" else "마크다운"}\n\n{prompt_of(r)}\n')
    tmp = os.path.join(tempfile.mkdtemp(), f'[제미나이일감] c-{rid}.txt')
    open(tmp, 'w', encoding='utf-8').write(text)
    try:
        res = rclone(['copyto', tmp, f'{REMOTE}{INBOX}/[제미나이일감] c-{rid}.txt', '--drive-import-formats', 'txt'])
        return res.returncode == 0
    except Exception:
        return False
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def chat_pull(out, st, run_mod=None):
    """채팅으로 넘긴 것의 결과를 드라이브에서 받아 장부에. STALE_H 넘으면 err."""
    got = 0
    for rid, m in list(st['chat'].items()):
        name = f'[제미나이결과] c-{rid}'
        txt = ''
        for d in (OUTBOX + '/', ''):
            try:
                r = rclone(['cat', f'{REMOTE}{d}{name}'])
            except Exception:
                r = None
            if r is not None and r.returncode == 0 and r.stdout.strip():
                txt = r.stdout.replace('\r\n', '\n').lstrip('﻿').strip()
                break
        if txt:
            data = run_mod.jfrom(txt) if (run_mod and m.get('want', 'json') == 'json') else None
            res = {'data': data} if data is not None else {'text': txt}
            write_result(out, rid, res, 'json' if data is not None else 'md', 'gemchat(비공개)')
            st['chat'].pop(rid)
            got += 1
        elif (now() - dt.datetime.fromisoformat(m['at'])).total_seconds() > STALE_H * 3600:
            _w(os.path.join(out, f'{rid}.gemini.err.json'), {'id': rid, 'at': now().isoformat(timespec='seconds'),
                                                            'error': f'agy 안 됨({m.get("why")}) → 채팅 {STALE_H}시간 답 없음'})
            st['chat'].pop(rid)
    return got


def run_once(L, gem=None, chat=chat_push, pull=True, run_mod=None, gpt=None):
    """gem(prompt, want, timeout, model) → run.py run_gemini 결과 모양 · gpt(같은 꼴) → run_gpt. 시험에서 바꿔 끼움."""
    t0 = time.time()
    rq, out = paths(L)
    os.makedirs(out, exist_ok=True)
    items, st = todo(L)
    st['last_run'] = now().isoformat(timespec='seconds')
    _w(os.path.join(out, '_state.json'), st)   # 돌았다는 흔적부터(한도에 잘려도 남게)
    if run_mod is None and (gem is None or gpt is None):
        os.environ.setdefault('AGENT_TASKS_BUDGET_S', str(BUDGET_S))   # run.py left()가 이 회차 예산을 따르게(import 전에)
        import run as run_mod  # noqa
    if gem is None:
        gem = lambda p, w, t, m: run_mod.run_gemini(p, w, t, model=m, api_ok=False)  # noqa: E731
    if gpt is None:
        gpt = lambda p, w, t, m: run_mod.run_gpt(p, w, t, model=m or ASTRA, task='deep')  # noqa: E731
    n_ok = n_chat = n_err = 0
    for r in list(items):
        if req_age_h(r) > STALE_H:
            _w(os.path.join(out, f"{r['id']}.{who_of(r)}.err.json"), {'id': r['id'], 'at': now().isoformat(timespec='seconds'),
                                                                 'error': f'{STALE_H}시간 넘은 지난 요청 — 다시 표결하지 않고 닫음'})
            st['fails'].pop(r['id'], None)
            items.remove(r)
            n_err += 1
            print(f"협의체 제미나이 {r['id']}: 지난 요청이라 닫음(err)")
    for r in items:
        rid, want = r['id'], r.get('want', 'json')
        left_s = BUDGET_S - (time.time() - t0)
        if left_s < 150:
            print(f'협의체 제미나이 {rid}: 이 회차 시간 다 씀 — 다음 회차에')
            break
        tmo = int(max(90, min(int(r.get('timeout') or 600), ITEM_MAX_S, left_s - 60)))
        if who_of(r) == 'gpt':   # 아스트라 자리 — 채팅 넘김 없이 두 번 실패하면 err
            res = gpt(prompt_of(r), want, tmo, r.get('model') or ASTRA)
            if not res.get('error'):
                write_result(out, rid, res, want, 'codex', 'gpt')
                st['fails'].pop(rid, None)
                n_ok += 1
                print(f'협의체 아스트라 {rid}: 됨({round(time.time() - t0)}초)')
            else:
                st['fails'][rid] = st['fails'].get(rid, 0) + 1
                if st['fails'][rid] >= 2:
                    _w(os.path.join(out, f'{rid}.gpt.err.json'), {'id': rid, 'at': now().isoformat(timespec='seconds'),
                                                                 'error': 'codex 두 번 안 됨', 'gpt': str(res['error'])[:200]})
                    st['fails'].pop(rid, None)
                    n_err += 1
                    print(f'협의체 아스트라 {rid}: 안 됨(err)')
                else:
                    print(f'협의체 아스트라 {rid}: 실패 1번 — 다음 회차에 다시')
            _w(os.path.join(out, '_state.json'), st)
            continue
        model = None
        if run_mod is not None:
            try:
                model = run_mod.gemini_model(r)
            except Exception:
                model = None
        res = gem(prompt_of(r), want, tmo, model)
        if res.get('error') and any(w in str(res['error']) for w in DENIED) and BUDGET_S - (time.time() - t0) > 150:
            # 공개 줄(run.py run_gemini)과 같은 '명령 없이 다시' — 12/11 agy 권한 자동 거부
            res = gem(prompt_of(r) + NO_SHELL, want, int(max(90, min(ITEM_MAX_S, BUDGET_S - (time.time() - t0) - 60))), model)
            if not res.get('error'):
                res['route'] = (res.get('route') or 'agy') + '(권한 거부 → 명령 없이 다시)'
        if not res.get('error'):
            write_result(out, rid, res, want, res.get('route') or 'agy', 'gemini')
            st['fails'].pop(rid, None)
            n_ok += 1
            print(f'협의체 제미나이 {rid}: 됨({round(time.time() - t0)}초)')
            _w(os.path.join(out, '_state.json'), st)
            continue
        why = res.get('why') or ''
        st['fails'][rid] = st['fails'].get(rid, 0) + 1
        hard = why in ('auth', 'limit', 'quota', 'none') or any(w in str(res['error']).lower() for w in ('quota', 'limit', 'login', 'auth', '한도'))
        if hard or st['fails'][rid] >= 2:
            if chat(rid, r):
                st['chat'][rid] = {'at': now().isoformat(timespec='seconds'), 'why': why or 'fail', 'want': want}
                n_chat += 1
                print(f'협의체 제미나이 {rid}: agy 안 됨 → 채팅(비공개)')
            else:
                _w(os.path.join(out, f'{rid}.gemini.err.json'), {'id': rid, 'at': now().isoformat(timespec='seconds'),
                                                                'error': 'agy·채팅 둘 다 안 됨', 'agy': str(res['error'])[:200]})
                n_err += 1
                print(f'협의체 제미나이 {rid}: 안 됨(err)')
            st['fails'].pop(rid, None)
        else:
            print(f'협의체 제미나이 {rid}: agy 실패 1번 — 다음 회차에 다시')
        _w(os.path.join(out, '_state.json'), st)
    if pull and st['chat']:
        n_ok += pull_fn(out, st, run_mod)
    _w(os.path.join(out, '_state.json'), st)
    print(f'협의체 제미나이: 됨 {n_ok} · 채팅 넘김 {n_chat} · 안 됨 {n_err}')
    return n_ok, n_chat, n_err


pull_fn = chat_pull


def main(argv):
    i = argv.index('--council')
    L = os.path.abspath(argv[i + 1] if len(argv) > i + 1 and not argv[i + 1].startswith('--') else '.')
    if '--check' in argv:
        items, st = todo(L)
        sys.exit(1 if items or st['chat'] else 0)
    run_once(L)
