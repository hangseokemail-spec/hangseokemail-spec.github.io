#!/usr/bin/env python3
"""자산관리사 알림 보내기 — 웹 푸시(/wealth/ 홈 화면 웹앱) + 텔레그램 직접 (2판 ②, 석스님 12/10 13:14).

  python3 core/wealth/push.py send   --ledger <seoks-ledger> --data /srv/seoks/state/radar-data [--hub <허브>] [--dry]
      장부 wealth/alerts.jsonl 중 아직 안 보낸 줄(send_at이 지났고 그림자 아님)을 → 구독한 기기 모두에 웹 푸시(본문에 종목 이름까지 —
      비공개 길) + 텔레그램(12/18부터 본문 그대로 — 대세·추천·행동 요령, 계좌 별칭·종목·비중, 번호·잔고 없이, 4,000자 단위로 나눠). 보낸 기록은 장부 wealth/turn/push_state.json.
      404·410 구독은 바로 지우고, 다른 실패가 5번 이어진 구독도 지운다.
  python3 core/wealth/push.py keygen --data <D>     # VAPID 키(없을 때만 만듦) — 공개 키만 찍음
  python3 core/wealth/push.py ping   --data <D>     # 구독 기기 모두에 시험 알림 한 통

VAPID 키: 서버 비밀값 WEALTH_VAPID_PRIVATE·WEALTH_VAPID_PUBLIC(base64url)이 있으면 그것, 없으면 서버가 스스로 만들어
<D>/wealth/push/vapid.json(0640, 서비스 그룹만)에만 둔다 — 석스님 손 0. 공개 키는 <D>/wealth/push/vapid_public.txt
(레이더 API가 GET /api/wealth/push/key로 내줌). 저장소에는 어떤 키도 쓰지 않는다.
암호화는 RFC 8291(aes128gcm)·RFC 8292(VAPID) — pywebpush가 있으면 쓰지 않고도 같은 결과, 없어도 venv의 cryptography로 직접.
iOS(16.4+) 홈 화면 웹앱은 같은 표준(web.push.apple.com) — sub는 https 주소, TTL·Urgency 머리 필수, 받은 푸시마다 알림을 꼭 띄워야 함(sw.js 몫).
"""
import argparse, base64, json, os, struct, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import alert_gate as AG  # noqa: E402  12/22 매수·매도 문구는 조건을 다 확인한 것만

SUB = 'https://seoks.app/wealth/'
HOSTS = ('fcm.googleapis.com', 'web.push.apple.com', 'updates.push.services.mozilla.com', 'push.services.mozilla.com',
         'notify.windows.com', 'push.apple.com')
MAX_SUBS = 20
LEVEL_KO = {'strong': '강한 알림', 'mid': '알림', 'info': '소식'}


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def ub64(s):
    s = str(s)
    return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


# ───────────── 키 ─────────────
def _ec():
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization
    return ec, serialization


def gen_keys():
    ec, ser = _ec()
    k = ec.generate_private_key(ec.SECP256R1())
    priv = k.private_numbers().private_value.to_bytes(32, 'big')
    pub = k.public_key().public_bytes(ser.Encoding.X962, ser.PublicFormat.UncompressedPoint)
    return b64u(priv), b64u(pub)


def vapid(data, make=True):
    """→ (priv, pub) base64url. 서버 비밀값이 먼저, 없으면 자료 폴더 파일, 그것도 없으면 만든다."""
    pv, pb = (os.environ.get('WEALTH_VAPID_PRIVATE') or '').strip(), (os.environ.get('WEALTH_VAPID_PUBLIC') or '').strip()
    d = os.path.join(data, 'wealth', 'push')
    os.makedirs(d, exist_ok=True)
    try:
        os.chmod(d, 0o2770)   # 서비스(seoks-radar)와 실행기(seoks)가 그룹 seoks-rq로 같이 씀(구독 파일)
    except OSError:
        pass
    if not (pv and pb):
        j = B.load(os.path.join(d, 'vapid.json'), {}) or {}
        pv, pb = j.get('private') or '', j.get('public') or ''
    if not (pv and pb):
        if not make:
            return None, None
        pv, pb = gen_keys()
        B.write(os.path.join(d, 'vapid.json'), {'private': pv, 'public': pb, 'made': B.stamp(),
                                                'note': '자산관리사 웹 푸시 VAPID — 서버 안에만. 저장소·편지에 쓰지 않음'}, mode=0o640)
    pubp = os.path.join(d, 'vapid_public.txt')
    if not os.path.exists(pubp) or open(pubp).read().strip() != pb:
        os.makedirs(d, exist_ok=True)
        with open(pubp + '.tmp', 'w') as f:
            f.write(pb)
        try:
            os.chmod(pubp + '.tmp', 0o664)
        except OSError:
            pass
        os.replace(pubp + '.tmp', pubp)
    return pv, pb


def public_key(data):
    """레이더 API(GET /api/wealth/push/key)가 부름 — 공개 키만."""
    try:
        return open(os.path.join(data, 'wealth', 'push', 'vapid_public.txt')).read().strip() or None
    except OSError:
        return None


# ───────────── 구독(레이더 API 안에서도 부름) ─────────────
class Reject(Exception):
    pass


def subs_path(data):
    d = os.path.join(data, 'wealth', 'push')
    if not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
        try:
            os.chmod(d, 0o2770)   # 누가 먼저 만들든 그룹 seoks-rq가 함께 씀
        except OSError:
            pass
    return os.path.join(d, 'subs.json')


def check_sub(raw):
    """POST 본문 → {endpoint, keys:{p256dh,auth}, ua}. 표준 PushSubscription.toJSON() 그대로 받음."""
    if len(raw) > 4096:
        raise Reject('너무 큼')
    try:
        j = json.loads(raw.decode('utf-8'))
    except Exception:
        raise Reject('JSON이 아님')
    if isinstance(j, dict) and isinstance(j.get('sub'), dict):
        j = {**j['sub'], 'ua': j.get('ua')}
    ep = str((j or {}).get('endpoint') or '')
    u = urllib.parse.urlparse(ep)
    if u.scheme != 'https' or not u.hostname or not any(u.hostname == h or u.hostname.endswith('.' + h) for h in HOSTS):
        raise Reject('알림 서버 주소가 아님')
    k = j.get('keys') or {}
    try:
        p, a = ub64(k.get('p256dh') or ''), ub64(k.get('auth') or '')
    except Exception:
        raise Reject('키 모양이 틀림')
    if len(p) != 65 or p[0] != 4 or len(a) < 16:
        raise Reject('키 모양이 틀림')
    ua = str(j.get('ua') or '')[:120]
    return {'endpoint': ep, 'keys': {'p256dh': k['p256dh'], 'auth': k['auth']}, 'ua': ua}


def add_sub(data, sub):
    p = subs_path(data)
    S = [s for s in (B.load(p, []) or []) if s.get('endpoint') != sub['endpoint']]
    S.append({**sub, 'at': B.stamp(), 'fails': 0})
    S = S[-MAX_SUBS:]
    B.write(p, S)
    return len(S)


def del_sub(data, endpoint):
    p = subs_path(data)
    S = B.load(p, []) or []
    T = [s for s in S if s.get('endpoint') != endpoint]
    if len(T) != len(S):
        B.write(p, T)
    return len(S) - len(T)


# ───────────── 암호화·VAPID ─────────────
def _hkdf(salt, ikm, info, n):
    import hmac, hashlib
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    return hmac.new(prk, info + b'\x01', hashlib.sha256).digest()[:n]


def encrypt(payload, p256dh, auth, _eph=None, _salt=None):
    """RFC 8291 aes128gcm — 레코드 하나."""
    ec, ser = _ec()
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    ua_pub = ub64(p256dh)
    secret = ub64(auth)
    eph = _eph or ec.generate_private_key(ec.SECP256R1())
    as_pub = eph.public_key().public_bytes(ser.Encoding.X962, ser.PublicFormat.UncompressedPoint)
    shared = eph.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_pub))
    ikm = _hkdf(secret, shared, b'WebPush: info\x00' + ua_pub + as_pub, 32)
    salt = _salt or os.urandom(16)
    cek = _hkdf(salt, ikm, b'Content-Encoding: aes128gcm\x00', 16)
    nonce = _hkdf(salt, ikm, b'Content-Encoding: nonce\x00', 12)
    ct = AESGCM(cek).encrypt(nonce, payload + b'\x02', None)
    return salt + struct.pack('!L', 4096) + bytes([len(as_pub)]) + as_pub + ct


def decrypt(body, ua_priv, auth):
    """시험용 — 받는 쪽(브라우저) 계산을 그대로."""
    ec, ser = _ec()
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt, idlen = body[:16], body[20]
    as_pub, ct = body[21:21 + idlen], body[21 + idlen:]
    ua_pub = ua_priv.public_key().public_bytes(ser.Encoding.X962, ser.PublicFormat.UncompressedPoint)
    shared = ua_priv.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub))
    ikm = _hkdf(auth, shared, b'WebPush: info\x00' + ua_pub + as_pub, 32)
    cek = _hkdf(salt, ikm, b'Content-Encoding: aes128gcm\x00', 16)
    nonce = _hkdf(salt, ikm, b'Content-Encoding: nonce\x00', 12)
    pt = AESGCM(cek).decrypt(nonce, ct, None)
    return pt.rstrip(b'\x00')[:-1]


def vapid_auth(endpoint, priv, pub, ttl=12 * 3600):
    ec, ser = _ec()
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    u = urllib.parse.urlparse(endpoint)
    head = b64u(json.dumps({'typ': 'JWT', 'alg': 'ES256'}, separators=(',', ':')).encode())
    claims = b64u(json.dumps({'aud': f'{u.scheme}://{u.netloc}', 'exp': int(time.time()) + ttl, 'sub': SUB},
                             separators=(',', ':')).encode())
    k = ec.derive_private_key(int.from_bytes(ub64(priv), 'big'), ec.SECP256R1())
    r, s = decode_dss_signature(k.sign(f'{head}.{claims}'.encode(), ec.ECDSA(hashes.SHA256())))
    sig = b64u(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))
    return f'vapid t={head}.{claims}.{sig}, k={pub}'


def send_one(sub, payload, priv, pub, urgency='normal', ttl=86400, opener=None):
    """→ HTTP 상태(201·200 성공, 404·410 구독 사라짐) 또는 0(닿지 못함)."""
    try:
        body = encrypt(json.dumps(payload, ensure_ascii=False).encode('utf-8'), sub['keys']['p256dh'], sub['keys']['auth'])
    except Exception:  # noqa: BLE001 — 키가 깨진 기기 하나가 다른 기기·텔레그램까지 막지 않게(5번이면 등록이 지워짐)
        return 0
    req = urllib.request.Request(sub['endpoint'], data=body, method='POST', headers={
        'Content-Encoding': 'aes128gcm', 'Content-Type': 'application/octet-stream', 'TTL': str(ttl), 'Urgency': urgency,
        'Authorization': vapid_auth(sub['endpoint'], priv, pub)})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


# ───────────── 텔레그램 — 본문 그대로(12/18 05:08 석스님 "텔레그램은 내용을 구체적으로 적어서 보여줘.. 앱 보라고 알림만 보내지 말고")
# 석스님 1:1 봇 대화에 대세·새 추천·행동 요령을 본문 그대로: 계좌 별칭·종목·비중 %·주 수·가격선·까닭. 계좌 번호·원화 잔고·평가 금액·비밀번호는 쓰지 않는다
# (장부 'tg' 칸을 쓰는 쪽 — stance.py·trigger_watch.py·book.py — 이 그 규칙을 지킴, 여기서는 한 번 더 걸러 냄). 길면 4,000자 단위로 나눠 차례로.
TG_MAX = 4000
TG_ORDER = {'stance': 0, 'pick': 1, 'trigger': 2, 'judgment': 3, 'near': 4, 'cal': 5}
_RE = __import__('re')
_ACCT = _RE.compile(r'\b\d+(?:-\d+){1,3}\b')            # 숫자 10자리 넘는 줄표 묶음 = 계좌 번호로 보고 뺌(날짜 2026-12-18은 8자리라 남음)
_NO = _RE.compile(r'(계좌\s*번호[^\n]*)|(평가\s*금액[^\n]*)|(잔고\s*[:：]?\s*[\d,]+\s*원)|(비밀\s*번호[^\n]*)')


def _scrub(s):
    s = _ACCT.sub(lambda m: '(뺌)' if sum(c.isdigit() for c in m.group(0)) >= 10 else m.group(0), str(s or ''))
    return _NO.sub('(뺌)', s)


def tg_body(a):
    """알림 한 줄 → 텔레그램 한 덩이. 'tg' 칸(본문)이 있으면 그대로, 없으면 제목 + 푸시 본문(앱 보라는 말만 보내지 않음)."""
    if a.get('tg'):
        return _scrub(a['tg'])
    head = a.get('title') or LEVEL_KO.get(a.get('level', 'mid'), '알림')
    body = a.get('push') or ''
    return _scrub(head + (f"\n  {body}" if body and body != head else ''))


def tg_text(batch, every=False):
    """보낼 묶음 → 한 글(나누기는 tg_chunks). 대세 카드 → 새 추천 → 걸어 둔 선 닿음 → 판단 → 나머지 순."""
    rows = sorted(batch, key=lambda a: TG_ORDER.get(a.get('kind'), 9))
    parts = [tg_body(a) for a in rows if every or '다시' not in str(a.get('title') or '') or a.get('tg')]
    parts = [p for p in parts if p.strip()]
    if not parts:
        return ''
    head = '자산관리사' + (' — 대세' if any(a.get('kind') == 'stance' for a in batch) else '') + f' ({len(parts)}건)'
    return head + '\n\n' + '\n\n'.join(parts) + '\n\n(seoks.app/wealth/#act)'


def tg_chunks(text, n=TG_MAX):
    """4,000자 단위로 — 덩이(빈 줄) 경계에서 자르고, 한 덩이가 길면 줄에서, 그래도 길면 글자에서."""
    out, cur = [], ''
    for blk in str(text or '').split('\n\n'):
        pieces = [blk] if len(blk) <= n else [blk[i:i + n] for i in range(0, len(blk), n)]
        for pc in pieces:
            add = (cur + '\n\n' + pc) if cur else pc
            if len(add) <= n:
                cur = add
            else:
                if cur:
                    out.append(cur)
                cur = pc
    if cur:
        out.append(cur)
    if len(out) > 1:
        out = [f'({i}/{len(out)}) ' + c if len(c) + 8 <= n + 8 else c for i, c in enumerate(out, 1)]
    return out


def tg_send_all(text, sender=None):
    rs = [(sender or tg_send)(c) for c in tg_chunks(text)]
    return ' · '.join(str(r) for r in rs) if rs else '보낼 글 없음'


def tg_parts(text, sender=None):
    """→ (결과 글, 하나라도 나갔나, 못 나간 조각들). 긴 글이 나뉘어 일부만 나가면 못 나간 조각만 다시 보내게."""
    rs = [(c, (sender or tg_send)(c)) for c in tg_chunks(text)]
    bad = [c for c, r in rs if not _good(r)]
    return ' · '.join(str(r) for _, r in rs) or '보낼 글 없음', len(bad) < len(rs), bad


def tg_send(text, grp=()):
    """12/31부터 텔레그램은 gate.py 한 길. 걸어 둔 선에 닿아 사거나 팔 때가 된 것만 '추천'으로 보내고, 나머지 소식은 앱에만(판단이 바뀐 알림은 tell.py)."""
    try:
        sys.path.insert(0, os.path.join(B.HUB, 'core', 'notify'))
        import gate as N  # noqa
        if not grp or any(a.get('kind') != 'trigger' or a.get('note') for a in grp):
            return N.HELD
        a = grp[0]
        import hashlib
        return N.post('추천', f"push-{a.get('id')}-{hashlib.sha1(text.encode()).hexdigest()[:8]}", {
            '종목': a.get('title'), '앞 판단': '정해 둔 선에 닿으면 움직이기로 하고 기다리던 것', '새 판단': a.get('push') or a.get('title'), '이유': text,
            '숫자': '닿은 선과 지금 값은 위 이유에 함께 적었습니다.', '반대': '이 알림은 미리 정한 선을 잰 것이라 반대 의견은 담겨 있지 않습니다. 정할 때의 반대 의견은 자산관리사의 그 계좌에 있습니다.',
            '다시 볼 때': '다음 종가가 나온 뒤 같은 선을 다시 잽니다.'}).replace('이미 보냄', 'ok (이미 보냄)')
    except Exception as e:  # noqa: BLE001
        return f'실패 {type(e).__name__}'


# ───────────── 보내기 ─────────────
def payload_of(a):
    return {'title': a.get('title') or '자산관리사', 'body': a.get('push') or a.get('title') or '', 'tag': a.get('id'),
            'url': a.get('url') or '/wealth/#alerts', 'level': a.get('level', 'mid')}


def gate_state():
    """가짜 판단 한 줄을 실제 문에 넣어 본 결과."""
    z = AG.guard({'id': 'z', 'kind': 'judgment', 'title': '새 판단 AAA', 'push': 'AAA 절반 매도'})
    return ('열림' if AG.is_open() else '닫힘') + ' · 협의체 글 ' + ('내용까지' if 'AAA' in json.dumps(payload_of(z), ensure_ascii=False) + tg_text([z], True) + said_of(z) else "'앱에서 확인'만")


def live_of(L, hub, t, facts=None):
    """보내는 순간 장부의 트리거를 다시 재는 함수 → live(ids) = {id: {state, fires, ok, acked}}. 자료는 처음 부를 때 한 번만 읽는다."""
    import trigger_watch as TW
    box, got = {}, TW.read_triggers(L)

    def live(ids):
        if 'trs' not in box:
            box['trs'] = [x for x in (got[1] if got else []) if isinstance(x, dict)]
            box['F'] = facts if facts is not None else TW.facts_for(hub, L, box['trs'], t)
            box['stale'] = TW.stale_accounts(L)
            box['F'].setdefault('band', TW.AX.family_now(L))
        out = {}
        for x in box['trs']:
            if str(x.get('id')) in ids:
                same = bool(x.get('hold_sig')) and x['hold_sig'] == TW.hold_sig(box['F'], x)   # 지문이 없으면 계좌를 확인한 적이 없는 것
                out[str(x['id'])] = {'state': x.get('state'), 'fires': {str(v) for v in (x.get('fire_id'), *(x['repeated'] if isinstance(x.get('repeated'), dict) else {}).values()) if v},
                                     'ok': TW.look_at(x, box['F'], box['trs'], box['stale'])['ok'] if same else False, 'acked': x.get('acked'),
                                     'moved': TW.moved(x) or bool(x.get('broken')), 'sig': TW.CC.act_sig(x), 'fire_id': x.get('fire_id'), 'x': x}
        return out
    live.bad = got is None and (os.path.exists(os.path.join(L, 'wealth', 'triggers.json'))   # 못 읽음은 '트리거 없음'이 아님 — 부르는 쪽이 이번 회차를 쉼
                                or any(a.get('src') == 'trigger_watch' for a in B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))))
    return live


def superseded(a, live, st=None):
    """'아직 사고팔지 마세요' 같은 안내인데 그 트리거가 그사이 전부 확인돼 울렸나 — 그러면 옛 안내는 거둔다."""
    if not a.get('note'):
        return False
    sent = (st or {}).get('sent') or {}
    return any(v['state'] == '발동' and v['ok'] is True or any(str((sent.get(i) or {}).get('at') or '') > str(a.get('at') or '') for i in v['fires'])   # 이 안내 뒤에 할 일이 이미 나갔으면(그새 하셨어도) 옛 안내는 거둠
               for v in live(AG.ids_of(a)).values())


def due(L, t=None, live=None, hub=None, ack=None, st=None):
    ack = ack or {}
    t = t or B.now()
    live = live or live_of(L, hub or B.HUB, t)
    st = st if st is not None else B.sent_log(L, t) or {}   # 보내는 회차는 이미 읽은 것을 그대로 — 두 번째 읽기 실패가 '안 보냄'이 되지 않게
    sent = st.get('sent') or {}
    out = []
    for a in B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl')):
        if a.get('id') in sent or a.get('shadow') or a.get('quiet'):
            continue
        if str(a.get('send_at') or '') > t.isoformat(timespec='minutes'):
            continue
        if str(a.get('at') or '') < (t - __import__('datetime').timedelta(days=2)).isoformat(timespec='minutes'):
            continue   # 이틀 넘게 묵은 것은 보내지 않음(밀린 알림 폭탄 막기)
        again = '다시 알림' in str(a.get('title') or '')
        if a.get('kind') == 'trigger' and AG.is_open() and superseded(a, live, st):
            continue
        if a.get('kind') == 'trigger' and not a.get('note'):
            now_ = live(AG.ids_of(a))
            if a.get('id') in ack or any(B.acked(v['x'], ack) for v in now_.values()):
                continue   # 줄 선 뒤에 '봤음'을 눌렀어도 안 나감
            first = [sent.get(v.get('fire_id')) for v in now_.values()]
            if again and (not all(first) or any(str(f.get('at') or '') > (t - __import__('datetime').timedelta(hours=12)).isoformat(timespec='minutes') for f in first)):
                continue   # 처음 알림이 아직 안 갔거나 방금 갔으면 다시 알림을 겹쳐 보내지 않음
        g = AG.guard(a, t, live)
        if g is not a and a.get('kind') == 'trigger' and not a.get('gate') and not a.get('note'):
            if again:
                continue   # 확인 안 된 트리거를 되풀이해 알리지 않음(화면에는 남음)
            got = live(AG.ids_of(a)) if AG.is_open() else {}
            if got and all(v['state'] not in ('발동', AG.NEED) for v in got.values()):
                continue   # 알림을 적은 뒤 풀리거나 닫힘 — 처음부터 안 나간 말이라 거둠
            if now_ and all(v['state'] == '발동' and v.get('fire_id') != a.get('id') for v in now_.values()):
                continue   # 새 울림이 이미 대신함 — '사고팔지 마세요'와 할 일이 함께 가지 않게
            g = {**g, 'id': f"{a['id']}-need"}   # 원래 줄은 남겨 둠 — 나중에 다 확인되면 그때 나감
            if g['id'] in sent:
                continue
        out.append(g)
    return out, st


def said_of(a):
    return f"{a.get('title') or ''} — {a.get('push') or ''}"[:600]


def entering(L, data, got):
    """앱에 넣은 매매가 아직 장부에 안 들어간 계좌의 할 일인가 — 이미 하신 것일 수 있으니 들어갈 때까지 쉼(못 읽으면 넣는 중으로 봄, 12/22 아스트라 7차)."""
    import book
    import cond_check as CC
    import trigger_axis as AX
    p = book.pending_accounts(L, data)
    slow = p and any(AX.is_slow(a) for a in p)   # 가족 비중은 느린 계좌 전부로 셈 — 다른 느린 계좌에 방금 넣은 매매도 기다림(12/22 아스트라 10차)
    return p is None or bool(p) and ('*' in p or any(CC.all_accounts(v['x']) & set(p) or slow and AX.needs_band(v['x']) for v in got.values()))


def said(L, data, hub, i, t=None, live=None):
    """B 실행기가 휴대폰에 한 번 더 띄울 글 — 이미 나간 글이고, 30분 안이고, 지금도 전부 맞을 때만. 아니면 ''."""
    t = t or B.now()
    st = (B.sent_log(L, t) or {}).get('sent') or {}
    r = st.get(i) or {}
    a = next((z for z in B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl')) if z.get('id') == i), None)
    if not r.get('said') or not a or B.acks(data) is None or str(r.get('at') or '') < (t - __import__('datetime').timedelta(minutes=30)).isoformat(timespec='minutes'):
        return ''
    if a.get('kind') == 'trigger' and not a.get('note'):
        live = live or live_of(L, hub, t)
        k = B.acks(data)
        if k is None or not AG.passed(a, t, live) or entering(L, data, live(AG.ids_of(a))) or any(B.acked(v['x'], k) for v in live(AG.ids_of(a)).values()):
            return ''
    return r['said']


TW_SAME = '조금 전에 나갔을 수 있는 같은 할 일 — 이미 하셨으면 넘기세요'


def _good(r):
    r = str(r or '')
    return bool(r) and not any(w in r for w in ('실패', '없음', 'fail'))


def send(L, data, dry=False, opener=None, tg=None, t=None, hub=None, live=None):
    """한 번에 하나만(같은 알림을 두 회차가 함께 집지 않게) — 잠금은 서버 임시 폴더에."""
    import fcntl, hashlib, tempfile
    with open(os.path.join(tempfile.gettempdir(), 'wealth-push-' + hashlib.sha1(os.path.abspath(L).encode()).hexdigest()[:10] + '.lock'), 'w') as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print('자산관리사 알림: 다른 회차가 보내는 중 — 건너뜀')
            return 0
        return _send(L, data, dry, opener, tg, t, hub or B.HUB, live)


def _send(L, data, dry, opener, tg, t, hub, live):
    tnow = t or B.now()
    fresh_live = live is None
    live = live or live_of(L, hub, tnow)
    ack = B.acks(data)
    st = B.sent_log(L, tnow)
    loc = B.sent_local(data)
    bad = '보낸 기록 파일(wealth/turn/push_state.json)을 못 읽음' if st is None else '서버 발송 일지(sent_local.json)를 못 읽음' if loc is None else '봤음 파일(ack.json)을 못 읽음' if ack is None else ''
    trig_bad = not bad and getattr(live, 'bad', False)
    bad = bad or ('트리거 파일(wealth/triggers.json)을 못 읽음' if trig_bad else '')
    if bad:   # 무엇을 이미 보냈는지·보셨는지 모름 — 매매 글이 두 번 나가지 않게 이번 회차는 쉬고 알림
        print(f'자산관리사 알림: {bad} — 보내지 않음', file=sys.stderr)
        if not dry:
            nm, todo = 'wealth-보낸기록깨짐' if st is None or loc is None else 'wealth-트리거파일깨짐' if trig_bad else 'wealth-봤음깨짐', '다음 회차에도 같으면 마지막 멀쩡한 판으로 되돌린다(보낸 기록은 비공개 장부 git 기록).'
            B.alarm(hub, nm, bad, todo, tnow)
            B.leave_alarm(L, 'push', f'{nm}-{tnow:%m%d}', B.alarm_body(bad + ' — 매매 알림이 두 번 나가지 않게 이번 회차는 쉼', todo, tnow), tnow)
        return 0
    st.setdefault('sent', {})
    for i, z in loc.items():   # 나갔는데 장부에 못 올라간 것 — 다시 안 나가게
        if z.get('done') and i not in st['sent']:
            st['sent'][i] = {'at': z.get('at'), 'web': 0, 'tg': '서버 일지', 'said': ''}
    batch, st = due(L, tnow, live, hub, ack, st)

    def note_try(a, done, twice=False):   # 보내기 바로 앞(done=False)과 나간 바로 뒤(True)에 서버 폴더에 적음. 못 적으면 예외 — 적지 못하는 채로 보내지 않음
        if dry or a.get('kind') != 'trigger':
            return
        cut_ = (tnow - __import__('datetime').timedelta(days=6)).isoformat(timespec='minutes')
        for k in [k for k, z in loc.items() if str(z.get('at')) < cut_]:
            loc.pop(k)
        old = loc.get(a['id']) or {}
        loc[a['id']] = {'at': twice and old.get('at') or B.stamp(tnow), 'done': bool(done or old.get('done')), **({'twice': True} if twice or old.get('twice') else {})}
        subs_path(data)   # 폴더
        B.write(os.path.join(data, 'wealth', 'push', 'sent_local.json'), loc)

    def maybe(a):   # 앞 회차에 보내다 멈췄거나 응답을 못 받음 — 나갔을 수도 있으니 처음 듣는 말처럼 하지 않음
        if a.get('kind') != 'trigger' or a.get('note') or a['id'] not in loc or TW_SAME in str(a.get('push')):
            return a
        b = {**a, 'push': f"{TW_SAME} · {a.get('push') or ''}", **({'tg': f"{TW_SAME}\n{a['tg']}"} if a.get('tg') else {})}
        return {**b, 'body': B.body_sig(b)} if a.get('body') == B.body_sig(a) else b   # 원래 글이 그대로일 때만 새 지문
    batch = [maybe(a) for a in batch]
    if not dry and any(a.get('kind') == 'trigger' and not a.get('note') for a in batch):   # 화면 입력이 걸려 할 일이 쉬는 것이 길어지면 조용히 두지 않음
        import book
        p = book.pending_accounts(L, data)
        if p is None or any(v < (tnow - __import__('datetime').timedelta(minutes=30)).isoformat(timespec='minutes') for v in p.values()):
            what, todo = '화면에서 넣은 매매가 30분 넘게 장부에 안 들어감 — 그동안 그 계좌의 할 일 알림이 쉼', '서버 작업 wealth-book의 기록과 자료 폴더 wealth/in/book_ops.jsonl(.bad)을 본다. 못 넣은 것은 다시 넣은 뒤 .bad에서 그 줄을 지워야 풀린다.'
            B.alarm(hub, 'wealth-입력밀림', what, todo, tnow)
            B.leave_alarm(L, 'push', f'wealth-입력밀림-{tnow:%m%d}', B.alarm_body(what, todo, tnow), tnow)
    stp = os.path.join(L, 'wealth', 'turn', 'push_state.json')

    def still(a):   # 보낼 때마다 바로 앞에서 장부·자료·봤음을 새로 읽어 다시 확인
        if a.get('kind') != 'trigger':
            return bool(a.get('note')) or AG.passed(a, t or B.now(), live)
        lv = live_of(L, hub, t or B.now()) if fresh_live and not dry else live
        if a.get('note'):
            return not getattr(lv, 'bad', False) and not (AG.is_open() and superseded(a, lv, st))
        k = B.acks(data)
        return k is not None and AG.passed(a, t or B.now(), lv) and not entering(L, data, lv(AG.ids_of(a))) and not any(B.acked(v['x'], k) or v['x'].get('stage') == 'back' and not v['x'].get('fired_say') for v in lv(AG.ids_of(a)).values())   # 울린 뒤 선 밖으로 되돌아왔으면(화면은 '다시 닿을 때') 처음 글을 보내지도 되풀이하지도 않음
    again = [x for x in st.get('tg_again', []) if x['at'] <= tnow.isoformat(timespec='minutes')]
    if again and not dry:   # 텔레그램 한 번 더 — 적어 둔 글이 아니라 알림 줄로, 한 건씩 보내기 직전에 전부 다시 확인(봤음·계좌 바뀜·조건 풀림이면 안 나감)
        late = (tnow - __import__('datetime').timedelta(minutes=30)).isoformat(timespec='minutes')
        more = (tnow + __import__('datetime').timedelta(minutes=5)).isoformat(timespec='minutes')
        for x in again:
            st['tg_again'] = [z for z in st['tg_again'] if z is not x]
            a = x.get('rec')
            if isinstance(a, dict) and (loc.get(a.get('id')) or {}).get('twice') and not x.get('parts'):
                a = None   # 5분 뒤 한 번 더까지 나갔는데 장부에 못 올라간 것 — 세 번째는 안 보냄
            if isinstance(a, dict) and str(x.get('first') or x['at']) >= late and a.get('id') not in (B.acks(data) or {}):
                if still(a):
                    body = '자산관리사: 행동 알림 다시\n\n' + tg_body(a) + ('\n\n(조금 전 알림과 같은 할 일입니다 — 이미 하셨으면 넘기세요)' if a.get('kind') == 'trigger' and not a.get('note') else '')
                    got_ = [tg_parts(p, tg) for p in x.get('parts') or [body]]
                    left = [c for g in got_ for c in g[2]]
                    if any(g[1] for g in got_):
                        note_try(a, True, twice=True)
                    if left:
                        st['tg_again'].append({**x, 'parts': left, 'first': x.get('first') or x['at'], 'at': more})
                elif a.get('kind') == 'trigger' and not a.get('note'):   # 새 종가를 기다리는 몇 분일 수 있음 — 30분 안에는 버리지 않고 다시 봄
                    st['tg_again'].append({**x, 'first': x.get('first') or x['at'], 'at': more})
            B.write(stp, st, mode=0o644)   # 뒤에서 멈춰도 다시 안 나가게 곧바로
    if not batch:
        print('자산관리사 알림: 보낼 것 없음' + (' · 텔레그램 다시 확인' if again else ''))
        return 0
    subs = B.load(subs_path(data), []) or []
    pv, pb = vapid(data) if subs else (None, None)
    st.setdefault('sent', {})
    lost, told, oks, dead, miss, hit = [], [], 0, set(), set(), set()
    every = not subs   # 앱을 받는 기기가 없으면 다시 알림도 텔레그램으로
    news = [a for a in batch if a.get('kind') != 'trigger']
    groups = ([news] if news and len(tg_text(news, every)) <= TG_MAX else [[a] for a in news]) + [[a] for a in batch if a.get('kind') == 'trigger']
    later = (tnow + __import__('datetime').timedelta(minutes=5)).isoformat(timespec='minutes')
    for grp in groups:   # 할 일은 한 건씩, 소식은 한 통으로 — 일부만 실패해도 나간 것이 다시 나가지 않게
        web = {}
        for i, s in enumerate(subs):
            for a in grp:
                if i in dead or not still(a):
                    continue
                note_try(a, False)
                code = 201 if dry else send_one(s, payload_of(a), pv, pb, 'high' if a.get('level') == 'strong' else 'normal', opener=opener)
                if code in (200, 201, 202):
                    oks += 1
                    web[a['id']] = web.get(a['id'], 0) + 1
                    note_try(a, True)
                    hit.add(i)
                    if not dry:   # 한 기기로 나가면 곧바로 적음 — 다음 기기 앞에서 멈춰도 앱에 두 번 가지 않고, 텔레그램은 5분 뒤에 감
                        if web[a['id']] == 1 and tg_text([a], every):
                            st.setdefault('tg_again', []).append({'at': later, 'rec': a, 'first': tnow.isoformat(timespec='minutes')})
                        st['sent'][a['id']] = {'at': B.stamp(tnow), 'web': web[a['id']], 'tg': '', 'said': said_of(a)}
                        B.write(stp, st, mode=0o644)
                elif code in (404, 410):
                    dead.add(i)
                else:
                    miss.add(i)
        text = tg_text(grp, every or not any(web.values()))
        valid = all(still(a) for a in grp)
        if text and valid:
            for a in grp:
                note_try(a, False)
        r, went, left = ('건너뜀(시험)', False, []) if dry else ('앱만', False, []) if not text else ('그사이 조건이 바뀜', False, []) if not valid else tg_parts(text, tg or (lambda c, g=grp: tg_send(c, g)))
        told.append(r)
        if dry:
            continue
        for a in grp:
            if went:
                note_try(a, True)
            st['tg_again'] = [z for z in st.get('tg_again') or [] if (z.get('rec') or {}).get('id') != a['id']]
            if not went and not web.get(a['id']):   # 어디로도 못 나감 — 보낸 것으로 적지 않고 다음 회차에 다시(이틀까지)
                if valid and text:
                    lost.append(a['id'])
                continue
            st['sent'][a['id']] = {'at': B.stamp(tnow), 'web': web.get(a['id'], 0), 'tg': str(r)[:40], 'said': said_of(a) if valid else ''}
            if text and (not went or valid and a.get('loud')):   # 강한 알림은 5분 뒤 한 번 더(12/10 석스님 "도저히 모를 수가 없게"). 앱만 가고 텔레그램이 안 갔어도
                st['tg_again'].append({'at': later, 'rec': a, 'first': tnow.isoformat(timespec='minutes')})
        if went and left:   # 나뉜 글의 못 나간 조각만 다시
            st['tg_again'] = [z for z in st['tg_again'] if (z.get('rec') or {}).get('id') != grp[0]['id']] + [{'at': later, 'rec': grp[0], 'parts': left, 'first': tnow.isoformat(timespec='minutes')}]
        B.write(stp, st, mode=0o644)
    for i in miss - hit:   # 한 회차에 여러 건이 막혀도 한 번으로 — 잠깐 장애로 기기 등록이 지워지지 않게
        subs[i]['fails'] = int(subs[i].get('fails') or 0) + 1
    for i in hit:
        subs[i]['fails'] = 0
    keep = [s for i, s in enumerate(subs) if i not in dead and int(s.get('fails') or 0) < 5]
    gone = len(subs) - len(keep)
    if not dry and subs:
        B.write(subs_path(data), keep)
    sent, tgr = st['sent'], ' · '.join(sorted(set(map(str, told))))
    cut = (tnow - __import__('datetime').timedelta(days=4)).isoformat(timespec='minutes')
    if len(sent) > 400:   # 다시 보낼 수 있는 기간(이틀)이 넉넉히 지난 기록만 정리
        for k in [k for k, v in sent.items() if str(v.get('at')) < cut]:
            sent.pop(k)
    if not dry:
        B.write(stp, st, mode=0o644)
        if lost:
            title, letter = f'wealth-알림못보냄-{tnow:%m%d}', f"""# 자산관리사 알림이 어디로도 못 나감 ({tnow:%Y-%m-%d %H:%M})
- 보낸 곳: 서버 wealth-push(자동) · 받는 곳: hq · 급함: 즉시 · 종류: 경보
- 알림 {len(lost)}건이 앱 푸시·텔레그램 모두 실패. 보낸 것으로 적지 않아 다음 회차에 다시 보낸다.
- 할 일: 서버 텔레그램 비밀값과 구독 기기를 본다.

## 막힌 것
없음
"""
            B.task_file(hub, 'hq', title, letter, tnow)
            B.leave_alarm(L, 'push', title, letter, tnow)
    print(f'자산관리사 알림: {len(batch) - len(lost)}건 · 못 보냄 {len(lost)} · 웹 푸시 성공 {oks}(기기 {len(keep)}, 지운 구독 {gone}) · 텔레그램 {tgr}')
    return len(batch) - len(lost)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['send', 'keygen', 'ping', 'said'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--data', default='/srv/seoks/state/radar-data')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--id', default='')
    a = ap.parse_args()
    if a.cmd == 'said':
        print(said(os.path.abspath(a.ledger), a.data, os.path.abspath(a.hub), a.id) or '보내지 않음')
        return
    if a.cmd == 'keygen':
        _, pb = vapid(a.data)
        print(f'공개 키: {pb}')
        return
    if a.cmd == 'ping':
        pv, pb = vapid(a.data)
        for s in B.load(subs_path(a.data), []) or []:
            print(send_one(s, {'title': '자산관리사', 'body': '알림 시험 — 이 알림이 보이면 켜진 거예요', 'url': '/wealth/', 'tag': 'ping'}, pv, pb))
        return
    vapid(a.data)   # 키가 없으면 미리 만들어 둠(화면이 구독할 수 있게)
    send(os.path.abspath(a.ledger), a.data, dry=a.dry, hub=os.path.abspath(a.hub))
    g = gate_state()
    print('알림 문:', g)
    st = B.sent_log(a.ledger)
    if not a.dry and st and st.get('gate') != g:   # 바뀔 때만 장부에 — 서버가 지금 어느 문으로 보내는지 밖에서 볼 수 있게
        st['gate'] = g
        B.write(os.path.join(a.ledger, 'wealth', 'turn', 'push_state.json'), st, mode=0o644)


if __name__ == '__main__':
    main()
