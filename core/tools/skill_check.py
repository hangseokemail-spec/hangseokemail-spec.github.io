#!/usr/bin/env python3
"""스킬 원본 점검 — 계정 사본이 다시 낡지 않게(2026-12-22 오퍼스 5.6 개선 '마', 모델 호출 0).

  python3 core/tools/skill_check.py check     # 문제를 한 줄씩(없으면 '문제 없음'), 끝 코드 0/1
  python3 core/tools/skill_check.py index     # core/skills/index.json 다시 씀(이름·원본·판·지문·계정)
  python3 core/tools/skill_check.py mine <스킬 폴더 뿌리> --account A|B   # 지금 세션에 보이는 계정 사본과 원본 비교(기록은 하지 않음)
  python3 core/tools/skill_check.py selftest

보는 것: ① 글이 가리키는 허브 경로가 있나 ② 같은 이름의 원본이 둘인가 ③ '판' 줄이 있나 ④ 앞머리 이름 = 폴더 이름
        ⑤ index.json이 지금 원본과 맞나 ⑥ 없앤 스킬 이름을 다른 스킬이 부르나.
서버 doc-watch(매일 21:30)가 check를 같이 돌려 core/ops/doc_watch/<날짜>.md에 싣는다.
"""
import glob
import hashlib
import json
import os
import re
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ROOTS = ('core/skills', 'core/b/skills')
INDEX = 'core/skills/index.json'
PATH_RE = re.compile(r'`((?:core|brief|radar|stock|chart)/[A-Za-z0-9_./가-힣-]+)`')
PAN_RE = re.compile(r'^> 판 (20\d\d-\d\d-\d\d)\b', re.M)
# 합치거나 없앤 스킬 → 이어받은 스킬. 새 글이 옛 이름을 부르면 알린다('옛 스킬' 줄은 빼고)
GONE = {'seoks-ai-link': 'seoks-cli-agents', 'seoks-hq-report': 'seoks-app-upload', 'app-launch': 'seoks-app-upload',
        'aws-server-deploy': 'seoks-app-upload', 'hq-mailbox': 'seoks-hq-contact', 'seoks-paper': '(없앰)', 'seoks-finance-system-first': '(없앰)'}
# 필요할 때만 생기는 파일 — 없다고 알리지 않음
SOMETIMES = {'core/a/LIMIT.json', 'core/b/LIMIT.json', 'core/a/duet_pulse.json'}


def read(p, hub=HUB):
    with open(os.path.join(hub, p), encoding='utf-8') as f:
        return f.read()


def skills(hub=HUB):
    out = []
    for r in ROOTS:
        for p in sorted(glob.glob(os.path.join(hub, r, '*', 'SKILL.md'))):
            out.append((os.path.basename(os.path.dirname(p)), os.path.relpath(p, hub)))
    return out


def body(txt):
    """앞머리 따옴표·끝 줄바꿈처럼 저장할 때 바뀌는 것은 빼고 견준다."""
    m = re.match(r'---\n(.*?)\n---\n', txt, re.S)
    return '\n'.join(l.rstrip() for l in (txt[m.end():] if m else txt).strip().splitlines())


def sha(txt):
    return hashlib.sha256(body(txt).encode()).hexdigest()[:12]


def head(txt, key):
    m = re.search(rf'^{key}:\s*(.*)$', txt, re.M)
    return m.group(1).strip().strip('"') if m else ''


def rows(hub=HUB):
    try:
        old = {r['name']: r for r in json.loads(read(INDEX, hub))['skills']}
    except (OSError, ValueError, KeyError):
        old = {}
    out = []
    for n, p in skills(hub):
        t = read(p, hub)
        m = PAN_RE.search(t)
        out.append({'name': n, 'src': p, 'pan': m.group(1) if m else '', 'sha': sha(t), 'bytes': len(t.encode()),
                    'accounts': old.get(n, {}).get('accounts', '')})
    return out


def check(hub=HUB):
    bad, seen = [], {}
    for n, p in skills(hub):
        t = read(p, hub)
        if n in seen:
            bad.append(f'{n}: 원본이 둘 — {seen[n]} · {p}')
        seen[n] = p
        if head(t, 'name') != n:
            bad.append(f'{p}: 앞머리 이름({head(t, "name")})이 폴더 이름과 다름')
        if not PAN_RE.search(t):
            bad.append(f"{p}: '판' 줄 없음")
        for q in sorted(set(PATH_RE.findall(t))):
            if q in SOMETIMES or os.path.exists(os.path.join(hub, q.rstrip('/'))):
                continue
            bad.append(f'{p}: 없는 경로 {q}')
        for l in t.splitlines():
            if '옛 스킬' in l:
                continue
            for g, to in GONE.items():
                if re.search(rf'(?<![\w-]){re.escape(g)}(?![\w-])', l):
                    bad.append(f'{p}: 없앤 스킬 {g}을 부름 → {to}')
    try:
        idx = {r['name']: r['sha'] for r in json.loads(read(INDEX, hub))['skills']}
        now = {r['name']: r['sha'] for r in rows(hub)}
        diff = sorted(k for k in set(idx) | set(now) if idx.get(k) != now.get(k))
        if diff:
            bad.append('index.json이 지금 원본과 다름(skill_check.py index 다시): ' + ', '.join(diff))
    except (OSError, ValueError, KeyError):
        bad.append('core/skills/index.json 없음 또는 깨짐')
    return bad


def index():
    d = {'about': '스킬 원본 목록(core/tools/skill_check.py index가 만듦). accounts = 그 스킬을 두는 계정(손으로 적음), pan = 원본을 고친 날, sha = 본문 지문',
         'skills': rows()}
    with open(os.path.join(HUB, INDEX), 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f"index.json — 스킬 {len(d['skills'])}개")
    return 0


def mine(root, acc):
    idx = {r['name']: r for r in rows()}
    copy = {}
    for p in glob.glob(os.path.join(root, '**', 'SKILL.md'), recursive=True):
        copy[os.path.basename(os.path.dirname(p))] = p
    n = 0
    for k in sorted(set(copy) | {k for k, r in idx.items() if acc in r['accounts']}):
        if k in GONE and k in copy:
            print(f'지울 것 {k} → {GONE[k]}')
        elif k not in idx:
            continue
        elif k not in copy:
            print(f'올릴 것 {k} ({idx[k]["src"]})')
        else:
            with open(copy[k], encoding='utf-8') as f:
                if sha(f.read()) == idx[k]['sha']:
                    continue
            print(f'다시 저장 {k} (원본 판 {idx[k]["pan"] or "?"})')
        n += 1
    print(f'계정 {acc} — 손볼 것 {n}개')
    return 0


def selftest():
    import tempfile
    h = tempfile.mkdtemp()

    def w(p, s):
        os.makedirs(os.path.dirname(os.path.join(h, p)), exist_ok=True)
        with open(os.path.join(h, p), 'w', encoding='utf-8') as f:
            f.write(s)
    ok = '---\nname: "a"\ndescription: "x"\n---\n\n# 가\n> 판 2026-12-22\n글 `core/x.md`\n'
    w('core/x.md', 'x')
    w('core/skills/a/SKILL.md', ok)
    w('core/skills/index.json', json.dumps({'skills': [{'name': 'a', 'sha': sha(ok)}]}))
    T = [check(h) == []]
    T.append(sha(ok) == sha(ok.replace('"a"', 'a').rstrip()))            # 따옴표·끝 줄바꿈은 같은 것으로
    w('core/b/skills/a/SKILL.md', ok.replace('core/x.md', 'core/none.md').replace('> 판 2026-12-22\n', '').replace('글', '글 seoks-ai-link'))
    b = '\n'.join(check(h))
    T += [k in b for k in ('원본이 둘', '없는 경로 core/none.md', "'판' 줄 없음", '없앤 스킬 seoks-ai-link', 'index.json이 지금 원본과 다름')]
    print(f'통과 {len(T)}' if all(T) else ('틀림', [i for i, x in enumerate(T) if not x], b))
    return 0 if all(T) else 1


def main(a):
    if a[:1] == ['selftest']:
        return selftest()
    if a[:1] == ['index']:
        return index()
    if a[:1] == ['check']:
        b = check()
        print('\n'.join(b) if b else '문제 없음')
        return 1 if b else 0
    if a[:1] == ['mine'] and len(a) >= 4 and a[2] == '--account':
        return mine(a[1], a[3])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
