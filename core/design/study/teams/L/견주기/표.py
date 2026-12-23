#!/usr/bin/env python3
"""판 기록에서 장마다 한 줄씩 표를 뽑는다. 표.py <견줌.jsonl> [되붙임.jsonl]"""
import json, sys
N = dict(hip='힙합 전시 포스터', jaz='재즈 축제 포스터', soe='쇤다 포스터 연작', kin='키노무랄 포스터', cas_a='퀘벡 표지', cas_b='퀘벡 자료 면', heg_num='헤가우 숫자', sha='도시 그늘 지도', hea='난방 그림책 고리', bal='풍선', pole='장대높이뛰기', hea5='난방 그림책 경주로', ecl='개기일식', mus='박물관 자료', cas_c='퀘벡 여는 면', gos_toc='고스텔리 차례', ir='임프레사 리비스타', hea4='난방 그림책 여는 면', tec='기술박물관')
R = [json.loads(l) for l in open(sys.argv[1])]; T = [json.loads(l) for l in open(sys.argv[2])] if len(sys.argv) > 2 else []
g = lambda r: f"{N.get(r['상대'].removesuffix('_t'), r['상대'])} {sum(v['표']!='상대' for v in r['심판'] if not v['알아봄'].strip())}/{sum(not v['알아봄'].strip() for v in r['심판'])}"
print('| 장 | 본선에서 진 판 | 마지막에 이어 버틴 판 | 고침 | 크게 당긴 상대와 한 판 더 |\n|---|---|---|---|---|')
for s in sorted({r['장'] for r in R}):
    X = [r for r in R if r['장'] == s]; last = []
    for r in reversed(X):
        if r['결과'] == '짐' or r['고친횟수'] != X[-1]['고친횟수']: break
        last.insert(0, r)
    print('|', s, '|', ', '.join(g(r) for r in X if r['결과'] == '짐') or '없음', '|', ', '.join(map(g, last)) or '없음', '|', X[-1]['고친횟수'], '|', ', '.join(g(r) + (' 버팀' if r['결과'] == '버팀' else ' 짐') for r in T if r['장'] == s) or '안 함', '|')
