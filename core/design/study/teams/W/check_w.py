#!/usr/bin/env python3
"""W팀 카드를 올리기 전에 거른다.  check_w.py [id 앞부분]"""
import glob, json, os, re, sys
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(H, 'tools'))
import check_art as A
V = '구조 비율 색짝 반복 빈자리 옮겨쓰기'
A.VALUES = {'한국미': V, '세계무늬': V, '자연': V + ' 색의정체'}
A.LETTER = {'w': None}


def check(d):
    bad = [x for x in A.check(d) if 'ZONES' not in x]
    try:
        c = json.load(open(d + '/card.json', encoding='utf-8'))
    except (OSError, ValueError):
        return bad
    if not re.search(r'\d', json.dumps(c.get('values', {}).get('비율', ''))):
        bad.append('비율에 숫자가 없음')
    if len(re.findall(r'#[0-9a-fA-F]{6}', json.dumps(c.get('values', {}).get('색짝', '')))) < 2:
        bad.append('색짝에 색값이 둘 없음')
    if c.get('art') == '자연' and not str(c.get('근거', '')).count('http'):
        bad.append('자연 카드에 근거 주소가 없음')
    if os.path.exists(d + '/src.jpg') and not {'who', 'license', 'url'} <= set(c.get('src') or {}):
        bad.append('src.jpg의 src(who, license, url)가 없음')
    if not os.path.exists(d + '/demo.jpg'):
        bad.append('demo.jpg 없음')
    return bad


if __name__ == '__main__':
    pre, n, b = (sys.argv[1:] or ['w'])[0], 0, 0
    for d in sorted(glob.glob(os.path.join(H, 'elements', pre + '*'))):
        got = check(d)
        n += 1
        if got:
            b += 1
            print(os.path.basename(d) + ': ' + '; '.join(got))
    print(f'카드 {n}장, 문제 {b}')
    sys.exit(b > 0)
