#!/usr/bin/env python3
"""API 실행기 — 계정 B가 한도에 닿았을 때만 B 일감을 Claude API(Claude Code 헤드리스)로 이어받는다.

석스님 12/9 14:53 허락: "그러자.. 이건 b를 우선으로 하고 b가 한도에 도달하면 그 때 b일을 이어받는 용도로 쓰자".
15:03 "40분 너무 길고 20분 정도로 하자.. 그리고 api가 하는 일 b를 비롯하여 다른 아이들이 중복해서 하지 못하게" → 20분, 중복 막기는 core/tools/owner.py.

  python3 core/tools/api_exec.py pick [--max 1] [--dry]     # 이어받을 일감 하나(기본) 처리
  python3 core/tools/api_exec.py status                      # 이번 달 비용·남은 몫

B 먼저 — 이어받는 조건(셋 중 하나):
  ① B가 잡았다가(선점 b-<파일>) 끝내지 못하고 선점이 만료된 지 10분 넘음 + 최근 15분 B 커밋에 그 일감 흔적 없음 → B가 멈춘 것
  ② 일감이 올라온 지(파일 이름 YYYYMMDD-HHMM, 없으면 '할 때' 시각) 60분이 지나도록(12/13 W50 마무리로 20→60) B가 잡지 않음 → B 실행기가 못 깨어남(한도)
  ③ core/b/LIMIT.json 의 until이 지금 뒤 → 전략실·석스님이 'B 한도' 표시(그동안은 바로 이어받음)
안전장치:
  - 한 번에 일감 하나. B와 같은 선점 키라 동시에 잡지 않는다. '- 실행: B만' 일감은 줍지 않는다.
  - 화~토 04:20~08:45에는 줍지 않는다(앱 아침 창). 지우기·키·예약·결제 일은 지시로 막는다.
  - 비용: 출력 json의 total_cost_usd를 core/ops/ask/ledger/<YYYY-MM>.jsonl(app 'api-exec', key 'B')에 적고,
    예산판 core/agents/api_budget.json buckets_usd.agent_exec.cap(달, 그 달만 다르면 cap_month)을 넘으면 멈춤.
  - 끝나면 결과 편지(core/signal/hq/inbox/…-api-결과.md) — 전략실이 처음 며칠 매번 검토.
  - 키 값은 어디에도 쓰지 않는다. 지시는 한국어로만.
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
INBOX = os.path.join(HUB, 'core', 'b', 'inbox')
CLAIMS = os.path.join(HUB, 'core', 'claims')
LIMIT = os.path.join(HUB, 'core', 'b', 'LIMIT.json')
LEDGER = os.path.join(HUB, 'core', 'ops', 'ask', 'ledger')
ROLES = os.path.join(HUB, 'core', 'models', 'roles.json')
BUDGET = os.path.join(HUB, 'core', 'agents', 'api_budget.json')
ME = 'API 실행기'
WAIT_MIN = 60  # 12/13 W50 마무리(D-hq-2026-12-13-W50마무리 ⑧) — 20분 → 60분
RESET_AT = '2026-12-09T19:10'  # 12/9 19:1x 깃발 되돌이 넣음 — 그 전 헛돎은 멈춤 판단에서 뺌
GRACE_MIN = 10
IDENT = ['-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com']


def now():
    return dt.datetime.now(KST)


def sh(*a, **kw):
    return subprocess.run(list(a), cwd=HUB, capture_output=True, text=True, **kw)


def parse_t(s):
    try:
        t = dt.datetime.fromisoformat(s)
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except Exception:  # noqa: BLE001
        return None


def month_cost():
    p = os.path.join(LEDGER, now().strftime('%Y-%m') + '.jsonl')
    tot = 0.0
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get('app') == 'api-exec':
                tot += float(r.get('usd') or 0)
    return tot


def cap():
    try:
        b = json.load(open(BUDGET, encoding='utf-8'))
        k = (b.get('buckets_usd') or {}).get('agent_exec') or {}
        # cap_month = 그 달에만 쓰는 상한({'2026-12': 160}). 없으면 cap
        return float((k.get('cap_month') or {}).get(now().strftime('%Y-%m')) or k.get('cap') or 0)
    except Exception:  # noqa: BLE001
        return 0.0


def lean():
    """예산판 lean 칸의 실행기 규칙(그 달만). exec.general=false면 'B가 60분 안 잡음'·'B 선점 만료'로는 이어받지 않는다(B가 다음 회차에 함)."""
    try:
        b = json.load(open(BUDGET, encoding='utf-8'))
        return ((b.get('lean') or {}).get(now().strftime('%Y-%m')) or {}).get('exec') or {}
    except Exception:  # noqa: BLE001
        return {}


def is_first(name, ln=None):
    """이번 달 'B 먼저' 일감인가(b_first)."""
    pat = (lean() if ln is None else ln).get('b_first')
    return bool(pat and re.search(pat, name))


def first_wait(ln, posted):
    """B 먼저 일감이 B를 기다리는 분. 밤에 올라온 일은 짧게 — 급락이 난 밤에 늦으면 안 된다."""
    n = ln.get('b_first_night') or {}
    if posted and n.get('wait_min'):
        t, a, b = posted.strftime('%H:%M'), n['from'], n['to']
        if (a <= t < b) if a <= b else (t >= a or t < b):
            return int(n['wait_min'])
    return int(ln.get('b_first_wait_min') or WAIT_MIN)


def runs_line(name):
    """일감에 적을 '실행' 칸. 이번 달 B 먼저인 일이면 B를 깨우고, 정한 시간까지 안 잡으면 API가 이어받는다."""
    return 'B 먼저(정한 시간 안에 안 잡으면 API 실행기)' if is_first(name) else 'API'


def model_of(tier):
    try:
        r = json.load(open(ROLES, encoding='utf-8'))
        r = r.get('tiers', r)
        return (r.get(tier) or r['judge'])['model']
    except Exception:  # noqa: BLE001
        return 'claude-opus-5-6'


def morning_window():
    n = now()
    return n.weekday() in (1, 2, 3, 4, 5) and dt.time(4, 20) <= n.time() < dt.time(8, 45)


def b_limited():
    try:
        u = parse_t(json.load(open(LIMIT, encoding='utf-8')).get('until', ''))
        return bool(u and now() < u)
    except Exception:  # noqa: BLE001
        return False


def claim_rec(key):
    p = os.path.join(CLAIMS, key + '.json')
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return None


def posted_at(name, text):
    m = re.match(r'(\d{8})-(\d{4})', name)
    if m:
        return dt.datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M').replace(tzinfo=KST)
    m = re.match(r'(\d{8})-', name)   # 날짜만 있는 이름(예 '20261222-지표탐사-시험') — 그날 0시(12/22 B 고침: 시각이 없어 영영 안 줍던 일)
    if m:
        return dt.datetime.strptime(m.group(1), '%Y%m%d').replace(tzinfo=KST)
    m = re.search(r'(\d{4}-\d{2}-\d{2})\s+(\d{1,2}:\d{2})', text)
    if m:
        return dt.datetime.strptime(m.group(1) + ' ' + m.group(2), '%Y-%m-%d %H:%M').replace(tzinfo=KST)
    return None


def _done(name):
    try:
        sys.path.insert(0, HERE)
        import owner
        return bool(owner.is_done('b_inbox', name))
    except Exception:  # noqa: BLE001
        return False


def due(text):
    if re.search(r'^- 처리:', text, re.M) or re.search(r'^- 실행:\s*B만', text, re.M):
        return False
    # '- ' 없이 본문(## 할 일 아래)에 '할 때:'만 적힌 일감도 읽는다(12/18 수신기판정 1218을 하루 앞서 주운 일 고침)
    m = re.search(r'^\s*(?:[-*]\s*)?할 때:\s*(.*)$', text, re.M)
    if not m:
        return True
    w = m.group(1).strip()
    m2 = re.search(r'(\d{4}-\d{2}-\d{2})(?:\s+(\d{1,2}:\d{2}))?', w)
    if not w or w.startswith('바로') or not m2:
        return True
    # 날짜만 적힌 '할 때'(예 '2026-12-20 KST 발행 뒤')는 그날 0시부터 — 앞날 일감을 바로 줍지 않게(12/13 고침)
    return now() >= dt.datetime.strptime(m2.group(1) + ' ' + (m2.group(2) or '00:00'), '%Y-%m-%d %H:%M').replace(tzinfo=KST)


def why_take(name, text):
    """이어받을 까닭(문자열) 또는 None(B에게 맡김)."""
    try:   # 서버 키가 모두 막힌 동안은 이어받지 않는다 — 호출해도 한도 오류뿐, B 즉시 회차가 잡는다(12/25 계정 A 편지 1925, core/agents/api_down.py)
        sys.path.insert(0, os.path.join(HERE, '..', 'agents'))
        import api_down
        if api_down.live():
            return None
    except Exception:  # noqa: BLE001
        pass
    rec = claim_rec('b-' + name)
    ln = lean()
    first = is_first(name, ln)
    saving = ln.get('general') is False and not first and not b_limited()
    if rec:
        if '· 끝남' in str(rec.get('by') or ''):
            return None                     # B가 끝냈고 PR 합치기만 남음(1/1 끝난 일감 넷을 유료로 다시 하려 함)
        until = parse_t(rec.get('until', ''))
        if until and now() < until:
            return None                     # 누가(B 또는 나) 하는 중
        if rec.get('by', '').startswith('B'):
            if until and (now() - until).total_seconds() < GRACE_MIN * 60:
                return None                 # 만료 직후 — B가 선점을 다시 잡을 틈
            if b_recent(name):
                return None                 # B가 아직 커밋하는 중(선점만 늦음)
            if saving:
                return None                 # 이번 달 아끼기 — B 다음 회차가 이어서 함
            return f"B 선점 만료({rec.get('until')}) — 멈춘 일감 이어받음"
    if not rec and not first and re.search(r'^- 실행:\s*API', text, re.M):
        return "'- 실행: API' 표시 — B가 못 닿는 일감(CHANNEL 2절)"   # 12/22 B 고침: 표시가 있어도 60분·시각 조건을 기다리던 일
    if b_limited():
        return 'B 한도 표시(LIMIT.json)'
    if saving:
        return None
    t = posted_at(name, text)
    wait = first_wait(ln, t) if first else WAIT_MIN
    if t and (now() - t).total_seconds() >= wait * 60 and not rec:
        return f'올라온 지 {wait}분 넘도록 B가 안 잡음'
    return None


def b_recent(name, minutes=15):
    stem = re.sub(r'^\d{8}-\d{4}-', '', name)
    r = sh('git', 'log', f'--since={minutes}.minutes', '--format=%s%n%b')
    return bool(stem) and stem in (r.stdout or '')


def done_mark(name, why):
    try:
        sys.path.insert(0, HERE)
        import owner
        owner.done('b_inbox', name, 'api_exec', why)
    except Exception:  # noqa: BLE001
        pass


def candidates():
    out = []
    for p in sorted(glob.glob(os.path.join(INBOX, '*.md'))):
        t = open(p, encoding='utf-8').read()
        name = os.path.basename(p)[:-3]
        if due(t) and not _done(name):
            w = why_take(name, t)
            if w:
                out.append((p, name, t, w))
    return out


PROMPT = """너는 석스님 투자 시스템의 'API 실행기'다 — 계정 B 실행기가 사용량 한도에 닿아 멈춘 일을 Claude API로 이어받는다({why}).
한국어로만 쓴다(보고·커밋 메시지·코드 주석까지). 질문하지 말고 끝까지 한다.

지금 있는 곳은 허브 저장소(hangseokemail-spec.github.io) 작업 사본이다. 먼저 CLAUDE.md, core/b/CHANNEL.md, core/agents/COMPUTE_NOTICE.md를 읽는다.
일감 파일: {path}
- 일감의 '할 일'대로 한다. 다른 저장소가 필요하면 `git clone --depth 1 https://github.com/hangseokemail-spec/<저장소>`로 받아 같은 신원으로 커밋·푸시한다.
- B가 하다 멈춘 일감일 수 있다: 시작 전에 `git log --oneline -40`과 결과 파일({result})을 보고 이미 한 부분은 다시 하지 않는다.
- 하지 않는 것: 파일·데이터·브랜치 지우기(되돌릴 수 없는 일), 키·비밀값 읽기·쓰기·출력, claude.ai 예약·결제·로그인, 보유 종목·계좌 쓰기,
  화~토 04:20~08:45의 Paper·풍향계(seoks)·Picker(chart/)·브리프(brief/·core/brief/tools/) 파일 수정, 강제 푸시.
  일감이 이런 일을 시키면 그 부분은 하지 말고 결과 편지에 '전략실 몫'으로 남긴다.
- 비공개 장부(seoks-ledger)에 쓸 때는 따로 받은 사본(git clone)에서 쓴다 — 서버의 공용 사본은 몇 분마다 원격으로 되돌려져 커밋 전 파일이 지워진다.
  장부는 크다(1.5GB 안팎): `git clone --depth 1 --filter=blob:none --sparse` 뒤 `git sparse-checkout set <쓸 폴더>`로 필요한 곳만 받는다. 다 올린 사본은 disk-watch가 치운다.
- 숫자는 공동 데이터 풀(core/data/CATALOG.md)에서만. 원천을 화면용으로 직접 부르지 않는다.
- 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 항상 git pull --rebase. 커밋 메시지 끝 줄에 'API 실행기(Claude API)'.
- 끝나면: 결과를 일감이 정한 곳에 쓰고, 일감 파일 맨 아래에 '- 처리: <KST 시각> API 실행기 — <한 줄>'을 더해 core/b/inbox/done/으로 옮긴 뒤
  core/signal/hq/inbox/<YYYYMMDD-HHMM>-api-결과.md 에 결과 편지 한 장(보낸 곳 api-exec · 받는 곳 hq · 급함 다음 정기 · 종류 결과 · 한 일·커밋·남은 것).
- 막히면 같은 편지에 무엇이 막혔나와 대안을 함께 쓴다.
"""


TOOLS = 'Bash,Read,Write,Edit,Glob,Grep'


def claude_run(prompt, tier, max_turns, timeout):
    """헤드리스 Claude Code 한 번. 0턴·0달러로 헛돌면 깃발을 바꿔 다시(12/9 17:51·18:03 헛돎 뒤 — 까닭을 모르는 동안 셋 다 해 봄):
    ① 그 등급+권한 건너뛰기 ② 그 등급+도구 허용 목록(root에서 건너뛰기가 막히는 경우) ③ work 등급+도구 허용 목록(모델 접근이 막히는 경우)."""
    tries = [(model_of(tier), True), (model_of(tier), False), (model_of('work'), False)]
    usd_all, last = 0.0, {}
    for i, (model, skip) in enumerate(tries):
        a = [os.environ.get('CLAUDE_BIN', 'claude'), '-p', prompt, '--output-format', 'json', '--model', model,
             '--max-turns', str(max_turns)]
        a += ['--dangerously-skip-permissions'] if skip else ['--allowedTools', TOOLS, '--permission-mode', 'acceptEdits']
        res = {'model': model, 'skip': skip, 'ok': False, 'usd': 0.0, 'turns': None, 'err': ''}
        try:
            r = subprocess.run(a, cwd=HUB, capture_output=True, text=True, timeout=timeout)
            res['err'] = (r.stderr or '')[-400:]
            try:
                o = json.loads(r.stdout.strip().splitlines()[-1])
                res.update(usd=float(o.get('total_cost_usd') or o.get('cost_usd') or 0), turns=o.get('num_turns'),
                           ok=r.returncode == 0 and not o.get('is_error'))
                if not res['ok']:
                    res['err'] = f"rc={r.returncode} subtype={o.get('subtype')} result={str(o.get('result', ''))[:300]} | {res['err']}"
            except Exception as e:  # noqa: BLE001
                res['err'] = f"rc={r.returncode} 출력 못 읽음({type(e).__name__}) {(r.stdout or '')[-200:]} | {res['err']}"
        except Exception as e:  # noqa: BLE001
            res['err'] = f'{type(e).__name__}: {str(e)[:200]}'
        usd_all += res['usd']
        res['err'] = mask(res['err'])[-400:]
        res['try'] = i + 1
        last = res
        if res['ok'] or res['usd'] > 0.05 or (res['turns'] or 0) > 2:
            break   # 돌기는 했다(성공이든 일하다 실패든) — 깃발 문제가 아니므로 다시 하지 않음
    last['usd_all'] = round(usd_all, 4)
    return last


def push_retry():
    for _ in range(3):
        sh('git', 'pull', '-q', '--rebase', 'origin', 'main')
        if sh('git', 'push', '-q', 'origin', 'HEAD:main').returncode == 0:
            return True
    return False


def ledger(row):
    row.setdefault('bucket', 'agent_exec')   # 예산판 칸(12/19 전략실 인계 5 — '칸 없음' 경보 끄기)
    os.makedirs(LEDGER, exist_ok=True)
    p = os.path.join(LEDGER, now().strftime('%Y-%m') + '.jsonl')
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    rel = os.path.relpath(p, HUB)
    sh('git', 'add', rel)
    sh('git', *IDENT, 'commit', '-q', '-m', 'API 실행기 비용 장부 한 줄', '--', rel)
    push_retry()


def run_one(path, name, text, why, dry=False):
    key = 'b-' + name
    if dry:
        print(f'이어받기(시험): {name} — {why}')
        return 0
    if sh('python3', 'core/tools/claim.py', 'take', key, '--by', ME, '--ttl', '120').returncode != 0:
        return None
    tier = (re.search(r'^- 모델:\s*(top|judge|work)', text, re.M) or [None, 'judge'])[1]
    model = model_of(tier)
    m = re.search(r'^- 결과 둘 곳:\s*(.*)$', text, re.M)
    result = m.group(1).strip() if m else 'core/b/results/<날짜>/'
    prompt = PROMPT.format(path=os.path.relpath(path, HUB), result=result, why=why)
    t0 = now()
    r = claude_run(prompt, tier, 150, int(os.environ.get('API_EXEC_TIMEOUT', '3300')))
    usd, turns, ok, err, model = r['usd_all'], r['turns'], r['ok'], f"{r['try']}번째({r['model']}{'·건너뛰기' if r['skip'] else '·허용목록'}) {r['err']}", r['model']
    sh('git', 'pull', '-q', '--rebase', 'origin', 'main')
    row = {'at': t0.isoformat(timespec='minutes'), 'app': 'api-exec', 'job': name, 'label': '일감', 'model': model,
           'key': 'B', 'batch': False, 'usd': round(usd, 4), 'turns': turns, 'ok': ok, 'why': why,
           'min': round((now() - t0).total_seconds() / 60, 1)}
    if not ok:
        row['err'] = mask(err)[-400:]   # 12/9 18:5x 전략실 — 헛돈 까닭을 남김(키 모양은 가림)
    ledger(row)
    if ok:
        done_mark(name, why)
    sh('python3', 'core/tools/claim.py', 'release', key, '--by', ME)
    print(('끝' if ok else '실패') + f': {name} · {usd:.2f}달러 · {turns}턴 · {why}')
    if not ok:
        print(err, file=sys.stderr)
    return 0 if ok else 1


HQ_INBOX = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
FALLBACK_MIN = 15  # 수신기가 이만큼 지나도 못 했으면 API 대타
LETTER_PROMPT = """너는 석스님 투자 시스템 전략실의 '편지 즉시 처리기'다(Claude API, 2026-12-09 19:09 석스님 "편지를 보내는 것이 트리거가 되어서 깨우는 형태가 좋겠는데.. 이때 api 쓰자").
한국어로만 쓴다(보고·커밋 메시지까지). 질문하지 말고 끝까지 한다.
지금 있는 곳은 허브 저장소(hangseokemail-spec.github.io) 작업 사본이다. 먼저 core/NOW.md, core/signal/README.md의 6절(겹침 규칙)·6-3절(계정 B 편지 — 그 자리에서 판정까지)·8절을 읽는다.
처리할 편지(전략실 편지함, 계정 B가 보냄 — 이 실행기가 이미 선점함): 
{files}
- 6-3절대로: 결과만 있는 편지는 처리 줄 + done/. B가 '막힌 것과 대안'·'전략실이 정할 것'에 낸 물음은 B가 낸 대안을 기본으로 채택해 판정하고, 할 일은 B 편지함 core/b/inbox/<YYYYMMDD-HHMM>-수신기판정-<원편지 시각>.md 한 장으로(여러 편지면 한 장에 모아도 됨). 동료 검수 판정 기준도 6-3절.
- 전략실로 넘기는 것(석스님만 할 일·decision_guard 2·사전등록/동결 숫자·서버 작업 켜고 끄기·돈 한도·지우기)은 core/orders/replies/<YYYYMMDD-HHMM>-hq-B편지-전략실몫.md 에 '제가 고르면 A'와 함께. 이것만 있을 때 끝에 한 줄 보고에 적는다.
- 편지마다 맨 위에 '- 처리: <KST 시각> 편지 즉시 처리기(API) — <한 줄>'을 더하고 `git mv`로 core/signal/hq/inbox/done/ 에 옮긴다.
- 하지 않는 것: 파일·데이터·브랜치 지우기, 키·비밀값 읽기·쓰기·출력, 예약·결제·로그인, 보유 종목·계좌 쓰기, 강제 푸시, 화~토 04:20~08:45의 브리프·Paper·풍향계·Picker 파일 수정, 서버 jobs.json enabled 바꾸기.
- 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 항상 git pull --rebase, 커밋 메시지 끝 줄 '편지 즉시 처리기(Claude API)'.
- 마지막 출력은 한 줄: '편지 n장 처리 — 판정 일감 <파일 또는 없음> · 전략실 몫 <있음/없음>'.
"""


ASK_HEAD = re.compile(r'^##+\s*(막힌|막힘|전략실|정할|판단|요청|선생님|석스님|검수 요청|고칠|문제|대안|오류|틀린|위험|어긋남|의심)', re.M)
KIND_ASK = re.compile(r'종류:[^\n]*(문제|대안|고칠|실패|의심)')   # 12/11: 머리에 '문제와 대안'이라 적은 편지가 '결과 보고만'으로 닫히던 것 막기
NONE_BODY = re.compile(r'^\s*[-*]?\s*(없음|없다|해당 없음|막힌 것 없음)[.。]?\s*$')


def needs_ai(text):
    """물을 것이 있는 편지인가 — '막힌 것·전략실이 정할 것·검수 요청' 같은 절에 '없음'이 아닌 줄이 하나라도 있으면 참."""
    if KIND_ASK.search(text[:600]):
        return True
    for m in ASK_HEAD.finditer(text):
        body = text[m.end():].split('\n## ', 1)[0]
        lines = [l for l in body.splitlines()[1:] if l.strip() and not l.strip().startswith('소모')]
        if any(not NONE_BODY.match(l) for l in lines):
            return True
    return False


def close_plain(p):
    """물을 것 없는 결과 편지는 AI 없이 닫음(0원) — 처리 줄 + done/."""
    if sh('python3', 'core/tools/claim.py', 'take', 'signal-' + os.path.basename(p), '--by', '편지 즉시 처리기(코드)', '--ttl', '5').returncode != 0:
        return None
    t = open(p, encoding='utf-8').read()
    line = f"- 처리: {now():%Y-%m-%d %H:%M} 편지 즉시 처리기(코드) — 결과 보고만, 물을 것 없음\n"
    open(p, 'w', encoding='utf-8').write(line + t)
    rel = os.path.relpath(p, HUB)
    dst = os.path.join('core', 'signal', 'hq', 'inbox', 'done', os.path.basename(p))
    sh('git', 'add', rel)
    sh('git', 'mv', '-k', rel, dst)
    return dst


def pending_letters():
    out = []
    for p in sorted(glob.glob(os.path.join(HQ_INBOX, '*-b-*.md'))):
        try:
            t = open(p, encoding='utf-8').read()
        except OSError:
            continue
        if re.search(r'^\s*(?:[-*>]\s*)?\**처리\**\s*:', t, re.M):
            continue
        out.append(p)
    return out


def letters(dry=False):
    """전략실 편지함의 계정 B 편지를 오자마자 Claude API로 처리(서버 hq-letter-api가 편지 푸시를 보고 부름)."""
    if morning_window():
        print('편지 처리기: 편지 없음(아침 창 — 08:45 뒤)')
        return 0
    if idle_twice():
        print('편지 처리기: 편지 없음(API 실행기 멈춤 — 수신기가 15분 뒤 대신 받음)')
        return 0
    spent, c = month_cost(), cap()
    if c and spent >= c:
        print(f'편지 처리기: 편지 없음(이번 달 몫 다 씀 {spent:.2f}/{c:.0f}달러 — 수신기가 대신 받음)')
        return 0
    todo = pending_letters()
    if not todo:
        print('편지 처리기: 편지 없음')
        return 0
    # 12/9 19:16 석스님 "비용이 그리 많이 들면" — 결과만 있는 편지는 코드가 0원으로 닫고, 물을 것이 있는 편지만 AI로
    plain = [p for p in todo if not needs_ai(open(p, encoding='utf-8').read())]
    if plain and not dry:
        plain = [p for p in plain if close_plain(p)]
        sh('git', *IDENT, 'commit', '-q', '-m', f'편지 즉시 처리기(코드): 결과 보고 {len(plain)}장 닫음 — 물을 것 없음')
        push_retry()
        print(f'편지 처리기: 결과 보고 {len(plain)}장 코드로 닫음(0원)')
    todo = [p for p in todo if p not in plain]
    # 12/9 19:16 석스님 "겨우 그거 확인하는데 그정도 비용이 드는건 별로" — 판정은 신호 수신기(구독)가 먼저 바로 하고,
    # API는 수신기가 15분 안에 못 했을 때만(대타)
    def age_min(p):
        m = re.match(r'(\d{8})-(\d{4})', os.path.basename(p))
        if not m:
            return 999
        t = dt.datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M').replace(tzinfo=KST)
        return (now() - t).total_seconds() / 60
    todo = [p for p in todo if age_min(p) >= FALLBACK_MIN]
    if not todo:
        if dry and plain:
            print(f'편지 처리기(시험): 코드로 닫을 결과 보고 {len(plain)}장')
            return 0
        print('편지 처리기: 편지 없음(남은 물음 없음)')
        return 0
    if lean().get('letters') is False:
        print('편지 처리기: 편지 없음(이번 달 아끼기 — 물을 것 있는 편지는 신호 수신기가 받음)')
        return 0
    if dry:
        print(f'편지 처리기(시험): {len(todo)}장 — ' + ', '.join(os.path.basename(x) for x in todo))
        return 0
    took = []
    for p in todo[:12]:
        if sh('python3', 'core/tools/claim.py', 'take', 'signal-' + os.path.basename(p), '--by', '편지 즉시 처리기(API)', '--ttl', '40').returncode == 0:
            took.append(p)
    if not took:
        print('편지 처리기: 편지 없음(모두 다른 세션이 처리 중)')
        return 0
    t0 = now()
    files = '\n'.join('- ' + os.path.relpath(p, HUB) for p in took)
    # 12/9 20:09 석스님 "수신기가 좋은 모델일 이유가 없잖아" — 편지 판정은 늘 work(Sonnet). 무거운 판단(사전등록·동결 등)은 어차피 전략실로 넘김
    r = claude_run(LETTER_PROMPT.format(files=files), 'work', 80, 1800)
    sh('git', 'pull', '-q', '--rebase', 'origin', 'main')
    row = {'at': t0.isoformat(timespec='minutes'), 'app': 'api-exec', 'job': f'편지 {len(took)}장', 'label': '편지',
           'model': r['model'], 'key': 'B', 'batch': False, 'usd': r['usd_all'], 'turns': r['turns'], 'ok': r['ok'],
           'min': round((now() - t0).total_seconds() / 60, 1)}
    if not r['ok']:
        row['err'] = f"{r['try']}번째 {r['err']}"
    ledger(row)
    for p in took:
        sh('python3', 'core/tools/claim.py', 'release', 'signal-' + os.path.basename(p), '--by', '편지 즉시 처리기(API)')
    print(('끝' if r['ok'] else '실패') + f": 편지 {len(took)}장 · {r['usd_all']:.2f}달러 · {r['turns']}턴")
    return 0 if r['ok'] else 1


def mask(t):
    return re.sub(r'(sk-ant-[A-Za-z0-9_-]{4})[A-Za-z0-9_-]+', r'\1…', str(t or ''))


def idle_twice():
    """최근 일감 두 번이 모두 0달러·실패면 멈춤(12/9 17:51·18:03 헛돎 뒤) — 그 뒤 diag가 통과하면 풀림."""
    rows = []
    for p in sorted(glob.glob(os.path.join(LEDGER, '*.jsonl')))[-2:]:
        for line in open(p, encoding='utf-8'):
            try:
                o = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if o.get('app') == 'api-exec' and o.get('label') in ('일감', '진단', '편지'):
                rows.append(o)
    rows = [o for o in rows if o.get('at', '') >= RESET_AT]   # 되돌이(claude_run) 넣은 뒤부터만 셈
    rows.sort(key=lambda o: o.get('at', ''))
    if rows and rows[-1].get('label') == '진단' and rows[-1].get('ok'):
        return False
    jobs = [o for o in rows if o.get('label') in ('일감', '편지')][-2:]
    return len(jobs) == 2 and all((not o.get('ok')) and not o.get('usd') for o in jobs)


def _probe(model, skip):
    a = [os.environ.get('CLAUDE_BIN', 'claude'), '-p', "한국어로 '시험 성공' 한 줄만 답하라. 도구는 쓰지 마라.",
         '--output-format', 'json', '--model', model, '--max-turns', '2']
    if skip:
        a.append('--dangerously-skip-permissions')
    res = {'model': model, 'skip': skip, 'ok': False}
    try:
        r = subprocess.run(a, cwd=HUB, capture_output=True, text=True, timeout=240)
        res['rc'] = r.returncode
        res['stderr'] = mask((r.stderr or '')[-400:])
        try:
            o = json.loads(r.stdout.strip().splitlines()[-1])
            res.update({'subtype': o.get('subtype'), 'is_error': bool(o.get('is_error')), 'turns': o.get('num_turns'),
                        'result': mask(str(o.get('result', ''))[:300]),
                        'usd': round(float(o.get('total_cost_usd') or 0), 4)})
            res['ok'] = r.returncode == 0 and not o.get('is_error')
        except Exception as e:  # noqa: BLE001
            res['stdout'] = mask((r.stdout or '')[-400:])
            res['parse'] = type(e).__name__
    except Exception as e:  # noqa: BLE001
        res['error'] = mask(f'{type(e).__name__}: {str(e)[:200]}')
    return res


def diag():
    """헛도는 까닭 가려내기 → core/ops/api_exec_diag.json: ① 실제 일감과 같은 judge+권한 건너뛰기 ② judge만 ③ fast+권한 건너뛰기."""
    t0 = now()
    res = {'at': t0.isoformat(timespec='minutes'), 'uid': os.getuid() if hasattr(os, 'getuid') else None,
           'home_writable': os.access(os.path.expanduser('~'), os.W_OK)}
    try:
        v = subprocess.run([os.environ.get('CLAUDE_BIN', 'claude'), '--version'], capture_output=True, text=True, timeout=60)
        res['version'] = (v.stdout or v.stderr).strip()[:80]
    except Exception as e:  # noqa: BLE001
        res['version'] = f'{type(e).__name__}'
    res['probes'] = [_probe(model_of('judge'), True), _probe(model_of('judge'), False), _probe(model_of('fast'), True)]
    res['ok'] = any(x['ok'] for x in res['probes'])   # 하나라도 되면 claude_run 되돌이로 일할 수 있음
    res['works_with'] = [f"{x['model']}{'·건너뛰기' if x['skip'] else '·허용목록'}" for x in res['probes'] if x['ok']]
    p = os.path.join(HUB, 'core', 'ops', 'api_exec_diag.json')
    json.dump(res, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sh('git', 'pull', '-q', '--rebase', 'origin', 'main')
    sh('git', 'add', os.path.relpath(p, HUB))
    sh('git', *IDENT, 'commit', '-q', '-m', 'API 실행기 진단 ' + ('통과' if res['ok'] else '실패'), '--', os.path.relpath(p, HUB))
    push_retry()
    ledger({'at': res['at'], 'app': 'api-exec', 'job': 'diag', 'label': '진단', 'model': model_of('judge'),
            'key': 'B', 'batch': False, 'usd': round(sum(x.get('usd') or 0 for x in res['probes']), 4), 'ok': res['ok']})
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res['ok'] else 1


def livetest(push=False):
    """설치·키·비용 장부가 도는지 아주 짧게 시험 — Claude를 실제로 부른다(돈이 듦). --push일 때만 결과·비용을 허브에 올린다(일감은 건드리지 않음) → core/ops/api_exec_selftest.json."""
    t0 = now()
    res = {'at': t0.isoformat(timespec='minutes'), 'ok': False}
    try:
        v = subprocess.run([os.environ.get('CLAUDE_BIN', 'claude'), '--version'], capture_output=True, text=True, timeout=60)
        res['version'] = (v.stdout or v.stderr).strip()[:80]
        r = subprocess.run([os.environ.get('CLAUDE_BIN', 'claude'), '-p', "한국어로 '시험 성공' 한 줄만 답하라. 도구는 쓰지 마라.",
                            '--output-format', 'json', '--model', model_of('fast'), '--max-turns', '1'],
                           cwd=HUB, capture_output=True, text=True, timeout=300)
        o = json.loads(r.stdout.strip().splitlines()[-1])
        res.update({'reply': str(o.get('result', ''))[:60], 'usd': round(float(o.get('total_cost_usd') or 0), 4),
                    'is_error': bool(o.get('is_error')), 'rc': r.returncode})
        res['ok'] = r.returncode == 0 and not o.get('is_error')
    except Exception as e:  # noqa: BLE001
        res['error'] = f'{type(e).__name__}: {str(e)[:200]}'
    p = os.path.join(HUB, 'core', 'ops', 'api_exec_selftest.json')
    json.dump(res, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if not push:
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res['ok'] else 1
    sh('git', 'add', os.path.relpath(p, HUB))
    sh('git', *IDENT, 'commit', '-q', '-m', 'API 실행기 자체 시험 ' + ('통과' if res['ok'] else '실패'), '--', os.path.relpath(p, HUB))
    push_retry()
    if res.get('usd'):
        ledger({'at': res['at'], 'app': 'api-exec', 'job': 'selftest', 'label': '시험', 'model': model_of('fast'),
                'key': 'B', 'batch': False, 'usd': res['usd'], 'ok': res['ok']})
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res['ok'] else 1


def main(argv):
    cmd = argv[0] if argv else 'pick'
    if {'-h', '--help'} & set(argv) or cmd not in ('pick', 'selftest', 'livetest', 'diag', 'letters', 'status'):
        # 1/1: --help를 물었는데 일감을 잡고 유료 AI를 띄웠다. 모르는 말이면 아무것도 하지 않는다
        print(__doc__)
        return 0 if {'-h', '--help'} & set(argv) else 2
    if cmd == 'selftest':   # 다른 도구의 selftest는 돈이 안 드는데 이것만 실제 호출·푸시를 해서 점검하던 AI가 걸렸다(12/22)
        print('이 도구의 시험은 실제 유료 호출입니다 — `api_exec.py livetest [--push]`')
        return 2
    if cmd == 'livetest':
        return livetest('--push' in argv)
    if cmd == 'diag':
        return diag()
    if cmd == 'letters':
        return letters('--dry' in argv)
    if cmd == 'status':
        print(json.dumps({'month_usd': round(month_cost(), 2), 'cap_usd': cap(), 'b_limited': b_limited()},
                         ensure_ascii=False))
        return 0
    dry = '--dry' in argv
    mx = int(argv[argv.index('--max') + 1]) if '--max' in argv else 1
    if morning_window():
        print('API 실행기: 일감 없음(아침 창)')
        return 0
    if idle_twice():
        print('API 실행기: 일감 없음(최근 두 번 0달러로 헛돎 — 멈춤, `api_exec.py diag` 통과하면 풀림)')
        return 0
    spent, c = month_cost(), cap()
    if c and spent >= c:
        print(f'API 실행기: 일감 없음(이번 달 몫 다 씀 {spent:.2f}/{c:.0f}달러)')
        return 0
    keep = float(lean().get('b_first_reserve_usd') or 0)   # 상한의 마지막 몫은 B 먼저 일감(계좌 판단)에만 — 다른 일이 다 써 버리지 않게
    done = 0
    for path, name, text, why in candidates():
        if done >= mx:
            break
        if c and spent >= c - keep and not is_first(name):
            continue
        if run_one(path, name, text, why, dry) is not None:
            done += 1
    if not done:
        print('API 실행기: 일감 없음')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
