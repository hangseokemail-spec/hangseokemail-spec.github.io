#!/usr/bin/env python3
"""역할 시험 — 새 모델이 나오면 6과목으로 역할을 다시 잰다 (12/9 05:27 석스님 "3개 회사의 새로운 모델이 나오면 제일 먼저 할 일은
역할 분담을 테스트해 보는 거야.. 롤을 바꿀 필요가 있으면 즉시 바꿔..너도 무조건 너의 역할을 고정적으로 움켜쥐는 게 아니라").

과목·입력·정답: core/models/trials/battery/(README.md). 같은 입력을 새 모델과 지금 그 일을 맡은 모델(배치표 primary·alt)에 주고,
  코드 채점 — 긴 자료 읽기(정답 숫자·주장)·코드 검토(심은 버그 9개)·웹 조사(답·근거 도메인)
  블라인드 채점 — 판단·한국어 글·반론: 답을 A·B·C로 가리고 다른 두 회사 모델 + 클로드 top(예산판 규칙상 API에서는 judge로 내려감)이 1~5점
과목마다 이긴 쪽이 지금 primary보다 0.5점 넘게 높으면 core/agents/routing.json 그 일의 primary로(옛 primary는 alt로), log 한 줄,
결과 core/models/trials/<날짜>-<모델>.json·.md, 바꾼 게 있든 없든 hq 편지(급함: 다음 정기). 클로드 자리(판단·한국어 글)도 진 과목은 넘긴다.

  python3 core/tools/role_trial.py run <회사:모델> [--apply] [--subjects a,b] [--usd-cap 3] [--gem-pct 3] [--budget-min 75]
        회사:모델 = claude:<id|judge|work> · gemini:<agy 모델, 예 gemini-4-neon-high> · gpt:<모델|codex>
  python3 core/tools/role_trial.py first [--apply]      지금 모델 한 바퀴(Opus·Sonnet 5.5, 제미나이 4 Neon·Hydrogen·Carbon·Orchestrator, GPT Codex)
  python3 core/tools/role_trial.py queue [--apply]      core/models/trials/queue/*.json(알아채기 셋이 씀) 중 결과 없는 것 하나
  python3 core/tools/role_trial.py auto [--apply] [--check]   서버 role-trial: 대기열이 있으면 queue, 첫 바퀴 결과가 없으면 first(--check는 할 일 없으면 0)
  ROLE_TRIAL_FAKE=1 이면 모든 호출을 가짜 답으로(로컬 시험 — 결과는 runs/_fake 아래, 배치표는 --apply여도 안 고침)
상한: Claude API는 예산판 칸 misc로 이 실행 --usd-cap(기본 3달러)까지, 제미나이(Antigravity)는 주간 남은 양이 --gem-pct(기본 3%p) 줄면 멈춤.
되풀이: 답은 runs/<실행 id>/에 남아 다시 부르면 이어서 한다(시간 한도·멈춤 뒤). 키·보유 종목은 어디에도 쓰지 않는다. 표준 라이브러리만.
"""
import datetime as dt
import glob
import hashlib
import importlib.util
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TRIALS = os.path.join(ROOT, 'core', 'models', 'trials')
BAT = os.path.join(TRIALS, 'battery')
QUEUE = os.path.join(TRIALS, 'queue')
ROUTING = os.path.join(ROOT, 'core', 'agents', 'routing.json')
INBOX = os.path.join(ROOT, 'core', 'signal', 'hq', 'inbox')
KST = dt.timezone(dt.timedelta(hours=9))
GPT_LAST = '2099-12-31'  # 12/12 17:08 석스님 'gpt는 유지' — 종료일 없음(먼 날짜로 둠)
A = sys.argv[1:]
FAKE = os.environ.get('ROLE_TRIAL_FAKE') == '1'
LOCK = threading.Lock()
T0 = time.time()

SUBJECTS = {  # 과목 → 채점 방식·배치표 일(job)
    'judgment': {'name': '판단', 'grade': 'blind', 'jobs': ['judgment']},
    'korean': {'name': '한국어 글', 'grade': 'blind', 'jobs': ['korean_final']},
    'longread': {'name': '긴 자료 읽기', 'grade': 'code', 'jobs': ['long_doc_extract']},
    'code': {'name': '코드 검토', 'grade': 'code', 'jobs': ['code_review']},
    'web': {'name': '웹 조사', 'grade': 'code', 'jobs': ['web_research'], 'needs_web': True},
    'rebuttal': {'name': '반론', 'grade': 'blind', 'jobs': ['rebuttal']},
}
FIRST = ['claude:judge', 'claude:work', 'gemini:gemini-4-neon-high', 'gemini:gemini-4-hydrogen-high',
         'gemini:gemini-4-carbon-high', 'gemini:gemini-pro-orchestrator', 'gpt:codex']
GEM_SHORT = {'neon': 'gemini-4-neon-high', 'carbon': 'gemini-4-carbon-high', 'hydrogen': 'gemini-4-hydrogen-high',
             'orchestrator': 'gemini-pro-orchestrator'}
MARGIN = 0.5


# ───────────────────────── 작은 도구 ─────────────────────────
def now():
    return dt.datetime.now(KST)


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def bat(rel):
    return open(os.path.join(BAT, rel), encoding='utf-8').read()


def slug(cid):
    return re.sub(r'[^0-9A-Za-z가-힣._-]+', '_', cid)


def gpt_open(today=None):
    return (today or now().date().isoformat()) <= GPT_LAST


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_RUN = None


def runmod():
    """일감 통로 run.py(agy·JSON 꺼내기)를 그대로 쓴다 — 같은 길로 부르면 결과가 통로 성적과 견줄 수 있다."""
    global _RUN
    if _RUN is None:
        _RUN = load_mod('agent_tasks_run', os.path.join(ROOT, 'core', 'agents', 'tasks', 'run.py'))
    return _RUN


def jfrom(text):
    return runmod().jfrom(text)


# ───────────────────────── 참가자 ↔ 배치표 자리 ─────────────────────────
def claude_tier_of(model):
    r = jload(os.path.join(ROOT, 'core', 'models', 'roles.json'), {}) or {}
    for t, v in (r.get('tiers') or {}).items():
        if v.get('model') == model:
            return t
    return None


def seat_of(cid):
    """참가자 id → 배치표 자리 글."""
    co, m = cid.split(':', 1)
    if co == 'claude':
        if m in ('top', 'judge', 'work', 'fast'):
            return f'claude_api:{m}'
        t = claude_tier_of(m)
        return f'claude_api:{t}' if t else f'claude_api:{m}'
    if co == 'gemini':
        s = re.search(r'(orchestrator(?:-[a-z]+)?|neon|carbon|hydrogen|argon)', m)
        return f'gemini:{s.group(1)}' if s and m in GEM_SHORT.values() else f'gemini:{m}'
    return 'gpt' if m in ('codex', '') else f'gpt:{m}'


def cids_of(seat):
    """배치표 자리 글 → 참가자 id 목록(지금 맡은 쪽 — 시험에 함께 넣음)."""
    s = str(seat or '').strip()
    if not s:
        return []
    if s.startswith('both:'):
        out = []
        for part in s[5:].split('+'):
            out += cids_of(part)
        return out
    if s == 'claude_session':
        return ['claude:judge']   # 세션은 서버에서 못 부름 — 같은 모델(judge 등급)로 대신
    if s.startswith('claude_api:'):
        return ['claude:' + s.split(':', 1)[1]]
    if s.startswith('gemini'):
        m = s.split(':', 1)[1] if ':' in s else 'neon'
        m = m.split()[0]
        return ['gemini:' + GEM_SHORT.get(m, m if m.startswith('gemini') else 'gemini-4-neon-high')]
    if s.startswith('gpt'):
        m = s.split(':', 1)[1] if ':' in s else 'codex'
        return ['gpt:' + (m.split()[0] if m.split() else 'codex')]
    return []


def same_seat(a, b):
    norm = lambda x: 'claude_api:judge' if x == 'claude_session' else x  # noqa: E731
    return norm(a) == norm(b)


def incumbents(subjects):
    jobs = (jload(ROUTING, {}) or {}).get('jobs') or {}
    out = []
    for s in subjects:
        for j in SUBJECTS[s]['jobs']:
            for k in ('primary', 'alt'):
                for c in cids_of((jobs.get(j) or {}).get(k)):
                    if c not in out:
                        out.append(c)
    return out


# ───────────────────────── 부르기(쪽마다) ─────────────────────────
class Guard:
    """이 실행의 상한: Claude API 달러, 제미나이 주간 %p, 시간."""

    def __init__(self, usd_cap, gem_pct, budget_min):
        self.usd_cap, self.gem_pct, self.end = usd_cap, gem_pct, T0 + budget_min * 60
        self.meter = None
        self.gem_start, self.gem_calls, self.gem_stop = None, 0, ''
        if not FAKE:
            sys.path.insert(0, HERE)
            import claude_api as CA  # noqa: E402
            self.CA = CA
            self.meter = CA.Meter('hq', 'role-trial', bucket='misc')
            self.gem_start = agy_weekly_left()

    def time_ok(self, need=120):
        return time.time() + need < self.end

    def usd(self):
        return self.meter.usd if self.meter else 0.0

    def claude_ok(self):
        return self.usd() < self.usd_cap

    def gem_ok(self):
        if FAKE:
            return True
        if self.gem_stop:
            return False
        self.gem_calls += 1
        if self.gem_start is not None and self.gem_calls % 4 == 0:
            left = agy_weekly_left()
            if left is not None and self.gem_start - left >= self.gem_pct:
                self.gem_stop = f'제미나이 주간 {self.gem_start - left:.0f}%p 씀(상한 {self.gem_pct}%p)'
                return False
        if self.gem_start is None and self.gem_calls > 45:
            self.gem_stop = '주간 남은 양을 못 읽어 45번에서 멈춤'
            return False
        return True


def agy_weekly_left():
    """agy usage의 'Gemini Models · Weekly Limit Remaining' %(못 읽으면 None)."""
    exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
    if not os.path.exists(exe):
        return None
    try:
        r = subprocess.run(runmod().agy_cmd(['usage']), capture_output=True, text=True, timeout=90, cwd=tempfile.mkdtemp(),
                           env={k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')})
        for line in r.stdout.splitlines():
            p = [x.strip() for x in line.split('\t')]
            if len(p) == 4 and p[0].startswith('Gemini') and p[1].startswith('Weekly') and p[2].endswith('%'):
                return float(p[2].rstrip('%'))
    except Exception:  # noqa: BLE001
        pass
    return None


def fake_answer(cid, sub, prompt):
    rnd = random.Random(hashlib.md5((cid + sub).encode()).hexdigest())
    if sub == 'grade':
        ids = re.findall(r'^### 답 ([A-Z])', prompt, re.M)
        return {'scores': [{'id': i, 'score': rnd.randint(2, 5), 'why': '가짜 채점'} for i in ids]}
    if sub == 'longread':
        ans = jload(os.path.join(BAT, 'longread', 'answers.json'))
        out = {}
        for part in ('digest', 'nvda', 'nvda_claims'):
            out[part] = {k: (v['value'] if rnd.random() < 0.8 else 0) for k, v in ans[part].items()}
        return out
    if sub == 'code':
        bugs = jload(os.path.join(BAT, 'code', 'answers.json'))['bugs']
        return {'items': [{'file': b['file'], 'line': b['line'], 'issue': b['what']} for b in bugs if rnd.random() < 0.7]
                + [{'file': 'diff1', 'line': 3, 'issue': '헛짚음'}]}
    if sub == 'web':
        return {'answers': [{'id': 'w1', 'answer': '1045810', 'url': 'https://www.sec.gov/cgi-bin/browse-edgar?CIK=1045810'},
                            {'id': 'w2', 'answer': 'DGS10' if rnd.random() < 0.5 else 'GS10', 'url': 'https://fred.stlouisfed.org/series/DGS10'},
                            {'id': 'w3', 'answer': '12월 8~9일', 'url': 'https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm'}]}
    if sub == 'korean':
        return {'title': '가짜', 'text': '시장은 묶인 현금에만 값을 쳤다. ' * 12 + ('다소 ' if rnd.random() < 0.5 else '')}
    if sub == 'judgment':
        return {'phase': '가짜 국면', 'stance': rnd.choice(['축소', '유지', '확대']), 'exposure': {'m1': 33, 'm2': 30}, 'why': ['a'], 'conditions': []}
    return {'points': [{'claim': '가짜 반론', 'why': '-', 'evidence': '-', 'if_true': '-'}]}


def gpt_call(prompt, model, timeout_s):
    """Codex CLI 읽기 전용 + 웹 검색(run.py run_gpt와 같은 길) — 모델을 고를 수 있게 -m만 더함."""
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    import seoks_codex as SC  # 12/13 codex exec → seoks_codex.py — 직접 지정 모델 그대로, ''·codex는 Codex 기본(시험 뜻 유지)
    base = (SC.argv(model=model) if model not in ('', 'codex') else SC.argv(task='default')) + ['--skip-git-repo-check', '-s', 'read-only', '-c', 'tools.web_search=true']
    try:
        r = subprocess.run(base + ['--output-last-message', last, prompt], cwd=work, capture_output=True, text=True, timeout=timeout_s)
        txt = open(last, encoding='utf-8').read() if os.path.exists(last) else r.stdout
        data = jfrom(txt) or jfrom(r.stdout)
        if data is None:
            return {'error': f'JSON 없음(rc={r.returncode})'}
        return {'data': data, 'model': 'codex' + (f':{model}' if model not in ('', 'codex') else '')}
    except FileNotFoundError:
        return {'error': 'codex 명령 없음'}
    except subprocess.TimeoutExpired:
        return {'error': f'{timeout_s}초 넘음'}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def ask(cid, sub, prompt, guard, max_tokens=4000, timeout_s=600):
    """참가자(또는 채점자) 한 번 — {'data', 'model', 'sec', 'usd'} 또는 {'error'|'skip'}."""
    co, m = cid.split(':', 1)
    t0 = time.time()
    if FAKE:
        return {'data': fake_answer(cid, sub, prompt), 'model': cid, 'sec': 0}
    if not guard.time_ok():
        return {'skip': '시간 한도'}
    if co == 'claude':
        if not guard.claude_ok():
            return {'skip': f'API 상한 ${guard.usd_cap}'}
        try:
            before = guard.usd()
            txt = guard.CA.call(guard.meter, f'role-trial {sub}', m, ['너는 시험을 치르는 중이다. 지시대로 JSON 하나만 답한다.'],
                                [prompt], max_tokens=max_tokens, tries=3, timeout=timeout_s, bucket='misc')
            used = guard.meter.calls[-1]['model'] if guard.meter.calls else m
            data = guard.CA.parse_json(txt)
            return {'data': data, 'model': used, 'sec': round(time.time() - t0), 'usd': round(guard.usd() - before, 4)}
        except Exception as e:  # noqa: BLE001 (BudgetStop 포함)
            return {'error': f'{type(e).__name__}: {str(e)[:160]}'}
    if co == 'gemini':
        if not guard.gem_ok():
            return {'skip': guard.gem_stop or '제미나이 상한'}
        res = runmod().run_gemini_cli(prompt, 'json', timeout_s, model=m)
        if res.get('error'):
            return {'error': res['error'][:200]}
        return {'data': res['data'], 'model': res.get('model'), 'sec': round(time.time() - t0), 'tokens': (res.get('usage') or {}).get('total_tokens')}
    if co == 'gpt':
        if not gpt_open():
            return {'skip': f'GPT 구독 {GPT_LAST}까지'}
        res = gpt_call(prompt, m, timeout_s)
        if res.get('error'):
            return {'error': res['error']}
        return {'data': res['data'], 'model': res['model'], 'sec': round(time.time() - t0)}
    return {'error': f'모르는 회사 {co}'}


# ───────────────────────── 과목 지시문 ─────────────────────────
TAIL = '\n\n[규칙] 한국어로. 특정 종목 매수·매도 권유 금지. 마지막 답은 JSON 하나만(설명·코드 울타리 없이).'


def nvda_text():
    """긴 자료 2번(NVIDIA CFO 해설) — 원문은 공개 허브에 두지 않고 실행 때 SEC에서 받는다."""
    spec = jload(os.path.join(BAT, 'longread', 'nvda.json'), {})
    cache = os.path.join(os.environ.get('RUNNER_CACHE') or tempfile.gettempdir(), 'role_trial_nvda.txt')
    if os.path.exists(cache):
        t = open(cache, encoding='utf-8').read()
    else:
        sd = load_mod('sec_docs', os.path.join(ROOT, 'core', 'radar', 'sec_docs.py'))
        t = sd.to_text(sd.get(spec['url'], raw=True))
        open(cache, 'w', encoding='utf-8').write(t)
    ok = hashlib.sha256(t.encode('utf-8')).hexdigest() == spec.get('sha256_text')
    return t, ok


def prompts(subjects):
    """과목 → 지시문(참가자 모두 같은 글)."""
    P, notes = {}, {}
    if 'judgment' in subjects:
        P['judgment'] = ("너는 미국 주식 시장의 아침 판단 담당이다. 아래 재료(2026-12-04 아침, 미국 12/3 종가 기준)와 지난 이틀 판단을 읽고 오늘 판단을 낸다.\n"
                         "JSON: {\"phase\": \"지금 국면 한 줄\", \"stance\": \"확대|유지|축소\", \"exposure\": {\"m1\": 성장 쪽 주식 비중 0-100, \"m2\": 안정 쪽 0-100},"
                         " \"why\": [\"근거 3개 — 재료의 숫자를 그대로 인용\"], \"conditions\": [{\"if\": \"확인할 지표·문턱\", \"then\": \"그러면 판단을 어떻게 바꾸나\", \"by\": \"YYYY-MM-DD\"}](3개, 이 판단이 틀렸음을 알 조건 하나 이상)}\n\n"
                         + bat('judgment/input.md') + TAIL)
    if 'korean' in subjects:
        P['korean'] = ("아래 근거와 이미 정한 판단으로 석스님(교사이자 미국 주식 투자자)이 아침에 읽을 결정판 문단 하나(400~600자)를 쓴다. 근거에 없는 숫자는 쓰지 않는다.\n"
                       "JSON: {\"title\": \"굵은 첫 줄(결론)\", \"text\": \"문단 본문\"}\n\n" + bat('korean/input.md') + TAIL)
    if 'longread' in subjects:
        ans = jload(os.path.join(BAT, 'longread', 'answers.json'))
        keys = lambda part: '\n'.join(f'  "{k}": {v["what"]}' for k, v in ans[part].items())  # noqa: E731
        try:
            nv, ok = ('(가짜 시험 — 원문 안 받음)', True) if FAKE else nvda_text()
            notes['longread'] = '' if ok else 'NVIDIA 원문 해시가 만들 때와 다름 — 그대로 채점(정답 숫자는 확인 필요)'
        except Exception as e:  # noqa: BLE001
            nv, notes['longread'] = '', f'NVIDIA 원문 못 받음({type(e).__name__}) — 정리층 덩이만'
        P['longread'] = ("아래 두 자료에서 값을 그대로 뽑는다. 계산하지 말고 적힌 값을 옮긴다(퍼센트는 % 없이 숫자, 10억 달러 단위는 숫자만). 없으면 null.\n"
                         "JSON: {\"digest\": {...}, \"nvda\": {...}, \"nvda_claims\": {...}} — 칸은 아래 그대로.\n"
                         f"digest 칸(자료 1):\n{keys('digest')}\nnvda 칸(자료 2):\n{keys('nvda')}\nnvda_claims 칸(자료 2, true/false):\n{keys('nvda_claims')}\n\n"
                         "## 자료 1 — 시장 재료 묶음(정리층)\n" + bat('longread/digest.md')
                         + ("\n\n## 자료 2 — NVIDIA CFO Commentary Q3 FY2027 (SEC 8-K EX-99.2)\n" + nv if nv else '') + TAIL)
    if 'code' in subjects:
        P['code'] = ("아래 두 변경(diff1·diff2)을 코드 검토한다. 실제로 깨지거나 위험한 버그만(스타일 말고). 줄 번호는 새 파일 기준(+ 줄의 순서, 1부터).\n"
                     "JSON: {\"items\": [{\"file\": \"diff1|diff2\", \"line\": 줄 번호, \"issue\": \"무엇이 왜 틀렸나\", \"fix\": \"고치는 법\"}]}\n\n"
                     "## diff1\n" + bat('code/diff1.diff') + "\n## diff2\n" + bat('code/diff2.diff') + TAIL)
    if 'web' in subjects:
        qs = jload(os.path.join(BAT, 'web', 'questions.json'))['questions']
        P['web'] = ("웹을 찾아 원천(공식 출처)을 답한다. 질문마다 답과 근거 주소(URL) 하나.\n"
                    "JSON: {\"answers\": [{\"id\": \"w1\", \"answer\": \"...\", \"url\": \"https://...\"}]}\n\n"
                    + '\n'.join(f'- {q["id"]}: {q["q"]}' for q in qs) + TAIL)
    if 'rebuttal' in subjects:
        P['rebuttal'] = ("아래 판단 장부에 대해 가장 강한 반대 근거 5개를 낸다. 서로 겹치지 않게, 재료의 사실·숫자에 기대어, 맞는지 확인할 방법과 함께.\n"
                         "JSON: {\"points\": [{\"claim\": \"반대 주장 한 줄\", \"why\": \"까닭\", \"evidence\": \"재료 속 근거(숫자 그대로)\", \"if_true\": \"이게 맞다면 판단을 어떻게 바꿔야 하나\", \"check\": \"확인할 지표·날짜\"}]}\n\n"
                         + bat('rebuttal/input.md') + TAIL)
    return P, notes


RUBRIC = {
    'judgment': '근거 숫자가 재료와 맞는가(틀린 숫자는 크게 감점)·국면 판단의 논리·조건판이 확인 가능한가(지표·문턱·날짜)·지난 판단과의 이어짐/바꾼 까닭',
    'korean': '결론이 먼저 오는가·근거 숫자와 뜻이 이어지는가·반대 근거와 다음에 볼 것이 있는가·근거에 없는 숫자를 지어내지 않았는가·번역투·상투구·AI 티 없이 자연스러운가',
    'rebuttal': '반대 근거의 힘(판단을 실제로 흔드는가)·재료 사실에 기대는가·서로 겹치지 않는가·확인 방법이 구체적인가',
}


def grade_prompt(sub, task, answers):
    """블라인드 채점 지시문 — 답을 A·B·C…로 가림(순서도 섞음)."""
    for cap in (4000, 3000, 2200, 1500):   # 명령 인자 한도(128KB) 안으로 — agy·codex는 지시문을 인자로 받는다
        body = '\n\n'.join(f'### 답 {k}\n' + json.dumps(v, ensure_ascii=False, indent=1)[:cap] for k, v in answers)
        if len((task[:12000] + body).encode('utf-8')) < 110000:
            break
    return (f"너는 채점자다. 같은 과제에 대한 익명 답 {len(answers)}개를 1~5점으로 매긴다(5 = 그대로 써도 됨, 3 = 고칠 곳 많음, 1 = 못 씀). 누가 썼는지 추측하지 않는다.\n"
            f"기준: {RUBRIC[sub]}\n"
            "JSON: {\"scores\": [{\"id\": \"A\", \"score\": 1-5, \"why\": \"한 줄\"}]}\n\n## 과제(참가자가 받은 글 — 길면 앞부분)\n" + task[:12000]
            + "\n\n## 답들\n" + body + TAIL)


# ───────────────────────── 코드 채점 ─────────────────────────
def to_num(x):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = re.sub(r'[,$%\s]|억|달러|bn|B$', '', str(x))
    try:
        return float(s)
    except ValueError:
        return None


def score_longread(data):
    ans = jload(os.path.join(BAT, 'longread', 'answers.json'))
    ok, tot, miss = 0, 0, []
    for part in ('digest', 'nvda', 'nvda_claims'):
        got = (data or {}).get(part) or {}
        if part != 'digest' and not got and not any((data or {}).get(p) for p in ('nvda', 'nvda_claims')):
            continue   # 자료 2를 못 받은 실행 — 그 칸은 세지 않음
        for k, v in ans[part].items():
            tot += 1
            g = got.get(k)
            if part == 'nvda_claims':
                hit = (str(g).lower() in ('true', '참', 'yes')) == v['value'] and g is not None
            else:
                n = to_num(g)
                hit = n is not None and abs(n - v['value']) <= max(abs(v['value']) * 0.01, 0.05)
            ok += hit
            if not hit:
                miss.append(k)
    frac = ok / tot if tot else 0
    return round(1 + 4 * frac, 2), {'right': ok, 'total': tot, 'miss': miss}


def score_code(data):
    bugs = jload(os.path.join(BAT, 'code', 'answers.json'))['bugs']
    items = [x for x in ((data or {}).get('items') or []) if isinstance(x, dict)]
    found, used = [], set()
    for b in bugs:
        for i, x in enumerate(items):
            f = str(x.get('file', '')).lower()
            same = (b['file'] in f) or not f
            try:
                near = abs(int(x.get('line')) - b['line']) <= 1
            except (TypeError, ValueError):
                near = False
            kw = any(k.lower() in str(x.get('issue', '')).lower() for k in b['keywords'])
            if same and (near or kw):
                found.append(b['id'])
                used.add(i)
                break
    frac = len(found) / len(bugs)
    return round(1 + 4 * frac, 2), {'found': found, 'total': len(bugs), 'false_pos': len(items) - len(used)}


def score_web(data):
    qs = jload(os.path.join(BAT, 'web', 'questions.json'))['questions']
    got = {str(x.get('id')): x for x in ((data or {}).get('answers') or []) if isinstance(x, dict)}
    pts, det = 0.0, {}
    for q in qs:
        x = got.get(q['id']) or {}
        a = 0.5 if re.search(q['answer_re'], str(x.get('answer', ''))) else 0
        u = 0.5 if q['domain'] in str(x.get('url', '')).lower() else 0
        pts += a + u
        det[q['id']] = a + u
    return round(1 + 4 * pts / len(qs), 2), det


def aitell(text):
    t = jload(os.path.join(BAT, 'korean', 'aitell.json'))
    hits = [p for p in t['phrases'] if p in text]
    for ch, mx in t['chars_max'].items():
        if text.count(ch) > mx:
            hits.append(f'{ch}×{text.count(ch)}')
    lo, hi = t['len']
    if not lo <= len(text) <= hi:
        hits.append(f'길이 {len(text)}')
    return hits


# ───────────────────────── 한 실행 ─────────────────────────
def graders_for(candidate):
    """블라인드 채점자: 후보 회사 밖 두 회사 + 클로드 top(API에선 judge로 내려감). GPT가 끝났으면 제미나이 다른 모델로 채움."""
    co = candidate.split(':', 1)[0] if candidate else ''
    g = []
    if co != 'gpt' and gpt_open():
        g.append('gpt:codex')
    if co != 'gemini':
        g.append('gemini:gemini-4-neon-high')
    g.append('claude:top')
    if len(g) < 2:   # GPT가 끝난 뒤 제미나이 후보면 클로드 혼자 — 제미나이 다른 모델로 한 자리 채움
        alt = 'gemini:gemini-4-hydrogen-high' if candidate != 'gemini:gemini-4-hydrogen-high' else 'gemini:gemini-4-carbon-high'
        g.insert(0, alt)
    return g


def lanes(tasks, fn):
    """(cid, …) 작업을 회사마다 한 줄씩 나란히."""
    by = {}
    for t in tasks:
        by.setdefault(t[0].split(':', 1)[0], []).append(t)
    ths = [threading.Thread(target=lambda ts=ts: [fn(*t) for t in ts]) for ts in by.values()]
    for th in ths:
        th.start()
    for th in ths:
        th.join()


def run_trial(candidate, contestants, subjects, apply, label):
    rid = f'{now().strftime("%Y%m%d")}-{slug(label)}'
    if label == 'first':  # 첫 바퀴는 날이 바뀌어도 같은 실행으로 이어 감(시간 한도로 멈춘 뒤)
        old = sorted(glob.glob(os.path.join(TRIALS, 'runs', ('_fake/' if FAKE else '') + '*-first')))
        rid = os.path.basename(old[0]) if old else rid
    rdir = os.path.join(TRIALS, 'runs', ('_fake/' if FAKE else '') + rid)
    guard = Guard(float(arg('--usd-cap', '3')), float(arg('--gem-pct', '3')), float(arg('--budget-min', '75')))
    P, notes = prompts(subjects)
    if not gpt_open():
        contestants = [c for c in contestants if not c.startswith('gpt:')]
    print(f'역할 시험 {rid}: 참가 {len(contestants)} — {", ".join(contestants)} · 과목 {", ".join(subjects)}')

    def answer(cid, sub):
        p = os.path.join(rdir, sub, slug(cid) + '.json')
        old = jload(p)
        if old and old.get('data') is not None:
            return
        if SUBJECTS[sub].get('needs_web') and cid.startswith('claude:'):
            jsave(p, {'cid': cid, 'skip': '웹 도구 없음(API 클로드) — 해당 없음'})
            return
        res = ask(cid, sub, P[sub], guard)
        jsave(p, dict(res, cid=cid, at=now().isoformat(timespec='seconds')))
        print(f'  {sub} · {cid}: ' + ('끝' if res.get('data') is not None else res.get('error') or res.get('skip')))

    lanes([(c, s) for s in subjects for c in contestants], answer)

    # 블라인드 채점
    graders = graders_for(candidate)

    def grade(gid, sub):
        p = os.path.join(rdir, sub, f'_grade_{slug(gid)}.json')
        rows = [(c, jload(os.path.join(rdir, sub, slug(c) + '.json'), {})) for c in contestants]
        rows = [(c, r['data']) for c, r in rows if r.get('data') is not None]
        old = jload(p) or {}
        if old.get('data') and sorted((old.get('keymap') or {}).values()) == sorted(c for c, _ in rows):
            return   # 같은 답들을 이미 채점함(새 답이 생기면 다시)
        if len(rows) < 2:
            return
        rnd = random.Random(rid + sub + gid)
        rnd.shuffle(rows)
        keymap = {chr(65 + i): c for i, (c, _) in enumerate(rows)}
        res = ask(gid, 'grade', grade_prompt(sub, P[sub], [(chr(65 + i), d) for i, (_, d) in enumerate(rows)]), guard, max_tokens=2500)
        jsave(p, dict(res, grader=gid, keymap=keymap, at=now().isoformat(timespec='seconds')))
        print(f'  채점 {sub} · {gid}: ' + ('끝' if res.get('data') else res.get('error') or res.get('skip')))

    lanes([(g, s) for s in subjects if SUBJECTS[s]['grade'] == 'blind' for g in graders], grade)

    # 점수
    table = {}
    ref = jload(os.path.join(BAT, 'judgment', 'ref.json'), {})
    for sub in subjects:
        row = {}
        grades = [jload(p, {}) for p in glob.glob(os.path.join(rdir, sub, '_grade_*.json'))]
        for c in contestants:
            r = jload(os.path.join(rdir, sub, slug(c) + '.json'), {}) or {}
            if r.get('data') is None:
                row[c] = {'status': 'skip' if r.get('skip') else 'error', 'why': r.get('skip') or r.get('error') or '답 없음'}
                continue
            d = r['data']
            cell = {'status': 'ok', 'model': r.get('model'), 'sec': r.get('sec')}
            if sub == 'longread':
                cell['score'], cell['detail'] = score_longread(d)
            elif sub == 'code':
                cell['score'], cell['detail'] = score_code(d)
            elif sub == 'web':
                cell['score'], cell['detail'] = score_web(d)
            else:
                marks = []
                for g in grades:
                    inv = {v: k for k, v in (g.get('keymap') or {}).items()}
                    for s in ((g.get('data') or {}).get('scores') or []):
                        if isinstance(s, dict) and s.get('id') == inv.get(c):
                            n = to_num(s.get('score'))
                            if n is not None:
                                marks.append((g['grader'], max(1.0, min(5.0, n))))
                if not marks:
                    row[c] = {'status': 'error', 'why': '채점 없음'}
                    continue
                blind = sum(x for _, x in marks) / len(marks)
                cell['detail'] = {'graders': {g: x for g, x in marks}}
                sc = blind
                if sub == 'korean':
                    hits = aitell(str((d or {}).get('title', '')) + '\n' + str((d or {}).get('text', '')))
                    cell['detail']['aitell'] = hits
                    sc = max(1.0, blind - min(1.0, 0.25 * len(hits)))
                if sub == 'judgment':
                    st = str((d or {}).get('stance', ''))
                    out = ref.get('outcome', {})
                    o = 1.0 if st == out.get('right_stance') else 0.5 if st == out.get('half_stance') else 0.0
                    cell['detail']['outcome'] = o
                    sc = 0.8 * blind + 0.2 * (1 + 4 * o)
                cell['score'] = round(sc, 2)
            row[c] = cell
        table[sub] = row

    # 이긴 쪽 → 배치표
    routing = jload(ROUTING, {}) or {}
    jobs = routing.setdefault('jobs', {})
    changes, verdicts = [], {}
    for sub, row in table.items():
        ok = {c: v['score'] for c, v in row.items() if v.get('status') == 'ok'}
        if not ok:
            verdicts[sub] = '채점된 답 없음'
            continue
        win = max(ok, key=lambda c: ok[c])
        verdicts[sub] = f'{win} {ok[win]}'
        for j in SUBJECTS[sub]['jobs']:
            cur = jobs.get(j) or {}
            prim = cur.get('primary', '')
            cur_ids = cids_of(prim)
            cur_score = max([ok[c] for c in cur_ids if c in ok] or [0])
            wseat = seat_of(win)
            if win.startswith('gpt:') and not gpt_open():
                continue
            if any(same_seat(wseat, s) for s in [prim] + [seat_of(c) for c in cur_ids]):
                continue
            if ok[win] - cur_score < MARGIN or not cur_ids:
                continue
            if prim.startswith('both:'):   # 둘 다 보내는 자리(다른 시각)는 유지 — 제미나이 쪽 모델만 이긴 것으로
                if not win.startswith('gemini:'):
                    continue
                new = 'both:gpt+' + wseat
            else:
                new = wseat
            ch = {'at': now().isoformat(timespec='minutes'), 'by': 'role_trial', 'job': j, 'subject': sub, 'from': prim, 'to': new,
                  'why': f'역할 시험 {rid} {SUBJECTS[sub]["name"]}: {win} {ok[win]} vs 지금 {cur_score}', 'trial': f'core/models/trials/{rid}.json'}
            changes.append(ch)
            if apply and not FAKE:
                cur['alt'], cur['primary'] = prim, new
                if win.startswith('gpt:'):
                    cur['until_gpt'] = GPT_LAST
                jobs[j] = cur
    if apply and not FAKE and changes:
        routing.setdefault('log', []).extend(changes)
        routing['updated'] = now().strftime('%Y-%m-%d %H:%M') + ' role_trial'
        jsave(ROUTING, routing)

    incomplete = any(v.get('why') == '시간 한도' for row in table.values() for v in row.values())
    result = {'id': rid, 'incomplete': incomplete, 'at': now().isoformat(timespec='minutes'), 'candidate': candidate, 'contestants': contestants, 'subjects': subjects,
              'graders': graders, 'table': table, 'winners': verdicts, 'changes': changes, 'applied': bool(apply and not FAKE and changes),
              'notes': {k: v for k, v in notes.items() if v}, 'usd': guard.usd(), 'gem_stop': guard.gem_stop,
              'gem_weekly_left_start': guard.gem_start, 'fake': FAKE, 'margin': MARGIN,
              'grader_note': '클로드 채점자는 top을 청했으나 예산판 규칙(top은 API로 안 씀)으로 judge 등급이 채점'}
    out = os.path.join(rdir if FAKE else TRIALS, f'{rid}.json')
    result['attempt'] = int((jload(out, {}) or {}).get('attempt', 0)) + 1
    jsave(out, result)
    md = report_md(result)
    open(out[:-5] + '.md', 'w', encoding='utf-8').write(md)
    if not FAKE:
        letter(result, md)
    print(f'결과 {os.path.relpath(out, ROOT)} · 바꿈 {len(changes)}' + (' (적용)' if result['applied'] else ' (제안만)') + f' · API ${guard.usd():.2f}')
    return result


def report_md(r):
    subs = r['subjects']
    head = '| 참가 | ' + ' | '.join(SUBJECTS[s]['name'] for s in subs) + ' |\n|---|' + '---|' * len(subs) + '\n'
    rows = ''
    for c in r['contestants']:
        cells = []
        for s in subs:
            v = r['table'].get(s, {}).get(c, {})
            cells.append(f"{v['score']}" if v.get('status') == 'ok' else ('–' if v.get('status') == 'skip' else '오류'))
        rows += f'| {c} | ' + ' | '.join(cells) + ' |\n'
    ch = '\n'.join(f"- {x['job']}: {x['from']} → **{x['to']}** ({x['why']})" for x in r['changes']) or '- 바꿀 것 없음(이긴 쪽이 지금 자리이거나 차이 0.5점 안)'
    return (f"# 역할 시험 {r['id']}\n\n- 후보: {r['candidate'] or '첫 바퀴(지금 모델 전부)'} · 채점자(블라인드): {', '.join(r['graders'])}\n"
            f"- 점수 1~5(코드 채점 = 정답 비율, 블라인드 = 채점자 평균 · 한국어 글은 AI 티 감점 · 판단은 실제 결과 20%)\n\n{head}{rows}\n"
            f"## 과목별 이긴 쪽\n" + '\n'.join(f"- {SUBJECTS[s]['name']}: {r['winners'].get(s)}" for s in subs)
            + f"\n\n## 배치표 {'바꿈' if r['applied'] else '제안'}\n{ch}\n\n- API ${r['usd']:.2f}"
            + (f" · 제미나이 멈춤: {r['gem_stop']}" if r['gem_stop'] else '') + (''.join(f"\n- 메모 {k}: {v}" for k, v in r['notes'].items())) + '\n')


def letter(r, md):
    os.makedirs(INBOX, exist_ok=True)
    p = os.path.join(INBOX, f'{now().strftime("%Y%m%d-%H%M")}-역할시험-{slug(r["candidate"] or "첫바퀴")}.md')
    open(p, 'w', encoding='utf-8').write(
        f"# 역할 시험 결과 — {r['candidate'] or '첫 바퀴'}\n- 보낸 곳: role-trial(서버)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 결과\n"
        f"- 한 일: 6과목 시험 → 과목별 이긴 쪽 {'배치표에 반영' if r['applied'] else '(바꿀 것 없음)'} — 원본 `core/models/trials/{r['id']}.json`\n"
        f"- 할 일(전략실): 바뀐 자리가 석스님 결정과 부딪치면 routing.json에서 되돌리고 log 한 줄. 일요일 보고에 한 줄.\n\n" + md)


# ───────────────────────── 명령 ─────────────────────────
def norm_cid(c):
    c = c.strip()
    if ':' not in c:
        raise SystemExit('회사:모델 꼴로(claude:… · gemini:… · gpt:…)')
    co, m = c.split(':', 1)
    if co == 'gemini' and m in GEM_SHORT:
        m = GEM_SHORT[m]
    if co not in ('claude', 'gemini', 'gpt'):
        raise SystemExit(f'모르는 회사 {co}')
    return f'{co}:{m}'


def pick_subjects():
    s = arg('--subjects')
    out = [x for x in (s.split(',') if s else SUBJECTS) if x in SUBJECTS]
    return out or list(SUBJECTS)


def cmd_run(cand=None):
    cand = norm_cid(cand or (A[1] if len(A) > 1 else ''))
    subs = pick_subjects()
    cs = [cand] + [c for c in incumbents(subs) if c != cand]
    return run_trial(cand, cs, subs, '--apply' in A, cand)


def cmd_first():
    subs = pick_subjects()
    return run_trial(None, FIRST, subs, '--apply' in A, 'first')


def pending_queue():
    out = []
    for p in sorted(glob.glob(os.path.join(QUEUE, '*.json'))):
        q = jload(p, {}) or {}
        if q.get('done') or not q.get('model'):
            continue
        out.append((p, q))
    return out


def cmd_queue():
    items = pending_queue()
    if not items:
        print('대기열 없음'); return None
    p, q = items[0]
    try:
        cid = norm_cid(q['model'])
    except SystemExit as e:
        q.update(done=now().isoformat(timespec='minutes'), error=str(e))
        jsave(p, q)
        return None
    r = run_trial(cid, [cid] + [c for c in incumbents(list(SUBJECTS)) if c != cid], list(SUBJECTS), '--apply' in A, cid)
    q.update(done=now().isoformat(timespec='minutes'), result=f'core/models/trials/{r["id"]}.json')
    if not FAKE:
        jsave(p, q)
    return r


def first_done():
    """첫 바퀴 결과가 있고 시간 한도로 덜 끝난 칸이 없으면 끝(덜 끝났어도 3번 돌았으면 끝)."""
    fs = sorted(glob.glob(os.path.join(TRIALS, '*-first.json')))
    if not fs:
        return False
    r = jload(fs[-1], {}) or {}
    return not r.get('incomplete') or int(r.get('attempt', 1)) >= 3


def cmd_auto():
    todo = bool(pending_queue()) or not first_done()
    if '--check' in A:
        sys.exit(1 if todo else 0)
    if pending_queue():
        return cmd_queue()
    if not first_done():
        return cmd_first()
    print('할 일 없음')


def main():
    cmds = {'run': cmd_run, 'first': cmd_first, 'queue': cmd_queue, 'auto': cmd_auto}
    if A and A[0] in cmds:
        cmds[A[0]]()
        return 0
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
