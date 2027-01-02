#!/usr/bin/env python3
"""감시 지문 나눠 쓰기 시험(12/21 B 실행기) — 같은 커밋이면 파일 목록·받기는 한 번만, 지문 값은 예전 그대로.
  python3 core/runner/test_watch_share.py"""
import argparse, contextlib, fnmatch, hashlib, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R

HUBDIR = os.path.abspath(os.path.join(R.HERE, '..', '..'))
n_ok = 0


def ok(c, what):
    global n_ok
    assert c, what
    n_ok += 1
    print('  ✓', what)


def old_sig(files, paths, exclude=()):
    """고치기 전 식(견줌용)."""
    h = hashlib.sha1()
    for path, blob in files:
        if any(path == p or fnmatch.fnmatch(path, p) or path.startswith(p.rstrip('/') + '/') for p in paths) and not any(fnmatch.fnmatch(path, x) for x in exclude):
            h.update((path + blob).encode())
    return h.hexdigest()[:16]


def main():
    R.A = argparse.Namespace(root='/nonexistent', no_pull=True, now=False, jobs=None, no_push=True)
    files = R.tree_list(HUBDIR)
    jobs = json.load(open(os.path.join(R.HERE, 'jobs.json'), encoding='utf-8'))['jobs']
    ws = [(w.get('paths', ['**']), w.get('exclude', [])) for j in jobs for w in j.get('watch', [])]
    ok(all(R.tree_sig(None, p, e, files=files) == old_sig(files, p, e) for p, e in ws), f'작업표 감시 {len(ws)}칸 지문이 예전 식과 같음')

    calls = {'fetch': 0, 'list': 0}
    R.take_locks = lambda names: []
    R.tree_list = lambda d, rev='HEAD': calls.__setitem__('list', calls['list'] + 1) or files
    fail = [False]

    def ens(*a, **k):
        calls['fetch'] += 1
        if fail[0]:
            raise RuntimeError('git fetch 실패')
        return HUBDIR
    R.ensure_repo = ens
    heads = {'_t': time.time(), 'x@main': 'h1'}
    J = [{'name': f'j{i}', 'watch': [{'repo': 'x', 'paths': [p]}]} for i, p in enumerate(('core/**', 'brief/**', 'radar'))]
    js = [{} for _ in J]
    for j, s in zip(J, js):
        R.watch_check('main', j, s, heads)
    ok(calls == {'fetch': 1, 'list': 1}, '같은 저장소 감시 셋 — 받기·목록 한 번')
    ok(all(s['watch'] for s in js), '처음 본 것은 기록만')
    files[:] = [(p, 'zz' if p.startswith('brief/') else b) for p, b in files]
    heads = {'_t': time.time() + 1, 'x@main': 'h2'}
    r = [R.watch_check('main', j, s, heads) for j, s in zip(J, js)]
    ok([bool(x) for x in r] == [False, True, False] and calls['fetch'] == 2, '바뀐 경로만 깨움')

    fail[0], heads = True, {'_t': time.time() + 2, 'x@main': 'h3'}
    was = json.dumps(js[1], sort_keys=True)
    for j, s in zip(J, js):
        with contextlib.suppress(RuntimeError):
            R.watch_check('main', j, s, heads)
    ok(calls['fetch'] == 3 and json.dumps(js[1], sort_keys=True) == was, '받기가 실패하면 그 차례엔 한 번만 기다리고 기록은 그대로')
    fail[0], heads = False, {'_t': time.time() + 3, 'x@main': 'h3'}
    files[:] = [(p, 'yy' if p.startswith('brief/') else b) for p, b in files]
    ok(bool(R.watch_check('main', J[1], js[1], heads)), '다음 차례에 다시 받아 놓치지 않음')
    print('통과', n_ok)


if __name__ == '__main__':
    main()
