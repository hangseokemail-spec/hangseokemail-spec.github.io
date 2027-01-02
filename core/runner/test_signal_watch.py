#!/usr/bin/env python3
"""편지가 묵지 않게 시험(12/19 — travel 즉시 편지가 4시간 묵은 일). 가짜 편지함·가짜 깨우기. python3 core/runner/test_signal_watch.py → '통과 N'"""
import argparse, datetime as dt, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(HUB, 'core', 'signal')]
import signal_watch as W  # noqa: E402
import backup as B  # noqa: E402

N = 0


def ok(c, w):
    global N
    if not c:
        raise SystemExit('실패: ' + w)
    N += 1
    print('  ✓', w)


def main():
    T = tempfile.mkdtemp()
    hub, st = os.path.join(T, 'hub'), os.path.join(T, 'st')
    box = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    for d in (box, os.path.join(hub, 'core', 'b', 'inbox'), os.path.join(hub, 'core', 'claims'), os.path.join(hub, 'core', 'signal', 'travel', 'inbox'), st):
        os.makedirs(d)
    shutil.copyfile(os.path.join(HUB, 'core', 'signal', 'routes.json'), os.path.join(hub, 'core', 'signal', 'routes.json'))
    at = lambda s: dt.datetime.fromisoformat(s + '+09:00')
    calls = []
    W.fire = lambda rid, tok, text, timeout=30: (calls.append(text), (200, {'claude_code_session_id': 's'}, None))[1]
    sent, real = [], W.urllib.request.urlopen
    W.urllib.request.urlopen = lambda r, timeout=0: sent.append(r) or __import__('io').BytesIO(b'{}')
    W.beat('시험', 'done')
    W.urllib.request.urlopen = real
    ok(len(sent) == 1 and (sent[0].get_header('User-agent') or '').startswith('Mozilla/'), '작업실 한 줄은 Cloudflare에 막히지 않는 머리로 보냄')
    beats = []
    W.beat = lambda t, p: beats.append((p, t))
    os.environ['SIG_TOKEN_hq'] = os.environ['SIG_TOKEN_b'] = 'x'

    def put(name, urgent, extra='', d=box):
        open(os.path.join(d, name), 'w', encoding='utf-8').write(f'# 시험\n\n- 보낸 곳: travel\n- 받는 곳: hq\n- 급함: {urgent}\n- 할 일: 시험\n{extra}')
        return os.path.relpath(os.path.join(d, name), hub)

    def watch(t):
        W.A = argparse.Namespace(hub=hub, state=st, now=t + '+09:00', ledger=None)
        n = len(calls)
        W._run(False, hub, st)
        return calls[n:]

    def idle(t):
        W.A = argparse.Namespace(hub=hub, state=st, now=t + '+09:00', ledger=None)
        try:
            W.idle()
        except SystemExit as e:
            return e.code
    W.jdump({}, os.path.join(st, 'signal_seen.json'))

    # 서버: travel 같은 hold 프로젝트가 hq에 보낸 즉시 편지
    a = put('20261221-1000-travel-한글-문의.md', '즉시')
    c = watch('2026-12-21T10:01')
    ok(len(c) == 1 and a in c[0], '즉시 편지는 바로 깨움(보낸 앱이 via: hold여도)')
    ok(watch('2026-12-21T10:20') == [] and idle('2026-12-21T10:20') == 0, '처리 시간 30분은 기다림')
    ok(idle('2026-12-21T10:32') == 1, '30분 넘으면 할 일 있음으로')
    b = put('20261221-0700-travel-정기.md', '다음 정기')
    watch('2026-12-21T10:21')
    c = watch('2026-12-21T10:32')
    ok(len(c) == 1 and '묵은 편지 1장' in c[0] and a in c[0] and beats[-1][0] == 'wait', '안 되면 한 번 더 깨우고 작업실 한 줄')
    ok(watch('2026-12-21T12:30') == [], '두 번까지만')
    c = watch('2026-12-21T13:50')
    ok(len(c) == 1 and b in c[0], '다음 정기 편지가 12:17 회차를 놓치면 깨움')
    for r in (a, b):
        open(os.path.join(hub, r), 'a', encoding='utf-8').write('- 처리: 끝\n')
    watch('2026-12-21T13:55')
    ok(beats[-1][0] == 'done', '다 처리되면 작업실 줄 닫음')
    ok(a in json.load(open(os.path.join(hub, 'core/signal/status.json')))['letters'], '공개 상태에 hq 편지가 보임')

    # 예비 신호선: 서버가 죽은 날
    for f in ('status.json',):
        os.remove(os.path.join(hub, 'core/signal', f))
    d = put('20261221-1500-travel-앨범기다리는동안-할일-문의.md', '즉시')
    e = put('20261221-1501-workroom-멈춤.md', '즉시')
    put('20261221-1502-x-회신.md', '다음 정기')
    put('20261221-1450-done.md', '즉시', '- 처리: 끝\n')
    g = put('20261221-1505-일감.md', '즉시', d=os.path.join(hub, 'core/b/inbox'))
    put('20261221-1506-api일감.md', '즉시', '- 실행: API\n', d=os.path.join(hub, 'core/b/inbox'))
    put('20261221-1507-앞날.md', '즉시', '- 할 때: 2026-12-25 09:00 KST 이후\n', d=os.path.join(hub, 'core/b/inbox'))
    n = len(calls)
    B.main(hub, at('2026-12-21T15:12'), W.fire)
    hq, bb = calls[n:]
    ok(d in hq and e in hq and '회신' not in hq and '1450' not in hq, '한글 이름 편지 둘을 한 번에 묶어 깨움')
    ok(g in bb and 'api일감' not in bb and '앞날' not in bb, 'B 일감은 할 때가 된 것만(API 몫·앞날 뺌)')
    os.makedirs(os.path.join(hub, 'core/agents'), exist_ok=True)      # 서버 키가 모두 막힌 동안(api_down)은 API 일감도 B 몫, SEC·Finviz 필요한 것은 집 PC 길
    json.dump({'api_down': {'until': '2099-01-01T00:00+09:00'}}, open(os.path.join(hub, 'core/agents/api_budget.json'), 'w'))
    put('20261221-1508-TOP100-ZZZ-새보고서.md', '즉시', '- 실행: API\n', d=os.path.join(hub, 'core/b/inbox'))
    fa, fs = W.parse(hub, 'core/b/inbox/20261221-1506-api일감.md'), W.parse(hub, 'core/b/inbox/20261221-1508-TOP100-ZZZ-새보고서.md')
    ok(not fa['_api'] and fa['_down'] == 'B' and fs['_api'] and fs['_down'] == '집 PC', '키 막힘 동안 API 일감은 B가, SEC 일감은 집 PC 길')
    os.remove(os.path.join(hub, 'core/agents/api_budget.json'))
    n = len(calls)
    B.main(hub, at('2026-12-21T15:32'), W.fire)
    ok(len(calls) == n, '60분 안에는 다시 안 깨움')
    c = watch('2026-12-21T15:33')
    ok(c == [], '서버가 살아나도 예비가 깨운 것은 두 번 안 깨움')
    W.jdump({'key': 'x', 'by': 'y', 'until': '2026-12-21T18:00+09:00'}, os.path.join(hub, 'core/claims', 'signal-' + os.path.basename(d)[:-3] + '.json'))
    B.main(hub, at('2026-12-21T16:20'), W.fire)
    ok(d not in ''.join(calls[n:]) and e in ''.join(calls[n:]), '누가 처리 중(선점)이면 빼고')
    k = os.path.join(hub, 'core/claims', 'b-끝난일.json')
    for by, want in (('B 1', False), ('B 1 · 끝남, 허브 PR #9', True)):
        W.jdump({'key': 'x', 'by': by, 'until': '2026-12-21T10:00+09:00'}, k)
        ok(W.claimed(hub, 'b-끝난일.md', at('2026-12-21T20:00')) is want, '만료된 선점은 끝남 표시가 있을 때만 잡힌 것으로 봄')
    n = len(calls)
    B.main(hub, at('2026-12-21T20:00'), W.fire)
    ok(not any(e in c for c in calls[n:]), '두 번 넘게는 안 깨움')
    put('20261222-0500-travel-새벽.md', '즉시')
    n = len(calls)
    B.main(hub, at('2026-12-22T05:20'), W.fire)
    ok(not any('새벽' in c for c in calls[n:]), '발행 창에는 안 깨움')
    B.main(hub, at('2026-12-22T08:47'), W.fire)
    ok(any('새벽' in c for c in calls[n:]), '창이 끝나면 깨움')
    shutil.rmtree(T)
    print('통과', N)


if __name__ == '__main__':
    main()
