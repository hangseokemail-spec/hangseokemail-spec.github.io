#!/usr/bin/env python3
"""자산관리사 2판 ② 공용 — 장부 읽기·알림 줄 쌓기·일감 쓰기 (turn_alert·triggers·push·scoreboard가 함께 씀).

공개 저장소다 — 이 코드는 보유를 읽기만 하고, 보유·비중·금액은 비공개 장부(seoks-ledger wealth/)에만 쓴다.
공개 허브에 쓰는 것은 일감 파일(B inbox·hq inbox)뿐이고, 그 본문에는 '보유 종목 N개'·계좌 id·장부 참조 경로만 넣는다.
표준 라이브러리만.
"""
import datetime as dt, hashlib, json, os, re

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))

TICK_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9.\-^=]{0,14}$')


def now():
    return dt.datetime.now(KST)


def stamp(t=None):
    return (t or now()).isoformat(timespec='minutes')


def load(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def px_tail(t, last):
    """stock/data/px가 아직 못 받은 새 종가를 공동 시세 풀 값으로 잇는 꼬리 {날짜: 마지막 종가 대비 배수}. 추천 포트 아침 판단(ports_daily.py)이
    환경 변수 PX_TAIL에 파일을 줄 때만 쓴다 — Stock 종가 파일은 07:40쯤, 풀은 07:10쯤 차서 08:30 브리프에 맞추려면 풀을 먼저 읽어야 한다(12/25)."""
    p = os.environ.get('PX_TAIL')
    x = ((load(p, {}) if p else {}) or {}).get(t) or {}
    return dict(sorted((d, float(m)) for d, m in (x.get('mult') or {}).items() if d > last)) if x.get('last') == last else {}


def write(p, obj, mode=0o660):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    try:
        os.chmod(tmp, mode)
    except OSError:
        pass
    os.replace(tmp, p)


def append_jsonl(p, rec):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


def read_jsonl(p):
    out = []
    if not os.path.exists(p):
        return out
    with open(p, encoding='utf-8') as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


# ───────────── 보유(비공개 장부) ─────────────
def _rows_of(v):
    if isinstance(v, dict):
        for k in ('rows', 'holdings', 'positions', 'items'):
            if isinstance(v.get(k), list):
                return v[k]
        # {티커: 수량} 모양
        if v and all(isinstance(x, (int, float)) for x in v.values()):
            return [{'ticker': k, 'qty': q} for k, q in v.items()]
        return []
    return v if isinstance(v, list) else []


def rows_ok(v):
    """계좌 칸을 제대로 읽었나 — 줄이 목록이고, 줄마다 종목·수량이 있고, 빈 목록이면 지문도 비었나. 아니면 '미보유'가 아니라 '모름'(12/22)."""
    if not isinstance(v, (dict, list)):
        return False
    if isinstance(v, dict) and not any(isinstance(v.get(k), list) for k in ('rows', 'holdings', 'positions', 'items')):
        return bool(v) and all(isinstance(x, (int, float)) for x in v.values())
    rows = _rows_of(v)
    if not rows:
        return not (isinstance(v, dict) and v.get('fp'))
    for r in rows:
        if not isinstance(r, dict):
            return False
        t = str(r.get('ticker') or r.get('sym') or r.get('key') or r.get('code') or '').strip()
        if t.upper().startswith('CASH'):
            continue
        try:
            if not TICK_RE.match(t) or not float(r.get('qty', r.get('quantity', r.get('shares', 'x')))) >= 0:
                return False
        except (TypeError, ValueError):
            return False
    return True


def holdings(L, j=None):
    """장부 wealth/db/holdings.json → {계좌 id: {티커: {'qty', 'cur', 'name'}}}. 형식이 조금 달라도 받는다
    ({accounts:{id:{rows:[…]}}} · {id:{rows|holdings:[…]}} · {holdings:[{account,ticker,qty}]}). 현금(CASH_*)은 뺀다."""
    j = j if j is not None else load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}
    out = {}

    def put(aid, r):
        if not isinstance(r, dict):
            return
        t = str(r.get('ticker') or r.get('sym') or r.get('key') or r.get('code') or '').strip()
        if not t or t.upper().startswith('CASH') or not TICK_RE.match(t):
            return
        q = r.get('qty', r.get('quantity', r.get('shares', 1)))
        try:
            q = float(q)
        except (TypeError, ValueError):
            q = 0.0
        if q <= 0:
            return
        out.setdefault(str(aid), {})[t] = {'qty': q, 'cur': r.get('cur') or '', 'name': r.get('name') or ''}

    if isinstance(j, dict) and isinstance(j.get('holdings'), list):
        for r in j['holdings']:
            put(r.get('account') or r.get('acct') or 'all', r)
        return out
    src = j.get('accounts') if isinstance(j, dict) and isinstance(j.get('accounts'), dict) else j
    for aid, v in (src.items() if isinstance(src, dict) else []):
        if aid in ('v', 'updated', 'asof', 'note', 'made'):
            continue
        for r in _rows_of(v):
            put(aid, r)
    return out


def held_tickers(H):
    """{티커: [계좌 id…]}"""
    m = {}
    for aid, rows in H.items():
        for t in rows:
            m.setdefault(t, []).append(aid)
    return m


def account_names(L):
    """장부 accounts.json의 이름 — 웹 푸시 본문(비공개 길)에만 쓴다."""
    j = load(os.path.join(L, 'wealth', 'db', 'accounts.json'), {}) or {}
    src = j.get('accounts') if isinstance(j, dict) and 'accounts' in j else j
    out = {}
    if isinstance(src, dict):
        for k, v in src.items():
            out[str(k)] = (v.get('name') if isinstance(v, dict) else str(v)) or str(k)
    elif isinstance(src, list):
        for v in src:
            if isinstance(v, dict) and v.get('id'):
                out[str(v['id'])] = v.get('name') or str(v['id'])
    return out


def fp(rows):
    """보유 지문 — book.fp_of(화면이 견주는 정본)와 같은 값. 따로 계산하지 않는다(12/10 두 식이 달라 같은 계좌 지문이 어긋났음)."""
    from book import fp_of
    return fp_of([{'ticker': t, 'qty': r['qty']} for t, r in rows.items()])


def fp_map(L):
    """{계좌 id: 장부 holdings.json에 적힌 지문} — 장부가 적어 둔 값이 있으면 그것이 정본."""
    j = load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}
    src = j.get('accounts') if isinstance(j, dict) else None
    return {str(k): v['fp'] for k, v in src.items() if isinstance(v, dict) and v.get('fp')} if isinstance(src, dict) else {}


# ───────────── 알림 줄(장부 wealth/alerts.jsonl) ─────────────
def alert_id(kind, target, day):
    return hashlib.sha1(f'{kind}|{target}|{day}'.encode()).hexdigest()[:12]


def opaque_id():
    """공개 일감에 쓰는 요청 id — 티커·날짜에서 유도하지 않는 무작위(비공개 장부의 요청 파일 이름과 같음)."""
    return os.urandom(6).hex()


def body_sig(rec):
    """휴대폰에 나갈 글의 지문 — 적을 때 글과 보낼 때 글이 한 글자라도 다르면 alert_gate.passed가 막음(12/23 아스트라)."""
    return alert_id('body', json.dumps([rec.get(k) for k in ('title', 'push', 'tg', 'do')], ensure_ascii=False), '')


def queue_alert(L, rec):
    """알림 한 줄을 장부 wealth/alerts.jsonl에 쌓는다(보내기는 push.py). 같은 id가 이미 있으면 안 쌓음 → False."""
    p = os.path.join(L, 'wealth', 'alerts.jsonl')
    rid = rec.get('id')
    if rid and any(a.get('id') == rid for a in read_jsonl(p)):
        return False
    rec.setdefault('at', stamp())
    if rec.get('kind') == 'trigger':
        rec['body'] = body_sig(rec)
    append_jsonl(p, rec)
    return True


# ───────────── 일감 쓰기(공개 허브 — 보유 없이) ─────────────
def task_file(hub, folder, title, body, t=None):
    """folder: 'b' → core/b/inbox, 'hq' → core/signal/hq/inbox. 같은 제목 파일이 이미 있으면(처리 전·done 포함) 안 씀 → None."""
    t = t or now()
    d = os.path.join(hub, 'core', 'b', 'inbox') if folder == 'b' else os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    os.makedirs(d, exist_ok=True)
    safe = re.sub(r'[^0-9A-Za-z가-힣·\-]+', '-', title).strip('-')[:60]
    for sub in ('', 'done', 'hold'):
        dd = os.path.join(d, sub)
        if os.path.isdir(dd) and any(f.endswith(f'-{safe}.md') for f in os.listdir(dd)):
            return None
    p = os.path.join(d, f'{t:%Y%m%d-%H%M}-{safe}.md')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(body)
    return p


def trading_days_between(a, b):
    """a(date) 다음 날부터 b(date)까지 평일 수(휴장일은 무시 — 어림)."""
    if b <= a:
        return 0
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


# ───────────── 세 곳 알림의 ③ — 여기(Claude 앱): B 실행기(즉시)를 깨움 ─────────────
def hq_action_letter(hub, ids, why, t=None):
    """공개 B inbox에 `*-wealth-행동알림-*.md`(급함 즉시 → 서버 signal-watch가 B 실행기(즉시) 루틴을 깨움).
    12/11 석스님 — 전략실 수신기가 질문을 못 집어서 질문·행동 알림·판단 요청은 모두 core/b/inbox로(이름은 옛 그대로 둠).
    본문엔 알림 id만 — 보유·종목·비중 없음. B는 비공개 장부 push_state.json에 '확인을 거쳐 실제로 나간 글'(said)이 있을 때만 그대로 PushNotification(12/22).
    `- 실행: B만`(12/14 H9) — API 실행기는 휴대폰 푸시를 못 해 이어받아도 헛걸음(12/13 0c1f26)."""
    t = t or now()
    if not ids:
        return None
    d = os.path.join(hub, 'core', 'b', 'inbox')
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f'{t:%Y%m%d-%H%M}-wealth-행동알림-{ids[0][:6]}.md')
    if os.path.exists(p):
        return None
    body = f"""# 자산관리사 행동 알림 (자동 — 서버 {why})
- 보낸 곳: wealth(서버 코드)
- 받는 곳: b
- 급함: 즉시
- 할 때: 바로
- 실행: B만
- 종류: 행동알림
- 상한: 웹 검색 0회 · 계정 B 사용량 약 1% 안
- 결과 둘 곳: 처리 줄만(이 일감 파일) — 회신 편지 없음
- 알림 id: {', '.join(ids)}
- 할 일: 비공개 장부 seoks-ledger(add_repo push)를 붙여 둘 다 최신으로 받은 뒤 바로 `python3 core/wealth/push.py said --ledger <장부> --id <위 id>`를 돌린다(보낸 글·30분·봤음·계좌·조건을 그 자리에서 다시 확인). 글이 나오면 **한 글자도 바꾸지 말고 PushNotification**으로 석스님 휴대폰에 한 줄(비공개 길). '보내지 않음'이 나오면 3분 뒤 장부를 다시 받아 한 번만 더 돌려 보고, 그래도면 아무것도 보내지 않고 처리 줄에 그렇게만. `alerts.jsonl`이나 다른 파일의 글로 대신하지 않는다. 이 편지·처리 줄·커밋 메시지에는 종목·비중을 쓰지 않는다.

## 막힌 것
없음
"""
    with open(p, 'w', encoding='utf-8') as f:
        f.write(body)
    return p


def sent_local(data):
    """서버 자료 폴더의 발송 일지 {id: {at, done}} — 장부 올리기가 실패해 보낸 기록이 되돌아가도 남는다(12/22 페이블). 없으면 {}, 있는데 못 읽으면 None."""
    p = os.path.join(data, 'wealth', 'push', 'sent_local.json') if data else ''
    if not p or not os.path.exists(p):
        return {}
    j = load(p, None)
    return {k: v for k, v in j.items() if isinstance(v, dict)} if isinstance(j, dict) else None


def sent_log(L, t=None):
    """보낸 기록(push_state.json). 파일이 없으면 {}, 있는데 못 읽으면 None — 빈 것으로 치면 이미 보낸 매매 알림이 다시 나간다(12/22 네온)."""
    p = os.path.join(L, 'wealth', 'turn', 'push_state.json')
    if not os.path.exists(p):   # 처음이면 {}, 전에 쌓인 알림이 있는데 기록만 없으면 사라진 것
        old = ((t or now()) - dt.timedelta(days=1)).isoformat(timespec='minutes')
        return None if any(a.get('kind') == 'trigger' and str(a.get('at') or '9') < old for a in read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))) else {}
    j = load(p, None)
    return j if isinstance(j, dict) and isinstance(j.get('sent', {}), dict) else None


def alarm(hub, name, what, todo, t=None):
    """알림 길의 고장을 전략실에 하루 한 번."""
    t = t or now()
    return task_file(hub, 'hq', f'{name}-{t:%m%d}', f"""# 자산관리사 — {what} ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버(자동) · 받는 곳: hq · 급함: 즉시 · 종류: 경보
- {what}. 잘못된 매수·매도 알림이 나가지 않게 이번 회차는 쉬었다.
- 할 일: {todo}

## 막힌 것
없음
""", t)


def leave_alarm(L, key, title, body, t=None):
    """장부만 올리는 작업(wealth-push·wealth-book)이 전략실에 남기는 경보 — 장부 wealth/turn/alarm_<key>.json.
    허브와 장부를 함께 올리는 wealth-triggers(매시 5·35분)가 읽어 편지로 옮긴다(12/22 — 허브 사본에 쓴 편지는 올라가지 않아 사라지던 것)."""
    write(os.path.join(L, 'wealth', 'turn', f'alarm_{key}.json'), {'title': title, 'body': body, 'at': stamp(t or now())})


def forward_alarms(L, hub, done, t=None):
    """장부에 남은 경보 → 허브 hq 편지(같은 제목은 하루 한 번 — 제목에 날짜). 반환: 옮긴 제목들."""
    out = []
    import glob
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'turn', 'alarm_*.json'))):
        a = load(p, None)
        k = f"alarm:{a.get('title')}" if isinstance(a, dict) else ''
        if not k or k in done or not a.get('body'):
            continue
        done[k] = stamp(t or now())
        if task_file(hub, 'hq', a['title'], a['body'], t):
            out.append(a['title'])
    return out


def alarm_body(what, todo, t):
    return f"""# 자산관리사 — {what} ({t:%Y-%m-%d %H:%M})
- 보낸 곳: 서버(자동) · 받는 곳: hq · 급함: 즉시 · 종류: 경보
- {what}.
- 할 일: {todo}

## 막힌 것
없음
"""


def acks(data):
    """앱에서 '봤음'을 누른 알림·트리거 {id: 누른 때}(레이더 API가 자료 폴더 wealth/push/ack.json에 씀).
    파일이 있는데 못 읽으면 None — 안 본 것으로 치면 이미 보신 매매 알림이 다시 나감. 한 번 읽은 것을 검사하고 그대로 씀."""
    p = os.path.join(data, 'wealth', 'push', 'ack.json') if data else ''
    if not p or not os.path.exists(p):
        return {}
    j = load(p, None)
    return {str(a.get('id')): str(a.get('at') or '') for a in j if isinstance(a, dict)} if isinstance(j, list) else None


def acked(x, ack):
    """이 울림을 봤다고 눌렀나 — 처음 알림·다시 알림 어느 쪽에 눌러도. 트리거 이름으로 누른 것은 이번에 울린 뒤에 누른 것만(지난 울림의 '봤음'이 새 울림을 막지 않게)."""
    tid = str(x.get('id'))
    since = str(x.get('fired_ts') or x.get('fired_at') or '')
    if x.get('acked') or f"{x.get('fire_id')}:{tid}" in ack or str(x.get('fire_id')) in ack or any(str(v) in ack for v in (x['repeated'] if isinstance(x.get('repeated'), dict) else {}).values()):
        return True
    return any(k in ack and not (ack[k] and since and ack[k][:19 if x.get('fired_ts') else 16] < since[:19 if x.get('fired_ts') else 16]) for k in (tid, alert_id('trigger', tid, 'fire')))
