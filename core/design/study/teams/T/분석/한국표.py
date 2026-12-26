#!/usr/bin/env python3
"""앞서 만든 표(12/24)와 새로 받은 한국 짝을 한국물음.md의 갈래로 합쳐 한국견주기.py가 읽을 표를 만든다.
  python3 한국표.py --old 표.jsonl --ytold 유튜브목록.jsonl --new 한국폴더 --face face.jsonl --feats table.py의-feats가-든-파일 --out 표.jsonl"""
import argparse, collections, json, os

NEW = {'유튜브': None, '웹툰': '웹툰 대표 그림', '이모티콘': '이모티콘', '책': None, '앱': None}
GAME = set('시뮬레이션 롤플레잉 캐주얼 퍼즐 어드벤처 전략 액션 스포츠 아케이드 학습 카지노 카드 보드 단어 퀴즈 음악 레이싱'.split())  # 구글 플레이의 게임 갈래
OLD = {'미국 게임 소개 화면': ('외국', '게임'), '미국 앱 소개 화면': ('외국', '앱'), '발표(조회)': ('외국', None), '웹사이트(상 후보)': ('외국', None), '유튜브(조회)': ('외국', '유튜브'),
       '한국 게임 소개 화면': ('한국', '게임'), '한국 앱 소개 화면': ('한국', '앱'), '한국 어린이책 표지': ('한국', None), '한국 잡지 표지': ('한국', None), '영화 포스터(흥행)': ('한국', None)}
PRELOAD = ('Samsung', 'SKTelecom', 'SK TELECOM', 'KT Corp', 'LG U', 'LG Uplus', 'LG Electronics', 'Google')  # 처음부터 깔려 있어 설치 수가 고른 수가 아닌 앱
rd = lambda p: [json.loads(x) for x in open(p, encoding='utf-8')] if os.path.exists(p) else []


def main(a):
    ns = {}; src = open(a.feats, encoding='utf-8').read(); exec(src[src.index('def feats'):src.index('def film')], ns); feats = ns['feats']
    T = []; cut = collections.Counter(); krz = {q['id'] for q in rd(a.ytold) if str(q.get('zone')).startswith('kr')}
    old = [t for t in rd(a.old) if t['axis'] == '인기']; krp = {t['pair'] for t in old if t['team'] == 'yt' and t['id'].split(':', 1)[1] in krz}
    for t in old:
        if t['pair'] in krp: cut['옛 한국 유튜브(새것과 겹침)'] += 1; continue
        if t['team'] == 'mv':
            if not t['kr']: cut['한국에서 상영한 외국 영화'] += 1; continue
            t['dom'] = '한국 영화 포스터'; w = ('한국', None)
        else: w = OLD[t['dom']]
        T.append(t | {'where': w[0], 'same': w[1], 'new': False})
    F = {(x[0], x[1]): x[2:] for x in rd(a.face)}
    for d, nm in NEW.items():
        V = {}; M = {}; P = collections.defaultdict(list)
        for D, n in ((V, '값'), (M, '더값')):
            for v in rd(f'{a.new}/{d}/{n}.jsonl'):
                if 'error' not in v: D.setdefault(v['id'], v)
        for q in rd(f'{a.new}/{d}/목록.jsonl'): P[q['pair']].append(q)
        for k, L in P.items():
            if len(L) != 2 or not all(q['id'] in V and q['id'] in M for q in L): cut[d + ' 못 잼'] += 1; continue
            if d == '앱' and any(str(q['maker']).startswith(PRELOAD) for q in L): cut['처음부터 깔린 앱'] += 1; continue
            mk = [q['maker'] for q in L if q['side'] == '인기'][0]; g = nm or L[0]['group']; m = '유튜브' if d == '유튜브' else None
            if d == '앱': m = '게임' if L[0]['genre'] in GAME else '앱'; g = f'한국 {m}(구글 플레이)'
            for q in L: T.append({'id': d + ':' + q['id'], 'axis': '인기', 'dom': g, 'team': d, 'kr': True, 'y': int(q['side'] == '인기'), 'pair': d + ':' + k, 'cl': str(mk), 'name': q['name'], 'file': f"{a.new}/{d}/{q['files'][0]}", 'v': feats(V[q['id']], M[q['id']], F.get((d, q['id'])), q), 'where': '한국', 'same': m, 'new': True})
    kr = collections.defaultdict(set)  # 두 짝이 되는 영화만 남긴다: 한국 영화끼리 짝지어진 것
    for t in T: kr[t['pair']].add(t['y'])
    out = [t for t in T if len(kr[t['pair']]) == 2]; cut['짝이 깨진 줄'] = len(T) - len(out)
    open(a.out, 'w', encoding='utf-8').writelines(json.dumps(t, ensure_ascii=False) + '\n' for t in out)
    print(dict(cut)); print(collections.Counter((t['where'], t['same'], t['dom']) for t in out if t['y']))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in 'old ytold new face feats out'.split(): p.add_argument('--' + k, required=True)
    main(p.parse_args())
