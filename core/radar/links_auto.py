#!/usr/bin/env python3
"""회사끼리 잇는 연결(선) — 콜에서 경영진이 다른 레이더 회사 이름을 말한 문장으로 만든다.

12/23 석스님 "선면으로 엮는 로직 … 제대로 다시 점검". 그전 연결은 12/8에 회사 8곳 카드로 만든 52개에서 멈춰 있었다.
흐름: 콜 정리본(장부 radar/calls_in/<키>.json) → 코드가 이름 표(link_names.json)로 문장을 찾음 → 모델이 관계만 고름
      (고객·공급처·협력·경쟁·지분, 아니면 버림) → 코드가 다시 검사 → 장부 radar/links/calls.json.
문장·말한 사람·위치·날짜는 코드가 원문에서 그대로 옮긴다(모델이 쓰지 않음). 회사마다 가장 최근 콜 하나만 둔다 —
새 콜에서 빠진 관계는 before 칸에 앞 콜 날짜와 함께 한 번 남는다. 화면·넘김은 v2_build.links_for가 읽는다.

  python3 core/radar/links_auto.py --ledger <장부> [--only AVGO,MU] [--check] [--dry]
  python3 core/radar/links_auto.py selftest
"""
import argparse
import datetime as D
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import amounts  # noqa: E402

KST = D.timezone(D.timedelta(hours=9))
KINDS = ('customer', 'supplier', 'partner', 'rival', 'stake')
FLIP = {'customer': 'supplier', 'supplier': 'customer', 'partner': 'partner', 'rival': 'rival', 'stake': 'stake'}
WORDS = ('one two three four five six seven eight nine ten eleven twelve'.split(),
         'first second third fourth'.split(),
         'january february march april may june july august september october november december'.split())
ORDINALS, MONTHS = set(WORDS[1]), set(WORDS[2])
SYS = """너는 미국 기업 어닝콜을 읽는 분석가다. 한 회사(말한 회사)의 콜에서 다른 회사 이름이 나온 문장을 준다.
회사마다 두 회사의 사업 관계를 하나만 고른다.
- customer: 이름 나온 회사가 말한 회사의 제품·서비스를 산다(또는 사기로 했다)
- supplier: 말한 회사가 이름 나온 회사의 제품·서비스를 산다
- partner: 함께 만들거나 팔거나 제품을 연결한다
- rival: 같은 시장에서 겨룬다고 말했다
- stake: 지분 보유·인수·합병
- drop: 관계가 아님. 애널리스트 소속 증권사, 예로만 든 이름, 같은 글자의 다른 뜻(회계 용어·사람·지역·제품 이름), 이직한 사람, 예전 인연, 단순 비교
관계가 둘이면 문장에서 더 큰 일을 고른다. 문장만으로 방향을 알 수 없으면 drop. 문장에 없는 지식으로 고르지 않는다.
ko는 두 회사 사이에 무슨 일이 있는지 30자 안의 쉬운 한국어로 쓴다(회사 이름은 되풀이하지 않음, 문장에 없는 숫자 금지).
관계와 ko는 고른 근거 문장만 읽어도 알 수 있어야 한다. '함께 일하는 회사'로 이름만 나열된 문장이면 partner로 하고 '함께 일하는 기업으로 언급'처럼 그대로 쓴다.
n은 근거 문장 번호 목록, 가장 좋은 것부터 1~3개.
JSON 하나만: {"links":[{"to":"티커","kind":"customer","ko":"…","n":[3,5]}]}  (drop은 kind를 "drop"으로 넣는다)"""


def jl(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def names():
    """티커 → 찾을 이름 정규식. 명부에 새로 들어온 회사는 명부 영어 이름을 그대로 쓴다."""
    tb = dict((jl(os.path.join(HERE, 'link_names.json'), {}) or {}).get('names') or {})
    for e in (jl(os.path.join(HERE, 'universe.json'), {}) or {}).get('entries') or []:
        if e.get('ticker') and e['ticker'] not in tb and e.get('en'):
            tb[e['ticker']] = [re.sub(r',? (Inc|Corp|Corporation|Company|Co|plc|Ltd|N\.V|Holdings?)\.?$', '', e['en'])]
    return {t: re.compile(r'(?<![A-Za-z0-9])(?:' + '|'.join(re.escape(x) for x in xs) + r')(?![A-Za-z0-9])') for t, xs in tb.items() if xs}


def turns(ci):
    """경영진 말만(질문·진행자는 뺌 — 증권사 이름이 회사로 잡히던 이유). 디즈니·넷플릭스처럼 IR 담당자가 질문을 대신 읽는 콜은 질문이 prepared에 섞여 있다."""
    for t in ci.get('prepared') or []:
        role = t.get('role') or ''
        ask = '?' in (t.get('text') or '')[-300:] or str(t.get('loc') or '').startswith('qa')      # 준비 발언을 하는 IR 책임자(KKR)는 남긴다
        if re.search(r'moderator|facilitator|operator|\bhost\b', role, re.I) or (ask and re.search(r'investor|^Other$', role, re.I)):
            continue
        yield t
    for b in ci.get('qa') or []:
        for t in b.get('turns') or []:
            if t.get('kind') == 'a':
                yield t


def mentions(tk, ci, table):
    """{상대 티커: [{loc, by, quote}]} — 문장 그대로."""
    out = {}
    for t in turns(ci):
        for s in re.split(r'(?<=[.!?])\s+(?=[A-Z"“])', t.get('text') or ''):
            for o, rx in table.items():
                hit = rx.search(s) if o != tk else None
                if hit:   # 긴 문장은 회사 이름이 가운데 오게 자른다(앞 600자만 남기면 이름이 빠졌음)
                    a = max(0, hit.start() - 350)
                    out.setdefault(o, []).append({'loc': t.get('loc'), 'by': t.get('speaker'), 'quote': ('…' if a else '') + s[a:a + 700].strip()})
    return out


def ko_ok(ko, text):
    """짧은 설명 검사 — 한글이고, 숫자가 원문에 있는 것뿐인가."""
    if not isinstance(ko, str) or not re.search('[가-힣]', ko) or not 4 <= len(ko) <= 44:
        return False
    S = amounts.Source(text)
    _, fixed, miss = S.fix(ko)
    if fixed or miss:
        return False
    for m in amounts.KO.finditer(ko):      # 짧은 설명의 금액은 반올림한 값까지만(142억 ≠ 140억)
        v, half = amounts.value(m)
        if not any(abs(v - x) <= half * 1.001 + 1e-9 for x, _ in S.hard + S.soft):
            return False
    left = amounts.KO.sub('', ko)
    def big(m):     # 100만 장 = 1 million, 10만 개 = 100,000
        n = float(m[1].replace(',', '')) * 1e4
        return ' ' if re.search(rf'\b(?:{n:,.0f}|{n / 1e6:g} million)\b', text) else m[0]
    left = re.sub(r'(\d[\d,.]*)\s*만(?=\s)', big, left)
    if re.search(r'\d[\d,.]*\s*(?:조|억|만|천)', left):     # 원문과 맞대지 못한 금액
        return False
    token = r'(?<![\d.])\d+(?:,\d{3})*(?:\.\d+)?'
    nums = {n.replace(',', '') for n in re.findall(token, text)}
    for ws in WORDS:      # 조동사 may·'하나'가 아닌 one·둘째가 아닌 second(초)는 숫자가 아니다
        for n, w in enumerate(ws, 1):
            rx = rf'\b{w.capitalize()}\b' if w in MONTHS else (rf'(?i)\b{w}\b[\s-]+(?:\w+[\s-]+)?(?:quarter|half|year|generation|phase)' if w in ORDINALS else rf'(?i)\b{w}\b')
            if re.search(rx, text):
                nums.add(str(n))
    return all(n.replace(',', '') in nums for n in re.findall(token, left))


def clash(quotes, rx, kind):
    """모델이 방향을 거꾸로 고르거나 '관계가 없다'는 문장을 고른 것 — 분명한 경우만 막는다."""
    for q in quotes:
        hit = rx.search(q)
        if not hit:
            continue
        pre = q[:hit.start()]
        if re.search(r"\b(?:no|not(?! our (?:first|only))|never|no longer|don't|doesn't)\b(?:(?!,|;|\band\b|\bbut\b).){0,60}\b(?:relationship|customer|supplier|partner|supply|sell|buy)\b", pre, re.I):
            return True
        if re.match(r"[^,;.]{0,20}\b(?:is not|isn't|is no longer|are not|aren't)\s+(?!(?:just|only|our only|our first)\b)(?:an?\s+|our\s+)?(?:\w+\s+)?(?:customer|supplier|partner|competitor)\b", q[hit.end():], re.I):
            return True
        if re.search(r'\bwe\s+(?:buy|purchase|source)\b[^.]{0,60}\bfrom\s*$', pre, re.I) and kind == 'customer':
            return True
        if re.search(r'\bwe\s+(?:sell|ship|supply)\b[^.]{0,60}\bto\s*$', pre, re.I) and kind == 'supplier':
            return True
    return False


def check(ans, ment, table=None):
    """모델 답 → 저장할 연결. 준 적 없는 회사·번호·종류, 근거와 어긋난 것은 버린다."""
    flat = [(o, m) for o, ms in ment.items() for m in ms]
    out = {}
    for x in (ans or {}).get('links') or []:
        if not isinstance(x, dict) or x.get('kind') not in KINDS or x.get('to') not in ment or x['to'] in out:
            continue
        o, ns = x['to'], x.get('n') if isinstance(x.get('n'), list) else [x.get('n')]
        pick = [flat[n - 1][1] for n in ns if type(n) is int and 1 <= n <= len(flat) and flat[n - 1][0] == o][:3]
        if not pick or (table and clash([m['quote'] for m in pick], table[o], x['kind'])):
            continue
        out[o] = row(o, x['kind'], x.get('ko'), pick)
    return list(out.values())


def row(o, kind, ko, pick):
    """저장 모양 — 첫 문장이 대표 근거, 나머지는 more. 짧은 설명은 고른 문장으로만 확인된 것만 싣는다."""
    ok = ko_ok(ko, ' '.join(m['quote'] for m in pick))
    return {'to': o, 'kind': kind, 'ko': ko.strip() if ok else None, **pick[0], **({'more': [m['quote'] for m in pick[1:]]} if pick[1:] else {})}


def digest(ci):
    """같은 분기 녹취가 나중에 고쳐지면(본 콜로 바뀜 등) 다시 만들게."""
    return hashlib.sha256(json.dumps([ci.get('call_date'), ci.get('prepared'), ci.get('qa')], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def latest(L):
    """회사마다 가장 최근 콜 정리본 {티커: (키, 콜 날짜)}."""
    out = {}
    for p in glob.glob(os.path.join(L, 'radar', 'calls_in', '*.json')):
        key = os.path.basename(p)[:-5]
        c = jl(p) or {}
        tk, day = c.get('ticker') or key.rsplit('-FY', 1)[0], c.get('call_date') or ''
        if day and day > out.get(tk, ('', ''))[1]:
            out[tk] = (key, day)
    return out


def put(db, tk, key, ci, links, by):
    """새 콜의 연결로 바꿔 넣는다. 앞 콜에만 있던 상대는 before에 한 번 남긴다."""
    old = (db.setdefault('by', {})).get(tk) or {}
    row = {'call': key, 'call_date': ci.get('call_date'), 'links': links, 'made_by': by, 'src_hash': digest(ci)}
    if old.get('call') and old['call'] != key:
        have = {x['to'] for x in links}
        row['before'] = [dict(x, call_date=old.get('call_date')) for x in old.get('links') or [] if x['to'] not in have]
    elif old.get('before'):
        row['before'] = old['before']
    db['by'][tk] = row


def pairs(db):
    """{티커: {상대: {rel, conf, line, at, quote…}}} — 양쪽 콜을 합친다. conf both = 양쪽 회사가 각자 콜에서 말함."""
    out = {}
    for tk, row in ((db or {}).get('by') or {}).items():
        for x in row.get('links') or []:
            for me, other, rel, mine in ((tk, x['to'], x['kind'], True), (x['to'], tk, FLIP[x['kind']], False)):
                out.setdefault(me, {}).setdefault(other, []).append(dict(x, rel=rel, mine=mine, at=row.get('call_date'), src=tk))
    res = {}
    for me, os_ in out.items():
        for other, xs in os_.items():
            xs.sort(key=lambda x: not x['mine'])     # 자기 콜에서 한 말 먼저
            same = [x for x in xs if x['rel'] == xs[0]['rel']]
            # 협력사는 넓은 말이라 고객·공급처·지분과 어긋나지 않는다. 고객 대 공급처처럼 정반대면 양쪽 확인으로 치지 않는다.
            fit = same + [x for x in xs if x not in same and 'partner' in (x['rel'], xs[0]['rel']) and 'rival' not in (x['rel'], xs[0]['rel'])]
            both = len({x['src'] for x in fit}) > 1
            top = next((x for x in fit if x['rel'] != 'partner'), fit[0])      # 더 또렷한 관계로 부른다
            res.setdefault(me, {})[other] = {'rel': top['rel'], 'conf': 'both' if both else 'said', 'said': fit}
            if len(fit) < len(xs):
                res[me][other]['clash'] = [x['rel'] for x in xs]
    return res


def load(L):
    return jl(os.path.join(L or '', 'radar', 'links', 'calls.json'), {}) or {}


def run(a):
    p = os.path.join(a.ledger, 'radar', 'links', 'calls.json')
    db = jl(p, {}) or {}
    only = set((a.only or '').split(',')) - {''}
    jobs = []
    for tk, (k, day) in sorted(latest(a.ledger).items(), key=lambda x: x[1][1], reverse=True):
        old = (db.get('by') or {}).get(tk) or {}
        ci = jl(os.path.join(a.ledger, 'radar', 'calls_in', k + '.json')) or {}
        if tk in only if only else (old.get('call') != k or old.get('src_hash') != digest(ci)):
            jobs.append((tk, k))
    print('연결을 새로 만들 콜:', ', '.join(k for _, k in jobs) or '없음')
    if a.check:
        return 1 if jobs else 0
    if a.dry or not jobs:
        return 0
    sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
    import claude_api as CA
    table, t0, done = names(), D.datetime.now(), 0
    for tk, key in jobs:
        if (D.datetime.now() - t0).total_seconds() > a.budget_s:
            print('시간 한도 — 나머지는 다음 회차')
            break
        ci = jl(os.path.join(a.ledger, 'radar', 'calls_in', key + '.json'), {}) or {}
        ment = {o: ms[:6] for o, ms in mentions(tk, ci, table).items()}
        links = []
        if ment:
            n, lines = 0, []
            for o, ms in ment.items():
                for m in ms:
                    n += 1
                    lines.append(f"[{n}] {o} · {m['by']}: {m['quote']}")
            meter = CA.Meter('radar', 'links', target=key)
            txt = CA.call(meter, '회사끼리 연결', 'judge', [SYS], [(f'말한 회사: {tk} ({key})\n' + '\n'.join(lines), False)], max_tokens=3000, bucket='earnings')
            try:
                ans = CA.parse_json(txt) if txt else None
            except ValueError as e:
                ans = None
                print(key, '답이 끊김:', e)
            if not isinstance(ans, dict) or not isinstance(ans.get('links'), list):
                print(key, '답을 못 씀 — 다음 회차에 다시')
                continue
            links = check(ans, ment, table)
        put(db, tk, key, ci, links, 'judge' if ment else '이름 없음')
        db['updated'] = D.datetime.now(KST).isoformat(timespec='minutes')
        jsave(p, db)
        done += 1
        print(key, '이름', len(ment), '→ 연결', [(x['to'], x['kind']) for x in links])
    print(f'연결 {done}콜')
    return 0


def selftest():
    tb = {'NVDA': re.compile(r'(?<![A-Za-z0-9])(?:NVIDIA)(?![A-Za-z0-9])'), 'JPM': re.compile(r'(?<![A-Za-z0-9])(?:JPMorgan)(?![A-Za-z0-9])')}
    ci = {'call_date': '2026-12-01', 'prepared': [{'loc': 'prepared#1', 'speaker': 'CEO', 'text': 'We ship $2 billion of racks to NVIDIA. Good.'}],
          'qa': [{'turns': [{'kind': 'q', 'speaker': 'A', 'text': 'JPMorgan here.'}, {'kind': 'a', 'speaker': 'CFO', 'loc': 'qa#1', 'text': 'NVIDIA is great.'}]}]}
    m = mentions('VRT', ci, tb)
    assert list(m) == ['NVDA'] and len(m['NVDA']) == 2, m
    ok = check({'links': [{'to': 'NVDA', 'kind': 'customer', 'ko': '랙 20억 달러 공급', 'n': 1}, {'to': 'JPM', 'kind': 'partner', 'ko': '없는 회사', 'n': 1}]}, m)
    assert len(ok) == 1 and ok[0]['ko'] and ok[0]['quote'].startswith('We ship'), ok
    assert check({'links': [{'to': 'NVDA', 'kind': 'customer', 'ko': '랙 200억 달러 공급', 'n': 1}]}, m)[0]['ko'] is None
    assert not check({'links': [{'to': 'NVDA', 'kind': 'customer', 'ko': '랙 공급', 'n': 9}]}, m)
    many = check({'links': [{'to': 'NVDA', 'kind': 'customer', 'ko': '랙 20억 달러 공급', 'n': [2, 1]}]}, m)[0]
    assert many['quote'].startswith('NVIDIA is') and many['more'] and many['ko']
    assert not ko_ok('장비 26대 공급', 'We shipped 2026 models') and not ko_ok('랙 3조 달러 공급', 'We supply racks')
    assert clash(['We buy GPUs from NVIDIA.'], tb['NVDA'], 'customer') and clash(['We do not have a commercial relationship with NVIDIA.'], tb['NVDA'], 'partner')
    assert not clash(['We are not seeing any slowdown, and our largest customer NVIDIA keeps ordering.'], tb['NVDA'], 'customer')
    assert clash(['NVIDIA is not a customer of ours.'], tb['NVDA'], 'customer')
    assert not ko_ok('5월에 공급 계약', 'We may sign a supply deal with NVIDIA.') and ko_ok('5월에 공급 계약', 'In May we signed a supply deal.')
    assert not ko_ok('142억 달러 자금 조달', 'We planned a $14 billion data center') and ko_ok('140억 달러 데이터센터', 'We planned a $14 billion data center')
    ir = {'prepared': [{'role': 'Head of Investor Relations', 'loc': 'qa#2', 'text': 'NVIDIA asked about pricing.'}, {'role': 'Other', 'text': 'Is NVIDIA a win?'}, {'role': 'CEO', 'text': 'NVIDIA is a partner.'}]}
    assert len(mentions('VRT', ir, tb)['NVDA']) == 1
    db = {}
    put(db, 'VRT', 'VRT-FY1', ci, ok, 't')
    assert pairs(db)['NVDA']['VRT']['rel'] == 'supplier' and pairs(db)['NVDA']['VRT']['conf'] == 'said'
    put(db, 'NVDA', 'NVDA-FY1', ci, [dict(ok[0], to='VRT', kind='supplier')], 't')
    assert pairs(db)['VRT']['NVDA'] | {'said': 0} == {'rel': 'customer', 'conf': 'both', 'said': 0}
    put(db, 'NVDA', 'NVDA-FY1', ci, [dict(ok[0], to='VRT', kind='customer')], 't')      # 서로 자기 고객이라고 말하면 확인이 아니다
    assert pairs(db)['VRT']['NVDA']['conf'] == 'said'
    put(db, 'VRT', 'VRT-FY2', dict(ci, call_date='2027-03-01'), [], 't')
    assert db['by']['VRT']['before'][0]['call_date'] == '2026-12-01'
    print('selftest ok')


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--only')
    ap.add_argument('--budget-s', type=int, default=480)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--dry', action='store_true')
    return run(ap.parse_args())


if __name__ == '__main__':
    sys.exit(main())
