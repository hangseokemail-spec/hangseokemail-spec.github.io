#!/usr/bin/env python3
"""뱅크의 배운 점(parts)을 생각 스무 가지로 묶고, 한 작품의 설명에 함께 나오는 짝을 센다. 뽑힌 것에만 있는 글이라 뽑힘을 가르는 근거로는 쓰지 않는다.
  python3 배운점.py 실물폴더 --out 배운점.json"""
import argparse, collections, glob, json, re
import numpy as np

W = {
 '바탕색 하나를 넓게': r'한 색(으로|이|을) (넓|화면|덮|깔|채)|바탕(을|이|은)?[^.|]{0,12}(하나로|한 색)|색 하나로|거의 [^.|]{0,8}(하나|한 색)|단색|한 가지 색',
 '진한 색은 조금만': r'선명한 색[^|]{0,14}뿐|진한 색[^|]{0,12}(뿐|만|아껴|조금)|튀는 색|강조색|에만 (써|쓰|두|칠|있)|하나뿐인 색|좁은 색|작은 (빨강|노랑|주황|파랑|분홍)',
 '맞서는 색 둘': r'맞은편|마주 보는|보색|맞서는|반대( |되는 )?색|부딪',
 '비슷한 색끼리': r'같은 계열|비슷한 (색|밝기)|한 계열|이웃한 색',
 '밝고 어두움으로 가름': r'밝기 차|어두운[^.|]{0,20}밝은|밝은[^.|]{0,20}어두운|명암|역광|빛이|빛을|그림자',
 '둘레를 비움': r'비워|비운|여백|빈 (곳|자리|바탕|벽|하늘|칸)|비어|빈자리',
 '볼 것이 하나': r'눈이 [^|]{0,14}(먼저|갈 곳|바로)|한 곳|하나만|하나뿐|하나를 크게|주인공|곧바로|저절로',
 '크기 차이를 크게': r'크기 (차|대비|견줌)|크기가 달|아주 작은|작게[^|]{0,20}크게|크게[^|]{0,20}작게|몇 배|배쯤|거대',
 '글자가 그림 노릇': r'글자(가|를|로|의)?[^.|]{0,18}(그림|모양|도형|물건|배경)|획[^|]{0,20}(이어|그림|모양|닮)|글씨[^|]{0,14}그림',
 '큰 제목': r'큰 (제목|글자|글씨|숫자)|제목[^.|]{0,14}(크게|폭의|가득)|글자[^.|]{0,10}크게',
 '뜻을 물건 하나에': r'물건(으로|이|을|에)?[^.|]{0,14}(바꾸|바꿔|담|뜻|대신|말)|(한|하나의) (물건|몸|사물)|두 뜻|겹쳐 읽|처럼 보이게|로 바꿔',
 '틀은 같고 하나만 다름': r'되풀이|반복|같은 (틀|꼴|크기|자리)[^|]{0,24}|하나만 (다르|바꾸|달)|혼자|유독',
 '얼굴과 눈': r'얼굴|표정|눈썹|눈동자|눈(이|을|은) (크|감|뜨)|입꼬리|볼살|점 눈',
 '기울기와 움직임': r'비스듬|기울|대각|사선|달려|흐르|휘|물결|소용돌이',
 '가운데와 대칭': r'대칭|한가운데|정가운데|가운데에 (두|놓|세|하나)|좌우',
 '줄 맞춤과 격자': r'격자|줄을 맞|줄 맞|왼쪽 (줄|선|끝)[^|]{0,10}맞|정렬|칸을|같은 간격',
 '겹쳐서 깊이': r'겹쳐|겹침|겹치|앞뒤|멀고 가까|깊이|원근',
 '창과 액자': r'액자|창문|창틀|틀이 되|문틀|테두리|틀 안',
 '손맛과 결': r'붓|손글씨|손으로|종이 결|질감|결이|연필|판화|거친|낡은|천의',
 '둥근 꼴': r'둥글|둥근|동그라|원형|부드러운 곡선|곡선',
}


def main(a):
    J = []
    for f in sorted(glob.glob(a.src + '/*/목록.jsonl')):
        t = f.split('/')[-2]
        for q in map(json.loads, open(f, encoding='utf-8')):
            s = ' || '.join(f"{p['what']} | {p.get('value')} | {p.get('read')}" for p in q.get('parts', []))
            s = re.sub(r'가장 선명한 색인[^|]*눈이[^|]*', '', s)  # 한 팀이 똑같이 되풀이해 적은 문장은 뺀다
            if s: J.append((t, q.get('country') == 'KR', q['id'], q['name'], [int(bool(re.search(v, s))) for v in W.values()]))
    n = list(W); T = np.array([j[0] for j in J]); M = np.array([j[4] for j in J]); O = {'작품': len(J), '몫': {}, '짝': []}
    for i, k in enumerate(n): O['몫'][k] = [int(M[:, i].sum()), round(float(M[:, i].mean()), 3), round(float(M[[j[1] for j in J], i].mean()), 3)]
    for i in range(len(n)):
        for j in range(i + 1, len(n)):  # 팀마다 따로 세어 합친 승산비(Mantel–Haenszel). 팀마다 글 버릇이 달라서
            A = B = 0; up = tot = 0; E = V = O1 = 0
            for t in np.unique(T):
                m = M[T == t]; x = m[:, i]; y = m[:, j]; a1, b, c, d = ((x & y).sum(), (x & (1 - y)).sum(), ((1 - x) & y).sum(), ((1 - x) & (1 - y)).sum()); N = len(m); A += a1 * d / N; B += b * c / N
                E += (a1 + b) * (a1 + c) / N; O1 += a1; V += (a1 + b) * (a1 + c) * (c + d) * (b + d) / N / N / (N - 1)
                if (a1 + b) * (a1 + c) > 0 and a1 + b < N and a1 + c < N: tot += 1; up += a1 * d > b * c
            O['짝'].append([n[i], n[j], int(O1), round(float(A / max(B, .01)), 2), round(float((O1 - E) / V ** .5), 2), f'{up}/{tot}'])
    O['짝'].sort(key=lambda w: -w[4]); json.dump(O, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for w in O['몫'].items(): print(*w)
    for w in O['짝'][:22] + O['짝'][-8:]: print(*w)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('src'); p.add_argument('--out', required=True); main(p.parse_args())
