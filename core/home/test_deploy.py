#!/usr/bin/env python3
"""집 PC 5단계(배포 3순위) 시험 — 가짜 꼬리표로 deploy_standby.py due 0/1 갈림, deploy.py start의 열쇠·간격·선점 갈림.
python3 core/home/test_deploy.py → '통과 N' (네트워크 안 씀)"""
import datetime as dt, json, os, sys, tempfile

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
sys.path.insert(0, os.path.join(HUB, 'core', 'home'))
import deploy_standby as S  # noqa: E402
import deploy as D  # noqa: E402

N = 0


def ok(c, w):
    global N
    if not c:
        raise SystemExit('실패: ' + w)
    N += 1
    print('  ✓', w)


def main():
    T = tempfile.mkdtemp(prefix='seoks-deploy-')
    kst = dt.timezone(dt.timedelta(hours=9))
    cur = {f'{r}@{b}': 'a' * 12 for r, b in S.SPECS}
    S.current = lambda: dict(cur)
    old = (dt.datetime.now(kst) - dt.timedelta(hours=2)).isoformat(timespec='seconds')

    # ① 꼬리표가 지금 커밋과 같으면 0(건너뜀)
    S.stamp = lambda: {'at': old, 'by': 'actions', 'src': dict(cur)}
    ok(S.due(['--tier', 'home', '--grace', '45', '--state', T]) == 0, '꼬리표 같음 → 0')
    # ② 다른데 처음 봄 → 기다림 0
    S.stamp = lambda: {'at': old, 'by': 'actions', 'src': {k: 'b' * 12 for k in cur}}
    ok(S.due(['--tier', 'home', '--grace', '45', '--state', T]) == 0, '안 나간 변화 처음 → 앞 순위 기다림 0')
    # ③ 처음 본 지 50분 → 1(집이 배포)
    sf = os.path.join(T, 'deploy_standby_home.json')
    s = json.load(open(sf))
    s['first'] = (dt.datetime.now(kst) - dt.timedelta(minutes=50)).isoformat(timespec='seconds')
    json.dump(s, open(sf, 'w'))
    ok(S.due(['--tier', 'home', '--grace', '45', '--state', T]) == 1, '50분 넘게 안 나감 → 1')
    # ④ 그사이 앞 순위가 내보내면 0, 기다림 기록도 지움
    S.stamp = lambda: {'at': old, 'by': 'server', 'src': dict(cur)}
    ok(S.due(['--tier', 'home', '--grace', '45', '--state', T]) == 0 and not os.path.exists(sf), '앞 순위가 내보냄 → 0·기록 지움')

    # deploy.start — 가짜 BASE
    D.BASE, D.WORK = T, os.path.join(T, 'deploy')
    calls = []
    D.due = lambda g, state=None: (calls.append(g) or (0, ['이미 나감']))
    st = {}
    D.start({'deploy_grace_min': 45}, st, 'home-test')
    ok('열쇠 없음' in st['deploy'] and not calls, 'secrets.env 없음 → 열쇠 없음, 살피지 않음')
    open(os.path.join(T, 'secrets.env'), 'w').write('CLOUDFLARE_API_TOKEN=x\nCLOUDFLARE_ACCOUNT_ID="y"\nOTHER=z\n')
    have, miss = D.keys()
    ok(not miss and set(have) == set(D.KEYS), 'CF 두 이름만 읽음')
    st = {}
    D.start({'deploy_grace_min': 45}, st, 'home-test')
    ok(calls == [45] and '이미 나감' in st['deploy'] and not os.path.exists(os.path.join(D.WORK, 'active.json')), 'due 0 → 배포 안 띄움')
    st = {}
    D.start({'deploy_grace_min': 45}, st, 'home-test')
    ok(calls == [45], '10분 안 다시 부르면 살피지 않음')
    D.T.jdump({'t': __import__('time').time(), 'at': '2026-12-20T07:50:00+09:00'}, os.path.join(D.WORK, 'active.json'))
    st = {}
    D.start({}, st, 'home-test')
    ok('도는 중' in st['deploy'], '배포 도는 중이면 건너뜀')
    ok(json.load(open(os.path.join(HUB, 'core', 'home', 'config.json')))['second'].get('deploy') is False, '2순위 PC는 배포 끔')
    print(f'통과 {N}')


if __name__ == '__main__':
    main()
