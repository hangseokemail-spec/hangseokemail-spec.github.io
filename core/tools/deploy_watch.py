#!/usr/bin/env python3
"""배포 멈춤 경보(12/19 석스님 브리프가 4시간 안 나간 일) — seoks.app의 공개판 표시가 허브보다 30분 넘게 늦으면 hq 편지 '급함: 즉시'. 토큰 0.

  python3 core/tools/deploy_watch.py due --state <서버 상태 폴더> --hub <허브>   # 서버 작업 deploy-watch의 skip_if(10분마다): 0 = 괜찮음 · 1 = 편지 쓸 때
  python3 core/tools/deploy_watch.py run --state <서버 상태 폴더> [--hub .]     # 편지 쓰기(커밋·푸시는 실행기가)
  python3 core/tools/deploy_watch.py selftest
- 보는 파일: core/brief/hub.json · core/seokonomy/issues/index.json(내용 지문 비교).
- 늦음 = 허브 내용이 사이트와 다른 채로 LATE_MIN분. '다르기 시작한 때'는 상태 파일에 적는다(얕은 사본이라 커밋 시각을 못 믿음).
- 편지는 멈춤 한 번에 한 장(6시간 넘게 이어지면 다시 한 장). 편지가 허브에 안 올라갔으면(푸시 실패) 다음 차례에 다시 쓴다. 맞춰지면 기록을 지운다. 사이트를 못 읽는 것도 '다름'으로 친다.
- 실행기 자체가 멈추면 이 작업도 멈춘다 — 그 경우는 작업실 화면의 '통로 대기' 표시가 알린다."""
import datetime as dt, glob, hashlib, json, os, sys, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
SITE = 'https://seoks.app/'
FILES = ('core/brief/hub.json', 'core/seokonomy/issues/index.json')
LATE_MIN, AGAIN_H = 30, 6


def sha(b):
    try:
        b = json.dumps(json.loads(b), sort_keys=True).encode()
    except ValueError:
        pass
    return hashlib.sha1(b).hexdigest()[:12]


def site(rel):
    try:
        r = urllib.request.Request(f'{SITE}{rel}?w={int(dt.datetime.now().timestamp())}', headers={'User-Agent': 'seoks-deploy-watch', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(r, timeout=25) as f:
            return f.read(5_000_000)
    except Exception:  # noqa: BLE001
        return b''


def look(hub, st, now, get=site):
    """(늦은 것 [(파일, 분)], 편지 쓸 것인가) — st를 고친다."""
    late = []
    for rel in FILES:
        try:
            h = sha(open(os.path.join(hub, rel), 'rb').read())
        except OSError:
            continue
        if h == sha(get(rel)):
            st.pop(rel, None)
            continue
        since = dt.datetime.fromisoformat(st.setdefault(rel, {}).setdefault('since', now.isoformat()))
        m = int((now - since).total_seconds() // 60)
        if m >= LATE_MIN:
            late.append((rel, m))
    send = False
    for rel, _ in late:
        t, f = st[rel].get('told'), st[rel].get('letter')
        up = bool(f) and bool(glob.glob(os.path.join(hub, 'core', 'signal', 'hq', '**', f), recursive=True))   # 처리돼 옮겨졌어도 있음
        if not t or not up or (now - dt.datetime.fromisoformat(t)).total_seconds() > AGAIN_H * 3600:
            send = True
    return late, send


def letter(hub, late, now):
    p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-서버-배포멈춤.md')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(
        '# seoks.app 배포가 밀림\n- 보낸 곳: 서버 deploy-watch\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 막힘\n\n## 무엇\n'
        + ''.join(f'- `{r}`: 허브 내용이 {m}분째 사이트에 없음\n' for r, m in late)
        + '\n## 할 일\n1. `core/runner/kick/deploy-site.txt` 내용을 바꿔 푸시(바로 줄 세움) → 5분 뒤 다시 확인.\n'
          '2. 그래도 안 되면 `core/ops/runner_log.jsonl`에서 deploy-site 마지막 줄(시간 초과·메모리)과 그때 큰 자리 작업을 본다.\n'
          '3. 서버가 통째로 느리면 CPU 크레딧 바닥일 수 있음 — 무거운 작업을 쉬게 하거나 석스님께 재부팅·상향을 묻는다.\n')
    return p


def main(a):
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[:1] == ['selftest']:
        return selftest()
    if a[:1] not in (['run'], ['due']) or not opt('--state'):
        print(__doc__)
        return 2
    sp, hub, now = os.path.join(opt('--state'), 'deploy_watch.json'), opt('--hub', '.'), dt.datetime.now(KST)
    try:
        st = json.load(open(sp, encoding='utf-8'))
    except (OSError, ValueError):
        st = {}
    late, send = look(hub, st, now)
    if send and a[0] == 'run':
        f = os.path.basename(letter(hub, late, now))
        for rel, _ in late:
            st[rel].update(told=now.isoformat(), letter=f)
        print('편지:', f)
    json.dump(st, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)
    print('늦은 것', late or '없음')
    return 1 if send and a[0] == 'due' else 0


def selftest():
    import tempfile
    h = tempfile.mkdtemp()
    for r in FILES:
        os.makedirs(os.path.dirname(os.path.join(h, r)), exist_ok=True)
        open(os.path.join(h, r), 'w').write('{"date": "2026-12-19"}')
    t, st = dt.datetime(2026, 12, 19, 8, 0, tzinfo=KST), {}
    at = lambda m, body: look(h, st, t + dt.timedelta(minutes=m), lambda r: body)
    same, old = b'{"date":"2026-12-19"}', b'{"date":"2026-12-18"}'
    assert at(0, same) == ([], False) and st == {}
    assert at(10, old) == ([], False) and at(30, old) == ([], False)
    l, s = at(41, old); assert len(l) == 2 and s
    assert at(51, b'')[1] is True                      # 편지가 허브에 안 올라갔으면 다시
    f = os.path.basename(letter(h, l, t))
    for r in st:
        st[r].update(told=(t + dt.timedelta(minutes=51)).isoformat(), letter=f)
    assert at(61, b'')[1] is False and at(51 + 361, old)[1] is True
    assert at(500, same) == ([], False) and st == {}
    assert os.path.exists(letter(h, l, t))
    print('deploy_watch selftest 통과')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
