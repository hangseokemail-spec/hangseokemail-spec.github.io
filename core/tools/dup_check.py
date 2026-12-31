#!/usr/bin/env python3
"""같은 자료를 두 곳에서 받는지 보는 검사 (2026-12-29 석스님 "같은걸 다른 곳에서 2번 모으게 하지마").

  python3 core/tools/dup_check.py                      # 지금 켜진 작업
  python3 core/tools/dup_check.py --on 이름,이름        # 이 작업들까지 켜면 어떻게 되는지(켜기 전에)
  python3 core/tools/dup_check.py --all                # 멈춘 작업까지 모두
켜진 작업이 쓰는 코드에서 바깥 주소를 모아, 같은 주소가 두 파일에 있는데 core/data/owners.json에 이유이 없으면 걸린다.
함께 켜면 겹치는 작업 짝도 owners.json(pairs)에서 본다. 걸리면 1로 끝난다.
한계: 다른 저장소의 코드와, 실행 중에 만들어지는 주소는 보지 못한다. 원천이 달라도 같은 값인 것은 pairs에 적어야 보인다.
"""
import argparse
import json
import os
import re
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
URL = re.compile(r'https?://([A-Za-z0-9.\-]+(?:/[A-Za-z0-9._\-/]*)?)')
RUN = re.compile(r'(?:\$\{?RUNNER_HUB\}?/|\$\{?RUNNER_TMP\}?/hub/)?((?:[\w\-]+/)+[\w\-]+\.(?:py|js|mjs))')
IMP = re.compile(r'^\s*(?:from|import)\s+([\w.]+(?:\s*,\s*[\w.]+)*)', re.M)
OWN = re.compile(r'seoks\.app|github|w3\.org|example\.|localhost|127\.0\.0\.1|telegram\.org|googleapis\.com|api\.anthropic\.com|schema|^[^./]+(?:/|$)')   # 우리 것과 자료가 아닌 주소


def read(p):
    try:
        with open(os.path.join(HUB, p), encoding='utf-8', errors='ignore') as f:
            return f.read()
    except OSError:
        return None


def closure(p, seen):
    """그 파일과 그 파일이 가져다 쓰는 허브 파일들."""
    p = os.path.normpath(p)
    s = None if p in seen else read(p)
    if s is None:
        return seen
    seen.add(p)
    for group in IMP.findall(s):
        for name in re.split(r'\s*,\s*', group):
            for d in (os.path.dirname(p), 'core/data'):
                closure(os.path.join(d, name.split('.')[0] + '.py'), seen)
    return seen


def addresses(p):
    """설명글을 뺀 코드의 바깥 주소."""
    s = re.sub(r'"""[\s\S]*?"""', '', read(p) or '')
    s = '\n'.join(line for line in s.splitlines() if not line.lstrip().startswith(('#', '//')))
    return {a.rstrip('/.') for a in URL.findall(s) if not OWN.search(a)}


def command(j):
    c = j.get('cmd') or j.get('run') or ''
    return ' '.join(c) if isinstance(c, list) else str(c)


def check(jobs, owners, extra=(), everything=False):
    """→ (이유 없는 겹침, 함께 켜면 겹치는 짝)."""
    live = [j for j in jobs if everything or j.get('enabled', True) or j['name'] in extra]
    names = {j['name'] for j in live}
    who = {}   # 주소 → 파일 → 작업들
    for j in live:
        files = set()
        for p in RUN.findall(command(j)):
            closure(p, files)
        for p in files:
            for a in addresses(p):
                who.setdefault(a, {}).setdefault(p, set()).add(j['name'])
    found = []
    for a, files in sorted(who.items()):
        known = owners['addresses'].get(a, {})
        new = [p for p in files if p not in known]
        if len(files) > 1 and new:
            found.append((a, {p: sorted(v) for p, v in files.items()}, new))
    pairs = [x for x in owners['pairs'] if set(x['jobs']) <= names]
    return found, pairs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--on', default='')
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args(argv)
    jobs = json.loads(read('core/runner/jobs.json'))['jobs']
    extra = {x.strip() for x in a.on.split(',') if x.strip()}
    missing = extra - {j['name'] for j in jobs}
    if missing:
        sys.exit('작업표에 없는 이름: ' + ', '.join(sorted(missing)))
    found, pairs = check(jobs, json.loads(read('core/data/owners.json')), extra, a.all)
    for addr, files, new in found:
        print(f'겹침 {addr}')
        for p, js in sorted(files.items()):
            print(f'   {"이유 없음" if p in new else "적혀 있음"} {p} ({", ".join(js[:4])}{" 등" if len(js) > 4 else ""})')
    for x in pairs:
        print(f'함께 켜면 겹침 {" + ".join(x["jobs"])}: {x["what"]}. {x["do"]}')
    print(f'이유 없는 겹침 {len(found)}, 함께 켜면 겹치는 짝 {len(pairs)}')
    return 1 if found or pairs else 0


if __name__ == '__main__':
    sys.exit(main())
