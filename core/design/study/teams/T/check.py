#!/usr/bin/env python3
"""증거 줄의 꼴을 본다. check.py [findings/t1.jsonl …]  걸린 것이 없으면 0."""
import glob, json, os, sys

H = os.path.dirname(os.path.abspath(__file__))
NEED = ('id', 'q', 'claim', 'verdict', 'grade', 'why_grade', 'study', 'size_plain', 'split', 'rule', 'dont', 'by')
VERDICT = {'맞음', '조건부', '엇갈림', '틀림', '모름'}


def problems(row):
    out = [f'{k} 없음' for k in NEED if k not in row]
    if row.get('verdict') not in VERDICT:
        out.append(f"verdict {row.get('verdict')}")
    if row.get('grade') not in {'강', '중', '약'}:
        out.append(f"grade {row.get('grade')}")
    if not row.get('study'):
        out.append('근거가 비었음')
    for s in row.get('study') or []:
        if not str(s.get('url', '')).startswith('https://'):
            out.append(f"주소 {s.get('url')}")
        if s.get('read') not in {'전문', '초록', '자료 직접 계산'}:
            out.append(f"read {s.get('read')}")
        if s.get('read') != '자료 직접 계산' and not s.get('quote'):
            out.append(f"원문 문장 없음: {s.get('cite')}")
    return out


def main(paths):
    seen, bad, n = {}, 0, 0
    for p in paths or sorted(glob.glob(os.path.join(H, 'findings', '*.jsonl'))):
        for i, line in enumerate(open(p, encoding='utf-8'), 1):
            if not line.strip():
                continue
            n += 1
            try:
                row = json.loads(line)
            except ValueError as e:
                bad += 1
                print(f'{os.path.basename(p)}:{i} JSON 아님 {e}')
                continue
            issues = problems(row)
            if row.get('id') in seen:
                issues.append(f"id 겹침 {seen[row['id']]}")
            seen[row.get('id')] = f'{os.path.basename(p)}:{i}'
            if issues:
                bad += 1
                print(f"{os.path.basename(p)}:{i} [{row.get('id')}] " + ' · '.join(issues))
    print(f'{n}줄, 걸린 것 {bad}줄')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
