#!/usr/bin/env python3
"""석스 브리프 정시 공개 (서버 작업 brief-release 화~토 08:27 KST · brief-lock 뒤, 2026-12-07 C 서버).

옛 core/bridge/release.py를 계약(core/brief/CONTRACT.md 1·2·11절)대로 경로만 바꿔 본뜸:
  읽기  core/brief/locked/<판>.json         (lock.py --lock)
  쓰기  core/brief/editions/<판>.json       공개 판 한 파일(state published·no·published_at·late)
        core/brief/editions/index.json      {updated, editions:[{edition,no,asof,title,summary,published_at,late,revised}]} 최신이 맨 앞
        core/brief/hub.json                 가판대 카드(hub 어댑터) {key:"<판>|제N호",date,label:"제N호",title,summary,link:"/brief/",publishedAt}
        core/brief/vault/<판>.json          보유 암호문 — 서버 비밀값 BRIEF_LOCK_PASS와 seoks-ledger brief/lock/<판>.json이 둘 다 있을 때만
잠근 판이 없거나 이미 공개됐으면 아무것도 하지 않는다(끝 코드 0). 코드 자동판은 만들지 않는다.
08:27 전에는 공개하지 않는다(lock 뒤 바로 불려도 기다림 — 08:27 정시 작업이 냄). 늦게 잠긴 판(창간호)은 잠기는 즉시 공개하고 late:true.
시험 모드(today.py rehearsal)면 rehearsal/<판>/locked.json → edition.json 사본만(공개 칸·index·hub 안 건드림).

    python3 core/brief/tools/release.py              # 오늘(KST) 판
    python3 core/brief/tools/release.py 2026-12-08   # 날짜 지정
    python3 core/brief/tools/release.py --unpublish <판> | --republish <판>   # 전략실 내리기(core/publish/down/) — core/tools/publish.py down이 부름
    --out 폴더 · --now 2026-12-08T08:27 · --ledger seoks-ledger 폴더   (시험·서버)
"""
import base64
import datetime as dt
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
ON_TIME = dt.time(8, 27)
PUBLISH_AT = dt.time(8, 30)


def _arg(a, name, d=None):
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else d


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def title_of(doc):
    f = doc.get('front') or {}
    m = f.get('meaning') if isinstance(f.get('meaning'), dict) else {}
    return (m.get('line') or '').strip()


def summary_of(doc):
    return ((doc.get('front') or {}).get('summary') or '').strip()


def write_index_hub(doc, out, now, revised=None):
    """editions/index.json·hub.json을 이 판으로 맞춘다(공개·수정판 공통, 계약 11절)."""
    bd = os.path.join(out, 'core', 'brief')
    ed = doc['edition']
    ip = os.path.join(bd, 'editions', 'index.json')
    idx = jload(ip, {}) or {}
    rows = {x['edition']: x for x in idx.get('editions', []) if isinstance(x, dict) and x.get('edition')}
    old = rows.get(ed) or {}
    rows[ed] = {'edition': ed, 'no': doc.get('no'), 'asof': doc.get('asof'), 'title': title_of(doc), 'summary': summary_of(doc),
                'published_at': doc.get('published_at'), 'late': bool(doc.get('late')), 'revised': revised or old.get('revised')}
    eds = sorted(rows, reverse=True)
    jsave(ip, {'updated': now.isoformat(timespec='minutes'), 'editions': [rows[e] for e in eds]})
    if ed != eds[0]:
        return  # 지난 호 수정판이면 카드는 그대로
    pub = doc.get('published_at') or now.isoformat(timespec='minutes')
    no = doc.get('no')
    hub = {'key': f'{ed}|제{no}호', 'date': ed, 'label': f'제{no}호', 'title': title_of(doc), 'summary': summary_of(doc), 'link': '/brief/',
           'publishedAt': dt.datetime.fromisoformat(pub).astimezone(dt.timezone.utc).isoformat(timespec='seconds')}
    jsave(os.path.join(bd, 'hub.json'), hub)


def _gate():
    sys.path.insert(0, os.path.join(ROOT, 'core', 'publish'))
    import gate
    return gate


def move(ed, up, out=ROOT, now=None):
    """전략실 내리기: editions/<판>.json ↔ core/brief/down/<판>.json, 목록·가판대 카드도 맞춤. 표시와 맞지 않으면 아무것도 안 함."""
    now = now or dt.datetime.now(KST)
    if _gate().downed(out, 'brief', ed)[0] == up:
        print('전략실 내리기 표시와 맞지 않음 — 아무것도 안 함')
        return 1
    bd = os.path.join(out, 'core', 'brief')
    a, b = (os.path.join(bd, d, f'{ed}.json') for d in (('down', 'editions') if up else ('editions', 'down')))
    doc = jload(a)
    if not isinstance(doc, dict):
        print(f'옮길 판이 없음({os.path.relpath(a, out)})')
        return 1
    if up:
        rev = doc.pop('down_revised', None)
        jsave(b, doc)
        os.remove(a)
        write_index_hub(doc, out, now, revised=rev)
    else:
        ip = os.path.join(bd, 'editions', 'index.json')
        rows = [x for x in (jload(ip, {}) or {}).get('editions', []) if isinstance(x, dict)]
        rev = next((x.get('revised') for x in rows if x.get('edition') == ed), None)
        jsave(b, dict(doc, down_revised=rev) if rev else doc)   # 되올릴 때 목록의 '고침' 표시를 잃지 않게
        os.remove(a)
        rows = [x for x in rows if x.get('edition') != ed]
        jsave(ip, {'updated': now.isoformat(timespec='minutes'), 'editions': rows})
        prev = jload(os.path.join(bd, 'editions', f"{rows[0]['edition']}.json")) if rows else None
        if prev:
            write_index_hub(prev, out, now)   # 가판대 카드는 남은 최신 판으로
    print(f'석스 브리프 {ed} ' + ('되올림' if up else '내림 — 목록에서 빼고 core/brief/down/으로'))
    return 0


def selftest():
    import tempfile
    global today_info, numcheck_gate
    out = tempfile.mkdtemp()
    nc, numcheck_gate = numcheck_gate, lambda *a: ('', True)   # 시험이 실제 점검 장부·편지함을 건드리지 않게
    old, today_info = today_info, lambda now, ed: {'date': ed or now.date().isoformat(), 'publish': True, 'rehearsal': False}
    try:
        p = lambda *x: os.path.join(out, 'core', *x)   # noqa: E731
        G = _gate()
        for d in (('publish', 'ok'), ('publish', 'stop'), ('publish', 'down'), ('notify', 'out')):
            os.makedirs(p(*d))
        jsave(p('publish', 'gate.json'), {'on': ['brief']})
        doc = lambda ed, t: {'edition': ed, 'asof': ed, 'front': {'summary': '요약', 'meaning': {'line': t}, 'hot': [1]}, 'brief': {'regime': 'x'}, 'checks': {'ok': True}}   # noqa: E731
        A, B = '2026-12-19', '2026-12-22'
        for ed, t in ((A, '앞 판'), (B, '오늘 판')):
            jsave(p('brief', 'locked', f'{ed}.json'), doc(ed, t))
        at = lambda ed, h, m: dt.datetime.fromisoformat(f'{ed}T{h:02d}:{m:02d}').replace(tzinfo=KST)   # noqa: E731
        go = lambda ed, h=8, m=27: (release(ed, out, at(ed, h, m)), os.path.exists(p('brief', 'editions', f'{ed}.json')))   # noqa: E731
        okw = lambda ed, **k: jsave(p('publish', 'ok', f'brief-{ed}.json'), dict({'ok': True, 'by': '전략실 승인기', 'sha': G.sha_of(out, 'brief', ed)}, **k))   # noqa: E731
        T = [go(A) == (1, False), len(os.listdir(p('notify', 'out'))) == 1]          # 허락이 없으면 08:27에도 안 나가고 텔레그램 한 줄
        okw(A, by='관문')
        T.append(go(A) == (1, False))                                                # 앱이 쓴 허락은 무시
        okw(A, ok=False)
        T.append(go(A) == (1, False))                                                # 보류
        okw(A)
        jsave(p('publish', 'stop', 'brief.json'), {'stop': True})
        T.append(go(A) == (0, False))                                                # 멈춤
        os.remove(p('publish', 'stop', 'brief.json'))
        T += [go(A, 8, 21) == (0, False), go(A) == (0, True)]                        # 정시 전엔 기다리고, 허락이면 나감
        okw(B)
        T += [go(B) == (0, True), jload(p('brief', 'hub.json'))['key'] == f'{B}|제2호']
        was = jload(p('brief', 'editions', 'index.json'))['editions']
        T.append(move(B, False, out) == 1)                                           # 표시가 없으면 안 내림
        jsave(p('publish', 'down', f'brief-{B}.json'), {'down': True})
        T += [move(B, False, out) == 0, not os.path.exists(p('brief', 'editions', f'{B}.json')), jload(p('brief', 'hub.json'))['key'] == f'{A}|제1호',
              [x['edition'] for x in jload(p('brief', 'editions', 'index.json'))['editions']] == [A], go(B) == (0, False)]
        os.remove(p('publish', 'down', f'brief-{B}.json'))
        T += [move(B, True, out) == 0, jload(p('brief', 'editions', 'index.json'))['editions'] == was, jload(p('brief', 'hub.json'))['key'] == f'{B}|제2호']
    finally:
        today_info, numcheck_gate = old, nc
    print(f'release 시험 통과 {len(T)}' if all(T) else ('틀림', [i for i, x in enumerate(T) if not x]))
    return 0 if all(T) else 1


def vault(ed, out, ledger):
    """보유 평문(seoks-ledger brief/lock/<판>.json) → 공개 암호문 core/brief/vault/<판>.json(PBKDF2-SHA256 25만 번 + AES-GCM, dangol lock.js와 같은 꼴).
    열쇠(BRIEF_LOCK_PASS)나 평문이 없으면 만들지 않는다(화면은 칸을 숨김). 반환: 만들었나."""
    pw = os.environ.get('BRIEF_LOCK_PASS') or ''
    src = os.path.join(ledger, 'brief', 'lock', f'{ed}.json') if ledger else None
    if not pw or not src or not os.path.exists(src):
        return False
    try:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    except ImportError:
        print('[알림] cryptography 없음 — 암호문 안 만듦')
        return False
    import unicodedata
    salt, iv, it = os.urandom(16), os.urandom(12), 250000
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=it).derive(unicodedata.normalize('NFC', pw).encode())
    ct = AESGCM(key).encrypt(iv, open(src, 'rb').read(), None)
    b = lambda x: base64.b64encode(x).decode()  # noqa: E731
    jsave(os.path.join(out, 'core', 'brief', 'vault', f'{ed}.json'), {'v': 1, 'kdf': 'PBKDF2-SHA256', 'iter': it, 'salt': b(salt), 'iv': b(iv), 'ct': b(ct)})
    return True


def today_info(now, ed_arg):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import today as T  # noqa: E402
        out, _ = T.judge(now, dt.date.fromisoformat(ed_arg) if ed_arg else None, 'brief')
        return out
    except Exception:  # noqa: BLE001
        return {'date': ed_arg or now.date().isoformat(), 'publish': True, 'rehearsal': False}


def numcheck_gate(doc, lp, reh=False):
    """공개 직전 화면 숫자 ↔ 공동 풀 대조(core/tools/numcheck.py, 12/9 수치 자동화 4). 어긋난·출처 없는 칸만 '확인 중'으로 바꾸고
    hq 편지(급함: 즉시) — 판은 멈추지 않는다(브리프 규칙). 결과는 core/ops/numcheck/<날짜>.json.
    대조를 하지 못했으면(도구 고장, 시세 풀 없음) (글, False) — 공개하지 않는다(12/28 대협의회: 대조하지 못한 판은 통과가 아니다). → (알림 글, 공개해도 되는가)"""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
        import numcheck
        import numfill
        if not numfill.pool_here() and not reh:
            return '숫자 대조를 하지 못함: 시세 풀이 없음', False
        res = numcheck.check_doc(doc, 'brief')
        held = numcheck.mark(doc, res) if not res['ok'] else []
        if not reh:
            numcheck.write_day(res, lp)
            if not res['ok']:
                numcheck.letter(res, os.path.relpath(lp, ROOT), held)
        return f"숫자 대조 {res['total']}칸 · {res['count']}" + (f" · 확인 중 {held}" if held else ''), True
    except Exception as e:  # noqa: BLE001
        return f'숫자 대조를 하지 못함: {type(e).__name__}: {str(e)[:160]}', reh


def release(ed=None, out=ROOT, now=None, ledger=None, force=False):
    now = now or dt.datetime.now(KST)
    td = today_info(now, ed)
    ed = td['date']
    bd = os.path.join(out, 'core', 'brief')
    reh = bool(td.get('rehearsal'))
    wr = td.get('write_root') or ''
    lp = os.path.join(out, wr, 'locked.json') if reh else os.path.join(bd, 'locked', f'{ed}.json')
    ep = os.path.join(out, wr, 'edition.json') if reh else os.path.join(bd, 'editions', f'{ed}.json')
    lk = jload(lp)
    if not lk:
        print(f'잠근 판 없음({ed}) — 할 일 없음')
        return 0
    if os.path.exists(ep):
        print(f'이미 공개됨({ed}) — 할 일 없음')
        return 0
    if not reh and not force and now.date().isoformat() == ed and now.time() < ON_TIME:
        print(f'정시 전({now:%H:%M}) — 08:27 brief-release가 공개')
        return 0
    if not (lk.get('checks') or {}).get('ok', True):
        print('잠근 판 checks.ok가 false — 공개하지 않음(lock.py가 다시 잠글 것)')
        return 1
    miss = [k for k, v in (('front.summary', summary_of(lk)), ('meaning.line', title_of(lk)), ('hot', (lk.get('front') or {}).get('hot')),
                           ('brief.regime', (lk.get('brief') or {}).get('regime'))) if not v]
    if miss and not (lk.get('checks') or {}).get('deadline'):
        print(f'잠근 판에 {"·".join(miss)}가 없음 — 공개하지 않음')
        return 1
    if miss:
        print(f'마감 잠금 판 — {"·".join(miss)} 빠진 채 공개(석스님 12/7 20:15 결정)')
    idx = jload(os.path.join(bd, 'editions', 'index.json'), {}) or {}
    have = [x.get('edition') for x in idx.get('editions', []) if isinstance(x, dict) and (x.get('edition') or '') < ed]
    have += [f for f in (os.listdir(os.path.join(bd, 'down')) if os.path.isdir(os.path.join(bd, 'down')) else []) if f.startswith('20') and f[:10] < ed]   # 내린 판도 번호는 차지
    doc = dict(lk)
    doc['no'] = lk.get('no') or len(have) + 1
    doc['state'] = 'published'
    pub = max(now, dt.datetime.combine(now.date(), PUBLISH_AT, tzinfo=KST)) if now.date().isoformat() == ed else now
    doc['published_at'] = pub.isoformat(timespec='minutes')  # 정시면 08:30, 늦으면 실제 시각
    doc['late'] = now.date().isoformat() == ed and now.time() > PUBLISH_AT
    real = not reh and (os.path.abspath(out) == ROOT or os.path.exists(os.path.join(out, 'core', 'publish', 'gate.json')))   # 사본 폴더(--out) 시험은 문을 안 봄
    if real:   # 12/20 석스님 — 전략실 허락이 없으면 안 냄(예비 허락 없음). 허락이 늦게 오면 서버가 ok 파일을 보고 다시 부름
        gate = _gate()
        yes, why = gate.allowed(out, 'brief', ed)
        if not yes:
            halt = gate.stopped(out, 'brief', ed)[0] or gate.downed(out, 'brief', ed)[0]
            print(why + ' — 공개하지 않음')
            if halt:
                gate.log(out, 'brief', ed, '멈춤(전략실)', why)
            else:
                gate.tell(out, f'공개못함-brief-{ed}', f'석스 브리프 {ed} — 전략실 허락이 없어 {now:%H:%M}에 공개하지 않음. {why[:160]}')
            return 0 if halt else 1
    nc, checked = numcheck_gate(doc, lp, reh or not real)
    print(nc)
    if not checked:
        gate.tell(out, f'공개못함-숫자대조-{ed}', f'석스 브리프 {ed} — {nc}. {now:%H:%M}에 공개하지 않음. 고치면 다음 차례에 나감')
        return 1
    if reh:
        doc['rehearsal'] = True
        jsave(ep, doc)
        print(f"시험 공개 · {os.path.relpath(ep, out)} 제{doc['no']}호(사본 — 공개 칸·hub 안 건드림)")
        return 0
    vt = vault(ed, out, ledger)
    if vt:
        doc.setdefault('brief', {})['locked_seat'] = {'vault': f'core/brief/vault/{ed}.json'}
    else:
        (doc.get('brief') or {}).pop('locked_seat', None)  # 열쇠 전엔 칸 자체를 넣지 않음(계약 4절)
    jsave(ep, doc)
    write_index_hub(doc, out, now)
    if real:
        gate.log(out, 'brief', ed, '공개')
    print(f"공개 · {ed} 제{doc['no']}호 · editions·index·hub.json{' · vault' if vt else ''} {now:%H:%M}"
          + (' · 늦음(late)' if doc['late'] else '') + (' · 판단 빠짐(규칙값)' if (doc.get('brief') or {}).get('by') == '규칙값' else ''))
    # 12/9 14:20 석스님 18번: Lens는 오늘 판과 겹치지 않는 논리 3개만(lens_pick.py — 실패해도 공개는 그대로)
    if os.path.abspath(out) == os.path.abspath(ROOT):
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import lens_pick
            r = lens_pick.run(ed)
            print(f"Lens 고르기 · 보임 {r.get('show')} · 겹쳐 뺌 {r.get('skipped')} · 넘김 {r.get('carry')}" if r.get('ok') else f"Lens 고르기 건너뜀: {r.get('why')}")
        except Exception as e:  # noqa: BLE001
            print(f'Lens 고르기 실패(공개는 됨): {type(e).__name__}: {e}'[:200])
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        sys.exit(selftest())
    if a[:1] in (['--unpublish'], ['--republish']) and len(a) > 1:
        sys.exit(move(a[1], a[0] == '--republish'))
    now = dt.datetime.fromisoformat(_arg(a, '--now')).replace(tzinfo=KST) if _arg(a, '--now') else dt.datetime.now(KST)
    pos = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] not in ('--out', '--now', '--ledger'))]
    out = os.path.abspath(_arg(a, '--out')) if _arg(a, '--out') else ROOT
    led = _arg(a, '--ledger') or os.environ.get('LEDGER_DIR')
    sys.exit(release(pos[0] if pos else None, out, now, led, '--force' in a))
