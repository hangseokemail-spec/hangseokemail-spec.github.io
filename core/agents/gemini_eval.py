#!/usr/bin/env python3
"""제미나이 효과 장부(석스님 2026-12-08 16:54 "제미나이의 효과를 잘 기록해줘. 이거 쓰임이 괜찮으면 구독량을 늘리려고").

자동 기록(서버): core/agents/tasks/out/_eval.jsonl(Antigravity 제미나이·Claude 몫·GPT 대신) · core/agents/gemchat/out/_eval.jsonl(제미나이 채팅)
판정(결과를 쓴 세션이 한 줄): python3 core/agents/gemini_eval.py verdict <일감 id> <채택|부분|버림> "<무엇에 썼나·틀린 곳>" [--saved "<B 3%>"]
주간 보고: python3 core/agents/gemini_eval.py report [--days 7] → core/agents/gemini_report.md (일요일 15:50 서버, 16:31 브리핑이 읽음)
구독 판단 기준: 4주 채택률 70%↑ · 주간 한도에 2번 넘게 막힘 · 막힌 일이 앱·agy 일 → 제미나이 울트라 검토를 브리핑에 한 줄."""
import datetime as dt, json, os, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOGS = [os.path.join(ROOT, 'core/agents/tasks/out/_eval.jsonl'), os.path.join(ROOT, 'core/agents/gemchat/out/_eval.jsonl')]
VERD = os.path.join(ROOT, 'core/agents/gemini_eval.jsonl')
REPORT = os.path.join(ROOT, 'core/agents/gemini_report.md')
KST = dt.timezone(dt.timedelta(hours=9))


def rows(p):
    out = []
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    return out


def lane_of(r):
    route = r.get('route') or ''
    if r.get('who') == 'gemchat':
        return '제미나이 채팅'
    if 'claude' in route:
        return 'Antigravity Claude'
    if 'GPT 대신' in route:
        return 'Antigravity 제미나이(GPT 대신)'
    if route.startswith('cli'):
        return 'Antigravity 제미나이'
    if route.startswith('api'):
        return '제미나이 API'
    return r.get('who') or '?'


def report(days):
    now = dt.datetime.now(KST)
    since = (now - dt.timedelta(days=days)).isoformat()
    done = [r for p in LOGS for r in rows(p) if (r.get('at') or '') >= since and r.get('who') != 'gpt']
    v = {r['id']: r for r in rows(VERD)}
    by = defaultdict(lambda: {'n': 0, 'sec': 0, 'tok': 0, '채택': 0, '부분': 0, '버림': 0, '미판정': 0})
    for r in done:
        b = by[lane_of(r)]
        b['n'] += 1
        b['sec'] += r.get('sec') or 0
        b['tok'] += r.get('tokens') or 0
        b[v[r['id']]['verdict'] if r['id'] in v else '미판정'] += 1
    lines = [f'# 제미나이 효과 주간 보고 — {now:%Y-%m-%d} (최근 {days}일)', '',
             '| 통로 | 건수 | 평균 초 | 토큰 합 | 채택 | 부분 | 버림 | 미판정 | 채택률 |', '|---|---|---|---|---|---|---|---|---|']
    for k, b in sorted(by.items(), key=lambda x: -x[1]['n']):
        judged = b['채택'] + b['부분'] + b['버림']
        rate = f"{round(100 * (b['채택'] + 0.5 * b['부분']) / judged)}%" if judged else '-'
        lines.append(f"| {k} | {b['n']} | {round(b['sec'] / b['n']) if b['n'] else 0} | {b['tok']} | {b['채택']} | {b['부분']} | {b['버림']} | {b['미판정']} | {rate} |")
    if not by:
        lines.append('| (아직 없음) | 0 | - | - | - | - | - | - | - |')
    notes = [x for x in v.values() if (x.get('at') or '') >= since]
    if notes:
        lines += ['', '## 판정 메모']
        lines += [f"- {x['id']} · {x['verdict']} — {x.get('note', '')}" + (f" (아낀 몫 {x['saved']})" if x.get('saved') else '') for x in notes[-30:]]
    lines += ['', '## 구독 판단 기준',
              '4주 채택률 70%↑ · 주간 한도에 2번 넘게 막힘 · 막힌 일이 앱·agy 일 → 제미나이 울트라 검토를 일요일 브리핑에 한 줄. 남은 양은 core/ops/agy_usage.json.']
    open(REPORT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def main(a):
    if a and a[0] == 'verdict' and len(a) >= 4:
        if a[2] not in ('채택', '부분', '버림'):
            sys.exit('판정은 채택|부분|버림')
        row = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'id': a[1], 'verdict': a[2], 'note': a[3]}
        if '--saved' in a:
            row['saved'] = a[a.index('--saved') + 1]
        with open(VERD, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
        return print('기록함', row)
    if a and a[0] == 'report':
        return report(int(a[a.index('--days') + 1]) if '--days' in a else 7)
    print(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
