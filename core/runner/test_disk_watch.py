#!/usr/bin/env python3
"""disk.py watch: 하루 한 번 하는 일이 중간에 끊겨도 그날 되풀이하지 않고, 전체를 한 번만 재고, 시간이 모자라면 스스로 멈추는지(12/31).
python3 core/runner/test_disk_watch.py  (네트워크 없음)"""
import argparse, json, os, shutil, sys, tempfile, time
T = tempfile.mkdtemp()
os.environ['RUNNER_ROOT'] = S = os.path.join(T, 'srv', 'seoks')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disk as D  # noqa: E402

try:
    D.HUB, D.TMP_DIRS = os.path.join(T, 'hub'), [os.path.join(T, 'tmp')]
    for p in (os.path.join(S, 'repos/all/x/.git'), os.path.join(S, 'state'), os.path.join(D.HUB, 'core/ops'), D.TMP_DIRS[0]):
        os.makedirs(p)
    with open(os.path.join(S, 'repos/all/x/.git/big'), 'wb') as f:
        f.write(b'1' * 3_000_000)
    conf = {'start_pct': 70, 'causes': [{'name': '사본', 'paths': ['repos/all'], 'limit_gb': 9, 'rule': '-'}], 'mirror_hourly': []}
    calls, real = [], D.du_k

    def du(path, depth=1):   # 진짜 디스크 전체 대신 시험 폴더를 '/'처럼 잰다
        calls.append(path)
        return real(T if path == '/' else path, 9 if path == '/' else depth)
    D.du_k, D.load_conf = du, lambda *a: conf
    D.dead_bundles, D.clean_clones, D.old_versions = lambda *a: 0, lambda *a: {'n': 0, 'gb': 0}, lambda *a: 0
    D.refresh_mirrors = D.dedupe_clones = D.fit_mirror = D.link_control = lambda *a, **k: {'gb': 0}
    D.share_objects, D.rest_clones, D.cpu_steal = lambda **k: {'gb': 0, 'bad': []}, lambda *a: {'n': 0}, lambda *a: 99
    D.df = lambda *a: {'total_gb': 57.1, 'used_gb': 42.0, 'free_gb': 15.0, 'pct': 73.2}
    n = {'offload': 0, 'notify': 0}
    D.offload = lambda routine=False: n.update(offload=n['offload'] + 1) or {'pct': 73.2, 'urgent': False}
    D.notify = lambda x: n.update(notify=n['notify'] + 1)
    D.backup_age_days = lambda: 0
    out = argparse.Namespace(out=os.path.join(D.HUB, 'core/ops/disk.json'))

    keep = D.survey

    def cut(a):
        raise KeyboardInterrupt   # 실행기가 끊은 셈
    D.survey = cut
    try:
        D.watch(out)
        assert False
    except KeyboardInterrupt:
        pass
    D.survey, first = keep, list(calls)
    assert first.count('/') == 1 and n['notify'] == 1, (first, n)
    D.TREE.clear(); calls.clear()
    D.watch(out)   # 다음 시각: 알림·조사·성장 재기를 되풀이하지 않고 기록까지 끝낸다
    assert n['notify'] == 1 and '/' not in calls and json.load(open(out.out))['pct'] == 73.2, (n, calls)

    # 한 번 잰 것으로 조사 표를 만든다
    D.DEADLINE[0] = None
    q = os.path.join(D.HUB, 'core/ops/disk_survey.json')
    D.TREE['all'] = [(2_000_000, '/srv'), (1_900_000, S), (1_800_000, S + '/repos'), (1_700_000, S + '/repos/all/x/.git'), (900, S + '/repos/all/x/.git/deep'), (400_000, '/var/cache'), (9, '/')]
    D.survey(argparse.Namespace(out=q)); j = json.load(open(q))
    assert [x['path'] for x in j['srv_top']] == [S + '/repos', S + '/repos/all/x/.git'] and j['other']['/var/cache'] == 0.38, j
    assert [x['path'] for x in j['root_top']][:1] == ['/srv'], j['root_top']

    # 시간이 다 되면 재지 않고, 지난 조사와 성장 기록을 0으로 덮지 않는다
    D.TREE.clear(); D.DEADLINE[0] = time.time() - 1
    g = os.path.join(T, 'g.json')
    assert D.growth(conf, g) == [] and '사본' not in list(json.load(open(g))['days'].values())[0]
    D.survey(argparse.Namespace(out=q)); assert json.load(open(q)) == j
    print('통과: 끊겨도 하루 한 번 · 전체 한 번만 잼 · 시간 모자라면 지난 기록 보존')
finally:
    shutil.rmtree(T, ignore_errors=True)
