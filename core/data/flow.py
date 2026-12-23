#!/usr/bin/env python3
"""데이터 흐름 점검 — 모았는데 안 쓰이는 곳을 석스님보다 먼저 찾는다 (석스님 12/9 18:58 "데이터 활용 잘하자 … 내가 말하기 전에 다 빠지는걸??").

흐름표 core/data/flow.json의 원천마다 지난 7일을 날짜별로 센다.
  ① 모음   — 서버 장부 사건(ledger kind) 또는 news-data data/raw/<날짜>/<파일> 건수
  ② 카드   — 장부 digest/day/<날짜>/am.json·pm.json 카드 중 그 원천(src_key 앞머리·방 이름)
  ③ 쓰임   — 허브 core/brief/editions/<날짜>.json 에 실린 카드 id
끊긴 곳(깃발):
  수집멈춤  — 모음 0이 every_h×2시간 넘게(그 원천이 매일 오는 것이면 이틀)
  소화누락  — 최근 2일 모음 ≥ 3인데 카드 0 (12/2~12/9 이웃 블로그가 이랬다)
  미사용    — 최근 14일 카드 ≥ 5인데 지면 쓰임 0
  흐름표밖  — 장부에 사건 kind가 있는데 흐름표에 없음(새 원천을 붙이고 잊은 것)
  숫자미사용 — catalog.json에서 쓰는 앱이 없는 계열(목록만 — 팩터 순환이 다룸)
결과: core/data/flow_status.json(공개 — 개수·깃발만, 원문 없음). 새 깃발이 생기면 hq 편지 한 장(core/signal/hq/inbox/, 급함: 다음 정기)
— 받는 대화·실행기는 그날 처리한다(hq.md 19). 같은 깃발은 3일에 한 번만 다시 알린다.

    python3 core/data/flow.py run [--nd <news-data>] [--ledger <seoks-ledger>] [--date YYYY-MM-DD] [--no-letter]
    python3 core/data/flow.py selftest
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
KST = dt.timezone(dt.timedelta(hours=9))
FLOW = os.path.join(HERE, 'flow.json')
OUT = os.path.join(HERE, 'flow_status.json')
DAYS = 7


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def days_back(date, n):
    d0 = dt.date.fromisoformat(date)
    return [(d0 - dt.timedelta(days=i)).isoformat() for i in range(n)]


def first_dir(*cands):
    for p in cands:
        if p and os.path.isdir(p):
            return p
    return None


# ── ① 모음 ──
def nd_count(nd, date, src):
    c = src['collect']
    day = (dt.date.fromisoformat(date) - dt.timedelta(days=1)).isoformat() if c.get('nd_prev_day') else date
    p = os.path.join(nd, 'data', 'raw', day, c['nd_raw'])
    if not os.path.exists(p):
        return 0
    d = jl(p, {}) or {}
    how = c.get('count')
    if how in ('tg_messages', 'tg_pick_messages'):
        names = (src.get('card') or {}).get('names') or []
        n = 0
        for ch in d.get('chats') or []:
            if how == 'tg_pick_messages' and not any(x in (ch.get('title') or '') for x in names):
                continue
            n += len(ch.get('messages') or [])
        return n
    for k in (how, 'posts', 'articles', 'items', 'videos'):
        if isinstance(d.get(k), list):
            return len(d[k])
    return 1 if d else 0


def ledger_counts(kinds, since):
    """서버 장부(core/data/ledger.py) — kind별·날짜별 건수와 tier별. 장부가 없으면 None."""
    try:
        sys.path.insert(0, HERE)
        import ledger
        evs = ledger.get_events(kinds=kinds or None, since=since)
    except Exception:  # noqa: BLE001
        return None
    out = {}
    for e in evs:
        k = (e.get('kind'), (e.get('metrics') or {}).get('tier'))
        day = str(e.get('date') or e.get('known_at', ''))[:10]
        out.setdefault(k, {}).setdefault(day, 0)
        out[k][day] += 1
    return out


# ── ② 카드 ──
def card_src(c):
    keys = []
    for s in c.get('src') or []:
        if isinstance(s, dict):
            keys.append(f"{s.get('src_key') or ''} {s.get('name') or ''}")
        else:
            keys.append(str(s))
    if c.get('src_key'):
        keys.append(str(c['src_key']))
    return ' '.join(keys)


def cards_of(ledger_dir, date):
    out = []
    for when in ('am', 'pm'):
        d = jl(os.path.join(ledger_dir, 'digest', 'day', date, f'{when}.json'), {}) or {}
        out += [c for c in d.get('cards') or [] if isinstance(c, dict)]
    return out


def match_card(src, c):
    cd = src.get('card') or {}
    if cd.get('field') and c.get(cd['field']):  # 리포트 카드(report 칸, src_key card:<rid>) — 12/19
        return True
    s = card_src(c)
    if not cd.get('prefix') or not any(tok.startswith(cd['prefix']) for tok in s.split()):
        return False
    names = cd.get('names')
    return not names or any(n in s for n in names)


def made_cards(src, ledger_dir, days):
    """서버가 먼저 만들어 두고 저녁 소화가 옮겨 적는 카드(card.made_dir) — 파일 이름 앞 날짜로 센다.
    12/23 reports: 밤 23:10에 고르고 00:36에 카드가 됐는데, 옮겨 적기 전인 아침 09:01 점검이 '카드 0'으로 알렸다."""
    d = (src.get('card') or {}).get('made_dir')
    if not d or not ledger_dir:
        return 0
    return sum(len(glob.glob(os.path.join(ledger_dir, d, x[:7], x.replace('-', '') + '-*.json'))) for x in days)


# ── ③ 쓰임 ──
def used_ids(date):
    ed = jl(os.path.join(HUB, 'core', 'brief', 'editions', f'{date}.json'), {}) or {}
    ids = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ('cards', 'card', 'event_id', 'refs'):
                    for y in (v if isinstance(v, list) else [v]):
                        if isinstance(y, str):
                            ids.add(y)
                walk(v)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(ed)
    return ids


def published_text(days):
    parts = []
    for d in days:
        for p in (os.path.join(HUB, 'core', 'brief', 'editions', f'{d}.json'), os.path.join(HUB, 'core', 'brief', 'lens', f'{d}.json')):
            if os.path.exists(p):
                parts.append(open(p, encoding='utf-8').read())
    for p in glob.glob(os.path.join(HUB, 'core', 'seokonomy', 'issues', '**', '*.json'), recursive=True):
        if any(d in p for d in days):
            parts.append(open(p, encoding='utf-8').read())
    return '\n'.join(parts)


def is_used(c, ids, text):
    if c.get('event_id') in ids:
        return True
    rid = (c.get('report') or {}).get('rid') if isinstance(c.get('report'), dict) else None
    return bool((c.get('event_id') and c['event_id'] in text) or (rid and str(rid) in text))


def evaluate(flow, date, nd, ledger_dir, lc):
    rows, flags = [], []
    days = days_back(date, DAYS)
    used = {d: used_ids(d) for d in days}
    all_used = set().union(*used.values()) if used else set()   # 저녁 카드는 다음 날 판에 실리므로 7일 판 전체와 대조
    pub_text = published_text(days)   # Lens·석코노미는 카드 id 대신 리포트 rid·제목으로 잇기도 해서 글자로도 찾는다
    for src in flow['sources']:
        if src.get('off'):
            rows.append({'id': src['id'], 'name': src['name'], 'off': src['off']})
            continue
        c = src['collect']
        got = {}
        if c.get('nd_raw'):
            got = {d: (nd_count(nd, d, src) if nd else None) for d in days}
        elif c.get('ledger_kind'):
            if lc is None:
                got = {d: None for d in days}
            else:
                bucket = {}
                for (k, tier), per in lc.items():
                    if k == c['ledger_kind'] and (not c.get('tier') or tier == c['tier']):
                        for d, n in per.items():
                            bucket[d] = bucket.get(d, 0) + n
                got = {d: bucket.get(d, 0) for d in days}
        cards = {d: [x for x in cards_of(ledger_dir, d) if match_card(src, x)] if ledger_dir and src.get('card') else [] for d in days}
        ncard = {d: len(v) for d, v in cards.items()}
        nused = {d: sum(1 for x in v if is_used(x, all_used, pub_text)) for d, v in cards.items()}
        row = {'id': src['id'], 'name': src['name'], 'job': c.get('job'), 'got': got, 'cards': ncard, 'used': nused,
               'use': src.get('use')}
        # 깃발
        known = [d for d in days if got.get(d) is not None]
        if not c.get('none') and known:
            need = max(2, int((c.get('every_h') or 24) * 2 / 24))
            if all((got[d] or 0) == 0 for d in days[:need] if d in known):
                flags.append({'src': src['id'], 'kind': '수집멈춤', 'why': f'최근 {need}일 모음 0 — 수집 작업({c.get("job")}) 확인'})
        recent2 = sum((got.get(d) or 0) for d in days[:2])
        # 12/21 B 대행: 브리프 소화는 화~토만(일·월 발행 없음) — 최근 2일이 둘 다 일·월이면 카드 0이 정상
        digest_day = any(dt.date.fromisoformat(d).weekday() in (1, 2, 3, 4, 5) for d in days[:2])
        if digest_day and src.get('card') and (src.get('expect_cards_per_day') or 0) > 0 and recent2 >= 3 and sum(ncard[d] for d in days[:2]) + made_cards(src, ledger_dir, days[:2]) == 0 and ledger_dir:
            flags.append({'src': src['id'], 'kind': '소화누락', 'why': f'최근 2일 {recent2}건 모았는데 카드 0 — {src["card"].get("where")}'})
        ok = src.get('unused_ok') or {}   # 까닭과 끝 날짜가 있는 '미사용'은 그날까지 알리지 않음(12/23) — 지나면 다시 깃발
        if ok.get('why') and date < str(ok.get('until') or ''):
            row['unused_ok'] = ok
        elif src.get('card') and sum(ncard.values()) >= 5 and sum(nused.values()) == 0:
            flags.append({'src': src['id'], 'kind': '미사용', 'why': f'7일 카드 {sum(ncard.values())}장 중 지면 0 — 쓰는 곳 {src.get("use")}'})
        rows.append(row)
    if lc:
        mapped = {(s['collect'].get('ledger_kind')) for s in flow['sources'] if s['collect'].get('ledger_kind')}
        for (k, tier), per in lc.items():
            if k not in mapped and sum(per.values()) > 0 and k not in (flow.get('ignore_kinds') or []):
                flags.append({'src': f'kind:{k}', 'kind': '흐름표밖', 'why': f'장부 사건 {sum(per.values())}건(7일) — core/data/flow.json에 쓰는 곳과 함께 한 줄'})
    return rows, flags


def numbers_unused():
    cat = jl(os.path.join(HERE, 'catalog.json'), {}) or {}
    items = cat.get('items') or []
    return [{'id': x.get('id'), 'name': x.get('name'), 'status': x.get('status')} for x in items
            if isinstance(x, dict) and not x.get('apps') and x.get('status') not in ('막힘',)]


def letter(flags, date, prev):
    now = dt.datetime.now(KST)
    seen = (prev or {}).get('alerted') or {}
    new = []
    for f in flags:
        k = f'{f["src"]}|{f["kind"]}'
        last = seen.get(k)
        if not last or (now - dt.datetime.fromisoformat(last)).days >= 3:
            new.append(f)
            seen[k] = now.isoformat(timespec='minutes')
    if not new:
        return seen, None
    p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-flow-데이터흐름-끊김.md')
    body = [f'# 데이터 흐름 끊김 {len(new)}건 ({date})', '- 보낸 곳: flow(core/data/flow.py — 서버 flow-check)', '- 받는 곳: hq',
            '- 급함: 다음 정기', '- 종류: 발견', '- 할 일: 깃발마다 원인을 찾아 그날 고친다(hq.md 19 — 미루지 않음). 의도적으로 끈 원천이면 flow.json에 `off` 한 줄.', '']
    body += [f'- **{f["kind"]}** `{f["src"]}` — {f["why"]}' for f in new]
    body += ['', '전체 표: core/data/flow_status.json · 흐름 지도: core/data/FLOW.md']
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write('\n'.join(body) + '\n')
    return seen, p


def run(a):
    date = a.date or dt.datetime.now(KST).date().isoformat()
    flow = jl(FLOW)
    nd = first_dir(a.nd, os.environ.get('ND_DIR'), os.path.join(os.environ.get('RUNNER_TMP', '/nonexistent'), 'nd'),
                   os.path.join(os.path.dirname(HUB), 'news-data'))
    ld = first_dir(a.ledger, os.environ.get('LEDGER_DIR'), os.environ.get('SEOKS_LEDGER_DIR'), os.path.join(os.path.dirname(HUB), 'seoks-ledger'))
    since = days_back(date, DAYS)[-1]
    lc = ledger_counts(None, since) if not a.no_ledger else None
    rows, flags = evaluate(flow, date, nd, ld, lc)
    prev = jl(OUT, {})
    alerted, lp = (prev.get('alerted') or {}, None) if a.no_letter else letter(flags, date, prev)
    doc = {'_설명': '데이터 흐름 점검(core/data/flow.py) — 원천별 모음·카드·지면 쓰임 개수와 끊긴 곳. 원문 없음.',
           'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'date': date,
           'seen': {'news_data': bool(nd), 'ledger_dir': bool(ld), 'ledger_events': lc is not None},
           'flags': flags, 'sources': rows, 'numbers_unused': numbers_unused(), 'alerted': alerted, 'letter': lp}
    json.dump(doc, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'흐름 점검 {date}: 원천 {len(rows)} · 깃발 {len(flags)}' + (f' · 편지 {os.path.basename(lp)}' if lp else '') +
          ''.join(f'\n  {f["kind"]} {f["src"]}: {f["why"]}' for f in flags))
    return 0


def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    nd, ld = os.path.join(tmp, 'nd'), os.path.join(tmp, 'ld')
    date = '2026-12-10'
    for d in days_back(date, 3):
        os.makedirs(os.path.join(nd, 'data', 'raw', d), exist_ok=True)
        json.dump({'chats': [{'title': '루팡', 'messages': [{}] * 5}, {'title': '아무방', 'messages': [{}] * 20}]},
                  open(os.path.join(nd, 'data', 'raw', d, 'telegram.json'), 'w'))
        os.makedirs(os.path.join(ld, 'digest', 'day', d), exist_ok=True)
        json.dump({'cards': [{'event_id': f'cl:{d}:a', 'src': [{'src_key': 'tg:아무방', 'name': '아무방'}]}]},
                  open(os.path.join(ld, 'digest', 'day', d, 'am.json'), 'w'))
    flow = {'sources': [
        {'id': 'telegram', 'name': 't', 'collect': {'nd_raw': 'telegram.json', 'count': 'tg_messages', 'every_h': 24},
         'card': {'prefix': 'tg:'}, 'expect_cards_per_day': 1},
        {'id': 'telegram-pick', 'name': 'p', 'collect': {'nd_raw': 'telegram.json', 'count': 'tg_pick_messages', 'every_h': 48},
         'card': {'prefix': 'tg:', 'names': ['루팡']}, 'expect_cards_per_day': 1},
        {'id': 'blogs', 'name': 'b', 'collect': {'ledger_kind': 'blog', 'tier': 'neighbor_blog', 'every_h': 72},
         'card': {'prefix': 'blog:'}, 'expect_cards_per_day': 0.5},
        {'id': 'yt', 'name': 'y', 'off': '끔', 'collect': {'nd_raw': 'youtube.json'}}]}
    lc = {('blog', 'neighbor_blog'): {d: 4 for d in days_back(date, 7)}, ('mystery', None): {date: 2}}
    rows, flags = evaluate(flow, date, nd, ld, lc)
    kinds = {(f['src'], f['kind']) for f in flags}
    assert ('telegram-pick', '소화누락') in kinds, flags          # 루팡 10건인데 루팡 카드 0
    assert ('blogs', '소화누락') in kinds, flags                  # 12/2~12/9 블로그 구멍 재현
    assert ('telegram', '소화누락') not in kinds, flags           # 카드가 있으면 깃발 없음
    assert ('kind:mystery', '흐름표밖') in kinds, flags
    assert rows[-1].get('off'), rows[-1]
    assert rows[0]['got'][date] == 25 and rows[1]['got'][date] == 5
    # 일·월(브리프 소화 없음)만 남은 창이면 소화누락 깃발 없음 — 12/21 월 거짓 깃발 4건
    mon = '2026-12-21'
    for d in days_back(mon, 3):
        os.makedirs(os.path.join(nd, 'data', 'raw', d), exist_ok=True)
        json.dump({'chats': [{'title': '루팡', 'messages': [{}] * 5}]}, open(os.path.join(nd, 'data', 'raw', d, 'telegram.json'), 'w'))
    _, mflags = evaluate(flow, mon, nd, ld, {})
    assert not [f for f in mflags if f['kind'] == '소화누락'], mflags
    # 까닭 있는 미사용은 끝 날짜까지만 조용
    for i in range(6):
        d = days_back(date, 3)[i % 3]
        q = os.path.join(ld, 'digest', 'day', d, 'am.json')
        j = json.load(open(q)); j['cards'].append({'event_id': f'blog:{i}', 'src': [{'src_key': 'blog:x'}]}); json.dump(j, open(q, 'w'))
    b = [{**flow['sources'][2], 'unused_ok': {'until': '2026-12-11', 'why': '시험'}}]
    miss = lambda s, d0=date: [f for f in evaluate({'sources': s}, d0, nd, ld, lc)[1] if f['kind'] == '미사용']   # noqa: E731
    assert miss([flow['sources'][2]]) and not miss(b) and miss(b, '2026-12-11'), miss(b)
    print('flow selftest 통과 —', sorted(kinds))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd')
    r = sub.add_parser('run')
    r.add_argument('--nd')
    r.add_argument('--ledger')
    r.add_argument('--date')
    r.add_argument('--no-letter', action='store_true')
    r.add_argument('--no-ledger', action='store_true')
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'run':
        return run(a)
    if a.cmd == 'selftest':
        return selftest()
    ap.print_help()
    return 1


if __name__ == '__main__':
    sys.exit(main())
