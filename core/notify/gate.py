#!/usr/bin/env python3
"""텔레그램으로 나가는 단 하나의 문 (2026-12-31 석스님).

석스님 말씀: "텔레그램은 그냥 모니터링 도구로 쓸게", "내가 승인할 것이 있다면 그것 알려주고.. 자산관리사에서 추천이 바뀌거나 …
뭘 사라 마라 하는 게 생기면 자세히 안내하는 정도면 충분할듯", "안내할 때는 링크만 보내지 말고 내용을 알려줘", "고장은 당연히 알려야지",
"내가 알아야 하거나 조치를 취해야 하는것들은 바로바로 알려줘야지".

나가는 것은 넷뿐이고, 칸이 비면 나가지 않는다.
  승인  무엇, 왜, 승인하면, 추천            (더할 수 있는 칸: 보기, 하는 곳)
  추천  종목, 앞 판단, 새 판단, 이유, 숫자, 반대, 다시 볼 때    (더할 수 있는 칸: 계좌)
  고장  무엇, 영향, 하는 중, 하실 일
  리포트  무엇, 내용, 빠진 까닭, 나중에    (더할 수 있는 칸: 여는 곳)  석스님이 챙기라고 하신 리포트가 Daily에 안 실렸을 때만(1/2 06:34 "탈락하면 내게 어떤 내용인데 탈락했다고 알려줘")
나머지 글은 상황실 「상황실 대화」에 한 줄로 남는다(note). 어느 작업이든 텔레그램 주소를 직접 부르지 않고 이 파일을 거친다(test_gate_only.py가 막음).

  파이썬   import gate; gate.post('승인', '열쇠', {'무엇': …, '왜': …, '승인하면': …, '추천': …})
           gate.outage('열쇠', {...}) / gate.clear('열쇠')      고장은 풀릴 때까지 한 번, 풀리면 한 번
  파일     core/notify/out/<이름>.md (공개 저장소이니 종목, 비밀은 쓰지 않음)
             종류: 승인
             열쇠: soje-0101
             무엇: …      (칸 이름과 쌍점, 이어지는 줄은 앞 칸에 붙음)
  명령     python3 core/notify/gate.py todo --file command/workroom/todo.json     상황실 「석스님이 하실 일」의 새 줄을 승인으로
           python3 core/notify/gate.py sample                                    종류마다 보기(보내지 않음)

받는 곳은 석스님 1:1 대화(TELEGRAM_CHAT_ID)뿐이다. 번호가 음수면 여럿이 보는 방이라 보내지 않는다. 밤에도 미루지 않는다(승인만 22~05시에는 소리 없이).
같은 열쇠는 한 번만. 보낸 기록은 서버 $RUNNER_ROOT/state/notify_gate.json(저장소에 올리지 않음)."""
import argparse, contextlib, datetime as dt, hashlib, json, os, re, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
NEED = {'승인': ('무엇', '왜', '승인하면', '추천'),
        '추천': ('종목', '앞 판단', '새 판단', '이유', '숫자', '반대', '다시 볼 때'),
        '고장': ('무엇', '영향', '하는 중', '하실 일'),
        '리포트': ('무엇', '내용', '빠진 까닭', '나중에')}
MORE = {'승인': ('보기', '하는 곳'), '추천': ('계좌',), '고장': (), '리포트': ('여는 곳',)}
HEAD = {'승인': '[승인하실 것]', '추천': '[자산관리사]', '고장': '[고장]', '리포트': '[안 실은 리포트]'}
LABEL = {'승인하면': '승인하시면', '하는 곳': '하시는 곳', '하는 중': '지금 하는 일', '영향': '석스님께 미치는 영향', '반대': '반대 근거'}
MAX = 3900
HELD = 'ok (상황실에만)'
SECRET = [r'github_pat_\w{20,}', r'gh[pousr]_[A-Za-z0-9]{20,}', r'sk-[\w-]{16,}', r'AIza[\w-]{20,}', r'\b\d{6,}:[\w-]{20,}', r'(?i)bearer\s+\S{16,}']


def now():
    return dt.datetime.now(KST)


def sdir():
    r = os.environ.get('NOTIFY_STATE') or (os.path.join(os.environ['RUNNER_ROOT'], 'state') if os.environ.get('RUNNER_ROOT') else '/srv/seoks/state')
    return r if os.path.isdir(r) else None


def _load(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


@contextlib.contextmanager
def state():
    """보낸 기록. 여러 작업이 함께 써도 겹치지 않게 잠그고, 끝날 때 적는다."""
    d = sdir()
    if not d:
        yield {'sent': {}, 'open': {}}
        return
    import fcntl
    p = os.path.join(d, 'notify_gate.json')
    with open(p + '.lock', 'a') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        s = _load(p, {})
        s.setdefault('sent', {}), s.setdefault('open', {})
        try:
            yield s
        finally:
            if len(s['sent']) > 800:
                s['sent'] = dict(sorted(s['sent'].items(), key=lambda x: str(x[1]))[-600:])
            with open(p + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(s, f, ensure_ascii=False, indent=1)
            os.replace(p + '.tmp', p)


def hide(t):
    for p in SECRET:
        t = re.sub(p, '[가림]', t)
    return t


# ── 칸 ──
def lacks(kind, f):
    """빠진 칸. 모르는 종류면 ['종류']."""
    if kind not in NEED:
        return ['종류']
    return [k for k in NEED[kind] if len(re.sub(r'https?://\S+|\W', '', str(f.get(k) or ''))) < 1]


def parse(text):
    """'종류:'로 시작하는 글 → (종류, 열쇠, 칸들). 아니면 (None, '', {})."""
    names = sorted({x for v in (NEED, MORE) for t in v.values() for x in t} | {'종류', '열쇠'}, key=len, reverse=True)
    pat = re.compile(r'^\s*(?:[-*]\s*)?(' + '|'.join(map(re.escape, names)) + r')\s*[:：]\s*(.*)$')
    f, cur = {}, None
    for l in str(text or '').strip().splitlines():
        if cur is None and re.match(r'\s*[-#>\s]*급함\s*:', l):
            continue
        m = pat.match(l)
        if m and m.group(1) not in f:
            cur = m.group(1)
            f[cur] = m.group(2).strip()
        elif cur:
            f[cur] = (f[cur] + '\n' + l.rstrip()).strip()
        elif l.strip():
            return None, '', {}
    k = f.pop('종류', '')
    return (k if k in NEED else None), f.pop('열쇠', ''), f


def text_of(kind, f):
    first = f"{HEAD[kind]} " + (f"{f['종목']}: {f['새 판단']}" if kind == '추천' else f['무엇'])
    skip = {'무엇', '종목'}
    keys = [k for k in (('계좌',) + NEED[kind] if kind == '추천' else NEED[kind] + MORE[kind]) if k not in skip and str(f.get(k) or '').strip()]
    return hide(first.strip() + '\n\n' + '\n\n'.join(f'{LABEL.get(k, k)}\n{str(f[k]).strip()}' for k in keys))


# ── 보내기 ──
def _wire(text, quiet=False):
    """텔레그램에 닿는 유일한 줄. 부르는 쪽은 post, outage, clear뿐."""
    tok = (os.environ.get('TELEGRAM_BOT_TOKEN') or '').strip().strip('"\'')
    chats = [c.strip() for c in (os.environ.get('TELEGRAM_CHAT_ID') or '').strip().strip('"\'').split(',') if c.strip()]
    mine = [c for c in chats if c.isdigit()]
    if not tok or not mine:
        return '실패: 비밀값 TELEGRAM_BOT_TOKEN과 석스님 1:1 대화 번호가 없음'
    bad = []
    for c in mine:
        for i in range(0, len(text), MAX):
            q = {'chat_id': c, 'text': text[i:i + MAX], 'disable_web_page_preview': 'true', **({'disable_notification': 'true'} if quiet else {})}
            try:
                req = urllib.request.Request(f'https://api.telegram.org/bot{tok}/sendMessage', data=urllib.parse.urlencode(q).encode())
                with urllib.request.urlopen(req, timeout=30) as r:
                    if not json.loads(r.read().decode('utf-8', 'replace')).get('ok'):
                        bad.append('응답이 ok가 아님')
            except Exception as e:  # noqa: BLE001
                bad.append(hide(f'{type(e).__name__}: {e}'.replace(tok, '[가림]'))[:200])
    return 'ok' if not bad else '실패: ' + ' | '.join(bad)[:300]


wire = _wire   # 시험이 갈아 끼우는 자리


def note(text, who='server'):
    """텔레그램 대신 상황실 「상황실 대화」에 남길 한 줄."""
    d = sdir()
    t = hide(re.sub(r'\s+', ' ', str(text or '')).strip())[:600]
    if not d or not t:
        return
    p = os.path.join(d, 'radar-data', 'workroom', 'notes.jsonl')
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        rows = open(p, encoding='utf-8').read().splitlines()[-199:] if os.path.exists(p) else []
        if any(json.loads(r).get('text') == t for r in rows[-40:]):
            return
        with open(p + '.tmp', 'w', encoding='utf-8') as f:
            f.write('\n'.join(rows + [json.dumps({'at': now().isoformat(timespec='seconds'), 'who': who, 'text': t}, ensure_ascii=False)]) + '\n')
        os.chmod(p + '.tmp', 0o664)
        os.replace(p + '.tmp', p)
    except (OSError, ValueError) as e:
        print('상황실에 못 적음', type(e).__name__)


def post(kind, key, f, again=False):
    """→ 'ok', '이미 보냄', HELD(칸이 비어 상황실에만), '실패: …'. again은 고장이 풀린 뒤 다시 난 것처럼 같은 열쇠를 또 쓸 때."""
    f = {k: str(v).strip() for k, v in (f or {}).items() if v}
    miss = lacks(kind, f)
    if miss:
        note(f"{f.get('무엇') or '자산관리사 알림'} (텔레그램에는 안 보냄, 빠진 칸 {', '.join(miss)})")
        print('텔레그램에 안 보냄, 빠진 칸:', ', '.join(miss))
        return HELD
    t = text_of(kind, f)
    k = f"{kind}|{key or hashlib.sha1(t.encode()).hexdigest()[:16]}"
    with state() as s:
        if k in s['sent'] and not again:
            return '이미 보냄'
        r = wire(t, kind == '승인' and (now().hour >= 22 or now().hour < 5))
        if r == 'ok':
            s['sent'][k] = now().isoformat(timespec='seconds')
    if r == 'ok':
        note('자산관리사 판단이 바뀌어 텔레그램으로 자세히 알림' if kind == '추천' else t.split('\n', 1)[0] + ' (텔레그램으로도 보냄)')   # 상황실에는 종목을 쓰지 않음
    return r


def outage(key, f):
    """고장. 풀릴 때까지 같은 열쇠는 한 번만."""
    with state() as s:
        if key in s['open']:
            return '이미 알림'
    r = post('고장', key, f, again=True)
    if r == 'ok':
        with state() as s:
            s['open'][key] = {'what': f['무엇'], 'at': now().isoformat(timespec='seconds')}
    return r


def clear(key, how=''):
    """알린 고장이 풀림. 알린 적이 없으면 아무 일도 안 한다."""
    with state() as s:
        o = s['open'].get(key)
        if not o:
            return '알린 적 없음'
        a = dt.datetime.fromisoformat(o['at'])
        when = f'{a:%m/%d %H:%M}' if a.date() != now().date() else f'{a:%H:%M}'
        r = wire(hide(f"[풀렸습니다] {o['what']}\n\n{when}에 알려 드린 고장이 {now():%H:%M}에 풀렸습니다. {how or '지금은 평소처럼 돕니다.'} 하실 일은 없습니다."))
        if r == 'ok':
            s['open'].pop(key)
    if r == 'ok':
        note(f"고장이 풀림: {o['what']}")
    return r


def deliver(text, name=''):
    """옛 보내기 길이 모두 여기로 온다. '종류:' 꼴이면 보내고 아니면 상황실에만."""
    kind, key, f = parse(text)
    if not kind:
        note(re.sub(r'^\s*#+\s*', '', str(text or '')))
        return HELD
    if kind == '고장':
        return outage(key or name or f.get('무엇', '')[:40], f)
    return post(kind, key or name, f)


# ── 상황실 「석스님이 하실 일」 ──
def todo(path):
    """새 줄만 승인으로. 처음 켤 때 있던 줄은 본 것으로 친다.
    show(보일 때)가 있는 줄은 그때가 되어야 보낸다. until(마감)이 있으면 한 시간 전에 한 번만 더 보낸다(지우셨거나 누르셨으면 안 보냄, 1/1 석스님).
    tel이 false인 줄은 상황실에만 둔다(읽을거리처럼 승인할 것이 아닌 일. todo.py --board)."""
    when = lambda x, k: dt.datetime.fromisoformat(x[k]) if x.get(k) else None  # noqa: E731
    items = [x for x in (_load(path, {}) or {}).get('items') or [] if x.get('id') and x.get('t') and x.get('tel') is not False and not (x.get('show') and when(x, 'show') > now())]
    with state() as s:
        if 'todo' not in s:
            s['todo'] = [x['id'] for x in items]
            return 0
        seen = [i for i in s['todo'] if any(x['id'] == i for x in items)]   # 끝난 줄은 잊어, 같은 번호를 다시 쓰면 다시 알림
        s['todo'] = seen
    bad = 0
    for x in items:
        if x['id'] in seen:
            continue
        r = post('승인', todo_key(x), todo_card(x))
        if r.startswith('실패'):
            bad += 1
            print(r)
            continue
        with state() as s:
            s['todo'] = s.get('todo', []) + [x['id']]
    tap = _load(os.path.join(sdir() or '', 'radar-data', 'workroom-beats', 'todo-done.json'), {}) or {}
    for x in items:
        end = when(x, 'until')
        if not end or x.get('check') or not end - dt.timedelta(hours=1) <= now() < end:
            continue
        with state() as s:
            first = s['sent'].get('승인|' + todo_key(x))
        if first and dt.datetime.fromisoformat(first) > end - dt.timedelta(minutes=90):   # 방금 처음 알린 것은 되풀이하지 않는다
            continue
        if tap.get(x['id']) and dt.datetime.fromisoformat(tap[x['id']]) > max(filter(None, (when(x, 'at'), when(x, 'show')))):
            continue
        r = post('승인', todo_key(x) + '-again', dict(todo_card(x), 무엇=f"한 시간 남았습니다. {x['t']}"))
        if r.startswith('실패'):
            bad += 1
            print(r)
    return 1 if bad else 0


def todo_key(x):
    return 'todo-' + x['id'] + str(x.get('show') or x.get('at') or '')


def todo_card(x):
    return {'무엇': x['t'], '왜': x.get('why') or '까닭이 적혀 있지 않습니다. 상황실의 이 줄에서 확인하실 수 있습니다.',
            '승인하면': x.get('then') or '기다리던 일이 이어집니다.', '추천': x.get('rec') or '하시기를 권합니다.',
            '하는 곳': ' '.join(filter(None, [x.get('where'), x.get('url')])) or '상황실 https://seoks.app/workroom/'}


SAMPLE = [
    ('승인', {'무엇': '소재함 새 판을 오늘 20:50에 올리기', '왜': '붙여 넣는 칸이 좁다고 하셔서 두 배로 키운 판이 준비됐습니다. 시험은 모두 통과했습니다.',
             '승인하면': '20:50에 1분쯤 소재함이 멈췄다가 새 판으로 열립니다. 넣어 두신 소재는 그대로 남습니다.', '추천': '올리기. 21:00 소재 마감 전에 끝나고, 문제가 있으면 앞 판으로 바로 되돌립니다.',
             '하는 곳': '상황실 「승인실」에서 고르시거나 클로드의 통합 전략팀 채팅에 "올려"라고 쓰시면 됩니다.\nhttps://seoks.app/workroom/'}),
    ('추천', {'종목': '가온반도체(지어낸 종목)', '계좌': '보기 계좌', '앞 판단': '12%까지 담기', '새 판단': '6%로 줄이기', '이유': '3분기 실적에서 재고가 매출보다 빨리 늘었습니다. 다음 분기 주문이 줄 수 있다는 뜻입니다.',
             '숫자': '매출은 1년 전보다 18% 늘었는데 재고는 41% 늘었습니다. 이익률은 52%에서 47%로 내려왔습니다.', '반대': '회사는 새 제품을 미리 만들어 둔 재고라고 설명했습니다. 사실이면 1월부터 재고가 줄어야 합니다.',
             '다시 볼 때': '1월 28일 실적 발표. 재고가 줄면 12%로 되돌립니다.'}),
    ('고장', {'무엇': '오늘 07:00에 나와야 할 Seoks Daily가 나오지 않았습니다', '영향': '지금 여시면 어제 판이 보입니다. 다른 앱은 괜찮습니다.', '하는 중': '5분마다 새 판이 올라왔는지 보고 있습니다. 올라오면 바로 알려 드립니다.',
             '하실 일': '기다리셔도 됩니다. 급하시면 통합 전략팀 채팅에 "오늘 Daily 확인해"라고 써 주세요.'})]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['todo', 'sample'])
    p.add_argument('--file', default='command/workroom/todo.json')
    a = p.parse_args()
    if a.cmd == 'sample':
        print('\n\n──────────\n\n'.join(text_of(k, f) for k, f in SAMPLE))
        return 0
    return todo(a.file)


if __name__ == '__main__':
    sys.exit(main())
