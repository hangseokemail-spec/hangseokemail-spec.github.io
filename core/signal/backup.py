#!/usr/bin/env python3
"""Actions 예비 신호선(석스님 12/10 03:19 "액션 예비로 두자", 03:27 "되면 진행해") — 서버 signal-watch가 멈췄을 때만 대신 깨운다.
워크플로 .github/workflows/signal-backup.yml이 편지 푸시 뒤 4분 기다렸다가, 그리고 20분마다 부른다:
  python3 core/signal/backup.py
- 12/19 고침: 예전 판은 올라온 파일 이름을 인자로 받았는데 git이 한글 이름을 따옴표로 감싸("…md") 한글 편지를 모두 흘려, 12/10부터 한 번도 깨운 적이 없었다.
  또 편지가 몰리면 기다리던 실행이 취소돼 그 편지를 잃었다. 이제 인자 없이 편지함 전체를 훑는다.
- 수신기: '처리:' 줄 없는 즉시 편지(4분 지남, 앱 편지함 포함)와 정기 회차를 놓친 hq 편지(signal_watch.overdue)를 **묶어 한 번**. b: 할 때가 된 일감(선점·'실행: API' 빼고)이 있으면 B 실행기를 한 번.
- 서버가 최근 깨운 편지(core/signal/status.json)는 60분 동안 건너뜀. 편지마다 2번까지, 하루 상한은 routes.json max_per_day.
- 발행 보호 창(화~토 04:20~08:45 KST)이면 hq는 깨우지 않는다(창이 끝난 뒤 20분 안에 깨움).
- 깨우면 core/signal/backup_fired.jsonl에 한 줄 → 서버 signal-watch가 이 장부를 보고 두 번 깨우지 않는다.
- 토큰은 깃허브 비밀값(SIG_TOKEN_hq·SIG_TOKEN_b)으로만 받고 출력하지 않는다. 공개 저장소라 편지 본문도 기록에 찍지 않는다.
"""
import datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'runner'))
import signal_watch as W  # noqa: E402

FRESH_MIN = 4
HANDOFF_GRACE = 15


def rows(hub):
    return W.fired_rows(os.path.join(hub, 'core', 'signal', 'backup_fired.jsonl'))


def known(hub):
    """{편지: {'n','at'}} — 서버 공개 상태와 예비 장부에서 이미 깨운 것."""
    out = {}
    for rel, v in ((W.jload(os.path.join(hub, 'core', 'signal', 'status.json'), {}) or {}).get('letters') or {}).items():
        if v.get('status') == 'fired' and '예비' not in (v.get('note') or ''):   # 예비가 깨운 것은 아래 장부에서 셈
            out[rel] = {'n': 2 if v.get('again') else 1, 'at': v.get('again') or v['at']}
    for r in rows(hub):
        if r.get('status') == 'fired':
            o = out.get(r['rel'], {'n': 0, 'at': r['at']})
            out[r['rel']] = {'n': o['n'] + 1, 'at': max(o['at'], r['at'])}
    return out


def b_todo(hub, now, seen):
    out = []
    for rel in W.letters(hub):
        rel = rel.replace(os.sep, '/')
        ts = W.stamp_of(rel)
        if not rel.startswith('core/b/inbox/') or ts is None or now - ts < dt.timedelta(minutes=FRESH_MIN):
            continue
        f = W.parse(hub, rel)
        if W.b_held(hub, now, rel, f):
            continue
        w = seen.get(rel) or {}
        due = max(ts, f.get('_not_before') or ts)      # 앞날로 잡아 둔 일감은 그때부터 센다
        if f['_handled'] or due > now or now - due > dt.timedelta(hours=W.OLD_H) or f.get('_api') or f.get('_fwd'):
            continue
        if W.claimed(hub, 'b-' + os.path.basename(rel), now) or w.get('n', 0) >= W.MAX_WAKE or (w.get('at') and now - dt.datetime.fromisoformat(w['at']) < dt.timedelta(minutes=W.AGAIN_MIN)):
            continue
        out.append(rel)
    return out


def handoff(hub=HUB, now=None):
    """A 한도 넘김 예비(12/20 통신선 점검 — 서버 signal-watch가 3시간 밀린 동안 A 몫 넘김도 같이 멈출 뻔): 서버가 GRACE분 안에 못 쓴 A 몫만 대신 쓴다.
    이름·본문이 서버 판과 같아 겹쳐도 한 장이다. 쓴 뒤 워크플로가 먼저 올리고 나서 main()이 B를 깨운다."""
    import a_handoff
    now = now or dt.datetime.now(W.KST)
    return a_handoff.run(hub, now - dt.timedelta(minutes=HANDOFF_GRACE))


def main(hub=HUB, now=None, fire=W.fire):
    now = now or dt.datetime.now(W.KST)
    R = W.routes(hub)
    apps, defaults, seen = R.get('apps', {}), R.get('defaults', {}), known(hub)
    led = os.path.join(hub, 'core', 'signal', 'backup_fired.jsonl')
    n = 0
    for app, rels in (('hq', W.overdue(hub, now, seen, FRESH_MIN, apps)), ('b', b_todo(hub, now, seen))):
        if app == 'hq':    # 한 번 깨운 편지는 처리할 시간(60분)을 준다
            rels = [r for r in rels if r not in seen or now - dt.datetime.fromisoformat(seen[r]['at']) >= dt.timedelta(minutes=W.AGAIN_MIN)]
        rt = (W.hq_route(hub, apps, now) if app == 'hq' else apps.get(app)) or {}   # A 한도 중이면 hq 편지도 B 실행기로(서버 길과 같게, 12/20)
        rels = rels[:W.BATCH]
        today = len({r['at'] for r in rows(hub) if r.get('app') == app and r.get('status') == 'fired' and r['at'][:10] == now.date().isoformat()})
        if not rels or not rt.get('routine_id') or W.hold_end(rt, defaults, now) or today >= int(rt.get('max_per_day', 6)):
            print(app, f'깨울 것 {len(rels)}장', '— 발행 창·상한·경로 없음이라 안 깨움' if rels else '')
            continue
        tname, tok = W.token_val(app, rt)
        if not tok:
            print(app, f'{len(rels)}장 — 깃허브 비밀값 {tname} 없음')
            continue
        text = W.batch_text(rels, 'Actions 예비 신호선(서버 신호선이 깨우지 않음)') if app == 'hq' else \
            W.fire_text(rels[0], W.parse(hub, rels[0]), rt) + ''.join(f'\n- 이어서: {r}' for r in rels[1:]) + '\n(서버 신호선이 깨우지 않아 Actions 예비 신호선이 대신 깨움)'
        if rt.get('a_limit'):
            text += '\n[A 한도 대행] 계정 B가 받음 — core/b/CHANNEL.md 「A 한도 중 hq 편지」 절대로.'
        code, d, _ = fire(rt['routine_id'], tok.strip(), text)     # 비밀값 끝 줄바꿈이 머리글을 깨뜨리지 않게
        ok = code in (200, 201)
        why = '' if ok else str(((d or {}).get('error') or {}).get('type', ''))[:40]      # 오류 종류 이름만(본문·토큰 없음)
        with open(led, 'a', encoding='utf-8') as fh:
            for r in rels:
                fh.write(json.dumps({'rel': r, 'at': now.isoformat(timespec='seconds'), 'app': app, 'status': 'fired' if ok else 'failed', 'http': code, **({'why': why} if why else {})}, ensure_ascii=False) + '\n')
        print(app, f'{len(rels)}장 → {"깨움" if ok else "실패"} HTTP {code} {why}')
        n += ok
    return n


if __name__ == '__main__':
    handoff() if sys.argv[1:] == ['handoff'] else main()
