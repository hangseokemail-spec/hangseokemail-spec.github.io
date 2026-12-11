#!/usr/bin/env python3
"""실적 레이더 v2 — 요지 초안 검증·합치기(코드, AI 0).

  python3 core/radar/qa_check.py --ledger <seoks-ledger> [--keys NVDA-FY2027Q3 …] [--write] [--redo-plan core/radar/ko_plan.json]

검사(초안마다):
  ① 덮음: calls_in 문답 덩어리 n이 하나도 빠짐없이 한 번씩
  ② 인용: quote가 원문과 정확히 일치(따옴표·공백만 맞춤)하는지, 15단어 미만·3단어 이상인지, quote_loc 발언 안에 있는지
  ③ 숫자: 한국어 요지의 숫자(%, bp, 조·억·만 단위 금액, 맨숫자)가 그 덩어리 원문 숫자에 있는지(없으면 '원문에 없는 숫자')
           + 원문 핵심 숫자($·%·bp)를 요지가 얼마나 담았는지(담은 비율)
  ④ 한국어: 요지가 한국어인지, 비었는지
  ⑤ 카드 칸: prepared·claims·changed·guide 인용도 ②로, prev_quote는 지난 분기 콜에서
결과: --write면 통과본을 <ledger>/radar/calls_ko/<키>.json(최종)에, 검사표를 radar/calls_ko/_check.json에.
  틀린 덩어리가 있으면 --redo-plan 파일의 redo에 '<키>.<부분>': {v: 다음 판, note: 고칠 점}을 적는다(서버가 다시 씀).
질문 목록(12/8 석스님 21:35 "질의응답 구성이 너무 짧다 — 중요할 수 있는 건 대부분 다 넣어. 질문은 보여주고 답은 비번"):
  python3 core/radar/qa_check.py --ledger <L> --items <초안 폴더> [--write]
  초안 <폴더>/<키>.json = {key, items:[{n(덩어리), k(그 안 몇 번째 질문), topic, weight 1~3, q_ko}]}(애널리스트 한 명이 두 가지를 물으면 두 줄)
  검사: 모든 덩어리 n이 한 줄 이상 · q_ko 한국어 20~200자 · 질문 원문(kind q)에 없는 숫자 없음 · 영어 긴 인용·1인칭 없음 · weight 1~3
  통과 줄만 <L>/radar/calls_ko/items/<키>.json(공개 화면에 질문 요지로 — 녹취 문장 아님, 우리 말 요지). 답 풀이는 그대로 잠금 API.
  calls_ko/<키>.json과 따로 두는 까닭: 위 --write가 그 파일을 초안에서 통째로 다시 쓰기 때문.
GPT 대조: 같은 키에 gpt 초안이 있으면 Gemini 초안과 숫자 겹침·주제 일치·인용 통과율을 비교해 _check.json gpt_vs_gemini에.
"""
import argparse, datetime as dt, glob, json, os, re, sys

KST = dt.timezone(dt.timedelta(hours=9))
# 문답 요지를 미리 만들어 두는 곳(석스님 12/8 08:34 — 시총 20위 + 처음 8개사). 나머지는 누를 때 qa_api가 Sonnet으로.
class _AllCompanies:  # 12/12 07:43 석스님 "어닝콜이 매우 고급스러운 자료 … 100이라면 지금은 10도 못 얻는 느낌" — 모든 회사 문답 풀이를 미리(옛: 시총 20위 + 8개사)
    def __contains__(self, x):
        return True


PRE_QA = _AllCompanies()
YEARS = set(range(1990, 2041))
CONTR = [("we're", 'we are'), ("they're", 'they are'), ("you're", 'you are'), ("it's", 'it is'), ("that's", 'that is'),
         ("there's", 'there is'), ("we've", 'we have'), ("they've", 'they have'), ("i've", 'i have'), ("we'll", 'we will'),
         ("it'll", 'it will'), ("i'm", 'i am'), ("don't", 'do not'), ("doesn't", 'does not'), ("didn't", 'did not'),
         ("isn't", 'is not'), ("aren't", 'are not'), ("won't", 'will not'), ("can't", 'cannot'), ("we'd", 'we would'),
         ("let's", 'let us'), ("what's", 'what is'), ("haven't", 'have not'), ("wasn't", 'was not')]


def norm(s):
    s = (s or '').replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"').replace('—', '-').replace('–', '-').replace('\xa0', ' ')
    s = re.sub(r'\s+', ' ', s.lower()).strip()
    for a, b in CONTR:
        s = s.replace(a, b)
    return s.strip(' .,"\'')


def nwords(s):
    return len(re.findall(r"[A-Za-z0-9$%][A-Za-z0-9$%'.,\-]*", s or ''))


def hangul_ratio(s):
    s = re.sub(r'[\s\d.,%$()\-·/:;~\'"]', '', s or '')
    if not s:
        return 0
    return sum(1 for ch in s if '가' <= ch <= '힣') / len(s)


# ───────────── 숫자 ─────────────
EN_NUM = re.compile(r'(\$)?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(trillion|billion|million|thousand|bn|mm|[bmk](?![a-z]))?\s*(%|percent|basis points?|bps?|points?)?', re.I)
KO_NUM = re.compile(r'(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(조|억|만|천)?\s*(조|억|만|천)?\s*(%p|%|퍼센트|bp|베이시스포인트|포인트)?')
MULT = {'trillion': 1e12, 'billion': 1e9, 'bn': 1e9, 'b': 1e9, 'million': 1e6, 'mm': 1e6, 'm': 1e6, 'thousand': 1e3, 'k': 1e3}
KMULT = {'조': 1e12, '억': 1e8, '만': 1e4, '천': 1e3}
WORDNUM = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
           'eleven': 11, 'twelve': 12, 'fifteen': 15, 'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'hundred': 100,
           'half': 0.5, 'double': 2, 'twice': 2, 'triple': 3}


def en_numbers(text):
    out = set()
    for m in EN_NUM.finditer(text or ''):
        raw = m.group(2).replace(',', '')
        try:
            v = float(raw)
        except ValueError:
            continue
        unit, suf = (m.group(3) or '').lower(), (m.group(4) or '').lower()
        if suf in ('%', 'percent') or suf.startswith('point'):
            out.add(('p', v))
            if suf.startswith('point'):
                out.add(('n', v))
            continue
        if suf.startswith('basis') or suf.startswith('bp'):
            out.add(('bp', v))
            continue
        if unit:
            out.add(('n', v * MULT[unit]))
        out.add(('n', v))
    for m in re.finditer(r'(\d[\d,]*(?:\.\d+)?)\s*(?:to|-|–|and|or)\s*\$?\d[\d,]*(?:\.\d+)?\s*(trillion|billion|million)', text or '', re.I):
        out.add(('n', float(m.group(1).replace(',', '')) * MULT[m.group(2).lower()]))
    for m in re.finditer(r'\b(a|one|an)\s+(trillion|billion|million)|(trillion|billion|million)-dollar', text or '', re.I):
        u = (m.group(2) or m.group(3)).lower()
        out.add(('n', MULT[u]))
    for w, v in WORDNUM.items():
        if re.search(r'\b' + w + r'\b', text or '', re.I):
            out.add(('n', float(v)))
    # 'mid-teens' 같은 말 → 숫자 대조에서 쓰지 않음
    return out


def ko_numbers(text):
    out = []
    t = re.sub(r'(FY|CY|Q|H)\s?\d+', ' ', text or '')  # FY28·Q4 같은 이름
    t = re.sub(r'\d+\s?(?:년|분기|월|일|세대|nm|나노|단계|번째|차례|위)', ' ', t)
    t = re.sub(r'[A-Za-z]+\d+[A-Za-z]*', ' ', t)  # HBM4E·M5 같은 제품 이름
    # '16억 8,000만', '2조 5,000억' 같은 겹단위 → 한 값으로
    def comb(m):
        v = 0.0
        for num, u in re.findall(r'(\d[\d,]*(?:\.\d+)?)\s*(조|억|만)', m.group(0)):
            v += float(num.replace(',', '')) * KMULT[u]
        return f' {v:.0f} '
    t = re.sub(r'\d[\d,]*(?:\.\d+)?\s*(?:조|억)\s+\d[\d,]*(?:\.\d+)?\s*(?:억|만)(?:\s+\d[\d,]*\s*만)?', comb, t)
    t = re.sub(r'\d[\d,]*(?:\.\d+)?\s*(?:%|달러|억|만)?\s*대', ' ', t)  # '10%대 후반'·'50달러대' 같은 어림
    for m in KO_NUM.finditer(t):
        raw = m.group(1).replace(',', '')
        try:
            v = float(raw)
        except ValueError:
            continue
        u1, u2, suf = m.group(2), m.group(3), m.group(4)
        if suf in ('%', '%p', '퍼센트'):
            out.append(('p', v, m.group(0)))
            continue
        if suf in ('bp', '베이시스포인트'):
            out.append(('bp', v, m.group(0)))
            continue
        if suf == '포인트':
            out.append(('n', v, m.group(0)))
            continue
        mult = 1
        if u1:
            mult = KMULT[u1]
            if u2:  # '1조 2천억' 꼴은 드묾 — 앞 단위만
                pass
        if not u1 and v in YEARS:
            continue
        out.append(('n', v * mult, m.group(0)))
    return out


def num_in(kind, v, pool):
    for k, x in pool:
        if kind == 'p' and k == 'bp' and abs(v * 100 - x) < 0.6:
            return True
        if kind == 'bp' and k == 'p' and abs(v / 100 - x) < 0.006:
            return True
        if kind == 'p' and k == 'n' and abs(v - x) < 1e-9:
            return True
        if k != kind and not (kind == 'n' and k in ('p', 'bp')):
            continue
        if x == v or (v and abs(x - v) / abs(v) < 0.011):
            return True
        if kind == 'n' and k == 'n' and v >= 1e8 and x < 1e4:  # 원문이 단위를 생략('call it 22 plus' = 220억 달러)
            for u in (1e9, 1e6, 1e12):
                if abs(v / u - x) < 1e-6 * max(1, x):
                    return True
        if kind == 'n' and k == 'n' and v >= 1e3:  # 반올림(3,890억 → 3,900억)
            if abs(x - v) / v < 0.03:
                return True
    return False


def num_check(ko_text, src_text):
    pool = en_numbers(src_text)
    ko = ko_numbers(ko_text)
    extra = [s for k, v, s in ko if not num_in(k, v, pool) and not (k == 'n' and v <= 10)]  # 1~10 맨숫자는 말(two parts 등)과 겹쳐 뺌
    key = {(k, v) for k, v in pool if k in ('p', 'bp')} | {(k, v) for k, v in pool if k == 'n' and v >= 1e6}
    kov = [(k, v) for k, v, _ in ko]
    got = sum(1 for k, v in key if num_in(k, v, kov))
    return extra, (got, len(key))


# ───────────── 인용 ─────────────
def quote_check(quote, loc, turns_by_loc, all_text_norm, block_locs=None):
    r = {'words': nwords(quote), 'match': False, 'loc_ok': False}
    r['len_ok'] = 3 <= r['words'] < 15
    q = norm(quote)
    if not q:
        return r
    t = turns_by_loc.get(loc)
    if t is not None and q in norm(t):
        r['match'] = r['loc_ok'] = True
        return r
    if block_locs:
        for l in block_locs:
            if q in norm(turns_by_loc.get(l, '')):
                r['match'], r['loc_ok'], r['loc_fix'] = True, True, l
                return r
    if q in all_text_norm:
        r['match'] = True
        for l, tx in turns_by_loc.items():
            if q in norm(tx):
                r['loc_fix'] = l
                break
    return r


def turn_index(c):
    tb = {}
    for t in c.get('prepared', []) + c.get('closing', []):
        tb[t['loc']] = t['text']
    for b in c.get('qa', []):
        tb[b['loc']] = ' '.join(t['text'] for t in b['turns'])
        for i, t in enumerate(b['turns']):
            tb[f"{b['loc']}.{i}"] = t['text']
    return tb, norm(' '.join(t for l, t in tb.items() if l.count('.') or not l.startswith('qa#')))


def ok_item(x):
    return x['quote']['match'] and x['quote']['len_ok'] and x['ko_ok'] and not x['num_extra']


def check_qa(c, d):
    tb, alln = turn_index(c)
    blocks = {b['n']: b for b in c.get('qa', [])}
    items = (d.get('result') or {}).get('qa') or []
    seen, rows = {}, []
    for it in items:
        n = it.get('n')
        b = blocks.get(n)
        row = {'n': n, 'problems': []}
        if b is None:
            row['problems'].append('없는 덩어리 번호')
            rows.append(row)
            continue
        seen[n] = seen.get(n, 0) + 1
        locs = [f"{b['loc']}.{i}" for i, t in enumerate(b['turns']) if t['kind'] == 'a']
        qc = quote_check(it.get('quote', ''), it.get('quote_loc', ''), tb, alln, locs)
        row['quote'] = qc
        if not qc['match']:
            row['problems'].append('인용이 원문과 다름')
        elif not qc['loc_ok']:
            row['problems'].append('인용이 이 문답 답에 없음')
        if not qc['len_ok']:
            row['problems'].append(f"인용 길이 {qc['words']}단어(3~14)")
        src = ' '.join(t['text'] for t in b['turns'])
        extra, (got, tot) = num_check((it.get('a_ko') or '') + ' ' + (it.get('q_ko') or ''), src)
        row['num_extra'], row['num_cover'] = extra, [got, tot]
        if extra:
            row['problems'].append('원문에 없는 숫자: ' + ', '.join(extra[:4]))
        a = it.get('a_ko') or ''
        row['ko_ok'] = bool(a.strip()) and hangul_ratio(a) > 0.5 and bool((it.get('q_ko') or '').strip())
        if not row['ko_ok']:
            row['problems'].append('요지가 비었거나 한국어가 아님')
        if re.search(r'(우리|저희|당사)(는|가|의|를|도|에게|에)|습니다[.\s]|입니다[.\s]', a + ' ' + (it.get('q_ko') or '') + ' '):
            row['problems'].append('1인칭·존댓말(3인칭 한다체 아님)')
        sents = len([s for s in re.split(r'(?<=[.다요음함])\s+', a.strip()) if s])
        row['a_sents'] = sents
        if tot >= 4 and got / tot < 0.4:
            row['problems'].append(f'원문 숫자 {tot}개 중 {got}개만 담음')
        if src.split().__len__() > 250 and sents < 3:
            row['problems'].append(f'답이 긴데 요지 {sents}문장')
        rows.append(row)
    missing = [n for n in blocks if n not in seen]
    dup = [n for n, k in seen.items() if k > 1]
    return rows, missing, dup


ITEM_TOPICS = set('가이던스 수요 공급 가격 이익률 경쟁 규제 자본배분 설비투자 고객 AI 중국 재고 제품 경영진 비용 성장 기타'.split())


def check_items(c, items):
    """질문 목록 초안 검사 → (통과 줄, 문제 줄, 빠진 덩어리)."""
    blocks = {b['n']: b for b in c.get('qa', [])}
    good, bad, seen = [], [], set()
    for it in items:
        n, q = it.get('n'), (it.get('q_ko') or '').strip()
        b = blocks.get(n)
        pr = []
        if b is None:
            pr.append('없는 덩어리 번호')
        else:
            src = ' '.join(t['text'] for t in b['turns'] if t['kind'] == 'q')
            extra, _ = num_check(q, src)
            if extra:
                pr.append('질문에 없는 숫자: ' + ', '.join(extra[:4]))
        if not (20 <= len(q) <= 200) or hangul_ratio(q) < 0.5:
            pr.append(f'요지 길이·한국어({len(q)}자)')
        if re.search(r'[A-Za-z][A-Za-z\'’,]*(?:\s+[A-Za-z][A-Za-z\'’,]*){6,}', q):
            pr.append('영어 문장 인용')
        if re.search(r'(우리|저희|당사)(는|가|의|를|도|에게|에)|습니다[.\s]|입니다[.\s]', q + ' '):
            pr.append('1인칭·존댓말')
        w = it.get('weight')
        if w not in (1, 2, 3):
            pr.append('weight 1~3 아님')
        x = {'n': n, 'k': it.get('k') or 1, 'topic': it.get('topic') if it.get('topic') in ITEM_TOPICS else '기타', 'weight': w if w in (1, 2, 3) else 2, 'q_ko': q}
        if pr:
            bad.append(dict(x, problems=pr))
        else:
            good.append(x)
            seen.add(n)
    missing = [n for n in blocks if n not in seen]
    good.sort(key=lambda x: (x['n'], x['k']))
    return good, bad, missing


def items_main(a, L):
    din = os.path.join(L, 'radar', 'calls_in')
    dout = os.path.join(L, 'radar', 'calls_ko', 'items')
    tot = [0, 0, 0]
    for p in sorted(glob.glob(os.path.join(a.items, '*.json'))):
        key = os.path.basename(p)[:-5]
        if a.keys and key not in a.keys:
            continue
        cp = os.path.join(din, key + '.json')
        if not os.path.exists(cp):
            print(key, '문답 원자료(calls_in) 없음 — 건너뜀')
            continue
        c = json.load(open(cp, encoding='utf-8'))
        d = json.load(open(p, encoding='utf-8'))
        good, bad, missing = check_items(c, d.get('items') or [])
        tot[0] += len(good); tot[1] += len(bad); tot[2] += len(missing)
        print(f"{key}: 질문 {len(good)}줄 통과 · 문제 {len(bad)} · 덩어리 {len(c['qa'])}개 중 빠짐 {missing or '없음'}"
              + ''.join(f"\n   n{x['n']}.{x['k']} {'; '.join(x['problems'])}" for x in bad[:5]))
        if a.write and good:
            os.makedirs(dout, exist_ok=True)
            json.dump({'key': key, 'ticker': c.get('ticker'), 'fq': c.get('fq'), 'call_date': c.get('call_date'), 'n_blocks': len(c['qa']),
                       'made_by': d.get('made_by') or 'B 실행기', 'checked_at': dt.datetime.now(KST).isoformat(timespec='seconds'),
                       'missing': missing, 'items': good}, open(os.path.join(dout, key + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'합계: 통과 {tot[0]} · 문제 {tot[1]} · 빠진 덩어리 {tot[2]}')


def check_card(c, d):
    tb, alln = turn_index(c)
    p = c.get('prev')
    ptb, palln = turn_index(p) if p else ({}, '')
    r = d.get('result') or {}
    out = {}
    for sec in ('prepared', 'claims', 'guide', 'changed'):
        rows = []
        for it in r.get(sec) or []:
            row = {'problems': []}
            if it.get('quote'):
                qc = quote_check(it['quote'], it.get('loc', ''), tb, alln)
                row['quote'] = qc
                if not qc['match']:
                    row['problems'].append('인용이 원문과 다름')
                if not qc['len_ok']:
                    row['problems'].append(f"인용 길이 {qc['words']}단어")
            elif sec != 'changed':
                row['problems'].append('인용 없음')
            if sec == 'changed' and it.get('prev_quote'):
                qc = quote_check(it['prev_quote'], it.get('prev_loc', ''), ptb, palln)
                row['prev_quote'] = qc
                if not qc['match']:
                    row['problems'].append('지난 분기 인용이 원문과 다름')
                if not qc['len_ok']:
                    row['problems'].append(f"지난 분기 인용 길이 {qc['words']}단어")
            if sec == 'changed' and not it.get('quote') and not it.get('prev_quote'):
                row['problems'].append('인용 둘 다 없음')
            if sec in ('prepared',):
                src = tb.get(it.get('loc', ''), '') or ' '.join(t['text'] for t in c.get('prepared', []))
                extra, _ = num_check(it.get('ko', ''), ' '.join(t['text'] for t in c.get('prepared', [])) + ' ' + src)
                row['num_extra'] = extra
                if extra:
                    row['problems'].append('원문에 없는 숫자: ' + ', '.join(extra[:4]))
            rows.append(row)
        out[sec] = rows
    return out


def fix_loc(it, qc, key='quote_loc'):
    if qc.get('loc_fix'):
        it[key] = qc['loc_fix']


def note_for(rows, missing, dup, part):
    lines = []
    if missing:
        lines.append(f'빠진 문답 덩어리 n={missing} — 모든 덩어리를 하나씩 써야 함')
    if dup:
        lines.append(f'중복된 n={dup}')
    for r in rows:
        if r.get('problems'):
            lines.append(f"n={r.get('n')}: " + '; '.join(r['problems']))
    if part == 'card':
        lines = rows
    return '\n'.join(lines[:40])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--keys', nargs='*')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--redo-plan')
    ap.add_argument('--min-pass', type=float, default=0.85, help='문답 통과 비율이 이보다 낮으면 다시 쓰기')
    ap.add_argument('--items', help='질문 목록 초안 폴더(<키>.json) — 검사해서 radar/calls_ko/items/로')
    a = ap.parse_args()
    L = os.path.realpath(a.ledger)
    if a.items:
        return items_main(a, L)
    din = os.path.join(L, 'radar', 'calls_in')
    ddr = os.path.join(L, 'radar', 'calls_ko', 'draft')
    keys = a.keys or sorted(os.path.basename(p)[:-5] for p in glob.glob(din + '/*.json'))
    report = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'keys': {}, 'gpt_vs_gemini': {}}
    plan = json.load(open(a.redo_plan)) if a.redo_plan else None
    for key in keys:
        c = json.load(open(os.path.join(din, key + '.json'), encoding='utf-8'))
        rec = {}
        best = {}
        for part in ('qa', 'card'):
            for who in ('gemini', 'gpt'):
                fs = sorted(glob.glob(os.path.join(ddr, f'{key}.{part}.{who}.v*.json')), key=lambda p: int(re.search(r'\.v(\d+)\.json$', p).group(1)) if re.search(r'\.v(\d+)\.json$', p) else 0)
                fs = [f for f in fs if not f.endswith('.err.json')]
                if not fs:
                    continue
                d = json.load(open(fs[-1], encoding='utf-8'))
                if isinstance(d.get('result'), list):  # 목록만 돌려준 답
                    r0 = d['result']
                    d['result'] = r0[0] if (len(r0) == 1 and isinstance(r0[0], dict) and (part == 'card' or 'qa' in r0[0])) else ({'qa': r0} if part == 'qa' else {})
                res = d.get('result') if isinstance(d.get('result'), dict) else {}
                if (part == 'qa' and not isinstance(res.get('qa'), list)) or (part == 'card' and not any(k in res for k in ('prepared', 'claims', 'changed', 'tone'))):
                    rec[f'{part}.{who}'] = {'bad_shape': str(res.get('error') or list(res)[:4])[:120]}
                    continue
                v = int(re.search(r'\.v(\d+)\.json$', fs[-1]).group(1))
                if part == 'qa':
                    rows, missing, dup = check_qa(c, d)
                    npass = sum(1 for r in rows if not r['problems'])
                    rec[f'qa.{who}'] = {'v': v, 'model': d.get('model'), 'n_blocks': len(c['qa']), 'n_items': len(rows), 'pass': npass,
                                        'missing': missing, 'dup': dup, 'bad': [r for r in rows if r['problems']]}
                    if who == 'gemini':
                        best['qa'] = (d, rows, missing, dup, v)
                    else:
                        best['qa_gpt'] = (d, rows, missing, dup, v)
                else:
                    cc = check_card(c, d)
                    bad = {s: [i for i, r in enumerate(rs) if r['problems']] for s, rs in cc.items()}
                    rec[f'card.{who}'] = {'v': v, 'model': d.get('model'), 'counts': {s: len(rs) for s, rs in cc.items()},
                                          'bad': {s: [(i, cc[s][i]['problems']) for i in ix] for s, ix in bad.items() if ix}}
                    if who == 'gemini':
                        best['card'] = (d, cc, v)
                    else:
                        best['card_gpt'] = (d, cc, v)
        # GPT 대조
        if 'qa' in best and 'qa_gpt' in best and 'pass' in rec.get('qa.gpt', {}):
            g, gr = best['qa'][0]['result']['qa'], best['qa_gpt'][0]['result']['qa']
            gm = {x.get('n'): x for x in g}
            same_topic, numj = 0, []
            for x in gr:
                y = gm.get(x.get('n'))
                if not y:
                    continue
                same_topic += (x.get('topic') == y.get('topic'))
                a1 = {(k, round(v, 3)) for k, v, _ in ko_numbers(x.get('a_ko', ''))}
                a2 = {(k, round(v, 3)) for k, v, _ in ko_numbers(y.get('a_ko', ''))}
                if a1 or a2:
                    numj.append(len(a1 & a2) / len(a1 | a2))
            report['gpt_vs_gemini'][key] = {
                'items': [len(g), len(gr)], 'topic_same': same_topic,
                'num_overlap_avg': round(sum(numj) / len(numj), 2) if numj else None,
                'pass': [rec['qa.gemini']['pass'], rec['qa.gpt']['pass']]}
        report['keys'][key] = rec
        # 다시 쓰기 계획
        if plan is not None:
            if 'qa' in best and key.split('-FY')[0] in PRE_QA:  # 문답 다시 쓰기는 미리 만드는 곳만
                d, rows, missing, dup, v = best['qa']
                npass = sum(1 for r in rows if not r['problems'])
                if missing or dup or (rows and npass / max(1, len(c['qa'])) < a.min_pass):
                    k2 = f'{key}.qa'
                    if plan['redo'].get(k2, {}).get('v', 1) <= v and v < 3:
                        plan['redo'][k2] = {'v': v + 1, 'who': 'gemini', 'note': note_for(rows, missing, dup, 'qa')}
            if 'card' in best:
                d, cc, v = best['card']
                probs = [f"{s}[{i}]: " + '; '.join(r['problems']) for s, rs in cc.items() for i, r in enumerate(rs) if r['problems']]
                total = sum(len(rs) for rs in cc.values())
                if total and len(probs) / total > 0.25 and v < 3:
                    k2 = f'{key}.card'
                    if plan['redo'].get(k2, {}).get('v', 1) <= v:
                        plan['redo'][k2] = {'v': v + 1, 'who': 'gemini', 'note': '\n'.join(probs[:30])}
        # 최종본 쓰기(통과한 칸만, 틀린 인용은 비움)
        if a.write and ('qa' in best or 'card' in best):
            d, rows, missing, dup, v = best.get('qa') or ({'result': {'qa': []}, 'model': None}, [], [], [], 0)
            rmap = {r.get('n'): r for r in rows}
            qa = []
            for it in sorted(d['result']['qa'], key=lambda x: x.get('n') or 0):
                r = rmap.get(it.get('n')) or {}
                if 'quote' not in r:
                    continue
                it = dict(it)
                fix_loc(it, r['quote'])
                qok = r['quote']['match'] and r['quote']['len_ok']
                if not qok:
                    it['quote'] = None
                it['check'] = {'quote': qok, 'num_extra': r.get('num_extra', []), 'num_cover': r.get('num_cover'), 'ok': not r['problems']}
                if r.get('num_extra'):
                    it['check']['note'] = '원문에서 못 찾은 숫자 있음'
                qa.append(it)
            fin = {'ticker': c.get('ticker'), 'fq': c.get('fq'), 'call_date': c.get('call_date'), 'src': c.get('src'),
                   'prev_src': (c.get('prev') or {}).get('src'), 'model': d.get('model'), 'draft_v': v,
                   'checked_at': report['at'], 'n_blocks': len(c['qa']), 'missing': missing, 'qa': qa,
                   'pre_qa': (c.get('ticker') or key.split('-FY')[0]) in PRE_QA,
                   'qa_style_ok': sum(1 for r in rows if any('1인칭' in p for p in r['problems'])) <= max(1, len(rows) // 10)}
            if 'card' in best:
                cd, cc, cv = best['card']
                res = dict(cd.get('result') or {})
                for sec, rs in cc.items():
                    keep = []
                    for it, r in zip(res.get(sec) or [], rs):
                        it = dict(it)
                        if 'quote' in r:
                            fix_loc(it, r['quote'], 'loc')
                            if not (r['quote']['match'] and r['quote']['len_ok']):
                                it['quote'] = None
                        if 'prev_quote' in r and not (r['prev_quote']['match'] and r['prev_quote']['len_ok']):
                            it['prev_quote'] = None
                        if r.get('num_extra'):
                            it['num_note'] = '원문에서 못 찾은 숫자: ' + ', '.join(r['num_extra'])
                        if sec == 'changed' and not it.get('quote') and not it.get('prev_quote'):
                            continue
                        keep.append(it)
                    res[sec] = keep
                for k in ('prepared', 'claims', 'changed', 'guide', 'watch', 'tone'):
                    if k in res:
                        fin[k] = res[k]
                fin['card_model'], fin['card_v'] = cd.get('model'), cv
            os.makedirs(os.path.join(L, 'radar', 'calls_ko'), exist_ok=True)
            json.dump(fin, open(os.path.join(L, 'radar', 'calls_ko', f'{key}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if a.write:
        json.dump(report, open(os.path.join(L, 'radar', 'calls_ko', '_check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if plan is not None:
        json.dump(plan, open(a.redo_plan, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 짧은 요약
    for key, rec in report['keys'].items():
        q = rec.get('qa.gemini') if 'pass' in rec.get('qa.gemini', {}) else None
        cd = rec.get('card.gemini') if 'counts' in rec.get('card.gemini', {}) else None
        if not q and not cd:
            continue
        s = f"{key}: "
        if q:
            s += f"문답 {q['pass']}/{q['n_blocks']} 통과(v{q['v']})" + (f" 빠짐 {q['missing']}" if q['missing'] else '')
        if cd:
            nb = sum(len(v) for v in cd['bad'].values())
            s += f" · 카드 칸 문제 {nb}/{sum(cd['counts'].values())}"
        if key in report['gpt_vs_gemini']:
            g = report['gpt_vs_gemini'][key]
            s += f" · GPT 대조 주제 일치 {g['topic_same']}/{g['items'][1]} 숫자 겹침 {g['num_overlap_avg']} 통과 {g['pass']}"
        print(s)


if __name__ == '__main__':
    main()
