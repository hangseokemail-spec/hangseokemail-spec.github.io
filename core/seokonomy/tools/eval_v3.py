#!/usr/bin/env python3
"""석코노미 평가 기록 — 호마다 같은 잣대로 재서 쌓는다(12/13 17:00 석스님 "주중에는 로직을 바꾸는 판단은 하지 않을 테니까
평가 툴도 만들어서 잘 기록해 두고"). 코드만(토큰 0). 바꾸는 판단은 주말 점검에서 이 기록을 보고 한다 — 이 도구는 아무것도 고치지 않는다.

재는 것(호 하나):
  관문      gate_v3 실패·경고 수, 탭별 분량이 목표 안인가, 추정 몫, 일간지 겹침
  근거      탭별 원문 수(refs), 본문 문단 가운데 원문 번호가 달린 몫, 원문 다양성(가장 많은 한 곳의 몫 — 쏠림)
  새로움    원문 가운데 그 주(호 날짜 전 14일) 안에 나온 몫
  숫자      숫자 자리 수, 출처 없는 숫자
  앞으로 볼 것  한 주·길목 줄 수, 다른 탭에 남은 것(0이어야)
  채점      check/judge-*.json 있으면 두 채점 점수·판정
  반응      feedback.jsonl의 그 호 반응(좋았다·보통·없었다)
  화면      --screen 이면 screen_v3 걸림 수
쓰는 곳: core/seokonomy/eval/<호 날짜>.json(그 호 전체) · eval/log.jsonl(한 줄 요약, 같은 호는 덮어씀) · eval/README.md(최근 8호 나란히)
쓰기: python3 core/seokonomy/tools/eval_v3.py [--date 2026-12-12] [--screen]
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SK = os.path.join(ROOT, 'core', 'seokonomy')
EV = os.path.join(SK, 'eval')
sys.path.insert(0, HERE)
NUM = re.compile(r'\[(\d+(?:\s*,\s*\d+)*)\]')
TOK = re.compile(r'\{\{\s*([^}\s]+)\s*\}\}')
# 주의 문턱(기록에 '주의'로만 표시 — 자동으로 고치지 않음). 깊이 탭은 한 회사를 깊게 보는 칸이라 쏠림·묵은 자료 주의에서 뺀다.
WARN = {'cite_share_min': 0.5, 'top_src_share_max': 0.5, 'fresh_min': 0.5, 'est_share_max': 0.30, 'daily_overlap_max': 0.30}


def jl(p, d=None):
    try:
        return json.load(open(p))
    except Exception:
        return d


def latest_date():
    ix = jl(os.path.join(SK, 'issues', 'index.json'), {})
    return (ix.get('issues') or [{}])[0].get('date')


def paras(tab):
    out = []
    for b in tab.get('blocks') or []:
        if b.get('t') in ('p', 'est', 'box'):
            t = b.get('text')
            out += t if isinstance(t, list) else [t or '']
    return [x for x in out if str(x).strip()]


def measure(doc, date):
    import gate_v3 as G
    g = G.check(doc, date)
    st = g.get('stats') or {}
    lens = st.get('length') or {}
    issue_day = dt.date.fromisoformat(date)
    out = {'date': date, 'issue': doc.get('issue'), 'title': doc.get('title'),
           'gate': {'ok': g['ok'], 'fails': len(g['fails']), 'warns': len(g['warns']),
                    'warn_rules': dict(Counter(w['rule'] for w in g['warns']))},
           'tabs': {}, 'flags': []}
    allrefs = []
    for t in doc.get('tabs') or []:
        tid = t['id']
        ps = paras(t)
        cited = sum(1 for p in ps if NUM.search(str(p)))
        refs = t.get('refs') or []
        allrefs += refs
        dates = [r.get('date') for r in refs if r.get('date')]
        fresh = sum(1 for d in dates if (issue_day - dt.date.fromisoformat(d[:10])).days <= 14) if dates else 0
        top = Counter(r.get('broker') for r in refs).most_common(1)
        watch = sum(len(b.get('rows') or []) for b in t.get('blocks') or [] if b.get('t') == 'watch')
        L = lens.get(tid) or {}
        row = {'name': t.get('name'), 'p': L.get('p'), 'est_share': L.get('est_share'), 'refs': len(refs),
               'cite_share': round(cited / len(ps), 2) if ps else None,
               'top_src': top[0][0] if top else None, 'top_src_share': round(top[0][1] / len(refs), 2) if refs else None,
               'fresh_share': round(fresh / len(dates), 2) if dates else None, 'watch_rows': watch,
               'daily_overlap': ((st.get('overlap') or {}).get('tabs') or {}).get(tid, {}).get('rate')}
        out['tabs'][tid] = row
        if watch and tid not in ('week', 'next'):
            out['flags'].append(f'{tid}: 앞으로 볼 것이 이 탭에 있다')
        if row['cite_share'] is not None and row['cite_share'] < WARN['cite_share_min'] and tid != 'week':
            out['flags'].append(f"{tid}: 원문 번호 달린 문단 {row['cite_share']:.0%} — 근거가 얇다")
        if tid != 'depth' and row['top_src_share'] and row['refs'] >= 6 and row['top_src_share'] > WARN['top_src_share_max']:
            out['flags'].append(f"{tid}: 원문 {row['refs']}편 중 {row['top_src']}의 몫 {row['top_src_share']:.0%} — 한 곳 쏠림")
        if tid != 'depth' and row['fresh_share'] is not None and row['refs'] >= 4 and row['fresh_share'] < WARN['fresh_min']:
            out['flags'].append(f"{tid}: 그 주 원문 {row['fresh_share']:.0%} — 묵은 자료가 많다")
        if (row['est_share'] or 0) > WARN['est_share_max']:
            out['flags'].append(f"{tid}: 추정 몫 {row['est_share']:.0%}")
        if (row['daily_overlap'] or 0) > WARN['daily_overlap_max']:
            out['flags'].append(f"{tid}: 일간지 문장 겹침 {row['daily_overlap']:.0%}")
    nums = doc.get('nums') or {}
    used = set(TOK.findall(json.dumps(doc.get('tabs'), ensure_ascii=False)))
    out['numbers'] = {'places': (st.get('numbers') or {}).get('places'), 'keys_used': len(used),
                      'no_src': sum(1 for k in used if k in nums and not str(nums[k].get('src') or '').strip())}
    out['sources'] = {'refs': len(allrefs), 'distinct': len({r.get('broker') for r in allrefs}),
                      'top': Counter(r.get('broker') for r in allrefs).most_common(3)}
    if out['numbers']['no_src']:
        out['flags'].append(f"숫자 {out['numbers']['no_src']}개에 출처가 없다")
    # 채점(페이블·안티그래비티)
    js = sorted(glob.glob(os.path.join(SK, 'check', f'judge-*{date}*.json')))
    out['judges'] = {}
    for f in js:
        j = jl(f, {})
        if isinstance(j, dict):
            out['judges'][os.path.basename(f)] = {k: j.get(k) for k in ('score', 'total', 'verdict', 'result') if k in j}
    # 독자 반응
    rx = Counter()
    try:
        for ln in open(os.path.join(SK, 'feedback.jsonl')):
            x = json.loads(ln)
            if x.get('issue_date', x.get('date')) == date and x.get('react'):
                rx[x['react']] += 1
    except Exception:
        pass
    out['reactions'] = dict(rx)
    out['gate_warns_sample'] = [f"{w['rule']} {w['where']}: {w['why']}" for w in g['warns'] if not w['rule'].startswith('⑧')][:8]
    return out


def screen(date):
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'screen_v3.py'), '--issue', date], capture_output=True, text=True, timeout=900)
        m = re.search(r'걸림 (\d+)', r.stdout)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def write_readme(rows):
    rows = sorted(rows, key=lambda r: r['date'])[-8:]
    tabs = ['week', 'depth', 'cross', 'core', 'next', 'ask', 'study']
    L = ['# 석코노미 평가 기록 — 최근 호 나란히',
         '',
         '`core/seokonomy/tools/eval_v3.py`가 호마다 같은 잣대로 잰 것(토큰 0). **주중에는 이것을 보고 로직을 바꾸지 않는다** — 주말 점검에서 석스님이 판단한다. 규칙 원본은 `core/seokonomy/SPEC.md`.',
         '',
         '| 호 | 관문 실패·경고 | 원문(곳) | 쏠림 1위 | 반응 | 주의 |', '|---|---|---|---|---|---|']
    for r in rows:
        top = r['sources']['top'][0] if r['sources']['top'] else ['', 0]
        L.append(f"| {r['date']} | {r['gate']['fails']}·{r['gate']['warns']} | {r['sources']['refs']}({r['sources']['distinct']}) | "
                 f"{top[0]} {top[1]} | {' '.join(f'{k}{v}' for k, v in r['reactions'].items()) or '—'} | {len(r['flags'])} |")
    L += ['', '## 탭별 — 원문 번호 달린 문단 몫 · 원문 수 · 그 주 원문 몫', '', '| 호 | ' + ' | '.join(tabs) + ' |', '|---|' + '---|' * len(tabs)]
    for r in rows:
        cells = []
        for t in tabs:
            x = r['tabs'].get(t) or {}
            cs = '—' if x.get('cite_share') is None else f"{x['cite_share']:.0%}"
            fs = '—' if x.get('fresh_share') is None else f"{x['fresh_share']:.0%}"
            cells.append(f"{cs} · {x.get('refs', 0)} · {fs}")
        L.append(f"| {r['date']} | " + ' | '.join(cells) + ' |')
    last = rows[-1] if rows else None
    if last:
        L += ['', f"## 최근 호({last['date']}) 주의", ''] + [f'- {f}' for f in last['flags']] + (['- 없음'] if not last['flags'] else [])
    open(os.path.join(EV, 'README.md'), 'w').write('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date')
    ap.add_argument('--screen', action='store_true')
    a = ap.parse_args()
    date = a.date or latest_date()
    doc = jl(os.path.join(SK, 'issues', f'{date}.json'))
    if not doc or doc.get('v') != 3:
        print(f'{date}: v3 호가 없다 — 평가하지 않음')
        return 1
    m = measure(doc, date)
    m['measured_at'] = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).strftime('%Y-%m-%dT%H:%M')
    if a.screen:
        m['screen_hits'] = screen(date)
        if m['screen_hits']:
            m['flags'].append(f"화면 검사 걸림 {m['screen_hits']}")
    os.makedirs(EV, exist_ok=True)
    json.dump(m, open(os.path.join(EV, f'{date}.json'), 'w'), ensure_ascii=False, indent=1)
    logp = os.path.join(EV, 'log.jsonl')
    rows = []
    if os.path.exists(logp):
        rows = [json.loads(x) for x in open(logp) if x.strip()]
    short = {k: m[k] for k in ('date', 'issue', 'gate', 'sources', 'reactions', 'flags', 'measured_at')}
    short['tabs'] = {t: {k: v for k, v in x.items() if k in ('refs', 'cite_share', 'fresh_share', 'top_src_share', 'p', 'watch_rows')} for t, x in m['tabs'].items()}
    rows = [r for r in rows if r['date'] != date] + [short]
    with open(logp, 'w') as f:
        for r in sorted(rows, key=lambda r: r['date']):
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    write_readme(rows)
    print(f"## 석코노미 평가 {date} — 관문 실패 {m['gate']['fails']}·경고 {m['gate']['warns']} · 원문 {m['sources']['refs']}편({m['sources']['distinct']}곳) · 주의 {len(m['flags'])}")
    for f in m['flags']:
        print('-', f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
