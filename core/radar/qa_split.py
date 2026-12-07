#!/usr/bin/env python3
"""실적 레이더 v2 — 녹취록을 '준비 발언 + 문답(질문 하나 = 한 덩어리)'으로 나눈다(코드, AI 0).

읽는 것(둘 다 비공개 seoks-ledger):
  ① digest/calls/<날짜>-<티커>.json  (sections.prepared/qa — 서버 수집기·계정 B 드라이브 원자료 정리본)
  ② radar/raw/transcripts/<티커>-FY<yy>Q<q>.json  (ROIC 녹취 — turns[{loc,speaker,text}])
쓰는 것: <ledger>/radar/calls_in/<티커>-FY<연도>Q<분기>.json
  {ticker, fq, call_date, src, prepared:[{loc,speaker,role,text}], qa:[{n,loc,asker,firm,turns:[{loc,speaker,role,kind:q|a,text}]}],
   closing:[…], prev:{fq, call_date, src, prepared, qa}(지난 분기 — 달라진 말 비교용, 있으면)}

  python3 core/radar/qa_split.py --ledger <seoks-ledger> NVDA MSFT ...      # 최신 콜 + 직전 콜
  python3 core/radar/qa_split.py --ledger <L> --pick CRM=raw:CRM-FY27Q3 --prev CRM=digest:2026-08-26-CRM
표준 라이브러리만.
"""
import argparse, glob, json, os, re, sys

EXEC_ROLE = re.compile(r'(?i)\b(CEO|CFO|COO|CTO|President|Officer|Chair|Chairman|Vice President|VP|Investor Relations|IR\b|Head|Director|Treasurer|Founder|Controller|Secretary|Executive|Manager|General Counsel|Partner)\b')
OP_INTRO = re.compile(
    r"(?:question|questions|line)\s+(?:will\s+)?(?:come|comes|is|is coming|will be)?\s*(?:from|of)\s+(?:the\s+line\s+of\s+)?"
    r"([A-Z][A-Za-z.'\-]+(?:\s+[A-Z][A-Za-z.'\-]+){0,3})\s*(?:,\s*|\s+)(?:with|from|of|at)\s+(?:the\s+)?"
    r"((?:[A-Z]\.)+(?:\s?[A-Z][\w&'\-]*)*|[A-Z0-9][\w&'\-]*(?:\s+(?:of|and|&|de|du|la|[A-Z0-9][\w&'\-]*|(?:[A-Z]\.)+))*)")
FIRM_TAIL = re.compile(r'\s+(?:Please|Your|You|Go|The|Proceed|Line|Over)\b.*$|\s+(?:of|and|&|de)$')
CLOSE = re.compile(r"(?i)(no further questions|no more questions|concludes (?:our|the|today)|end of (?:our|the) (?:question|Q&A)|turn the (?:call|conference|floor) back|closing remarks|that'?s all the time)")


def norm_name(s):
    return re.sub(r'[^a-z]', '', (s or '').lower())


def same_person(a, b):
    a, b = norm_name(a), norm_name(b)
    if not a or not b:
        return False
    if a == b:
        return True
    # 'Joe Moore' vs 'Joseph Moore' — 성(마지막 낱말)과 첫 글자
    return False


def last_name(s):
    w = re.findall(r'[A-Za-z]+', s or '')
    return w[-1].lower() if w else ''


def is_operator(sp, role):
    return (sp or '').strip().lower() in ('operator', 'moderator', 'conference operator') or (role or '').lower() == 'operator'


def load_digest(path):
    d = json.load(open(path, encoding='utf-8'))
    secs = d.get('sections') or {}
    pre = [{'loc': f'prepared#{i}', 'speaker': t.get('speaker', ''), 'role': t.get('role', ''), 'text': t.get('text', '')}
           for i, t in enumerate(secs.get('prepared', []))]
    qa = [{'loc': f'qa#{i}', 'speaker': t.get('speaker', ''), 'role': t.get('role', ''), 'text': t.get('text', '')}
          for i, t in enumerate(secs.get('qa', []))]
    meta = {'fq': d.get('fiscal_q'), 'call_date': d.get('call_date'), 'src': 'digest/calls/' + os.path.basename(path),
            'source_name': d.get('source'), 'kind': d.get('call_kind'), 'q_check': d.get('q_check')}
    return meta, pre, qa


def load_raw(path):
    d = json.load(open(path, encoding='utf-8'))
    pre, qa = [], []
    for t in d.get('turns', []):
        x = {'loc': t['loc'], 'speaker': t.get('speaker', ''), 'role': t.get('role', ''), 'text': t.get('text', '')}
        (qa if t['loc'].startswith('qa#') else pre).append(x)
    fq = d.get('fq', '')
    m = re.match(r'FY(\d{2,4})Q(\d)', fq)
    if m:
        y = int(m.group(1))
        fq = f'FY{2000 + y if y < 100 else y}Q{m.group(2)}'
    meta = {'fq': fq, 'call_date': d.get('date'), 'src': 'radar/raw/transcripts/' + os.path.basename(path),
            'source_name': 'ROIC', 'kind': 'earnings'}
    return meta, pre, qa


def split(pre, qa):
    """문답을 질문 덩어리로 나눈다. 반환: (qa_blocks, closing, pre_extra)"""
    execs = set()
    for t in pre:
        if not is_operator(t['speaker'], t['role']) and 'analyst' not in (t['role'] or '').lower():
            execs.add(norm_name(t['speaker']))
    for t in qa:
        r = t['role'] or ''
        if r and 'analyst' not in r.lower() and EXEC_ROLE.search(r):
            execs.add(norm_name(t['speaker']))
    exec_last = {last_name(t['speaker']) for t in pre + qa if norm_name(t['speaker']) in execs}
    named = {}  # 운영자가 부른 사람 → 소속
    for t in qa:
        if is_operator(t['speaker'], t['role']):
            for m in OP_INTRO.finditer(t['text']):
                named[last_name(m.group(1))] = (m.group(1).strip(), FIRM_TAIL.sub('', m.group(2).strip()).rstrip('.,'))

    def kind(t):
        r = (t['role'] or '').lower()
        if 'analyst' in r:
            return 'q'
        n = norm_name(t['speaker'])
        if n in execs:
            return 'a'
        if last_name(t['speaker']) in named and last_name(t['speaker']) not in exec_last:
            return 'q'
        if r and EXEC_ROLE.search(r):
            return 'a'
        if n in ('unknownanalyst', 'unidentifiedanalyst', 'unknownparticipant', 'participant', 'unidentifiedparticipant'):
            return 'q'
        if n.startswith('unknownexecutive') or n.startswith('unidentifiedcompany') or n.startswith('unknownattendee'):
            return 'a'
        return 'q'  # 준비 발언에 없던 사람은 질문자로 본다

    blocks, closing, pre_extra = [], [], []
    cur, pending, closed = None, None, False
    for t in qa:
        if is_operator(t['speaker'], t['role']):
            m = OP_INTRO.search(t['text'])
            if m:
                pending = (m.group(1).strip(), FIRM_TAIL.sub('', m.group(2).strip()).rstrip('.,'))
                closed = False
            elif CLOSE.search(t['text']) and blocks:
                closed = True
            continue
        if not t['text'].strip():
            continue
        k = kind(t)
        if closed and k == 'a':
            closing.append(t)
            continue
        if k == 'q':
            closed = False
            new = cur is None or (cur['has_a'] and not same_person(cur['asker'], t['speaker']))
            if cur is not None and not new and not same_person(cur['asker'], t['speaker']) and cur['asker']:
                new = True  # 다른 애널리스트가 바로 이어 물음
            if new:
                asker, firm = t['speaker'], ''
                r = t['role'] or ''
                if '—' in r:
                    firm = r.split('—', 1)[1].strip()
                elif ' - ' in r:
                    firm = r.split(' - ', 1)[1].strip()
                if pending and (last_name(pending[0]) == last_name(t['speaker']) or not firm):
                    if last_name(pending[0]) == last_name(t['speaker']):
                        firm = firm or pending[1]
                if not firm and last_name(t['speaker']) in named:
                    firm = named[last_name(t['speaker'])][1]
                cur = {'asker': asker, 'firm': firm, 'turns': [], 'has_a': False}
                blocks.append(cur)
                pending = None
            cur['turns'].append(dict(t, kind='q'))
        else:
            if cur is None:
                pre_extra.append(t)
                continue
            cur['turns'].append(dict(t, kind='a'))
            cur['has_a'] = True
    out = []
    for i, b in enumerate(blocks, 1):
        if not b['has_a']:
            continue
        out.append({'n': len(out) + 1, 'loc': f'qa#{len(out) + 1}', 'asker': b['asker'], 'firm': b['firm'], 'turns': b['turns']})
    return out, closing, pre_extra


def pack(meta, pre, qa):
    blocks, closing, pre_extra = split(pre, qa)
    prepared = [t for t in pre + pre_extra if not is_operator(t['speaker'], t['role']) and t['text'].strip()]
    return dict(meta, prepared=prepared, qa=blocks, closing=closing,
                stats={'prepared': len(prepared), 'qa': len(blocks),
                       'qa_words': sum(len(x['text'].split()) for b in blocks for x in b['turns']),
                       'prepared_words': sum(len(x['text'].split()) for x in prepared)})


def calls_for(ledger, tk):
    fs = sorted(glob.glob(os.path.join(ledger, 'digest', 'calls', f'????-??-??-{tk}.json')))
    return fs


def load(ledger, spec):
    kind, name = spec.split(':', 1)
    if kind == 'raw':
        return load_raw(os.path.join(ledger, 'radar', 'raw', 'transcripts', name + ('' if name.endswith('.json') else '.json')))
    return load_digest(os.path.join(ledger, 'digest', 'calls', name + ('' if name.endswith('.json') else '.json')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--pick', action='append', default=[], help='TK=raw:<이름> | TK=digest:<이름> (이번 분기 콜 지정)')
    ap.add_argument('--prev', action='append', default=[], help='TK=raw:… | TK=digest:… | TK=none (직전 분기 콜 지정)')
    ap.add_argument('--fq', action='append', default=[], help='TK=FY2027Q3 (분기 이름이 틀린 원자료 바로잡기)')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('tickers', nargs='*')
    a = ap.parse_args()
    picks = dict(x.split('=', 1) for x in a.pick)
    prevs = dict(x.split('=', 1) for x in a.prev)
    fqs = dict(x.split('=', 1) for x in a.fq)
    outd = os.path.join(a.ledger, 'radar', 'calls_in')
    os.makedirs(outd, exist_ok=True)
    for tk in a.tickers or list(picks):
        fs = calls_for(a.ledger, tk)
        cur_spec = picks.get(tk) or (f'digest:{os.path.basename(fs[-1])}' if fs else None)
        if not cur_spec:
            print(tk, '녹취 없음')
            continue
        meta, pre, qa = load(a.ledger, cur_spec)
        if tk in fqs:
            meta['fq_orig'], meta['fq'] = meta['fq'], fqs[tk]
        cur = pack(meta, pre, qa)
        pv = prevs.get(tk)
        if pv is None:
            older = [f for f in fs if meta['call_date'] and os.path.basename(f)[:10] < meta['call_date']]
            pv = f'digest:{os.path.basename(older[-1])}' if older else 'none'
        prev = None
        if pv != 'none':
            pm, pp, pq = load(a.ledger, pv)
            prev = pack(pm, pp, pq)
        cur['ticker'] = tk
        cur['prev'] = prev
        fq = cur.get('fq') or 'FY0000Q0'
        st = cur['stats']
        warn = []
        if st['qa'] < 4:
            warn.append('문답 적음')
        if st['prepared_words'] < 800:
            warn.append('준비 발언 짧음')
        print(f"{tk} {fq} {cur.get('call_date')} 문답 {st['qa']}개({st['qa_words']}단어) 준비 {st['prepared']}({st['prepared_words']}단어)"
              f" · 직전 {prev and prev.get('fq')} {prev and prev.get('call_date')} {' '.join(warn)}")
        if not a.dry:
            json.dump(cur, open(os.path.join(outd, f'{tk}-{fq}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
