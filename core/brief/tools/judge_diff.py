#!/usr/bin/env python3
"""총평이 기댄 기사 바뀜 찾기 — 07:40 합본 때 (GPT 검토 반영 결정 15번 '좁힌 안', 2026-12-13 석스님 07:15 확정).

편집장은 지금처럼 06:57에 시작해 그때 있는 기자 원고(D/hot-*.json)로 총평(meaning.why)을 쓴다. 07:40 기자 원고가 다 모이면
코드가 '총평이 기댄 기사'만 견준다 — ① 순위에서 빠졌나 ② 그 기사의 핵심 숫자 토큰이 바뀌었나 ③ 결론(meaning 마지막 문단·grid.one·dir)이 바뀌었나.
바뀐 것만 편집장이 07:50 안에 그 문장만 고친다. 발행 시각(08:30)은 그대로. 코드는 문장을 쓰지 않는다.

    python3 core/brief/tools/judge_diff.py snap --draft D --front H/front.json [--out D/judge-basis.json]
        # 편집장이 총평을 쓴 직후(늦어도 07:35). 기댄 기사 = front.meaning.basis(카드 id 목록, 쓰면 그것) → 없으면 총평에 그 기사 토큰·제목 낱말이
        #   나온 기사 → 그래도 없으면 1~3위. 그 기사들의 순위·토큰·결론 지문을 남김
    python3 core/brief/tools/judge_diff.py diff --basis D/judge-basis.json --front H/front.json [--out D/judge-diff.json]
        # 07:40 assemble 뒤. 끝 코드 0 = 바뀐 것 없음 · 2 = 편집장이 고칠 문장 있음(목록 출력)
    python3 core/brief/tools/judge_diff.py selftest
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys

TOK = re.compile(r'⟦[^⟧]*⟧|\{\{\s*series:[^}]*\}\}|\{\{\s*n\d+\s*\}\}')   # 쓰는 글 ⟦⟧·{{series:}} + 잠근 판 {{nN}}(두 번째 시각 6)
SENT = re.compile(r'(?<=[.?!다요])\s+|\n+')


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _h(s):
    return hashlib.sha256(str(s or '').strip().encode('utf-8')).hexdigest()[:12]


def _flat(x):
    if isinstance(x, str):
        return x
    if isinstance(x, list):
        return ' '.join(_flat(y) for y in x)
    if isinstance(x, dict):
        return ' '.join(_flat(v) for v in x.values())
    return ''


def hots_of(draft=None, front=None):
    """기자 원고(D/hot-*.json) 또는 대기판 front.hot → [hot dict]."""
    if front and (front.get('hot') or []):
        return [h for h in front['hot'] if isinstance(h, dict)]
    out = []
    for p in sorted(glob.glob(os.path.join(draft or '', 'hot-*.json'))):
        d = jload(p)
        if isinstance(d, dict):
            out.append(d.get('hot') if isinstance(d.get('hot'), dict) else d)
    return out


def toks(s):
    return sorted({re.sub(r'\s+', '', t) for t in TOK.findall(s or '')})


def key_of(h):
    return h.get('card') or ((h.get('cards') or [None])[0]) or f"rank:{h.get('rank')}"


def ids_of(h):
    """기사에 묶인 카드 id 전부(card + cards — 합친 기사의 두 번째 이후 카드도, 두 번째 시각 7)."""
    return [x for x in [h.get('card')] + list(h.get('cards') or []) if x] or [key_of(h)]


def index_by_id(hots):
    out = {}
    for h in hots:
        for i in ids_of(h):
            out.setdefault(str(i), h)
    return out


def conclusion(h):
    m = h.get('meaning')
    paras = [p for p in re.split(r'\n\s*\n', _flat(m)) if p.strip()] if m else []
    g = h.get('grid') if isinstance(h.get('grid'), dict) else {}
    return {'last': _h(paras[-1] if paras else ''), 'one': _h(g.get('one')), 'dir': g.get('dir'), 'stance': h.get('stance')}


def facts_of(h):
    g = h.get('grid') if isinstance(h.get('grid'), dict) else {}
    return {'rank': h.get('rank'), 'title': h.get('title') or '', 'tokens': toks(_flat([h.get('fact'), h.get('numrow'), h.get('meaning')])),
            'big': toks(_flat(g.get('big'))), 'numrow': toks(_flat(h.get('numrow'))), 'concl': conclusion(h)}


def _words(t):
    return [w for w in re.findall(r'[가-힣A-Za-z0-9&]{2,}', t or '') if len(w) >= 2]


def basis_keys(front, hots):
    m = (front or {}).get('meaning') or {}
    why = _flat(m.get('why'))
    if isinstance(m.get('basis'), list) and m['basis']:
        return [str(x) for x in m['basis']], 'meaning.basis'
    used = []
    wt = set(toks(why))
    for h in hots:
        ht = set(toks(_flat([h.get('fact'), h.get('numrow'), h.get('meaning')])))
        tw = [w for w in _words(h.get('title')) if len(w) >= 3][:4]
        if (ht & wt) or sum(1 for w in tw if w in why) >= 2:
            used.append(key_of(h))
    if used:
        return used, '총평 토큰·제목 낱말'
    return [key_of(h) for h in sorted(hots, key=lambda h: h.get('rank') or 99)[:3]], '1~3위(기댄 기사 못 찾음)'


def snap(draft, front):
    hots = hots_of(draft, None) or hots_of(None, front)
    keys, how = basis_keys(front, hots)
    by = index_by_id(hots)
    seen_art, keep = set(), []
    for k in keys:   # 같은 기사에 묶인 근거는 한 건
        h = by.get(str(k))
        if h is not None and id(h) in seen_art:
            continue
        if h is not None:
            seen_art.add(id(h))
        keep.append(str(k))
    keys = keep
    return {'how': how, 'why_hash': _h(_flat(((front or {}).get('meaning') or {}).get('why'))),
            'basis': {k: facts_of(by[k]) for k in keys if k in by}, 'missing_at_snap': [k for k in keys if k not in by]}


def diff(basis, front):
    hots = hots_of(None, front)
    by = index_by_id(hots)
    why = _flat(((front or {}).get('meaning') or {}).get('why'))
    sents = [s for s in SENT.split(why) if s.strip()]
    out = []
    for k, old in (basis.get('basis') or {}).items():
        h = by.get(k)
        ch = []
        if h is None:
            ch.append('순위에서 빠짐')
            new = None
        else:
            new = facts_of(h)
            gone = sorted(set(old['tokens']) - set(new['tokens']))
            add = sorted(set(new['tokens']) - set(old['tokens']))
            if gone or add:   # 양쪽 차이(두 번째 시각 6)
                ch.append('숫자 토큰 바뀜: ' + ' '.join(['−' + t for t in gone[:4]] + ['+' + t for t in add[:4]]))
            for f, name in (('big', '격자 큰 숫자'), ('numrow', '숫자 줄')):   # 같은 칸끼리(옛 토큰이 다른 줄에 남아도 잡음 — 제미나이 5)
                if old.get(f) is not None and old.get(f) != new.get(f):
                    ch.append(f'{name} 바뀜')
            for f, name in (('last', 'meaning 결론 문단'), ('one', '격자 한 문장'), ('dir', '방향(dir)'), ('stance', 'stance')):
                if old['concl'].get(f) != new['concl'].get(f) and old['concl'].get(f) not in (None, _h('')):
                    ch.append(f'결론 바뀜 — {name}')
            if (old.get('rank') or 99) <= 8 < (new.get('rank') or 99):
                ch.append(f"순위 {old.get('rank')}→{new.get('rank')}(격자 밖)")
        if not ch:
            continue
        toks = set(old['tokens'])
        tw = [w for w in _words(old['title']) if len(w) >= 3][:4]
        hit = [i for i, s in enumerate(sents) if (set(TOK.findall(s)) & toks) or sum(1 for w in tw if w in s) >= 2]
        out.append({'card': k, 'title': old['title'], 'was_rank': old.get('rank'), 'now_rank': (new or {}).get('rank'), 'changes': ch,
                    'sentences': [{'i': i, 't': sents[i][:160]} for i in hit]})
    for k in basis.get('missing_at_snap') or []:   # 두 번째 시각 4·7 — 합본에도 없으면 그것도 알림
        if k in by:
            out.append({'card': k, 'title': by[k].get('title'), 'changes': ['06:57 땐 원고 없던 기댄 기사 — 지금 도착'], 'sentences': []})
        else:
            out.append({'card': k, 'title': '', 'changes': ['기댄 근거 id가 합본에도 없음 — 근거 id 또는 그 문장 확인'], 'sentences': []})
    return out


def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    h1 = {'rank': 1, 'card': 'E1', 'title': '엔비디아 신고가 반도체 강세', 'fact': ['⟦px:NVDA|d1|pct1⟧ 올랐다', '나', '다'], 'meaning': '수요가 세다.\n\n강세는 이어진다.',
          'grid': {'one': '강세', 'dir': 'up'}}
    h2 = {'rank': 2, 'card': 'E2', 'title': '유가 급락 감산 불발', 'fact': ['⟦px:CL=F|d1|pct1⟧', '나', '다'], 'meaning': '공급이 넘친다.', 'grid': {'one': '약세', 'dir': 'down'}}
    h3 = {'rank': 3, 'card': 'E3', 'title': '소비 지표', 'fact': ['가'], 'meaning': '그대로.'}
    for i, h in enumerate((h1, h2, h3), 1):
        json.dump(h, open(os.path.join(d, f'hot-{i}.json'), 'w'), ensure_ascii=False)
    front = {'meaning': {'why': '엔비디아가 ⟦px:NVDA|d1|pct1⟧ 오르며 반도체 강세를 끌었다. 금리는 그대로다.'}}
    b = snap(d, front)
    assert list(b['basis']) == ['E1'] and b['how'] == '총평 토큰·제목 낱말', b
    # 07:40: E1 결론이 바뀜(meaning 마지막 문단·dir), E2는 그대로
    h1b = dict(h1, meaning='수요가 세다.\n\n강세는 꺾일 수 있다.', grid={'one': '강세', 'dir': 'mix'})
    df = diff(b, dict(front, hot=[h1b, h2, h3]))
    assert len(df) == 1 and df[0]['card'] == 'E1' and any('결론' in c for c in df[0]['changes']) and df[0]['sentences'][0]['i'] == 0, df
    # 기사가 빠지면
    df2 = diff(b, dict(front, hot=[h2, h3]))
    assert df2[0]['changes'] == ['순위에서 빠짐']
    # 안 바뀌면 빈 목록
    assert diff(b, dict(front, hot=[h1, h2, h3])) == []
    # meaning.basis를 쓰면 그것
    b2 = snap(d, {'meaning': {'why': 'x', 'basis': ['E2']}})
    assert list(b2['basis']) == ['E2'] and b2['how'] == 'meaning.basis'
    # {{nN}} 바뀜·숫자만 더해짐·합친 기사 두 번째 카드·없는 근거 id
    L1 = {'rank': 1, 'card': 'A', 'cards': ['A', 'B'], 'title': '가나다 라마바 사아자', 'fact': ['{{n1}} 올랐다'], 'meaning': '결론.', 'grid': {'big': '{{n1}}', 'dir': 'up', 'one': 'x'}}
    fr = {'meaning': {'why': '가나다 {{n1}} 오름.', 'basis': ['B', 'Z']}, 'hot': [L1]}
    b3 = snap(None, fr)
    assert list(b3['basis']) == ['B'] and b3['missing_at_snap'] == ['Z'], b3
    d3 = diff(b3, dict(fr, hot=[dict(L1, fact=['{{n1}} 올랐다', '{{n2}} 더'], grid={'big': '{{n2}}', 'dir': 'up', 'one': 'x'})]))
    assert any('숫자 토큰' in c for c in d3[0]['changes']) and any('큰 숫자' in c for c in d3[0]['changes']) and any('합본에도 없음' in c for c in d3[-1]['changes']), d3
    print('judge_diff selftest 통과 — 기댄 기사 찾기 · 빠짐 · 토큰·결론 바뀜 · 고칠 문장 번호')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['snap', 'diff', 'selftest'])
    ap.add_argument('--draft')
    ap.add_argument('--front')
    ap.add_argument('--basis')
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        selftest()
        return 0
    fr = jload(a.front, {}) if a.front else {}
    if isinstance(fr, dict) and 'front' in fr:
        fr = fr['front']
    rc = 0
    if a.cmd == 'snap':
        out = snap(a.draft, fr)
        print(f"기댄 기사 {len(out['basis'])}건({out['how']})", file=sys.stderr)
    else:
        b = jload(a.basis, {}) or {}
        ch = diff(b, fr)
        out = {'changed': ch, 'n': len(ch), '_설명': '바뀐 것만 편집장이 07:50 안에 그 문장(sentences i — meaning.why를 문장으로 나눈 번호)만 고침. 발행 08:30 그대로'}
        rc = 2 if ch else 0
        print(f'총평 기댄 기사 바뀜 {len(ch)}건' + ''.join(f"\n  · {x['card']} {x['title'][:30]} — {'; '.join(x['changes'])} · 문장 {[s['i'] for s in x['sentences']]}" for x in ch), file=sys.stderr)
    s = json.dumps(out, ensure_ascii=False, indent=1)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, 'w', encoding='utf-8').write(s + '\n')
    else:
        print(s)
    return rc


if __name__ == '__main__':
    sys.exit(main())
