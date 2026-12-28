#!/usr/bin/env python3
"""새 첫 장(layout 3) 원고 검사. 맨 앞은 이미 온 미래 하나, 그 아래 기사 2~8편(평소 4편)이고 기사는 한 쪽에서 끝난다
(2026-12-29 석스님 "지금 오늘 나올것부터 수정한 틀로 가자").

판 날짜와 편수는 core/brief/rules_by_date.json(layout·hot_min·hot_max), 화면은 brief/front3.js.
칸의 이름과 글자 수는 디자인팀 core/design/review/20261229-브리프철학/fixed.json과 같다. 화면에서 다시 재는 것은 그 폴더의 fixed.js.
원고 칸
  front.summary                       가판대 한 문장
  front.meaning.line/why              이미 온 미래(제목), 이유
  front.meaning.stage{cap,rows}       어디까지 왔나. rows[{tok,what}] 하나나 둘
  front.meaning.done/unseen           그림 둘: 이미 벌어진 일, 아직 덜 본 것
  front.meaning.wrong_if              생각을 바꿀 조건. 이 주제를 다룬 기사(hot[].lead)와 같은 문장
  front.contra.text                   가장 강한 반대 근거
  front.meaning.stance/versus/fork{text,date,pid}   시장 전망, 지난 호와 같은지, 한 문장(채점하는 예고)
  front.last{date,text}               지난 호의 확인
  front.hot[] {rank,title,line(첫 장 한 문장),concl(기사 한 문장),by{desk},body[세 문단],who(셋째 문단 이름),figs[그림],
               key{tok,label,pic},wrong_if,next{date,what,text},src[{name,url,at}]}
  그림 {kind,title,note,rows}         share rows[{label,parts[{label,tok,on,etc}]}] · gap·bar rows[{label,tok,show,on}]
                                      made·ten rows[{label,n,of,show,on}] of는 전체 수(없으면 10) · day rows[{label,what,on,wait}]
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
BODY = (450, 720)           # 기사 본문 글자 수(자리표 하나는 6자)
LEAD = (130, 240)           # 이미 온 미래의 이유
FRONT = {'meaning.line': (14, 34), 'meaning.wrong_if': (20, 50), 'contra.text': (20, 60), 'meaning.fork.text': (20, 90), 'last.text': (20, 90)}
HOT = {'title': (20, 44), 'line': (14, 40), 'concl': (20, 60), 'wrong_if': (14, 50), 'next.text': (14, 50)}
ONE = ('wrong_if', 'contra.text', 'fork.text', 'last.text', 'line', 'concl', 'next.text')   # 한 문장으로 끝낼 칸(제목인 meaning.line은 뺀다)
WHO = ('누가 앞서 있나', '누가 영향을 받나')
HARD = ('이동평균선', '200일선', 'TPP', 'bp', '대역폭', '모멘텀', '밸류에이션', '컨센서스')   # 풀어 써야 할 말
KINDS = ('share', 'gap', 'made', 'ten', 'day', 'bar')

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


def _fig(f, title=True):
    """그림 하나가 값을 갖췄는가 → 까닭 또는 None."""
    if not isinstance(f, dict) or f.get('kind') not in KINDS:
        return '그림이 없거나 정하지 않은 종류'
    rows = f.get('rows') if isinstance(f.get('rows'), list) else []
    if title and not _s(f, 'title'):
        return '그림 제목(title) 빈 칸'
    if len(rows) < 2 or any(not isinstance(r, dict) or not r.get('label') for r in rows):
        return '그림은 이름 있는 줄 두 개부터'
    k = f['kind']
    if k == 'share' and any(not r.get('parts') or any(not p.get('tok') for p in r['parts']) for r in rows):
        return '몫 그림(share)의 칸마다 값(tok)이 있어야 함'
    if k in ('gap', 'bar') and any(not r.get('tok') for r in rows):
        return '막대마다 값(tok)이 있어야 함'
    if k in ('made', 'ten') and any(not isinstance(r.get('n'), int) or r.get('of', 10) not in range(3, 21) or not 0 <= r['n'] <= r.get('of', 10) or not r.get('show') for r in rows):
        return '점 그림은 전체(of, 3~20, 없으면 10) 가운데 몇 개(n)와 글(show)이 있어야 함'
    return None


def _text(d, table, where):
    out = []
    for path, (lo, hi) in table.items():
        t = _s(d, *path.split('.'))
        if not t:
            out.append(f'{where}{path} 빈 칸')
        elif not lo <= tlen(t) <= hi:
            out.append(f'{where}{path} {tlen(t)}자({lo}~{hi}자)')
        elif path.endswith(ONE) and path != 'meaning.line' and len(re.findall(r'[.?!](?:\s|$)', t)) != 1:
            out.append(f'{where}{path} 한 문장이 아님')
    return out


def _hard(x):
    """화면에 나가는 글에서 풀어 써야 할 말."""
    if isinstance(x, dict):
        return set().union(set(), *(_hard(v) for k, v in x.items() if k not in ('src', 'cards', 'preds', 'tok', 'fork_id', 'pid')))
    if isinstance(x, list):
        return set().union(set(), *(_hard(v) for v in x))
    return {w for w in HARD if w in TOK.sub('', x)} if isinstance(x, str) else set()


def errors(front, ed):
    """→ [까닭] — 모두 '고칠 것'. SRC_MISS로 시작하는 것은 잠금도 막는다."""
    f = front or {}
    m = f.get('meaning') if isinstance(f.get('meaning'), dict) else {}
    out = _text(f, FRONT, 'front.')
    why = _s(m, 'why')
    if not LEAD[0] <= tlen(why) <= LEAD[1]:
        out.append(f'이유 글(meaning.why) {tlen(why)}자({LEAD[0]}~{LEAD[1]}자)')
    if m.get('stance') not in ('bull', 'bear', 'neutral'):
        out.append('meaning.stance는 bull·bear·neutral')
    for d, *p in ((m, 'fork', 'date'), (m, 'fork', 'pid'), (m, 'stage', 'cap'), (f, 'last', 'date')):
        if not _s(d, *p):
            out.append(f"{'.'.join(p)} 빈 칸")
    rows = (m.get('stage') or {}).get('rows') or []
    if not 1 <= len(rows) <= 2 or any(not r.get('tok') or not r.get('what') for r in rows):
        out.append('meaning.stage.rows(어디까지 왔나)는 값과 무엇의 값인지를 하나나 둘')
    for k, name in (('done', '이미 벌어진 일'), ('unseen', '아직 덜 본 것')):
        g = _fig(m.get(k))
        if g:
            out.append(f'meaning.{k}({name}) {g}')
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
        out += _text(h, HOT, f'hot[{i}].')
        if h.get('lead') and _s(h, 'wrong_if') != _s(m, 'wrong_if'):
            out.append(f'hot[{i}].wrong_if가 첫 장의 생각을 바꿀 조건과 다름')
        if not _s(h, 'by', 'desk'):   # 필명은 기자 명단이 시작되는 1/4부터. 그 전에는 분야만 적는다
            out.append(f'hot[{i}].by(분야) 빈 칸')
        if not _s(h, 'next', 'date') or not _s(h, 'next', 'what'):
            out.append(f'hot[{i}].next(다음 확인 날짜와 내용) 빈 칸')
        if not (_s(h, 'key', 'tok') or _s(h, 'key', 'show')) or not _s(h, 'key', 'label'):
            out.append(f'hot[{i}].key(큰 숫자와 설명) 빈 칸')
        body = h.get('body') if isinstance(h.get('body'), list) else []
        n = sum(tlen(x) for x in body)
        if len(body) != 3 or not BODY[0] <= n <= BODY[1]:
            out.append(f'hot[{i}] 본문 {len(body)}문단 {n}자(세 문단, {BODY[0]}~{BODY[1]}자)')
        if h.get('who') not in WHO:
            out.append(f"hot[{i}].who는 {' 또는 '.join(WHO)}")
        figs = h.get('figs') if isinstance(h.get('figs'), list) else []
        few = 2 if str(ed)[:10] >= '2026-12-30' else 1   # 12/29 디자인팀: 그림이 하나뿐인 기사는 글만 남는다
        if not few <= len(figs) <= 3:
            out.append(f'hot[{i}] 그림 {len(figs)}개({few}~3개)')
        out += [f'hot[{i}].figs[{j}] {g}' for j, g in enumerate(map(_fig, figs)) if g]
        src = h.get('src') if isinstance(h.get('src'), list) else []
        if not src or any(not isinstance(s, dict) or not _s(s, 'name') or not _s(s, 'at') or not _s(s, 'url').startswith('https://') for s in src):
            out.append(f'{SRC_MISS} hot[{i}] — 이름, https 주소, 발행 시각이 모두 있어야 함')
    hard = _hard({k: v for k, v in f.items() if k != 'preds'})
    if hard:
        out.append(f"풀어 써야 할 말: {', '.join(sorted(hard))}")
    return out


def selftest():
    s30 = '가' * 29 + '.'
    fig = {'kind': 'gap', 'title': '그림', 'rows': [{'label': '가', 'tok': '1'}, {'label': '나', 'tok': '2'}]}
    art = {'title': '제' * 25, 'line': s30, 'concl': s30, 'by': {'desk': '금리'}, 'body': ['가' * 200, '나' * 200, '다' * 200], 'who': WHO[0], 'wrong_if': s30, 'lead': 1,
           'next': {'date': '1/8', 'what': '고용', 'text': s30}, 'figs': [fig], 'key': {'tok': '1', 'label': '설명'},
           'src': [{'name': '연준', 'url': 'https://a.b', 'at': '12/24 23:00'}]}
    good = {'meaning': {'line': '제' * 20, 'why': '다' * 200, 'stance': 'neutral', 'wrong_if': s30, 'fork': {'text': s30, 'date': '12/29', 'pid': 'P-1'},
                        'stage': {'cap': '비중', 'rows': [{'tok': '1', 'what': '올해'}]}, 'done': fig, 'unseen': fig},
            'contra': {'text': s30}, 'last': {'date': '12/28', 'text': s30}, 'hot': [dict(art) for _ in range(4)]}
    ed = '2026-12-29'
    assert on(ed) and not on('2026-12-25') and size(ed) == (2, 8) and size('2026-12-25') == (7, 12)
    assert errors(good, ed) == [], errors(good, ed)
    assert any('기사 1편' in e for e in errors(dict(good, hot=good['hot'][:1]), ed)) and any('short_note' in e for e in errors(dict(good, hot=good['hot'][:2]), ed))
    assert errors(dict(good, hot=good['hot'][:2], short_note='확인 중인 기사가 있다'), ed) == []
    bad = dict(art, src=[{'name': '연준', 'url': 'http://a.b', 'at': '12/24'}], figs=[dict(fig, rows=[{'label': '가'}] * 2)], body=['짧다'], wrong_if='나' * 29 + '.', concl='하나다. ' + s30)
    got = errors(dict(good, hot=[bad] * 3, contra={'text': '200일선 아래로 내려가면 판단을 거둔다.'}), ed)
    for want in (SRC_MISS, '막대마다 값', '본문 1문단', '첫 장의 생각', '한 문장이 아님', '풀어 써야 할 말: 200일선'):
        assert any(want in e for e in got), (want, got)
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
