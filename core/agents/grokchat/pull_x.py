#!/usr/bin/env python3
"""그록 밤사이 X 수집 받기·확인 — 서버 작업 grok-x-pull(매일 05:40·06:10·06:40, 할 일 없으면 skip_if). 주문 O-hq-그록활용 ①⑤(12/12 B 실행기).

  python3 core/agents/grokchat/pull_x.py run [--date 20261215]
  python3 core/agents/grokchat/pull_x.py --check   # 오늘 것을 이미 받았으면 0(건너뜀), 아니면 1

- 그록 예약 작업(ROLES.md ①, 매일 05:20)이 드라이브 `AI/Seoks App/에이전트 일감`에 `[그록X] <YYYYMMDD>` 문서를 둔다 → rclone(seoks-drive:)으로
  텍스트를 받아 허브 core/agents/grokchat/x/<YYYYMMDD>.md(원문)·.json(확인 결과).
- 확인(쓰기 전 규칙): 본문의 x.com 게시물 주소 중 무작위 2개를 X 공개 oEmbed(publish.twitter.com)로 열어 ① 게시물이 있는지 ② 계정이
  본문에 적힌 @이름과 같은지. 둘 다 맞아야 `use: true` — 하나라도 틀리면 그날 그록 재료는 쓰지 않는다(`use: false`·까닭).
- 숫자는 쓰지 않는다(브리프는 풀·원출처만). 이 파일은 핫이슈 '시장 반응' 근거 후보·출근 대화 '어젯밤 X 반응'·석코노미 주간 재료.
- 성적: core/agents/agent_eval.jsonl 한 줄(who grok — 제때(05:50 전 수정)·확인 2/2·항목 수). 06:40에도 없으면 '안 옴' 한 줄.
- 넘김(12/19 전략실 '총동원·넘김', routing x_collect·handoff_rule grok→gpt→muse): 06:40에도 [그록X]가 없으면 같은 질문을
  GPT 일감(core/agents/tasks/req/grok-x-<날짜>-gpt.json, kind research)으로 바로 내고, 07:20까지 GPT 답이 없으면 뮤즈 일감
  (core/agents/muse/req/m-grok-x-<날짜>.md). 받은 답은 그록X 자리 그대로(x/<날짜>.md·.json, source 칸에 누가 했는지) — 같은 확인 규칙.
  10:00까지 아무도 없으면 그날은 닫는다(final). 성적은 who gpt·muse로 따로.
- rclone 목록 실패(12/18)는 우리 쪽 읽기 실패 — 세 번까지 20초 쉬고 다시. 그래도 실패면 '안 옴'이 아니라 '읽기 실패'로 적고 넘김은 같게.
표준 라이브러리 + rclone. 토큰은 출력하지 않는다. 공개 저장소 — 보유·비중은 그록 글에도 없다(수집 주제만)."""
import datetime as dt, json, os, random, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
XDIR = os.path.join(HERE, 'x')
EVAL = os.path.join(ROOT, 'core', 'agents', 'agent_eval.jsonl')
REMOTE = os.environ.get('DRIVE_REMOTE', 'seoks-drive:')
FOLDER_ID = '1Bc5WYJvtJviCJR1OHexROVjJMArrElZf'  # AI/Seoks App/에이전트 일감 (ROLES.md)
RC = ['--drive-export-formats', 'txt', '--drive-root-folder-id', FOLDER_ID, '--low-level-retries', '5', '--retries', '2',
      '--timeout', '60s', '--contimeout', '20s', '--tpslimit', '4']
A = sys.argv[1:]
LAST_TRY = '06:40'
MUSE_AT = '07:20'   # GPT 답이 이때까지 없으면 뮤즈
CLOSE_AT = '10:00'  # 이때까지 아무도 없으면 그날 닫음
TASK_REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
TASK_OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
MUSE_REQ = os.path.join(ROOT, 'core', 'agents', 'muse', 'req')
MUSE_OUT = os.path.join(ROOT, 'core', 'agents', 'muse', 'out')
ASK = ('지난 24시간 X(트위터)에서 아래 주제의 업계 반응을 모은다: AI 빅테크·AI 인프라, 반도체(메모리·HBM·파운드리·장비), 사이버보안, '
       '그날 미국 시장을 이끈 업종, 매크로·지정학(연준·관세·수출통제). 애널리스트·업계 종사자·공급망·기자 계정 위주로, 홍보·밈·익명 소문은 뺀다.\n'
       '가장 중요한 10개를 고른다. 항목마다: [주제] 한 줄 요지 · 왜 중요한가 한 줄 · 계정(@이름)·날짜·게시물 주소(https://x.com/<계정>/status/<번호>) · '
       '반응 크기(대략). **게시물 주소를 실제로 열어 확인하지 못한 것은 넣지 않는다**(주소가 없거나 지어낸 주소면 그날 결과 전체를 버림).\n'
       "맨 끝에 '시장 온도' 한 줄: 환희/낙관/중립/불안/공포 중 하나와 근거 게시물 2개 주소.\n"
       '한국어 마크다운. 매수·매도 권유 금지. 모르는 것은 모른다고 쓴다.')


def now():
    return dt.datetime.now(KST)


def day():
    return A[A.index('--date') + 1] if '--date' in A else now().strftime('%Y%m%d')


def rclone(args, t=120):
    return subprocess.run(['rclone'] + args + RC, capture_output=True, text=True, timeout=t)


def find_doc(d):
    for i in range(3):  # 12/18 '목록 실패'는 우리 쪽 — 드라이브 잠깐 끊김·속도 제한이면 다시 하면 됨
        try:
            r = rclone(['lsjson', REMOTE, '--files-only', '--no-mimetype'])
        except subprocess.TimeoutExpired:
            r = None
        if r is not None and r.returncode == 0:
            break
        if i < 2:
            time.sleep(20)
    else:
        return None, 'rclone 목록 실패(읽기 실패 — 그록 탓 아님)'
    rows = [x for x in json.loads(r.stdout or '[]') if re.match(r'^\[그록X\]\s*' + d + r'(\D|$)', x.get('Name', ''))]
    if not rows:
        return None, '없음'
    rows.sort(key=lambda x: x.get('ModTime', ''))
    return rows[-1], None


def oembed(url):
    q = 'https://publish.twitter.com/oembed?' + urllib.parse.urlencode({'url': url, 'omit_script': '1'})
    try:
        with urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': 'seoks-grok-check/1'}), timeout=20) as r:
            j = json.loads(r.read().decode('utf-8', 'replace'))
        m = re.search(r'(?:twitter|x)\.com/([A-Za-z0-9_]+)', j.get('author_url') or '')
        return {'ok': True, 'handle': (m.group(1) if m else '').lower()}
    except urllib.error.HTTPError as e:
        return {'ok': False, 'why': f'HTTP {e.code}'}
    except Exception as e:
        return {'ok': False, 'why': type(e).__name__}


def verify(txt):
    urls = list(dict.fromkeys(re.findall(r'https?://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]+)/status/(\d+)', txt)))
    if len(urls) < 2:
        return {'use': False, 'why': f'게시물 주소 {len(urls)}개(2개 미만)', 'checked': []}
    pick = random.sample(urls, 2)
    checked = []
    for handle, sid in pick:
        u = f'https://x.com/{handle}/status/{sid}'
        o = oembed(u)
        # 본문에 '@이름'으로 적힌 계정이 주소의 계정과 같은가 — 주소 앞뒤 200자 안의 @이름
        i = txt.find(sid)
        near = txt[max(0, i - 200): i + 50].lower()
        cited = set(re.findall(r'@([a-z0-9_]{2,15})', near))
        ok = o.get('ok') and o.get('handle') == handle.lower() and (not cited or handle.lower() in cited)
        checked.append({'url': u, 'exists': o.get('ok'), 'author': o.get('handle'), 'cited': sorted(cited)[:3], 'ok': bool(ok), 'why': o.get('why')})
    bad = [c for c in checked if not c['ok']]
    return {'use': not bad, 'why': None if not bad else '확인 실패: ' + '; '.join(f"{c['url']} ({'계정 다름' if c['exists'] else (c.get('why') or '없음')})" for c in bad),
            'checked': checked}


def evalrow(d, row):
    with open(EVAL, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict({'at': now().isoformat(timespec='minutes'), 'id': f'grok-x-{d}', 'who': 'grok'}, **row), ensure_ascii=False) + '\n')


def hm():
    return now().strftime('%H:%M')


def load_j(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def check():
    d = day()
    j = load_j(os.path.join(XDIR, d + '.json'))
    if j is None:
        return 1
    if j.get('handoff') and not j['handoff'].get('final'):
        return 1  # 넘긴 쪽 답을 기다리는 중
    return 0


def gpt_id(d):
    return f'grok-x-{d}-gpt'


def give_gpt(d):
    os.makedirs(TASK_REQ, exist_ok=True)
    p = os.path.join(TASK_REQ, gpt_id(d) + '.json')
    if not os.path.exists(p):
        json.dump({'id': gpt_id(d), 'to': 'gpt', 'kind': 'research', 'morning': True, 'rules': 'work', 'want': 'md', 'timeout_min': 30,
                   'title': f'밤사이 X 업계 반응 {d}(그록X 대신)', 'from': '서버 grok-x-pull 넘김(grok→gpt)',
                   'prompt': ASK}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return gpt_id(d)


def give_muse(d):
    os.makedirs(MUSE_REQ, exist_ok=True)
    mid = f'm-grok-x-{d}'
    p = os.path.join(MUSE_REQ, mid + '.md')
    if not os.path.exists(p):
        open(p, 'w', encoding='utf-8').write(
            f"# 밤사이 X 업계 반응 {d} — 뮤즈 {mid}\n- 제목: 밤사이 X 업계 반응 {d}(그록·GPT 대신)\n- 급함: 오늘 안\n"
            f"- 마감: {d[:4]}-{d[4:6]}-{d[6:]} 10:00 KST\n- 깊이: 보통(X 게시물을 직접 열어 확인)\n- 결과 모양: 마크다운\n"
            f"- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호\n\n## 할 일\n{ASK}\n")
    return mid


def handoff_got(d, j):
    """넘긴 쪽 결과 파일 → (누가, 글, 걸린 분) 또는 None."""
    h = j['handoff']
    import glob
    # GPT 답, 또는 run.py 자동 넘김(gpt→gemini 등)이 낸 같은 일감의 다른 쪽 답(<id>.<쪽>.md · <id>-to-<쪽>.<쪽>.md)
    cands = [(os.path.basename(p).rsplit('.', 2)[-2], p) for p in sorted(glob.glob(os.path.join(TASK_OUT, gpt_id(d) + '*.md')))
             if '.err.' not in p]
    if h.get('muse'):
        cands.append(('muse', os.path.join(MUSE_OUT, f'm-grok-x-{d}.md')))
    for who, p in cands:
        if os.path.exists(p):
            txt = open(p, encoding='utf-8').read()
            txt = re.sub(r'^<!--.*?-->\s*', '', txt, flags=re.S).strip()
            t0 = h.get('gpt_at') if who == 'gpt' else h.get('muse_at')
            mins = round((now() - dt.datetime.fromisoformat(t0)).total_seconds() / 60) if t0 else None
            return who, txt, mins
    return None


def run_handoff(d, jp, j):
    import importlib.util as iu
    spec = iu.spec_from_file_location('handoff', os.path.join(ROOT, 'core', 'agents', 'handoff.py'))
    H = iu.module_from_spec(spec); spec.loader.exec_module(H)
    h = j['handoff']
    got = handoff_got(d, j)
    if got:
        who, txt, mins = got
        open(os.path.join(XDIR, d + '.md'), 'w', encoding='utf-8').write(
            f"<!-- [그록X 대신] {d} · {who}가 함(넘김 grok→{who}) · 받음 {now().isoformat(timespec='minutes')} -->\n{txt}\n")
        v = verify(txt)
        items = len(re.findall(r'https?://(?:www\.)?(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+', txt))
        temp = next((l.strip() for l in txt.splitlines() if '시장 온도' in l), None)
        j.update({'got': True, 'source': who, 'items_with_url': items, 'temperature': temp, 'on_time': hm() <= '07:30', **v})
        h['final'] = True; h['done_by'] = who
        json.dump(j, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        H.eval_row(who, f'grok-x-{d}', '채택' if v['use'] else '버림', mins,
                   f"그록X 대신(넘김 grok→{who}) · 게시물 주소 {items}개 · 무작위 2개 확인 {sum(c['ok'] for c in v['checked'])}/2"
                   + (f" · {v['why']}" if v.get('why') else ''))
        print('넘김 결과 받음:', who, 'use', v['use'])
        return 0
    if not h.get('muse') and hm() >= MUSE_AT:
        h['muse'] = give_muse(d); h['muse_at'] = now().isoformat(timespec='seconds')
        h.setdefault('log', []).append(f'넘김: gpt→muse 까닭 {MUSE_AT}까지 GPT 답 없음')
        H.eval_row('gpt', gpt_id(d), '안 옴', None, f'{MUSE_AT}까지 답 없음 — 넘김 gpt→muse')
    elif hm() >= CLOSE_AT:
        h['final'] = True
        h.setdefault('log', []).append(f'{CLOSE_AT}까지 아무도 없음 — 그날 닫음')
        H.eval_row('muse', f'm-grok-x-{d}', '안 옴', None, f'{CLOSE_AT}까지 답 없음 — 그날 X 재료 없음')
    json.dump(j, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('넘김 기다리는 중:', json.dumps(h, ensure_ascii=False)[:300])
    return 0


def run():
    d = day()
    os.makedirs(XDIR, exist_ok=True)
    jp = os.path.join(XDIR, d + '.json')
    j = load_j(jp)
    if j is not None:
        if j.get('handoff') and not j['handoff'].get('final'):
            return run_handoff(d, jp, j)
        print('이미 받음', d)
        return 0
    doc, why = find_doc(d)
    if not doc:
        if hm() >= LAST_TRY:
            rid = give_gpt(d)  # 넘김: 같은 질문을 사슬 다음 줄(GPT)에 바로 — 사람에게 묻지 않음
            json.dump({'day': d, 'got': False, 'use': False, 'why': f'[그록X] {d} {why} ({LAST_TRY}까지)',
                       'handoff': {'gpt': rid, 'gpt_at': now().isoformat(timespec='seconds'), 'log': [f'넘김: grok→gpt 까닭 {why}']}},
                      open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            evalrow(d, {'minutes': None, 'verdict': '안 옴' if '읽기 실패' not in why else '보류',
                        'note': f'[그록X] {d} {why} — {LAST_TRY}까지 없음 · 넘김 grok→gpt({rid})'})
        print('그록X 없음:', d, why)
        return 0
    r = rclone(['cat', REMOTE + doc['Name']])
    if r.returncode != 0:
        print('받기 실패 — 다음 회차에')
        return 0
    txt = r.stdout.replace('\r\n', '\n').lstrip('﻿').strip()
    open(os.path.join(XDIR, d + '.md'), 'w', encoding='utf-8').write(f"<!-- [그록X] {d} · 드라이브 수정 {doc.get('ModTime', '')} · 받음 {now().isoformat(timespec='minutes')} -->\n{txt}\n")
    v = verify(txt)
    mod = doc.get('ModTime', '')
    try:
        mt = dt.datetime.fromisoformat(mod.replace('Z', '+00:00')).astimezone(KST)
        on_time = mt.strftime('%Y%m%d') == d and mt.strftime('%H:%M') <= '05:50'
    except Exception:
        mt, on_time = None, None
    temp = next((l.strip() for l in txt.splitlines() if '시장 온도' in l), None)
    items = len(re.findall(r'https?://(?:www\.)?(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+', txt))
    out = {'day': d, 'got': True, 'doc': doc['Name'], 'modified': mt.isoformat(timespec='minutes') if mt else mod, 'on_time': on_time,
           'items_with_url': items, 'temperature': temp, **v}
    json.dump(out, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    evalrow(d, {'minutes': None, 'verdict': '확인 통과' if v['use'] else '쓰지 않음', 'on_time': on_time,
                'note': f"게시물 주소 {items}개 · 무작위 2개 확인 {sum(c['ok'] for c in v['checked'])}/2" + (f" · {v['why']}" if v.get('why') else '')})
    print(json.dumps({k: out[k] for k in ('day', 'use', 'on_time', 'items_with_url', 'why')}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    if '--check' in A:
        sys.exit(check())
    sys.exit(run())
