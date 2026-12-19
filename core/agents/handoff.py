#!/usr/bin/env python3
"""총동원·넘김 공용 도구 (전략실 12/19 15:30 B 일감 '총동원-넘김-자동화', 규칙 원문 core/projects/hq.md 공통 규칙 첫 줄).

석스님 12/19 15:21 "너가 못하면 못한다고 하지 말고 다른 아이들이 할 수 있다면 그 아이들에게 맡겨" —
막히면 사람에게 묻지 않고 routing.json `handoff_rule.agent_chain` 다음 줄로 **같은 일감을 한 번** 다시 낸다(AI끼리 되묻기·논쟁 없음).

  import handoff as H
  H.next_agent('grok', tried={'gpt'})        -> 'muse'  (사슬에서 아직 안 써 본 다음 줄, run.py가 돌릴 수 있는 쪽만 고르려면 runnable=)
  H.eval_row(who, id, verdict, minutes, note) -> core/agents/agent_eval.jsonl 한 줄(채택/부분/버림/안 옴/보류/넘김)
  H.is_private(text)                         -> 가족·건강·법률·보유 내용이면 True(공개 허브 req로 보내지 않음)

표준 라이브러리만. 키·비밀번호·계좌 숫자는 다루지 않는다."""
import datetime as dt, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
ROUTING = os.path.join(HERE, 'routing.json')
EVAL = os.path.join(HERE, 'agent_eval.jsonl')
VERDICTS = ('채택', '부분', '버림', '안 옴', '보류', '넘김', '확인 통과', '쓰지 않음')
# 공개 허브로 보내면 안 되는 일감의 낱말(앨범·여행 등 가족 내용, 건강·법률·보유). 일감에 '- 비공개: 예'가 있으면 무조건 비공개.
PRIVATE_WORDS = ('가족', '아이 동반', '아이 나이', '자녀', '앨범', '여행 지도', '여행지도', '숙소', '추억', '건강', '병원', '진료',
                 '법률', '소송', '계약서', '보유 종목', '보유종목', '계좌', '비중', '자산관리사', '장부')
# 넘길 까닭이 되는 오류 낱말 — 한도·로그인·안전 점검 거절(두 번 실패는 부르는 쪽이 셈)
HARD = {'한도': ('quota', 'rate limit', 'rate_limit', 'usage limit', '한도', 'limit reached', '429', 'exhausted'),
        '로그인': ('auth', 'login', 'unauthorized', '401', '403', '인증', '로그인', 'not logged', 'credential', '명령 없음'),
        '안전 점검 거절': ('refus', 'safety', 'policy', 'blocked', '거절', '거부', 'cannot help', "can't help", 'content filter')}


def now():
    return dt.datetime.now(KST)


def chain(who):
    try:
        r = json.load(open(ROUTING, encoding='utf-8')).get('handoff_rule') or {}
    except (OSError, ValueError):
        r = {}
    return list((r.get('agent_chain') or {}).get(who) or [])


def wait_min():
    try:
        return int((json.load(open(ROUTING, encoding='utf-8')).get('handoff_rule') or {}).get('wait_min') or 30)
    except (OSError, ValueError, TypeError):
        return 30


def next_agent(who, tried=(), runnable=None):
    """who 사슬에서 tried에 없는 첫 줄. runnable(집합)을 주면 그 안에서만(예 run.py가 직접 돌리는 gpt·gemini·api·muse·grok)."""
    seen = set(tried) | {who}
    for c in chain(who):
        base = c.split(':')[0]
        if c in seen or base in seen:
            continue
        if runnable is not None and base not in runnable and c not in runnable:
            continue
        return c
    return None


def hard_why(err):
    """오류 글 → 넘길 까닭('한도'·'로그인'·'안전 점검 거절') 또는 None."""
    e = (err or '').lower()
    for why, words in HARD.items():
        if any(w in e for w in words):
            return why
    return None


def is_private(text):
    t = text or ''
    if re.search(r'^-\s*비공개\s*[:：]\s*(예|yes|true)', t, re.M | re.I):
        return True
    t = '\n'.join(l for l in t.splitlines() if not re.match(r'^\s*-\s*하지 않을 것', l))  # 금지 목록 줄의 낱말은 내용이 아님
    return any(w in t for w in PRIVATE_WORDS)


def eval_row(who, rid, verdict, minutes=None, note='', **extra):
    """agent_eval.jsonl 한 줄 — 받는 코드마다 부른다(뮤즈·피클·dot·Vooy·그록·GPT·제미나이). 실패해도 일을 멈추지 않는다."""
    row = {'at': now().isoformat(timespec='minutes'), 'id': rid, 'who': who, 'minutes': minutes, 'verdict': verdict, 'note': (note or '')[:300]}
    row.update({k: v for k, v in extra.items() if v is not None})
    try:
        with open(EVAL, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    except OSError:
        pass
    return row
