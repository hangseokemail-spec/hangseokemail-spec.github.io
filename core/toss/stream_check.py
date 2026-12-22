"""토스 웹소켓 데몬 감시·확인 — 주문 O-hq-토스실시간(2026-12-02). 서버 실행기 작업이 부른다(LLM 토큰 0).

  python3 stream_check.py watch    # 미국 장중 5분마다(toss-stream-watch): 상태가 3분 넘게 묵으면 횟수 +1, 3번 연달아면 hq 편지(하루 한 번)
  python3 stream_check.py report   # 23:40 KST 한 번·매일 06:25(toss-stream-report): 허브 core/toss/live_check.json 과
                                   # 그림자 요약 core/toss/shadow_ws.jsonl(하루 한 줄)을 쓰고, 장중인데 못 받고 있으면 hq 편지
데몬이 아직 설치 전(상태 파일이 한 번도 없음)이면 watch는 조용히 끝나고 report는 '설치 전'만 적는다.
재시작은 systemd(WatchdogSec·Restart=always)가 한다 — 실행기(seoks)는 서비스를 직접 켜지 못한다.
"""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
HUB = os.environ.get('RUNNER_HUB', os.path.normpath(os.path.join(HERE, '..', '..')))
ROOT = os.environ.get('RUNNER_ROOT', '/srv/seoks')
KST = ZoneInfo('Asia/Seoul')
LIVE = os.path.join(ROOT, 'share', 'toss', 'live')
STATE = os.path.join(ROOT, 'state', 'toss')


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def age_min(iso, now):
    try:
        t = dt.datetime.fromisoformat(iso)
        return (now - (t if t.tzinfo else t.replace(tzinfo=KST))).total_seconds() / 60
    except (TypeError, ValueError):
        return None


def letter(out_dir, title, body):
    now = dt.datetime.now(KST)
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, f'{now:%Y%m%d-%H%M}-toss-stream-{title}.md')
    open(p, 'w', encoding='utf-8').write(
        f'# 토스 웹소켓 실시간 — {title}\n\n- 보낸 곳: 서버(toss-stream 감시)\n- 받는 곳: hq\n- 급함: 다음 정기\n'
        f'- 할 일: {body}\n- 읽을 파일: core/toss/live_check.json, 서버 {LIVE}/status.json, core/toss/README.md\n'
        f'- 회신 받을 곳: core/signal/hq/inbox/\n')
    return p


def watch():
    from stream import market_open
    st = jload(os.path.join(LIVE, 'status.json'))
    if st is None:
        print('데몬 설치 전(상태 파일 없음) — 할 일 없음')
        return 0
    if not market_open():
        print('장 밖')
        return 0
    now = dt.datetime.now(KST)
    a = age_min(st.get('at'), now)
    m = age_min(st.get('last_msg'), now)
    bad = a is None or a > 3 or not st.get('connected') or m is None or m > 3
    cp = os.path.join(STATE, 'stream_watch.json')
    c = jload(cp, {}) or {}
    c['n'] = c.get('n', 0) + 1 if bad else 0
    c['at'] = now.isoformat(timespec='seconds')
    sent = False
    if c['n'] >= 3 and c.get('letter_day') != now.date().isoformat():
        letter(os.path.join(HUB, 'core', 'signal', 'hq', 'inbox'), '묵음',
               f"장중인데 상태 {a if a is None else round(a, 1)}분 묵음·마지막 수신 {m if m is None else round(m, 1)}분 전·연결 {st.get('connected')}"
               f"·마지막 오류 {st.get('last_err')} — 5분 감시 3번 연달아. systemd가 다시 켜는 중일 수 있음. 읽는 쪽은 기존 폴링으로 자동으로 넘어가 있음")
        c['letter_day'] = now.date().isoformat()
        sent = True
    os.makedirs(STATE, exist_ok=True)
    json.dump(c, open(cp, 'w'), ensure_ascii=False)
    print(f"{'나쁨' if bad else '좋음'} 연달아 {c['n']} · 상태 {a}분 · 수신 {m}분" + (' · 편지' if sent else ''))
    return 0


def report():
    from stream import market_open
    now = dt.datetime.now(KST)
    st = jload(os.path.join(LIVE, 'status.json'))
    q = jload(os.path.join(LIVE, 'quotes.json'), {}) or {}
    out = {'asof_kst': now.isoformat(timespec='seconds'), 'order': 'O-hq-토스실시간', 'market_open': market_open()}
    if st is None:
        out['state'] = '설치 전 — sudo bash /srv/seoks/hub/core/toss/stream_install.sh'
    else:
        keep = ('connected', 'connected_at', 'subs', 'n_quotes', 'msgs', 'last_msg', 'reconnects', 'last_err', 'sleeping', 'at', 'first_frames')
        out['status'] = {k: st.get(k) for k in keep if k in st}
        out['quotes_at'] = q.get('at')
        out['quotes_n'] = len(q.get('q') or {})
        m = age_min(st.get('last_msg'), now)
        out['state'] = ('받는 중' if (m is not None and m <= 3) else '장중인데 못 받음') if out['market_open'] else '장 밖'
    sw = jload(os.path.join(LIVE, 'sweep.json'), {}) or {}        # 100종목 밖·국내 훑기(sweep.py) — 종목은 적지 않고 개수만
    if sw:
        out['sweep'] = {'at': dt.datetime.fromtimestamp(sw.get('at') or 0, KST).isoformat(timespec='seconds'), 'n': sw.get('n'), **(sw.get('st') or {})}
    # 그림자 요약(서버 shadow_ws.jsonl → 허브 하루 한 줄)
    rows = []
    try:
        for line in open(os.path.join(STATE, 'shadow_ws.jsonl'), encoding='utf-8'):
            r = json.loads(line)
            if (age_min(r.get('at'), now) or 1e9) <= 24 * 60:
                rows.append(r)
    except (OSError, ValueError):
        pass
    if rows:
        tot = sum(r['n'] for r in rows)
        sh = {'day_kst': now.date().isoformat(), 'at': out['asof_kst'], 'samples': len(rows), 'pairs': tot,
              'within_0_3': round(sum(r['within_0_3'] * r['n'] for r in rows) / tot, 4) if tot else None,
              'p95_max': max(r['p95'] for r in rows)}
        out['shadow_24h'] = sh
        sp = os.path.join(HUB, 'core', 'toss', 'shadow_ws.jsonl')
        last = None
        try:
            last = json.loads(open(sp, encoding='utf-8').read().strip().splitlines()[-1])
        except (OSError, ValueError, IndexError):
            pass
        if not last or last.get('at') != sh['at']:
            with open(sp, 'a', encoding='utf-8') as f:
                f.write(json.dumps(sh, ensure_ascii=False) + '\n')
    json.dump(out, open(os.path.join(HUB, 'core', 'toss', 'live_check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if out['state'] == '장중인데 못 받음' or (out['market_open'] and st is None):
        letter(os.path.join(HUB, 'core', 'signal', 'hq', 'inbox'), '확인-실패',
               f"report {out['asof_kst']}: {out['state']} — status {json.dumps(out.get('status'), ensure_ascii=False)[:400]}")
    print(json.dumps(out, ensure_ascii=False)[:800])
    return 0


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode not in ('watch', 'report'):
        print(__doc__)
        sys.exit(1)
    sys.exit({'watch': watch, 'report': report}[mode]())
