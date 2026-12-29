#!/usr/bin/env python3
"""석스님 12/29 13:17 말씀 열넷을 원고(front.json)에서 거른다. 막음이 하나라도 있으면 1로 끝난다.
    python3 말씀검사.py <front.json> | python3 말씀검사.py selftest
기계가 거르는 것은 칸과 낱말뿐이다. 문장이 바로 읽히는지, 그래프가 한 문장으로 무엇을 말하는지는 끝에 뽑아 준 줄을 사람이 읽고 정한다."""
import json, re, sys
LIM = dict(title=34, so=80)
MADE = re.compile(r'읽는 ?데 (약 )?\d+분|글쓴 AI|다듬은 AI|AI들이 (보낸|쓴)|AI \d+곳이|(오퍼스|아스트라|네온|피클|그록봇|뮤즈)(가|이) (씀|쓴|골)')
KR = re.compile(r'금융위|금감원|국내|코스피|코스닥|한국')
def L(v): return v if isinstance(v, list) else []
def fits(o, p, d, k, n):
    v = str(d.get(k) or '').strip()
    if not 1 <= len(v) <= n: o.append(f'{p}.{k} {len(v)}자(1~{n}자)')
def firms(o, p, us, lo, hi):
    if not lo <= len(L(us)) <= hi: o.append(f'{p}.us 미국 기업 {len(L(us))}곳({lo}~{hi}곳)')
    for i, f in enumerate(L(us)):
        fits(o, f'{p}.us[{i}]', f, 'name', 12); fits(o, f'{p}.us[{i}]', f, 'why', 45)
        if not re.fullmatch(r'[A-Z.]{1,6}', str(f.get('t') or '')): o.append(f'{p}.us[{i}] 미국 종목 기호 없음: {f.get("name")}')
        if f.get('way') not in ('유리', '불리', '엇갈림'): o.append(f'{p}.us[{i}].way는 유리, 불리, 엇갈림')
def check(f):
    o, see, r, H = [], [], f.get('editorial') or {}, L(f.get('hot'))
    if f.get('kind') != 'study':
        for k, n in LIM.items(): fits(o, 'editorial', r, k, n)
        if not 2 <= len(L(r.get('why'))) <= 3: o.append('editorial.why 까닭 둘이나 셋')
        for i, w in enumerate(L(r.get('why'))):
            for k, n in dict(show=13, label=24, h=20, p=70).items(): fits(o, f'editorial.why[{i}]', w, k, n)
        firms(o, 'editorial', r.get('us'), 2, 4)
        if not 1 <= len(L(r.get('wrong'))) <= 2 or any(len(t) > 50 for t in L(r.get('wrong'))): o.append('editorial.wrong 한두 문장, 50자까지')
        if not 1 <= len(L(r.get('next'))) <= 3 or any(not re.fullmatch(r'20\d\d\.\d\d\.\d\d', str(n.get('at'))) or len(str(n.get('t') or '')) > 26 for n in L(r.get('next'))): o.append('editorial.next 날짜 2027.01.10 꼴로 하나에서 셋, 설명 26자까지')
        for i, h in enumerate(H):
            p = f'{i + 1}위'
            firms(o, p, h.get('us'), 1, 3)
            if not re.match(r'20\d\d\.\d\d\.\d\d', str(h.get('when') or '')): o.append(f'{p}.when 언제 소식인지(2026.12.28 꼴)')
            if not h.get('reporter') or not h.get('beat'): o.append(f'{p} 기자 이름(reporter)이나 맡은 분야(beat) 없음')
            if not h.get('fig') and not 2 <= len(L(h.get('keys'))) <= 4: o.append(f'{p} 그림이 없으면 날짜와 숫자(keys) 둘에서 넷')
            if KR.search(h.get('title', '') + h.get('what', '')): see.append(f'{p} 한국 이야기로 읽힘. 미국 주식과 무슨 상관인지 첫 문단에 있나: {h.get("title")}')
            see.append(f'{p} 제목: {h.get("title")} / 그래서: {h.get("why")}')
            if h.get('fig'): see.append(f'{p} 그림: {h["fig"].get("title")} / 칸 이름: {", ".join(str(x.get("label")) for x in L(h["fig"].get("rows")))}')
    for m in {m.group(0) for m in MADE.finditer(json.dumps({k: v for k, v in f.items()}, ensure_ascii=False))}: o.append(f'만든 쪽 이야기: {m}')
    return o, see
if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        u = [dict(name='가', t='LNG', way='유리', why='까닭')]
        g = dict(editorial=dict(title='결론', so='뜻', why=[dict(show='1', label='가', h='나', p='다')] * 2, us=u * 2, wrong=['신호'], next=[dict(at='2027.01.10', t='발표')]),
                 hot=[dict(title='제목', why='왜', us=u, when='2026.12.28 발표', reporter='앤트로픽 석스', beat='에너지', keys=[1, 2])])
        assert check(g)[0] == [], check(g)[0]
        for k, v in dict(us=[], when='어제', reporter='', keys=[]).items(): assert check(dict(g, hot=[dict(g['hot'][0], **{k: v})]))[0], k
        assert any('만든' in x for x in check(dict(g, hot=[dict(g['hot'][0], text=['모두 읽는 데 약 12분'])]))[0]); print('시험 통과'); sys.exit(0)
    d = json.load(open(sys.argv[1], encoding='utf-8')); o, see = check(d.get('front', d))
    print('\n'.join('막음 ' + x for x in o) or '막음 없음'); print('\n'.join('읽고 정할 것 ' + x for x in see)); sys.exit(1 if o else 0)
