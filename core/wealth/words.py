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
PICK = ('루팡', '소수의견', '소몽', '이그전', '카리스석스')      # 석스님이 정하신 방(core/data/FLOW.md 2절)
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


TOK = re.compile(r'\$?(?<![A-Za-z0-9.])[A-Z][A-Z.]{0,5}(?![A-Za-z0-9])')


def finder(names):
    """글 하나에서 회사를 찾는 함수. names = {티커: (한글 이름, 영어 이름)}. 티커는 낱말 단위로, 이름은 그대로 들어 있는지로 본다."""
    tick, lit = {}, []
    for t, (ko, en) in names.items():
        tick['$' + t] = t
        if len(t) >= 3 and t not in WORDS:
            tick[t] = t
        for n in {ko} | set(VAGUE_OK.get(t, ())):
            if n and n not in VAGUE and len(n) >= 2:
                lit.append((n, t, re.compile(r'(?<![가-힣A-Za-z])' + re.escape(n)) if len(n) <= 3 else None))
        en = re.sub(r',?(?: and)? (Inc|Corp|Corporation|Company|Co|Ltd|plc|PLC|Holdings|Group|Incorporated|N\.V)\b\.?.*$', '', en or '').strip()
        if (len(en) >= 6 and ' ' not in en) or len(en) >= 8:
            lit.append((en, t, re.compile(r'(?<![A-Za-z])' + re.escape(en) + r'(?![A-Za-z])')))

    def find(text):
        out = {tick[w] for w in set(TOK.findall(text)) if w in tick}
        for n, t, r in lit:
            if t not in out and n in text and (r is None or r.search(text)):
                out.add(t)
        return out
    return find


def raws(L, days, now):
    """[(날짜, 원천, 방, 글)] 소화 앞 단계의 원문. 하루 1,400건 안팎."""
    first = (now - dt.timedelta(days=days)).strftime('%Y-%m-%d')
    for d in sorted(glob.glob(f'{L}/digest/clean/20*-am')):
        day = os.path.basename(d)[:10]
        if day >= first:
            for x in (J(f'{d}/index.json') or {}).values():
                if isinstance(x, dict) and x.get('text'):
                    yield day, x.get('src'), x.get('ch') or '', x['text']


def cards(L, days, now):
    first = (now - dt.timedelta(days=days)).strftime('%Y-%m-%d')
    for p in sorted(glob.glob(f'{L}/digest/day/20*/*m.json')):
        day = p.split('/')[-2]
        d = J(p)
        if day >= first:
            for c in (d.get('cards') if isinstance(d, dict) else d) or []:
                yield day, c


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
    new, old = set(dl[-3:]), set(dl[:-3])
    cs, n_card = {}, 0
    for day, c in cards(L, days, now):
        n_card += 1
        for s in {str(s).split('.')[0] for s in c.get('syms') or []}:
            if s in names:
                cs.setdefault(s, []).append(dict(
                    day=day, stance=c.get('stance'), view=c.get('view'), claim=c.get('claim'), conf=c.get('conf'),
                    nums=[f"{n.get('what')} {n.get('v')}{n.get('u') or ''}" for n in (c.get('nums') or [])[:3] if isinstance(n, dict)],
                    src=[x.get('name') for x in c.get('src') or [] if isinstance(x, dict)][:3], until=c.get('valid_until')))
    out = {}
    for t in set(seen) | set(cs):
        r = seen.get(t, [])
        per = lambda ds: sum(len({ch for d, _, ch, _ in r if d == x}) for x in ds) / max(1, len(ds))
        a, b = per(new), per(old)
        picks_new = sorted({ch for d, _, ch, x in r if d in new and len(x) >= 80 and any(p in ch for p in PICK)})
        picks_old = {ch for d, _, ch, _ in r if d in old and any(p in ch for p in PICK)}
        c = cs.get(t, [])
        out[t] = dict(rooms_3d=round(a, 1), rooms_before=round(b, 1), surge=round((a + 1) / (b + 1), 2), n=len(r),
                      pick_new=bool(picks_new) and not picks_old, picks=picks_new, x=sum(1 for q in r if q[1] == 'x'), paid=sum(1 for q in r if q[1] == 'hk'),
                      bull=sum(1 for q in c if q['stance'] == 'bull'), bear=sum(1 for q in c if q['stance'] == 'bear'), cards=len(c))
    # 후보로 올리는 길: 말하는 곳이 갑절 넘게 늘었거나(적어도 하루 세 곳) 지정 방이 처음 꺼냄. 방향은 위원이 읽고 정한다
    up = sorted((t for t, v in out.items() if (v['surge'] >= 1.8 and v['rooms_3d'] >= 3) or v['pick_new']),
                key=lambda t: (-out[t]['pick_new'], -out[t]['surge'], t))
    return dict(made=now.isoformat(timespec='minutes'), days=dl, raw=n_raw, n_cards=n_card, names=out, up=up[:25]), seen, cs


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
    a = p.parse_args()
    names = universe(a.hub)
    d, seen, cs = build(a.ledger, names)
    if a.cmd == 'read':
        for t in a.names:
            print(f"\n# {t} {names.get(t, ('', ''))[0]} {json.dumps(d['names'].get(t), ensure_ascii=False)}\n## 소화 카드")
            for c in sorted(cs.get(t, []), key=lambda c: c['day'], reverse=True)[:30]:
                print(f"- {c['day']} [{c['stance']} {c['conf']}] {c['claim']} ({'; '.join(c['nums'])}) <{', '.join(x or '' for x in c['src'])}>")
            print('## 원문(지정 방·X·유료 기사 먼저, 긴 글 먼저)')
            r, had = [], set()
            for q in sorted(seen.get(t, []), key=lambda q: (not any(p in q[2] for p in PICK), q[1] == 'tg', -len(q[3]))):
                if q[3][:60] not in had:
                    had.add(q[3][:60])
                    r.append(q)
            for day, src, ch, text in r[:25]:
                print(f"- {day} {src}/{ch}: {' '.join(text.split())[:500]}")
        return 0
    if len(d['days']) < 5 or sum(d['raw'].values()) < 1000:
        print('글 자료: 읽은 날이 모자라 앞 결과를 그대로 둔다', d['days'], d['raw'])
        return 1
    path = f'{a.ledger}/wealth/acct/words.json'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=0)
    os.replace(path + '.tmp', path)
    print(f"글 자료: {len(d['days'])}일 {sum(d['raw'].values())}건, 카드 {d['n_cards']}장, 회사 {len(d['names'])}곳. 올린 곳 {', '.join(d['up'])}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
