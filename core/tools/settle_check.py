"""굳는 시각 점검 — 작업 시각표가 자료의 굳는 시각을 지키나 (2026-12-12 석스님 "시각 제대로 정리해서 이런 문제 안 생기게").

규칙 원본 core/data/SETTLE.md, 시각표 core/data/settle.py.
- 규칙 B: jobs.json에서 `settle.reads`가 있는 작업마다, 그 종류를 읽는 그날 마지막 회차가 굳는 시각(여유 포함) 뒤인가 — 겨울·여름 둘 다.
  더 이른 회차는 괜찮다(코드가 굳기 전 봉을 버림 — 규칙 A). 마지막 회차가 이르면 그날 값이 비거나 굳기 전 값이 남는다.
  `settle.covered_by`(뒤에 같은 자료를 다시 받는 작업)가 그 시각 뒤에 돌면 통과.
- 규칙 C: 판 잠금 시각이 그 판 수치의 굳는 시각보다 앞이면 '확인 중·수정판' 길이 필요하다고 적는다(주의).
- 시장 자료를 받는 것 같은데 `settle.reads`가 없는 작업은 '표시 없음'으로 적는다.

사용: python3 core/tools/settle_check.py --hub .            → core/ops/settle_check.json, 위반 있으면 끝 상태 1
      python3 core/tools/settle_check.py --hub . --letter   → 위반이 지난번과 다르면 hq 편지 한 장
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import settle as S  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
MARKETY = re.compile(r'price|pool|vix|close|market|cmdty|yahoo|fetch|kiwoom|alpaca|toss|kis|refresh_px|quote|collect', re.I)


def slots(job):
    """평일(화~토 KST = 미국 월~금 다음 날) 회차 'HH:MM' 목록."""
    out = []
    for c in job.get('cron') or []:
        p = c.split()
        if len(p) < 5:
            continue
        mins, hrs, dow = p[0], p[1], p[4]
        if dow not in ('*', '2-6', '1-5') and not re.search(r'[2-6]', dow):
            continue
        def expand(f, hi):
            v = set()
            for part in f.split(','):
                step = 1
                if '/' in part:
                    part, step = part.split('/'); step = int(step)
                if part == '*':
                    a, b = 0, hi
                elif '-' in part:
                    a, b = map(int, part.split('-'))
                else:
                    a = b = int(part)
                v.update(range(a, b + 1, step))
            return sorted(v)
        for h in expand(hrs, 23):
            for m in expand(mins, 59):
                out.append(f'{h:02d}:{m:02d}')
    return sorted(set(out))


def window(kind):
    """그 종류를 '오늘 판'으로 받는 회차 창(KST). 미국 자료는 아침 03:00~12:00, 한국은 15:00~23:59."""
    return ('15:00', '23:59') if kind == 'kr' else ('03:00', '12:00')


def run(hub):
    jobs = json.load(open(os.path.join(hub, 'core', 'runner', 'jobs.json'), encoding='utf-8'))['jobs']
    by = {j['name']: j for j in jobs}
    table = {k: {'설명': v[3], '겨울': S.safe_hm(k, 'w')[0], '여름': S.safe_hm(k, 's')[0]} for k, v in S.TABLE.items() if v[0]}
    bad, ok, note, unmarked = [], [], [], []
    for j in jobs:
        st = j.get('settle') or {}
        reads = [r for r in st.get('reads', []) if r in S.TABLE and S.TABLE[r][0]]
        sl = slots(j)
        if not reads:
            if sl and MARKETY.search(j['name'] + ' ' + ' '.join(j.get('cmd') or [])) and not st.get('skip'):
                if any('04:00' <= s <= '09:00' for s in sl):
                    unmarked.append(j['name'])
            continue
        for k in reads:
            lo, hi = window(k)
            ws = [s for s in sl if lo <= s <= hi]
            if not ws:
                continue
            last = ws[-1]
            for season in ('w', 's'):
                need = S.safe_hm(k, season)[0]
                if last >= need:
                    continue
                cov = [c for c in st.get('covered_by', []) if c in by and any(need <= s <= hi for s in slots(by[c]))]
                line = {'job': j['name'], 'kind': k, 'season': '겨울' if season == 'w' else '여름', 'last': last, 'need': need}
                if cov:
                    ok.append({**line, 'covered_by': cov})
                else:
                    bad.append(line)
    for name, (lock, days, kinds) in S.PAPERS.items():
        for k in kinds:
            need = S.safe_hm(k, 'w')[0]
            if lock < need:
                note.append({'판': name, '잠금': lock, 'kind': k, '굳는 시각(겨울)': need,
                             '길': '잠금 때는 "확인 중"(지난 값을 오늘 값처럼 쓰지 않음) → 굳은 뒤 fresh-propagate 수정판'})
    res = {'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'), '시각표': table, '위반': bad,
           '이른 회차지만 뒤 작업이 받음': ok, '판 주의(규칙 C)': note, '표시 없음': unmarked}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--letter', action='store_true')
    a = ap.parse_args()
    hub = os.path.abspath(a.hub)
    res = run(hub)
    out = os.path.join(hub, 'core', 'ops', 'settle_check.json')
    old = {}
    try:
        old = json.load(open(out, encoding='utf-8'))
    except (OSError, ValueError):
        pass
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for b in res['위반']:
        print(f"위반: {b['job']} {b['kind']} {b['season']} 마지막 회차 {b['last']} < 굳는 시각 {b['need']}")
    for n in res['판 주의(규칙 C)']:
        print(f"주의: {n['판']} 잠금 {n['잠금']} < {n['kind']} 굳는 시각 {n['굳는 시각(겨울)']}(겨울) — {n['길']}")
    if res['표시 없음']:
        print('표시 없음(settle.reads 없음):', ', '.join(res['표시 없음']))
    if not res['위반']:
        print('굳는 시각 점검: 위반 없음')
    if a.letter and res['위반'] and res['위반'] != old.get('위반'):
        now = dt.datetime.now(KST)
        p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', now.strftime('%Y%m%d-%H%M') + '-settle-시각위반.md')
        body = '\n'.join(f"- {b['job']}: {b['kind']} {b['season']} 마지막 회차 {b['last']} < 굳는 시각 {b['need']}" for b in res['위반'])
        open(p, 'w', encoding='utf-8').write(
            f"# 굳는 시각 위반 {len(res['위반'])}건\n\n- 보낸 곳: settle-check(서버)\n- 받는 곳: hq\n- 급함: 다음 정기\n"
            f"- 할 일: 작업 회차를 굳는 시각 뒤로 하나 더하거나 covered_by를 적는다(core/data/SETTLE.md)\n\n{body}\n")
    sys.exit(1 if res['위반'] else 0)


if __name__ == '__main__':
    main()
