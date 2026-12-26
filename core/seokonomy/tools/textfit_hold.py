#!/usr/bin/env python3
"""대기판 글자 맞춤(들쭉)을 미리 잰다 — 승인기는 공개 보고에 이 값이 0으로 적혀 있어야 허락하는데, 서버와 크로미움이 없는 자리는 재지 못한다.
  python3 core/seokonomy/tools/textfit_hold.py --sat 2026-12-26   → core/seokonomy/check/textfit-<토>.json, 0이 아니거나 못 재면 끝 코드 1
  python3 core/seokonomy/tools/textfit_hold.py --selftest
- 값은 글 지문(text_sha)에 묶는다. 글이 한 글자라도 바뀌면 publish.py가 이 값을 쓰지 않는다(다시 재야 함). 잠금이 붙이는 칸만 지문에서 뺀다.
- 두 번 잰다: v3 화면(old)과 새 화면 글(n3)을 놓은 화면(new). 둘 다 0이어야 0이다.
- 크로미움이 없는 자리에서는 깃허브로: core/heavy/req/에 {"name": "seokonomy_textfit", "args": "--sat <토>"}
"""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
LOCK_KEYS = ('checks', 'state', 'locked_at', 'published_at')   # 잠금·공개가 붙이는 칸 — 화면 글이 아님


def text_sha(doc):
    d = {k: v for k, v in doc.items() if k not in LOCK_KEYS}
    return hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def measured(root, sat, doc):
    """이 글을 잰 값(들쭉 수). 잰 적이 없거나 글이 바뀌었으면 None."""
    try:
        with open(os.path.join(root, 'core/seokonomy/check', f'textfit-{sat}.json'), encoding='utf-8') as f:
            r = json.load(f)
    except (OSError, ValueError):
        return None
    n = r.get('textfit')
    return n if isinstance(doc, dict) and r.get('text_sha') == text_sha(doc) and isinstance(n, int) and not isinstance(n, bool) else None


def audit(t):
    r = subprocess.run([sys.executable, 'core/ui/audit_textfit.py', '--root', t, '--url', '/seokonomy/', '--sizes', '세로,가로,폰'],
                       cwd=ROOT, capture_output=True, text=True, timeout=600)
    m = re.search(r'합계 들쭉 (\d+)상자', r.stdout)
    boxes = [int(x) for x in re.findall(r'여러 줄 상자 (\d+)', r.stdout)]
    ok = m and boxes and min(boxes) > 0   # 빈 화면을 재고 0이라 하지 않게
    return (int(m.group(1)) if ok else None), [x for x in (r.stdout + '\n' + r.stderr).splitlines() if x.strip()][-40:]


def main(a):
    if '--selftest' in a:
        return selftest()
    sat = a[a.index('--sat') + 1]
    with open(os.path.join(ROOT, 'core/seokonomy/hold', sat, 'seokonomy.json'), encoding='utf-8') as f:
        doc = json.load(f)
    t = os.path.join(tempfile.mkdtemp(), 'site')
    shutil.copytree(ROOT, t, symlinks=True, ignore=shutil.ignore_patterns('.git', 'node_modules', 'priv'))
    iss = os.path.join(t, 'core/seokonomy/issues')
    with open(os.path.join(iss, sat + '.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False)
    p = os.path.join(iss, 'index.json')
    with open(p, encoding='utf-8') as f:
        ix = json.load(f)
    ix['issues'] = [{'issue': 0, 'date': sat, 'headline': '', 'summary': '', 'v': 3}] + [x for x in ix['issues'] if x.get('date') != sat]
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(ix, f, ensure_ascii=False)
    old, l1 = audit(t)
    sys.path.insert(0, HERE)
    import n3
    said = n3.put(t, sat, doc)
    new, l2 = audit(t)
    fit = None if old is None or new is None else old + new
    kst = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
    with open(os.path.join(ROOT, 'core/seokonomy/check', f'textfit-{sat}.json'), 'w', encoding='utf-8') as f:
        json.dump({'sat': sat, 'at': kst, 'text_sha': text_sha(doc), 'textfit': fit, 'old': old, 'new': new, 'n3': str(said), 'lines_old': l1, 'lines_new': l2}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('글자 맞춤', sat, '들쭉', fit, f'(v3 {old} · 새 화면 {new})')
    return 0 if fit == 0 else 1


def selftest():
    t = tempfile.mkdtemp()
    os.makedirs(os.path.join(t, 'core/seokonomy/check'))
    d = {'tabs': ['가'], 'nums': {'n1': {'v': 1}}}
    w = lambda n, x=d: json.dump({'textfit': n, 'text_sha': text_sha(x)}, open(os.path.join(t, 'core/seokonomy/check/textfit-s.json'), 'w'))   # noqa: E731
    assert measured(t, 's', d) is None
    w(0)
    assert measured(t, 's', d) == 0 and measured(t, 's', dict(d, state='locked', checks={'ok': True}, locked_at='x')) == 0
    assert measured(t, 's', dict(d, tabs=['나'])) is None and measured(t, 's', dict(d, nums={'n1': {'v': 2}})) is None
    w(3)
    assert measured(t, 's', d) == 3
    w(None)
    assert measured(t, 's', d) is None
    shutil.rmtree(t)
    print('textfit_hold 시험 통과')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
