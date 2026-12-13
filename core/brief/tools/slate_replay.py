#!/usr/bin/env python3
"""판마다 얼린 후보로 상위 3 그림자 재생 — 옛 순서·현행 점수순·실제 배치순 비교 (GPT 검토 결정 21번, 2026-12-13 B 실행기 ④).

얼림(brief_select.freeze, 12/15 판부터): core/brief/vault/slate/<판>.json 의 top3{old,new,used}·cands·picked.
12/15 전 판은 얼림 파일이 없어 core/brief/draft/<판>/slate.json 의 shadow{old,new,used}로 대신 읽는다(source 'slate-shadow').
갈래:
  old  = 옛 순서(12/14 판까지 규칙 — 축 밖 3건·다른 섹터 3개 + 점수순)
  new  = 현행 점수순(rank_score 순, 규칙 끼우기 전)
  used = 실제 배치순(slate가 낸 최종 순위 — 대장 업종·관심 업종·지수 자리 끼운 뒤)
  pub  = 참고 — 공개 판 핫이슈 1~3위(편집 진행이 합치고 옮긴 뒤, 꼭지마다 대표 카드 = cards[0], 덮은 카드 = cards 전부)

    python3 core/brief/tools/slate_replay.py arms --date D [--out F]                 # 한 판의 네 갈래 상위 3(라벨 없이 — 어디서나)
    LEDGER_DIR=… python3 core/brief/tools/slate_replay.py run --since 2026-12-15 [--until D] [--out-public core/brief/replay21.json]
        # 라벨 = L/digest/preempt.jsonl(brain-preempt 23:45와 같은 정의, SCORE_VER) — 거기 없는 카드는 importance.label로 같은 잣대(서버 맥락)
        # 갈래·창(y5·Y4·Y8)마다 포착(방향 무관 y)·적중(hit)·대기·라벨 없음, '먼저 잡음'(큰 사건 = 포착 1인 카드·실(thr)을 어느 갈래가 가장 이른 판 상위 3에 넣었나)
        # 줄별 기록 → L/digest/replay21.jsonl(비공개), 공개 요약 → 숫자만(카드·종목 이름 없음)
    python3 core/brief/tools/slate_replay.py selftest
판정 문장은 쓰지 않는다(숫자만). 1/10 월간 판정에서 전략실이 읽는다. 표준 라이브러리만.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
VAULT = os.path.join(HUB, 'core', 'brief', 'vault', 'slate')
DRAFT = os.path.join(HUB, 'core', 'brief', 'draft')
EDITIONS = os.path.join(HUB, 'core', 'brief', 'editions')
PUBLIC = os.path.join(HUB, 'core', 'brief', 'replay21.json')
ARMS = ('old', 'new', 'used', 'pub')
WINS = ('y5', 'Y4', 'Y8')
KST = dt.timezone(dt.timedelta(hours=9))


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def frozen(ed, vault=VAULT):
    """그 판의 첫 얼림 파일(05:40 원본 — 뒤에 더 남긴 <판>-HHMM.json은 다시 돌린 것)."""
    d = jload(os.path.join(vault, f'{ed}.json'))
    if isinstance(d, dict):
        return d
    more = sorted(glob.glob(os.path.join(vault, f'{ed}-*.json')))
    return jload(more[0]) if more else None


def arms(ed, vault=VAULT, draft=DRAFT, editions=EDITIONS):
    """→ {ed, source, top3{old,new,used,pub}, covers{pub: [[카드…]…]}, cands{id: 카드(얼림에 있으면)}}. 어느 갈래든 모르면 []."""
    fz = frozen(ed, vault)
    cands = {}
    if fz:
        src = 'vault'
        t3 = {k: list((fz.get('top3') or {}).get(k) or [])[:3] for k in ('old', 'new', 'used')}
        if not t3['used']:
            t3['used'] = [p.get('card') for p in sorted(fz.get('picked') or [], key=lambda p: p.get('rank') or 99) if p.get('card')][:3]
        for c in (fz.get('cands') or []) + (fz.get('recent') or []):
            if isinstance(c, dict) and c.get('event_id'):
                cands.setdefault(c['event_id'], c)
    else:
        sl = jload(os.path.join(draft, ed, 'slate.json'), {}) or {}
        sh = sl.get('shadow') or {}
        src = 'slate-shadow' if sh else ('slate-items' if sl.get('items') else None)
        t3 = {k: list(sh.get(k) or [])[:3] for k in ('old', 'new', 'used')}
        if not t3['used']:
            t3['used'] = [x.get('card') for x in sorted(sl.get('items') or [], key=lambda x: x.get('rank') or 99) if x.get('card')][:3]
    e = jload(os.path.join(editions, f'{ed}.json'), {}) or {}
    hot = sorted([h for h in (e.get('front') or {}).get('hot') or [] if isinstance(h, dict)], key=lambda h: h.get('rank') or 99)
    published = bool(e) and e.get('state') == 'published'
    cov = [list(h.get('cards') or []) for h in hot[:3]] if published else []   # 미발행·예행 판은 공개 갈래에 넣지 않음(두 번째 시각)
    t3['pub'] = [c[0] for c in cov if c]
    return {'ed': ed, 'source': src, 'published': published, 'top3': t3, 'covers': {'pub': cov}, 'cands': cands}


def eds_between(since, until, vault=VAULT, draft=DRAFT):
    have = set(os.path.basename(p)[:10] for p in glob.glob(os.path.join(vault, '????-??-??*.json')))
    have |= set(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(draft, '????-??-??', 'slate.json')))
    return sorted(d for d in have if since <= d <= until)


class InputError(Exception):
    pass


def load_labels(root, want=None, bad=None):
    """preempt.jsonl → {card: 줄}. want가 있으면 그 카드만(메모리). brain-preempt는 매번 통째로 다시 쓰고 카드마다 한 줄이라 같은 카드가 또 나오면 뒤 줄을 쓴다.
    파일이 없거나 못 읽으면 InputError(라벨 없는 요약으로 덮지 않게 — 두 번째 시각). 깨진 줄은 bad 목록에 셈."""
    out = {}
    if not root:
        return out
    p = os.path.join(root, 'digest', 'preempt.jsonl')
    try:
        fh = open(p, encoding='utf-8')
    except OSError as e:
        raise InputError(f'선점 채점 기록 못 읽음 {p}: {type(e).__name__}')
    with fh:
        for i, ln in enumerate(fh):
            try:
                r = json.loads(ln)
            except ValueError:
                if bad is not None:
                    bad.append(i + 1)
                continue
            if isinstance(r, dict) and r.get('card') and (want is None or r['card'] in want):
                out[r['card']] = r
    return out


_DAY = {}


def _card_from_day(root, ed, cid):
    if ed not in _DAY:   # 날짜마다 한 번만 읽음(두 번째 시각)
        m = {}
        for k in ('am', 'pm'):
            x = jload(os.path.join(root, 'digest', 'day', ed, f'{k}.json'))
            for c in (x.get('cards') if isinstance(x, dict) else x) or []:
                if isinstance(c, dict):
                    for key in (c.get('event_id'), c.get('id')):
                        if key:
                            m.setdefault(key, c)
        _DAY[ed] = m
    return _DAY[ed].get(cid)


def label_missing(root, until, need):
    """preempt.jsonl에 없는 갈래 카드 → importance.label(같은 정의). need = {card: (ed, 카드 또는 None)}. 서버 맥락이 없으면 빈 dict."""
    if not need or not root:
        return {}
    try:
        sys.path.insert(0, HERE)
        import importance as IM
        ctx = IM.server_ctx(until)
    except Exception as e:  # noqa: BLE001 — 서버 맥락이 안 열리면 실패로(공개 요약을 덮지 않음 — 두 번째 시각)
        raise InputError(f'서버 맥락 못 엶({type(e).__name__}) — 빠진 라벨 {len(need)}건')
    out = {}
    for cid, (ed, c) in need.items():
        c = c or _card_from_day(root, ed, cid)
        if not c:
            continue
        try:
            out[cid] = {'card': cid, 'label': IM.label(ctx, c, ed, until), 'src': 'replay', 'thr': c.get('thr')}
        except Exception as e:  # noqa: BLE001
            print(f'slate_replay: {cid} 라벨 실패 {type(e).__name__}', file=sys.stderr)
    return out


def _yh(rec, w):
    lb = (rec or {}).get('label') or {}
    y = lb.get(w)
    h = (lb.get('hit') or {}).get(w) if isinstance(lb.get('hit'), dict) else None
    return y, h


def _common(rows):
    """비교 갈래(old·new·used)가 모두 있는 판만 — 갈래끼리 같은 판·같은 표본으로 견줌(두 번째 시각). pub은 공개된 판에서만 따로."""
    return [r for r in rows if all(r['top3'].get(a) for a in ('old', 'new', 'used'))]


def score(rows, labels, thr_of=None):
    """rows → {'all': 갈래별 전체(운영 기록), 'common': 공통 판만(판정용), 'first': 카드·실 두 단위}. labels {card: preempt 줄}. thr_of {card: 실 이름}."""
    com = _common(rows)
    a_all, _ = _score_rows(rows, labels, thr_of)
    a_com, first = _score_rows(com, labels, thr_of)
    a_all['_eds'] = {a: sum(1 for r in rows if r['top3'].get(a)) for a in ARMS}
    a_com['_eds'] = {a: sum(1 for r in com if r['top3'].get(a)) for a in ARMS}
    return {'all': a_all, 'common': a_com, 'common_editions': len(com), 'first': _first_sum(first)}, first


def _first_sum(first):
    out = {}
    for unit in ('card', 'thr'):
        evs = [v for (kind, _), v in first.items() if kind == unit]
        wins = {a: 0 for a in ARMS}
        solo = {a: 0 for a in ARMS}
        for f in evs:
            m = min(f.values())
            best = [a for a, d in f.items() if d == m]
            for a in best:
                wins[a] += 1
            if len(best) == 1:
                solo[best[0]] += 1
        out[unit] = {'events': len(evs), 'earliest': wins, 'only_earliest': solo}
    out['card_no_thr'] = sum(1 for (kind, _), v in first.items() if kind == 'card_nothr')
    return out


def _score_rows(rows, labels, thr_of=None):
    thr_of = thr_of or {}
    tab = {a: {w: {'n': 0, 'cap': 0, 'hit': 0, 'wait': 0, 'nolabel': 0} for w in WINS} for a in ARMS}
    first = {}   # 큰 사건 키 → {갈래: 가장 이른 판}
    for r in rows:
        for a in ARMS:
            ids = list(r['top3'].get(a) or [])
            if a == 'pub':   # 공개 판은 꼭지가 덮은 카드 전부로 큰 사건을 잡았나 본다(대표 카드 하나로 세지 않음)
                ids_cover = [c for cs in r['covers'].get('pub') or [] for c in cs]
            else:
                ids_cover = ids
            for w in WINS:
                t = tab[a][w]
                for cid in ids:
                    t['n'] += 1
                    rec = labels.get(cid)
                    if rec is None:
                        t['nolabel'] += 1
                        continue
                    y, h = _yh(rec, w)
                    if y is None:
                        t['wait'] += 1
                        continue
                    t['cap'] += int(y == 1)
                    t['hit'] += int(h == 1)
            for cid in ids_cover:
                y, _ = _yh(labels.get(cid), 'Y4')
                if y is None:
                    y, _ = _yh(labels.get(cid), 'y5')
                if y != 1:
                    continue
                for key in [('card', cid)] + ([('thr', thr_of[cid])] if thr_of.get(cid) else [('card_nothr', cid)]):
                    f = first.setdefault(key, {})
                    if a not in f or r['ed'] < f[a]:
                        f[a] = r['ed']
    return tab, first


def run(since, until, root, out_public=PUBLIC, vault=VAULT, draft=DRAFT, editions=EDITIONS):
    eds = eds_between(since, until, vault, draft)
    rows = [arms(e, vault, draft, editions) for e in eds]
    want = {}
    for r in rows:
        for a in ARMS:
            ids = list(r['top3'].get(a) or []) + ([c for cs in r['covers'].get('pub') or [] for c in cs] if a == 'pub' else [])
            for cid in ids:
                if cid:
                    want.setdefault(cid, (r['ed'], r['cands'].get(cid)))
    bad = []
    labels = load_labels(root, set(want), bad)
    labels.update(label_missing(root, until, {k: v for k, v in want.items() if k not in labels}))
    thr_of = {cid: v['thr'][0] for cid, v in labels.items() if isinstance(v.get('thr'), list) and v['thr']}   # 보충 계산한 카드의 실
    for r in rows:
        for cid, c in r['cands'].items():
            t = c.get('thr')
            if isinstance(t, list) and t:
                thr_of[cid] = t[0]
    sm, first = score(rows, labels, thr_of)
    now = dt.datetime.now(KST).isoformat(timespec='minutes')
    pub = {'asof': until, 'at': now, 'since': since, 'editions': len(rows),
           'sources': {s: sum(1 for r in rows if r['source'] == s) for s in sorted({str(r['source']) for r in rows})},
           **sm, 'labels': {'want': len(want), 'preempt': sum(1 for v in labels.values() if v.get('src') != 'replay'),
                            'replay': sum(1 for v in labels.values() if v.get('src') == 'replay'), 'bad_lines': len(bad)},
           'thr_mapped': round(sum(1 for c in want if c in thr_of) / len(want), 3) if want else None,
           '_설명': '결정 21번 그림자 재생(slate_replay.py) — 갈래 old 옛 순서·new 현행 점수순·used 실제 배치순·pub 공개 판 1~3위. common=세 갈래가 모두 있는 판만(판정용)·all=전체(운영 기록), cap=포착(방향 무관)·hit=적중, first.card/thr=큰 사건(포착 1)을 가장 이른 판 상위 3에 넣은 횟수(카드·실 두 단위, card_no_thr=실 없는 큰 사건). 숫자만 — 카드·종목 이름 없음. 1/10 월간 판정용.'}
    if out_public:
        os.makedirs(os.path.dirname(os.path.abspath(out_public)), exist_ok=True)
        open(out_public, 'w', encoding='utf-8').write(json.dumps(pub, ensure_ascii=False, indent=1) + '\n')
    if root and os.path.isdir(os.path.join(root, 'digest')):
        with open(os.path.join(root, 'digest', 'replay21.jsonl'), 'w', encoding='utf-8') as f:
            for r in rows:
                f.write(json.dumps({'ed': r['ed'], 'source': r['source'], 'top3': r['top3'], 'covers': r['covers'],
                                    'label': {cid: {w: _yh(labels.get(cid), w) for w in WINS} for a in ARMS for cid in r['top3'].get(a) or []}},
                                   ensure_ascii=False) + '\n')
            f.write(json.dumps({'first': {f'{k}:{v}': d for (k, v), d in first.items()}}, ensure_ascii=False) + '\n')
    return pub


def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    va, dr, ed_ = (os.path.join(tmp, x) for x in ('vault', 'draft', 'editions'))
    for p in (va, dr, ed_):
        os.makedirs(p)
    # 12/12: 얼림 없음 → slate shadow / 12/15: 얼림 있음
    os.makedirs(os.path.join(dr, '2026-12-12'))
    json.dump({'items': [{'rank': 1, 'card': 'c1'}], 'shadow': {'old': ['o1', 'c1', 'o2', 'o3'], 'new': ['c1', 'c2', 'c3'], 'used': ['c1', 'c2', 'x9']}},
              open(os.path.join(dr, '2026-12-12', 'slate.json'), 'w'))
    json.dump({'ed': '2026-12-15', 'top3': {'old': ['o2', 'c4'], 'new': ['c4', 'c5', 'o2'], 'used': ['c4', 'c5', 'c6']},
               'cands': [{'event_id': 'o2', 'thr': ['t-big']}, {'event_id': 'c4', 'thr': ['t-big']}, {'event_id': 'c1', 'thr': ['t-c1']}],
               'picked': []}, open(os.path.join(va, '2026-12-15.json'), 'w'))
    json.dump({'state': 'published', 'front': {'hot': [{'rank': 2, 'cards': ['c2', 'o2']}, {'rank': 1, 'cards': ['c1']}, {'rank': 3, 'cards': ['x9']}]}},
              open(os.path.join(ed_, '2026-12-12.json'), 'w'))
    a12 = arms('2026-12-12', va, dr, ed_)
    assert a12['source'] == 'slate-shadow' and a12['top3']['old'] == ['o1', 'c1', 'o2'] and a12['top3']['pub'] == ['c1', 'c2', 'x9'], a12
    a15 = arms('2026-12-15', va, dr, ed_)
    assert a15['source'] == 'vault' and a15['top3']['used'] == ['c4', 'c5', 'c6'] and a15['top3']['pub'] == [] and 'c4' in a15['cands']
    assert eds_between('2026-12-01', '2026-12-31', va, dr) == ['2026-12-12', '2026-12-15']
    L = {'o2': {'label': {'y5': 1, 'Y4': 1, 'Y8': None, 'hit': {'y5': 1, 'Y4': 0}}},
         'c4': {'label': {'y5': 1, 'Y4': 1, 'Y8': None, 'hit': {'y5': 1, 'Y4': 1}}},
         'c1': {'label': {'y5': 0, 'Y4': 0, 'Y8': None, 'hit': {'y5': 0, 'Y4': 0}}},
         'c2': {'label': {'y5': None, 'Y4': None, 'Y8': None}}}
    thr = {'o2': 't-big', 'c4': 't-big', 'c1': 't-c1'}
    sm, first = score([a12, a15], L, thr)
    t = sm['all']
    assert t['old']['y5'] == {'n': 5, 'cap': 3, 'hit': 3, 'wait': 0, 'nolabel': 1}, t['old']['y5']
    assert t['new']['Y4']['cap'] == 2 and t['new']['Y4']['hit'] == 1 and t['used']['y5']['wait'] == 1, t
    # 큰 사건 실 t-big: old가 12/12에 o2로 먼저, pub도 12/12(o2를 덮음), new·used는 12/15
    assert first[('thr', 't-big')] == {'old': '2026-12-12', 'pub': '2026-12-12', 'new': '2026-12-15', 'used': '2026-12-15'}, first
    assert sm['first']['thr']['earliest'] == {'old': 1, 'new': 0, 'used': 0, 'pub': 1} and sm['first']['thr']['only_earliest']['old'] == 0
    assert sm['first']['card']['events'] == 2 and sm['common_editions'] == 2 and sm['all']['_eds']['pub'] == 1, sm
    # 실 없는 큰 사건도 카드 단위엔 남음
    sm2, _ = score([a12, a15], L, {'o2': 't-big'})
    assert sm2['first']['card']['events'] == 2 and sm2['first']['card_no_thr'] == 1, sm2['first']
    # 미발행 판은 pub 갈래 0
    json.dump({'state': 'draft', 'front': {'hot': [{'rank': 1, 'cards': ['c1']}]}}, open(os.path.join(ed_, '2026-12-15.json'), 'w'))
    assert arms('2026-12-15', va, dr, ed_)['top3']['pub'] == []
    # 장부가 있는데 preempt.jsonl이 없으면 실패(공개 요약을 덮지 않음)
    rt = os.path.join(tmp, 'ledger')
    os.makedirs(os.path.join(rt, 'digest'))
    try:
        run('2026-12-01', '2026-12-31', rt, os.path.join(tmp, 'pub2.json'), va, dr, ed_)
        raise AssertionError('preempt 없는데 통과')
    except InputError:
        assert not os.path.exists(os.path.join(tmp, 'pub2.json'))
    # 같은 카드 두 줄이면 뒤 줄, 깨진 줄은 셈
    open(os.path.join(rt, 'digest', 'preempt.jsonl'), 'w').write('{"card":"c1","label":{"Y4":null}}\n깨짐\n{"card":"c1","label":{"Y4":1}}\n')
    b = []
    assert load_labels(rt, {'c1'}, b)['c1']['label']['Y4'] == 1 and b == [2]
    pub = run('2026-12-01', '2026-12-31', None, os.path.join(tmp, 'pub.json'), va, dr, ed_)
    assert pub['editions'] == 2 and pub['sources'] == {'slate-shadow': 1, 'vault': 1} and 'c4' not in json.dumps(pub), pub
    print('slate_replay selftest 통과 — 얼림/slate shadow 갈래 · 포착·적중·대기·라벨 없음 · 실 단위 먼저 잡음 · 공개 요약에 카드 이름 없음')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['arms', 'run', 'selftest'])
    ap.add_argument('--date')
    ap.add_argument('--since', default='2026-12-15')
    ap.add_argument('--until')
    ap.add_argument('--out')
    ap.add_argument('--out-public', default=PUBLIC)
    a = ap.parse_args()
    if a.cmd == 'selftest':
        selftest()
        return 0
    if a.cmd == 'arms':
        if not a.date:
            print('--date 필요', file=sys.stderr)
            return 1
        r = arms(a.date)
        r = dict(r, cands=len(r['cands']))
        s = json.dumps(r, ensure_ascii=False, indent=1)
        if a.out:
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            open(a.out, 'w', encoding='utf-8').write(s + '\n')
        print(s)
        return 0
    root = os.environ.get('LEDGER_DIR')
    if not root:
        print('LEDGER_DIR가 없음 — 서버에서 돌린다(라벨이 비공개 장부에 있음)', file=sys.stderr)
        return 2
    until = a.until or dt.datetime.now(KST).strftime('%Y-%m-%d')
    try:
        pub = run(a.since, until, root, a.out_public)
    except InputError as e:
        print(f'입력 오류: {e} — 공개 요약은 그대로 둠', file=sys.stderr)
        return 1
    print(json.dumps({k: pub[k] for k in ('asof', 'editions', 'common_editions', 'sources', 'first')}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
