#!/usr/bin/env python3
"""일 → 회사·모델 배치표 읽기 — core/agents/routing.json (2026-12-09 B, hq 일감 '배치표 성적 교체').

석스님 12/9 05:25 "주기적으로 그 일을 그 회사 그 모델이 잘하는지도 체크해서 아니다 싶으면 바로 더 잘하는 회사로 교체해".
일감 통로(core/agents/tasks/run.py)·두 번째 시각(second_opinion.py)·Claude API 통로(claude_api.py)가 이 파일 하나로 배치표를 읽는다.
- pick(job, key): 약 1/3은 alt(후보)로 보내 비교 표본을 늘 만든다(같은 key면 늘 같은 쪽 — 다시 돌려도 바뀌지 않게).
- GPT 자리는 그 job의 until_gpt(없으면 GPT_LAST)까지 — 지나면 그 자리를 빼고, 남는 게 없으면 다른 칸으로(서버 routing-review가 표 자체도 고침).
- 칸 글 모양: 'gemini:neon' · 'claude_api:work' · 'both:gpt+gemini' · 'gpt' · 'claude_session' · 'gpt x1-3 + gemini x1-3(…)'(협의체).

  python3 core/tools/routing.py show                 # 일마다 primary·alt·지금 GPT 넘김 여부
  python3 core/tools/routing.py pick <job> [key]     # 이 key면 어디로 가나
표준 라이브러리만.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ROUTING = os.path.join(ROOT, 'core', 'agents', 'routing.json')
KST = dt.timezone(dt.timedelta(hours=9))
GPT_LAST = '2026-12-20'          # GPT(Codex) 구독 마지막 날(core/agents/GPT_END.md) — job에 until_gpt가 없을 때
ALT_SHARE = 1 / 3                 # 후보로 보내는 몫(switch_rule.alt_share로 바꿈)
COMPANIES = ('gpt', 'gemini', 'claude_api', 'claude_session', 'agy_claude')
# 예산판 칸(core/agents/api_budget.json buckets_usd) — job이 claude_api 자리로 갈 때. routing.json job에 "bucket"이 있으면 그것.
JOB_BUCKET = {'digest_classify': 'digest_tag', 'report_card': 'report_card', 'long_doc_extract': 'report_card',
              'korean_final': 'weekly_draft', 'light_text': 'misc'}


def today():
    return dt.datetime.now(KST).date().isoformat()


def load(path=ROUTING):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return {}


def gpt_last(jcfg):
    return (jcfg or {}).get('until_gpt') or GPT_LAST


def seats(text):
    """칸 글 → [{'company','model'}]. 모르는 글은 [] (사람이 읽는 칸)."""
    t = str(text or '').strip().lower()
    if not t:
        return []
    if t.startswith('both:'):
        return [s for p in t[5:].split('+') for s in seats(p)]
    if t.startswith('claude_session') or t.startswith('session'):
        return [{'company': 'claude_session', 'model': ''}]
    m = re.fullmatch(r'(gpt|gemini|claude_api|agy_claude)(?::([a-z0-9_.-]+))?', t)
    if m:
        return [{'company': m.group(1), 'model': m.group(2) or ''}]
    out = []  # 협의체 같은 사람 글: 'gpt x1-3 + gemini x1-3(서로 다른 모델)'
    for c in ('gpt', 'gemini'):
        if re.search(r'\b' + c + r'\b', t):
            out.append({'company': c, 'model': ''})
    return out


def label(seat):
    return seat['company'] + (f":{seat['model']}" if seat.get('model') else '')


def strip_gpt(text):
    """칸 글에서 GPT 자리만 뺀다. 남는 게 없으면 ''."""
    t = str(text or '').strip()
    low = t.lower()
    if low.startswith('both:'):
        rest = [p for p in t[5:].split('+') if not p.strip().lower().startswith('gpt')]
        return rest[0].strip() if len(rest) == 1 else ('both:' + '+'.join(p.strip() for p in rest) if rest else '')
    if low == 'gpt' or low.startswith('gpt:'):
        return ''
    t2 = re.sub(r'(?i)gpt[^+]*\+\s*', '', t)
    t2 = re.sub(r'(?i)\s*\+\s*gpt[^+]*$', '', t2)
    return '' if re.fullmatch(r'(?i)\s*gpt.*', t2 or '') else t2.strip()


def has_gpt(text):
    return any(s['company'] == 'gpt' for s in seats(text))


def gpt_free_alt(primary):
    """GPT 자리를 뺀 뒤 빈 alt를 채울 후보 — primary와 다른 첫 칸."""
    for c in ('gemini:neon', 'gemini:carbon', 'claude_api:work'):
        if c != str(primary).strip().lower():
            return c
    return 'claude_api:work'


def runnable(s):
    """서버가 일감 통로로 바로 돌릴 수 있는 자리인가(세션 자리는 사람·세션 몫)."""
    return s['company'] in ('gpt', 'gemini', 'claude_api', 'agy_claude')


def share(cfg=None):
    try:
        return float(((cfg or load()).get('switch_rule') or {}).get('alt_share') or ALT_SHARE)
    except (TypeError, ValueError):
        return ALT_SHARE


def frac(job, key):
    """job·key → 0~1 (늘 같은 값). key가 없으면 지금 시각으로(그때그때)."""
    k = f'{job}|{key if key is not None else dt.datetime.now(KST).isoformat()}'
    return int(hashlib.sha1(k.encode('utf-8')).hexdigest()[:8], 16) / 0xFFFFFFFF


def pick(job, key=None, day=None, cfg=None, only_runnable=False):
    """{'job','slot':'primary'|'alt','target','seats':[…],'why'} 또는 None(배치표에 없는 job).
    only_runnable: 서버가 바로 못 돌리는 자리(claude_session)는 빼고 고른다 — 그 칸이 비면 다른 칸."""
    cfg = cfg or load()
    j = (cfg.get('jobs') or {}).get(job)
    if not j:
        return None
    day = day or today()
    over = day > gpt_last(j)
    cand = {}
    for slot in ('primary', 'alt'):
        ss = seats(j.get(slot))
        if over:
            ss = [s for s in ss if s['company'] != 'gpt']
        if only_runnable:
            ss = [s for s in ss if runnable(s)]
        cand[slot] = ss
    want = 'alt' if (j.get('alt') and frac(job, key) < share(cfg)) else 'primary'
    why = '후보 몫(약 1/3)' if want == 'alt' else '기본'
    slot = want
    if not cand[slot]:
        other = 'primary' if slot == 'alt' else 'alt'
        if cand[other]:
            why = f'{slot} 자리 없음' + ('(GPT 구독 끝)' if over and has_gpt(j.get(slot)) else '') + f' → {other}'
            slot = other
        else:
            return {'job': job, 'slot': None, 'target': None, 'seats': [], 'why': '돌릴 자리 없음'}
    target = j.get(slot)
    if over and has_gpt(target):
        target = strip_gpt(target) or target
    return {'job': job, 'slot': slot, 'target': target, 'seats': cand[slot], 'why': why, 'gpt_over': over}


def bucket(job, cfg=None):
    j = ((cfg or load()).get('jobs') or {}).get(job) or {}
    return j.get('bucket') or JOB_BUCKET.get(job) or 'misc'


def seat_of_result(who, model):
    """결과 메타(who·model) → 자리 이름. who: gemini|gpt|claude|api, model 예 'agy:gemini-4-neon-high'·'codex'·'claude-sonnet-5-5'."""
    m = str(model or '').lower()
    if who == 'gpt':
        return 'gpt'
    if who == 'claude':
        return 'agy_claude'
    if who == 'api' or m.startswith('claude_api') or (m.startswith('claude-') and who not in ('gemini', 'claude')):
        tier = 'judge' if 'opus' in m else 'fast' if 'haiku' in m else 'top' if 'fable' in m else 'work'
        return f'claude_api:{tier}'
    if who == 'gemini':
        mm = re.search(r'gemini-(?:4-(neon|carbon|hydrogen)|pro-(orchestrator(?:-neon|-argon)?))', m)
        if mm:
            fam = mm.group(1) or mm.group(2)
            return 'gemini:' + ('orchestrator' if fam == 'orchestrator' else fam)
        return 'gemini'
    return who or '?'


def seat_of_gemini_name(name):
    """req의 제미나이 model 칸(짧은 이름 'carbon'·'orchestrator-neon' 또는 전체 이름) → 자리 이름."""
    m = str(name or '').strip().lower()
    if not m:
        return 'gemini'
    if m.startswith('gemini-'):
        return seat_of_result('gemini', m)
    fam = m.split('-')[0] if not m.startswith('orchestrator') else ('orchestrator' if m in ('orchestrator', 'orchestrator-carbon') else m)
    return 'gemini:' + fam


def slot_of(job, seat, cfg=None):
    """자리 이름이 그 job의 primary·alt 어디에 해당하나(정확히 같으면 그 칸, 회사만 같으면 회사가 든 칸, 둘 다면 primary)."""
    j = ((cfg or load()).get('jobs') or {}).get(job) or {}
    comp = seat.split(':', 1)[0]
    hit = []
    for slot in ('primary', 'alt'):
        for s in seats(j.get(slot)):
            if label(s) == seat:
                return slot
            if s['company'] == comp and (not s.get('model') or ':' not in seat):
                hit.append(slot)
    return hit[0] if hit else 'other'


def main(a):
    cfg = load()
    if a and a[0] == 'pick' and len(a) >= 2:
        print(json.dumps(pick(a[1], a[2] if len(a) > 2 else None, cfg=cfg), ensure_ascii=False))
        return 0
    if not a or a[0] == 'show':
        d = today()
        for job, j in (cfg.get('jobs') or {}).items():
            over = d > gpt_last(j) and (has_gpt(j.get('primary')) or has_gpt(j.get('alt')))
            print(f"- {job}: primary {j.get('primary')} · alt {j.get('alt')}" + (' · GPT 자리 끝(넘김)' if over else ''))
        return 0
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
