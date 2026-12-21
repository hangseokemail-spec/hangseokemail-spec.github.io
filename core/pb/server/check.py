#!/usr/bin/env python3
"""설치할 때 한 번: 봇 토큰, 세 앱, 모델이 이 서버에서 정말 답하는지 본다. 토큰이나 세 앱이 안 되면 1로 끝난다.
웹 터미널이 한글을 못 보여 줘서 화면 글은 영어로만 쓴다."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import council  # noqa: E402
import engines  # noqa: E402
import pb  # noqa: E402
import resolve  # noqa: E402
import telegram  # noqa: E402

SUBJECT = {'type': 'stock', 'ticker': 'NVDA', 'name': 'NVIDIA'}
plain = lambda s: str(s).encode('ascii', 'replace').decode()[:200]


def main():
    ok = True
    api = telegram.Api(os.environ.pop('PB_BOT_TOKEN'))
    try:
        me, hook = api('getMe'), api('getWebhookInfo')
        print(f'telegram: ok, @{me["username"]}')
        if hook.get('url'):
            print('telegram: FAIL, this bot already has a webhook')
            ok = False
    except RuntimeError as e:
        print('telegram: FAIL,', plain(e))
        ok = False
    cfg = pb.load_config()
    ask = council.server_ask(cfg)
    signals, errs = engines.run_all(SUBJECT, cfg)
    for n, s in signals.items():
        print(f'{n}: ' + (f'{s["status"]}, data {s.get("data_as_of", "-")[:16]}' if s and s['status'] != 'error' else 'FAIL, ' + plain(errs.get(n) or s['reason'])))
        ok &= bool(s) and s['status'] != 'error'
    for who in (*council.SEATS, 'chair'):   # 모델이 빠져도 규칙의 답은 나가므로 설치를 막지는 않는다
        try:
            r = ask(who, 'Reply with exactly this JSON and nothing else: {"ok": true}', '-', cfg['seat_timeout'])
            print(f'model {who}: ' + ('ok' if r.get('ok') else 'NOT WORKING, odd reply ' + plain(r)))
        except Exception as e:  # noqa: BLE001
            print(f'model {who}: NOT WORKING, {type(e).__name__} ' + plain(e))
    with tempfile.TemporaryDirectory() as d:
        res = pb.PB(cfg, resolve.Universe.load(), pb.Journal(d), ask).answer_one(SUBJECT, ['entry'], 'check')[0]
    print(f'answer: {res["decision"]["answer"]}, written by {res["council"].get("by")}, {len(res["text"])} characters')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
