#!/usr/bin/env python3
"""AI 작업실 명령 다리(workroom-order) — 화면 명령 칸 → 비공개 장부 지시서 → 대장 깨움 → 텔레그램 방에 '받음' 한 줄.

석스님 12/18 06:27 "내가 붙여넣기 하고 이런건 말이 안되고..거기 글로 치면 바로 연락이 닿아야지" · "대장은 프로젝트마다 정하면 좋겠어".

  python3 order_bridge.py idle --data /srv/seoks/state/radar-data --state <state>          할 일 없으면 0(실행기 skip_if)
  python3 order_bridge.py run  --data /srv/seoks/state/radar-data --state <state> --ledger . --hub <허브> [--dry]

흐름(토큰 0, 표준 라이브러리만):
  ① 레이더 API(qa_api → core/workroom/order_api.py)가 자료 폴더 workroom/orders/in/<id>.json에 둔 명령(잠금 쿠키 확인 끝난 것)
  ② 비공개 seoks-ledger dispatch/hq/<YYYYMMDD-HHMM>-workroom-명령-<id>.md 지시서(받는 이 = 그 프로젝트 대장) → 커밋·푸시
  ③ 신호 수신기(A 듀엣)를 union-listen과 같은 길(SIG_TOKEN_hq, core/dispatch/dispatch.py)로 깨움 — 대장이 A 듀엣이 아니면
     수신기가 그 대장의 깨우는 길(workroom/roster.json wake)로 넘긴다. 1분 간격·하루 30번. 발행 보호 창(화~토 04:20~08:45)에도 바로 깨움(석스님 12/18 09:29 "작업실 명령은 늘 바로").
  ④ 텔레그램 「연합 작전 중계」 방에 봇으로 '받음 · 작업실 명령 → 대장' 한 줄(석스님이 어디서든 확인).
  ⑤ 명령 기록을 workroom/orders/done/으로 옮기며 상태(전달·깨움·08:45 뒤)를 적음 → 화면 GET /api/workroom/orders가 보여 줌.
명령 글은 비공개 장부·수신기·석스님 텔레그램 방에만. 공개 허브·커밋 메시지·출력에는 쓰지 않는다(id·건수만).
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
GAP_S = 60
DAY_CAP = 30
MAX_TRY = 5


def now():
    return dt.datetime.now(KST)


def load(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def odir(a, sub):
    d = os.path.join(a.data, 'workroom', 'orders', sub)
    os.makedirs(d, exist_ok=True)
    return d


def roster(hub):
    r = load(os.path.join(hub, 'workroom', 'roster.json'), {})
    return {m['id']: m for m in r.get('members', [])}


def git(args, cwd, check=True):
    r = subprocess.run(['git'] + args, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError('git ' + ' '.join(args[:2]) + ' 실패: ' + (r.stderr or '').strip()[:200])
    return r


def push(ledger, n):
    git(['add', '-A', '--', 'dispatch/hq'], ledger)
    if git(['diff', '--cached', '--quiet'], ledger, check=False).returncode == 0:
        return False
    git(['commit', '-q', '-m', f'작업실 명령 {n}건 {now():%Y-%m-%d %H:%M}(서버 workroom-order)'], ledger)
    for i in range(4):
        if git(['pull', '-q', '--rebase', 'origin', 'main'], ledger, check=False).returncode == 0 and \
                git(['push', '-q', 'origin', 'HEAD:main'], ledger, check=False).returncode == 0:
            return True
        git(['rebase', '--abort'], ledger, check=False)
        time.sleep(5 * (i + 1))
    raise RuntimeError('seoks-ledger 올리기 4번 실패')


def letter(o, R):
    lead = R.get(o.get('lead') or 'lead') or {}
    lname = o.get('lead_name') or lead.get('name') or o.get('lead') or '대장 듀엣'
    at = dt.datetime.fromisoformat(o['at'])
    proj = o.get('project') or '(새 일 — 프로젝트 이름은 대장이 정함)'
    self_lead = (o.get('lead') or 'lead') == 'lead'
    name = f'{at:%Y%m%d-%H%M}-workroom-명령-{o["id"]}.md'
    txt = f"""출처: AI 작업실 화면 명령 칸(seoks.app/workroom — 잠금 쿠키로 석스님 기기 확인) #{o['id']}
# 석스님 작업실 명령 — {proj} ({at:%m/%d %H:%M})

- 받는 곳: hq
- 급함: 즉시
- 보낸 이: 석스님 (AI 작업실 화면 — 비밀번호로 잠금 풀린 기기에서만 보낼 수 있음)
- 보낸 곳: workroom
- 프로젝트: {proj}
- 이 프로젝트 대장: {lname} (id {o.get('lead') or 'lead'} · {lead.get('acct', '')} · 깨우는 길: {lead.get('wake', '')})
- 마감: 받는 즉시
- 할 일: {'대장(A 듀엣)이 직접 맡는다 — 아래 명령을 쪼개 구성원에게 나누고(작업실 설계: 대장은 쪼개기·종합 2번, 배정·배달은 서버 코드), 연합 모임 장부 대화 탭에 "석스님(작업실)" 줄로 남긴다.' if self_lead else (f'이 프로젝트 대장은 {lname}다. 서버 배정 다리(core/workroom/assign.py)가 {lname}에게 쪼개기 일감을 이미 보냈고, {lname}의 "배정:" 줄을 읽어 동료에게 바로 나눈다. 신호 수신기는 기록만 하고 넘기지 않는다.' if (o.get('lead') or 'lead') in ('astra', 'gem', 'muse', 'grok') and os.environ.get('WORKROOM_ROUTE') == 'public' else '') + f'이 프로젝트 대장은 {lname}다. 신호 수신기(A 듀엣)는 직접 풀지 말고 아래 명령을 {lname}에게 그 깨우는 길({lead.get("wake", "")})로 바로 넘긴다(연합 모임 장부 대화 탭에 "석스님(작업실) → {lname}" 줄, 초인종 안내서 8절 · B 쪽이면 seoks-ledger command/b-duet/inbox/ · GPT·제미나이면 허브 tasks/req는 공개라 명령 글 대신 비공개 장부 경로만 적음). {lname}가 쪼개기·배정·종합을 맡는다. 배정은 연합 모임 장부 대화 탭에 종류 "배정", 내용 "배정: <동료 이름> — <맡길 일>" 줄로 쓰면 서버가 그 동료에게 바로 보낸다.'} 결제·송금·공유 설정·삭제·남에게 메일은 하지 않고 '막힘'으로 묻는다. 끝나면 이 지시서에 `- 처리:` 줄을 더해 dispatch/hq/done/으로 git mv·푸시. 진행은 허브 core/workroom/live/<id>.json 한 줄(state·task·project·repo·files)로 남겨 작업실 화면에 보이게 한다(명령 원문은 쓰지 않음).

## 석스님 명령 (원문)
{o['text']}
"""
    return name, txt, {'title': o['text'][:60], 'lead': lname, 'project': proj}


def fire(a, st, rels, metas):
    pend = st.setdefault('pending', [])
    for r in rels:
        if r not in pend:
            pend.append(r)
    st.setdefault('metas', {}).update(metas)
    if not pend:
        return 'none'
    sys.path.insert(0, os.path.join(a.hub, 'core', 'dispatch'))
    import dispatch as D
    t = now()   # 발행 보호 창(D.in_hold)은 일부러 보지 않음 — 석스님 12/18 09:29 결정 "작업실 명령은 늘 바로"
    today = [x for x in st.get('fired', []) if x.startswith(t.strftime('%Y-%m-%d'))]
    if len(today) >= DAY_CAP:
        return 'capped'
    if st.get('fired') and (t - dt.datetime.fromisoformat(st['fired'][-1])).total_seconds() < GAP_S:
        return 'gap'
    if st.get('tries', 0) >= MAX_TRY and not rels:
        return 'gave-up'
    rid, tname = D.receiver()
    tok = D.token(tname)
    if a.dry or not tok or not rid:
        if not a.dry:
            st['tries'] = st.get('tries', 0) + 1
        return 'dry' if a.dry else ('no-token' if not tok else 'no-route')
    lines = [f'[작업실 명령] seoks-ledger dispatch/hq/ 석스님이 AI 작업실 화면 명령 칸에 쓴 명령 {len(pend)}장 — 지시서의 "이 프로젝트 대장"과 할 일 칸대로 바로 처리하세요. 다른 지시서는 건드리지 않습니다.']
    for r in pend:
        m = st['metas'].get(r, {})
        lines.append(f'· seoks-ledger {r} — 프로젝트 {m.get("project", "")} · 대장 {m.get("lead", "")} · 요지 {m.get("title", "")}')
    code, d = 0, {}
    for wait in (0, 5, 15):
        time.sleep(wait)
        code, d = D.fire(rid, tok, '\n'.join(lines)[:60000])
        if code and code < 500:
            break
    if 200 <= code < 300:
        st['fired'] = (st.get('fired', []) + [t.isoformat(timespec='seconds')])[-80:]
        for r in pend:
            st['metas'].pop(r, None)
        st['pending'], st['tries'] = [], 0
        return 'fired'
    st['tries'] = st.get('tries', 0) + 1
    st['last_code'] = code
    return 'failed'


STATE_WORD = {'fired': '맡을 AI에게 바로 전했어요. 곧 시작해요.', 'gap': '몇 분 안에 맡을 AI에게 전할게요.',
              'deferred': '지금은 아침 신문을 만드는 시간(화~토 04:20~08:45)이라 08:45가 지나면 전할게요.',
              'capped': '오늘 바로 전할 수 있는 횟수를 다 썼어요. 말씀은 적어 두었고, 다음 정기 확인 때 처리해요.', 'dry': '시험이에요.', 'none': '전했어요.'}


def ack(a, orders, how):
    sys.path.insert(0, os.path.join(a.hub, 'core', 'notify'))
    try:
        import union_relay as UR
        chat = load(os.path.join(a.state, 'union_relay.json'), {}).get('chat_id')
        if not chat:
            return 'no-chat'
        lines = [f'받음 · {now():%H:%M} · 작업실에서 시키신 일 {len(orders)}건을 받았어요.']
        for o in orders:
            lines.append(f'· {o.get("project") or "새 일"}: {o["text"][:80]}\n  맡는 AI: {o.get("lead_name") or o.get("lead")}')
        lines.append(STATE_WORD.get(how, '지금은 전하지 못했어요. 말씀은 적어 두었고 다시 전해 볼게요.'))
        r = UR.send(chat, '\n'.join(lines))
        return 'ok' if r.get('ok') else 'fail'
    except Exception as e:  # noqa: BLE001
        return 'err ' + type(e).__name__


def open_orders(a):
    """대장에게 전한 지 48시간 안이고 아직 '처리'를 못 본 명령 — [(파일, 기록)]."""
    out = []
    for f in sorted(glob.glob(os.path.join(odir(a, 'done'), '*.json')))[-40:]:
        o = load(f, None)
        if o and o.get('ledger') and not o.get('done_at'):
            try:
                if (now() - dt.datetime.fromisoformat(o['at'])).total_seconds() < 48 * 3600:
                    out.append((f, o))
            except (KeyError, ValueError):
                pass
    return out


def close_orders(a):
    """장부 지시서에 '처리:' 줄이 붙었거나 done/으로 옮겨졌으면 명령 기록에 끝난 때·한 줄을 적음 → 작업실 '지시 흐름'의 결과(12/20)."""
    n = 0
    for f, o in open_orders(a):
        base = os.path.basename(o['ledger'])
        for q in (os.path.join(a.ledger, 'dispatch', 'hq', 'done', base), os.path.join(a.ledger, o['ledger'])):
            if not os.path.exists(q):
                continue
            m = re.search(r'^(?:-\s*)?처리:\s*(.+)$', open(q, encoding='utf-8').read().split('## 석스님 명령')[0], re.M)   # 할 일 칸의 `- 처리:` 설명은 줄 머리가 아니라 안 걸림
            if m or '/done/' in q:
                o.update({'done_at': now().isoformat(timespec='seconds'), 'done': (m.group(1) if m else '지시서 끝남')[:200], 'state': '끝'})
                save(f, o)
                n += 1
            break
    return n


def cmd_idle(a):
    st = load(os.path.join(a.state, 'workroom_order.json'), {})
    if st.get('pending') and st.get('tries', 0) < MAX_TRY:
        return 1
    try:   # 10분마다 한 번은 전한 명령이 끝났는지 장부를 봄
        old = (now() - dt.datetime.fromisoformat(st['last_run'])).total_seconds() > 600
    except (KeyError, ValueError):
        old = True
    if old and open_orders(a):
        return 1
    return 1 if glob.glob(os.path.join(odir(a, 'in'), '*.json')) else 0


def cmd_run(a):
    sp = os.path.join(a.state, 'workroom_order.json')
    st = load(sp, {})
    R = roster(a.hub)
    files = sorted(glob.glob(os.path.join(odir(a, 'in'), '*.json')))
    orders, rels, metas = [], [], {}
    if files:
        os.makedirs(os.path.join(a.ledger, 'dispatch', 'hq'), exist_ok=True)
    for f in files:
        o = load(f, None)
        if not o or not o.get('text'):
            os.replace(f, os.path.join(odir(a, 'bad'), os.path.basename(f)))
            continue
        if (o.get('lead') or 'lead') in ('astra', 'gem', 'muse', 'grok') and not a.dry:   # 12/18 일감 통로 대장 — 서버 배정 다리(assign.py)가 바로 쪼개기 일감을
            save(os.path.join(a.data, 'workroom', 'lead_q', os.path.basename(f)), o)
        name, txt, meta = letter(o, R)
        rel = f'dispatch/hq/{name}'
        if not os.path.exists(os.path.join(a.ledger, rel)):
            open(os.path.join(a.ledger, rel), 'w', encoding='utf-8').write(txt)
        rels.append(rel)
        metas[rel] = meta
        orders.append((f, o, rel))
    pushed = False
    if rels and not a.dry:
        pushed = push(a.ledger, len(rels))
    how = fire(a, st, rels, metas)
    if orders and not a.dry:
        ackr = ack(a, [o for _, o, _ in orders], how)
    else:
        ackr = ''
    for f, o, rel in orders:
        o.update({'state': STATE_WORD.get(how, '전달(깨우기 다시 시도)'), 'sent_at': now().isoformat(timespec='seconds'), 'ledger': rel})
        if not a.dry:
            save(os.path.join(odir(a, 'done'), os.path.basename(f)), o)
            os.remove(f)
    closed = 0 if a.dry else close_orders(a)
    # 앞서 미뤄 둔 명령이 이번에 깨워졌으면 done 기록도 고침
    if how == 'fired' and not orders:
        for f in sorted(glob.glob(os.path.join(odir(a, 'done'), '*.json')))[-20:]:
            o = load(f, None)
            if o and o.get('state', '').startswith(('08:45', '곧', '전달(')):
                o['state'] = '대장 깨움'
                save(f, o)
    st['last_run'] = now().isoformat(timespec='seconds')
    save(sp, st)
    status = {'at': st['last_run'], 'job': 'workroom-order', 'taken': len(orders), 'closed': closed, 'pushed': pushed, 'fire': how,
              'ack': ackr, 'pending': len(st.get('pending', []))}
    if a.out:
        save(os.path.join(a.ledger, a.out), status)
    print(json.dumps(status, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['idle', 'run'])
    ap.add_argument('--data', required=True)
    ap.add_argument('--state', required=True)
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=os.path.join(HERE, '..', '..'))
    ap.add_argument('--out')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    return {'idle': cmd_idle, 'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
