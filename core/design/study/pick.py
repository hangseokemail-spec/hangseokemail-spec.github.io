#!/usr/bin/env python3
"""디자인 뱅크에서 실물을 꺼낸다. 여기에는 우리가 그린 견본이 없다(12/24 석스님 "가상으로 그린 것들은 지워").
  python3 pick.py --work                    일과 화면 이름, 실물 수
  python3 pick.py --work 금융/종목          그 화면의 실물과 본 기록
  python3 pick.py --find 토스               이름, 만든 곳, 본 것에서 찾기
실물 그림은 남의 작품이라 비공개 자리에 있다: 프로젝트 파일 design-study/실물/<팀>/ 또는 seoks-ledger의 design-refs 갈래 real/<팀>/"""
import argparse, json, os, re
H = os.path.dirname(os.path.abspath(__file__))
PICS = '/mnt/project-files/design-study/실물/'


def load(name):
    p = os.path.join(H, name)
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else []


def show(real, seen, n):
    print(f'■ 실물 {len(real)}개' + ('' if real else ' (아직 없음. 지어내서 채우지 말고 비워 둔다)'))
    for r in real[:n]:
        print(f"- {r['name']} ({r.get('maker', '')}, {r.get('date', '')}) | 선택: {r['chosen']}\n  원본 {r['url']}")
        for i in range(1, r.get('n', 0) + 1):
            f = f"{r['team']}/{r['id']}-{i}.jpg"
            print(f"  그림 {PICS + f if os.path.exists(PICS + f) else 'design-refs:real/' + f}")
        for t in r.get('learn', []):
            print(f'  배운 점: {t}')
    if seen:
        print(f'\n■ 실제 작품을 보고 적은 글 {len(seen)}개 (그림은 없음. 주소를 열어 직접 본다)')
        for c in seen[:n]:
            print(f"- {c.get('site', '')} | {c['url']}\n  {c['saw'][:220]}")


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
    real, seen, W = load('real.jsonl'), load('본것/카드.jsonl'), json.load(open(os.path.join(H, 'works.json'), encoding='utf-8'))
    if a.find:
        hit = lambda r: a.find.lower() in json.dumps(r, ensure_ascii=False).lower()
        return show([r for r in real if hit(r)], [c for c in seen if hit(c)], a.n)
    if a.work:
        w, _, s = a.work.replace(' ', '').partition('/')
        got = [(x, y) for x in W for y in W[x] if w in x.replace(' ', '') and s in y.replace(' ', '')]
        for x, y in got[:3 if s else 99]:
            k = f'{x}/{y}'
            print(f'\n== {k}')
            show([r for r in real if k in r['work']], [c for c in seen if k in c.get('work', [])], a.n if s else 2)
        if got:
            return tells(*got[0])
        print(f'"{a.work}"은 없음. 이 가운데 고를 것')
    for x in W:
        print(f'{x}: ' + ', '.join(f"{y} {sum(f'{x}/{y}' in r['work'] for r in real)}개" for y in W[x]))


if __name__ == '__main__':
    main()
