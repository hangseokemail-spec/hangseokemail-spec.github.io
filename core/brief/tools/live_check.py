#!/usr/bin/env python3
"""오늘 브리프가 실제 주소에 나갔는지 한 번 본다(AI를 부르지 않음, 서버 작업 brief-live-check 08:36 화~토).
fresh-map이 꺼져 있는 동안의 감시다(12/29). 안 나갔으면 core/notify/out에 한 장을 써서 텔레그램으로 알린다. 쉬는 날은 넘어간다.

    python3 core/brief/tools/live_check.py [--date D] [--site https://seoks.app]     # 0 나감·쉬는 날, 0과 알림 파일 = 안 나감
    python3 core/brief/tools/live_check.py selftest
"""
import datetime as dt
import json
import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv[:-1] else d


def get(url):
    q = urllib.request.Request(url, headers={'User-Agent': 'seoks-live-check'})
    with urllib.request.urlopen(q, timeout=20) as r:
        return json.loads(r.read().decode('utf-8'))


def verdict(ed, site_ix, locked, public):
    """→ (나갔나, 까닭)"""
    top = ((site_ix or {}).get('editions') or [{}])[0].get('edition')
    if top == ed:
        return True, '나감'
    if public:
        return False, f'공개 칸에는 있는데 실제 주소는 아직 {top or "못 읽음"} 호입니다. 배포가 늦는 중입니다'
    if locked:
        return False, '잠겼는데 공개되지 않았습니다. 승인이나 공개 작업에서 멈췄습니다'
    return False, '원고가 잠기지 않았습니다. 글이 늦었거나 검사에 걸렸습니다'


def main():
    now = dt.datetime.now(KST)
    ed = arg('--date') or now.date().isoformat()
    sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
    import today as T  # noqa: E402
    j, _ = T.judge(now, dt.date.fromisoformat(ed), 'brief')
    if not j.get('publish'):
        print(f'{ed} 쉬는 날')
        return 0
    site = arg('--site', 'https://seoks.app')
    try:
        ix = get(f'{site}/core/brief/editions/index.json?t={int(now.timestamp())}')
    except Exception as e:  # noqa: BLE001
        print(f'실제 주소를 못 읽음: {type(e).__name__}')
        ix = None
    p = lambda d: os.path.exists(os.path.join(ROOT, 'core', 'brief', d, f'{ed}.json'))  # noqa: E731
    ok, why = verdict(ed, ix, p('locked'), p('editions'))
    print(ed, why)
    try:   # 이미 나간 글 목록(seen.jsonl)도 여기서 새로 쓴다
        import seen
        print('나간 글 목록', seen.write(), '줄')
    except Exception as e:  # noqa: BLE001
        print(f'목록 못 씀: {type(e).__name__}: {e}'[:160])
    if not ok:
        out = os.path.join(ROOT, 'core', 'notify', 'out', f'{now:%Y%m%d-%H%M}-브리프늦음.md')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8') as f:
            f.write(f'종류: 고장\n무엇: 석스 브리프 {int(ed[5:7])}월 {int(ed[8:])}일 호가 {now:%H:%M}까지 나오지 않았습니다\n영향: 지금 여시면 지난 호가 보입니다.\n하는 중: {why}.\n하실 일: 통합 전략팀 채팅에 "브리프 확인해"라고 쓰시면 바로 봅니다.\n')
    return 0


def selftest():
    a = {'editions': [{'edition': '2026-12-30'}]}
    assert verdict('2026-12-30', a, 1, 1)[0]
    assert '배포' in verdict('2026-12-31', a, 1, 1)[1] and '승인' in verdict('2026-12-31', a, 1, 0)[1] and '원고' in verdict('2026-12-31', None, 0, 0)[1]
    print('live_check 시험 통과')
    return 0


if __name__ == '__main__':
    sys.exit(selftest() if 'selftest' in sys.argv else main())
