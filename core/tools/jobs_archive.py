#!/usr/bin/env python3
"""작업표 정리 — 꺼진 작업과 끝난 한 번짜리를 core/runner/jobs.json에서 core/runner/jobs_archive.json으로 옮긴다(12/22 오퍼스 5.6 점검 나).

실행기는 jobs.json만 읽는다. 되살릴 때는 보관 파일의 칸을 그대로 jobs.json에 되돌려 넣으면 된다.
남기는 것: 다른 작업의 after가 부르는 이름, 깨우기 파일(core/runner/kick/<이름>.txt)이 있는 이름, 다른 작업·코드가 이름을 적어 둔 것, 메모에 '보류'라고 적은 것.
  python3 core/tools/jobs_archive.py          # 무엇을 옮길지 보기만
  python3 core/tools/jobs_archive.py --write  # 옮기기
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JOBS = os.path.join(HUB, 'core', 'runner', 'jobs.json')
ARCH = os.path.join(HUB, 'core', 'runner', 'jobs_archive.json')
KST = dt.timezone(dt.timedelta(hours=9))


def ended_once(j, today):
    return bool(j.get('once')) and not any(j.get(k) for k in ('cron', 'watch', 'after', 'wake_dir')) and (j.get('once_until') or j['once'])[:10] < today


def code_text():
    out = []
    ls = subprocess.check_output(['git', 'ls-files', '-z', '*.py', '*.js', '*.mjs', '*.sh', '*.yml', '*.html'], cwd=HUB).decode().split('\0')
    for f in ls:
        p = os.path.join(HUB, f)
        if f and '/results/' not in f and os.path.exists(p) and os.path.getsize(p) < 800_000:
            out.append(open(p, encoding='utf-8', errors='ignore').read())
    return '\n'.join(out)


def pick(d, today, kicks, code):
    jobs = d['jobs']
    cand = {j['name'] for j in jobs if not j.get('enabled', True) or ended_once(j, today)}
    note = lambda k: k.startswith(('note', 'about')) or k.endswith('why')
    rest = json.dumps([{k: v for k, v in j.items() if not note(k)} for j in jobs if j['name'] not in cand] + [d.get('server')], ensure_ascii=False)
    named = lambda n, t: n in t and re.search(r'(?<![\w-])' + re.escape(n) + r'(?![\w-])', t)
    return {j['name'] for j in jobs if j['name'] in cand and j['name'] not in kicks and not str(j.get('note', '')).startswith('보류')
            and not named(j['name'], rest) and not named(j['name'], code)}


def main():
    d = json.load(open(JOBS, encoding='utf-8'))
    now = dt.datetime.now(KST)
    kicks = {f[:-4] for f in os.listdir(os.path.join(HUB, 'core', 'runner', 'kick')) if f.endswith('.txt')}
    # 끝난 지 하루는 두고 본다(어제 끝난 것까지는 놓침 점검이 본다)
    go = pick(d, (now - dt.timedelta(days=1)).date().isoformat(), kicks, code_text())
    print(f'작업 {len(d["jobs"])}개 가운데 {len(go)}개를 옮김:', ', '.join(j['name'] for j in d['jobs'] if j['name'] in go))
    if '--write' not in sys.argv or not go:
        return
    a = json.load(open(ARCH, encoding='utf-8')) if os.path.exists(ARCH) else {
        'about': '꺼진 작업·끝난 한 번짜리 보관 — 실행기는 읽지 않는다. 되살리려면 칸을 jobs.json에 되돌려 넣는다(core/tools/jobs_archive.py)', 'jobs': []}
    a['jobs'] = [j for j in a['jobs'] if j['name'] not in go] + [dict(j, archived=now.date().isoformat()) for j in d['jobs'] if j['name'] in go]
    d['jobs'] = [j for j in d['jobs'] if j['name'] not in go]
    for p, x in ((ARCH, a), (JOBS, d)):   # 보관을 먼저 쓰고 작업표를 줄인다
        with open(p + '.tmp', 'w', encoding='utf-8') as f:
            f.write(json.dumps(x, ensure_ascii=False, indent=1) + '\n')
        os.replace(p + '.tmp', p)


if __name__ == '__main__':
    main()
