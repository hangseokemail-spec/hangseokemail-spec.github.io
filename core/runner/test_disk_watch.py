#!/usr/bin/env python3
"""disk.py watch: 하루 한 번 하는 일이 중간에 끊겨도 그날 되풀이하지 않고, 전체를 조각마다 재서 여러 회차에 이어 끝내고, 시간이 모자라면 스스로 멈추는지(12/31).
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
    os.makedirs(os.path.join(T, 'usr/lib')); os.makedirs(os.path.join(S, 'repos/all/y'))
    with open(os.path.join(T, 'usr/lib/a'), 'wb') as f:
        f.write(b'1' * 5_000_000)
    os.symlink('/usr', os.path.join(T, 'link'))
    D.SPLIT = (T, os.path.join(T, 'srv'), S, S + '/repos', S + '/repos/all')
    real = D.du_k
    D.load_conf = lambda *a: conf
    D.dead_bundles, D.clean_clones, D.old_versions = lambda *a: 0, lambda *a: {'n': 0, 'gb': 0}, lambda *a: 0
    D.refresh_mirrors = D.dedupe_clones = D.fit_mirror = D.link_control = lambda *a, **k: {'gb': 0}
    D.share_objects, D.rest_clones, D.cpu_steal = lambda **k: {'gb': 0, 'bad': []}, lambda *a: {'n': 0}, lambda *a: 99
    D.df = lambda *a: {'total_gb': 57.1, 'used_gb': 42.0, 'free_gb': 15.0, 'pct': 73.2}
    D.now = lambda: __import__('datetime').datetime(2026, 12, 31, 12, 13, tzinfo=D.KST)
    n = {'offload': 0, 'notify': 0}
    D.offload = lambda routine=False: n.update(offload=n['offload'] + 1) or {'pct': 73.2, 'urgent': False}
    D.notify = lambda x: n.update(notify=n['notify'] + 1)
    D.backup_age_days, D.io_full = lambda: 0, lambda *a: 0.0
    out = argparse.Namespace(out=os.path.join(D.HUB, 'core/ops/disk.json'))
    q, g = os.path.join(D.HUB, 'core/ops/disk_survey.json'), os.path.join(D.HUB, 'core/ops/disk_growth.json')

    # 조사 중간에 실행기가 끊은 셈: 다음 회차는 알림을 되풀이하지 않고, 잰 조각은 두고 남은 것만 잰다
    calls = []

    def du(path, depth=1):
        if len(calls) == 2:
            calls.append('끊김')
            raise KeyboardInterrupt
        calls.append(path)
        return real(path, depth)
    D.du_k = du
    try:
        D.watch(out)
        assert False
    except KeyboardInterrupt:
        pass
    first = calls[:2]
    assert n['notify'] == 1 and not os.path.exists(q) and len(D.load_tree()['work']['got']) == 2, (n, calls)
    D.watch(out)
    assert n['notify'] == 1 and T + '/hub' in first and T + '/hub' not in calls[3:] and json.load(open(out.out))['pct'] == 73.2, (n, calls)
    j, size = json.load(open(q)), {p: k for k, p in D.tree()}
    assert 7800 < size[T] < 9000 and size[T] == size[T + '/usr'] + size[T + '/srv'] + size[T + '/hub'] + size[T + '/tmp'], size
    assert size[S + '/repos/all'] >= 2900 and T + '/link' not in size and j['srv_top'][0]['path'].startswith(S + '/repos'), (size, j['srv_top'])
    gj = json.load(open(g)); assert gj['since'] == '2026-12-31' and '사본' in gj['days']['2026-12-31'], gj
    k = len(calls); D.watch(out); assert not [c for c in calls[k:] if c.startswith(S)], calls[k:]   # 그날은 다시 안 잼

    # 회차마다 조금씩만 재도 여러 번이면 끝난다
    D.du_k = real; D.DEADLINE[0] = None
    runs = [D.sweep(-1, fresh=True)]
    clock = iter(range(0, 10 ** 6, 2)); tm = D.time; D.time = type('t', (), {'time': staticmethod(lambda: next(clock))})
    for _ in range(20):
        w = D.load_tree(); w.pop('day', None); D.write(D.tree_path(), w)
        runs.append(D.sweep(3))
        if runs[-1]:
            break
    D.time = tm
    assert runs[-1] and 3 <= len(runs) < 20 and {p: k for k, p in D.tree()}[S + '/repos/all'] == size[S + '/repos/all'], runs

    # 어떤 조각이 끝내 안 재어지면 그것만 '못 잼'으로 두고 나머지로 표를 만든다
    D.du_k = lambda p, depth=1: [] if p == S + '/repos/all/x' else real(p, depth)
    assert [D.sweep(fresh=True), D.sweep(), D.sweep()] == [False, False, True] and D.load_tree()['miss'] == [S + '/repos/all/x']
    D.growth(conf, g, {p: k for k, p in D.tree()}); assert '사본' in json.load(open(g))['days']['2026-12-31']   # 전에 잰 값을 지우지 않음
    D.du_k = real

    # 디스크가 막혀 있으면 합치기와 조사를 쉰다(다만 자리가 급하면 합치기는 한다)
    did, sw = [], D.sweep
    D.share_objects, D.sweep = lambda **k: did.append('합침') or {'gb': 0, 'bad': []}, lambda *a, **k: did.append('조사')
    D.io_full = lambda *a: 80.0; D.watch(out); assert did == [], did
    D.io_full = lambda *a: 10.0; D.watch(out); assert did == ['합침', '조사'], did
    D.sweep = sw

    # 새벽에 거울을 갈아 끼운 회차는 부푼 값으로 '더 비울 곳' 편지를 쓰지 않고, 백업 뒤 회차가 쓴다(1/2)
    sent, conf['mirror_hourly'] = [], ['m']
    D.stuck_letter, D.cpu_steal = lambda t, *a: sent.append(t.hour), lambda *a: 0
    at = lambda h: setattr(D, 'now', lambda: __import__('datetime').datetime(2027, 1, 2, h, 13, tzinfo=D.KST))
    D.fit_mirror = lambda r: 'pack-x'; at(1); D.watch(out); assert sent == [], sent
    at(4); D.watch(out); assert sent == [4], sent
    D.fit_mirror = lambda r: None; at(1); os.remove(os.path.join(S, 'state', 'disk_watch.json')); D.watch(out); assert sent == [4, 1], sent

    # 시간이 다 되면 재지 않는다
    D.DEADLINE[0] = time.time() - 1
    assert D.du_k(S) == [] and D.sweep(fresh=True) is False and D.tree()
    print('통과: 끊겨도 하루 한 번 · 조각마다 이어 잼 · 못 잰 것은 따로 표시')
finally:
    shutil.rmtree(T, ignore_errors=True)
