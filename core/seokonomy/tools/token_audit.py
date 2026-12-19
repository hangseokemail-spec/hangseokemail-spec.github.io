#!/usr/bin/env python3
"""석코노미 숫자 칸 → 토큰으로 옮길 수 있나 세기 (12/20 07:51 석스님 "이미 있는거에서 가져와야지 왜 따로 가져와서 일을 2번하는거야?").

판의 nums 칸(손 숫자 — 토큰 없음)마다 세 갈래로 나눈다:
  풀    — 출처가 공동 풀 계열(시세·FRED·야후 추정·업종 점검 계산): ⟦series|measure|fmt⟧로 옮길 수 있음. 값 대조는 풀이 있는 서버에서(--verify).
  카드  — 실적 레이더 넘김 묶음(radar/handoff.json) 숫자에 같은 값이 있음: ⟦radar:<티커>|<칸>|fmt⟧로 옮김.
          또는 레이더 보도자료 숫자(core/radar/press_numbers.json)에 있음(press: — 토큰 길은 다음 단계).
          레이더 카드의 글(left·changed·guide·said_vs_done·bneck·warnings)에 그 숫자가 들어 있으면 '카드(글)' — 칸 토큰이 아직 없는 값.
  없음  — 어디에도 없음: 원고에 적지 말고 먼저 공동 풀에 넣는 수집 일감으로.
    python3 core/seokonomy/tools/token_audit.py --issue 2026-12-19 [--json out.json] [--verify]
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
POOL_SRC = ('야후', '일봉 시세', '시세', '종가', '등락률', 'FRED', '업종 점검', '야후 증권사 추정', '석스 브리프')   # 풀 계열에서 계산한 칸
KO_ALIAS = {'자빌': 'JBL', '오라클': 'ORCL', '마이크론': 'MU', '엔비디아': 'NVDA', '레나': 'LEN', '구글': 'GOOGL', '메타': 'META',
            '애브비': 'ABBV', '리제네론': 'REGN', '암젠': 'AMGN', '모더나': 'MRNA', 'KKR': 'KKR', '아폴로': 'APO', '블랙록': 'BLK',
            '마이크로소프트': 'MSFT', '아마존': 'AMZN', '코스트코': 'COST', '브로드컴': 'AVGO', '어도비': 'ADBE'}


def nums_text(v):
    """칸 값의 비교용 숫자 글 여러 꼴(20 → '20', '20.0')."""
    out = set()
    try:
        f = float(str(v).replace(',', ''))
    except (TypeError, ValueError):
        return out
    for nd in (0, 1, 2):
        s = f'{f:.{nd}f}'
        out.add(s)
        out.add(f'{f:,.{nd}f}')
    if f == int(f):
        out.add(str(int(f)))
    return {x for x in out if x not in ('0', '0.0', '0.00')}


def radar_by_ko(items):
    by = {}
    for it in items:
        by.setdefault(it.get('t'), []).append(it)
        if it.get('ko'):
            by.setdefault(it['ko'], []).append(it)
    return by


def press_hit(names, want, press):
    """레이더 보도자료 숫자(core/radar/press_numbers.json — 분기마다 매출·EPS·성장률)에 같은 값이 있나."""
    for n in names:
        t = KO_ALIAS.get(n, n)
        for q, x in sorted(((press.get(t) or {}) if isinstance(press.get(t), dict) else {}).items(), reverse=True):
            for k, y in (x or {}).items() if isinstance(x, dict) else []:
                if k not in ('v', 'filed', 'at') and isinstance(y, (int, float)) and not isinstance(y, bool) and want & nums_text(y):
                    return f'press:{t}@{q}|{k}'
    return None


def classify(cell, rad, press=None):
    src = str(cell.get('src') or '')
    lab = str(cell.get('label') or '')
    if any(k in src for k in POOL_SRC):
        return '풀', None
    names = [k for k in list(KO_ALIAS) + list({i.get('ko') for v in rad.values() for i in v if i.get('ko')}) if k and (k in src or k in lab)]
    want = nums_text(cell.get('v'))
    for n in names:
        for it in rad.get(n, []) + rad.get(KO_ALIAS.get(n, ''), []):
            for box in ('numbers', 'reaction'):
                for k, x in (it.get(box) or {}).items():
                    if isinstance(x, (int, float)) and want & nums_text(x):
                        return '카드', f"radar:{it['t']}@{it['call_date']}|{k}"
            blob = json.dumps({k: it.get(k) for k in ('left', 'changed', 'guide', 'said_vs_done', 'bneck', 'warnings')}, ensure_ascii=False)
            toks = set(re.findall(r'\d[\d,]*\.?\d*', blob))
            if want & toks:
                return '카드(글)', f"radar:{it['t']}@{it['call_date']}"
    h = press_hit(names, want, press or {})
    if h:
        return '카드', h
    return '없음', None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--issue', required=True)
    ap.add_argument('--json')
    ap.add_argument('--verify', action='store_true', help='풀 칸 값을 풀로 다시 재기(서버 — numfill.pool_here)')
    a = ap.parse_args()
    doc = json.load(open(os.path.join(HUB, 'core', 'seokonomy', 'issues', f'{a.issue}.json'), encoding='utf-8'))
    rad = radar_by_ko((json.load(open(os.path.join(HUB, 'radar', 'handoff.json'), encoding='utf-8')) or {}).get('items') or [])
    pn = json.load(open(os.path.join(HUB, 'core', 'radar', 'press_numbers.json'), encoding='utf-8')) or {}
    press = pn.get('by') or pn
    rows, cnt = [], {}
    for k, c in (doc.get('nums') or {}).items():
        g, how = classify(c, rad, press)
        cnt[g] = cnt.get(g, 0) + 1
        rows.append({'id': k, 'group': g, 'how': how, 'v': c.get('v'), 'unit': c.get('unit'), 'asof': c.get('asof'), 'src': c.get('src'), 'label': c.get('label')})
    if a.verify:
        sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
        import numfill as N
        if not N.pool_here():
            print('풀 없음 — --verify는 서버에서')
    print(f"{a.issue}: 칸 {len(rows)} · " + ' · '.join(f'{g} {n}' for g, n in sorted(cnt.items(), key=lambda x: -x[1])))
    if a.json:
        json.dump({'issue': a.issue, 'count': cnt, 'rows': rows}, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
