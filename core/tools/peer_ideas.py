#!/usr/bin/env python3
"""금요일 동료 아이디어 — GPT·제미나이에게 '이 체계를 더 낫게 할 아이디어 5개'씩 (12/9 05:17 석스님 "아이디어 차용 … 너도 생각하지 못한
다양한 아이디어를 줄 수 있으니 그걸 적극적으로 받아들여"). 원본 규칙 core/projects/hq.md 공통 규칙 '다른 두 상위 모델을 동료로' ③.

서버(토큰 0 — 묶기·모으기는 코드, 아이디어만 동료 구독 몫):
  python3 core/tools/peer_ideas.py make [--days 7] [--dry]   금 18:00 peer-ideas — 지난 N일 바뀐 주문 + 위키 요약 → 일감
                                                              core/agents/tasks/req/<YYYYMMDD>-peer-ideas.json (동료는 배치표 plan_review)
  python3 core/tools/peer_ideas.py collect [--check]          peer-ideas-collect — out/ 결과를 core/agents/ideas/<YYYY-Www>.json 으로
                                                              (--check: 모을 것이 없으면 0 — 실행기 skip_if)
읽는 곳: 일요일 16:31 「일요일 성장 정리·융합 브리핑」(core/fusion/README.md 4절) — B. 번호 아이디어의 재료. 채택하면
second_opinion.jsonl 처럼 판정을 남기고 싶을 때 `python3 core/tools/second_opinion.py decide --id <일감 id> --who gpt|gemini …`.
보내지 않는 것: 키·비밀번호·보유 종목·비중·계좌(비밀값처럼 보이는 줄은 코드가 뺀다), 비공개 저장소 내용(공개 허브 파일만 읽는다).
표준 라이브러리만.
"""
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import second_opinion as SO  # noqa: E402  (배치표 동료 고르기·비밀값 거르기를 같이 씀)

REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
IDEAS = os.path.join(ROOT, 'core', 'agents', 'ideas')
ORDERS = os.path.join(ROOT, 'core', 'orders')
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
ORDER_CAP, PER_ORDER, WIKI_CAP, NOTICE_CAP = 32000, 1600, 9000, 4000

ASK = """너는 석스님(교사이자 미국 주식 투자자)의 1인 AI 운영 체계를 함께 만드는 동료다. 이 체계는 클로드 두 계정(A 전략실·B 보조)·
제미나이(Antigravity)·GPT(12/20까지)·Claude API·서버 코드가 일을 나눠, 석스님이 직접 만든 앱(브리프·석코노미·실적 레이더·자산관리사·
가판대·아이들 게임 등)만 봐도 되게 하는 것이 목표다. 아래는 지난 {days}일 동안 바뀐 주문(일감 지시서)과 체계 요약이다.

[할 일] 이 체계를 더 낫게 할 아이디어를 정확히 5개 낸다. 클로드가 이미 하는 것을 되풀이하지 말고, 네 계열만의 다른 시각으로.
- 좋은 아이디어: 석스님의 손·시간을 덜어 주거나, 판단을 더 정확하게 하거나, 연산·돈을 아끼거나, 이미 있는 자료·도구를 더 잘 쓰는 것.
- 다른 서비스·연구·도구에서 잘 된 방식을 빌려 오면 borrow_from에 어디서 본 것인지 적는다(없으면 빈 칸).
- 첫걸음은 이번 주에 할 수 있을 만큼 작게. 매수·매도 권유, 보유 종목·비중 추측은 하지 않는다.
출력: JSON 하나만.
{{"summary": "한 문장 — 이 체계에서 가장 아쉬운 점", "ideas": [{{"title": "짧은 이름", "what": "무엇을", "why": "왜 지금 — 어느 주문·문제와 이어지나",
  "first_step": "이번 주 첫걸음 한 줄", "borrow_from": "빌려 온 곳 또는 빈 칸", "effort": "작음|중간|큼", "confidence": 0-100}}]}}
"""


def now():
    return dt.datetime.now(KST)


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def dirty(text):
    """비밀값처럼 보이는 글자가 있나(공개 허브 파일이지만 한 번 더 — 걸린 덩이는 통째로 뺀다)."""
    return any(SO.SECRET.search(l) and not SO.SECRET_DEF.search(l) for l in text.splitlines())


def head_dates(head, today):
    """주문 머리 줄의 날짜들(2026-12-08 · 12/8) → date 목록. 연도 없는 날짜는 올해(앞날이면 작년)."""
    out = []
    for y, m, d in re.findall(r'(20\d\d)-(\d\d)-(\d\d)', head):
        try:
            out.append(dt.date(int(y), int(m), int(d)))
        except ValueError:
            pass
    for m, d in re.findall(r'(?<![\d/])(1[0-2]|[1-9])/(3[01]|[12]\d|[1-9])(?![\d/])', head):
        for y in (today.year, today.year - 1):   # 올해가 앞날이면 작년(2/29는 그해에 있을 때만)
            try:
                x = dt.date(y, int(m), int(d))
            except ValueError:
                continue
            if x <= today + dt.timedelta(days=1):
                out.append(x)
                break
    return [x for x in out if x <= today + dt.timedelta(days=1)]   # 머리 줄의 먼 앞날(마감 등)은 '바뀐 날'로 치지 않음


def changed_orders(days, today):
    """core/orders/*.md 의 '## O-…' 절 중 머리 줄 날짜가 지난 days일 안인 것 — 새 날짜 순."""
    since, rows = today - dt.timedelta(days=days), []
    for fn in sorted(glob.glob(os.path.join(ORDERS, '*.md'))):
        if os.path.basename(fn) == 'README.md':
            continue
        t = open(fn, encoding='utf-8').read()
        for m in re.finditer(r'^## (O-[^\s\[]+).*?(?=^## |\Z)', t, re.M | re.S):
            sec = m.group(0)
            head = sec.split('\n', 1)[0]
            ds = [d for d in head_dates(head, today) if d >= since]
            if ds:
                rows.append((max(ds), m.group(1), os.path.basename(fn), sec))
    rows.sort(key=lambda r: r[0], reverse=True)
    return rows


def wiki_summary():
    """core/WIKI.md 1절(큰 그림)·2절(프로젝트)과 연산 공지 — 체계 요약."""
    w = open(os.path.join(ROOT, 'core', 'WIKI.md'), encoding='utf-8').read()
    m = re.search(r'^## 1\. .*?(?=^## 3\. |\Z)', w, re.M | re.S)
    part = (m.group(0) if m else w)[:WIKI_CAP]
    notice = os.path.join(ROOT, 'core', 'agents', 'COMPUTE_NOTICE.md')
    if os.path.exists(notice):
        part += '\n\n## 연산 공지(지금)\n' + open(notice, encoding='utf-8').read()[:NOTICE_CAP]
    return part


def week_key(d):
    y, w, _ = d.isocalendar()
    return f'{y}-W{w:02d}'


def friday_of(d):
    """그 주(월~일) 금요일 — 늦게 돌아도(토·일) 같은 주 일감 하나."""
    return d + dt.timedelta(days=4 - d.weekday())


def cmd_make():
    days = int(arg('--days', '7'))
    today = now().date()
    rid = f'{week_key(friday_of(today))}-peer-ideas'
    p = os.path.join(REQ, f'{rid}.json')
    if os.path.exists(p) and '--dry' not in A:
        print(f'이미 있음 {rid} — 건너뜀'); return 0
    rows, parts, used, size = changed_orders(days, today), [], [], 0
    for d, oid, fn, sec in rows:
        chunk = sec[:PER_ORDER] + ('\n…(줄임)' if len(sec) > PER_ORDER else '')
        if dirty(chunk):
            print(f'{oid}: 비밀값처럼 보이는 글자 — 이 주문은 뺌')
            continue
        if size + len(chunk) > ORDER_CAP:
            break
        parts.append(chunk)
        used.append(oid)
        size += len(chunk)
    body = (f'# 지난 {days}일 바뀐 주문 {len(used)}개(전체 {len(rows)}개 중, 새 순)\n\n' + '\n\n'.join(parts)
                 + '\n\n# 체계 요약(core/WIKI.md 1·2절 + 연산 공지)\n\n' + wiki_summary())
    if dirty(body):
        print('위키·공지에 비밀값처럼 보이는 글자 — 일감을 만들지 않음'); return 1
    job, who = SO.peers('plan')
    req = {'id': rid, 'to': who, 'rules': 'work', 'kind': 'ideas', 'job': job, 'want': 'json', 'timeout_min': 25, 'wait_min': 1380,   # 일요일 재료라 하루까지 차례를 기다린다
           'title': f'금요일 동료 아이디어 5개 {week_key(today)}', 'use': '일요일 융합 브리핑 재료(core/agents/ideas/)',
           'orders': used, 'prompt': ASK.format(days=days) + '\n\n' + body, 'made': now().isoformat(timespec='minutes')}
    print(f'{rid}: 주문 {len(used)}/{len(rows)}개 · {len(req["prompt"])}자 · 동료 {"+".join(who)}')
    if '--dry' in A:
        return 0
    os.makedirs(REQ, exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(req, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
    return 0


def norm_ideas(res):
    """동료 답 → 아이디어 목록(모양이 조금 달라도 받는다). title·what이 있는 것만 — 하나도 없으면 빈 목록(= 못 쓴 답)."""
    its = res if isinstance(res, list) else (res.get('ideas') or res.get('items')) if isinstance(res, dict) else []
    if not isinstance(its, list):
        return []
    keep = ('title', 'what', 'why', 'first_step', 'borrow_from', 'effort', 'confidence')
    return [{k: x.get(k) for k in keep if x.get(k) not in (None, '')} for x in its
            if isinstance(x, dict) and x.get('title') and x.get('what')][:8]


def pending():
    """(req, 쓸 파일, 모을 내용) — 결과가 새로 왔거나 동료가 끝난(성공·포기) 일감."""
    todo = []
    for rp in sorted(glob.glob(os.path.join(REQ, '*-peer-ideas.json'))):
        req = jload(rp, {}) or {}
        rid = req.get('id') or os.path.basename(rp)[:-5]
        who = SO.asked(rid)
        wk = rid[:8] if re.match(r'^\d{4}-W\d\d', rid) else week_key(dt.datetime.strptime(rid[:8], '%Y%m%d').date())
        ip = os.path.join(IDEAS, f'{wk}.json')
        old = jload(ip, {}) or {}
        peers, missing = {}, []
        for w in who:
            r = jload(os.path.join(OUT, f'{rid}.{w}.json'), {}) or {}
            ideas = norm_ideas(r.get('result')) if 'result' in r else []
            if ideas:
                peers[w] = {'model': r.get('model'), 'route': r.get('route'), 'at': r.get('finished'),
                            'summary': (r['result'].get('summary') if isinstance(r['result'], dict) else None), 'ideas': ideas}
            elif 'result' in r:
                missing.append(w + '(답 모양 틀림)')
            else:
                missing.append(w + ('(실패)' if SO.gave_up(rid, w) else '(아직)'))
        done = all(w in peers or SO.gave_up(rid, w) or os.path.exists(os.path.join(OUT, f'{rid}.{w}.json')) for w in who)
        if old.get('id') == rid and old.get('peers') == peers and old.get('missing') == missing and bool(old.get('complete')) == done:
            continue   # 내용까지 같음(동료가 답을 고치면 다시 모음)
        if not peers and not done:
            continue
        todo.append((req, ip, {'week': wk, 'id': rid, 'made': req.get('made'), 'orders': req.get('orders', []),
                               'peers': peers, 'missing': missing, 'complete': done,
                               'count': sum(len(v['ideas']) for v in peers.values()),
                               'updated': now().isoformat(timespec='minutes'),
                               'read_by': '일요일 16:31 융합 브리핑(core/fusion/README.md 4절) — B. 번호 아이디어 재료',
                               'verdict_how': f'python3 core/tools/second_opinion.py decide --id {rid} --who gpt|gemini --verdict 채택|부분|버림 --took …'}))
    return todo


def cmd_collect():
    todo = pending()
    if '--check' in A:
        sys.exit(1 if todo else 0)
    if not todo:
        print('모을 것 없음'); return 0
    os.makedirs(IDEAS, exist_ok=True)
    for req, ip, body in todo:
        with open(ip + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(body, f, ensure_ascii=False, indent=1)
        os.replace(ip + '.tmp', ip)
        print(f'{os.path.relpath(ip, ROOT)}: 아이디어 {body["count"]}개 · 동료 {"+".join(body["peers"]) or "없음"}'
              + (f' · 빠짐 {"·".join(body["missing"])}' if body['missing'] else ''))
    return 0


def main():
    for c, fn in (('make', cmd_make), ('collect', cmd_collect)):
        if A and A[0] == c:
            return fn()
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
