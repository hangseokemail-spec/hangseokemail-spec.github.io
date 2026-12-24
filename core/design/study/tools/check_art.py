#!/usr/bin/env python3
"""새 갈래(README 3-5절) 카드를 올리기 전에 거른다.
  check_art.py n        N팀(사진) 카드만
  check_art.py          art가 든 카드 모두
문제가 있으면 카드마다 한 줄씩 적고 1로 끝난다."""
import glob, json, os, re, sys

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALUES = {
    '캐릭터': '머리몸비율 실루엣 눈의자리 색 표정', '사진': '구도 빛 색 초점 자르기 글자둘곳', '일러스트': '선 면 색 질감 빈자리',
    '글자': '글꼴 크기비 줄높이 자간 문단모양 짝', '움직임': '시간ms 곡선 거리 순서 멈춤', '영상': '화면비 구도 카메라 컷길이 색 소리',
    '정보그림': '표현하는값 자 표시 색 이름표자리', '아름다움': '구도 비율 색짝 누가 얼마나',
    '공간': '비율 빛 동선 겹침 재료 여백',
    '물건': '모양 비율 재질 이음새 빛 색',
    '한국미': '구조 비율 색짝 반복 빈자리 옮겨쓰기',
    '자연': '구조 비율 색짝 반복 빈자리 옮겨쓰기 색의정체 근거',
    '세계무늬': '구조 비율 색짝 반복 빈자리 옮겨쓰기',
    '만화': '칸 시선 박자 글자 색 옮겨쓰기',
    '인기': '구도 글자 색 초점 견준수 배수',
    '잡지': '판형 단 크기비 글꼴 사진자리 색 빈자리',
    # 12/24 디자인 뱅크 채우기(teams/채우기.md)에서 더한 갈래
    '발표': '판형 짜임 크기비 글꼴 색 낱말수 앞뒤장', '앱화면': '첫눈 짜임 크기비 글꼴 색 누름수',
    '게임화면': '첫눈 짜임 색 글자 누를곳 층', '색': '색값 넓이비 맡은뜻 환경 맥락',
    '티': '티 바꾸기 센수 판정 둬도되는때'}
LETTER = {}  # 팀 글자 → 그 팀이 쓰는 갈래(W만 셋)
for k, v in zip('mnopqrstuvwwwxyz', VALUES):
    LETTER.setdefault(k, []).append(v)
for k, v in (('z', '발표'), ('y', '앱화면'), ('o', '게임화면'), ('t', '색'), ('v', '앱화면'), ('r', '발표'), ('n', '발표'), ('x', '게임화면')):
    LETTER[k].append(v)
LETTER['ai'] = ['티']  # AI스러운 것과 바꾼 것을 나란히 놓은 카드(ai-tells/넓히기.md)
WORKS = {f'{w}/{s}' for w, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'works.json'), encoding='utf-8')).items() for s in v}
LIKED = ('아름다움', '인기')  # 사람들이 좋아한다는 근거가 꼭 있어야 하는 갈래
SIT = set('glance decide explore read report teach persuade stage play'.split())
CON = set('one compare trend rank part process relation place range list text image'.split())
NEED = 'id name date made site url saw why use avoid seen field first again sit con values measured by'.split()


def check(d):
    k = os.path.basename(d)
    try:
        c = json.load(open(os.path.join(d, 'card.json'), encoding='utf-8'))
    except (OSError, ValueError) as e:
        return [f'카드를 못 읽음: {e}']
    art, bad = c.get('art'), []
    if art not in VALUES:
        return [f'art는 {", ".join(VALUES)} 가운데 하나']
    bad += [f'빈칸: {x}' for x in NEED if x not in c]
    if c.get('id') != k:
        bad.append('id가 폴더 이름과 다름')
    if art not in LETTER.get(k.split('-')[0], []):
        bad.append('id 앞 글자와 art가 다름(ZONES.md)')
    bad += [f'works.json에 없는 일: {x}' for x in c.get('work') or [] if x not in WORKS]
    if c.get('field') not in ('app', 'ppt', 'game', 'mag', 'all'):
        bad.append('field는 app, ppt, game, mag, all')
    bad += [f'sit에 없는 말: {x}' for x in c.get('sit') or [] if x not in SIT]
    bad += [f'con에 없는 말: {x}' for x in c.get('con') or [] if x not in CON]
    have = {x.replace(' ', '') for x in (c.get('values') or {})}
    bad += [f'values에 없음: {x}' for x in VALUES[art].split() if x not in have]
    if not isinstance(c.get('made'), dict) or not {'at', 'how'} <= set(c['made']):
        bad.append('made는 {"at","how"}')
    if art in LIKED and not c.get('liked'):
        bad.append('liked(근거)가 없음')
    if c.get('liked') and [x for x in ('how', 'url', 'says') if not c['liked'].get(x)]:
        bad.append('liked에 how, url, says가 있어야 함')
    files = [f for f in glob.glob(os.path.join(d, '**'), recursive=True) if os.path.isfile(f)]
    if not any(re.search(r'demo[^/]*\.(html|jpg|png|pptx)$', f) for f in files):
        bad.append('우리가 만든 실물(demo)이 없음')
    if sum(map(os.path.getsize, files)) > 2e6:
        bad.append('폴더가 2MB를 넘음')
    for f in files:
        if f.endswith('.html') and re.search(r'(src|href)=["\']https?://|url\(["\']?https?://|@import', open(f, encoding='utf-8').read()):
            bad.append(f'{os.path.basename(f)}: 바깥 파일을 부름')
    return bad


def main(letter):
    dirs, n, bad = sorted(glob.glob(os.path.join(H, 'elements', '*'))), 0, 0
    for d in dirs:
        p = os.path.join(d, 'card.json')
        if letter and not os.path.basename(d).startswith(letter + '-'):
            continue
        if not letter and not (os.path.exists(p) and '"art"' in open(p, encoding='utf-8').read()):
            continue
        n += 1
        got = check(d)
        bad += bool(got)
        if got:
            print(os.path.basename(d) + ': ' + '; '.join(got))
    print(f'카드 {n}장, 문제 {bad}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1].lower() if len(sys.argv) > 1 else ''))
