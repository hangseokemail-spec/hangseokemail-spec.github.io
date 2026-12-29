#!/usr/bin/env python3
"""연합 작전 중계 듣기 — 텔레그램 「연합 작전 중계」 방에 석스님이 쓴 말을 대장(신호 수신기)에게 바로 (2026-12-13).

석스님 12/13 09:21 "연합 작전 중계 텔레그램 방에 다른 사람이 올 일이 없어.. 거기에 내가 하는 얘기가 이 채팅방 아니여도
다른 에이전트 들에게도 바로 전달될 수 있게 조치를 해줘. 뭐 내가 거기 한 말을 대장이 받아서 장부에 기록한다거나"

  python3 union_listen.py idle --nd <news-data> --state <state>                 새 글·밀린 깨우기가 없으면 0(실행기 skip_if)
  python3 union_listen.py run  --nd <news-data> --state <state> --ledger . --hub <허브> [--dry]

흐름(2분마다, 클로드 토큰 0):
  ① 석스님 텔레그램 세션(news-data config/tg_session.enc, 읽기만)으로 방의 새 글을 본다. 방 번호는 union_relay find가 적은
     서버 state/union_relay.json의 chat_id. 처음 한 번만 대화 목록에서 그 방을 찾아 접근 값을 state/union_listen.json에 둔다.
  ② 지시로 인정하는 글 = 석스님 본인 계정이 쓴 글만:
       - 세션 기준 '내가 보낸 글'(out) — 이 세션이 석스님 계정이라 본인 글만 out이 된다.
       - 그룹이면 보낸 사람 번호가 세션 주인(석스님)과 같아야 한다.
       - 전달된 글(fwd)·봇을 거친 글(via_bot)은 지시로 다루지 않는다. 봇(중계)이 올린 글은 out이 아니라 저절로 빠진다.
     그 밖의 글은 '남의 글'로 세기만 하고 넘기지 않는다(상태 파일에 수만).
  ③ 비공개 seoks-ledger `dispatch/hq/<YYYYMMDD-HHMM>-telegram-연합방-<글번호>.md`(지시서, 석스님 말 원문 — 키·비밀번호 꼴은 가림)
     → 커밋·푸시 → 「Seoks 신호 수신기」를 drive-inbox와 같은 방법(SIG_TOKEN_hq, routes.json receiver)으로 깨움.
     수신기(= 계정 A 듀엣, 연합 기본 대장)가 장부 대화 탭에 '석스님' 줄을 덧붙이고 받는이를 초인종으로 깨운다(지시서 할 일 칸).
  ④ 방에 봇으로 '받음' 한 줄(언제 받았고 누구에게 넘겼는지). 연합 중계(union_relay)는 링크 칸이 '텔레그램 #'인 줄을 다시 올리지 않는다.
  · 상한: 수신기 깨우기는 이 작업만 따로 하루 15번·3분 간격(그 사이 온 글은 한 번에 묶음). 화~토 04:20~08:45 발행 보호 창에는
    지시서만 올려 두고 깨우기는 08:45 뒤. 깨우기 3번 실패면 멈춤 — 지시서는 장부에 남아 주문서 실행기 정기가 줍는다.
  · 12/21 석스님 "내가 텔레그램에 뭐라고 말하면 너가 받을 수 있게 … 적절한 애들 시켜서 답을 찾아오고 그걸 텔레그램에 잘 전달":
    routes.json `telegram_hq`(「텔레그램 → 통합 전략팀 창구」, 토큰 SIG_TOKEN_tg)가 있으면 수신기 대신 그 창구를 깨운다 — 발행 보호 창에도
    바로, 하루 40번·1분 간격. 창구가 답을 seoks-ledger command/union/room_out/에 쓰면 union_relay.py room이 방으로 보낸다(TELEGRAM_HQ.md).
    토큰이 없거나 부르기가 실패하면 예전처럼 수신기로.
  · 출력·기록에 토큰·세션 값은 쓰지 않는다. 석스님 말은 비공개 장부와 수신기에게만(공개 허브·커밋 메시지에는 안 씀).
"""
import hashlib, argparse, datetime as dt, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
MAX_FIRE_PER_DAY = 15
GAP_MIN = 3
MAX_FIRE_TRY = 3
MAX_TEXT = 3000
HEART_H = 6          # 새 글이 없어도 이 시간마다 상태 장부를 새로 씀(살아 있음 표시)
ERR_RETRY_MIN = 30   # 읽기 오류가 이어지면 이 간격으로 다시 기록
BOT_HEADS = re.compile(r'^(받음 · |✓ 승인|승인 적용 못 함|답 · |남은 승인|\[승인실\]|연합 작전 중계|AI들이 하는 일 · |\[(막힘|끝남)[^\]]*\] 연합 작전 중계)')   # 우리 봇이 올리는 글 머리(남의 글 수에서 뺌)
SHEET_ID = '13Hq0vwWtvsoqsFElVA7ZoOoLzJBCp65gxJd7wpnpCOQ'
SHEET_URL = f'https://docs.google.com/spreadsheets/d/{SHEET_ID}/edit'
GUIDE_URL = 'https://docs.google.com/document/d/14eVoAZuBpjGjH2GApm2CBf-RwtFzxLmyEH-64y5USq4/edit'
MEMBERS = {  # 받는이 이름표(앞의 @이름) → 장부 멤버 탭 이름
    'a듀엣': 'A 듀엣', '대장': '대장', 'a': 'A 듀엣', '전략실': 'A 듀엣', 'b듀엣': 'B 듀엣', 'b': 'B 듀엣',
    'dot': 'Dot', '닷': 'Dot', '뮤즈': '뮤즈', 'muse': '뮤즈', '피클': '피클', 'pickle': '피클',
    'vooy': 'Vooy', '부이': 'Vooy', '그록': '그록봇', '그록봇': '그록봇', 'grok': '그록봇', '전체': '전체', 'all': '전체'}


def now():
    return dt.datetime.now(KST)


def relay():
    sys.path.insert(0, HERE)
    import union_relay as R
    return R


def load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {} if d is None else d


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def scrub(t):
    """키·비밀번호 꼴만 가린다(석스님 말이라 내용은 그대로 — 장부는 비공개)."""
    R = relay()
    t = str(t or '')
    for p in R.SECRET_PATS:
        t = re.sub(p, '[가림]', t)
    return t.strip()[:MAX_TEXT]


def address(text):
    """앞머리 '#작전' '@받는이'(여럿 가능)를 읽는다. 없으면 로비·전체."""
    op, to, rest = '로비', [], text.strip()
    while True:
        m = re.match(r'^\s*([#@])([^\s,:]+)[\s,:]*', rest)
        if not m:
            break
        if m.group(1) == '#':
            op = m.group(2)
        else:
            k = m.group(2).lower().replace(' ', '')
            to.append(MEMBERS.get(k, m.group(2)))
        rest = rest[m.end():]
    return op, (to or ['전체']), rest.strip() or text.strip()


# ── 텔레그램(사용자 세션, 읽기만) ────────────────────────────────────────
async def fetch(a, st, chat_id, limit=40):
    sys.path.insert(0, os.path.join(a.nd, 'tools'))
    import tg_common
    tg_common.SESSION_PATH = os.path.join(a.nd, 'config', 'tg_session.enc')
    from telethon import TelegramClient, utils
    from telethon.sessions import StringSession
    from telethon.tl.types import InputPeerChannel, InputPeerChat, InputPeerUser, User
    api_id, api_hash = tg_common.api_credentials()
    client = TelegramClient(StringSession(tg_common.load_session()), api_id, api_hash)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise RuntimeError('텔레그램 세션 인증 안 됨')
        me = await client.get_me()
        peer = None
        pe = st.get('peer') or {}
        if pe.get('kind') == 'channel' and str(pe.get('chat_id')) == str(chat_id) and str(chat_id).startswith('-100'):
            peer = InputPeerChannel(int(pe['id']), int(pe['hash']))
        elif pe.get('kind') == 'user' and str(pe.get('chat_id')) == str(chat_id):
            peer = InputPeerUser(int(pe['id']), int(pe['hash']))
        elif pe.get('kind') == 'chat' and str(pe.get('chat_id')) == str(chat_id):
            peer = InputPeerChat(int(pe['id']))
        if peer is None:
            async for d in client.iter_dialogs(limit=400):
                if str(utils.get_peer_id(d.entity)) == str(chat_id):
                    e = d.entity
                    if isinstance(e, User):   # 봇과의 1:1 대화방(예: 석스 전략실 봇)
                        st['peer'] = {'chat_id': str(chat_id), 'kind': 'user', 'id': str(e.id), 'hash': str(e.access_hash), 'bot': bool(e.bot)}
                        peer = InputPeerUser(e.id, e.access_hash)
                    elif getattr(e, 'access_hash', None) is not None:
                        st['peer'] = {'chat_id': str(chat_id), 'kind': 'channel', 'id': str(e.id), 'hash': str(e.access_hash),
                                      'broadcast': bool(getattr(e, 'broadcast', False))}
                        peer = InputPeerChannel(e.id, e.access_hash)
                    else:
                        st['peer'] = {'chat_id': str(chat_id), 'kind': 'chat', 'id': str(e.id), 'broadcast': False}
                        peer = InputPeerChat(e.id)
                    break
        if peer is None:
            raise RuntimeError('석스님 대화 목록에 중계 방이 없음')
        msgs = await client.get_messages(peer, limit=limit, min_id=int(st.get('last_id') or 0))
        out = []
        for m in msgs:
            sender = getattr(m.from_id, 'user_id', None) if m.from_id is not None else None
            mine = bool(m.out) and (sender is None or int(sender) == int(me.id))
            out.append({'id': int(m.id), 'date': m.date.astimezone(KST).isoformat(timespec='seconds'),
                        'mine': mine, 'fwd': m.fwd_from is not None, 'via_bot': bool(getattr(m, 'via_bot_id', None)),
                        'reply_to': getattr(m, 'reply_to_msg_id', None),
                        'text': m.message or '', 'media': m.media is not None, 'post': bool(getattr(m, 'post', False))})
        out.sort(key=lambda x: x['id'])
        return out
    finally:
        await client.disconnect()


# 12/21 석스님 "두 방 다 받아" — 「연합 작전 중계」에 더해 아래 방의 석스님 글도 같은 창구로. 답은 글이 온 방으로(답 파일 첫 줄 '방: <열쇠>').
EXTRA_ROOMS = {'hq': ('석스 전략실', '전략실방')}   # 열쇠: (방 제목, 지시서 이름표)


async def find_chat(a, title):
    sys.path.insert(0, os.path.join(a.nd, 'tools'))
    import tg_common
    tg_common.SESSION_PATH = os.path.join(a.nd, 'config', 'tg_session.enc')
    from telethon import TelegramClient, utils
    from telethon.sessions import StringSession
    api_id, api_hash = tg_common.api_credentials()
    client = TelegramClient(StringSession(tg_common.load_session()), api_id, api_hash)
    await client.connect()
    try:
        best = None
        async for d in client.iter_dialogs(limit=400):
            n = (d.name or '').strip()
            if n == title:
                return str(utils.get_peer_id(d.entity)), n
            if best is None and title.replace(' ', '') in n.replace(' ', ''):
                best = (str(utils.get_peer_id(d.entity)), n)
        return best or (None, None)
    finally:
        await client.disconnect()


def extra_new(a, st):
    """덧붙인 방마다 (열쇠, 방 상태, 방 번호, 새 글). 방을 못 찾으면 그 방은 건너뜀(상태에 남김)."""
    import asyncio
    out = []
    for key, (title, _) in EXTRA_ROOMS.items():
        rst = st.setdefault('rooms', {}).setdefault(key, {})
        try:
            if not rst.get('chat_id'):
                cid, name = asyncio.run(find_chat(a, title))
                if not cid:
                    rst['err'] = f'방 「{title}」을 석스님 대화 목록에서 못 찾음'
                    continue
                rst.update({'chat_id': cid, 'title': name})
            out.append((key, rst, rst['chat_id'], asyncio.run(fetch(a, rst, rst['chat_id']))))
            rst.pop('err', None)
        except Exception as e:  # noqa: BLE001
            rst['err'] = relay().mask(str(e))[:160]
    return out


def get_new(a, st):
    import asyncio
    rs = load(os.path.join(a.state, 'union_relay.json'))
    chat_id = rs.get('chat_id')
    if not chat_id:
        raise RuntimeError('중계 방 번호 없음(union-relay-find 먼저)')
    return chat_id, asyncio.run(fetch(a, st, chat_id))


def judge(msgs, st):
    """(지시로 넘길 글, 남의 글 수). 처음 실행이면 그 전 글은 표시만 하고 넘기지 않는다."""
    first = not st.get('last_id')
    since = st.get('started_at')
    take, others = [], 0
    for m in msgs:
        if first or (since and m['date'] < since):
            continue
        if m['mine'] and not m['fwd'] and not m['via_bot'] and (m['text'].strip() or m['media']):
            take.append(m)
        elif not m['mine'] and not BOT_HEADS.match(m['text'] or ''):
            others += 1
    return take, others


# ── 승인실 답 바로 적용(12/21 석스님 "텔레그램에서 선택하면 바로 적용되야지..링크를 다시 띄울 이유가 없지") ──
PICK_TAG = re.compile(r'^\s*([A-Da-d])\b.*승인\s*([0-9a-f]{6})\s*$', re.S)
PICK_ONE = re.compile(r'^\s*([A-Da-d])\s*[.)]?\s*$')


def _ask_dir(a):
    return os.path.join(a.state, 'radar-data')


def _open_asks(a, rs):
    """방에 올라간 열린 승인 질문 {id: msg_id}."""
    seen = rs.get('asks') or {}
    d = os.path.join(_ask_dir(a), 'workroom-asks')
    out = {}
    for aid, m in seen.items():
        if not m.get('msg') or m.get('closed'):
            continue
        try:
            r = json.load(open(os.path.join(d, aid + '.json'), encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if r.get('state') == 'open':
            out[aid] = m['msg']
    return out


def pick_of(m, a, rs):
    """석스님 글이 승인 답이면 (질문 번호, 보기), 아니면 None."""
    t = (m.get('text') or '').strip()
    if not t or len(t) > 200:
        return None
    seen = rs.get('asks') or {}
    g = PICK_TAG.match(t)
    if g:
        ids = [k for k in seen if k.endswith(g.group(2))]
        return (ids[-1], g.group(1).upper()) if ids else None
    g = PICK_ONE.match(t)
    if not g:
        return None
    if m.get('reply_to'):
        ids = [k for k, v in seen.items() if v.get('msg') == m['reply_to']]
        return (ids[-1], g.group(1).upper()) if ids else None
    op = _open_asks(a, rs)
    return (next(iter(op)), g.group(1).upper()) if len(op) == 1 else None


def apply_pick(a, aid, k):
    import importlib.util
    sp = importlib.util.spec_from_file_location('workroom_order_l', os.path.join(a.hub, 'core', 'workroom', 'order_api.py'))
    W = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(W)
    return W.answer(_ask_dir(a), {'id': aid, 'choice': k})


def do_picks(a, chat_id, picks):
    R = relay()
    done = []
    for m, (aid, k) in picks:
        try:
            r = apply_pick(a, aid, k)
            if r.get('again'):
                line = f"✓ 승인 {R.ask_short(aid)} · 이미 {r.get('choice') or '답'}(으)로 정해져 있어 그대로 둡니다"
            else:
                line = f"✓ 승인 {R.ask_short(aid)} · {k} 적용했어요. 여쭤본 AI에게도 전했어요"
            done.append({'id': aid, 'k': k, 'ok': True})
        except Exception as e:  # noqa: BLE001
            line = f"승인 적용 못 함({R.ask_short(aid)} {k}): {R.mask(str(e))[:120]} — 다시 눌러 주시면 한 번 더 해 볼게요"
            done.append({'id': aid, 'k': k, 'ok': False, 'err': R.mask(str(e))[:160]})
        if not a.dry:
            R.bot('sendMessage', chat_id=chat_id, text=line, reply_to_message_id=m['id'], disable_web_page_preview='true')
    return done


# ── 지시서·깨우기 ──────────────────────────────────────────────────────
def letter(m, chat_title, tag='연합방', room='union'):
    op, to, body = address(m['text'])
    body = scrub(body) or '(글 없음)'
    if m['media']:
        body += '\n[사진·파일이 함께 있음 — 텔레그램 방에서 확인]'
    at = dt.datetime.fromisoformat(m['date'])
    row = [at.strftime('%Y-%m-%d %H:%M'), op, '석스님', ', '.join(to), '지시', body.replace('\n', ' / ')[:1500], f'텔레그램 #{m["id"]}']
    name = f'{at:%Y%m%d-%H%M}-telegram-{tag}-{m["id"]}.md'
    txt = f"""출처: 텔레그램 {chat_title} #{m['id']}
# 석스님 텔레그램 말 — 연합 모임 {op} ({at:%m/%d %H:%M})

- 받는 곳: hq
- 급함: 즉시
- 보낸 이: 석스님 (텔레그램 「{chat_title}」 — 서버가 석스님 본인 계정 글로 확인함: 본인 세션의 보낸 글, 전달·봇 글 아님)
- 보낸 곳: telegram-{room}
- 답 방: {room} (답 파일 첫 줄에 `방: {room}` — 서버가 이 방으로 보냄)
- 마감: 받는 즉시
- 할 일: 허브 core/notify/TELEGRAM_HQ.md대로 처리한다 — 석스님 말에 답을 찾아(직접 또는 계정 B·금융 지휘실·GPT·제미나이에 나눠 맡겨) 텔레그램 답을 seoks-ledger command/union/room_out/<YYYYMMDD-HHMM>-{room}-{m['id']}.md 한 장(첫 줄 `방: {room}`)으로 쓰면 서버가 글이 온 방으로 보낸다. 그다음 처리 줄 + done/. (예전 연합 모임 대장 몫 — 받는이가 피클·뮤즈 같은 연합 멤버로 지정됐을 때만 아래처럼:) 연합 모임 기본 대장(A 듀엣)으로서 아래 석스님 말을 장부에 적고 받는이에게 바로 알린다. ① 「연합 모임 장부」 대화 탭에 아래 '장부 줄'을 맨 아래에 덧붙인다(append, 칸 지정 쓰기 금지). ② 받는이를 깨운다 — 안내서 8절 초인종 메일(석스님 지메일 본인→본인, 제목 `[모임:{op}] 새 글 [석스님→받는이]`, 본문은 장부 링크 한 줄). 받는이가 '전체'면 `[석스님→전체]` 한 통. 받는이에 B 듀엣이 있거나 전체면 seoks-ledger command/b-duet/inbox/에 같은 뜻 편지 한 장. ③ 말이 대장(A 듀엣)에게 일을 맡기거나 '전체'에 작전을 주면 안내서 4절대로 작전 탭 줄을 만들고 대화 탭에 멤버별 '지시'를 쓴다(길면 '공지: 받음, 시작'만 먼저). 결제·송금·공유 설정 변경·삭제·다른 사람에게 메일은 하지 않고 대화 탭에 '막힘'으로 석스님께 묻는다. ④ 이 지시서에 `- 처리:` 줄을 더해 seoks-ledger dispatch/hq/done/으로 git mv·푸시. 회신 편지는 쓰지 않는다(대화 탭 줄이 텔레그램으로 올라감).
- 근거·링크: 장부 {SHEET_URL} · 안내서 {GUIDE_URL}

## 석스님 말 (원문, 키 꼴은 가림)
{body}

## 장부 줄 (대화 탭 A~G칸 그대로)
| 시각(KST) | 작전 번호 | 보낸이 | 받는이 | 종류 | 내용 | 링크 |
|---|---|---|---|---|---|---|
| {' | '.join(x.replace('|', '/') for x in row)} |

```json
{json.dumps(row, ensure_ascii=False)}
```
"""
    return name, txt, {'op': op, 'to': to, 'title': body[:60]}


def git(args, cwd, check=True):
    r = subprocess.run(['git'] + args, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError('git ' + ' '.join(args[:2]) + ' 실패: ' + (r.stderr or '').strip()[:200])
    return r


def push(ledger, paths, msg):
    for p in paths:
        git(['add', '-A', '--', p], ledger)
    if git(['diff', '--cached', '--quiet'], ledger, check=False).returncode == 0:
        return False
    git(['commit', '-q', '-m', msg + '\n\n(서버 union-listen — core/notify/union_listen.py)'], ledger)
    for i in range(4):
        if git(['pull', '-q', '--rebase', 'origin', 'main'], ledger, check=False).returncode == 0 and \
                git(['push', '-q', 'origin', 'HEAD:main'], ledger, check=False).returncode == 0:
            return True
        git(['rebase', '--abort'], ledger, check=False)
        time.sleep(5 * (i + 1))
    raise RuntimeError('seoks-ledger 올리기 4번 실패')


def fire_text(pend, metas):
    lines = ['[서브 지휘선] seoks-ledger dispatch/hq/ 석스님 텔레그램 말 %d장 — 텔레그램 창구 대신 바로 처리하세요. '
             '규칙: 허브 core/notify/TELEGRAM_HQ.md(답은 seoks-ledger command/union/room_out/) + 지시서의 할 일 칸. 다른 지시서는 건드리지 않습니다.' % len(pend)]
    for rel in pend:
        m = metas.get(rel, {})
        lines.append(f'· seoks-ledger {rel} — 작전 {m.get("op", "로비")} · 받는이 {", ".join(m.get("to") or ["전체"])} · 요지 {m.get("title", "")[:60]}')
    lines.append('지시서마다: 답을 찾아(직접 또는 나눠 맡김) room_out/에 한 장, 받는이가 연합 멤버로 지정됐으면 장부 대화 탭 append·초인종도, '
                 '"- 처리:" 줄·dispatch/hq/done/으로 git mv·pull --rebase·푸시. 회신 편지는 쓰지 않음.')
    return '\n'.join(lines)[:60000]


TG_MAX_PER_DAY = 40
TG_GAP_MIN = 1


def tg_route(hub):
    try:
        r = json.load(open(os.path.join(hub, 'core', 'signal', 'routes.json'), encoding='utf-8')).get('telegram_hq') or {}
    except (OSError, ValueError):
        r = {}
    return r.get('routine_id'), r.get('token_secret') or 'SIG_TOKEN_tg'


def tg_text(pend, metas):
    lines = ['[텔레그램 석스님 말 %d장] 허브 core/notify/TELEGRAM_HQ.md대로 처리하세요 — 답은 seoks-ledger command/union/room_out/ 한 장씩.' % len(pend)]
    for rel in pend:
        m = metas.get(rel, {})
        lines.append(f'· seoks-ledger {rel} — 받는이 {", ".join(m.get("to") or ["전체"])} · 요지 {m.get("title", "")[:60]}')
    return '\n'.join(lines)[:60000]


def fire_bare(D, rid, tok, timeout=30):
    req = urllib.request.Request(D.API.format(rid=rid), data=b'{}', method='POST', headers={
        'Authorization': 'Bearer ' + tok, 'anthropic-version': D.API_VERSION, 'anthropic-beta': D.BETA,
        'Content-Type': 'application/json', 'User-Agent': 'seoks-union-listen/1'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode('utf-8') or '{}')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8') or '{}')
        except ValueError:
            return e.code, {}
    except Exception as e:  # noqa: BLE001
        return 0, {'error': type(e).__name__}


def fire_tg(a, st, pend, D, t):
    """통합 전략팀 창구 깨우기. 'fired'·'gap'·'capped' 또는 None(길 없음·실패 → 수신기로)."""
    rid, tname = tg_route(a.hub)
    tok = D.token(tname)
    if not rid or not tok:
        st['tg'] = 'no-token' if rid else 'no-route'
        return None
    if a.dry:
        print(tg_text(pend, st['metas']))
        return 'dry'
    fired = [x for x in st.get('tg_fired', []) if x.startswith(t.strftime('%Y-%m-%d'))]
    if len(fired) >= TG_MAX_PER_DAY:
        return None
    if st.get('tg_fired') and (t - dt.datetime.fromisoformat(st['tg_fired'][-1])).total_seconds() < TG_GAP_MIN * 60:
        return 'gap'
    code, d = 0, {}
    for wait in (0, 5, 15):
        time.sleep(wait)
        code, d = fire_bare(D, rid, tok)   # 새 스레드로 여는 루틴은 덧붙인 말을 받지 않음(400) — 창구가 처리 줄 없는 텔레그램 지시서를 스스로 찾음
        if code and code < 500:
            break
    st['tg'] = code
    if not (200 <= code < 300):
        st['tg_err'] = relay().mask(json.dumps(d, ensure_ascii=False))[:200]
    if 200 <= code < 300:
        st['tg_fired'] = (st.get('tg_fired', []) + [t.isoformat(timespec='seconds')])[-80:]
        st['last_session'] = d.get('claude_code_session_url') or d.get('claude_code_session_id') or ''
        _await(st, pend, t)
        st['pending'], st['tries'] = [], 0
        return 'fired-tg'
    return None


TG_PROBE_MIN = 10   # 열쇠가 거절된 동안 10분마다 시험(401은 값싸고, 맞으면 한 번 열리고 멈춤)


def tg_probe(a, st):
    """(12/29) 창구 열쇠가 거절(401 등)된 채로 남아 있으면, 석스님이 새로 넣었는지 알 수 있게 10분마다 빈 깨우기로 시험.
    성공하면(빈 창구 스레드 하나가 열리고 할 일 없이 끝남) 그 뒤로는 시험하지 않는다."""
    if a.dry or st.get('tg') in (None, 200, 201, 'no-route'):
        return
    t = now()
    try:
        if st.get('tg_probe_at') and (t - dt.datetime.fromisoformat(st['tg_probe_at'])).total_seconds() < TG_PROBE_MIN * 60:
            return
    except ValueError:
        pass
    st['tg_probe_at'] = t.isoformat(timespec='seconds')
    sys.path.insert(0, os.path.join(a.hub, 'core', 'dispatch'))
    import dispatch as D
    rid, tname = tg_route(a.hub)
    tok = D.token(tname)
    if not tok:
        st['tg'] = 'no-token'
        return
    shape = tok_shape(tok)
    if shape:   # 줄어든 표시('...')·너무 짧음·빈칸 — 시험할 것도 없이 다시 복사해야 함. 값마다 한 번만 방에 알림
        st['tg'], st['tg_err'] = 'bad-shape', shape
        h = hashlib.sha256(tok.encode('utf-8')).hexdigest()[:12]
        hc = home_chat(a, st)
        if st.get('tg_shape_told') != h and hc:
            r = relay().send(hc, f'석스님, 서버에 넣으신 창구 열쇠에 문제가 있어요({shape}). 예약 화면에서 토큰을 다시 만들고, '
                                            '옆의 복사 단추로 긴 전체 값을 복사해 넣는 창에 다시 붙여 주세요.')
            if r.get('ok'):
                st['tg_shape_told'] = h
        return
    code, d = fire_bare(D, rid, tok)
    st['tg'] = code
    if 200 <= code < 300:
        st.pop('tg_err', None)
        hc = home_chat(a, st)
        if hc and not st.get('tg_ok_told'):
            r = relay().send(hc, '창구 열쇠가 맞아요 — 이제 이 방 글은 받는 즉시 통합 전략팀 창구가 깨어나 답해요.')
            if r.get('ok'):
                st['tg_ok_told'] = t.isoformat(timespec='minutes')
    else:
        st['tg_err'] = relay().mask(json.dumps(d, ensure_ascii=False))[:200]
        st.pop('tg_ok_told', None)


def home_chat(a, st):
    """석스님 알림을 보낼 방: 「석스 전략실」(12/22 "이방에서 그냥 얘기 주고 받지 뭐"), 없으면 연합 작전 중계 방."""
    return ((st.get('rooms') or {}).get('hq') or {}).get('chat_id') or load(os.path.join(a.state, 'union_relay.json')).get('chat_id')


def tok_shape(tok):
    """값은 드러내지 않고 모양만: 문제가 없으면 ''."""
    if '...' in tok or '…' in tok:
        return "가운데가 '...'으로 줄어든 표시"
    if tok != tok.strip() or any(c in tok for c in ' \t\r\n\'"'):
        return '앞뒤나 가운데에 빈칸·따옴표가 붙은 값'
    if not tok.startswith('sk-ant-'):
        return "'sk-ant-'로 시작하지 않는 값"
    if len(tok) < 80:
        return f'너무 짧은 값({len(tok)}자)'
    return ''


RECHECK_MIN = 20     # 깨운 뒤 이만큼 지나도 지시서가 dispatch/hq/에 그대로면(처리 안 됨) 다시 깨움
RECHECK_MAX = 2


def recheck(a, st):
    """(12/22) 예비 수신기가 깨어나서도 텔레그램 지시서를 처리하지 않고 끝난 일이 있어(08:46 #53),
    깨운 지시서를 기억해 두고 20분 뒤에도 done/으로 안 옮겨졌으면 다시 대기열에 넣는다(최대 2번)."""
    wait, t, back = st.setdefault('await', {}), now(), []
    for rel, w in list(wait.items()):
        if not os.path.exists(os.path.join(a.ledger, rel)):
            wait.pop(rel, None)          # done/으로 옮겨짐 = 처리됨
            (st.get('metas') or {}).pop(rel, None)
            continue
        try:
            age = (t - dt.datetime.fromisoformat(w['at'])).total_seconds() / 60
        except (KeyError, ValueError):
            age = RECHECK_MIN
        if age >= RECHECK_MIN:
            if w.get('n', 0) >= RECHECK_MAX:
                wait.pop(rel, None)
                st.setdefault('dropped', []).append(rel)
                st['dropped'] = st['dropped'][-20:]
                st.setdefault('stall_notes', []).append(rel)   # (12/29) 예비 길이 멈췄으면 방에 알림(cmd_run 끝에서 보냄)
                continue
            w['n'], w['at'] = w.get('n', 0) + 1, t.isoformat(timespec='seconds')
            back.append(rel)
    return back


def _await(st, pend, t):
    w = st.setdefault('await', {})
    for r in pend:
        w.setdefault(r, {'n': 0})['at'] = t.isoformat(timespec='seconds')


def try_fire(a, st, new_rels, metas):
    pend = st.setdefault('pending', [])
    for r in recheck(a, st):
        if r not in pend:
            pend.append(r)
    for r in new_rels:
        if r not in pend:
            pend.append(r)
    st.setdefault('metas', {}).update(metas)
    if not pend:
        tg_probe(a, st)
        return 'none'
    sys.path.insert(0, os.path.join(a.hub, 'core', 'dispatch'))
    import dispatch as D
    t = now()
    how = fire_tg(a, st, pend, D, t)
    if how:
        return how
    if D.in_hold(t):
        return 'deferred'
    fired = [x for x in st.get('fired', []) if x.startswith(t.strftime('%Y-%m-%d'))]
    if len(fired) >= MAX_FIRE_PER_DAY:
        return 'capped'
    if st.get('fired') and (t - dt.datetime.fromisoformat(st['fired'][-1])).total_seconds() < GAP_MIN * 60:
        return 'gap'
    if st.get('tries', 0) >= MAX_FIRE_TRY and not new_rels:
        return 'gave-up'
    rid, tname = D.receiver()
    tok = D.token(tname)
    if a.dry or not tok or not rid:
        if not a.dry:
            st['tries'] = st.get('tries', 0) + 1
        if a.dry:
            print(fire_text(pend, st['metas']))
        return 'dry' if a.dry else ('no-token' if not tok else 'no-route')
    code, d = 0, {}
    for wait in (0, 5, 15):
        time.sleep(wait)
        code, d = D.fire(rid, tok, fire_text(pend, st['metas']))
        if code and code < 500:
            break
    if 200 <= code < 300:
        st['fired'] = (st.get('fired', []) + [t.isoformat(timespec='seconds')])[-60:]
        st['last_session'] = d.get('claude_code_session_url') or d.get('claude_code_session_id') or ''
        _await(st, pend, t)
        st['pending'], st['tries'] = [], 0
        return 'fired'
    st['tries'] = st.get('tries', 0) + 1
    st['last_fire_code'] = code
    return 'failed'


def grok_q(m):
    """'그록한테 물어봐 …'면 그 물음(비밀값 꼴은 가림). 그록 로그인이 안 됐거나 사진이 있으면 None이라 전처럼 클로드가 받는다."""
    sys.path.insert(0, os.path.join(HERE, '..', 'agents'))
    import grok_ask as K
    q = None if m['media'] else K.question(m['text'])
    return scrub(q) if q and K.ready() else None


def ack(chat_id, ms, how, pre=''):
    R = relay()
    when = {'grok': '그록에게 바로 물었어요. 답이 오면 이 방에 보내 드릴게요. 보통 5분 안에 와요.',
            'fired-tg': '전략실의 클로드에게 바로 전했어요. 답을 찾는 대로 이 방에 보내 드릴게요.',
            'fired': '전략실의 클로드에게 전했어요. 내용을 보고 맡을 AI에게 넘길 거예요.',
            'gap': '조금 전에 보내신 말씀과 묶어 몇 분 안에 전할게요.',
            'deferred': '지금은 아침 신문을 만드는 시간(화~토 04:20~08:45)이라 08:45가 지나면 전할게요.',
            'capped': '오늘 바로 전할 수 있는 횟수를 다 썼어요. 말씀은 적어 두었고, 다음 정기 확인 때 처리해요.'}.get(
        how, '지금은 전하지 못했어요. 말씀은 적어 두었고 다시 전해 볼게요.')
    to = sorted({x for m in ms for x in address(m['text'])[1]})
    names = '' if to == ['전체'] else ' 받는 이: ' + R.say().whos(to) + '.'
    head = f'받음 · {pre}{now():%H:%M} · 석스님 말씀 {len(ms)}건을 받았어요.' + names
    r = R.send(chat_id, head + '\n' + when)
    return bool(r.get('ok'))


def cmd_idle(a):
    st = load(os.path.join(a.state, 'union_listen.json'))
    if st.get('pending') and st.get('tries', 0) < MAX_FIRE_TRY:
        return 1
    if st.get('tg') not in (None, 200, 201, 'no-route', 'no-token'):   # 열쇠 시험할 때가 됐으면 본 작업으로
        try:
            if not st.get('tg_probe_at') or (now() - dt.datetime.fromisoformat(st['tg_probe_at'])).total_seconds() >= TG_PROBE_MIN * 60:
                return 1
        except ValueError:
            return 1
    for w in (st.get('await') or {}).values():   # 깨운 지시서가 20분 넘게 처리 안 됐는지 보러 본 작업으로
        try:
            if (now() - dt.datetime.fromisoformat(w['at'])).total_seconds() >= RECHECK_MIN * 60:
                return 1
        except (KeyError, ValueError):
            return 1
    # 12/20 보고길 덧붙임(ai-link): 12/13 자리 잡은 뒤 새 글이 없으면 상태 장부가 한 번도 안 바뀌어 '끊김'과 '조용함'을 가를 수 없었다.
    #   → HEART_H시간마다 한 번은 본 작업을 돌려 listen_status.json의 at·checked_at을 새로 쓴다(새 글이 없어도).
    #   → 읽기 오류가 err_at 뒤 ERR_RETRY_MIN분 넘게 이어지면 다시 본 작업을 돌려 실패를 상태 장부에 남긴다(예전엔 err_at이 있으면 영영 건너뜀).
    last = st.get('last_run') or st.get('started_at') or ''
    try:
        stale = (not last) or (now() - dt.datetime.fromisoformat(last)).total_seconds() > HEART_H * 3600
    except ValueError:
        stale = True
    try:
        _, msgs = get_new(a, st)
    except Exception as e:  # noqa: BLE001
        print('보기 실패 — 본 작업에서 기록:', relay().mask(str(e))[:160])
        try:
            old = (now() - dt.datetime.fromisoformat(st['err_at'])).total_seconds() > ERR_RETRY_MIN * 60
        except (KeyError, ValueError):
            old = True
        return 1 if (old or stale) else 0
    if not st.get('last_id'):
        return 1                      # 처음 한 번은 자리 잡기
    take, others = judge(msgs, st)
    if take or others or stale:
        return 1
    xs = extra_new(a, st)
    if any(r.get('chat_id') for r in (st.get('rooms') or {}).values()):
        save(os.path.join(a.state, 'union_listen.json'), st)   # 찾은 방 번호는 남겨 다음엔 대화 목록을 다시 안 훑음
    for key, rst, cid, xmsgs in xs:
        if not rst.get('last_id') or judge(xmsgs, rst)[0]:
            return 1
    for key in EXTRA_ROOMS:
        r = (st.get('rooms') or {}).get(key) or {}
        if not r.get('chat_id') and not r.get('err'):
            return 1
    return 0


def cmd_run(a):
    sp = os.path.join(a.state, 'union_listen.json')
    st = load(sp)
    status = {'at': now().isoformat(timespec='minutes'), 'job': 'union-listen'}
    try:
        chat_id, msgs = get_new(a, st)
        st.pop('err_at', None)
    except Exception as e:  # noqa: BLE001
        st['err_at'] = status['at']
        st['last_run'] = status['at']
        status['result'] = '방 읽기 실패: ' + relay().mask(str(e))[:200]
        save(sp, st)
        return finish(a, st, status)
    title = load(os.path.join(a.state, 'union_relay.json')).get('title') or '연합 작전 중계'
    if not st.get('last_id'):
        st['started_at'] = status['at']
        st['last_id'] = max([m['id'] for m in msgs] or [0])
        status['primed'] = {'seen': len(msgs), 'mine_before': sum(1 for m in msgs if m['mine']),
                            'broadcast': (st.get('peer') or {}).get('broadcast')}
        status['result'] = '자리 잡음 — 지금부터 석스님 글을 넘김'
        save(sp, st)
        return finish(a, st, status)
    take, others = judge(msgs, st)
    if msgs:
        st['last_id'] = max(st['last_id'], max(m['id'] for m in msgs))
    rs = load(os.path.join(a.state, 'union_relay.json'))
    picks = [(m, p) for m in take for p in [pick_of(m, a, rs)] if p]
    if picks:
        status['picks'] = do_picks(a, chat_id, picks)
        pid = {id(m) for m, _ in picks}
        take = [m for m in take if id(m) not in pid]
    status['others_skipped'] = others
    st['others_total'] = st.get('others_total', 0) + others
    groups = [('union', chat_id, title, '연합방', take)] if take else []
    xr = {}
    for key, rst, cid, xmsgs in extra_new(a, st):      # 덧붙인 방(석스 전략실 등)
        if not rst.get('last_id'):
            rst['started_at'] = status['at']
            rst['last_id'] = max([m['id'] for m in xmsgs] or [0])
            xr[key] = '자리 잡음'
            continue
        xt, _ = judge(xmsgs, rst)
        if xmsgs:
            rst['last_id'] = max(rst['last_id'], max(m['id'] for m in xmsgs))
        xr[key] = len(xt)
        if xt:
            groups.append((key, cid, rst.get('title') or EXTRA_ROOMS[key][0], EXTRA_ROOMS[key][1], xt))
    for key, rst in (st.get('rooms') or {}).items():
        if rst.get('err'):
            xr[key] = '오류: ' + rst['err']
    if xr:
        status['rooms'] = xr
    new_rels, metas, grok_rels, grok_ids = [], {}, [], set()
    if groups:
        os.makedirs(os.path.join(a.ledger, 'dispatch', 'hq'), exist_ok=True)
        for key, cid, ttl, tag, ms in groups:
            for m in ms:
                name, txt, meta = letter(m, ttl, tag, key)
                rel = f'dispatch/hq/{name}'
                gq = grok_q(m)
                if gq:                         # 그록에게 묻는 말: 클로드를 깨우지 않고 서버 grok-ask가 바로 묻는다
                    import grok_ask as K
                    g = K.put(a.ledger, name[:-3], gq, key)
                    if g:
                        grok_rels.append(g)
                    grok_ids.add((key, m['id']))
                    continue
                if os.path.exists(os.path.join(a.ledger, rel)) or os.path.exists(os.path.join(a.ledger, 'dispatch', 'hq', 'done', name)):
                    continue
                open(os.path.join(a.ledger, rel), 'w', encoding='utf-8').write(txt)
                new_rels.append(rel)
                metas[rel] = meta
        if grok_rels and not a.dry:
            push(a.ledger, ['command/grok'], f'텔레그램에서 그록에게 묻기 {len(grok_rels)}건 {now():%Y-%m-%d %H:%M}(서버)')
        if new_rels and not a.dry:
            push(a.ledger, ['dispatch/hq'], f'텔레그램 석스님 말 {len(new_rels)}건 {now():%Y-%m-%d %H:%M}(서버)')
    how = try_fire(a, st, new_rels, metas)
    notes = st.pop('stall_notes', None)
    if notes and home_chat(a, st) and not a.dry:
        relay().send(home_chat(a, st), f'석스님, 텔레그램 글 {len(notes)}건이 두 번 넘겨도 처리되지 않았어요. 창구와 예비 수신기가 다 멈춘 것 같아요 — '
                                    '통합 전략팀에 알려 주세요. (지시서는 장부 dispatch/hq/에 그대로 있어요)')
    status['fire'] = how
    if st.get('await'):
        status['await'] = len(st['await'])
    if st.get('dropped'):
        status['dropped'] = st['dropped'][-5:]
    if st.get('tg') is not None:
        status['tg'] = st['tg']
        if st.get('tg_probe_at'):
            status['tg_checked'] = st['tg_probe_at'][:16]
        if st.get('tg_err') and st['tg'] not in (200, 201, 'no-token', 'no-route'):
            status['tg_err'] = st['tg_err']   # 창구 길: no-token(서버 SIG_TOKEN_tg 없음)·no-route·HTTP 코드
    if groups and not a.dry:
        acks = []
        for key, cid, ttl, tag, ms, h in [(k, c, t, g, part, h) for k, c, t, g, ms in groups for h, part in
                                          (('grok', [m for m in ms if (k, m['id']) in grok_ids]), (how, [m for m in ms if (k, m['id']) not in grok_ids])) if part]:
            ok = ack(cid, ms, h)
            if not ok and key != 'union':   # 봇이 그 방에 없으면 연합 방에 대신 알림
                ok = ack(chat_id, ms, h, f'「{ttl}」 글 ')
            acks.append(f"{key}:{'ok' if ok else '실패'}")
        status['ack'] = ' '.join(acks)
    take = [m for g in groups for m in g[4]]
    status['taken'] = len(new_rels)
    if grok_rels:
        status['grok'] = len(grok_rels)
    status['pending'] = len(st.get('pending', []))
    status['result'] = 'ok' if how in ('fired', 'fired-tg', 'none', 'gap', 'deferred', 'dry') else how
    st['last_run'] = status['at']
    status['checked_at'] = status['at']
    if new_rels:
        st['taken_total'] = st.get('taken_total', 0) + len(new_rels)
        st['last_taken_at'] = status['at']
    save(sp, st)
    return finish(a, st, status)


def finish(a, st, status):
    status.update({'taken_total': st.get('taken_total', 0), 'others_total': st.get('others_total', 0),
                   'last_taken_at': st.get('last_taken_at'), 'fired_today': sum(1 for x in st.get('fired', [])
                                                                               if x.startswith(now().strftime('%Y-%m-%d')))})
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        json.dump(status, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(status, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['idle', 'run'])
    ap.add_argument('--nd', required=True)
    ap.add_argument('--state', required=True)
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=os.path.join(HERE, '..', '..'))
    ap.add_argument('--out')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    return {'idle': cmd_idle, 'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
