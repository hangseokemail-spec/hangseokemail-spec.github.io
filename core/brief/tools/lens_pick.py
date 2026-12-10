#!/usr/bin/env python3
"""석스 브리프 Lens 고르기 — 하루 3개만(석스님 12/9 14:20 18번, 2026-12-09 B 실행기 — 일감 20261209-1436).

lens.py(서버 report-lens, 밤)가 쓴 core/brief/lens/<날짜>.json 논리(theses) 가운데
  ① 오늘 판(핫이슈 제목·1면 한 줄·Brief 신호)에서 다룬 주제와 겹치지 않는 것만(같은 회사 이름 또는 핵심 낱말 2개↑ 겹치면 뺌)
  ② 중요도(강도 + 새로·강해짐 가산 + 넘겨 온 날 가산) 상위 3개만 `show`
  ③ 4위부터는 다음 날 후보로 넘김(`carry` — 최대 2일, 그 뒤 버림 `dropped`)
  ④ 보이는 논리마다 '무엇을 분석했나' 한 줄(`about`, 코드가 리포트 수·증권사·숫자 수로 씀 — 이미 있으면 둠)
결과는 같은 파일(<날짜>.json·latest.json)에 `show`·`pick` 칸으로 더한다. 화면(brief/lens.js)은 `show`가 있으면 그 셋만,
없으면(판 공개 전) 강도 상위 3개만 그린다.

    python3 core/brief/tools/lens_pick.py [--ed YYYY-MM-DD] [--dry]     # release.py가 공개 뒤 부름
    python3 core/brief/tools/lens_pick.py selftest
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules  # noqa: E402

BRIEF = rules.BRIEF
LENS = os.path.join(BRIEF, 'lens')
N_SHOW = 2   # 7판(12/10 석스님 11:35 "매일 너무 많이 쓰지 마 … 1~2개만 깊이") — 3 → 2
CARRY_DAYS = 2
GENERIC = set('AI 인공지능 투자 수요 시장 미국 주가 증시 가격 전망 논리 이익 실적 기업 회사 업종 지수 리스크 위험 신호 경고 우려 기대 반등 하락 상승 강세 약세'.split())
JOSA = re.compile(r'(으로|에서|에게|까지|부터|처럼|보다|이라|라는|이다|였다|했다|된다|한다|은|는|이|가|을|를|의|에|와|과|도|로|만)$')


def _load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _save(p, o):
    tmp = p + '.tmp'
    open(tmp, 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, indent=1) + '\n')
    os.replace(tmp, p)


def stems(text):
    out = set()
    for w in re.findall(r'[가-힣A-Za-z0-9]{2,}', text or ''):
        w = JOSA.sub('', w) if re.match(r'[가-힣]', w) and len(w) > 2 else w
        if len(w) >= 2 and w not in GENERIC and w not in rules.STOP and not w.isdigit():
            out.add(w)
    return out


def topics_of(edition):
    """오늘 판이 다룬 주제 → [(글, 낱말, 회사)] — 핫이슈 제목·1면 한 줄·Brief 신호."""
    f = (edition or {}).get('front') or {}
    b = (edition or {}).get('brief') or {}
    txt = [h.get('title') or '' for h in f.get('hot') or [] if isinstance(h, dict)]
    txt.append(((f.get('meaning') or {}).get('line')) or '')
    txt += [(s.get('what') or '') for s in b.get('signals') or [] if isinstance(s, dict)]
    return [(t, stems(t), {x for _, x in rules.names_in(t)}) for t in txt if t]


def overlaps(th, topics):
    """논리가 오늘 판 주제와 겹치나 → 겹친 글(없으면 None). 같은 회사 1개↑ 또는 핵심 낱말 2개↑."""
    txt = f"{th.get('name') or ''} {th.get('claim') or ''}"
    w, co = stems(txt), {x for _, x in rules.names_in(txt)}
    for t, tw, tc in topics:
        if co & tc or len(w & tw) >= 2:
            return t
    return None


def about(th):
    """'무엇을 분석했나' 한 줄 — 근거 사슬의 리포트(증권사)·숫자 수로."""
    if th.get('about'):
        return th['about']
    brokers, cards, nums = [], set(), 0
    for st in th.get('chain') or []:
        for e in st.get('ev') or []:
            if not isinstance(e, dict):
                continue
            nums += 1
            if e.get('card'):
                cards.add(e['card'])
            b = str(e.get('src') or '').split(' · ')[0].strip()
            if b and b != 'None' and '미상' not in b and b not in brokers:
                brokers.append(b)
    cards |= {c for c in th.get('cards') or [] if isinstance(c, str)}
    who = '·'.join(brokers[:2]) + (' 등 ' if len(brokers) > 2 else ' ') if brokers else ''
    n = len(cards)
    return (f"{who}리포트 {n}편의 숫자 {nums}개를 이어 세운 논리" if n else '리포트 숫자를 이어 세운 논리').replace('  ', ' ')


def importance(th, carried_days=0):
    s = th.get('strength') if isinstance(th.get('strength'), (int, float)) else 50
    s += {'new': 8, 'up': 5, 'same': 0, 'down': -8, 'broken': -30}.get(th.get('status'), 0)
    return s + 6 * carried_days


def pick(lens, edition, prev_pick=None, ed=None):
    """→ (show ids, pick 기록). prev_pick = 어제 lens 파일의 pick(carry 넘겨받기)."""
    ed = ed or (lens or {}).get('date')
    e = dt.date.fromisoformat(ed)
    carry_in = {c['id']: c.get('since') for c in (prev_pick or {}).get('carry') or [] if isinstance(c, dict) and c.get('id')}
    topics = topics_of(edition)
    cand, skipped, dropped = [], [], []
    for th in (lens or {}).get('theses') or []:
        if not isinstance(th, dict) or not th.get('id'):
            continue
        since = carry_in.get(th['id'])
        days = (e - dt.date.fromisoformat(since)).days if since else 0
        if since and days > CARRY_DAYS:
            dropped.append(th['id'])
            continue
        hit = overlaps(th, topics)
        if hit:
            skipped.append({'id': th['id'], 'with': hit[:60]})
            continue
        cand.append((importance(th, days), th, since))
    cand.sort(key=lambda x: -x[0])
    show = [th['id'] for _, th, _ in cand[:N_SHOW]]
    carry = [{'id': th['id'], 'since': since or ed} for _, th, since in cand[N_SHOW:]]
    for th in (lens or {}).get('theses') or []:
        if isinstance(th, dict) and th.get('id') in show:
            th['about'] = about(th)
    return show, {'at': dt.datetime.now(rules.KST).isoformat(timespec='minutes'), 'edition': (edition or {}).get('edition'),
                  'skipped_overlap': skipped, 'carry': carry, 'dropped': dropped,
                  '_설명': '석스님 12/9 18번 — 오늘 판과 겹치지 않는 논리 중 중요도 상위 3개만(show), 4위부터 다음 날 후보(최대 2일).'}


def run(ed=None, dry=False):
    if not ed:
        idx = _load(os.path.join(BRIEF, 'editions', 'index.json'), {}) or {}
        eds = sorted(x.get('edition') for x in idx.get('editions', []) if isinstance(x, dict) and x.get('edition'))
        ed = eds[-1] if eds else None
    if not ed:
        return {'ok': False, 'why': '공개 판 없음'}
    edition = _load(os.path.join(BRIEF, 'editions', f'{ed}.json')) or _load(os.path.join(BRIEF, 'locked', f'{ed}.json'))
    if not isinstance(edition, dict):
        return {'ok': False, 'why': f'판 파일 없음({ed})'}
    lp = os.path.join(LENS, f'{ed}.json')
    lens = _load(lp)
    if not isinstance(lens, dict):   # 오늘 밤 Lens가 아직 없으면 latest(전날 밤)를 오늘 판 기준으로 — 그 날짜 파일에도 pick을 적어 넘김 이력을 지킨다
        latest = _load(os.path.join(LENS, 'latest.json'))
        if not isinstance(latest, dict) or not latest.get('date'):
            return {'ok': False, 'why': 'Lens 파일 없음'}
        lens, lp = latest, os.path.join(LENS, f"{latest['date']}.json")
    prev = None
    d0 = dt.date.fromisoformat(ed)
    for i in range(1, 6):
        pp = _load(os.path.join(LENS, f'{(d0 - dt.timedelta(days=i)).isoformat()}.json'))
        if isinstance(pp, dict) and pp.get('pick') and pp['pick'].get('edition') != ed:   # 같은 판으로 고른 기록은 건너뜀
            prev = pp['pick']
            break
    show, rec = pick(lens, edition or {}, prev, ed)
    lens['show'], lens['pick'] = show, rec
    if not dry:
        if lp:
            _save(lp, lens)
        latest = _load(os.path.join(LENS, 'latest.json'))
        if isinstance(latest, dict) and latest.get('date') == lens.get('date'):
            _save(os.path.join(LENS, 'latest.json'), lens)
    return {'ok': True, 'ed': ed, 'show': show, 'skipped': [x['id'] for x in rec['skipped_overlap']], 'carry': [x['id'] for x in rec['carry']],
            'dropped': rec['dropped']}


def selftest():
    lens = {'date': '2026-12-09', 'theses': [
        {'id': 't1', 'name': '엔비디아 불신', 'claim': '엔비디아 회계 신뢰가 흔들렸다', 'strength': 90, 'status': 'up'},
        {'id': 't2', 'name': '전력망 병목', 'claim': '전력망 증설이 데이터센터를 늦춘다', 'strength': 72, 'status': 'same',
         'chain': [{'step': 'a', 'ev': [{'card': 'c1', 'src': '하나증권 · 전력'}, {'card': 'c2', 'src': '대신증권 · 망'}]}]},
        {'id': 't3', 'name': '고용 식음', 'claim': '고용이 식어도 인상은 간다', 'strength': 68, 'status': 'down'},
        {'id': 't4', 'name': 'OPEC 균열', 'claim': '유가 하방', 'strength': 66, 'status': 'same'},
        {'id': 't5', 'name': '돈줄 이동', 'claim': '사모 대출이 늘었다', 'strength': 66, 'status': 'up'},
        {'id': 't6', 'name': '셧다운 예산 공방', 'claim': '셧다운 예산 공방이 길어진다', 'strength': 80, 'status': 'new'}]}
    ed = {'edition': '2026-12-09', 'front': {'hot': [{'title': '엔비디아 서류 — 반도체 급락'}, {'title': '셧다운 시한 — 예산 공방'}], 'meaning': {'line': 'x'}}}
    show, rec = pick(lens, ed, None, '2026-12-09')
    assert show == ['t2', 't5'], (show, rec)
    assert {x['id'] for x in rec['skipped_overlap']} == {'t1', 't6'} and [c['id'] for c in rec['carry']] == ['t4', 't3'], rec
    assert lens['theses'][1]['about'] == '하나증권·대신증권 리포트 2편의 숫자 2개를 이어 세운 논리', lens['theses'][1]['about']
    # 넘겨 온 t4: 하루 뒤 가산으로 앞당겨짐, 사흘 뒤면 버림
    show2, rec2 = pick(json.loads(json.dumps(lens)), ed, rec, '2026-12-10')
    assert 't4' in show2, show2
    show3, rec3 = pick(json.loads(json.dumps(lens)), ed, {'carry': [{'id': 't3', 'since': '2026-12-07'}]}, '2026-12-10')
    assert 't3' not in show3 and rec3['dropped'] == ['t3'], rec3
    print('lens_pick selftest 통과 —', show, '넘김', [c['id'] for c in rec['carry']])


def main():
    a = sys.argv[1:]
    if a and a[0] == 'selftest':
        return selftest()
    ed = a[a.index('--ed') + 1] if '--ed' in a else None
    print(json.dumps(run(ed, '--dry' in a), ensure_ascii=False))


if __name__ == '__main__':
    main()
