#!/usr/bin/env python3
"""Actions 예비 신호선(석스님 12/10 03:19 "액션 예비로 두자", 03:27 "되면 진행해") — 서버 signal-watch가 멈췄을 때만 대신 깨운다.
워크플로 .github/workflows/signal-backup.yml이 편지 푸시 뒤 4분 기다렸다가 부른다:
  python3 core/signal/backup.py <편지 경로>...
- 서버가 이미 본 편지(core/signal/status.json의 letters에 있음)·'처리:' 줄이 있는 편지·급하지 않은 편지·받는 곳 경로표가 없는 편지는 건너뜀.
- 발행 보호 창(화~토 04:20~08:45 KST)이면 깨우지 않고 장부에 'hold'만(서버가 살아나면 서버가 처리).
- 깨우면 core/signal/backup_fired.jsonl에 한 줄 → 서버 signal-watch가 이 장부를 보고 두 번 깨우지 않는다.
- 토큰은 깃허브 비밀값(SIG_TOKEN_hq·SIG_TOKEN_b)으로만 받고 출력하지 않는다. 공개 저장소라 편지 본문도 기록에 찍지 않는다.
"""
import datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'runner'))
import signal_watch as W  # noqa: E402

LEDGER = os.path.join(HERE, 'backup_fired.jsonl')


def in_hold(now):
    return now.weekday() in (1, 2, 3, 4, 5) and (4, 20) <= (now.hour, now.minute) < (8, 45)


def log(rec):
    with open(LEDGER, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(rec['rel'], '→', rec['status'], rec.get('note', ''))


def main(rels):
    now = dt.datetime.now(W.KST)
    seen = (W.jload(os.path.join(HERE, 'status.json'), {}) or {}).get('letters', {})
    done = W.backup_fired(HUB)
    apps = (W.routes(HUB) or {}).get('apps', {})
    for rel in rels:
        rel = rel.replace(os.sep, '/')
        base = {'rel': rel, 'at': now.isoformat(timespec='seconds')}
        if not os.path.exists(os.path.join(HUB, rel)) or os.path.basename(rel).lower() == 'readme.md':
            continue
        if rel in seen:
            print(rel, '→ 서버가 이미 봄')
            continue
        if rel in done:
            continue
        f = W.parse(HUB, rel)
        app, rt = f['_app'], apps.get(f['_app']) or {}
        if f.get('_handled') or not f.get('_urgent') or rt.get('via') == 'mailbox' or not rt.get('routine_id'):
            print(rel, '→ 깨울 편지 아님(처리됨·급하지 않음·경로 없음)')
            continue
        if f.get('_not_before') and now < f['_not_before']:
            log(dict(base, app=app, status='later', note='할 때가 아직 — 서버 몫'))
            continue
        if in_hold(now):
            log(dict(base, app=app, status='hold', note='발행 보호 창 — 서버가 살아나면 서버가'))
            continue
        tname, tok = W.token_val(app, rt)
        if not tok:
            log(dict(base, app=app, status='no-token', note=f'깃허브 비밀값 {tname} 없음'))
            continue
        code, d, _ = W.fire(rt['routine_id'], tok, W.fire_text(rel, f, rt) + '\n(서버 신호선이 4분 동안 깨우지 않아 Actions 예비 신호선이 대신 깨움)')
        log(dict(base, app=app, status='fired' if code in (200, 201) else 'failed', http=code,
                 url=(d or {}).get('claude_code_session_url', '') if isinstance(d, dict) else ''))


if __name__ == '__main__':
    main([a for a in sys.argv[1:] if a.endswith('.md')])
