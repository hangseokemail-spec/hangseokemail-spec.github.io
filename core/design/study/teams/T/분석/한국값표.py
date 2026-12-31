#!/usr/bin/env python3
"""한국값.json을 갈래 × 요소 표로 바꾼다. python3 한국값표.py 한국값.json > 한국값표.md"""
import json, sys
O = json.load(open(sys.argv[1], encoding='utf-8')); KR = [k for k in O if not k.startswith(('외국', '미국', '빼어난'))]; FR = [k for k in O if k.startswith(('외국', '미국'))]; BK = [k for k in O if k.startswith('빼어난')]
pc, x1, x2, n0, k3 = (lambda v: f'{v * 100:.0f}%'), (lambda v: f'{v:.1f}'), (lambda v: f'{v:.2f}'), (lambda v: f'{v:.0f}'), (lambda v: f'{v * 100:.0f}')
S = [('색', [('color_1', '가장 넓은 색', pc), ('color_2', '둘째 색', pc), ('color_3', '셋째 색', pc), ('accent', '강조색', pc), ('hue_n', '색상 갈래 수', n0), ('C_mean', '평균 진하기(0~30쯤)', lambda v: f'{v * 100:.1f}'), ('C_p95', '가장 진한 곳', k3), ('vivid', '선명한 색 넓이', pc), ('warm', '따뜻한 색', pc), ('cool', '차가운 색', pc), ('L_mean', '평균 밝기(0~100)', k3), ('L_sd', '밝기의 폭', k3), ('squint', '흐려도 남는 명암', k3)]),
     ('글자', [('text_max', '가장 큰 글자 높이(화면 높이에서)', pc), ('title_w', '제목 한 줄 너비', pc), ('title_weight', '획 굵기(글자 높이에서)', pc), ('line_gap', '줄 간격(글자 높이의 몇 배)', x2), ('text_ratio', '큰 글자는 가운데 크기의 몇 배', x1), ('text_n', '글 덩이 수', n0), ('text_sizes', '크기 단계 수', n0), ('text_area', '글자가 덮은 넓이', pc), ('text_contrast', '글자와 바탕의 대비', x1), ('text_y', '제목의 세로 자리(위가 0)', pc)]),
     ('여백과 배치', [('empty', '빈 곳', pc), ('empty_big', '가장 큰 빈 덩이', pc), ('subj_area', '주인공 넓이', pc), ('subj_x', '주인공 가로 자리', pc), ('subj_y', '주인공 세로 자리', pc), ('subj_clear', '주인공 둘레가 빈 정도', pc), ('title_on_subj', '제목이 주인공과 겹친 몫', pc), ('sym_lr', '좌우 대칭', pc)]),
     ('질감과 모양', [('edge', '윤곽이 있는 넓이', pc), ('flat', '판판한 면', pc), ('soft', '부드럽게 변하는 면', pc), ('grain', '바탕의 결', x2), ('line_h', '가로선 몫', pc), ('line_v', '세로선 몫', pc), ('line_diag', '비스듬한 선 몫', pc), ('line_other', '곡선과 잔무늬 몫', pc)])]


def cell(o, k, f):
    a = o['뽑힌'].get(k)
    if not isinstance(a, list) or a[3] < 15: return ''
    s = f"{f(a[0])} ({f(a[1])}~{f(a[2])})"; b = o.get('평범', {}).get(k); m = o.get('몫', {}).get(k)
    return s + (f' / {f(b[0])}' + ('*' if m and m[2] > 2.58 else '') if b else '')


print('# 한국 디자인 값표 (12/25, T팀)\n\n`한국값.py`가 잰 값을 그대로 옮긴 표다. 칸은 **많이 뽑힌 쪽의 가운데값 (가운데 절반의 범위) / 평범한 쪽의 가운데값**이다. `*`는 짝끼리 견줘 우연으로 보기 어려운 차이(양쪽 검정 p<0.01, 여러 번 견준 몫은 고치지 않음)다. 빼어난 작품에는 짝이 없어 범위만 적었다. 재는 말의 뜻은 `요소.md`에 있다.\n')
for L, h in ((KR, '한국에서 많이 뽑힌 것'), (FR, '외국에서 많이 뽑힌 것'), (BK, '한국의 빼어난 작품(뱅크)')):
    if not L: continue
    print(f'## {h}\n')
    for t, E in S:
        for i in range(0, len(L), 5):
            G = L[i:i + 5]; print(f"### {t}\n| 요소 | " + ' | '.join(f"{g} {O[g]['n']}{'쌍' if '평범' in O[g] else '점'}" for g in G) + ' |\n|---|' + '---|' * len(G))
            for k, n, f in E: print(f'| {n} | ' + ' | '.join(cell(O[g], k, f) for g in G) + ' |')
            print()
    C = ['흰색', '회색', '검정', '분홍', '빨강', '주황·갈색', '노랑', '초록', '청록', '파랑', '보라']
    print('### 색이 차지하는 넓이(뽑힌 쪽 평균)\n| 갈래 | ' + ' | '.join(C) + ' |\n|---|' + '---|' * len(C))
    for g in L: print(f'| {g} | ' + ' | '.join(pc(O[g]['뽑힌']['색'][c]) for c in C) + ' |')
    print()
    print('### 제목 글자색과 바탕색에서 가장 잦은 짝(어림)\n| 갈래 | 첫째 | 둘째 | 셋째 |\n|---|---|---|---|')
    for g in L:
        q = O[g]['뽑힌'].get('제목 짝')
        if q: print(f'| {g} | ' + ' | '.join(f'{a} {b:.0%}' for a, b in list(q.items())[:3]) + ' |')
    print()
