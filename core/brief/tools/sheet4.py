#!/usr/bin/env python3
"""순위판(layout 4) 원고 검사. AI들이 자유롭게 쓴 글을 오퍼스 둘이 순위로 매겨 많으면 8편, 겹침을 빼고 모자라면 있는 만큼 싣는다
(2026-12-29 석스님 "브리프는 말 그대로 심플하게 가는거야 … 최대 8개까지 안나오면 그날은 어쩔 수 없이 그만큼만").

글은 저마다의 자유라 칸 모양과 출처만 본다. 숫자 자리표(⟦토큰⟧)를 쓰지 않는 대신, 글의 숫자를 출처와 한 번 대조한 사람과 결과를
hot[].checked에 적어야 잠긴다. 화면은 brief/front4.js.
  front.summary · front.meaning.line(1위 제목, 목록과 가판대 카드에 쓴다)
  front.hot[] {rank,title,line(한 문장),text[문단],so(그래서),writer,also(함께 고른 AI 수),src[{name,url,at(날짜)}],checked{at,by,bad},
               fig{title,note,foot,rows[{label,v,show,on}] 또는 이어 붙인 막대 rows[{label,show,parts[{name,v,on}]}]} 또는 없음,
               big{show,label,part}(2~4위의 큰 숫자. show에 숫자가 없는 '절반가량' 같은 비율이면 part 0~1을 적어 막대로 그린다)}   1위에는 그림이, 2~4위에는 big이나 막대 둘짜리 그림이 있어야 한다.
  2~4위의 line은 30자까지, so의 앞 두 문장은 첫 장에 그대로 나온다(120자까지)

공부거리(장이 쉰 다음 날, front.kind = "study"): 긴 글 한 편을 장(章) 3~6개로 나눠 싣는다. 장 하나가 화면 하나다.
  front.study{title(40자),line(60자),text[머리글 문단 1~3],writer,helper(다듬은 쪽),after(이어지는 편이면 앞 편 날짜),fig(표지 그림)}
  front.hot[] = 장. {rank,title,line,text,so(이 장에서 가져갈 것),src,checked,fig}. writer, also는 쓰지 않는다. 그림은 표지와 장을 합쳐 셋 이상

    python3 core/brief/tools/sheet4.py check core/brief/hold/<판>/front.json
    python3 core/brief/tools/sheet4.py selftest
"""
import json
import re
import sys

SRC_MISS = '출처 빠짐'   # lock.HARD
WRITERS = ('오퍼스', '아스트라', '네온', '그록봇', '피클', '뮤즈')


def _s(d, k):
    v = d.get(k) if isinstance(d, dict) else None
    return v.strip() if isinstance(v, str) else ''


def bad_fig(g):
    rows = g.get('rows') if isinstance(g, dict) and isinstance(g.get('rows'), list) else []
    if not isinstance(g, dict) or not _s(g, 'title'):
        return True
    if rows and all(isinstance(r, dict) and isinstance(r.get('parts'), list) for r in rows):
        return not 2 <= len(rows) <= 3 or any(not _s(r, 'label') or not _s(r, 'show') or not 2 <= len(r['parts']) <= 3 or any(
            not isinstance(q, dict) or not _s(q, 'name') or not isinstance(q.get('v'), (int, float)) or q['v'] <= 0 for q in r['parts']) for r in rows)
    return not 2 <= len(rows) <= 5 or any(
        not isinstance(r, dict) or not _s(r, 'label') or not _s(r, 'show') or not isinstance(r.get('v'), (int, float)) or r['v'] < 0 for r in rows)


def study_errors(f):
    s = f.get('study') if isinstance(f.get('study'), dict) else {}
    hot = f.get('hot') if isinstance(f.get('hot'), list) else []
    out = []
    if not 3 <= len(hot) <= 6:
        out.append(f'공부거리 장 {len(hot)}개(3~6개)')
    for k, hi in (('title', 40), ('line', 60)):
        if not 1 <= len(_s(s, k)) <= hi:
            out.append(f'study.{k} {len(_s(s, k))}자(1~{hi}자)')
    if _s(f.get('meaning'), 'line') != _s(s, 'title'):
        out.append('meaning.line은 study.title과 같아야 함')
    if s.get('writer') not in WRITERS:
        out.append('study.writer 모름')
    t0 = s.get('text') if isinstance(s.get('text'), list) else []
    if not 1 <= len(t0) <= 3 or sum(len(p) for p in t0 if isinstance(p, str)) > 420:
        out.append('study.text는 머리글 1~3문단, 420자까지')
    if s.get('fig') is None or bad_fig(s['fig']):
        out.append('study.fig(표지 그림)는 제목과 막대')
    figs = [h.get('fig') for h in hot if isinstance(h, dict) and h.get('fig') is not None]
    if len(figs) < 2:
        out.append(f'장 그림 {len(figs)}개(둘부터)')
    n = 0
    for i, h in enumerate(hot):
        w = f'hot[{i}]'
        if not isinstance(h, dict):
            out.append(f'{w} 모양이 아님')
            continue
        if h.get('rank') != i + 1:
            out.append(f'{w}.rank가 자리와 다름')
        for k, hi in (('title', 40), ('line', 60), ('so', 200)):
            if not 1 <= len(_s(h, k)) <= hi:
                out.append(f'{w}.{k} {len(_s(h, k))}자(1~{hi}자)')
        t = [p for p in h.get('text') or [] if isinstance(p, str) and p.strip()]
        m = sum(map(len, t))
        n += m
        if len(t) < 2 or not 250 <= m <= 900:
            out.append(f'{w}.text {len(t)}문단 {m}자(두 문단부터, 250~900자)')
        if re.search(r'\*\*|https?://|⟦|\{\{', json.dumps([t, h.get('so'), h.get('line')], ensure_ascii=False)):
            out.append(f'{w} 본문에 표시 기호나 주소가 남음')
        if h.get('fig') is not None and bad_fig(h['fig']):
            out.append(f'{w}.fig 모양이 아님')
        src = h.get('src') if isinstance(h.get('src'), list) else []
        if any(not _s(x, 'name') or not (_s(x, 'url').startswith('https://') or _s(x, 'at')) for x in src):
            out.append(f'{SRC_MISS} {w} — 이름과 https 주소')
        c = h.get('checked') if isinstance(h.get('checked'), dict) else {}
        if not _s(c, 'at') or not _s(c, 'by') or c.get('bad') != 0:
            out.append(f'{SRC_MISS} {w}.checked — 글의 숫자를 출처와 대조하고 어긋난 것 0이어야 함')
    # 마지막 장은 실제 회사 하나의 숫자로 끝낸다(디자인팀 12/29). 회사 자료의 주소가 있어야 한다
    z = hot[-1] if hot and isinstance(hot[-1], dict) else {}
    if not z.get('fig') or not any(_s(x, 'url').startswith('https://') for x in z.get('src') or [] if isinstance(x, dict)):
        out.append(f'{SRC_MISS} 마지막 장은 실제 회사의 숫자로 — 그림과 회사 자료의 https 주소')
    if not any(h.get('src') for h in hot if isinstance(h, dict)):
        out.append(f'{SRC_MISS} 공부거리에 출처가 하나도 없음')
    if n < 1500:
        out.append(f'본문 {n}자(1,500자부터)')
    return out


def errors(front, kind=None):
    f = front or {}
    if kind and (f.get('kind') == 'study') != (kind == 'study'):
        return [f'{SRC_MISS} 오늘은 {"공부거리" if kind == "study" else "순위판"} 날인데 원고가 다름(front.kind)']
    if f.get('kind') == 'study':
        return study_errors(f)
    hot = f.get('hot') if isinstance(f.get('hot'), list) else []
    out = []
    if not 1 <= len(hot) <= 8:
        out.append(f'기사 {len(hot)}편(1~8편)')
    m = f.get('meaning') if isinstance(f.get('meaning'), dict) else {}
    if hot and _s(m, 'line') != _s(hot[0], 'title'):
        out.append('meaning.line은 1위 제목과 같아야 함')
    seen = set()
    for i, h in enumerate(hot):
        w = f'hot[{i}]'
        if not isinstance(h, dict):
            out.append(f'{w} 모양이 아님')
            continue
        if h.get('rank') != i + 1:
            out.append(f'{w}.rank가 자리와 다름')
        for k, hi in (('title', 40), ('line', 60), ('so', 320)):
            n = len(_s(h, k))
            if not 1 <= n <= hi:
                out.append(f'{w}.{k} {n}자(1~{hi}자)')
        if _s(h, 'title') in seen:
            out.append(f'{w} 제목이 앞 기사와 같음')
        seen.add(_s(h, 'title'))
        t = h.get('text') if isinstance(h.get('text'), list) else []
        if len(t) < 2 or any(not isinstance(p, str) or not p.strip() for p in t):
            out.append(f'{w}.text는 두 문단부터')
        elif re.search(r'\*\*|https?://|⟦|\{\{', json.dumps([t, h.get('so'), h.get('line')], ensure_ascii=False)):
            out.append(f'{w} 본문에 표시 기호나 주소가 남음')
        if h.get('writer') not in WRITERS:
            out.append(f'{w}.writer 모름')
        if not isinstance(h.get('also'), int) or not 1 <= h['also'] <= len(WRITERS):
            out.append(f'{w}.also(고른 AI 수)')
        src = h.get('src') if isinstance(h.get('src'), list) else []
        # 피클의 유료 자료는 주소가 없을 수 있어 이름과 날짜로 적는다
        if not src or any(not _s(s, 'name') or not (_s(s, 'url').startswith('https://') or _s(s, 'at')) for s in src):
            out.append(f'{SRC_MISS} {w} — 이름과 https 주소(주소가 없는 유료 자료는 날짜 at)')
        c = h.get('checked') if isinstance(h.get('checked'), dict) else {}
        if not _s(c, 'at') or not _s(c, 'by') or c.get('bad') != 0:
            out.append(f'{SRC_MISS} {w}.checked — 글의 숫자를 출처와 대조하고 어긋난 것 0이어야 함')
        g = h.get('fig')
        if 1 <= i <= 3:
            big = h.get('big')
            if big is not None and not (_s(big, 'show') and len(_s(big, 'show')) <= 12 and 1 <= len(_s(big, 'label')) <= 24):
                out.append(f'{w}.big은 show(12자까지)와 label(24자까지)')
            elif big is not None:
                part = big.get('part')
                if part is not None and not (isinstance(part, (int, float)) and not isinstance(part, bool) and 0 < part <= 1):
                    out.append(f'{w}.big.part는 0보다 크고 1까지')
                elif part is None and not re.search(r'\d', _s(big, 'show')):
                    out.append(f'{w}.big.show에 숫자가 없음. 비율이면 part(0~1)를 적거나 숫자로')
            r_ = (g or {}).get('rows') if isinstance(g, dict) else None
            if big is None and not (isinstance(r_, list) and len(r_) == 2 and not any('parts' in r for r in r_ if isinstance(r, dict))):
                out.append(f'{w}에는 큰 숫자 big이나 막대 둘짜리 그림이 있어야 함(2~4위)')
            if len(_s(h, 'line')) > 30:
                out.append(f'{w}.line {len(_s(h, "line"))}자(2~4위는 30자까지)')
            two = ' '.join(re.split(r'(?<=[.?!])\s+', _s(h, 'so'))[:2])
            if len(two) > 120:
                out.append(f'{w}.so 앞 두 문장 {len(two)}자(120자까지)')
        if g is None and i:
            continue
        rows = g.get('rows') if isinstance(g, dict) and isinstance(g.get('rows'), list) else []
        if rows and all(isinstance(r, dict) and isinstance(r.get('parts'), list) for r in rows):
            if not _s(g, 'title') or not 2 <= len(rows) <= 3 or any(not _s(r, 'label') or not _s(r, 'show') or not 2 <= len(r['parts']) <= 3 or any(
                    not isinstance(q, dict) or not _s(q, 'name') or not isinstance(q.get('v'), (int, float)) or q['v'] <= 0 for q in r['parts']) for r in rows):
                out.append(f'{w}.fig 이어 붙인 막대는 줄 2~3개, 줄마다 label, show, parts 2~3개(name, v)')
            continue
        if not isinstance(g, dict) or not _s(g, 'title') or not 2 <= len(rows) <= 5 or any(
                not isinstance(r, dict) or not _s(r, 'label') or not _s(r, 'show') or not isinstance(r.get('v'), (int, float)) or r['v'] < 0 for r in rows):
            out.append(f'{w}.fig는 제목과 막대 2~5개(label, v, show)')
    return out


def selftest():
    a = {'rank': 1, 'title': '제목', 'line': '한 문장.', 'text': ['가', '나'], 'so': '그래서.', 'writer': '오퍼스', 'also': 1,
         'src': [{'name': '가', 'url': 'https://a.b'}], 'checked': {'at': '09:10', 'by': '오퍼스', 'bad': 0},
         'fig': {'title': '그림', 'rows': [{'label': '가', 'v': 1, 'show': '1'}, {'label': '나', 'v': 2, 'show': '2'}]}}
    b = dict(a, rank=2, title='둘째', fig=None, big={'show': '3할', 'label': '몫'})
    good = {'meaning': {'line': '제목'}, 'hot': [a, b]}
    assert errors(good) == [], errors(good)
    for bad, want in ((dict(b, src=[{'name': '가', 'url': 'http://a'}]), SRC_MISS), (dict(b, checked={'at': '1', 'by': '가', 'bad': 1}), 'checked'),
                      (dict(b, title='제목'), '앞 기사와'), (dict(b, text=['**가**', '나']), '표시 기호'), (dict(b, rank=3), 'rank'), (dict(b, writer='누구'), 'writer'), (dict(b, big=None), 'big'), (dict(b, big={'show': '절반가량', 'label': '몫'}), 'part'), (dict(b, big={'show': '절반', 'label': '몫', 'part': 2}), 'part'), (dict(b, line='가' * 31), '30자')):
        assert any(want in e for e in errors(dict(good, hot=[a, bad]))), want
    assert any('fig' in e for e in errors({'meaning': {'line': '제목'}, 'hot': [dict(a, fig=None)]}))
    st = {'title': '그림', 'rows': [{'label': k, 'show': '3', 'parts': [{'name': '가', 'v': 1}, {'name': '나', 'v': 2}]} for k in '12']}
    assert errors(dict(good, hot=[dict(a, fig=st), b])) == []
    assert errors(dict(good, hot=[a] * 9))
    fg = a['fig']
    ch = {'title': '장', 'line': '한 문장.', 'text': ['가' * 300, '나' * 300], 'so': '남길 것.', 'src': a['src'], 'checked': a['checked'], 'fig': fg}
    st4 = {'kind': 'study', 'meaning': {'line': '큰 제목'}, 'study': {'title': '큰 제목', 'line': '한 줄.', 'text': ['머리'], 'writer': '오퍼스', 'fig': fg}, 'hot': [dict(ch, rank=k + 1) for k in range(3)]}
    assert errors(st4, 'study') == [], errors(st4)
    assert errors(st4, 'rank') and errors(good, 'study') and any('장 2개' in e for e in errors(dict(st4, hot=st4['hot'][:2])))
    print('sheet4 시험 통과')
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['check'] and len(sys.argv) > 2:
        d = json.load(open(sys.argv[2], encoding='utf-8'))
        e_ = errors(d.get('front', d))
        print('\n'.join(e_) or '고칠 것 없음')
        sys.exit(1 if e_ else 0)
    sys.exit(selftest())
