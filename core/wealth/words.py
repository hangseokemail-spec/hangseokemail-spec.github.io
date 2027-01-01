#!/usr/bin/env python3
"""글로 읽는 자료(텔레그램 방, 지정 방, X, 한경 유료 기사, 이웃 블로그, 리포트, 뉴스레터)를 회사별로 묶어 추천 협의에 넣는다.

12/25 07:36 석스님: "글로 읽는 자료가 안들어간다는 말이야? 이게 제일 중요한데?"
두 가지를 한다.
  ① 후보 찾기: 말하는 곳(방·필자)이 갑자기 늘어난 회사, 지정 방이 새로 꺼낸 회사를 명단에 올린다(scout.py의 '글' 길).
  ② 평가: 후보마다 소화 카드의 주장(찬성·반대·근거 숫자)과 원문을 모아, 위원이 이길 확률을 적기 전에 읽게 한다.
말이 많다는 것은 좋다는 뜻이 아니다. 그래서 횟수를 점수로 더하지 않는다. 사실과 숫자가 있는 글이 확률을 바꾸고, 그 폭과 출처를 위원이 적는다.

원문은 비공개 장부(digest/clean, digest/day)에만 있고 결과도 비공개 장부에만 쓴다. 화면에는 원문을 그대로 싣지 않는다.

    python3 core/wealth/words.py run  --ledger <장부>            # wealth/acct/words.json
    python3 core/wealth/words.py read --ledger <장부> LLY ANET   # 회사별 글 묶음
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
MANY = 8
PICK = {'루팡': '루팡', '소수의견': '소수의견', '소몽': '소수의견', '이그전': '이그전', '카리스석스': '카리스석스'}      # 석스님이 정하신 방 넷(core/data/FLOW.md 2절). 소몽은 소수의견의 다른 이름
RECENT, NEW_DAYS = 4, 3      # 새 글로 보는 때: 달력으로 나흘 안의 읽은 날 가운데 마지막 사흘(하루 빠지는 날이 있어 하루를 더 봄)
# 흔한 낱말과 겹쳐 이름만으로는 회사를 가릴 수 없는 것: 티커($META, META)로 적힌 글만 센다
VAGUE = {'나스닥', '다우', '폭스', 'HP', '블랙스톤', '무디스', '갭', '로스', '타깃', '타겟', '볼', '달러', '비자', '링컨', '넥스트', '코치', '스냅', '게스', '포드', '캐리어', '머크', '코닝', '메타', '블록', '유니티',
         '윈', '키', '풀', '카', '이튼', '허쉬', '돔', '펄', '에코', '링크', '로우스', '쿠퍼', '글로브', '웰타워', '에버레스트', '프린시펄', '오토존', '페어', '인튜이트', '코스타', '듀크', '서던', '엔터지', '이퀴티', '모자이크'}
# 사람들이 실제로 부르는 이름을 더한다
VAGUE_OK = {'META': ('메타 플랫폼', '메타플랫폼', '저커버그', '메타(META)', 'Meta', '메타가', '메타는', '메타의', '메타,'), 'GOOGL': ('구글', '알파벳', 'Google'), 'P': ('에버퓨어', '퓨어스토리지', '퓨어 스토리지', 'Everpure', 'Pure Storage'), 'V': ('비자카드', 'Visa'), 'MRK': ('Merck',), 'GLW': ('Corning',), 'F': ('포드자동차',), 'CARR': ('Carrier Global',)}
# 티커가 영어 낱말이나 약어와 겹치는 것: $를 붙여 쓴 것만 센다
WORDS = {'LNG', 'ESS', 'MSCI', 'NDAQ', 'GOOG', 'ALL', 'ARE', 'NOW', 'IT', 'ON', 'SO', 'HAS', 'LOW', 'KEY', 'CAT', 'DAY', 'FAST', 'COST', 'WELL', 'PEG', 'APP', 'MAS', 'TECH', 'POOL', 'BALL', 'TAP', 'PAYX', 'GEN', 'DOC', 'EL', 'CB',
         'EPS', 'USA', 'CPI', 'ADP', 'IP', 'PM', 'AMP', 'ICE', 'IR', 'DD', 'HD', 'PH', 'BR', 'GE', 'MS', 'BA', 'EA', 'ED', 'ES', 'EG', 'CF', 'FE', 'HIG', 'MO', 'PC', 'NI', 'RF', 'RL', 'SW', 'TT', 'VMC', 'WAT', 'STX', 'CME', 'MAR', 'ROL', 'SNA', 'CAG', 'DOW', 'FOX', 'KIM', 'LEN', 'MET', 'NEM', 'PNC', 'SPG', 'TEL', 'UPS', 'BEN', 'BAX', 'APA', 'AES', 'AON'}


def J(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


TOK = re.compile(r'(?:(?<![A-Za-z0-9.-])|(?<=^-)|(?<=\s-))\$?[A-Z]{1,6}(?:[.-]\$?[A-Z]{1,6})*(?![A-Za-z0-9])')


def split(tok, tick):
    """'LLY-VST'처럼 줄로 이어 쓴 것을 하나씩. 'LLY-BRK-B'의 BRK-B는 한 회사라 둘씩 먼저 맞춰 본다. 점으로 이어진 것(PLAN.VST)은 나누지 않는다."""
    x, out = tok.split('-'), []
    while x:
        n = 2 if len(x) > 1 and '-'.join(x[:2]) in tick else 1
        out, x = out + ['-'.join(x[:n])], x[n:]
    return out


def pick_of(ch):
    """지정 방이면 그 이름, 아니면 None."""
    return next((v for k, v in PICK.items() if k in (ch or '')), None)


def finder(names):
    """글 하나에서 회사를 찾는 함수. names = {티커: (한글 이름, 영어 이름)}. 티커는 낱말 단위로, 이름은 그대로 들어 있는지로 본다."""
    tick, lit = {}, []
    for t, (ko, en) in names.items():
        for w in {t, t.replace('-', '.')}:       # BRK-B와 BRK.B
            tick['$' + w] = t
            if len(t) >= 3 and t not in WORDS:
                tick[w] = t
        for n in {ko} | set(VAGUE_OK.get(t, ())):
            if n and n not in VAGUE and len(n) >= 2:
                eng = re.fullmatch(r'[A-Za-z][A-Za-z &.]*', n)      # 영어 이름은 낱말째로(Metaverse는 Meta가 아니다)
                lit.append((n, t, re.compile(r'(?<![A-Za-z])' + re.escape(n) + r'(?![A-Za-z])') if eng else re.compile(r'(?<![가-힣A-Za-z])' + re.escape(n)) if len(n) <= 3 else None))
        en = re.sub(r',?(?: and)? (Inc|Corp|Corporation|Company|Co|Ltd|plc|PLC|Holdings|Group|Incorporated|N\.V)\b\.?.*$', '', en or '').strip()
        if (len(en) >= 6 and ' ' not in en) or len(en) >= 8:
            lit.append((en, t, re.compile(r'(?<![A-Za-z])' + re.escape(en) + r'(?![A-Za-z])')))

    def find(text):
        out = {tick[w] for tok in set(TOK.findall(text)) for w in split(tok, tick) if w in tick}
        for n, t, r in lit:
            if t not in out and n in text and (r is None or r.search(text)):
                out.add(t)
        return out
    return find


def raws(L, days, now):
    """[(날짜, 원천, 방, 글)] 소화 앞 단계의 원문. 하루 1,400건 안팎."""
    first, last = (now - dt.timedelta(days=days - 1)).strftime('%Y-%m-%d'), now.strftime('%Y-%m-%d')
    for d in sorted(glob.glob(f'{L}/digest/clean/20*-am')):
        day = os.path.basename(d)[:10]
        if first <= day <= last:
            for x in (J(f'{d}/index.json') or {}).values():
                if isinstance(x, dict) and x.get('text'):
                    yield day, x.get('src'), x.get('ch') or '', x['text']


def cards(L, days, now):
    first, last = (now - dt.timedelta(days=days - 1)).strftime('%Y-%m-%d'), now.strftime('%Y-%m-%d')
    for p in sorted(glob.glob(f'{L}/digest/day/20*/*m.json')):
        day = os.path.basename(os.path.dirname(p))
        d = J(p)
        if first <= day <= last:
            for c in (d.get('cards') if isinstance(d, dict) else d) or []:
                yield day, c


def same(text):
    """옮긴 글인지 가리는 열쇠: 빈칸·기호를 뺀 앞 80자. 숫자의 부호는 남긴다(+10%와 -10%는 다른 글)."""
    return re.sub(r'(?![+-]\d)\W', '', text)[:80]


def build(L, names, now=None, days=30):
    now = now or dt.datetime.now(KST)
    find = finder(names)
    seen, dayset, n_raw = {}, set(), {}
    for day, src, ch, text in raws(L, days, now):
        dayset.add(day)
        n_raw[src] = n_raw.get(src, 0) + 1
        got = find(text)
        for t in got if len(got) <= MANY else ():       # 회사 이름을 줄줄이 적은 표·목록은 그 회사 이야기가 아니다
            seen.setdefault(t, []).append((day, src, ch, text))
    dl = sorted(dayset)
    edge = (now - dt.timedelta(days=RECENT - 1)).strftime('%Y-%m-%d')
    new = {d for d in dl[-NEW_DAYS:] if d >= edge}      # 기록이 있는 마지막 사흘이 아니라 정말 요 며칠이어야 한다
    old = {d for d in dl if d < min(new, default=edge)}
    cs, n_card, sym = {}, 0, {w: t for t in names for w in (t, t.replace('-', '.'))}
    for day, c in cards(L, days, now):
        n_card += 1
        for s in {sym.get(str(s).upper()) for s in c.get('syms') or []}:
            if s:
                cs.setdefault(s, []).append(dict(
                    day=day, stance=c.get('stance'), view=c.get('view'), claim=('[소문] ' if c.get('fact') == '소문' else '') + (c.get('claim') or ''), conf=c.get('conf'),
                    nums=[f"{n.get('what')} {n.get('v')}{n.get('u') or ''}" for n in (c.get('nums') or [])[:3] if isinstance(n, dict)],
                    src=[x.get('name') for x in c.get('src') or [] if isinstance(x, dict)][:3], until=c.get('valid_until')))
    out = {}
    for t in set(seen) | set(cs):
        r = seen.get(t, [])
        per = lambda ds: sum(len({(s, ch) for d, s, ch, _ in r if d == x}) for x in ds) / max(1, len(ds))
        a, b = per(new), per(old)
        picks_old = {pick_of(ch) for d, _, ch, _ in r if d in old}
        picks_new = sorted({p for d, _, ch, x in r if d in new and len(x) >= 80 and (p := pick_of(ch)) and p not in picks_old})      # 방마다 따로: 한 방이 전에 말했어도 다른 방이 처음 꺼내면 새것
        c = cs.get(t, [])
        out[t] = dict(rooms_3d=round(a, 1), rooms_before=round(b, 1), surge=round((a + 1) / (b + 1), 2), surged=a >= 3 and a >= 2 * b, n=len(r),
                      texts_3d=len({same(x) for d, _, _, x in r if d in new}),      # 옮긴 글을 하나로 친 수. 방 수보다 많이 작으면 한 소식이 퍼진 것
                      pick_new=bool(picks_new), picks=picks_new, x=sum(1 for q in r if q[1] == 'x'), paid=sum(1 for q in r if q[1] == 'hk'),
                      bull=sum(1 for q in c if q['stance'] == 'bull'), bear=sum(1 for q in c if q['stance'] == 'bear'), cards=len(c))
    # 후보로 올리는 길: 말하는 곳이 갑절 넘게 늘었거나(적어도 하루 세 곳) 지정 방이 처음 꺼냄. 방향은 위원이 읽고 정한다
    up = sorted((t for t, v in out.items() if v['surged'] or v['pick_new']),
                key=lambda t: (-out[t]['pick_new'], -out[t]['surge'], t))
    return dict(made=now.isoformat(timespec='minutes'), days=dl, new=sorted(new), raw=n_raw, n_cards=n_card, names=out, up=up[:25]), seen, cs


def around(text, t, find, n=280):
    """긴 글에서 그 회사가 나오는 줄부터 n자. 아침 요약처럼 여러 회사를 다룬 글의 앞머리만 옮기지 않게. 줄로는 못 찾으면 앞머리."""
    lines = [' '.join(x.split()) for x in text.splitlines() if x.strip()]
    i = next((i for i, x in enumerate(lines) if t in find(x)), 0)
    x = ' '.join(lines[i:])
    at = next((m.start() for m in re.finditer(r'(?<=[.!?。]) ', x) if t not in find(x[:m.start()]) and t in find(x[m.start():m.start() + n])), None) if t not in find(x[:n]) else None      # 한 줄이 아주 긴 글
    x = x[at + 1:] if at is not None else x
    if t in find(x) and t not in find(x[:n]):      # 문장이 나뉘지 않는 긴 줄. 그 회사가 보이는 자리까지 낱말 단위로 당겨 감
        x = next((y for m in re.finditer(r' ', x) if t in find((y := x[m.end():])[:n])), x)
    return x[:n]


def said(d, seen, cs, names, ticks, n=4):
    """{티커: {cards 소화 카드의 주장, texts 원문 몇 줄}} — 회의 자료에 붙일 만큼만. 요 며칠의 글을 먼저, 그 안에서 지정 방·X·유료 기사를 먼저. 더 읽으려면 words.py read."""
    find, new, out = finder(names), set(d['new']), {}
    for t in ticks:
        c = [x for x in sorted(cs.get(t, []), key=lambda x: x['day'], reverse=True) if not (x['until'] and str(x['until'])[:10] < d['made'][:10])][:n]
        r, had = [], set()
        for day, src, ch, text in sorted(sorted(seen.get(t, []), key=lambda q: q[0], reverse=True), key=lambda q: (q[0] not in new, not pick_of(q[2]) and q[1] == 'tg')):
            x = around(text, t, find)
            if len(r) < n and same(x) not in had:
                had.add(same(x))
                r.append([day, f'{src}/{ch}', x])
        if c or r:
            out[t] = {'cards': [[x['day'], x['stance'], x['claim'], x['nums'], [s for s in x['src'] if s]] for x in c], 'texts': r}
    return out


def universe(hub):
    """{티커: (한글 이름, 영어 이름)} S&P 500과 이미 이야기되는 새 상장 두 곳."""
    sys.path.insert(0, f'{hub}/core/data')
    import companies
    spx = (J(f'{hub}/core/data/index_members.json') or {}).get('sp500') or []
    got = {t: companies.get([t]) for t in spx}
    out = {}
    for t in spx:
        r = got[t]
        r = (r.get(t) if isinstance(r, dict) and t in r else r[0] if isinstance(r, list) and r else r) or {}
        out[t] = (companies.name_ko(t), r.get('name'))
    out['SPCX'], out['ANT'] = ('스페이스X', 'SpaceX'), ('앤트로픽', 'Anthropic')
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=('run', 'read'))
    p.add_argument('names', nargs='*')
    p.add_argument('--ledger', required=True)
    p.add_argument('--hub', default=HUB)
    a = p.parse_intermixed_args()
    names = universe(a.hub)
    d, seen, cs = build(a.ledger, names)
    if a.cmd == 'read':
        for t in a.names:
            print(f"\n# {t} {names.get(t, ('', ''))[0]} {json.dumps(d['names'].get(t), ensure_ascii=False)}\n## 소화 카드")
            for c in sorted(cs.get(t, []), key=lambda c: c['day'], reverse=True)[:30]:
                print(f"- {c['day']} [{c['stance']} {c['conf']}] {c['claim']}{' (기한 지남)' if c['until'] and str(c['until'])[:10] < d['made'][:10] else ''} ({'; '.join(c['nums'])}) <{', '.join(x or '' for x in c['src'])}>")
            print('## 원문(지정 방·X·유료 기사 먼저, 긴 글 먼저)')
            r, had = [], set()
            for q in sorted(seen.get(t, []), key=lambda q: (not pick_of(q[2]), q[1] == 'tg', -len(q[3]))):
                key = ' '.join(q[3].split())      # 앞머리만 같고 뒤가 반대인 글을 버리지 않게 전체로 견준다
                if key not in had:
                    had.add(key)
                    r.append(q)
            for day, src, ch, text in r[:25]:
                print(f"- {day} {src}/{ch}: {' '.join(text.split())[:500]}")
        return 0
    if len(d['new']) < 2 or len(d['days']) < 5 or sum(d['raw'].values()) < 1000:
        print('글 자료: 읽은 날이 모자라 앞 결과를 그대로 둔다', d['days'][-3:], d['raw'])
        return 0      # 실패로 끝내면 뒤의 scout.py가 돌지 않아 후보 명단까지 멈춘다(2027-01-01). 글이 묵은 것은 scout.py가 만든 때를 보고 '못 읽음'으로 적는다
    path = f'{a.ledger}/wealth/acct/words.json'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=0)
    os.replace(path + '.tmp', path)
    print(f"글 자료: {len(d['days'])}일 {sum(d['raw'].values())}건, 카드 {d['n_cards']}장, 회사 {len(d['names'])}곳. 올린 곳 {', '.join(d['up'])}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
