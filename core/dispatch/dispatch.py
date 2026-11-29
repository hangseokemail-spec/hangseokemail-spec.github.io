#!/usr/bin/env python3
"""서브 지휘선 — 허브 core/dispatch/<받는 곳>/*.md 의 새 지시서를 모아 「Seoks 신호 수신기」 루틴을 한 번 부른다.
주문 O-hq-서브지휘선(2026-11-29 21:41 선생님 "대안1, 만들어"). 규칙은 core/dispatch/README.md. 표준 라이브러리만.

  dispatch.py run  [--path 경로] [--dry] [--now ISO]   새 지시서 처리(깃허브 Actions 「서브 지휘선」이 부름)
  dispatch.py show                                    장부 요약

  · 새 지시서 = core/dispatch/<받는 곳>/*.md(README 빼고, done/ 빼고) 중 '처리:' 줄이 없고
    장부 log.jsonl 에 fired 기록이 없는 것. --path 를 주면 그 한 장만 본다.
  · 화~토 04:20~08:45 KST(발행 보호 창)에는 부르지 않고 deferred 로 적는다 → 08:50 정기 Actions 실행이 줍는다.
  · 하루(KST) 부르기 상한 10회. 넘으면 capped 로 적고 줍기 예약·주문서 실행기 정기 실행이 줍는다.
  · 부르는 법은 서버 signal-watch(core/runner/signal_watch.py)와 같다:
    POST https://api.anthropic.com/v1/claude_code/routines/{id}/fire, Bearer <SIG_TOKEN_hq>, 본문 {"text": …}.
  · 토큰(환경 변수 SIG_TOKEN_hq / SIG_TOKEN_HQ)이 없으면 부르지 않고 '비밀 없음'(no-token)만 적고 0으로 끝낸다.
  · 멱등 키가 없으니 장부로 막는다: 한 지시서는 fired 한 번만, 부른 즉시 장부에 적는다.
토큰 값은 출력·기록하지 않는다.
"""
import argparse, datetime as dt, glob, json, os, re, sys, time, urllib.error, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DIR = os.path.join(HUB, 'core', 'dispatch')
LOG = os.path.join(DIR, 'log.jsonl')
API = 'https://api.anthropic.com/v1/claude_code/routines/{rid}/fire'
BETA = 'experimental-cc-routine-2026-04-01'
API_VERSION = '2023-06-01'
MAX_PER_DAY = 10
HOLD = (2, 6, (4, 20), (8, 45))  # 화~토 04:20~08:45
# 받는 곳 이름표(README 2절) — 폴더 이름 → 신호줄 앱(routes.json apps 열쇠)
TARGETS = {'paper': 'paper', 'seokonomy': 'paper', 'pungs': 'seoks', 'bridge': 'bridge', 'top100': 'top100',
           '검증실': 'picker', 'guru': 'guru13f', 'hq': 'hq', '전체': 'hq'}
FIELDS = ['받는 곳', '급함', '보낸 이', '보낸 곳', '할 일', '근거·링크', '읽을 파일', '마감', '회신 받을 곳']


def now_kst(a):
    if a.now:
        t = dt.datetime.fromisoformat(a.now)
        return t if t.tzinfo else t.replace(tzinfo=KST)
    return dt.datetime.now(KST)


def rows():
    out = []
    if os.path.exists(LOG):
        for line in open(LOG, encoding='utf-8'):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def log(rec):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print('장부:', json.dumps({k: v for k, v in rec.items() if k != 'paths'}, ensure_ascii=False), '·', len(rec.get('paths', [])), '장')


def parse(rel):
    txt = open(os.path.join(HUB, rel), encoding='utf-8').read()
    f, cur = {}, None
    for line in txt.splitlines():
        m = re.match(r'\s*(?:[-*]\s*)?\**([^:*\n]+?)\**\s*:\s*(.*)$', line)
        if m and m.group(1).strip() in FIELDS and m.group(1).strip() not in f:
            cur = m.group(1).strip()
            f[cur] = m.group(2).strip()
        elif cur and line.strip() and not line.startswith('#'):
            # 드라이브 틀처럼 값이 다음 줄들('- …')에 있을 때 이어 붙인다
            f[cur] = (f[cur] + ' ' + line.strip().lstrip('-* ').strip()).strip()
        elif not line.strip():
            cur = cur if cur and not f.get(cur) else None
    f['_title'] = next((l.lstrip('# ').strip() for l in txt.splitlines() if l.startswith('#')), os.path.basename(rel))
    f['_to'] = rel.split('/')[2]
    f['_handled'] = any(re.match(r'\s*(?:[-*>]\s*)?\**처리\**\s*:', l) for l in txt.splitlines())
    return f


def candidates(path):
    if path:
        p = path.strip().lstrip('./')
        return [p] if os.path.exists(os.path.join(HUB, p)) and '/done/' not in p and p.endswith('.md') else []
    out = []
    for fp in sorted(glob.glob(os.path.join(DIR, '*', '*.md'))):
        rel = os.path.relpath(fp, HUB).replace(os.sep, '/')
        if os.path.basename(rel).lower() != 'readme.md':
            out.append(rel)
    return out


def in_hold(now):
    lo, hi, a, b = HOLD
    if not (lo <= now.isoweekday() <= hi):
        return False
    t0 = now.replace(hour=a[0], minute=a[1], second=0, microsecond=0)
    t1 = now.replace(hour=b[0], minute=b[1], second=0, microsecond=0)
    return t0 <= now < t1


def receiver():
    r = json.load(open(os.path.join(HUB, 'core', 'signal', 'routes.json'), encoding='utf-8')).get('receiver', {})
    return r.get('routine_id'), r.get('token_secret') or 'SIG_TOKEN_hq'


def token(name):
    for c in (name, name.upper(), name[:10] + name[10:].lower()):
        if os.environ.get(c):
            return os.environ[c]
    return None


def fire(rid, tok, text, timeout=30):
    body = json.dumps({'text': text}, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(API.format(rid=rid), data=body, method='POST', headers={
        'Authorization': 'Bearer ' + tok, 'anthropic-version': API_VERSION, 'anthropic-beta': BETA,
        'Content-Type': 'application/json', 'User-Agent': 'seoks-dispatch/1'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode('utf-8') or '{}')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8') or '{}')
        except ValueError:
            return e.code, {}
    except Exception as e:
        return 0, {'error': {'type': e.__class__.__name__}}


def fire_text(items):
    lines = ['[서브 지휘선] 지휘 본부 지시서 %d장 — 규칙 core/dispatch/README.md 4절대로 처리하세요.' % len(items)]
    for rel, f in items:
        lines.append(f'· {rel} — 받는 곳 {f["_to"]}(신호줄 앱 {TARGETS.get(f["_to"], "?")}) · 급함 {f.get("급함", "-")} · '
                     f'보낸 이 {f.get("보낸 이") or f.get("보낸 곳") or "-"} · 제목 {f["_title"][:80]}')
        lines.append(f'  할 일(요약): {f.get("할 일", "-")[:300]}')
    lines.append('지시서마다: 받는 곳 지침을 지키며 할 일만 하고, 지시서에 "- 처리:" 줄을 더해 core/dispatch/<받는 곳>/done/ 으로 git mv, '
                 '회신 한 장(core/orders/replies/ 또는 core/signal/hq/inbox/, 급함 다음 정기) 뒤 git pull --rebase·푸시하고 끝.')
    return '\n'.join(lines)[:60000]


def run(a):
    now = now_kst(a)
    today = now.strftime('%Y-%m-%d')
    R = rows()
    fired = {p for r in R if r.get('status') == 'fired' for p in r.get('paths', [])}
    items, bad = [], []
    for rel in candidates(a.path):
        if rel in fired:
            continue
        f = parse(rel)
        if f['_handled']:
            continue
        if f['_to'] not in TARGETS:
            bad.append(rel)
            continue
        items.append((rel, f))
    base = {'at': now.isoformat(timespec='seconds'), 'run': os.environ.get('GITHUB_RUN_ID', 'local'),
            'event': os.environ.get('GITHUB_EVENT_NAME', 'local')}
    if bad:
        log(dict(base, status='bad-target', paths=bad, note='받는 곳 폴더 이름이 이름표에 없음(README 2절)'))
    if not items:
        print('새 지시서 없음')
        return 0
    paths = [r for r, _ in items]
    if in_hold(now):
        log(dict(base, status='deferred', paths=paths, note='발행 보호 창(화~토 04:20~08:45) — 08:50 정기 실행이 줍는다'))
        return 0
    n_today = sum(1 for r in R if r.get('status') == 'fired' and str(r.get('at', '')).startswith(today))
    if n_today >= MAX_PER_DAY:
        log(dict(base, status='capped', paths=paths, note=f'하루 상한 {MAX_PER_DAY}회 — 줍기 예약·주문서 실행기 정기 실행이 줍는다'))
        return 0
    rid, tname = receiver()
    tok = token(tname)
    if a.dry or not tok or not rid:
        st = 'dry' if a.dry else ('no-token' if not tok else 'no-route')
        note = {'dry': '시험 — 부르지 않음', 'no-token': f'비밀 없음({tname}) — 부르지 않음',
                'no-route': 'routes.json receiver.routine_id 없음'}[st]
        log(dict(base, status=st, paths=paths, note=note))
        if a.dry:
            print('--- 부를 주소:', API.format(rid=rid)); print(fire_text(items))
        return 0
    text = fire_text(items)
    code, d = 0, {}
    for i, wait in enumerate((0, 5, 15)):
        time.sleep(wait)
        code, d = fire(rid, tok, text)
        if code and code < 500 and code != 0:
            break
    if 200 <= code < 300:
        log(dict(base, status='fired', paths=paths, code=code,
                 session=d.get('claude_code_session_url') or d.get('claude_code_session_id') or ''))
        return 0
    et = (d.get('error') or {}).get('type', '') if isinstance(d, dict) else ''
    log(dict(base, status='failed', paths=paths, code=code, error=et,
             note='줍기 예약이 다음 :07에 수신기를 직접 부른다(README 5절)'))
    return 0


def show():
    for r in rows()[-20:]:
        print(r.get('at'), r.get('status'), len(r.get('paths', [])), '장', r.get('note', ''))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['run', 'show'])
    p.add_argument('--path', default='')
    p.add_argument('--dry', action='store_true')
    p.add_argument('--now', default='')
    a = p.parse_args()
    return run(a) if a.cmd == 'run' else show()


if __name__ == '__main__':
    sys.exit(main() or 0)
