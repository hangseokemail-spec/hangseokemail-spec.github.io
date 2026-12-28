#!/usr/bin/env python3
"""밤 해석판 본문에서 등록 명령을 만들어 장부(core/interp/ledger.jsonl)에 적는다. 손으로 옮기다 틀리는 것을 막는다.

  python3 core/interp/tools/night_register.py <글.md> --date YYYY-MM-DD [--hold]          보여 주기만
  python3 core/interp/tools/night_register.py <글.md> --date YYYY-MM-DD [--hold] --write  적기(interp.py new)
글 한 항목의 모양은 night_check.py 설명과 같다. 선행 후보(B)는 제목 앞에 '선행 후보: '를 붙인다. 공개 장부에는 id·제목·확인일·확신·실·면만 간다.
"""
import argparse, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ID = r'N-\d{8}-\d+'


def items(text):
    """[{id, frm, state, title, conf, check, thread, frame, b}]"""
    out, sec = [], ''
    blocks = re.split(r'(?m)^(?=## |### |\d+\. )', text)
    for b in blocks:
        m = re.match(r'## ([A-D])\.', b)
        if m:
            sec = m.group(1)
        me = re.search(r'\((' + ID + r'), 확신 (\d+)([^)]*)\)', b)
        if sec not in ('A', 'B') or not me:
            continue
        fr = re.search(r'← (' + ID + r') · (굵어짐|그대로|약해짐|끊김)', b)
        ck = re.findall(r'확인일 (\d{4}-\d{2}-\d{2})', b)
        head = b.split('\n', 1)
        ti = re.search(r'\*\*([^*]+)\*\*', head[1] if sec == 'A' and len(head) > 1 else b)
        th, fm = re.search(r'실 ([\w-]+)', me.group(3)), re.search(r'면 (F-[\w-]+)', me.group(3))
        out.append({'id': me.group(1), 'conf': me.group(2), 'frm': fr and fr.group(1), 'state': fr and fr.group(2), 'check': ck[-1] if ck else None,
                    'title': ('선행 후보: ' if sec == 'B' else '') + (ti.group(1).strip() if ti else ''), 'thread': th and th.group(1), 'frame': fm and fm.group(1)})
    return out


def cmd(i, date, hold):
    c = [sys.executable, os.path.join(HERE, 'interp.py'), 'new', '--kind', 'night', '--date', date, '--id', i['id'], '--title', i['title'], '--conf', i['conf']]
    for k, v in (('--check', i['check']), ('--from', i['frm']), ('--state', i['state']), ('--thread', i['thread']), ('--frame', i['frame'])):
        c += [k, v] if v else []
    return c + (['--hold'] if hold else [])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('file'); ap.add_argument('--date', required=True); ap.add_argument('--hold', action='store_true'); ap.add_argument('--write', action='store_true')
    x = ap.parse_args()
    got = items(open(x.file, encoding='utf-8').read())
    bad = [i['id'] for i in got if not i['title'] or not i['check'] or i['id'][2:10] != x.date.replace('-', '')]
    if not got or bad:
        sys.exit(f'항목을 읽지 못함: {bad or "항목 없음"}')
    for i in got:
        print(' '.join(repr(a) if ' ' in a else a for a in cmd(i, x.date, x.hold)[2:]))
        if x.write:
            r = subprocess.run(cmd(i, x.date, x.hold), text=True, capture_output=True)
            print('  →', (r.stdout + r.stderr).strip())
            if r.returncode:
                sys.exit(1)
