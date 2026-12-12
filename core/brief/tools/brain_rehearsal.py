#!/usr/bin/env python3
"""뇌 로직 리허설 — 새 순위 로직을 실제 지난 자료로 미리 돌려 오류를 잡는다 (일감 20261209-1735, 석스님 12/9 17:28).

실제 지면에는 아무것도 안 나간다: 장부(seoks-ledger)의 imp.json·slate·판 파일은 읽기만 하고, 계산은 메모리와 임시 폴더에서만.
결과(숫자·id·짧은 제목만)는 허브 core/brief/rehearsal/brain/<날짜>/ 에 — 보유·비중·카드 원문 전문·비공개 녹취는 쓰지 않는다.

날짜마다
  1) 되돌려 돌리기 — 그날 소화 카드(digest/day/<날짜>/am.json)를 새 로직(브리프 50:50·선점 구제·1~3위 조용한 선행 1건)과
     옛 로직에 넣어 그림자 판 둘 → slate.json·imp.json·rank.md(실제 판 core/brief/editions/<날짜>.json과 나란히).
     triage merge도 임시 폴더에서 새 tscore(조용한 20자리)·옛 tscore로 한 번씩.
  2) 검사 — brief_select.check·rules.run(겹침·섹터·conf)·checks.off_axis·건수 7~12·축 밖 3·칸 불변(새·옛 판 칸 이름·건수 같음)
     ·numfill 숫자 자리(판 카드가 카드 색인에 있어 ⟦card:…⟧ 토큰이 풀림).
  3) 새는 정보 — 맥락 자료(시세·보도·추정치·지난 카드)를 선정 시각(기본 판 날짜 06:00 KST)에서 잘라 다시 계산한 I와
     자르지 않은 맥락으로 계산한 I가 같은가(다르면 '버그' — 카드 id·항). 소급 채점(preempt --since)이 이 길을 쓴다.
  4) 결정성·경계 — 같은 입력 두 번 같은 순위, 카드 0·1·200장, 조용한 선행 후보 없는 날, 한 사건 몰린 날, KST/ET 경계.
  5) 비상 모의 — core/thesis/brain_metrics.py simulate가 있으면 불러 결과를 싣는다(없거나 실패하면 '미실행'과 까닭).
종합 <out>/요약.md + hq 편지 core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-리허설.md.
금요일(12/11) 실제 적용은 2·3·4·5가 모두 통과했을 때만 — 판정은 전략실(23:10).

    python3 core/brief/tools/brain_rehearsal.py run --ledger <seoks-ledger> --dates 2026-12-08,2026-12-09[,2026-12-10] --out core/brief/rehearsal/brain [--cut 06:00] [--no-letter]
    python3 core/brief/tools/brain_rehearsal.py selftest
표준 라이브러리만. 허브 저장소 뿌리에서 돈다.
"""
import argparse
import copy
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HUB, 'core', 'thesis'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
import brief_select as BS  # noqa: E402
import importance as IM  # noqa: E402
import rules  # noqa: E402
import imp_weights  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
EDITIONS = os.path.join(HUB, 'core', 'brief', 'editions')
TERMS = ('I', 'L', 'P', 'P_crowd', 'P_price', 'P_cons', 'X', 'N', 'Q', 'R', 'B', 'K', 'K_eff')
SEOK_DAY = '2026-12-05'   # 석코노미 30:70 한 번 — 12/5(토) 주 카드


def _load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _save(p, doc):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        if isinstance(doc, str):
            f.write(doc)
        else:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write('\n')


def _cards(doc):
    return BS._cards(doc)


def now_kst():
    return dt.datetime.now(KST)


# ── 선정 시각에서 자른 맥락 ──
def cut_time(date, hm='06:00'):
    h, m = (int(x) for x in hm.split(':'))
    return dt.datetime.combine(dt.date.fromisoformat(date), dt.time(h, m), KST)


def last_close(cut):
    """선정 시각에 이미 끝난 마지막 미국 마감 일봉 날짜 — 뉴욕 16:00 전이면 전날."""
    try:
        from zoneinfo import ZoneInfo
        ny = cut.astimezone(ZoneInfo('America/New_York'))
    except Exception:  # noqa: BLE001
        ny = cut.astimezone(dt.timezone(dt.timedelta(hours=-5)))
    d = ny.date() if ny.hour >= 16 else ny.date() - dt.timedelta(days=1)
    return d.isoformat()


def cut_ctx(base, cut):
    """base(IM.Ctx)의 자료 함수를 선정 시각에서 잘라 새 Ctx — 시세는 끝난 마감까지, 보도·지난 카드는 시각까지, 추정치·계열은 전날까지
    (yf-est는 07:20에 그날 줄을 쓰므로 판 날짜 줄은 선정 뒤)."""
    iso = cut.isoformat(timespec='minutes')
    lc = last_close(cut)
    cd = cut.date().isoformat()

    def closes(sym):
        return [(d, v) for d, v in (base._closes(sym) if base._closes else []) if str(d)[:10] <= lc]

    def news(syms, since, until):
        if not base._news:
            return None
        ev = base._news(syms, since, until)
        if ev is None:
            return None
        return [e for e in ev if not IM._after(e.get('known_at') or e.get('day'), iso)]

    def eps(sym):
        return [(d, v) for d, v in (base._eps(sym) if base._eps else []) if str(d)[:10] < cd]

    def series(sid):
        return [(d, v) for d, v in (base._series(sid) if base._series else []) if str(d)[:10] < cd]

    def history(day, days):
        return [c for c in (base._hist(day, days) if base._hist else []) if not IM._after(c.get('known_at') or c.get('made_at'), iso)]

    x = IM.Ctx(base.date, closes=closes, news=news if base._news else None, eps=eps, history=history, hot_thr=set(base.hot_thr), series=series)
    x.prior, x.src, x.lines, x.pinned = base.prior, base.src, base.lines, base.pinned   # 규칙 파일은 같은 판(자료만 자름)
    return x


def leak_test(full, cut, cards, cut_dt):
    """→ {checked, after_cut, bugs:[{card, terms:{항: [자른, 안 자른]}}]} — 선정 뒤 카드(known_at > 선정 시각)는 비교에서 빼고 수만 센다."""
    iso = cut_dt.isoformat(timespec='minutes')
    bugs, n, late = [], 0, []
    for c in cards:
        k = IM.card_key(c) if isinstance(c, dict) else None
        if not k:
            continue
        if IM._after(c.get('known_at') or c.get('made_at'), iso):
            late.append(k)
            continue
        a = IM.compute_one(cut, copy.deepcopy(c))
        b = IM.compute_one(full, copy.deepcopy(c))
        n += 1
        diff = {}
        for t in TERMS:
            va, vb = a.get(t), b.get(t)
            if (va is None) != (vb is None) or (va is not None and abs(float(va) - float(vb)) > 1e-6):
                diff[t] = [va, vb]
        if diff:
            bugs.append({'card': k, 'terms': diff})
    return {'checked': n, 'after_cut': len(late), 'after_cut_ids': late[:20], 'bugs': bugs, 'cut': iso, 'last_close': last_close(cut_dt)}


# ── 1) 되돌려 돌리기 ──
def day_inputs(ledger, date):
    am = _cards(_load(os.path.join(ledger, 'digest', 'day', date, 'am.json')))
    recent = [c for c in BS.recent_cards(ledger, date) if c not in am]
    led = _load(os.path.join(ledger, 'digest', 'threads', 'ledger.json'), {}) or {}
    return am, recent, led


def attach_cut_imp(ctx, cards, recent, ledger, date):
    """오늘 카드는 선정 시각 맥락으로 계산(메모리만), 지난 카드는 그날 imp.json을 읽어 붙이기만(장부는 고치지 않음)."""
    imp = IM.compute(ctx, cards)
    IM.attach(cards, imp)
    if recent and ledger:
        past = {}
        d0 = dt.date.fromisoformat(date)
        for i in range(1, 4):
            past.update(IM.load_day((d0 - dt.timedelta(days=i)).isoformat(), ledger))
        IM.attach(list(recent), past)
    return imp


def ids_of(doc):
    return [x.get('card') for x in doc['items'] if x.get('card')]


def short_title(c, ed_titles):
    k = c.get('event_id') or c.get('id')
    if k in ed_titles:
        return ed_titles[k][:40]
    if c.get('type', 'event') == 'event' and not c.get('taint'):
        t = str(c.get('claim') or c.get('title') or '')
        return t[:30] + ('…' if len(t) > 30 else '')
    return '(제목 생략 — id만)'


def edition_of(date):
    ed = _load(os.path.join(EDITIONS, f'{date}.json'), {}) or {}
    hot = ((ed.get('front') or {}).get('hot')) or []
    return hot


def ed_card_map(hot):
    """실제 판 항목 → 카드 id 묶음·제목(공개된 제목)."""
    out, titles = [], {}
    for h in hot:
        cs = rules._cards_of(h)
        out.append({'rank': h.get('rank'), 'title': h.get('title') or '', 'cards': cs})
        for c in cs:
            titles.setdefault(c, h.get('title') or '')
    return out, titles


def slot_public(s, cmap, ed_titles):
    c = cmap.get(s.get('card')) or {}
    imp = c.get('imp') or {}
    return {'rank': s.get('rank'), 'card': s.get('card'), 'title': short_title(c, ed_titles) if c else ('창문 메모' if not s.get('card') else ''),
            'why': s.get('why'), 'off_axis': s.get('off_axis'), 'sector': s.get('sector'), 'score': s.get('score'), 'impact': s.get('impact'),
            'rank_score': s.get('rank_score'), 'I': s.get('I'), 'L': imp.get('L'), 'P': imp.get('P'), 'K_eff': imp.get('K_eff'),
            'quiet': s.get('quiet'), 'quiet_loose': s.get('quiet_loose')}


def rank_md(date, new, old, ed_items, cmap, ed_titles):
    nid, oid = ids_of(new), ids_of(old)
    L = [f'# 뇌 로직 리허설 {date} — 새 순위(브리프 50:50·구제) 대 옛 순위 대 실제 판', '',
         '그림자 판이다(지면에 안 나감). 제목은 실제 판에 실린 제목 또는 사건 카드 앞 30자, 그 밖은 id만.', '',
         '| 순위 | 새 판 | 까닭 | I | 옛점수+파급력 | 옛 판 | 실제 판 |', '|---|---|---|---|---|---|---|']
    n = max(len(new['items']), len(old['items']), len(ed_items))
    for i in range(n):
        a = new['items'][i] if i < len(new['items']) else {}
        b = old['items'][i] if i < len(old['items']) else {}
        e = ed_items[i] if i < len(ed_items) else {}
        ta = short_title(cmap.get(a.get('card')) or {}, ed_titles) if a.get('card') else ('창문 메모' if a else '')
        tb = short_title(cmap.get(b.get('card')) or {}, ed_titles) if b.get('card') else ('창문 메모' if b else '')
        old_sc = (a.get('score') or 0) + (a.get('impact') or 0) if a.get('card') else ''
        L.append(f"| {i + 1} | {a.get('card') or ''} {ta} | {a.get('why') or ''} | {a.get('I') if a.get('I') is not None else '—'} | {old_sc} | "
                 f"{b.get('card') or ''} {tb} | {(e.get('title') or '')[:36]} |")
    same = [x for x in nid if x in oid]
    gone = [x for x in oid if x not in nid]
    came = [x for x in nid if x not in oid]
    ed_all = set().union(*[e['cards'] for e in ed_items]) if ed_items else set()
    L += ['', f'- 같은 것 {len(same)}: ' + ', '.join(same),
          f'- 빠진 것(옛 판에만) {len(gone)}: ' + ', '.join(gone),
          f'- 새로 들어온 것 {len(came)}: ' + ', '.join(came),
          f'- 실제 판 카드와 겹침: 새 판 {len([x for x in nid if x in ed_all])}/{len(nid)} · 옛 판 {len([x for x in oid if x in ed_all])}/{len(oid)}', '',
          '## 바뀐 자리 까닭(점수 칸별)', '', '| 카드 | 쪽 | 옛점수 | 파급력 | I | L | P | K_eff | 새 rank | 까닭 |', '|---|---|---|---|---|---|---|---|---|---|']
    for side, ids, doc in (('들어옴', came, new), ('빠짐', gone, old)):
        for k in ids:
            s = next((x for x in doc['items'] if x.get('card') == k), {})
            imp = (cmap.get(k) or {}).get('imp') or {}
            c = cmap.get(k) or {}
            L.append(f"| {k} | {side} | {c.get('score')} | {rules.impact(c) if c else ''} | {imp.get('I')} | {imp.get('L')} | {imp.get('P')} | "
                     f"{imp.get('K_eff')} | {BS.imp_weights.blend('brief', (c.get('score') or 0) + rules.impact(c), imp_weights.imp_of(c), fill=imp_weights.fill_of(cmap.values()), shadow=True) if c else ''} | {s.get('why') or ''} |")
    L += ['', '## 보정·구제 기록', '', '```', json.dumps(new.get('fixes'), ensure_ascii=False), '```', '']
    return '\n'.join(L)


def triage_run(ledger, date, tmp):
    """triage merge를 임시 폴더에서 새(조용한 20자리)·옛 tscore로 한 번씩 — 장부 triage 폴더는 읽기만."""
    import triage
    src = os.path.join(ledger, 'digest', 'day', date, 'triage')
    clean = os.path.join(ledger, 'digest', 'clean', f'{date}-am')
    if not glob.glob(os.path.join(src, 'cls*.tsv')):
        return {'ran': False, 'why': f'분류 파일 없음({os.path.relpath(src, ledger)})'}
    res = {}
    keep_app, keep_own = triage._applies, triage._owner
    try:
        triage._owner = lambda: None   # 끝난 장부에 쓰지 않음
        for mode in ('new', 'old'):
            out = os.path.join(tmp, f'triage-{mode}', 'triage')
            os.makedirs(out, exist_ok=True)
            for f in glob.glob(os.path.join(src, 'cls*.tsv')):
                shutil.copy(f, out)
            triage._applies = (lambda d: True) if mode == 'new' else (lambda d: False)
            st = triage.merge(date, ledger, clean, out, seed=0)
            m = _load(os.path.join(out, 'merged.json'), {}) or {}
            res[mode] = {'stats': st if isinstance(st, dict) else (m.get('stats') or {}), 'topics': [t.get('topic') for t in m.get('topics') or []]}
    finally:
        triage._applies, triage._owner = keep_app, keep_own
    a, b = res['new']['topics'], res['old']['topics']
    return {'ran': True, 'new': {k: res['new']['stats'].get(k) for k in ('tscore', 'topics', 'quiet_in_judge', 'judge_chars', 'recall_lines')},
            'old': {k: res['old']['stats'].get(k) for k in ('tscore', 'topics', 'quiet_in_judge', 'judge_chars')},
            'same_topics': len(set(a) & set(b)), 'only_new': len(set(a) - set(b)), 'only_old': len(set(b) - set(a)),
            'count_same': len(a) == len(b) or (len(a) <= triage.TOPIC_MAX and len(b) <= triage.TOPIC_MAX)}


def seokonomy_rank(ledger, ctx_for, day=SEOK_DAY, top=10):
    """석코노미 30:70 한 번 — 그 주(일~토) 소화 카드, 저장된 imp를 붙이고 없는 카드는 그날 선정 시각 맥락으로(메모리만)."""
    d1 = dt.date.fromisoformat(day)
    days = [(d1 - dt.timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    cards = []
    for d in days:
        cs = _cards(_load(os.path.join(ledger, 'digest', 'day', d, 'am.json'))) + _cards(_load(os.path.join(ledger, 'digest', 'day', d, 'pm.json')))
        stored = IM.load_day(d, ledger)
        IM.attach(cs, stored)
        miss = [c for c in cs if isinstance(c, dict) and not c.get('imp') and IM.card_key(c)]
        if miss and ctx_for and len(miss) <= 400:
            try:
                IM.attach(miss, IM.compute(ctx_for(d), miss))
            except Exception as e:  # noqa: BLE001
                print(f'석코노미 {d} 계산 실패: {e}', file=sys.stderr)
        cards += [c for c in cs if isinstance(c, dict) and c.get('event_id') and c.get('type', 'event') in ('event', 'report')]
    seen, uniq = set(), []
    for c in cards:
        if c['event_id'] not in seen:
            seen.add(c['event_id'])
            uniq.append(c)
    old = lambda c: (c.get('score') or 0) + rules.impact(c)
    fill = imp_weights.fill_of(uniq)   # I 없는 카드는 그 주 중앙값(12/10 검수 1 — week.py rank_shadow와 같게)
    new = lambda c: imp_weights.blend('seokonomy', old(c), imp_weights.imp_of(c), date=None, fill=fill, shadow=True)
    a = [c['event_id'] for c in sorted(uniq, key=lambda c: (-new(c), c['event_id']))][:top]
    b = [c['event_id'] for c in sorted(uniq, key=lambda c: (-old(c), c['event_id']))][:top]
    w = imp_weights.load('seokonomy')
    return {'week': [days[0], days[-1]], 'cards': len(uniq), 'scored': sum(1 for c in uniq if imp_weights.imp_of(c) is not None),
            'weights': {'impact': w['impact'], 'preempt': w['preempt']}, 'new_top': a, 'old_top': b, 'same': len(set(a) & set(b))}


# ── 2) 검사 ──
def front_of(slate):
    hot = []
    for s in slate['items']:
        hot.append({'rank': s.get('rank'), 'title': s.get('title') or '', 'axis': s.get('axis') or [], 'off_axis': s.get('off_axis'),
                    'window': s.get('window'), 'thr': s.get('thr'), 'conf': s.get('conf') if s.get('card') else 70,
                    'cards': [s['card']] if s.get('card') else [], 'lead': s.get('lead'), 'sector': s.get('sector')})
    return {'hot': hot}


def checks_on(new, old, cards, need_off):
    import checks as CK
    import numfill
    fails, notes = [], []
    ok, msgs = BS.check(new, need_off)
    fails += [f'select.check: {m}' for m in msgs]
    if not BS.N_MIN <= len(new['items']) <= BS.N_MAX:
        fails.append(f'건수 {len(new["items"])}(7~12)')
    if new.get('off_n', 0) < need_off:
        fails.append(f'축 밖 {new.get("off_n")} < {need_off}')
    if len(new['items']) != len(old['items']):
        fails.append(f'칸 불변: 새 {len(new["items"])}건 ≠ 옛 {len(old["items"])}건')
    ka = {k for s in new['items'] for k in s if s.get('card')} - {'recall', 'merge_with', 'merge_strong', 'next_check'}
    kb = {k for s in old['items'] for k in s if s.get('card')} - {'recall', 'merge_with', 'merge_strong', 'next_check'}
    if ka != kb:
        fails.append(f'칸 불변: 칸 이름 다름 {sorted(ka ^ kb)}')
    front = front_of(new)
    r = rules.run(front, None)
    # 제목 주인공 겹침은 선정 단계에선 '합칠 후보'(편집이 한 기사로 합침 — select.check와 같은 기준) → 새·옛 수만 비교해 적는다
    ov_new = len(rules.overlap_check(front['hot'])[0])
    ov_old = len(rules.overlap_check(front_of(old)['hot'])[0])
    notes.append(f'합칠 후보(제목 주인공 겹침) 새 {ov_new} · 옛 {ov_old}')
    ov_msgs = {m for _, m in rules.overlap_check(front['hot'])[0]}
    fails += [f'rules: {w} {m}' for w, m in r['fail'] if m not in ov_msgs and 'conf' not in str(m)]
    notes += [f'rules(고칠 것): {w} {m}' for w, m in r['fix']]
    n_off, ok_off = CK.off_axis(front, need_off)
    if not ok_off:
        fails.append(f'checks.off_axis {n_off} < {need_off}')
    idx = numfill.card_index(cards)
    for s in new['items']:
        if not s.get('card'):
            continue
        c = idx.get(s['card'])
        if not c:
            fails.append(f'numfill: 판 카드 {s["card"]}가 카드 색인에 없음(⟦card:…⟧ 안 풀림)')
            continue
        nums = c.get('nums') or []
        if nums:
            v, err = numfill.resolve_card(f'card:{s["card"]}#1', idx)
            if err:
                fails.append(f'numfill: {s["card"]}#1 {err}')
    top3q = any(s.get('quiet') or s.get('quiet_loose') for s in new['items'][:3])
    notes.append(f'1~3위 조용한 선행 {"있음" if top3q else "없음(후보 없음이면 정상)"}')
    return {'ok': not fails, 'fails': fails, 'notes': notes}


# ── 4) 결정성·경계(가짜 입력) ──
def fake_card(i, sym='AAA', thr='t-x', axis=('ai',), score=60, L=0.3, P=0.3, I=40.0, stance='bull', known='2026-12-09T05:00+09:00', typ='event'):
    return {'event_id': f'cl:fake:{i}', 'id': f'cl:fake:{i}', 'type': typ, 'claim': f'가짜 카드 {i} {sym} 주장', 'syms': [sym], 'thr': [thr],
            'axis': list(axis), 'score': score, 'conf': 80, 'stance': stance, 'known_at': known, 'src_key': f'news:{i % 7}',
            'nums': [{'v': i, 'u': '%', 'date': '2026-12-08'}], 'imp': {'I': I, 'L': L, 'P': P, 'K_eff': 0.2}}


def pool(n, seed=0, quiet=True, one_event=False):
    import random
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        off = i % 3 == 0
        axis = () if off else (('ai',), ('semi',), ('cyber',))[i % 3]
        sym = 'ONE' if one_event else ['NVDA', 'MU', 'AMD', 'XOM', 'LLY', 'JPM', 'TSLA', 'CRWD', 'AVGO', 'WMT'][i % 10]
        thr = 'one-event' if one_event else (f'win-{BS.WINDOWS[i % 8]}' if off else f't-{i % 6}')
        q = quiet and i % 11 == 5
        out.append(fake_card(i, sym=sym, thr=thr, axis=axis, score=rnd.randint(30, 90), L=0.8 if q else 0.3, P=0.8 if q else 0.3,
                             I=round(rnd.uniform(75, 90) if q else rnd.uniform(10, 65), 1)))
        if off:
            out[-1]['window'] = BS.WINDOWS[i % 8]
    return out


def boundary_tests(date='2026-12-11'):
    res = []

    def run(name, fn):
        try:
            ok, why = fn()
        except Exception as e:  # noqa: BLE001
            ok, why = False, f'오류 {type(e).__name__}: {e}'
        res.append({'test': name, 'ok': bool(ok), 'why': why})

    def det():
        a = BS.slate(copy.deepcopy(pool(60, 1)), date, 3, mode='new')
        b = BS.slate(copy.deepcopy(pool(60, 1)), date, 3, mode='new')
        return ids_of(a) == ids_of(b) and a['shadow'] == b['shadow'], '같은 입력 두 번 같은 순위·그림자'

    def size(n):
        def f():
            s = BS.slate(copy.deepcopy(pool(n, 2)), date, 3, mode='new')
            ids = ids_of(s)
            ok = BS.N_MIN <= len(s['items']) <= BS.N_MAX and len(ids) == len(set(ids))
            return ok, f'카드 {n}장 → {len(s["items"])}건·축 밖 {s["off_n"]}'
        return f

    def no_quiet():
        s = BS.slate(copy.deepcopy(pool(40, 3, quiet=False)), date, 3, mode='new')
        q = [x for x in s['items'] if x.get('quiet') or x.get('quiet_loose')]
        return BS.N_MIN <= len(s['items']) <= BS.N_MAX and not q, f'조용한 후보 없는 날 → {len(s["items"])}건, 억지 구제 {len(q)}건'

    def one_event():
        s = BS.slate(copy.deepcopy(pool(30, 4, one_event=True)), date, 3, mode='new')
        strong = [g for g in s['merge'] if g.get('strong')]
        n_one = sum(1 for x in s['items'] if 'ONE' in (x.get('syms') or []))
        return BS.N_MIN <= len(s['items']) <= BS.N_MAX and (n_one <= len(s['items']) // 2 or strong), \
            f'한 사건 몰림 → {n_one}/{len(s["items"])}자리, 합칠 후보 묶음 {len(strong)}(편집이 합침)'

    def tz():
        a = IM.eff_date('2026-12-09T05:59+09:00')   # 뉴욕 12/8 15:59 → 12/8 마감
        b = IM.eff_date('2026-12-09T06:01+09:00')   # 뉴욕 12/8 16:01 → 다음 거래일
        c = IM.eff_date('2026-12-08T21:30:00Z')     # UTC 표기 = 뉴욕 16:30
        lc1 = last_close(cut_time('2026-12-09', '05:59'))
        lc2 = last_close(cut_time('2026-12-09', '06:00'))
        ok = (str(a), str(b), str(c), lc1, lc2) == ('2026-12-08', '2026-12-09', '2026-12-09', '2026-12-07', '2026-12-08')
        return ok, f'eff_date 05:59→{a}·06:01→{b}·21:30Z→{c} / 끝난 마감 05:59→{lc1}·06:00→{lc2}'

    run('결정성', det)
    for n in (0, 1, 200):
        run(f'카드 {n}장', size(n))
    run('조용한 선행 후보 없음', no_quiet)
    run('한 사건 몰림', one_event)
    run('KST/ET 경계', tz)
    return res


# ── 5) 비상 모의 ──
def emergency_sim():
    p = os.path.join(HUB, 'core', 'thesis', 'brain_metrics.py')
    if not os.path.exists(p):
        return {'ran': False, 'why': 'core/thesis/brain_metrics.py 없음'}
    try:
        r = subprocess.run([sys.executable, p, 'simulate'], cwd=HUB, capture_output=True, text=True, timeout=300)
    except Exception as e:  # noqa: BLE001
        return {'ran': False, 'why': f'실행 실패 {e}'}
    out = (r.stdout or '').strip()
    doc = None
    for cand in (out, out.splitlines()[-1] if out else ''):
        try:
            doc = json.loads(cand)
            break
        except ValueError:
            continue
    return {'ran': True, 'rc': r.returncode, 'ok': r.returncode == 0, 'result': doc if doc is not None else out[-1500:],
            'err': (r.stderr or '')[-600:] if r.returncode else ''}


# ── 하루 ──
def run_day(ledger, date, out, cut_hm='06:00', ctx_for=None):
    """ctx_for(date) → 운영이 그날 점수에 쓰는 맥락(Ctx). 기본은 importance.sel_ctx(선정 시각에서 자른 운영 경로) —
    3 '새는 정보'는 이 운영 맥락과 리허설이 따로 자른 맥락을 견준다(12/9 1차: 자르지 않은 server_ctx를 쓰던 소급 계산이 X를 새게 함 → 운영을 sel_ctx로 고침)."""
    ctx_for = ctx_for or getattr(IM, 'sel_ctx', None) or IM.server_ctx
    rep = {'date': date, 'steps': {}}
    am, recent, led = day_inputs(ledger, date)
    if not am:
        rep['steps']['1'] = {'ok': False, 'why': f'소화 카드 없음(digest/day/{date}/am.json)'}
        return rep
    cut_dt = cut_time(date, cut_hm)
    full = ctx_for(date)
    cut = cut_ctx(full, cut_dt)
    need_off = BS.min_off(date)   # 판 날짜별(rules_by_date.json) — 실전 slate와 같은 값
    # 1) 되돌려 돌리기
    cards = copy.deepcopy(am)
    rc = copy.deepcopy(recent)
    imp = attach_cut_imp(cut, cards, rc, ledger, date)
    new = BS.slate(cards, date, need_off, rc, led, mode='new')
    old = BS.slate(cards, date, need_off, rc, led, mode='old')
    hot = edition_of(date)
    ed_items, ed_titles = ed_card_map(hot)
    cmap = {c.get('event_id'): c for c in cards + rc if isinstance(c, dict) and c.get('event_id')}
    d = os.path.join(out, date)
    _save(os.path.join(d, 'slate.json'), {'date': date, 'mode': '새 로직 그림자(브리프 50:50·구제·1~3위 조용한 선행)', 'cut': cut_dt.isoformat(timespec='minutes'),
                                         'new': [slot_public(s, cmap, ed_titles) for s in new['items']],
                                         'old': [slot_public(s, cmap, ed_titles) for s in old['items']],
                                         'fixes': new.get('fixes'), 'shadow': {k: v for k, v in (new.get('shadow') or {}).items() if k != 'used'},
                                         'edition': [{'rank': e['rank'], 'title': e['title'][:60], 'cards': sorted(e['cards'])} for e in ed_items]})
    keep = ('I', 'L', 'L_type', 'P', 'P_crowd', 'P_price', 'P_cons', 'X', 'N', 'Q', 'R', 'B', 'K', 'K_eff', 'roots', 'miss', 'flags', 'ver', 'err')
    _save(os.path.join(d, 'imp.json'), {'date': date, 'cut': cut_dt.isoformat(timespec='minutes'), 'cards': {k: {x: v.get(x) for x in keep if x in v} for k, v in imp.items()}})
    _save(os.path.join(d, 'rank.md'), rank_md(date, new, old, ed_items, cmap, ed_titles))
    stored = IM.load_day(date, ledger)
    st_diff = sum(1 for k, v in imp.items() if k in stored and v.get('I') is not None and stored[k].get('I') is not None and abs(v['I'] - stored[k]['I']) > 0.05)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            tri = triage_run(ledger, date, tmp)
        except Exception as e:  # noqa: BLE001
            tri = {'ran': False, 'why': f'오류 {type(e).__name__}: {e}'}
    rep['steps']['1'] = {'ok': True, 'cards': len(cards), 'scored': sum(1 for v in imp.values() if v.get('I') is not None),
                         'new_n': len(new['items']), 'old_n': len(old['items']), 'same': len(set(ids_of(new)) & set(ids_of(old))),
                         'stored_imp': len(stored), 'stored_diff': st_diff, 'triage': tri}
    # 2) 검사
    rep['steps']['2'] = checks_on(new, old, cards + rc, need_off)
    # 3) 새는 정보
    lk = leak_test(full, cut, am, cut_dt)
    rep['steps']['3'] = {'ok': not lk['bugs'], **{k: v for k, v in lk.items() if k != 'bugs'}, 'bugs': lk['bugs'][:30], 'bug_n': len(lk['bugs'])}
    # 4) 결정성(실제 자료로 한 번 더)
    cards2 = copy.deepcopy(am)
    rc2 = copy.deepcopy(recent)
    attach_cut_imp(cut, cards2, rc2, ledger, date)
    new2 = BS.slate(cards2, date, need_off, rc2, led, mode='new')
    rep['steps']['4real'] = {'ok': ids_of(new) == ids_of(new2), 'why': '실제 자료 두 번 같은 순위'}
    return rep


def summary_md(reps, bt, em, seok, dates):
    ok = lambda b: '통과' if b else '실패'
    L = ['# 뇌 로직 리허설 요약', '', f'- 돈 시각: {now_kst().isoformat(timespec="minutes")} · 판 날짜: {", ".join(dates)}',
         '- 실제 지면엔 아무것도 안 나감. 그림자 판·검사 결과만.', '',
         '| 날짜 | 1 되돌려 돌리기 | 2 검사 | 3 새는 정보 | 4 결정성(실자료) | 새·옛 같은 카드 | 카드·I 계산 |', '|---|---|---|---|---|---|---|']
    for r in reps:
        s = r['steps']
        s1 = s.get('1', {})
        L.append(f"| {r['date']} | {ok(s1.get('ok'))}{'' if s1.get('ok') else ' — ' + str(s1.get('why'))} | "
                 f"{ok((s.get('2') or {}).get('ok')) if '2' in s else '—'} | "
                 f"{(ok(s['3']['ok']) + ' (버그 ' + str(s['3']['bug_n']) + '/' + str(s['3']['checked']) + ')') if '3' in s else '—'} | "
                 f"{ok((s.get('4real') or {}).get('ok')) if '4real' in s else '—'} | {s1.get('same', '—')}/{s1.get('new_n', '—')} | "
                 f"{s1.get('cards', '—')}·{s1.get('scored', '—')} |")
    L += ['', '## 2 검사 실패', '']
    for r in reps:
        for f in (r['steps'].get('2') or {}).get('fails') or []:
            L.append(f"- {r['date']}: {f}")
    L += ['', '## 3 새는 정보(다르면 버그 — 카드·항 [자른 값, 안 자른 값])', '']
    for r in reps:
        for b in (r['steps'].get('3') or {}).get('bugs') or []:
            L.append(f"- {r['date']} {b['card']}: " + ', '.join(f'{k} {v[0]}→{v[1]}' for k, v in b['terms'].items()))
    L += ['', '## 4 결정성·경계(가짜 입력)', '', '| 시험 | 결과 | 내용 |', '|---|---|---|']
    L += [f"| {t['test']} | {ok(t['ok'])} | {t['why']} |" for t in bt]
    L += ['', '## 5 비상 모의', '', '```', json.dumps(em, ensure_ascii=False, indent=1)[:3000], '```', '',
          f"## 석코노미 30:70 한 번({'~'.join((seok.get('week') or [SEOK_DAY])[-1:])} 주)", '', '```', json.dumps(seok, ensure_ascii=False, indent=1)[:2000], '```', '',
          '## triage(새 조용한 20자리 대 옛 tscore)', '']
    for r in reps:
        L.append(f"- {r['date']}: {json.dumps(((r['steps'].get('1') or {}).get('triage')), ensure_ascii=False)}")
    p2 = all((r['steps'].get('1') or {}).get('ok') and (r['steps'].get('2') or {}).get('ok') for r in reps)
    p3 = all((r['steps'].get('3') or {}).get('ok') for r in reps)
    p4 = all(t['ok'] for t in bt) and all((r['steps'].get('4real') or {}).get('ok') for r in reps)
    p5 = bool(em.get('ran') and em.get('ok'))
    verdict = {'2': p2, '3': p3, '4': p4, '5': p5}
    L += ['', f"**금요일 적용 조건** — 2 검사 {ok(p2)} · 3 새는 정보 {ok(p3)} · 4 결정성·경계 {ok(p4)} · 5 비상 모의 {ok(p5) if em.get('ran') else '미실행'}"
          f" → {'모두 통과(전략실 23:10 판정)' if all(verdict.values()) else '남은 것 있음 — 금요일은 옛 순서·새 순위는 그림자(전략실 판정)'}", '']
    return '\n'.join(L), verdict


def letter(reps, verdict, out, dates):
    t = now_kst()
    name = f'{t.strftime("%Y%m%d-%H%M")}-b-리허설.md'
    fails = []
    for r in reps:
        s = r['steps']
        if not (s.get('1') or {}).get('ok'):
            fails.append(f"{r['date']} 1: {(s.get('1') or {}).get('why')}")
        fails += [f"{r['date']} 2: {f}" for f in ((s.get('2') or {}).get('fails') or [])[:5]]
        if s.get('3') and not s['3']['ok']:
            fails.append(f"{r['date']} 3: 새는 정보 {s['3']['bug_n']}장 — 첫 카드 {s['3']['bugs'][0]['card']} 항 {sorted(s['3']['bugs'][0]['terms'])}")
    body = [f'# B 결과: 뇌 로직 리허설 {", ".join(dates)}', '', '- 보낸 곳: b', '- 받는 곳: hq', '- 급함: 즉시', '- 종류: 결과', '',
            '## 한 일', f'- `core/brief/tools/brain_rehearsal.py run` — 판 {len(reps)}개를 새 로직(브리프 50:50·구제·1~3위 조용한 선행)으로 되돌려 돌리고 검사·새는 정보·결정성·경계·비상 모의.',
            f"- 금요일 적용 조건: 2 {'통과' if verdict['2'] else '실패'} · 3 {'통과' if verdict['3'] else '실패'} · 4 {'통과' if verdict['4'] else '실패'} · 5 {'통과' if verdict['5'] else '실패·미실행'}", '',
            '## 파일', f'- `{os.path.relpath(out, HUB)}/요약.md` · 날짜별 `slate.json`·`imp.json`·`rank.md`', '',
            '## 막힌 것과 대안']
    body += [f'- {f}' for f in fails[:15]] or ['- 없음']
    if fails:
        body.append('- 대안: 실패 항은 B가 오늘 밤 안에 고치고 리허설을 다시 돌린다(`run` 같은 명령). 못 고치면 금요일은 옛 순서·새 순위는 그림자로.')
    p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', name)
    _save(p, '\n'.join(body) + '\n')
    return p


def cmd_run(a):
    dates = [d.strip() for d in a.dates.split(',') if d.strip()]
    ledger = a.ledger
    if not ledger or not os.path.isdir(ledger):
        print(f'장부 폴더 없음: {ledger}', file=sys.stderr)
        return 2
    os.environ.setdefault('LEDGER_DIR', ledger)
    out = os.path.abspath(a.out)
    reps = []
    for d in dates:
        try:
            reps.append(run_day(ledger, d, out, a.cut))
        except Exception as e:  # noqa: BLE001
            import traceback
            reps.append({'date': d, 'steps': {'1': {'ok': False, 'why': f'오류 {type(e).__name__}: {e}'}}, 'trace': traceback.format_exc()[-1500:]})
        print(f'{d}: ' + json.dumps({k: v.get('ok') for k, v in reps[-1]['steps'].items()}, ensure_ascii=False), file=sys.stderr)
    bt = boundary_tests()
    em = emergency_sim()
    try:
        def ctx_cut(day):
            return cut_ctx(IM.server_ctx(day), cut_time(day, a.cut))
        seok = seokonomy_rank(ledger, ctx_cut)
        if not seok.get('cards') and dates and max(dates) > SEOK_DAY:   # 12/9 1차·1b: 12/5 주 소화 카드 0장(장부에 그 주 digest/day 없음) → 마지막 판까지 7일로
            alt = seokonomy_rank(ledger, ctx_cut, day=max(dates))
            alt['fallback'] = f'{SEOK_DAY} 주 카드 0장 → {max(dates)}까지 7일로 대신'
            seok = alt
    except Exception as e:  # noqa: BLE001
        seok = {'ran': False, 'why': f'오류 {type(e).__name__}: {e}'}
    md, verdict = summary_md(reps, bt, em, seok, dates)
    _save(os.path.join(out, '요약.md'), md)
    _save(os.path.join(out, 'result.json'), {'at': now_kst().isoformat(timespec='minutes'), 'dates': dates, 'verdict': verdict, 'days': reps,
                                             'boundary': bt, 'emergency': em, 'seokonomy': seok})
    if not a.no_letter:
        print('편지:', letter(reps, verdict, out, dates))
    print(json.dumps({'verdict': verdict, 'out': os.path.relpath(out, HUB)}, ensure_ascii=False))
    return 0


# ── 시험 ──
def fake_ctx_for(seed_date):
    """가짜 맥락 — 선정 뒤 값(12/9 마감·12/9 보도·12/9 추정치)도 들어 있어 잘라 내는지 본다."""
    days = []
    d = dt.date(2026, 7, 1)
    while d <= dt.date(2026, 12, 12):
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    import math

    def closes(sym):
        base = 100 + (sum(map(ord, sym)) % 50)
        return [(x, base * (1 + 0.002 * math.sin(i * (1 + len(sym) % 3))) * (1.08 if x >= '2026-12-09' and sym == 'NVDA' else 1)) for i, x in enumerate(days)]

    def news(syms, since, until):
        ev = []
        for i in range(40):
            day = (dt.date.fromisoformat(until) - dt.timedelta(days=i % 33)).isoformat()
            ev.append({'known_at': f'{day}T09:00+09:00', 'day': day, 'syms': syms})
        ev += [{'known_at': f'{until}T12:00+09:00', 'day': until, 'syms': syms} for _ in range(30)]   # 선정 뒤 몰림
        return ev

    def series(sid):
        return [(x, 5.0 + (0.5 if x >= '2026-12-09' else 0) + 0.001 * i) for i, x in enumerate(days) if x >= '2026-10-01']

    def history(day, n):
        return [{'id': 'h1', 'claim': '가짜 카드 1 NVDA 주장', 'syms': ['NVDA'], 'thr': ['t-1'], 'known_at': f'{day}T12:00+09:00'}]

    return IM.Ctx(seed_date, closes=closes, news=news, eps=lambda s: series(f'yf_est:{s}:eps1y'), history=history, hot_thr=set(), series=series)


def selftest():
    tmp = tempfile.mkdtemp(prefix='brain-reh-')
    try:
        date = '2026-12-09'
        led = os.path.join(tmp, 'ledger')
        cards = pool(40, 7)
        for c in cards:
            c.pop('imp', None)
            c['syms'] = ['NVDA'] if c['event_id'].endswith(':1') else c['syms']
        late = fake_card(999, sym='NVDA', known='2026-12-09T07:30+09:00')   # 선정 뒤 카드 — 비교에서 빼고 센다
        late.pop('imp')
        _save(os.path.join(led, 'digest', 'day', date, 'am.json'), {'cards': cards + [late]})
        prev = pool(10, 8)
        for c in prev:
            c['event_id'] = c['id'] = c['event_id'].replace('fake', 'prev')
        _save(os.path.join(led, 'digest', 'day', '2026-12-08', 'am.json'), {'cards': prev})
        _save(os.path.join(led, 'digest', 'day', '2026-12-08', 'imp.json'), {'cards': {c['event_id']: c['imp'] for c in prev}})
        before = {p: open(p, 'rb').read() for p in glob.glob(os.path.join(led, '**', '*.json'), recursive=True)}
        out = os.path.join(tmp, 'out')
        rep = run_day(led, date, out, '06:00', ctx_for=fake_ctx_for)
        after = {p: open(p, 'rb').read() for p in glob.glob(os.path.join(led, '**', '*.json'), recursive=True)}
        assert before == after, '장부 파일이 바뀌면 안 됨'
        s = rep['steps']
        assert s['1']['ok'] and s['1']['new_n'] >= 7, s['1']
        assert '2' in s and isinstance(s['2']['fails'], list), s
        assert s['3']['after_cut'] == 1 and s['3']['checked'] == len(cards), s['3']
        assert s['4real']['ok'], s['4real']
        for f in ('slate.json', 'imp.json', 'rank.md'):
            assert os.path.exists(os.path.join(out, date, f)), f
        sl = _load(os.path.join(out, date, 'slate.json'))
        assert sl['new'] and all('rank_score' in x for x in sl['new'])
        # 새는 정보 탐지 자체가 도는지 — 자르지 않은 맥락에 선정 뒤 값을 일부러 쓰는 가짜 항으로
        full = fake_ctx_for(date)
        cut = cut_ctx(full, cut_time(date))
        assert all(d <= '2026-12-08' for d, _ in cut.closes('NVDA')) and any(d >= '2026-12-09' for d, _ in full.closes('NVDA'))
        assert all(not IM._after(e['known_at'], '2026-12-09T06:00+09:00') for e in cut.news(['NVDA'], '2026-11-01', date))
        keep = IM.P_crowd
        try:
            IM.P_crowd = lambda ctx, c, day: len(ctx.news(['NVDA'], '2026-11-01', day) or []) / 100.0   # 일부러 새는 항
            lk = leak_test(full, cut, cards[:3], cut_time(date))
            assert lk['bugs'] and 'P_crowd' in lk['bugs'][0]['terms'], lk
        finally:
            IM.P_crowd = keep
        bt = boundary_tests()
        bad = [t for t in bt if not t['ok']]
        assert not bad, bad
        md, verdict = summary_md([rep], bt, {'ran': False, 'why': '시험'}, {'ran': False}, [date])
        assert '금요일 적용 조건' in md and verdict['4']
        em = emergency_sim()
        print('brain_rehearsal selftest 통과 — 1~4 끝까지 · 장부 파일 그대로 · 새는 항 탐지 · 경계 7종 · 비상 모의:',
              '미실행(' + em.get('why', '') + ')' if not em.get('ran') else f"rc={em.get('rc')}",
              '· 3단계 버그', s['3']['bug_n'], '/', s['3']['checked'])
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ── 논리 글·지정 방 되돌려 보기(D-hq-2026-12-09-6 6번, B 12/9) — V·S 항 있는 I vs 없는 I, triage 논 자리 있음 vs 없음 ──
def _imp_without_vs(ctx, cards):
    """V·S 항을 끈 I(옛 imp-2026-12-09.1과 같은 셈 — V 칸 없음·S 0)."""
    keep_s, keep_v, keep_src = IM.S_term, IM.V_term, getattr(ctx, 'src', None)
    try:
        IM.S_term = lambda c, rooms=None: 0.0
        IM.V_term = lambda c: None
        if isinstance(keep_src, dict):   # 지정 방 첫 베타(lead_src prior)도 뺀다 — 이번 결정 전 셈
            rooms = IM._pick_rooms()
            hit = lambda k: any(x and ''.join(str(x).split()) in ''.join(k.split()) for r in rooms for x in (r.get('match'), r.get('alias')))
            ctx.src = dict(keep_src, src={k: v for k, v in (keep_src.get('src') or {}).items() if not hit(k)})
        return IM.compute(ctx, cards)
    finally:
        IM.S_term, IM.V_term = keep_s, keep_v
        if isinstance(keep_src, dict):
            ctx.src = keep_src


def view_day(ledger, date, ctx_for=None):
    cards = []
    for k in ('am', 'pm'):
        cards += _cards(_load(os.path.join(ledger, 'digest', 'day', date, f'{k}.json')))
    cards = [c for c in cards if isinstance(c, dict) and IM.card_key(c)]
    if not cards:
        return {'date': date, 'cards': 0, 'moved': []}
    ctx = (ctx_for or IM.server_ctx)(date)
    new = IM.compute(ctx, copy.deepcopy(cards))
    old = _imp_without_vs(ctx, copy.deepcopy(cards))
    key = lambda imp: [k for k, _ in sorted(((k, v.get('I') or 0) for k, v in imp.items()), key=lambda kv: (-kv[1], kv[0]))]
    rn, ro = {k: i + 1 for i, k in enumerate(key(new))}, {k: i + 1 for i, k in enumerate(key(old))}
    byk = {IM.card_key(c): c for c in cards}
    moved = []
    for k in rn:
        if k not in ro or rn[k] == ro[k]:
            continue
        a, b = new[k], old.get(k) or {}
        moved.append({'card': k, 'title': short_title(byk.get(k) or {}, {}), 'rank_old': ro[k], 'rank_new': rn[k],
                      'I_old': b.get('I'), 'I_new': a.get('I'), 'S': a.get('S'), 'V': a.get('V')})
    moved.sort(key=lambda m: (min(m['rank_old'], m['rank_new']) > 30, -abs(m['rank_old'] - m['rank_new']), m['rank_new']))
    tri = {'ran': False}
    try:
        import triage
        src = os.path.join(ledger, 'digest', 'day', date, 'triage')
        clean = os.path.join(ledger, 'digest', 'clean', f'{date}-am')
        if glob.glob(os.path.join(src, 'cls*.tsv')) and not os.path.isdir(clean):
            tri = {'ran': False, 'why': 'clean 없음'}   # clean이 없으면 merge가 빈 결과로 '돌았다'고 찍히지 않게(12/9 동료 검토)
        elif glob.glob(os.path.join(src, 'cls*.tsv')):
            res, keep_vf, keep_own = {}, triage.VIEW_FROM, triage._owner
            tmp = tempfile.mkdtemp(prefix='view-')
            try:
                triage._owner = lambda: None
                for mode, vf in (('view', '0000-00-00'), ('plain', '9999-12-31')):
                    out = os.path.join(tmp, mode)
                    os.makedirs(out, exist_ok=True)
                    for f in glob.glob(os.path.join(src, 'cls*.tsv')):
                        shutil.copy(f, out)
                    triage.VIEW_FROM = vf
                    st = triage.merge(date, ledger, clean, out, seed=0)
                    m = _load(os.path.join(out, 'merged.json'), {}) or {}
                    res[mode] = {'st': st if isinstance(st, dict) else {}, 'topics': [t.get('topic') for t in m.get('topics') or []]}
            finally:
                triage.VIEW_FROM, triage._owner = keep_vf, keep_own
                shutil.rmtree(tmp, ignore_errors=True)
            a, b = res['view'], res['plain']
            tri = {'ran': True, 'topics': len(a['topics']), 'only_view': len(set(a['topics']) - set(b['topics'])),
                   'view_in_judge': a['st'].get('view_in_judge'), 'pick_in_judge': a['st'].get('pick_in_judge'),
                   'view_hist': a['st'].get('view_hist'), 'quiet_in_judge': [a['st'].get('quiet_in_judge'), b['st'].get('quiet_in_judge')]}
        else:
            tri = {'ran': False, 'why': '분류 파일 없음'}
    except Exception as e:  # noqa: BLE001
        tri = {'ran': False, 'why': type(e).__name__}   # 예외 문구(경로·입력)는 공개 파일에 안 씀(12/9 동료 검토)
    return {'date': date, 'cards': len(cards), 'with_S': sum(1 for v in new.values() if v.get('S')),
            'with_V': sum(1 for v in new.values() if v.get('V') is not None), 'moved_n': len(moved), 'moved': moved[:10], 'triage': tri,
            'moved_big': sum(1 for m in moved if abs(m['rank_old'] - m['rank_new']) >= 5),   # 자르기 전 전체로(12/9 동료 검토)
            'top30_in': sum(1 for m in moved if m['rank_new'] <= 30 < m['rank_old']),
            'top30_out': sum(1 for m in moved if m['rank_old'] <= 30 < m['rank_new'])}


def cmd_view(a):
    d0, d1 = dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until)
    days, d = [], d0
    while d <= d1:
        days.append(view_day(a.ledger, d.isoformat()))
        d += dt.timedelta(days=1)
    days = [x for x in days if x['cards']]
    allm = sorted([dict(m, date=x['date']) for x in days for m in x['moved']],
                  key=lambda m: (min(m['rank_old'], m['rank_new']) > 30, -abs(m['rank_old'] - m['rank_new'])))[:10]
    out = os.path.join(HUB, a.out)
    # 카드 id·제목이 든 카드별 비교는 비공개 장부에만(12/9 1925 전략실 판정 2) — 공개 view.json·view.md는 개수·순위 변동 수·자리 수·상태 코드만
    _save(os.path.join(a.ledger, 'rehearsal', 'brain', 'view_full.json'), {'since': a.since, 'until': a.until, 'days': days, 'top10': allm, 'ver': IM.VER})
    pub = [{k: v for k, v in x.items() if k != 'moved'} for x in days]
    for x, y in zip(pub, days):   # 옛 모양(칸 없음)이면 잘린 목록으로라도
        for k, f in (('moved_big', lambda m: abs(m['rank_old'] - m['rank_new']) >= 5), ('top30_in', lambda m: m['rank_new'] <= 30 < m['rank_old']),
                     ('top30_out', lambda m: m['rank_old'] <= 30 < m['rank_new'])):
            x.setdefault(k, sum(1 for m in y['moved'] if f(m)))
    _save(os.path.join(out, 'view.json'), {'since': a.since, 'until': a.until, 'days': pub, 'top10_n': len(allm), 'ver': IM.VER,
                                           '_설명': '카드별(id·제목)은 비공개 장부 rehearsal/brain/view_full.json'})
    L = [f'# 논리 글·지정 방 되돌려 보기 — {a.since}~{a.until} (D-hq-2026-12-09-6 6번, 지면 안 나감)', '',
         '- 비교: 지금 I(V 0.10·지정 방 S) vs V·S 끈 I(imp-2026-12-09.1 셈). 12/9 이전 카드엔 judge `view` 칸이 없어 V는 빠진 항(재분배) — 이번 차이는 **S(지정 방)만**, V 효과는 12/10 판부터.',
         '- triage: 같은 분류 파일로 논 자리(8)·지정 방 자리·하→중 켬 vs 끔(옛 4칸 분류라 논은 예비 표지 VIEW_RE만).', '',
         '| 날짜 | 카드 | S 붙음 | 순위 바뀜 | triage 논 자리 | 지정 방 자리 | 새로 든 주제 | 조용한(켬/끔) |', '|---|---|---|---|---|---|---|---|']
    for x in days:
        t = x['triage']
        L.append(f"| {x['date']} | {x['cards']} | {x['with_S']} | {x['moved_n']} | {t.get('view_in_judge', '')} | {t.get('pick_in_judge', '')} | "
                 f"{t.get('only_view', '')} | {'/'.join(str(v) for v in t.get('quiet_in_judge') or []) or t.get('why', '')} |")
    L += ['', '## 순위 변동 크기', '', '| 날짜 | 바뀜 | 5칸↑ | 30위 안으로 | 30위 밖으로 |', '|---|---|---|---|---|']
    L += [f"| {x['date']} | {x['moved_n']} | {x['moved_big']} | {x['top30_in']} | {x['top30_out']} |" for x in pub]
    L += ['', '- 카드별 순위(id·제목)는 비공개 장부 `rehearsal/brain/view_full.json`에만 둔다(12/9 전략실 판정).']
    _save(os.path.join(out, 'view.md'), '\n'.join(L) + '\n')
    print(json.dumps({'days': len(days), 'moved': sum(x['moved_n'] for x in days), 'top10': len(allm)}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--ledger', required=True)
    r.add_argument('--dates', required=True)
    r.add_argument('--out', default=os.path.join('core', 'brief', 'rehearsal', 'brain'))
    r.add_argument('--cut', default='06:00', help='선정 시각(KST, 판 날짜) — 새는 정보 시험의 자르는 선')
    r.add_argument('--no-letter', action='store_true')
    v = sub.add_parser('view', help='논리 글·지정 방(V·S) 켬/끔 순위 비교')
    v.add_argument('--ledger', required=True)
    v.add_argument('--since', default='2026-12-01')
    v.add_argument('--until', default='2026-12-09')
    v.add_argument('--out', default=os.path.join('core', 'brief', 'rehearsal', 'brain'))
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'view':
        return cmd_view(a)
    return cmd_run(a)


if __name__ == '__main__':
    sys.exit(main() or 0)
