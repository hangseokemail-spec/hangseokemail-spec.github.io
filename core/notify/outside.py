#!/usr/bin/env python3
"""서버가 통째로 멈췄는지 서버 밖에서 본다(깃허브 작업 core-heartbeat, 2026-12-31).

서버는 평소 12분 안에 한 번은 허브에 커밋을 올린다(제목에 '(서버'). 60분 넘게 없으면 멈춘 것으로 보고 텔레그램에 한 번, 다시 올라오면 한 번 알린다.
집 컴퓨터가 7분마다 올리는 '켜짐' 줄이 이 작업을 깨우고, 꺼져 있으면 깃허브 예약(실제로는 4~8시간에 한 번)이 깨운다.
같은 멈춤을 두 번 알리지 않는 법: 지난 회차 때의 상태를 커밋 기록으로 다시 셈해, 바뀐 때만 알린다. 못 보내면 실패로 끝나 깃허브 메일이 간다."""
import datetime as dt, json, os, re, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate  # noqa: E402

SRV = re.compile(r'\(서버[ )]')
LIMIT = dt.timedelta(minutes=60)


def api(path):
    req = urllib.request.Request('https://api.github.com/repos/' + os.environ['REPO'] + path, headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': 'application/vnd.github+json'})
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError):
            if k == 2:
                raise
            time.sleep(8)


def iso(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))


def last_at(T, t):
    return max((x for x in T if x <= t), default=None)


def verdict(T, prev, t):
    """→ '멈춤', '풀림', ''. T는 서버 커밋 시각들, prev는 지난 회차 시각."""
    dead = lambda x: (lambda a: a is None or x - a >= LIMIT)(last_at(T, x))  # noqa: E731
    return '멈춤' if dead(t) and not (prev and dead(prev)) else '풀림' if not dead(t) and prev and dead(prev) else ''


def main():
    t = dt.datetime.now(dt.timezone.utc)
    try:
        runs = [r for r in api('/actions/workflows/core-heartbeat.yml/runs?per_page=20&status=completed')['workflow_runs'] if r['conclusion'] in ('success', 'failure') and str(r['id']) != os.environ.get('RUN_ID')]
        prev = iso(runs[0]['created_at']) if runs else None
        T, since = [], min(prev or t, t) - LIMIT - dt.timedelta(minutes=30)
        for page in range(1, 11):
            rows = api(f"/commits?sha=main&since={since:%Y-%m-%dT%H:%M:%SZ}&per_page=100&page={page}")
            T += [iso(r['commit']['committer']['date']) for r in rows if SRV.search(r['commit']['message'].split('\n', 1)[0])]
            if len(rows) < 100:
                break
        else:   # 지난 회차가 너무 오래전이라 다 못 읽음. 읽은 데까지만 본다
            prev = max(prev, min(T) + LIMIT) if T and prev else prev
    except Exception as e:  # noqa: BLE001
        print(f'::warning::깃허브를 못 읽어 이번은 넘어감({type(e).__name__})')
        return 0
    v, a = verdict(T, prev, t), last_at(T, t)
    k = lambda x: f'{x.astimezone(gate.KST):%m월 %d일 %H:%M}'  # noqa: E731
    print(f'마지막 서버 기록 {k(a) if a else "없음"}, 지난 회차 {k(prev) if prev else "없음"}, 판정 {v or "그대로"}')
    if not v:
        return 0
    if v == '멈춤':
        text = gate.text_of('고장', {'무엇': '서버가 멈춘 것 같습니다', '영향': f'{k(a) if a else "한 시간 넘게"} 뒤로 서버에서 아무 기록도 올라오지 않습니다. 로그인해서 보시는 앱과 새 자료 받기, 아침 발행이 멈췄을 수 있습니다. 이미 올라간 화면은 열립니다.',
                                    '하는 중': '서버 밖에서 다시 살아나는지 보고 있습니다. 살아나면 바로 알려 드립니다.',
                                    '하실 일': 'AWS Lightsail(lightsail.aws.amazon.com)에서 Ubuntu-2gb를 골라 「재부팅」을 눌러 주세요. 어려우시면 클로드의 통합 전략팀 채팅에 "서버 멈췄어"라고 써 주세요.'})
    else:
        text = '[풀렸습니다] 서버가 다시 돕니다\n\n멈췄던 서버가 다시 기록을 올리기 시작했습니다. 밀린 일은 차례로 이어서 합니다. 하실 일은 없습니다.'
    r = gate.wire(text)
    print(r)
    return 0 if r == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main())
