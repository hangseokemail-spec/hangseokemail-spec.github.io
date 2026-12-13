#!/usr/bin/env python3
"""석코노미 원문 번호 자동 달기(12/13 16:13 석스님 "이런 인용은 다음에는 코드로 쉽게 자동화").

글쓴이(편집장·작가 프롬프트)는 원문 주소를 찾지 않는다. 인용한 문장 끝에 꼬리표만 단다:
    [@하나증권 11/23]            증권사·기관 + 날짜
    [@스티펠 12/09 마벨]          같은 날 여러 편이면 제목 낱말 하나 더
    [@브리프 12/10]              석스 브리프 그날 판
    [@FRED BAMLH0A0HYM2]         고정 원천(core/seokonomy/refs_fixed.json의 열쇠)
    [@넷앱 12/01 실적 설명회]      회사 실적 설명회 — 실적 레이더·고정 원천에서
이 도구가 꼬리표를 원문 목록에서 찾아 탭마다 [1]·[2]… 번호로 바꾸고 탭의 refs(n·broker·date·title·url)를 채운다.
같은 원문은 같은 번호, 번호는 처음 나온 순서, 이미 refs가 있으면 그 뒤 번호부터. 못 찾은 꼬리표는 글에서 지우고 보고한다(발행을 막지 않음).

원문 목록(찾는 순서):
  1. 공개 자료 풀 — core/brief/lens/*.json의 근거 카드(src '증권사 · 제목', date, url): 국내 리포트·기관 보고서
  2. core/seokonomy/refs_fixed.json — 자주 쓰는 고정 원천(FRED 계열, 연준 보고서, EIA 단기 전망, 브리프 판 주소 틀 등)
  3. --extra <파일> (여러 번) — 비공개 목록. 해외 리서치 PDF(드라이브 '글로벌' 폴더)처럼 주소를 공개 저장소에 둘 수 없는 것.
     만드는 법: 제작 대화가 드라이브 도구로 폴더 목록을 읽어 [{broker,date,title,url}]로 /tmp 등에 쓴다(저장소에 넣지 않는다).
다 단 뒤에는 반드시 refs_lock.mjs(공개 열쇠 — 비밀번호 필요 없음)로 주소를 잠근다(공개 원고에 주소를 남기지 않는다).

쓰기: python3 core/seokonomy/tools/refs_auto.py <호.json> [--extra 비공개목록.json …] [--out 결과.json] [--dry]
      --out을 안 주면 같은 파일을 고친다. 결과의 url은 refs_lock이 지운다.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
TAG = re.compile(r'\[@([^\]\n]{1,80})\]')
NUM = re.compile(r'\[(\d+(?:\s*,\s*\d+)*)\]')
DATE = re.compile(r'^(?:(\d{4})[-./])?(\d{1,2})[-./](\d{1,2})$')
# 같은 곳을 부르는 여러 이름(왼쪽 = 꼬리표에 쓴 말, 오른쪽 = 목록에서 찾을 말)
ALIAS = {
    '브리프': '석스 브리프', 'JP모건': 'JP모간', 'JP모간': 'JP모간', 'JPM': 'JP모간', '모건스탠리': '모간스탠리', 'MS': '모간스탠리',
    '연준': '연준', 'Fed': '연준', 'EIA': '에너지정보청', 'GAO': '회계감사원', '한투': '한국투자증권', 'BofA': 'BofA',
}
TEXT_KEYS = ('text', 'left', 'right', 'items', 'rows', 'what', 'if', 'else', 'short', 'teaser')


def norm(s):
    return re.sub(r'[\s·・()\[\]「」『』"\'.,]', '', str(s or '')).lower()


def load_pool(extra):
    pool = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'core', 'brief', 'lens', '*.json'))):
        try:
            s = json.load(open(f))
        except Exception:
            continue
        stack = [s]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                if x.get('url') and x.get('src') and str(x['url']).startswith('http'):
                    who, _, title = str(x['src']).partition(' · ')
                    pool.append({'broker': who.strip(), 'title': title.strip() or who.strip(), 'date': str(x.get('date') or '')[:10], 'url': x['url'], 'from': 'lens'})
                stack.extend(x.values())
            elif isinstance(x, list):
                stack.extend(x)
    fixed = os.path.join(ROOT, 'core', 'seokonomy', 'refs_fixed.json')
    fx = json.load(open(fixed)) if os.path.exists(fixed) else {}
    for f in extra or []:
        for r in json.load(open(f)):
            if r.get('url'):
                pool.append({**r, 'from': os.path.basename(f)})
    seen, out = set(), []
    for r in pool:
        k = (r['url'], r.get('date'))
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out, fx


def parse_tag(tag, year):
    toks = tag.split()
    who, date, words = [], '', []
    for t in toks:
        m = DATE.match(t)
        if m and not date:
            date = f"{m.group(1) or year}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        elif not date and not words:
            who.append(t)
        else:
            words.append(t)
    w = ' '.join(who)
    return ALIAS.get(w, w), date, words


def resolve(tag, pool, fx, year):
    raw = tag.strip()
    if raw in fx.get('keys', {}):                     # 고정 원천 열쇠
        return dict(fx['keys'][raw])
    who, date, words = parse_tag(raw, year)
    if who in ('석스 브리프',) and date and fx.get('brief'):
        return {'broker': '석스 브리프', 'date': date, 'title': f"{int(date[5:7])}/{int(date[8:10])} 판", 'url': fx['brief'].format(date=date)}
    nw = norm(who)
    best, score, tie = None, 0, 0
    for r in pool:
        if nw not in norm(r.get('broker')) and nw not in norm(r.get('title')):
            continue
        sc = 1
        if date:
            if r.get('date') != date:
                continue
            sc += 2
        hit = sum(1 for w in words if norm(w) in norm(r.get('title')))
        if words and not hit:
            continue
        sc += hit
        if sc > score:
            best, score, tie = r, sc, 0
        elif sc == score and best and r['url'] != best['url']:
            tie += 1
    if best:
        out = {k: best[k] for k in ('broker', 'date', 'title', 'url') if best.get(k)}
        if tie:
            out['_tie'] = tie + 1
        return out
    return None


def walk_strings(b, fn):
    """블록 안 글자 칸을 fn으로 바꾼다(표 칸·목록 칸 포함)."""
    if isinstance(b, str):
        return fn(b)
    if isinstance(b, list):
        return [walk_strings(x, fn) for x in b]
    if isinstance(b, dict):
        return {k: (walk_strings(v, fn) if k in TEXT_KEYS or isinstance(v, (dict, list)) else v) for k, v in b.items()}
    return b


def run(doc, pool, fx):
    year = str(doc.get('date', '2026'))[:4]
    rep = {'linked': {}, 'missing': []}
    for t in doc.get('tabs', []):
        refs = t.setdefault('refs', [])
        byurl = {r.get('url'): r['n'] for r in refs if r.get('url')}
        nxt = [max([r['n'] for r in refs] or [0]) + 1]

        def fix(s, tid=t['id']):
            def one(m):
                parts = [p.strip() for p in m.group(1).split(';') if p.strip()]
                ns = []
                for p in parts:
                    r = resolve(p, pool, fx, year)
                    if not r:
                        rep['missing'].append(f'{tid}: [@{p}]')
                        continue
                    if r.pop('_tie', 0):
                        rep['missing'].append(f"{tid}: [@{p}] 후보가 여럿 — 「{r.get('title')}」로 골랐다(제목 낱말을 더 달면 정확)")
                    if r['url'] not in byurl:
                        byurl[r['url']] = nxt[0]
                        refs.append({'n': nxt[0], **r})
                        nxt[0] += 1
                    if byurl[r['url']] not in ns:
                        ns.append(byurl[r['url']])
                return f"[{','.join(map(str, ns))}]" if ns else ''
            return TAG.sub(one, s)
        t['blocks'] = walk_strings(t.get('blocks', []), fix)
        for k in ('lead', 'dek'):
            if isinstance(t.get(k), str):
                t[k] = fix(t[k])
        if not refs:
            t.pop('refs')
        rep['linked'][t['id']] = len(refs)
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('issue', nargs='?', help='호 원고(없으면 --hold)')
    ap.add_argument('--hold', action='store_true', help='core/seokonomy/hold/ 가장 늦은 토요일 원고')
    ap.add_argument('--global-rclone', action='store_true', help='드라이브 「AI/원장 보관/리포트/글로벌」 목록을 원문 목록에 더함(서버)')
    ap.add_argument('--extra', action='append')
    ap.add_argument('--out')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.hold and not a.issue:
        hs = sorted(glob.glob(os.path.join(ROOT, 'core', 'seokonomy', 'hold', '20*', 'seokonomy.json')))
        if not hs:
            print('hold 원고 없음 — 할 일 없음')
            return 0
        a.issue = hs[-1]
    doc = json.load(open(a.issue))
    pool, fx = load_pool(a.extra)
    if a.global_rclone:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
        import src_ledger
        pool += src_ledger.global_rclone()
    rep = run(doc, pool, fx)
    print(f"## 원문 번호 자동 달기 — 원문 목록 {len(pool)}편 · 탭별 링크 " + ', '.join(f'{k} {v}' for k, v in rep['linked'].items()))
    for m in rep['missing']:
        print('- 못 찾음(글에서 꼬리표 지움):', m)
    if not a.dry:
        json.dump(doc, open(a.out or a.issue, 'w'), ensure_ascii=False, indent=1)
        print('다음: node core/seokonomy/tools/refs_lock.mjs', a.out or a.issue)
    return 0


if __name__ == '__main__':
    sys.exit(main())
