#!/usr/bin/env python3
"""석코노미 후보 카드 — 일간지가 판마다 0~2장 쌓고, 토요일 편집장이 순위를 매긴다 (석스님 2026-12-16 10:40 결정, 토큰 0·표준 라이브러리만).

왜: 주말에 한꺼번에 고르면 '화요일엔 작았는데 금요일에 커진 이야기'·날이 다른 자료 사이 연결·주 초 가설의 채점이 빠진다.
    카드 쓰는 자리(일간지 의장 08:20~08:40, 또는 공개 뒤 B 예약 — CARDS.md)가 그날 판만으로 카드를 남기고, 다음 판에서 새 사실이 나오면 증거를 덧붙인다.

쓰는 법:
  python3 core/seokonomy/tools/cards.py add   --date <판> --json <파일|->      # 새 카드(판당 최대 2장)
  python3 core/seokonomy/tools/cards.py evid  --id <카드 id> --json <파일|->   # 기존 카드에 지지·반대 증거 한 줄
  python3 core/seokonomy/tools/cards.py open  [--date <판>]                    # 아직 열린 카드 목록(증거 덧붙일 때 봄)
  python3 core/seokonomy/tools/cards.py week  --sat <토> [--out 파일]          # 그 주 카드 + 지난주에서 넘어온 안 쓴 카드
  python3 core/seokonomy/tools/cards.py check <파일>                           # 모양 검사만
  python3 core/seokonomy/tools/cards.py brief --date <판>                      # 그 판을 숫자 채운 글로(카드 쓰는 자리가 읽음)

카드 파일: core/seokonomy/cards/<판 날짜>.json = {"date", "cards": [카드…]}
카드 모양(필수 *):
  id*        K-<판 YYYYMMDD>-<n>  (add가 붙임)
  topic*     주제 한 줄(60자 안)
  point*     점 — 기대와 반대로 움직인 두 숫자·사실 한두 문장(날짜·출처 포함)
  line*      선 — [{fact, src, date}] 같은 원리가 보이는 다른 산업·다른 날의 사실 1개 이상
  principle* 원리 한 문장(principles.json에 있으면 id도 — "P-003 …")
  q*         열린 물음 하나
  hyp*       {text 가설, check 무엇을 보면 가려지나, by YYYY-MM-DD(석 달 안)}
  route      column|depth|cross|core|next (짐작)
  refs*      ["brief:<판>#hot<n>"|"brief:<판>#meaning"|…] 이 카드가 기댄 판 자리
  by         카드 쓴 자리(B 예약|편집장|시험)
  expires    이 날 뒤로는 주제로 쓰지 않음(기본 판+21일)
  evidence   [{date, dir: 지지|반대|새 갈래, fact, src, ref}] — evid가 덧붙임
금지: 보유·비중·계좌, 매수·매도 권유, 리포트 원문 문장 통째(우리 말로), 목표가 숫자.
"""
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CARDS = os.path.join(ROOT, 'core', 'seokonomy', 'cards')
WEEK = os.path.join(ROOT, 'core', 'seokonomy', 'week')
KST = dt.timezone(dt.timedelta(hours=9))
MAX_NEW = 2
ROUTES = {'column', 'depth', 'cross', 'core', 'next'}
DIRS = {'지지', '반대', '새 갈래'}
BAN = [(re.compile(r'보유 ?(종목|주식|중)|내 포트|우리 포트|계좌|평단'), '보유·계좌 말'),
       (re.compile(r'(사라|팔라|매수하라|매도하라|비중을 (늘|줄))'), '행동 권유'),
       (re.compile(r'목표가\s*[0-9]'), '목표가 숫자')]


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def read_json_arg(v):
    raw = sys.stdin.read() if v == '-' else (open(v, encoding='utf-8').read() if os.path.exists(v) else v)
    return json.loads(raw)


def arg(A, k, d=None):
    return A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else d


def day(s):
    return dt.date.fromisoformat(s)


def texts(c):
    out = [c.get('topic', ''), c.get('point', ''), c.get('principle', ''), c.get('q', '')]
    out += [x.get('fact', '') for x in c.get('line') or [] if isinstance(x, dict)]
    h = c.get('hyp') or {}
    out += [h.get('text', ''), h.get('check', '')]
    out += [x.get('fact', '') for x in c.get('evidence') or [] if isinstance(x, dict)]
    return ' '.join(str(t) for t in out)


def problems(c, date=None):
    """모양 검사 — 문제 목록(빈 목록이면 통과)."""
    p = []
    for k in ('topic', 'point', 'principle', 'q'):
        if not str(c.get(k) or '').strip():
            p.append(f'{k} 비었음')
    if len(str(c.get('topic') or '')) > 60:
        p.append('topic 60자 넘음')
    line = c.get('line')
    if not isinstance(line, list) or not line or not all(isinstance(x, dict) and x.get('fact') and x.get('src') for x in line):
        p.append('line은 [{fact, src, date}] 1개 이상')
    h = c.get('hyp')
    if not isinstance(h, dict) or not h.get('text') or not h.get('check') or not h.get('by'):
        p.append('hyp는 {text, check, by}')
    else:
        try:
            by = day(h['by'])
            base = day(date) if date else dt.date.today()
            if (by - base).days > 92:
                p.append('hyp.by가 석 달 밖')
        except Exception:
            p.append('hyp.by 날짜 모양(YYYY-MM-DD)')
    if not c.get('refs'):
        p.append('refs 비었음')
    if c.get('route') and c['route'] not in ROUTES:
        p.append(f'route는 {sorted(ROUTES)} 중')
    for e in c.get('evidence') or []:
        if not isinstance(e, dict) or e.get('dir') not in DIRS or not e.get('fact') or not e.get('date'):
            p.append('evidence 줄은 {date, dir: 지지|반대|새 갈래, fact, src}')
            break
    t = texts(c)
    for rx, why in BAN:
        if rx.search(t):
            p.append(f'금지: {why}')
    return p


def day_file(date):
    return os.path.join(CARDS, f'{date}.json')


def all_cards():
    for f in sorted(glob.glob(os.path.join(CARDS, '????-??-??.json'))):
        d = jload(f, {}) or {}
        for c in d.get('cards') or []:
            yield f, d.get('date'), c


def used_ids():
    """지난 고르기(pick.json cardrank)에서 주제로 쓰인 카드."""
    out = {}
    for f in glob.glob(os.path.join(WEEK, '*-pick.json')):
        pk = jload(f, {}) or {}
        for r in pk.get('cardrank') or []:
            if isinstance(r, dict) and r.get('used_as'):
                out[r.get('card')] = pk.get('sat')
    return out


def cmd_add(A):
    date = arg(A, '--date')
    if not date:
        sys.exit('--date <판> 필요')
    new = read_json_arg(arg(A, '--json', '-'))
    new = new if isinstance(new, list) else [new]
    f = day_file(date)
    doc = jload(f, {'date': date, 'cards': []})
    have = [c for c in doc['cards'] if c.get('by') != '시험']
    if len(have) + len(new) > MAX_NEW:
        sys.exit(f'판당 최대 {MAX_NEW}장 — 이미 {len(have)}장. 이어지는 이야기면 새 카드 대신 evid로 기존 카드에 덧붙인다')
    bad = []
    for c in new:
        c.setdefault('expires', (day(date) + dt.timedelta(days=21)).isoformat())
        c.setdefault('evidence', [])
        c['date'] = date
        pr = problems(c, date)
        if pr:
            bad.append(f"{c.get('topic', '?')[:30]}: {'; '.join(pr)}")
    if bad:
        sys.exit('막힘\n  ' + '\n  '.join(bad))
    n0 = len(doc['cards'])
    for i, c in enumerate(new, 1):
        c['id'] = f"K-{date.replace('-', '')}-{n0 + i}"
        doc['cards'].append(c)
    doc['made'] = dt.datetime.now(KST).isoformat(timespec='minutes')
    jsave(f, doc)
    print('카드 ' + ', '.join(c['id'] for c in new) + f' → {os.path.relpath(f, ROOT)}')


def cmd_evid(A):
    cid = arg(A, '--id')
    e = read_json_arg(arg(A, '--json', '-'))
    for f, _, c in all_cards():
        if c.get('id') == cid:
            doc = jload(f)
            for cc in doc['cards']:
                if cc.get('id') == cid:
                    cc.setdefault('evidence', []).append(e)
                    pr = problems(cc, doc.get('date'))
                    if pr:
                        sys.exit('막힘: ' + '; '.join(pr))
            jsave(f, doc)
            print(f'{cid} 증거 +1 ({e.get("dir")}) → {os.path.relpath(f, ROOT)}')
            return
    sys.exit(f'카드 없음: {cid}')


def open_cards(on):
    used = used_ids()
    out = []
    for _, d, c in all_cards():
        if c.get('by') == '시험' or c.get('id') in used:
            continue
        if day(c.get('expires') or d) >= on and day(d) <= on:
            out.append(c)
    return out


def cmd_open(A):
    on = day(arg(A, '--date', dt.datetime.now(KST).date().isoformat()))
    for c in open_cards(on):
        ev = c.get('evidence') or []
        print(f"{c['id']} | {c['topic']} | 증거 지지 {sum(e.get('dir') == '지지' for e in ev)}·반대 {sum(e.get('dir') == '반대' for e in ev)} | 가설 {c['hyp']['by']}까지")


def week_cards(sat):
    """그 주(일~토) 카드 + 지난 주에서 넘어온 안 쓴·안 끝난 카드. 정렬은 날짜순(순위는 편집장 몫)."""
    sat = day(sat) if isinstance(sat, str) else sat
    sun = sat - dt.timedelta(days=6)
    used = used_ids()
    this, carry = [], []
    for _, d, c in all_cards():
        if c.get('by') == '시험':
            continue
        cd = day(d)
        ev = c.get('evidence') or []
        row = dict(c, n_for=sum(e.get('dir') == '지지' for e in ev), n_against=sum(e.get('dir') == '반대' for e in ev),
                   n_branch=sum(e.get('dir') == '새 갈래' for e in ev), days_alive=(sat - cd).days)
        if sun <= cd <= sat:
            this.append(row)
        elif cd < sun and c.get('id') not in used and day(c.get('expires') or d) >= sat:
            row['carried'] = True
            carry.append(row)
    return {'sat': sat.isoformat(), 'n': len(this) + len(carry), 'this_week': this, 'carried': carry,
            'how': '편집장이 고르기 ①에서 select.json 100점 틀로 재고(카드라고 덧점 없음), 결과를 pick.json cardrank에 — prompts/editor.md'}


def cmd_week(A):
    sat = arg(A, '--sat')
    if not sat:
        sys.exit('--sat <토> 필요')
    out = week_cards(sat)
    p = arg(A, '--out')
    if p:
        jsave(p, out)
    print(f"카드 {sat} 주: 이번 주 {len(out['this_week'])}장 · 넘어온 {len(out['carried'])}장")
    if not p:
        print(json.dumps(out, ensure_ascii=False, indent=1))


def cmd_check(A):
    f = A[0] if A else None
    doc = jload(f) if f else None
    if not doc:
        sys.exit('파일을 못 읽음')
    cards = doc.get('cards') if isinstance(doc, dict) and 'cards' in doc else (doc if isinstance(doc, list) else [doc])
    bad = 0
    for c in cards:
        pr = problems(c, doc.get('date') if isinstance(doc, dict) else None)
        print(f"{'✗' if pr else '✓'} {c.get('id', '-')} {c.get('topic', '')[:40]}" + (f" — {'; '.join(pr)}" if pr else ''))
        bad += bool(pr)
    sys.exit(1 if bad else 0)


def cmd_brief(A):
    """잠긴 판(core/brief/locked/<판>.json, 없으면 editions/)을 숫자({{nX}})를 채운 읽기 글로."""
    date = arg(A, '--date')
    src = None
    for sub in ('locked', 'editions'):
        p = os.path.join(ROOT, 'core', 'brief', sub, f'{date}.json')
        if os.path.exists(p):
            src = jload(p)
            if (src or {}).get('front'):
                break
    if not src or not src.get('front'):
        sys.exit(f'판 없음: {date} (쉬는 날이면 카드도 없음)')
    nums = src.get('nums') or {}

    def r(t):
        if isinstance(t, list):
            return '\n'.join(r(x) for x in t)
        if isinstance(t, dict):
            return ' '.join(f'{k}: {r(v)}' for k, v in t.items() if isinstance(v, (str, list)))
        t = str(t or '')
        return re.sub(r'\{\{(n\d+)\}\}', lambda m: str((nums.get(m.group(1)) or {}).get('d') or m.group(0)), t)
    fr = src['front']
    out = [f'# 일간지 {date} 판' + (' (잠긴 판)' if src.get('locked_at') else '')]
    m = fr.get('meaning') or {}
    out.append('## 총평\n' + r(m.get('line') or m.get('title') or '') + '\n' + r(m.get('why') or m.get('body') or ''))
    for h in fr.get('hot') or []:
        out.append(f"## {h.get('rank')}. {r(h.get('title'))}  [축 {','.join(h.get('axis') or []) or (h.get('window') or '-')}]")
        for k, lab in (('fact', '사실'), ('meaning', '뜻'), ('wrong_if', '틀리려면'), ('watch', '볼 것')):
            if h.get(k):
                out.append(f'- {lab}: ' + r(h[k]))
    for k, lab in (('contra', '반대 시각'), ('preds', '예측'), ('cal_look', '일정')):
        if fr.get(k):
            out.append(f'## {lab}\n' + r(json.dumps(fr[k], ensure_ascii=False))[:3000])
    print('\n'.join(out))


def main():
    A = sys.argv[1:]
    if not A:
        print(__doc__)
        return
    cmd = {'add': cmd_add, 'evid': cmd_evid, 'open': cmd_open, 'week': cmd_week, 'check': cmd_check, 'brief': cmd_brief}.get(A[0])
    if not cmd:
        sys.exit(f'모르는 명령: {A[0]}')
    cmd(A[1:])


if __name__ == '__main__':
    main()
