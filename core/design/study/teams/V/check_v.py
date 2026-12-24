#!/usr/bin/env python3
"""V팀(물건과 재질) 카드 거르기. tools/check_art.py의 규칙에 V의 칸을 더해 같은 눈으로 본다.
  python3 core/design/study/teams/V/check_v.py [자리 번호]     끝 코드 0이면 올려도 된다"""
import glob, os, sys
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(H, 'tools'))
import check_art as c
c.VALUES.setdefault('물건', '모양 비율 재질 이음새 빛 색')
c.LETTER.setdefault('v', '물건')
bad = n = 0
for d in sorted(glob.glob(os.path.join(H, 'elements', f'v-{sys.argv[1] + "-" if len(sys.argv) > 1 else ""}*'))):
    n += 1
    got = c.check(d)
    if not os.path.exists(os.path.join(d, 'demo.jpg')):
        got.append('demo.jpg가 없음')
    bad += bool(got)
    if got:
        print(os.path.basename(d) + ': ' + '; '.join(got))
print(f'카드 {n}장, 문제 {bad}')
sys.exit(bool(bad))
