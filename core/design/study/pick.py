#!/usr/bin/env python3
"""디자인 뱅크에서 실물을 꺼낸다. 여기에는 우리가 그린 견본이 없다(12/24 석스님 "가상으로 그린 것들은 지워").
  python3 pick.py --work                    일과 화면 이름, 실물 수
  python3 pick.py --work 금융/종목          그 화면의 실물과 잰 값
  python3 pick.py --find 토스               이름, 만든 곳에서 찾기
실물 그림은 남의 작품이라 비공개 자리에 있다: 프로젝트 파일 design-study/실물/<팀>/"""
import argparse, json, os, re
H = os.path.dirname(os.path.abspath(__file__))
PICS = '/mnt/project-files/design-study/실물/'


def load(name):
    p = os.path.join(H, name)
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else []


KR = lambda r: r.get('country') in ('KR', '한국')


def show(real, n):
    real = sorted(real, key=lambda r: str(r.get('date') or '')[:4], reverse=True)   # 최근 것일수록 먼저(12/23 석스님)
    real = sorted(real, key=lambda r: not KR(r))   # 보는 사람이 한국 아이들이라 한국 것부터(12/24 19:20 석스님)
    print(f'■ 실물 {len(real)}개(한국 {sum(map(KR, real))}개를 먼저)' + ('' if real else ' (아직 없음. 지어내서 채우지 말고 비워 둔다)'))
    for r in real[:n]:
        print(f"- {'[한국] ' * KR(r)}{r['name']} ({r.get('maker', '')}, {r.get('date', '')}) | 선택: {r['chosen']}\n  원본 {r['url']}")
        for i in range(1, r.get('n', 0) + 1):
            f = f"{r['team']}/{r['id']}-{i}.jpg"
            print(f"  그림 {PICS + f}")
        print(f"  빼어난 점: {r['why']}")
        for t in r['parts']:
            print(f"  {t['what']}: {t['value']} / 해석: {t['read']}")
        if r.get('make'):
            print(f"  옮겨 쓰는 법: {r['make']}")


def tells(work, screen):
    d = '캐릭터' if '캐릭터' in screen else {'발표 PPT': '.', '수업과 과학': '수업', '어린이 게임': '게임'}.get(work, '앱')
    p = os.path.join(H, 'ai-tells', d, 'tells.json')
    if work in ('글과 문서', '신문과 잡지'):
        rows = [t for t in json.load(open(os.path.join(H, 'ai-tells/sns/자료.json'), encoding='utf-8'))['특징'] if t['갈래'] in ('글', '사진')]
    else:
        rows = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []
    names = [t['이름'] for t in rows if isinstance(t, dict) and (t.get('판정') in ('빼기', '줄이기') or t.get('이름표') == '클로드 티')]
    if names:
        print('\n■ AI가 만든 것에 잦았던 것(실제로 센 결과, ai-tells/): ' + ', '.join(names))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--work', nargs='?', const='')
    a.add_argument('--find')
    a.add_argument('--n', type=int, default=12)
    a = a.parse_args()
    real, W = load('real.jsonl'), json.load(open(os.path.join(H, 'works.json'), encoding='utf-8'))
    if a.find:
        hit = lambda r: a.find.lower() in json.dumps(r, ensure_ascii=False).lower()
        return show([r for r in real if hit(r)], a.n)
    if a.work:
        w, _, s = a.work.replace(' ', '').partition('/')
        got = [(x, y) for x in W for y in W[x] if w in x.replace(' ', '') and s in y.replace(' ', '')]
        for x, y in got[:3 if s else 99]:
            k = f'{x}/{y}'
            print(f'\n== {k}')
            show([r for r in real if k in r['work']], a.n if s else 2)
        if got:
            return tells(*got[0])
        print(f'"{a.work}"은 없음. 이 가운데 고를 것')
    for x in W:
        print(f'{x}: ' + ', '.join(f"{y} {sum(f'{x}/{y}' in r['work'] for r in real)}개" for y in W[x]))


if __name__ == '__main__':
    main()
