#!/usr/bin/env python3
"""내보내기 전 마지막 검사: 석스님이 한 번 짚으신 것이 두 번 나오지 않게(12/31 17:02).
  python3 core/daily/final.py <판.json | 글.md | 글.txt> ...   막음이 있으면 끝 코드 1
목록의 원본은 프로젝트 파일 지적.md이고 번호가 같다. 여기에는 코드로 잡을 수 있는 것만 있다. 0이 나와도 나머지는 글을 쓰지 않은 AI가 목록과 견준다.
서버 작업 daily-put도 판을 놓기 전에 이 검사를 돌린다."""
import datetime as dt
import importlib.util
import json
import os
import re
import sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = importlib.util.spec_from_file_location('check', os.path.join(HUB, 'core/skills/seoks-writing/check.py'))
check = importlib.util.module_from_spec(S)
S.loader.exec_module(check)
S = importlib.util.spec_from_file_location('day', os.path.join(HUB, 'core/daily/day.py'))
day = importlib.util.module_from_spec(S)
S.loader.exec_module(day)
# (번호, 막음인가, 찾는 말, 이렇게 고친다)
RULES = [
    (14, 1, r'[가-힣]니다(?=[.?!]|$)(?<!아니다)|[가-힣](?:까요|세요|[어아여해]요|네요|지요|죠)(?=[.?!]|$)', '"~다"로 맺는다'),
    (16, 1, r'읽는 데 [^.\n]{0,8}(?:분|시간)|\d+분이면 읽', '읽는 시간을 쓰지 않는다'),
    (17, 1, r'오퍼스|아스트라(?!제네카)|네온(?![가-힣]{0,2} ?(?:가스|사인))|(?:클로드|제미나이|GPT|챗GPT)(?:가|이) (?:쓴|쓰고|썼|찾|고른|골랐|셌|세어)|앤트로픽 석스|프롬프트를 (?:넣|돌)', 'AI를 글쓴이로 쓰거나 만든 과정을 쓰지 않는다'),
    (18, 1, r'책임은 [가-힣 ]{0,14}(?:본인|투자자|독자|자신)|투자 ?권유|참고용|저마다의 사정|각자의 (?:사정|판단)|투자 판단은', '책임과 권유 문구를 뺀다'),
    (18, 1, r'(?:글쓴이|필자|저|나|우리)(?:가|는|도) [^.\n]{0,20}(?:종목|주식|회사)[^.\n]{0,12}(?:가지고|갖고|보유하고) 있|보유하고 있을 수 있', '종목을 가지고 있을 수 있다는 줄을 뺀다'),
    (13, 1, r'[가-힣]+[은는] (?:둘|셋|넷|다섯)이다', '몇 가지라고 세지 말고 바로 말한다'),
    (11, 1, r'(?:는|다는) 답이 (?:뛰|올랐|늘|줄|내)', '누가 무엇에 어떻게 답했는지 푼다'),
    (10, 1, r'머리기사는|이익을 바꿀 소식', '누가 무엇을 했는지로'),
    (2, 1, r'지켜봐야 (?:한다|할)|두고 볼 일이다|관심이 (?:쏠린다|모인다)', '볼 숫자와 날짜를 적는다'),
    (5, 1, r'얼마 전|며칠 전|최근 (?:조사|발표|보고서|설문)(?![^.\n]{0,20}\d)', '날짜를 적는다'),
    (5, 0, r'(?<![가-힣])(?:최근|요즘)(?![^.\n]{0,24}\d)', '언제인지 적을 수 있으면 적는다'),
    # 1/1 09:04 석스님이 창간호를 읽고 주신 것
    (24, 1, r'(?:지금|아직|새로|따라|서둘러)[^.\n]{0,24}(?:사지 않는다|산다|판다|미룬다|기다린다|줄인다|피한다)(?=[.\n]|\*\*|$)|까지 [^.\n]{0,8}(?:미룬다|기다린다)(?=[.\n]|\*\*|$)', '"~하는 것이 좋다고 생각한다", "~을 고려하고자 한다"처럼. 무엇을 미루는지도 적는다'),
    (24, 0, r'(?:사지 않는다|미룬다|기다린다|피한다|반드시 (?:오른|내린|온)다|오를 것이다|내릴 것이다)(?=[.\n]|\*\*|$)', '우리 의견이면 "~라고 생각한다"로'),
    (25, 1, r'(?:라고|다고|자고) (?:썼다|쓴다|적었다|적는다)(?=[.,\n]|$)', '말했다, 주장했다, 언급했다, 밝혔다'),
    (26, 1, r'(?:판단|의견|생각|말|주장)(?:을|를|은|는)? ?[^.\n]{0,6}거(?:둔다|뒀다|두었다)|새 고리|솜씨가', '늘 쓰는 말로. 주어와 서술어만 읽어도 뜻이 통하게'),
    (29, 1, r'투기 등급 ?(?:바로 위|직전|한 칸 위)(?![^.\n]{0,24}BB)', '등급(BBB- 등)과 매긴 날, 매긴 곳을 적는다'),
    (52, 1, r'(?:확인하지|확인할 수|찾지|찾을 수) (?:못했다|없었다)|(?:자료|보도|발표)에는? 없었다', '못 찾았다는 말을 쓰지 않는다. 받쳐지는 사실로 바꾸거나 그 문장을 뺀다'),
    # 1/2 09:12 "가운데값이 뭐야? 무슨 의미인지 모르겠음", 09:13 "주어가 애매함"
    (53, 1, r'(?:가운데|중간|중앙|중위)[ -]?(?:값|수치)|중위수|한가운데(?:로|는|값)|표준편차|사분위', '"스물네 번 가운데 열두 번은 15%포인트 넘게 뒤졌다"처럼 몇 번 가운데 몇 번인지로 푼다'),
    (54, 0, r'(?:^|[.\]*"] ?)(?:이 |그 )?회사(?:는|가) |(?<![가-힣])이 회사(?:는|가|의) ', '회사가 둘 이상 나오는 문단이면 회사 이름을 주어로 쓴다'),
    (0, 1, r'daily/inbox|평단가|(?<![가-힣])[내제] (?:계좌|평단|보유)', '누구나 읽는 판이다. 보유 이야기와 파일 자리를 뺀다'),
]


def look(t):
    out = [(n, b, t[max(0, m.start() - 20):m.end() + 16].replace('\n', ' '), how) for n, b, rx, how in RULES for m in re.finditer(rx, t, re.M)]
    return out + [(10, lv == '막음', hit, how) for lv, name, hit, how in check.scan(t) if lv == '막음' or name in ('토막글', '번역투')]


def edition(d):
    """판의 짜임에서 보이는 것"""
    out, L = [], d.get('articles') or []
    week = day.fill(dt.date.fromisoformat(d['date']))   # 1/2 06:46 석스님: 미국 장이 쉰 다음 날은 Seoks Weekly, 다른 탭 없이 두세 편
    flag = d.get('week', 0)   # 빈 객체나 true를 파이썬과 화면이 다르게 읽는다. 0이나 1만 받는다
    if type(flag) is not int or flag != int(week):
        out.append((30, 1, f"{d['date']}은 {'Seoks Weekly' if week else 'Seoks Daily'}인 날", 'week 표시를 day.py에 맞춘다(python3 core/daily/day.py <날짜> --fix <판.json>)'))
    if week and any(k in d for k in ('ind', 'flow', 'res')):   # 빈 칸도 화면은 탭으로 연다
        out.append((30, 1, 'Seoks Weekly에 다른 탭이 남음', '경제 지표, 유동성과 심리, 리서치를 뺀다'))
    if week and not 2 <= len(L) <= 3:
        out.append((30, 1, f'핵심 글 {len(L)}편', '두세 편만 낸다'))
    if not week and len(L) != 3:
        out.append((30, 1, f'심층 기사 {len(L)}편', '세 편만 낸다'))
    if not week and not 1 <= len(d.get('res') or []) <= 2:
        out.append((38, 1, f"리서치 분석 {len(d.get('res') or [])}편", '한 편, 많아야 두 편'))
    if d.get('sample') or '견본' in json.dumps(d, ensure_ascii=False):
        out.append((0, 1, '견본 표시가 남음', '실제 글로 바꾼다'))
    for a in L:
        end = ' '.join(a['body'][-1]['p'])
        if not re.search(r'사지|사는|사기|산다|팔|미룬|미루|줄이|피한|피하|매수|매도', end):
            out.append((2, 1, f"「{a['h']}」의 마지막 대목", '무엇을 사고 미룰지로 맺는다'))
    for a in L + (d.get('res') or []):
        P = [p for s in a['body'] for p in s['p']]
        h, no = f"「{a['h']}」", {int(x) for p in P for x in re.findall(r'\[(\d+)\]', p)}
        if not no or max(no) > len(a.get('src') or []):
            out.append((31, 1, h, '숫자 옆에 원문 번호 [3]을 달고, 번호는 src 안에 있어야 한다'))
        if [s for s in a['body'] if not 2 <= len(s.get('s') or '') <= 9]:
            out.append((33, 1, h, '대목마다 왼쪽 차례에 쓸 아홉 자 안의 이름 s를 단다'))
        if not (a.get('fig') or {}).get('pts'):
            out.append((33, 1, h, '왼쪽 색 판 아래에 놓을 핵심 그래프 fig가 없다'))
        if sum('**' in p for p in P) < len(a['body']) - 1:
            out.append((32, 1, h, '대목마다 핵심 문장 하나를 **굵게** 표시한다'))
        if [p for p in P if p.count('**') > 2 or p.count('**') % 2]:
            out.append((32, 1, h, '강조는 문단에 한 문장만'))
        if not 60 <= len(a.get('ans') or '') <= 115:
            out.append((33, 1, h, f"답 {len(a.get('ans') or '')}자. 세 줄이 되게 90자 안팎으로"))
        if not a.get('next'):
            out.append((2, 1, f"「{a['h']}」", '다음에 볼 날이 없다'))
        if not a.get('con'):
            out.append((2, 1, f"「{a['h']}」", '가장 센 반대 근거가 없다'))
        if not all(s.get('u') for s in a.get('src') or [{}]):
            out.append((5, 1, f"「{a['h']}」", '근거 주소가 없다'))
    return out


def run(p):
    out = []
    if p.endswith('.json'):
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        if 'articles' in d:
            out = edition(d)
            if '니다' in re.sub('아니다', '', ' '.join(check.texts(d.get('flow') or {}))):
                out.append((14, 0, '유동성과 심리 글이 「니다」로 끝남', 'flow.py로 새로 뽑는다'))
            d = {k: v for k, v in d.items() if k != 'flow'}   # 유동성과 심리의 글은 코드가 만들고 제 시험이 따로 있다
        t = '\n'.join(check.texts(d))
    else:
        t = check.read(p)
    out += look(t)
    for n, b, hit, how in sorted(out, key=lambda x: (-x[1], x[0])):
        print(f"{'막음' if b else '봄'} · 지적 {n}번 · {hit} → {how}" if n else f'막음 · {hit} → {how}')
    k = sum(bool(x[1]) for x in out)
    print(f'{os.path.basename(p)}: 막음 {k}, 봄 {len(out) - k}')
    return k


def selftest():
    assert look('과거에는 어땠을까요?') and look('늘었어요.')
    for x in ('글쓴이가 이 글의 종목을 가지고 있을 수 있다.', '글쓴이가 이 종목을 가지고 있을 수 있습니다'):
        assert 18 in {r[0] for r in look(x) if r[1]}, x
    bad = {14: '올랐습니다.', 16: '읽는 데 5분', 17: '오퍼스가 씀', 18: '투자 책임은 투자자 본인에게 있다.', 13: '기한은 셋이다.', 11: '판매가가 오른다는 답이 뛰었다.', 2: '앞으로 지켜봐야 한다.', 5: '최근 조사에서 늘었다.'}
    for n, t in bad.items():
        assert n in {x[0] for x in look(t) if x[1]}, (n, t)
    new = {24: '오라클은 3월 실적까지 미룬다.', 25: '빌 애크먼이 대비해야 한다고 썼다.', 26: '소비주를 미루자는 판단은 거둔다.', 29: '투기 등급 바로 위까지 내려왔다.'}
    for n, t in new.items():
        assert n in {x[0] for x in look(t) if x[1]}, (n, t)
    assert not [x for x in look('지금은 새로 사지 않는 것이 좋다고 생각한다. 소프트뱅크가 칩을 산다. S&P는 7월 9일 투기 등급 바로 위인 BBB-로 낮췄다.') if x[1]]
    ok = '12월 23일 발표에서 소비는 1.4% 늘었다. 앤트로픽과 구글은 고객이 아니다. 최근 조사(12월 3일)에서는 줄었다. 아스트라제네카는 올랐다.'
    assert not [x for x in look(ok) if x[1]], look(ok)
    print('selftest 통과')


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        selftest()
    elif len(sys.argv) < 2:
        sys.exit(__doc__)
    else:
        sys.exit(int(any([run(p) for p in sys.argv[1:]])))
