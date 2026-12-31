#!/usr/bin/env python3
"""텔레그램으로 들어온 글을 자유 기자 둘에게 줄 목록과 본문으로 만든다(12/29 석스님 20:57 "자유 8명 중 2명은 텔레그램에서 넘어온 정보 중 골라서 쓰자", 20:58 "이 아이들이 자유롭게 소재를 찾고").

무엇이 좋은 소재인지는 정하지 않는다. 되풀이된 글과 광고, 내용이 없는 글만 뺀다. AI를 부르지 않는다.
    python3 core/brief/tools/tg4.py <news-data>/data/raw/<판>/telegram.json <낼 폴더>
        → 텔레그램-목록.txt (번호, 시각, 첫 줄)  기자가 먼저 훑는 것
          텔레그램-본문.txt (번호마다 전문)       기자가 번호로 골라 여는 것
          텔레그램-목록-서담.txt, 텔레그램-본문-서담.txt  서담의 일곱 방만. 텔레그램-목록-윤슬.txt, 텔레그램-본문-윤슬.txt  나머지 모두
          텔레그램.json     (번호 → 원문, 방, 시각, 주소)  고른 글을 모아 둘 때 keep4.py가 읽는다
    끝 상태 3 = 오늘 자료가 아니거나 비었음. 그러면 두 기자는 여느 자유 기자처럼 스스로 찾아 쓴다
받은 글은 남의 글이라 공개 저장소에 두지 않는다. 낼 폴더는 /mnt/project-files/brief/<판>/심사.
"""
import json
import os
import re
import sys

AD = re.compile(r'^\W{0,4}(?:광고|AD|협찬|제휴)\b|\((?:광고|협찬)\)|\[(?:광고|협찬)\]|리딩방|무료 ?체험 ?신청|선착순 ?입장')
BODY = 12000
# 서담의 방 일곱(12/29 22:08 석스님 "서담이가 소몽, 루팡, 로켓슬라, 이그전, 이형수, 이효석, 삼성 이영진 만을 전담마크하고.. 나머지를 윤슬이가 전담"). 새로 생긴 방은 저절로 윤슬에게 간다
# 소몽의 방은 '소수의견(26년 4분기)'처럼 분기마다, 로켓슬라는 달마다 새로 생겨 앞 낱말로만 찾는다
SEODAM = {'소몽': r'^소수의견', '루팡': r'^루팡', '로켓슬라': r'^로켓슬라', '이그전': r'^이그전', '이형수': r'이형수', '이효석': r'이효석', '삼성 이영진': r'삼성 ?이영진'}
OURS = re.compile(r'작전 중계|석스 ?(?:알림|비서)')   # 우리 AI들이 저희끼리 올리는 방


def key(t):
    return re.sub(r'https?://\S+|[\W_]+', '', t)[:140]


def first(t, n=70):
    s = [re.sub(r'\s+', ' ', x).strip(' *_#-▶■●✅') for x in t.split('\n')]
    s = ' / '.join(x for x in s if len(re.sub(r'\W', '', x)) > 3 and not x.startswith('http'))
    return s[:n]


def rows(d):
    seen, out = {}, []
    for c in d.get('chats') or []:
        if OURS.search(c['title']):
            continue
        for m in c.get('messages') or []:
            t = (m.get('text') or '').strip()
            more = '\n\n'.join([m.get('pdf_text') or ''] + [x.get('text') or '' for x in m.get('links') or [] if isinstance(x, dict)]).strip()
            if AD.search(t[:300]) or len(re.sub(r'https?://\S+|\W', '', t + more)) < 20:
                continue
            k = key(t) or key(more)
            if k in seen:
                r = seen[k]
                if who({'room': c['title'], 'also': []}) == '서담' and who({'room': r['room'], 'also': []}) != '서담':   # 서담의 방 것을 앞에 둔다
                    r['also'].append(r['room'])
                    r.update(room=c['title'], private=bool(c.get('private')), time=m.get('time'), link=m.get('link'))
                else:
                    r['also'].append(c['title'])
                continue
            seen[k] = r = {'room': c['title'], 'private': bool(c.get('private')), 'time': m.get('time'), 'link': m.get('link'), 'file': m.get('file'), 'text': t, 'more': more, 'also': []}
            out.append(r)
    for i, r in enumerate(out, 1):
        r['no'] = f'T{i:03d}'
    return out


def who(r):
    """서담의 방에 한 번이라도 올라온 글은 서담 몫. 같은 글이 두 기자에게 가지 않는다"""
    return '서담' if any(re.search(p, t) for p in SEODAM.values() for t in [r['room'], *r['also']]) else '윤슬'


def lists(rs):
    a, b, room = [], [], None
    for r in rs:
        if r['room'] != room:
            room = r['room']
            a.append(f"\n[{room}]" + (' 비공개 방' if r['private'] else ''))
        n = len(r['text']) + len(r['more'])
        a.append(f"{r['no']} {str(r['time'])[5:]} {first(r['text'] or r['more'])}" + (f' ({n:,}자)' if n > 200 else ''))
        b.append(f"=== {r['no']} [{r['room']}] {r['time']} {r['link'] or ''}\n{r['text']}" + (f"\n--- 붙은 파일이나 링크의 글 {r['file'] or ''}\n{r['more'][:BODY]}" if r['more'] else ''))
    return '\n'.join(a).strip() + '\n', '\n\n'.join(b) + '\n'


def selftest():
    m = lambda t, **k: dict(text=t, time='2026-12-29 01:00', link='u', **k)  # noqa: E731
    r = rows({'chats': [{'title': '가', 'messages': [m('엔비디아가 새 칩을 내놓았고 값은 3만 달러라고 밝혔다'), m('(광고) 지금 들어오면 무료로 알려 드립니다 어서 오세요'), m('ㅋㅋ')]},
                        {'title': '나', 'private': True, 'messages': [m('엔비디아가 새 칩을 내놓았고 값은 3만 달러라고 밝혔다'), m('', file='a.pdf', pdf_text='뉴코어 4분기 이익 전망을 회사가 올렸다. 주당 2.5달러다')]}]})
    assert [x['no'] for x in r] == ['T001', 'T002'] and r[0]['also'] == ['나'] and r[1]['private']
    z = rows({'chats': [{'title': '새 방', 'messages': [m('엔비디아가 새 칩을 내놓았고 값은 3만 달러라고 밝혔다'), m('뉴코어가 4분기 이익 전망을 주당 6.7달러로 올려 잡았다')]}, {'title': '소수의견(27년 1분기)', 'messages': [m('엔비디아가 새 칩을 내놓았고 값은 3만 달러라고 밝혔다')]}, {'title': '[삼성 이영진] 글로벌 AI/SW', 'messages': [m('마이크로소프트가 데이터센터 임차 계약을 새로 맺었다고 밝혔다')]}]})
    assert [who(x) for x in z] == ['서담', '윤슬', '서담'], z
    a, b = lists(r)
    assert '비공개 방' in a and '=== T002' in b and '2.5달러' in b
    print('tg4 시험 통과')
    return 0


def main():
    c = sys.argv[1:]
    if c == ['selftest']:
        return selftest()
    if len(c) != 2:
        print(__doc__)
        return 2
    want = os.path.basename(os.path.dirname(os.path.abspath(c[0])))
    d = json.load(open(c[0], encoding='utf-8')) if os.path.exists(c[0]) else {}
    rs = rows(d) if d.get('date') == want else []
    if not rs:
        print('오늘 텔레그램 자료가 없음')
        return 3
    a, b = lists(rs)
    os.makedirs(c[1], exist_ok=True)
    for n, t in (('목록.txt', a), ('본문.txt', b), ('.json', json.dumps(rs, ensure_ascii=False, indent=0))):
        open(os.path.join(c[1], '텔레그램' + ('' if n == '.json' else '-') + n), 'w', encoding='utf-8').write(t)
    for w in ('서담', '윤슬'):
        q = [r for r in rs if who(r) == w]
        a2, b2 = lists(q)
        for n, t in (('목록', a2), ('본문', b2)):
            with open(os.path.join(c[1], f'텔레그램-{n}-{w}.txt'), 'w', encoding='utf-8') as f:
                f.write(t)
        print(f'{w} {len(q)}건, 목록 {len(a2):,}자')
    for k, p in SEODAM.items():
        t = [x['title'] for x in d['chats'] if re.search(p, x['title'])]
        print(f"  {k}: " + (', '.join(f"{x} {sum(1 for r in rs if x in [r['room'], *r['also']])}건" for x in t) or '오늘 글 없음(며칠 이어지면 방이 바뀌었는지 볼 것)'))
    print(f"{len(rs)}건, 목록 {len(a):,}자, 본문 {len(b):,}자" + (', 글을 덜 받은 판' if d.get('partial') else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
