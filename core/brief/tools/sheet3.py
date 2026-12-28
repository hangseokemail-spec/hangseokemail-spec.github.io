#!/usr/bin/env python3
"""새 첫 장(layout 3) 원고 검사 — 총평 한 편과 기사 2~8편(평소 4편), 기사는 한 쪽에서 끝난다(2026-12-28 석스님 "빠르면 내일 브리프도 나오면").

판 날짜와 편수는 core/brief/rules_by_date.json(layout·hot_min·hot_max), 화면은 brief/front3.js.
원고 칸
  front.summary                       가판대 한 문장
  front.meaning.line/why/stance       총평 제목, 본문(250~400자), bull·bear·neutral
  front.meaning.fork{text,date,pid}   다음에 확인할 것(채점하는 예고)
  front.contra.text                   가장 강한 반대 근거
  front.hot[] {rank,title,concl,by{name,desk},body[문단],table{cap,cols,rows}|chart{cap,unit,rows[{label,tok}]},wrong_if,next{date,what},src[{name,url,at}]}
lock.py check와 checks.py run이 옛 칸 검사 대신 errors()를 부른다.

    python3 core/brief/tools/sheet3.py check core/brief/hold/2026-12-29/front.json
    python3 core/brief/tools/sheet3.py selftest
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edrules  # noqa: E402

TOK = re.compile(r'⟦[^⟧]*⟧|\{\{[^{}]+\}\}')
SRC_MISS = '출처 빠짐'      # lock.HARD에 든 접두어 — 출처 없는 기사는 잠그지 않는다
BODY = (520, 860)           # 기사 본문 글자 수(자리표 하나는 6자)
LEAD = (220, 430)           # 총평 본문 글자 수


def on(ed):
    return edrules.get('layout', str(ed or '')[:10]) == 3


def size(ed):
    return int(edrules.get('hot_min', ed, 7)), int(edrules.get('hot_max', ed, 12))


def tlen(t):
    return len(TOK.sub('0' * 6, str(t or '')))


def _s(d, *path):
    for k in path:
        d = d.get(k) if isinstance(d, dict) else None
    return d.strip() if isinstance(d, str) else ''


def _graphic(h):
    """기사 그림이 비교가 되는가 → 까닭 또는 None."""
    t, c = h.get('table'), h.get('chart')
    if isinstance(t, dict):
        cols, rows = t.get('cols') or [], t.get('rows') or []
        if not _s(t, 'cap'):
            return '표 제목(cap) 빈 칸'
        if len(cols) < 2 or len(rows) < 2:
            return '표는 두 칸, 두 줄부터'
        if any(not isinstance(r, list) or len(r) != len(cols) or any(x in (None, '') for x in r) for r in rows):
            return '표에 빈 칸이 있거나 칸 수가 다름'
        return None
    if isinstance(c, dict):
        rows = c.get('rows') or []
        if not _s(c, 'cap') or not _s(c, 'unit'):
            return '도표 제목(cap)과 단위(unit)가 있어야 함'
        if len(rows) < 2 or any(not isinstance(r, dict) or not r.get('label') or not r.get('tok') for r in rows):
            return '도표는 이름과 값이 있는 막대 두 개부터'
        return None
    return '비교표나 도표가 없음'


def errors(front, ed):
    """→ [까닭] — 모두 '고칠 것'. SRC_MISS로 시작하는 것은 잠금도 막는다."""
    f, out = front or {}, []
    m = f.get('meaning') if isinstance(f.get('meaning'), dict) else {}
    why = _s(m, 'why')
    if not why:
        out.append('front.meaning.why(총평 본문) 빈 칸')
    elif not LEAD[0] <= tlen(why) <= LEAD[1]:
        out.append(f'총평 {tlen(why)}자({LEAD[0]}~{LEAD[1]}자)')
    if m.get('stance') not in ('bull', 'bear', 'neutral'):
        out.append('meaning.stance는 bull·bear·neutral')
    for k in ('text', 'date', 'pid'):
        if not _s(m, 'fork', k):
            out.append(f'meaning.fork.{k}(다음에 확인할 것) 빈 칸')
    if not _s(f, 'contra', 'text'):
        out.append('contra.text(가장 강한 반대 근거) 빈 칸')
    hot = f.get('hot') if isinstance(f.get('hot'), list) else []
    lo, hi = size(ed)
    if not lo <= len(hot) <= hi:
        out.append(f'기사 {len(hot)}편({lo}~{hi}편)')
    elif len(hot) < 3 and not _s(f, 'short_note'):
        out.append('기사가 세 편보다 적으면 front.short_note(더 확인하는 기사와 이유)를 적는다')
    for i, h in enumerate(hot):
        if not isinstance(h, dict):
            out.append(f'hot[{i}] 모양이 아님')
            continue
        for k in ('title', 'concl', 'wrong_if'):
            if not _s(h, k):
                out.append(f'hot[{i}].{k} 빈 칸')
        if not _s(h, 'by', 'desk'):   # 필명은 기자 명단이 시작되는 1/4부터. 그 전에는 분야만 적는다
            out.append(f'hot[{i}].by(분야) 빈 칸')
        if not _s(h, 'next', 'date') or not _s(h, 'next', 'what'):
            out.append(f'hot[{i}].next(다음 확인 날짜와 내용) 빈 칸')
        body = h.get('body') if isinstance(h.get('body'), list) else []
        n = sum(tlen(x) for x in body)
        if len(body) < 2 or not BODY[0] <= n <= BODY[1]:
            out.append(f'hot[{i}] 본문 {len(body)}문단 {n}자(두 문단부터, {BODY[0]}~{BODY[1]}자)')
        g = _graphic(h)
        if g:
            out.append(f'hot[{i}] {g}')
        src = h.get('src') if isinstance(h.get('src'), list) else []
        if not src or any(not isinstance(s, dict) or not _s(s, 'name') or not _s(s, 'at') or not _s(s, 'url').startswith('https://') for s in src):
            out.append(f'{SRC_MISS} hot[{i}] — 이름, https 주소, 발행 시각이 모두 있어야 함')
    return out


def selftest():
    art = {'title': '제목', 'concl': '결론이다.', 'by': {'name': '한결', 'desk': '금리'}, 'body': ['가' * 300, '나' * 300], 'wrong_if': '조건',
           'next': {'date': '1/8', 'what': '고용'}, 'table': {'cap': '비교', 'cols': ['가', '나'], 'rows': [['1', '2'], ['3', '4']]},
           'src': [{'name': '연준', 'url': 'https://a.b', 'at': '12/24 23:00'}]}
    good = {'meaning': {'line': '제목', 'why': '다' * 300, 'stance': 'neutral', 'fork': {'text': '확인', 'date': '12/29', 'pid': 'P-1'}}, 'contra': {'text': '반례'},
            'hot': [dict(art) for _ in range(4)]}
    ed = '2026-12-29'
    assert on(ed) and not on('2026-12-25') and size(ed) == (2, 8) and size('2026-12-25') == (7, 12)
    assert errors(good, ed) == [], errors(good, ed)
    assert any('기사 1편' in e for e in errors(dict(good, hot=good['hot'][:1]), ed)) and any('short_note' in e for e in errors(dict(good, hot=good['hot'][:2]), ed))
    assert errors(dict(good, hot=good['hot'][:2], short_note='확인 중인 기사가 있다'), ed) == []
    bad = dict(art, src=[{'name': '연준', 'url': 'http://a.b', 'at': '12/24'}], table={'cap': '비교', 'cols': ['가', '나'], 'rows': [['1', '']] * 2}, body=['짧다'])
    got = errors(dict(good, hot=[bad] * 3), ed)
    assert any(e.startswith(SRC_MISS) for e in got) and any('빈 칸이 있거나' in e for e in got) and any('본문 1문단' in e for e in got), got
    print('sheet3 시험 통과')
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['check'] and len(a) > 1:
        d = json.load(open(a[1], encoding='utf-8'))
        ed_ = re.search(r'20\d\d-\d\d-\d\d', os.path.abspath(a[1]))
        e_ = errors(d.get('front', d), ed_.group(0) if ed_ else '2026-12-29')
        print('\n'.join(e_) or '고칠 것 없음')
        sys.exit(1 if e_ else 0)
    sys.exit(selftest())
