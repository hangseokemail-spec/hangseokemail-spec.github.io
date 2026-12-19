#!/usr/bin/env python3
"""에이전트 주간 성적·피드백 (전략실 12/19 15:30 '총동원·넘김' 4번 — 서버 gemini-report 일 15:50 옆에서).

  python3 core/agents/agent_week.py report [--days 7] [--dry]

- 읽는 것: core/agents/agent_eval.jsonl(받는 코드마다 한 줄 — who·minutes·verdict 채택/부분/버림/안 옴/보류/넘김·note).
- 쓰는 것:
  ① core/agents/agent_week.md — 에이전트별 성적 한 줄(건수·채택·부분·버림·안 옴·판정 전·중앙 분) + 부족한 점 한 줄(일요일 브리핑이 읽음).
  ② 부족한 점 피드백 편지(어디·무엇·어떻게 한 문단) — 받는 길마다:
     뮤즈 = core/agents/muse/req/m-feedback-<주>.md · 그록 = core/agents/grokchat/board.md '## 피드백' 칸(맨 위에 이번 주 묶음)
     피클·Dot·Vooy = 비공개 장부 command/<이름>/feedback/<주>.json(LEDGER_DIR) + muse/state.json cmd_wake에 '[지휘:<이름>]' — 지메일 세션이 본문째
     GPT·제미나이 = 보고 줄만(받는 길이 일감 통로뿐이라 피드백은 다음 일감 지시에 전략실이 반영).
  ③ 두 주 연속 같은 부족(core/agents/agent_week_state.json) → routing.json jobs 중 그 에이전트가 primary인 자리를
     handoff_rule.agent_chain 다음 줄로 바꾸고(옛 primary는 alt로) handoff_rule.demoted에 한 줄, 보고에도 한 줄.
- 부족 판정(코드 규칙, 뜻 읽기 없음): 판정된 줄 중 '안 옴'이 30% 이상이면 '안 옴', '버림'이 30% 이상이면 '버림'(사실·숫자 잘못 포함).
  판정 전(verdict 없음)은 부족으로 세지 않는다. 표본 2건 미만이면 판정 안 함.
표준 라이브러리만. 비공개 내용·키는 다루지 않는다(note는 이미 공개 장부에 있던 글)."""
import collections, datetime as dt, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
EVAL = os.path.join(HERE, 'agent_eval.jsonl')
OUTMD = os.path.join(HERE, 'agent_week.md')
STATE = os.path.join(HERE, 'agent_week_state.json')
ROUTING = os.path.join(HERE, 'routing.json')
BOARD = os.path.join(HERE, 'grokchat', 'board.md')
MUSE_REQ = os.path.join(HERE, 'muse', 'req')
MUSE_STATE = os.path.join(HERE, 'muse', 'state.json')
LEDGER = os.environ.get('LEDGER_DIR')
A = sys.argv[1:]
DRY = '--dry' in A
NAMES = {'muse': '뮤즈', 'grok': '그록', 'pickle': '피클', 'dot': 'Dot', 'vooy': 'Vooy', 'gpt': 'GPT', 'gemini': '제미나이'}
COMPANY = {'gpt': 'gpt', 'gemini': 'gemini', 'muse': 'muse', 'grok': 'grok', 'pickle': 'pickle', 'dot': 'dot', 'vooy': 'vooy'}
HOW = {'안 옴': '약속 시각까지 결과 파일(받는 길 그대로, 같은 번호)을 남길 것 — 못 하면 그 자리에 "못 함: 까닭" 한 줄만이라도.',
       '버림': '숫자·사실마다 원출처 주소를 붙이고, 확인 못 한 것은 넣지 말고 [추정]으로 표시할 것.'}


def now():
    return dt.datetime.now(KST)


def arg(k, d=None):
    return A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else d


def load(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def rows(days):
    cut = now() - dt.timedelta(days=days)
    out = []
    for l in open(EVAL, encoding='utf-8'):
        try:
            r = json.loads(l)
            t = dt.datetime.fromisoformat(r['at'])
        except (ValueError, KeyError):
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=KST)
        if t >= cut:
            out.append(r)
    return out


def score(rs):
    by = collections.defaultdict(list)
    for r in rs:
        by[r.get('who') or '?'].append(r)
    res = {}
    for who, xs in by.items():
        c = collections.Counter(x.get('verdict') or '판정 전' for x in xs)
        judged = sum(v for k, v in c.items() if k != '판정 전')
        mins = [x['minutes'] for x in xs if isinstance(x.get('minutes'), (int, float))]
        weak = None
        if judged >= 2:
            for k in ('안 옴', '버림'):
                if c.get(k, 0) / judged >= 0.3:
                    weak = k
                    break
        ex = next((x for x in reversed(xs) if (x.get('verdict') or '') == weak), None)
        res[who] = {'n': len(xs), 'c': dict(c), 'min': statistics.median(mins) if mins else None, 'weak': weak,
                    'where': (ex or {}).get('id'), 'note': ((ex or {}).get('note') or '')[:160]}
    return res


def feedback_text(who, s, week):
    return (f"[{week} 주간 피드백 — 전략실 서버 자동] 어디: {s['where'] or '이번 주 일감'} · 무엇: 판정된 결과 중 '{s['weak']}'가 많음"
            f"(이번 주 {s['n']}건 중 {s['c'].get(s['weak'], 0)}건, 예: {s['note'] or '-'}) · 어떻게: {HOW[s['weak']]}")


def send_feedback(who, s, week, log):
    t = feedback_text(who, s, week)
    if who == 'muse':
        p = os.path.join(MUSE_REQ, f'm-feedback-{week}.md')
        if not os.path.exists(p) and not DRY:
            os.makedirs(MUSE_REQ, exist_ok=True)
            open(p, 'w', encoding='utf-8').write(f"# 주간 피드백 {week} — 뮤즈 m-feedback-{week}\n- 제목: 이번 주 부족한 점\n- 급함: 다음 예약\n"
                                                 f"- 결과 모양: 마크다운(한 줄 '받음'이면 충분)\n- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호\n\n## 할 일\n{t}\n")
        log.append(f'뮤즈 피드백 → muse/req/m-feedback-{week}.md')
    elif who == 'grok':
        b = open(BOARD, encoding='utf-8').read() if os.path.exists(BOARD) else ''
        head = f'## 피드백 (전략실 서버 자동 → 그록, {week})'
        if head not in b and not DRY:
            block = f"{head}\n- {t}\n\n"
            b = re.sub(r'(?m)^## 피드백', block + '## 피드백', b, count=1) if '## 피드백' in b else (
                re.sub(r'(?m)^## 열린 질문', block + '## 열린 질문', b, count=1) if '## 열린 질문' in b else b + '\n' + block)
            open(BOARD, 'w', encoding='utf-8').write(b)
        log.append('그록 피드백 → grokchat/board.md 피드백 칸')
    elif who in ('pickle', 'dot', 'vooy'):
        if not LEDGER:
            log.append(f'{NAMES[who]} 피드백 못 보냄 — 장부(LEDGER_DIR) 없음, 다음 주에')
            return
        d = os.path.join(LEDGER, 'command', who, 'feedback')
        if not DRY:
            os.makedirs(d, exist_ok=True)
            json.dump({'to': who, 'week': week, 'at': now().isoformat(timespec='seconds'), 'body': t},
                      open(os.path.join(d, week + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            st = load(MUSE_STATE, {})
            st.setdefault('cmd_wake', []).append({'to': who, 'id': f'feedback-{week}', 'subject': f'[지휘:{who}] 주간 피드백 {week}',
                                                  'file': f'command/{who}/feedback/{week}.json'})
            json.dump(st, open(MUSE_STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log.append(f'{NAMES[who]} 피드백 → 장부 command/{who}/feedback/{week}.json + 지휘 메일 대기')


def demote(who, weak, week, log):
    r = load(ROUTING, None)
    if not r:
        return
    hr = r.setdefault('handoff_rule', {})
    nxt = ((hr.get('agent_chain') or {}).get(who) or [None])[0]
    if not nxt:
        return
    moved = []
    for k, j in (r.get('jobs') or {}).items():
        if isinstance(j, dict) and str(j.get('primary') or '').split(':')[0] == COMPANY.get(who, who):
            j['primary'], j['alt'] = nxt, j.get('primary')
            j.setdefault('history_auto', []).append(f'{week} 자동: {who} 두 주 연속 {weak} → primary {nxt}')
            moved.append(k)
    hr.setdefault('demoted', {})[who] = {'week': week, 'why': f'두 주 연속 {weak}', 'next': nxt, 'jobs': moved}
    if not DRY:
        json.dump(r, open(ROUTING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(ROUTING, 'a', encoding='utf-8').write('\n')
    log.append(f'자리 바꿈: {NAMES.get(who, who)} 두 주 연속 {weak} → 다음 줄 {nxt}' + (f' (배치표 {", ".join(moved)})' if moved else ' (배치표 primary 자리 없음 — 넘김 사슬만)'))


def report():
    days = int(arg('--days', 7))
    week = now().strftime('%G-W%V')
    sc = score(rows(days))
    st = load(STATE, {})
    log, lines = [], []
    for who in sorted(sc, key=lambda w: (w not in NAMES, w)):
        s = sc[who]
        c = s['c']
        lines.append(f"- {NAMES.get(who, who)}: {s['n']}건 · 채택 {c.get('채택', 0)} · 부분 {c.get('부분', 0)} · 버림 {c.get('버림', 0)} · "
                     f"안 옴 {c.get('안 옴', 0)} · 판정 전 {c.get('판정 전', 0)}" + (f" · 중앙 {s['min']:.0f}분" if s['min'] is not None else '')
                     + (f" — 부족: {s['weak']}" if s['weak'] else ''))
        hist = st.setdefault(who, [])
        if not hist or hist[-1].get('week') != week:
            hist.append({'week': week, 'weak': s['weak']})
        del hist[:-4]
        if s['weak'] and who in NAMES:
            send_feedback(who, s, week, log)
        if s['weak'] and len(hist) >= 2 and hist[-1]['weak'] == hist[-2]['weak'] == s['weak'] and who in COMPANY:
            if (load(ROUTING, {}).get('handoff_rule', {}).get('demoted', {}).get(who) or {}).get('week') != week:
                demote(who, s['weak'], week, log)
    for who in NAMES:
        if who not in sc:
            lines.append(f'- {NAMES[who]}: 이번 주 기록 0건(받는 코드가 아직 없거나 일감 없음)')
    body = (f"# 에이전트 주간 성적 {week} (지난 {days}일, {now():%Y-%m-%d %H:%M} 서버 자동)\n\n"
            "원장 core/agents/agent_eval.jsonl · 판정 규칙 core/agents/agent_week.py 머리말\n\n## 성적 한 줄\n" + '\n'.join(lines) +
            "\n\n## 피드백·자리 바꿈\n" + ('\n'.join(f'- {l}' for l in log) or '- 없음') + '\n')
    if not DRY:
        open(OUTMD, 'w', encoding='utf-8').write(body)
        json.dump(st, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(body)
    return 0


if __name__ == '__main__':
    if A[:1] == ['report']:
        sys.exit(report())
    print(__doc__)
