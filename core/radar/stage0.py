#!/usr/bin/env python3
"""실적 레이더 0단계 정리 — 12/8에 빼기로 한 판정을 화면 자료에서 실제로 지운다(2026-12-15, 개편 계획 0단계).

석스님 12/15 22:03 "추천대로 일단 진행" — 계획서 https://claude.ai/artifact/JeqNXubX1thvfZA9MPgrBP 0단계.
v2/render.py가 화면을 그리기 직전에 strip(R)을 부른다 → v2_build·code_cards.patch_public 두 길 모두 거친다.
읽는 쪽(brief/desk.js·seokonomy week_pack·events.handoff)은 칸 이름을 그대로 두고 값만 비우므로 깨지지 않는다
(빈 label·read는 그쪽 화면이 알아서 숨김).

지우는 것
  1. 회사 판정 태그: verdict.tag·label(좋아짐·나빠짐·섞임) → None. verdict.line·why(사실 문장)는 남긴다.
  2. 주가 반응 해석 문구: reaction.read('기대 이미 반영' 등) → 뺌. 숫자(d1·d5·since)는 남긴다.
  3. 개수형 시즌 한 줄(season_line), 좋아짐·나빠짐 개수(counts.good·bad).
  4. 표본이 모자란 마디 온도: node_temp에서 발표 3곳 미만인 마디는 뺌(계획서 표본 규칙).
  5. 발표 뒤에 받은 컨센서스로 만든 '시장 예상 대비'(beat): 출처에 '발표 뒤'가 있거나 기준일이 콜 날짜보다 늦으면 뺌.
  6. 10-Q 칸의 판정 유지 사유(tenq.keep, 판정 낱말이 든 것).
  7. 신호(signal.verdict) 칸 — SIG가 화면 계산으로 다시 만들지 않게 verdict_none 표시.
"""
MIN_NODE = 3


def _late(beat, call_date):
    src = ' '.join(str(beat.get(k) or '') for k in ('src', 'cons_src'))
    for k in ('rev', 'eps'):
        src += ' ' + str((beat.get(k) or {}).get('src') or '')
    if '발표 뒤' in src:
        return True
    cd = str(beat.get('cons_date') or beat.get('cons_asof') or '')[:10]
    return bool(cd and call_date and cd > str(call_date)[:10])


def strip(R):
    """R(화면 자료)을 그 자리에서 고치고, 지운 개수를 돌려준다."""
    n = {'tag': 0, 'read': 0, 'beat_late': 0, 'node_small': 0}
    cos = R.get('companies') or {}
    for co in (cos.values() if isinstance(cos, dict) else cos):
        v = co.get('verdict')
        if isinstance(v, dict) and (v.get('tag') or v.get('label')):
            v['tag'] = None
            v['label'] = None
            n['tag'] += 1
        rx = co.get('reaction')
        if isinstance(rx, dict) and 'read' in rx:
            if rx.pop('read'):
                n['read'] += 1
        tq = co.get('tenq')
        if isinstance(tq, dict) and any(w in str(tq.get('keep') or '') for w in ('판정', '좋아짐', '나빠짐', '섞임')):
            tq.pop('keep')  # 10-Q 판정 유지·변경 사유 문장 — 판정 자체가 없어졌으므로
        b = co.get('beat')
        if isinstance(b, dict) and _late(b, co.get('call_date')):
            co.pop('beat')
            n['beat_late'] += 1
    if R.get('season_line'):
        R['season_line'] = ''
    c = R.get('counts')
    if isinstance(c, dict):
        c.pop('good', None)
        c.pop('bad', None)
    nt = R.get('node_temp')
    if isinstance(nt, dict):
        for k in [k for k, x in nt.items() if (x or {}).get('n', 0) < MIN_NODE]:
            nt.pop(k)
            n['node_small'] += 1
    R['stage0'] = '2026-12-15'
    return n


def leaks(R):
    """strip 뒤에도 남은 판정 칸(회사 판정 태그·라벨, 주가 반응 해석, 개수형 시즌 한 줄, 좋아짐·나빠짐 개수) — 비어야 정상.
    공개로 나가는 자료(화면 R·handoff·crosscheck)를 쓰기 직전에 부른다. items(묶음) 모양도 본다."""
    out = []
    cos = R.get('companies') if isinstance(R.get('companies'), (dict, list)) else R.get('items') or []
    for co in (cos.values() if isinstance(cos, dict) else cos):
        if not isinstance(co, dict):
            continue
        t = co.get('ticker') or co.get('t') or '?'
        v = co.get('verdict')
        if isinstance(v, dict) and (v.get('tag') or v.get('label')):
            out.append(f'{t}:판정 태그')
        if isinstance(co.get('reaction'), dict) and co['reaction'].get('read'):
            out.append(f'{t}:반응 해석')
        if co.get('label') in ('좋아짐', '나빠짐', '섞임'):
            out.append(f'{t}:판정 라벨')
    if R.get('season_line'):
        out.append('시즌 한 줄')
    c = R.get('counts')
    if isinstance(c, dict) and ('good' in c or 'bad' in c):
        out.append('좋아짐·나빠짐 개수')
    return out


if __name__ == '__main__':  # 시험: python3 core/radar/stage0.py radar/index.html  (읽기만, 고치지 않음)
    import json, sys
    s = open(sys.argv[1], encoding='utf-8').read()
    i = s.find('const R')
    R, _ = json.JSONDecoder().raw_decode(s[s.find('=', i) + 1:].lstrip())
    print(strip(R))
