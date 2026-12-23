#!/usr/bin/env python3
"""AI 작업실 배정 다리 — 대장이 누구든 '배정' 줄을 읽어 동료에게 실제로 일을 보낸다 (2026-12-18).

석스님 12/18 10:02 "내가 뮤즈를 대장으로 정했어.. 그럼 뮤즈가 알아서 다른 친구들에게 롤을 정해서 일을 맡길 수 있다는 말이 맞지?"
→ 대장은 쪼개기만 하고(배정 줄), 보내기는 서버 코드가 한다(작업실 설계: 대장은 쪼개기·종합 2번, 배정·배달은 서버).

  python3 core/workroom/assign.py idle --data <radar-data>                    할 일이 없으면 0(실행기 skip_if)
  python3 core/workroom/assign.py run  --data <radar-data> --hub . --state <실행기 state>

들어오는 것(자료 폴더 workroom/ — 잠금 뒤, 공개 아님):
  lead_q/<명령id>.json   명령 다리(order_bridge)가 넣음 — 대장이 아스트라·네온·뮤즈·그록이면 그 대장에게 '쪼개기' 일감을 바로 보냄
  assign_in/<키>.json    연합 장부 대화 탭의 종류 '배정' 줄(union_relay가 넣음) — 듀엣·클로드·피클 같은 대장이 쓴 배정
허브에서 읽는 것: core/agents/tasks/out/wr-*-lead.*, core/agents/muse/out/m-wr-*-lead.md — 대장이 낸 쪼개기 답
배정 줄 모양(한 줄에 하나):  배정: <이름> — <맡길 일>      (이름 = 아스트라·네온·뮤즈·그록·피클·Dot·Vooy·A 듀엣·B 듀엣·클로드 A·클로드 B)
보내는 길(ROUTE — 기본 private, 석스님 결정 전까지 공개 저장소에 명령 글을 쓰지 않음):
  private: 아스트라·네온·뮤즈·그록 몫 → 비공개 seoks-ledger dispatch/hq/<시각>-workroom-배정-<명령id>.md 한 장
           → 명령 다리(workroom-order)의 깨우기 줄(state workroom_order.json pending)에 얹어 신호 수신기(A 듀엣)가 깸
           → 수신기가 공개해도 되는 말로 다듬어 허브 일감 통로 req에 넣음(대장이 뮤즈 등이면 쪼개기 일감도 같은 길)
  public : 허브 core/agents/tasks/req/wr-<명령id>-<n>-<id>.json에 바로(agent-tasks가 1~2분 안에) — 석스님이 고르면 WORKROOM_ROUTE=public
  나머지(피클·Dot·Vooy·듀엣·클로드) → 텔레그램 「연합 작전 중계」 방(비공개 방)에 '@이름 [작업실 배정] …'
"""
import argparse, datetime as dt, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
TASK_TO = {'astra': 'gpt', 'gem': 'gemini', 'muse': 'muse', 'grok': 'grok'}
ALIAS = {'아스트라': 'astra', 'astra': 'astra', 'gpt': 'astra', '네온': 'gem', '제미나이': 'gem', 'gemini': 'gem', 'gem': 'gem',
         '뮤즈': 'muse', 'muse': 'muse', '그록': 'grok', '그록봇': 'grok', 'grok': 'grok', '피클': 'pickle', 'pickle': 'pickle',
         'dot': 'dot', '닷': 'dot', 'vooy': 'vooy', '부이': 'vooy', 'a듀엣': 'lead', '대장듀엣': 'lead', '듀엣a': 'lead', 'lead': 'lead',
         'b듀엣': 'bd', '듀엣b': 'bd', 'bd': 'bd', '클로드a': 'ca', 'ca': 'ca', '클로드b': 'cb', 'cb': 'cb'}
TG_TAG = {'pickle': '피클', 'dot': 'Dot', 'vooy': 'Vooy', 'lead': 'A듀엣', 'bd': 'B듀엣', 'ca': '클로드A', 'cb': '클로드B'}
LINE = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?배정(?:\*\*)?\s*[:：]\s*([^—\-:|]+?)\s*(?:—|-|:|\|)\s*(.+?)\s*$', re.M)
SECRET = re.compile(r'(sk-[A-Za-z0-9_-]{8,}|github_pat_\w+|AKIA[0-9A-Z]{12,}|(?:비밀번호|password|암호)\s*[:=]\s*\S+)', re.I)
MAX_PER_ORDER = 8
ROUTE = os.environ.get('WORKROOM_ROUTE', 'private')


def now():
    return dt.datetime.now(KST)


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def mask(t):
    return SECRET.sub('[가림]', str(t or ''))


def wdir(a, *p):
    return os.path.join(a.data, 'workroom', *p)


def roster(hub):
    r = load(os.path.join(hub, 'workroom', 'roster.json'), {}) or {}
    return {m['id']: m for m in r.get('members', [])}


def who_of(name):
    return ALIAS.get(re.sub(r'[\s@*`]+', '', name or '').lower())


def lead_prompt(q, R):
    team = '\n'.join(f"- {m.get('name')} ({m.get('acct', '')}) — {m.get('note') or m.get('role') or ''}".rstrip(' —')
                     for i, m in R.items() if i != q.get('lead'))
    return (f"너는 석스님 AI 연합 작업실의 이 프로젝트 대장이다(프로젝트: {q.get('project') or '새 일'}).\n"
            f"석스님 명령:\n{mask(q.get('text'))}\n\n"
            "할 일: 이 명령을 동료들에게 나눠 맡길 계획을 세운다. 네가 직접 할 몫도 배정 줄로 적는다.\n"
            f"동료 명단:\n{team}\n\n"
            "출력(마크다운): 첫 줄에 한 줄 계획, 그다음 동료마다 한 줄씩 정확히 이 모양으로 적는다 —\n"
            "배정: <동료 이름> — <맡길 일, 그 동료가 혼자 읽고 바로 할 수 있게 구체적으로>\n"
            f"배정 줄은 {MAX_PER_ORDER}줄 이하. 서버가 이 줄을 읽어 각 동료에게 바로 보낸다. 끝에 '종합: <결과를 모아 누가 어떻게 마무리할지>' 한 줄.")


def member_prompt(o, lead_name, task):
    return (f"석스님 AI 연합 작업실 — 프로젝트 「{o.get('project') or '새 일'}」 대장 {lead_name}가 너에게 맡긴 일이다.\n\n"
            f"맡은 일:\n{mask(task)}\n\n석스님 원래 명령(참고):\n{mask(o.get('text'))}\n\n"
            "결과는 한국어 마크다운으로, 바로 쓸 수 있게 낸다. 모르는 것은 [추정]으로 표시한다.")


def write_req(a, rid, to, title, prompt, extra=None):
    p = os.path.join(a.hub, 'core', 'agents', 'tasks', 'req', rid + '.json')
    if os.path.exists(p):
        return False
    req = {'id': rid, 'to': to, 'rules': 'work', 'want': 'md', 'title': title[:80], 'prompt': prompt, 'from': 'AI 작업실',
           'timeout_min': 40}
    req.update(extra or {})
    save(p, req)
    return True


def private_letter(a, o, lead_name, items, lead_task=None):
    """비공개 장부 지시서 한 장 + 명령 다리 깨우기 줄에 얹기. items = [(id, 이름, 일)]."""
    if not a.ledger:
        return None
    t = now()
    name = f"{t:%Y%m%d-%H%M%S}-workroom-{'쪼개기' if lead_task else '배정'}-{o.get('id', 'x')}.md"
    rel = 'dispatch/hq/' + name
    body = [f"# 작업실 배정 — {o.get('project') or '새 일'} · 대장 {lead_name}", '',
            '- 보낸 곳: AI 작업실 배정 다리(서버 core/workroom/assign.py)', '- 받는 곳: 신호 수신기(A 듀엣)', '- 급함: 즉시',
            '- 할 일: 아래 일을 각 동료의 허브 일감 통로(core/agents/tasks/req/<id>.json, to 칸 그대로)에 한 장씩 넣는다. 허브는 공개라 '
            '석스님 명령 원문·개인 정보는 빼고 할 일만 쓴다. id는 wr-<명령id>-<번호>-<동료>(대장 쪼개기는 wr-<명령id>-lead — 서버가 그 답의 "배정:" 줄을 다시 읽음). '
            '끝나면 `- 처리:` 줄을 더해 dispatch/hq/done/으로 git mv.', '', '## 석스님 명령(비공개)', mask(o.get('text')), '']
    if lead_task:
        body += ['## 대장 쪼개기 일감', f"- 대장 {lead_name}(to {TASK_TO.get(o.get('lead'), '?')}) id wr-{o.get('id')}-lead", '', lead_task, '']
    if items:
        body += ['## 배정'] + [f"- wr-{o.get('id')}-{n}-{who} · to {TASK_TO[who]} · {nm}: {mask(task)}" for n, (who, nm, task) in enumerate(items, 1)]
    p = os.path.join(a.ledger, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write('\n'.join(body) + '\n')
    sp = os.path.join(a.state, 'workroom_order.json')
    st = load(sp, {}) or {}
    if rel not in st.setdefault('pending', []):
        st['pending'].append(rel)
    st.setdefault('metas', {})[rel] = {'title': '배정 ' + str(len(items)) + '건' + (' + 대장 쪼개기' if lead_task else ''),
                                       'lead': lead_name, 'project': o.get('project') or ''}
    if not a.dry:
        save(sp, st)
    return rel


def tg(a, text):
    try:
        sys.path.insert(0, os.path.join(a.hub, 'core', 'notify'))
        import union_relay
        st = load(os.path.join(a.state, 'union_relay.json'), {}) or {}
        if not st.get('chat_id') or not os.environ.get('TELEGRAM_BOT_TOKEN'):
            return False
        return bool(union_relay.send(st['chat_id'], text).get('ok'))
    except Exception:  # noqa: BLE001
        return False


def beat(a, who, kind, text):
    p = wdir(a, 'now', 'say-' + who + '.json')
    save(p, {'who': who, 'phase': 'say', 'key': 'wr-' + now().strftime('%H%M%S'), 'at': now().isoformat(timespec='seconds'),
             'kind': kind, 'to': '', 'text': text[:600]})


def replies(a):
    """(명령id, 대장 답 글) — 허브 일감 통로·뮤즈 우편함에서 wr-<id>-lead 답."""
    out = []
    for f in glob.glob(os.path.join(a.hub, 'core', 'agents', 'tasks', 'out', 'wr-*-lead.*')):
        if '.err.' in f:
            continue
        oid = re.match(r'wr-(.+)-lead\.', os.path.basename(f)).group(1)
        if f.endswith('.json'):
            d = load(f, {}) or {}
            txt = d.get('result') or d.get('answer') or ''
            txt = txt if isinstance(txt, str) else json.dumps(txt, ensure_ascii=False)
        else:
            txt = open(f, encoding='utf-8').read()
        out.append((oid, txt, f))
    for f in glob.glob(os.path.join(a.hub, 'core', 'agents', 'muse', 'out', 'm-wr-*-lead.md')):
        oid = re.match(r'm-wr-(.+)-lead\.md', os.path.basename(f)).group(1)
        out.append((oid, open(f, encoding='utf-8').read(), f))
    for f in glob.glob(wdir(a, 'assign_in', '*.json')):
        d = load(f, {}) or {}
        out.append((d.get('oid') or 'tab-' + os.path.basename(f)[:-5], d.get('text') or '', f))
    return out


def order_of(a, oid):
    for sub in ('done', 'in'):
        o = load(wdir(a, 'orders', sub, oid + '.json'), None)
        if o:
            return o
    return {'id': oid, 'text': '', 'project': ''}


def pending(a):
    st = load(wdir(a, 'assign_state.json'), {}) or {}
    q = glob.glob(wdir(a, 'lead_q', '*.json'))
    r = [x for x in replies(a) if x[2] not in st.get('read', [])]
    return st, q, r


def cmd_idle(a):
    _, q, r = pending(a)
    print(f'대장 일감 {len(q)} · 새 답 {len(r)}')
    return 1 if (q or r) else 0


def cmd_run(a):
    st, q, r = pending(a)
    R = roster(a.hub)
    log = []
    # 1) 대장이 일감 통로 동료면 '쪼개기' 일감을 바로
    for f in q:
        o = load(f, {}) or {}
        lead = o.get('lead')
        if lead in TASK_TO and ROUTE == 'public':
            rid = f"wr-{o['id']}-lead"
            if write_req(a, rid, TASK_TO[lead], f"작업실 대장 쪼개기 — {o.get('project') or '새 일'}", lead_prompt(o, R)):
                beat(a, lead, '시작', '대장 — 석스님 명령 쪼개는 중: ' + mask(o.get('text'))[:200])
                log.append(f'대장 {lead} 쪼개기 일감 {rid}')
        elif lead in TASK_TO:
            ln = (R.get(lead) or {}).get('name') or lead
            rel = private_letter(a, o, ln, [], lead_task=lead_prompt(o, R))
            beat(a, lead, '배정', '대장 — 석스님 명령이 곧 옴(수신기가 넘김): ' + mask(o.get('text'))[:200])
            log.append(f'대장 {lead} 쪼개기 → 비공개 지시서 {rel}')
        os.remove(f)
    # 2) 대장 답의 배정 줄 → 동료에게
    read = set(st.get('read', []))
    for oid, txt, src in r:
        o = order_of(a, oid)
        lead_name = (R.get(o.get('lead') or 'lead') or {}).get('name') or o.get('lead_name') or '대장'
        tg_lines, priv = [], []
        for n, (name, task) in enumerate(LINE.findall(txt or '')[:MAX_PER_ORDER], 1):
            who = who_of(name)
            if not who:
                log.append(f'모르는 이름 {name}')
                continue
            if who in TASK_TO and ROUTE != 'public':
                priv.append((n, (who, name, task)))
                beat(a, who, '배정', f'{lead_name}가 맡김(수신기가 넘기는 중) — {mask(task)[:300]}')
            elif who in TASK_TO:
                rid = f'wr-{oid}-{n}-{who}'
                if write_req(a, rid, TASK_TO[who], f"작업실 배정 — {task[:50]}", member_prompt(o, lead_name, task)):
                    beat(a, who, '배정', f'{lead_name}가 맡김 — {mask(task)[:300]}')
                    log.append(f'{who} ← {rid}')
            else:
                tg_lines.append(f"@{TG_TAG.get(who, who)} {mask(task)[:500]}")
                beat(a, who, '배정', f'{lead_name}가 맡김 — {mask(task)[:300]}')
        if priv:
            rel = private_letter(a, o, lead_name, [x for _, x in priv])
            log.append(f'일감 통로 몫 {len(priv)}건 → 비공개 지시서 {rel}')
        if tg_lines and not a.dry:
            ok = tg(a, f"AI들이 하는 일 · 나눠 맡기기\n{lead_name}가 석스님이 시키신 「{o.get('project') or '새 일'}」을 이렇게 나눠 맡겼어요.\n" + '\n'.join(tg_lines))
            log.append(f"텔레그램 배정 {len(tg_lines)}줄 {'보냄' if ok else '못 보냄'}")
        read.add(src)
    st['read'] = sorted(read)[-2000:]
    st['last_run'] = now().isoformat(timespec='seconds')
    if not a.dry:
        save(wdir(a, 'assign_state.json'), st)
    print(json.dumps({'at': st['last_run'], 'log': log}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['idle', 'run'])
    ap.add_argument('--data', default='/srv/seoks/state/radar-data')
    ap.add_argument('--hub', default=os.path.join(HERE, '..', '..'))
    ap.add_argument('--state', default='')
    ap.add_argument('--ledger', default='')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    a.hub = os.path.abspath(a.hub)
    sys.exit({'idle': cmd_idle, 'run': cmd_run}[a.cmd](a))


if __name__ == '__main__':
    main()
