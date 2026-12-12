#!/usr/bin/env python3
"""뮤즈 우편함 sync — 허브 ↔ 비공개 agent-post (서버 작업 agent-post-sync 2분마다, 주문 O-hq-뮤즈통로 ②, 12/12 B 실행기).

  python3 core/agents/muse/sync.py run      # 할 일 하기
  python3 core/agents/muse/sync.py --check  # 할 일 없으면 0(실행기 skip_if), 있으면 1

- 우편함: 깃허브 비공개 hangseokemail-spec/agent-post(석스님이 만들고 뮤즈에는 이 저장소만 연결). 서버 git 자격(git-cred)으로 받음 —
  토큰은 코드·로그에 쓰지 않는다. 저장소가 없거나 권한이 없으면 state.json post='missing'으로 적고 조용히 끝(하루 한 번 hq 편지).
- 보내기: 허브 core/agents/muse/req/*.md 중 아직 안 보낸 것 → agent-post muse/req/ (커밋·푸시). state.json sent[id]=시각,
  wake_pending에 id — 지메일 연결 세션이 `[뮤즈깨움] <id>` 메일을 보내고 지움(core/agents/GMAIL_RULES.md).
- 받기: agent-post muse/out/*.md 중 허브에 없는 것 → 허브 core/agents/muse/out/ + core/signal/hq/inbox/<시각>-muse-결과.md(번호·한 줄)
  + core/agents/agent_eval.jsonl(who muse, minutes = 보냄→받음, verdict는 전략실이 나중에).
- 막힘: 보낸 지 30시간 지나도 결과가 없으면 hq 편지 <시각>-muse-막힘.md 한 번.
- 처음 한 번: agent-post에 muse/req·muse/out·README.md가 없으면 만든다(주문 ①).
표준 라이브러리만."""
import datetime as dt, glob, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
REQ, OUT = os.path.join(HERE, 'req'), os.path.join(HERE, 'out')
STATE = os.path.join(HERE, 'state.json')
EVAL = os.path.join(ROOT, 'core', 'agents', 'agent_eval.jsonl')
HQ = os.path.join(ROOT, 'core', 'signal', 'hq', 'inbox')
URL = os.environ.get('AGENT_POST_URL', 'https://github.com/hangseokemail-spec/agent-post.git')
CLONE = os.path.join(os.environ.get('RUNNER_CACHE') or os.path.join(ROOT, '..'), 'agent-post')
STUCK_H = 30
IDENT = ['-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com']
README = """# agent-post — 바깥 에이전트 우편함 (비공개)

- `muse/req/<id>.md` 일감(서버가 넣음) → 뮤즈가 읽고 `muse/out/<id>.md`에 결과를 커밋한다(같은 id, 마크다운).
- 결과 맨 위 한 줄에 한 줄 요약. 출처(이름·날짜·주소)를 끝에. 매수·매도 권유·보유 종목·키·비밀번호는 쓰지 않는다.
- 일감 파일은 고치지 않는다. 다른 폴더는 만들지 않는다.
"""


def now():
    return dt.datetime.now(KST)


def g(*a, cwd=None, t=120):
    try:
        r = subprocess.run(['git', *a], cwd=cwd or CLONE, capture_output=True, text=True, timeout=t,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
        return r.returncode, (r.stdout or '') + (r.stderr or '')
    except Exception as e:
        return 1, type(e).__name__


def load():
    try:
        return json.load(open(STATE, encoding='utf-8'))
    except Exception:
        return {'post': None, 'sent': {}, 'got': {}, 'stuck': [], 'wake_pending': []}


def save(st):
    json.dump(st, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def ids(d):
    return sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(d, '*.md')))


def remote_head():
    rc, o = g('ls-remote', URL, 'HEAD', cwd=ROOT, t=40)
    return o.split()[0] if rc == 0 and o.strip() else None


def ensure_clone():
    if os.path.isdir(os.path.join(CLONE, '.git')):
        rc, _ = g('pull', '--rebase', '-q')
        return rc == 0
    os.makedirs(os.path.dirname(CLONE), exist_ok=True)
    rc, o = g('clone', '-q', URL, CLONE, cwd=ROOT, t=120)
    return rc == 0


def letter(name, body):
    os.makedirs(HQ, exist_ok=True)
    p = os.path.join(HQ, f'{now():%Y%m%d-%H%M}-{name}.md')
    open(p, 'w', encoding='utf-8').write(body)
    return p


def first_line(p):
    for l in open(p, encoding='utf-8', errors='replace'):
        l = l.strip().lstrip('#').strip()
        if l and not l.startswith('<!--'):
            return l[:120]
    return '(빈 결과)'


def check():
    st = load()
    if any(i not in st.get('sent', {}) for i in ids(REQ)) and st.get('post') != 'missing':
        return 1
    if st.get('post') == 'missing':  # 없을 때는 6시간마다만 다시 봄
        last = st.get('checked')
        if not last or (now() - dt.datetime.fromisoformat(last)).total_seconds() > 6 * 3600:
            return 1
        return 0
    h = remote_head()
    if h and h != st.get('post_head'):
        return 1
    for i, t in st.get('sent', {}).items():
        if i not in st.get('got', {}) and i not in st.get('stuck', []) and (now() - dt.datetime.fromisoformat(t)).total_seconds() > STUCK_H * 3600:
            return 1
    return 0


def run():
    st = load()
    st.setdefault('sent', {}); st.setdefault('got', {}); st.setdefault('stuck', []); st.setdefault('wake_pending', [])
    st['checked'] = now().isoformat(timespec='seconds')
    if not ensure_clone():
        first = st.get('post') != 'missing'
        st['post'] = 'missing'
        save(st)
        if first:
            letter('muse-우편함없음', "보낸 곳: 서버(agent-post-sync)\n받는 곳: hq\n급함: 다음 정기\n종류: 막힘\n\n"
                   "# 뮤즈 우편함 저장소에 닿지 못함\n- hangseokemail-spec/agent-post가 없거나 서버 깃허브 토큰 범위 밖.\n"
                   "## 막힌 것과 대안\n- 석스님 손: 깃허브에 비공개 저장소 agent-post 만들기 → 서버 토큰(GITHUB_TOKEN) 저장소 목록에 더하기. "
                   "그 사이 깊은 조사(research)는 지금처럼 제미나이 채팅 통로로(run.py는 post가 ok일 때만 뮤즈로 보냄).\n")
        print('agent-post 못 받음 — missing')
        return 0
    st['post'] = 'ok'
    changed = False
    for sub in ('muse/req', 'muse/out'):
        d = os.path.join(CLONE, sub)
        if not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, '.keep'), 'w').close()
            changed = True
    if not os.path.exists(os.path.join(CLONE, 'README.md')):
        open(os.path.join(CLONE, 'README.md'), 'w', encoding='utf-8').write(README)
        changed = True
    new = [i for i in ids(REQ) if i not in st['sent']]
    for i in new:
        shutil.copy(os.path.join(REQ, i + '.md'), os.path.join(CLONE, 'muse', 'req', i + '.md'))
        st['sent'][i] = now().isoformat(timespec='seconds')
        st['wake_pending'].append(i)
        changed = True
    if changed:
        g('add', '-A')
        g(*IDENT, 'commit', '-qm', f'뮤즈 일감 {len(new)}장 {now():%m/%d %H:%M}(서버 agent-post-sync)' if new else '우편함 폴더·README(서버)')
        for _ in range(3):
            if g('push', '-q')[0] == 0:
                break
            g('pull', '--rebase', '-q')
    os.makedirs(OUT, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(CLONE, 'muse', 'out', '*.md'))):
        i = os.path.splitext(os.path.basename(p))[0]
        if i in st['got']:
            continue
        shutil.copy(p, os.path.join(OUT, i + '.md'))
        st['got'][i] = now().isoformat(timespec='seconds')
        mins = None
        if i in st['sent']:
            mins = round((now() - dt.datetime.fromisoformat(st['sent'][i])).total_seconds() / 60, 1)
        line = first_line(p)
        letter('muse-결과', f"보낸 곳: 뮤즈(agent-post-sync)\n받는 곳: hq\n급함: 다음 정기\n종류: 결과\n\n# 뮤즈 결과 {i}\n- 한 줄: {line}\n"
               f"- 파일: core/agents/muse/out/{i}.md\n- 걸린 분(보냄→받음): {mins if mins is not None else '모름'}\n\n## 막힌 것과 대안\n없음\n")
        with open(EVAL, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'at': now().isoformat(timespec='minutes'), 'id': i, 'who': 'muse', 'minutes': mins, 'verdict': None,
                                'note': '서버 sync 자동 — 채택·부분·버림은 전략실이 채움'}, ensure_ascii=False) + '\n')
    for i, t in st['sent'].items():
        if i not in st['got'] and i not in st['stuck'] and (now() - dt.datetime.fromisoformat(t)).total_seconds() > STUCK_H * 3600:
            st['stuck'].append(i)
            letter('muse-막힘', f"보낸 곳: 서버(agent-post-sync)\n받는 곳: hq\n급함: 다음 정기\n종류: 막힘\n\n# 뮤즈 일감 {i} — {STUCK_H}시간 결과 없음\n"
                   f"- 보냄 {t}. 깨움 메일이 갔는지(state.json wake_pending), 뮤즈 무료 한도 확인.\n## 막힌 것과 대안\n"
                   "- 같은 일감을 제미나이 채팅 통로(core/agents/gemchat/req/)로 다시 보냄 — 제 안: A\n")
    g('fetch', '-q')
    st['post_head'] = (g('rev-parse', 'HEAD')[1] or '').strip()[:40]
    save(st)
    print(f'보냄 {len(new)} · 받음 합계 {len(st["got"])} · 막힘 {len(st["stuck"])} · 깨움 대기 {st["wake_pending"]}')
    return 0


if __name__ == '__main__':
    if '--check' in sys.argv:
        sys.exit(check())
    sys.exit(run())
