#!/usr/bin/env python3
"""아침 소화 1단계 합치기 — fast 일꾼 덩이 결과를 한 목록으로 (S2 2절 ① am 2, 계약 CONTRACT.md 1절).

    python3 core/brief/triage.py merge --in <덩이 결과 폴더> --out <merged.json> [--edition 2026-12-08]
    python3 core/brief/triage.py selftest

fast 일꾼 하나가 덩이(clean/<판>-am/chunk-N.jsonl) 하나를 읽고 `tri-N.jsonl`(또는 .json 목록)에 한 줄씩 쓴다:
    {"id":"<정리층 항목 id>","lv":"상|중|하","key":"주제 키(짧은 영문·한글)","axis":["semi"],"line":"55자 이내","src":"매체·소스 키","ind":"산업 키"}
merge가 하는 일(코드 — 판단 문장은 쓰지 않는다):
 1. 같은 주제 키(소문자·공백 없앰)를 한 묶음으로: members=항목 id들, lv=가장 높은 것, n=수, axis=합집합, line=55자 안에서 가장 긴 것.
 2. items = 상·중 묶음(상 먼저, n 많은 순) → judge가 사건 카드로.
 3. fringe_pool = 하·중 묶음 중 축 밖(axis 빈 것) → select.py fringe가 5건을 고름.
"""
import argparse, glob, json, os, re, sys

LV = {'상': 3, '중': 2, '하': 1, 'high': 3, 'mid': 2, 'low': 1}
AXES = ('ai', 'semi', 'cyber')
LINE_MAX = 55


def norm_key(k):
    return re.sub(r'[\s_\-·,./]+', '', str(k or '').lower())[:40]


def read_rows(folder):
    rows, bad = [], []
    for p in sorted(glob.glob(os.path.join(folder, 'tri-*.json*'))):
        try:
            if p.endswith('.jsonl'):
                for ln in open(p, encoding='utf-8'):
                    ln = ln.strip()
                    if ln:
                        rows.append(json.loads(ln))
            else:
                d = json.load(open(p, encoding='utf-8'))
                rows.extend(d if isinstance(d, list) else d.get('items', []))
        except Exception as e:
            bad.append(f'{os.path.basename(p)}: {type(e).__name__}')
    return rows, bad


def merge(rows):
    groups = {}
    for r in rows:
        if not isinstance(r, dict) or not r.get('id'):
            continue
        lv = LV.get(str(r.get('lv') or '').strip(), 1)
        key = norm_key(r.get('key')) or norm_key(r.get('line'))[:20] or r['id']
        g = groups.setdefault(key, {'key': key, 'members': [], 'lv': 0, 'axis': [], 'line': '', 'srcs': [], 'inds': []})
        if r['id'] not in g['members']:
            g['members'].append(r['id'])
        g['lv'] = max(g['lv'], lv)
        for a in r.get('axis') or []:
            if a in AXES and a not in g['axis']:
                g['axis'].append(a)
        line = str(r.get('line') or '').strip()[:LINE_MAX]
        if len(line) > len(g['line']):
            g['line'] = line
        if r.get('src') and r['src'] not in g['srcs']:
            g['srcs'].append(r['src'])
        if r.get('ind') and r['ind'] not in g['inds']:
            g['inds'].append(r['ind'])
    out = []
    for g in groups.values():
        g['n'] = len(g['members'])
        g['lv_name'] = {3: '상', 2: '중', 1: '하'}.get(g['lv'], '하')
        out.append(g)
    out.sort(key=lambda g: (-g['lv'], -g['n'], g['key']))
    items = [g for g in out if g['lv'] >= 2]
    fringe_pool = [g for g in out if g['lv'] <= 2 and not g['axis']]
    return {'items': items, 'fringe_pool': fringe_pool,
            'stats': {'rows': len(rows), 'groups': len(out), 'items': len(items), 'fringe_pool': len(fringe_pool),
                      'by_lv': {n: sum(1 for g in out if g['lv_name'] == n) for n in ('상', '중', '하')}}}


def selftest():
    rows = [
        {'id': 'a1', 'lv': '상', 'key': 'NVDA hearing', 'axis': ['ai'], 'line': '엔비디아 청문회', 'src': 'news:갑'},
        {'id': 'a2', 'lv': '중', 'key': 'nvda-hearing', 'axis': ['semi'], 'line': '엔비디아 청문회 일정 확정과 수출 통제 질의', 'src': 'news:을'},
        {'id': 'b1', 'lv': '하', 'key': '우유 가격', 'axis': [], 'line': '우유 가격 인상', 'src': 'news:병', 'ind': 'food'},
        {'id': 'c1', 'lv': '중', 'key': '해운 운임', 'axis': [], 'line': '해운 운임 반등', 'src': 'news:정', 'ind': 'shipping'},
        {'id': 'x', 'lv': '상'},  # key·line 없음 → id로
        {'lv': '상'},             # id 없음 → 버림
    ]
    m = merge(rows)
    top = m['items'][0]
    assert top['key'] == 'nvdahearing' and top['n'] == 2 and top['lv_name'] == '상' and set(top['axis']) == {'ai', 'semi'}, top
    assert len(top['line']) <= LINE_MAX
    assert [g['key'] for g in m['fringe_pool']] == ['해운운임', '우유가격'], m['fringe_pool']
    assert m['stats']['rows'] == 6 and m['stats']['groups'] == 4
    print('triage.py selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['merge', 'selftest'])
    ap.add_argument('--in', dest='src')
    ap.add_argument('--out')
    ap.add_argument('--edition')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if not a.src:
        sys.exit('--in <덩이 결과 폴더>가 필요하다')
    rows, bad = read_rows(a.src)
    doc = merge(rows)
    doc['edition'] = a.edition
    doc['bad'] = bad
    s = json.dumps(doc, ensure_ascii=False, indent=1)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, 'w', encoding='utf-8').write(s + '\n')
    else:
        print(s)
    st = doc['stats']
    print(f"합침: 줄 {st['rows']} → 묶음 {st['groups']}(상 {st['by_lv']['상']}·중 {st['by_lv']['중']}·하 {st['by_lv']['하']}), "
          f"카드 후보 {st['items']}, 변방 후보 {st['fringe_pool']}, 못 읽은 파일 {len(bad)}", file=sys.stderr)


if __name__ == '__main__':
    main()
