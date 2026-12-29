#!/usr/bin/env python3
"""이미 나간 글 목록과 겹침 거르기(12/29 석스님 "이거 반복되지 않게 기록 남겨서 본거 또 보지 않게 하고"). AI를 부르지 않는다.

    python3 core/brief/tools/seen.py write                    # 공개된 판(editions/*.json)에서 core/brief/seen.jsonl을 다시 만든다
    python3 core/brief/tools/seen.py ask [rank|study]         # AI에게 줄 짧은 목록(날짜, 소재, 한 줄). 글 전체는 주지 않는다
    python3 core/brief/tools/seen.py desk <보안|바이오|로봇|우주>   # 전담 기자가 앞서 쓴 글과 지켜보기로 한 것. 우주는 드론, 로봇은 자율주행과 함께, 분야마다 며칠째 안 실렸는지도
    python3 core/brief/tools/seen.py due [날짜]                # 날짜가 된 예측을 꺼내 보인다. 맞았는지는 채점하지 않는다
    python3 core/brief/tools/seen.py near <글.json>           # [{title, line|body, writer}] 를 지난 글, 서로와 견준다: 같음 / 애매함
    python3 core/brief/tools/seen.py selftest
'같음'은 코드가 거르고 '애매함'은 순위를 매기는 오퍼스가 본다. 새 사실이 있으면 같은 소재라도 달라진 것만 다시 쓸 수 있다.
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
BD = os.path.join(ROOT, 'core', 'brief')
SAME, MAYBE = .62, .34
DAYS = 14   # 순위판에 주는 목록은 최근 호만. 공부거리는 공부거리 모두


def rows(bd=BD):
    out = []
    # 고쳐 올린 날은 앞서 나갔던 판(editions/first/)의 글도 이미 보신 글이다
    fs = glob.glob(os.path.join(bd, 'editions', '20??-??-??.json')) + glob.glob(os.path.join(bd, 'editions', 'first', '20??-??-??*.json'))
    got = set()
    for f in sorted(fs, key=lambda p: (os.path.basename(p)[:10], 'first' in p.split(os.sep), p)):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        fr = d.get('front') or {}
        ed = d.get('edition') or os.path.basename(f)[:10]
        if fr.get('kind') == 'study':
            s = fr.get('study') or {}
            out.append({'date': ed, 'kind': 'study', 'title': s.get('title'), 'line': s.get('line'), 'writer': s.get('writer'), 'keys': [h.get('title') for h in fr.get('hot') or []]})
            continue
        for h in fr.get('hot') or []:
            t = plain(h.get('title') or h.get('t'))
            if t and (ed, t) not in got:
                got.add((ed, t))
                x = {k: v for k, v in (('beat', h.get('beat')), ('watch', plain(h.get('watch'))), ('guess', h.get('guess'))) if v and h.get('reporter')}
                out.append({**x, 'date': ed, 'kind': 'rank' if d.get('layout') == 4 else 'old', 'title': t, 'line': plain(h.get('line') or h.get('what') or ''), 'writer': h.get('writer') or '옛 기자'})
    return out


def plain(s):
    return re.sub(r'\{\{\w+\}\}|\*\*', '', s if isinstance(s, str) else '').strip()


def grams(s):
    w = re.sub(r'[^0-9A-Za-z가-힣 ]', ' ', s or '').lower().split()
    return {x[i:i + 2] for x in w for i in range(max(1, len(x) - 1))}


def like(a, b):
    """제목끼리, 제목과 한 줄을 합친 것끼리 견줘 큰 쪽(0~1)"""
    def sim(x, y):
        x, y = grams(x), grams(y)
        return 2 * len(x & y) / (len(x) + len(y)) if x and y else 0
    return max(sim(a['title'], b['title']), sim(a['title'] + ' ' + (a.get('line') or ''), b['title'] + ' ' + (b.get('line') or '')))


def names(body):
    """본문에 두 번 넘게 나오는 낱말(조사 떼고 앞 세 글자). 제목이 달라도 같은 회사를 다루면 걸린다"""
    w = [x[:3] if re.match('[가-힣]', x) else x.lower() for x in re.findall(r'[가-힣]{3,}|[A-Za-z]{3,}', re.sub(r'https?://\S+', ' ', body or ''))]
    return {x for x in w if w.count(x) >= 2}


def near(items, past):
    items = [dict(x, line=x.get('line') or (x.get('body') or '')[:80]) for x in items]
    out = []
    for i, x in enumerate(items):
        for y, where in [(p, p['date']) for p in past] + [(y, '오늘 글끼리') for y in items[:i]]:
            v = like(x, y)
            if v < MAYBE and x.get('body') and y.get('body'):
                a, b = names(x['body']), names(y['body'])
                v = MAYBE if len(a & b) >= 3 and len(a & b) >= .3 * min(len(a), len(b)) else v
            if v >= MAYBE:
                out.append({'title': x['title'], 'with': y['title'], 'where': where, 'like': round(v, 2), 'say': '같음' if v >= SAME else '애매함'})
    return sorted(out, key=lambda r: -r['like'])


def ask(kind, rs):
    if kind == 'study':
        rs = [r for r in rs if r['kind'] == 'study']
    else:
        last = sorted({r['date'] for r in rs if r['kind'] != 'study'})[-DAYS:]
        rs = [r for r in rs if r['kind'] != 'study' and r['date'] in last]
    head = '이미 나간 글입니다. 무엇을 쓰라는 힌트가 아닙니다. ' + (
        '한 번 다룬 소재는 다시 쓰지 않습니다. 이어지는 심화편이면 앞 편을 밝히고 새 내용만 씁니다.' if kind == 'study' else
        '같은 회사나 주제는 새 사실이 있을 때만 다시 다루고, 그때는 달라진 것만 씁니다.')
    return head + '\n' + ('\n'.join(f"- {r['date'][5:]} {r['title']}" + (f" ({r['line']})" if r.get('line') else '') for r in rs) or '- 아직 없음')


def desk(name, rs, day=None):
    """전담 자리의 기록. 두 분야를 보는 자리는 둘을 함께 보여 주고, 이레 넘게 안 실린 분야를 알린다. 옛 기자의 글도 분야로 이어진다"""
    import sheet4
    beats = sheet4.FOCUS.get(name) or (name,)
    day = datetime.date.fromisoformat(day) if day else datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    q = [r for r in rs if r.get('beat') in beats]
    out = [f"{', '.join(beats)} 분야에서 앞서 쓴 글입니다. 이어서 볼 것이 있으면 달라진 것만 씁니다."]
    out += [f"- {r['date']} [{r['beat']}] {r['title']} / 지켜보기로 한 것: {r.get('watch')}" for r in q[-20:]] or ['- 아직 없음']
    if len(beats) > 1:
        for b in beats:
            last = max((r['date'] for r in q if r['beat'] == b), default=None)
            n = (day - datetime.date.fromisoformat(last)).days if last else None
            out.append(f'{b}: ' + ('아직 실린 글 없음' if last is None else f'{last}에 실림, {n}일 전') + ('. 이 분야부터 살펴봅니다.' if n is None or n >= 7 else ''))
    return '\n'.join(out)


def due(day, rs):
    """그날까지 날짜가 된 예측. 최신 호가 다시 쓰여 같은 예측이 두 번 있으면 하나만"""
    got = {(r['guess'].get('say'), r['guess'].get('by')): r for r in rs if isinstance(r.get('guess'), dict) and str(r['guess'].get('by')) <= day}
    return '\n'.join(f"- {r['date']} 「{r['title']}」 예측: {g['say']} (그럴 가능성 {g['p']}%, {g['by']}까지, {g['wrong']})" for r in got.values() for g in [r['guess']]) or '날짜가 된 예측 없음'


def write(bd=BD):
    s = ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows(bd))
    p = os.path.join(bd, 'seen.jsonl')
    if not os.path.exists(p) or open(p, encoding='utf-8').read() != s:
        open(p, 'w', encoding='utf-8').write(s)
    return s.count('\n')


def items_of(j):
    """견줄 글 목록. 글 목록 그대로도, 원고(front.json)나 판 파일도 받는다. 공부거리는 장을 묶어 한 편으로 본다"""
    if isinstance(j, list):
        return j
    f = j.get('front') or j
    txt = lambda h: ' '.join(h.get('text') or [])
    if f.get('kind') == 'study':
        t = f['study']
        return [{'title': t['title'], 'line': t.get('line'), 'body': ' '.join([txt(t)] + [h['title'] + ' ' + txt(h) for h in f.get('hot') or []])}]
    return [{'title': h['title'], 'line': h.get('line') or h.get('what'), 'body': txt(h)} for h in f.get('hot') or []]


def selftest():
    a = {'title': '메모리는 이제 예약하고 사는 물건이다', 'line': '2028 회계연도 물량도 절반가량 계약됐다.'}
    b = {'title': '메모리는 예약하고 사는 물건', 'line': ''}
    c = {'title': '수술실에 들어간 면도기 장사', 'line': '로봇 본체보다 기구에서 번다.'}
    r = near([b, c], [dict(a, date='2026-12-29')])
    assert len(r) == 1 and r[0]['say'] == '같음' and r[0]['where'] == '2026-12-29', r
    assert '힌트가 아닙니다' in ask('rank', [dict(a, date='2026-12-29', kind='rank')]) and '아직 없음' in ask('study', [])
    assert [x['title'] for x in items_of({'front': {'kind': 'study', 'study': {'title': '가', 'text': ['나']}, 'hot': [{'title': '다', 'text': ['라']}]}})] == ['가']
    assert items_of({'hot': [dict(a, text=['본문'])]})[0]['body'] == '본문' and items_of([a]) == [a]
    g = dict(a, date='2026-12-29', beat='보안', watch='본다.', guess={'say': '동결', 'by': '2027-01-22', 'p': 70, 'wrong': '올리면 틀림'})
    assert '동결' in due('2027-01-22', [g, a]) and '없음' in due('2027-01-21', [g]) and '본다' in desk('보안', [g]) and '없음' in desk('우주', [g])
    h = [dict(a, date='2026-12-20', beat='자율주행', watch='본다.'), dict(a, date='2026-12-30', beat='로봇', watch='본다.')]
    z = desk('로봇', h, '2026-12-31')
    assert '자율주행: 2026-12-20에 실림, 11일 전. 이 분야부터' in z and z.endswith('자율주행: 2026-12-20에 실림, 11일 전. 이 분야부터 살펴봅니다.') and '로봇: 2026-12-30에 실림, 1일 전\n' in z, z
    print('seen 시험 통과')
    return 0


if __name__ == '__main__':
    c_ = sys.argv[1:]
    if c_[:1] == ['write']:
        print(f'{write()}줄')
    elif c_[:1] == ['ask']:
        print(ask(c_[1] if len(c_) > 1 else 'rank', rows()))
    elif c_[:1] == ['desk'] and len(c_) > 1:
        print(desk(c_[1], rows()))
    elif c_[:1] == ['due']:
        print(due(c_[1] if len(c_) > 1 else str(datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()), rows()))
    elif c_[:1] == ['near'] and len(c_) > 1:
        print('\n'.join(f"{r['say']} {r['like']}: {r['title']} / {r['where']} {r['with']}" for r in near(items_of(json.load(open(c_[1], encoding='utf-8'))), rows())) or '겹침 없음')
    else:
        sys.exit(selftest())
