#!/usr/bin/env python3
"""실적 레이더 v2 — 어닝콜 문답·준비 발언 한국어 요지 초안(서버 작업 radar-ko, Gemini(Antigravity CLI — 12/10부터 API 안 씀) 주력 + GPT 대조).

녹취·요지는 비공개라 공개 일감 통로(core/agents/tasks — 프롬프트·결과가 허브에 남음)를 쓰지 않고, 이 작업이
비공개 seoks-ledger를 직접 읽고 쓴다. 허브에는 이 코드와 계획표(티커·분기 이름만)만 둔다.

  읽기: <ledger>/radar/calls_in/<키>.json   (core/radar/qa_split.py가 만든 준비 발언·문답 덩어리, 키 = <티커>-FY<연도>Q<분기>)
  계획: core/radar/ko_plan.json  {"gemini": ["NVDA-FY2027Q3", …], "gpt": [키 5개], "redo": {"<키>.<부분>": {"v": 2, "note": "고칠 점"}}}
  쓰기: <ledger>/radar/calls_ko/draft/<키>.<qa|card>.<gemini|gpt>.v<판>.json  (실패는 같은 이름 .err.json, 최대 2번)
  한 건 끝날 때마다 seoks-ledger에 바로 커밋·푸시(서버 실행기 안에서만).
  python3 core/radar/ko_draft.py --ledger <seoks-ledger> [--only NVDA-FY2027Q3] [--check] [--dry]
문장 복제 금지: 요지 풀이 + 원문 짧은 인용(15단어 미만) 하나만. 키 값은 출력하지 않는다. 표준 라이브러리만.
"""
import argparse, datetime as dt, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'agents', 'tasks'))
try:
    from run import gem_models, jfrom  # 일감 통로와 같은 모델 고르기·JSON 꺼내기
except Exception:  # 통로 코드가 바뀌어도 이 작업은 돈다
    gem_models = None

    def jfrom(t):
        t = re.sub(r'```(?:json)?', '', t or '').strip()
        try:
            return json.loads(t)
        except Exception:
            i = t.find('{')
            return json.JSONDecoder().raw_decode(t[i:])[0] if i >= 0 else None

KST = dt.timezone(dt.timedelta(hours=9))
GEM_BASE = 'https://generativelanguage.googleapis.com/v1beta'
BUDGET_S = int(os.environ.get('RADAR_KO_BUDGET_S', str(50 * 60)))
MAX_TRY = 2
T0 = time.time()
LOCK = threading.Lock()

COMMON = """너는 미국 상장사 실적 발표 콜 녹취록을 한국 개인 투자자에게 풀어 주는 분석가다. 입력은 JSON이다(loc = 발언 위치).
지킬 것:
- 한국어로 쓴다. 회사·제품·사람 이름은 원어 그대로 둬도 된다.
- 원문 문장을 한 문장씩 옮겨 번역하지 않는다(통번역 금지). 내용을 이해해 한국어로 다시 정리한다(요지 풀이). 단 숫자·기간·조건·단서·전제·비교 대상·누가 무엇을 말했는지는 하나도 빠뜨리지 않는다.
- 문체: 3인칭 한다체. '우리·저희·당사' 같은 1인칭과 '~습니다·~입니다' 끝맺음을 쓰지 않는다. 사람은 '성(직함)'으로 처음 한 번 밝히고(예: 크레스(임시 CEO·CFO)), 그 뒤는 성만.
- 원문의 문장 순서·표현을 따라가지 않는다. 결론(무엇을 답했나) → 근거(①②…) → 숫자·조건·단서 → 확답을 피하거나 말을 아낀 부분 순으로 다시 짠다.
- 숫자는 원문 값 그대로 한국어 단위로 옮긴다($390 billion → 3,900억 달러, $1.2B → 12억 달러, 75% → 75%, 200 basis points → 200bp). 원문에 없는 숫자를 만들거나 계산해 넣지 않는다.
- quote는 원문에서 한 글자도 바꾸지 않고 그대로 복사한 연속 구절, 5~14단어(15단어 미만). 고쳐 쓰거나 이어 붙이거나 생략 부호(…)를 넣지 않는다. quote_loc·loc은 그 구절이 실제로 들어 있는 발언의 loc 그대로.
- 말투: 문장을 '~했다·~이다'로 끝맺는다('~함·~임·관찰됨'이나 '여부'로 끝내지 않는다). 영어를 직역하지 않는다 — organic은 '유기적'이 아니라 회사가 밝힌 정의대로(예: 인수·매각 효과를 뺀 성장률), headwind·tailwind는 '역풍·순풍'이 아니라 무엇이 얼마나 부담·도움이 되는지로, visibility·exposure·momentum·leverage는 문맥에 맞는 우리말로 쓴다. '~로 인한·~를 통해'를 되풀이하지 않는다.
- 매수·매도 권유, 투자 의견, 원문에 없는 추측은 쓰지 않는다.
- 마지막 답은 JSON 하나만(설명·코드 울타리 없이).
"""
try:      # 말투 기준(12/23 석스님) — 못 읽어도 초안은 만든다
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'polish'))
    import plain as _plain
    COMMON += '\n' + _plain.guide() + '\n'
except Exception:  # noqa: BLE001
    pass

QA_TASK = """[할 일 — 문답]
입력 call.qa 배열의 덩어리(질문 하나와 그에 대한 경영진 답 전부, turns의 kind q=질문·a=답)마다 정확히 하나씩, 같은 순서로, 하나도 빠짐없이 만든다:
{"qa":[{"n":덩어리 n 그대로,
  "topic":"한국어 2~4자 주제(수요·마진·가이던스·설비투자·가격·경쟁·중국·재고·공급·고객·제품·자본배분·규제·비용·AI 등)",
  "asker":"질문자 이름(원문 그대로)", "firm_ko":"소속 한국어 표기(Morgan Stanley→모건스탠리, Bank of America→뱅크오브아메리카, 모르면 원문)",
  "q_short":"목록에 쓸 질문 한 줄, 25자 안팎",
  "q_ko":"질문 요지 1~2문장, 3인칭 한다체(예: '무어(모건스탠리)는 FY28 75% 성장 전망을 올린 근거와 새 수출 통제 아래서도 수요가 두 배로 는다는 시각이 유효한지 물었다.'), 후속 질문도 포함",
  "a_by":"답한 사람(여럿이면 '이름1·이름2')", "a_role":"직함 한국어(CEO·CFO·사장 등)",
  "a_ko":"답 요지 풀이 3~6문장, 3인칭 한다체 — 예: '크레스(임시 CEO·CFO)는 FY28 성장 전망을 70%→75%로 올린 근거로 ①늘어나는 수요 ②고객에게 더 줄 수 있게 된 공급을 들었다. 수출 통제 영향은 세부 내용을 검토 중이라며 확답을 피했다.' 숫자·조건·단서는 전부 남기고, 답한 사람이 여럿이면 사람마다 나눠 쓴다. 정보가 아주 많은 답만 7~8문장.",
  "quote":"답(kind a) 발언에서 가장 핵심인 원문 구절 그대로, 15단어 미만",
  "quote_loc":"그 구절이 든 발언의 loc(예 qa#3.2)"}]}
"""

CARD_TASK = """[할 일 — 카드 말 칸]
call = 이번 분기 콜, prev = 지난 분기 콜(없으면 null). 아래 JSON을 만든다:
(모든 한국어 칸은 3인칭 한다체 — '~습니다' 금지, 1인칭 금지)
{"prepared":[{"topic":"주제 2~4자","by":"말한 사람","ko":"준비 발언 그 주제 요지 2~4문장, 숫자 빠짐없이(예: '황(CEO)은 …라고 밝혔다')","quote":"원문 그대로 15단어 미만","loc":"prepared#…"}],   // 주제별 4~8개, 중요한 순서
 "claims":[{"topic":"주제","dir":"up|down|mixed","text":"경영진 핵심 주장 한국어 한 줄(숫자 포함)","quote":"원문 그대로","loc":"…"}],   // 5~8개
 "changed":[{"kind":"new|up|down|gone|risk","text":"지난 분기 대비 무엇이 달라졌는지 한국어 한 줄(지난번 → 이번이 드러나게)",
             "quote":"이번 분기 원문 그대로 15단어 미만 또는 null","loc":"이번 loc 또는 null",
             "prev_quote":"지난 분기 원문 그대로 15단어 미만 또는 null","prev_loc":"지난 분기 loc 또는 null"}],   // 3~4개. new=이번에 새로 꺼낸 말, up/down=같은 주제의 강도·숫자가 오르내림, gone=지난번 강조했는데 이번엔 안 한 말(quote null, prev_quote 필수), risk=새 위험. prev가 null이면 kind는 new·risk만.
 "guide":[{"item":"다음 분기 매출 등","value":"원문 숫자 그대로 한국어 단위","vs_prev":"올림|유지|내림|처음|모름","quote":"원문 그대로","loc":"…"}],
 "watch":["다음 분기에 확인할 것 — 구체적 숫자·사건·날짜로 3개"],
 "tone":{"supply":"tight|balanced|loose|null(경영진이 수요가 공급보다 많다·공급이 모자란다고 말하면 tight)","guide_dir":"raise|maintain|lower|mixed|none",
         "note":"이번 분기를 한 줄로, 숫자 하나 이상 넣은 30~45자 한국어","say":"경영진 한마디 요약 20~40자(인용 아님)","risk_new":["새로 드러난 위험 한 줄들"]}}
"""



def now():
    return dt.datetime.now(KST)


def left():
    return BUDGET_S - (time.time() - T0)


def compact_call(c, with_prev):
    def turns(ts, prefix=None):
        return [{'loc': t['loc'], 'speaker': t['speaker'], 'role': t.get('role') or '', 'text': t['text']} for t in ts]

    def pack(x):
        qa = []
        for b in x.get('qa', []):
            qa.append({'n': b['n'], 'asker': b['asker'], 'firm': b['firm'],
                       'turns': [{'loc': f"{b['loc']}.{i}", 'kind': t['kind'], 'speaker': t['speaker'], 'role': t.get('role') or '', 'text': t['text']}
                                 for i, t in enumerate(b['turns'])]})
        return {'ticker': x.get('ticker'), 'fq': x.get('fq'), 'call_date': x.get('call_date'),
                'prepared': turns(x.get('prepared', [])), 'qa': qa,
                'closing': turns(x.get('closing', []))}
    out = {'call': pack(c)}
    if with_prev:
        p = c.get('prev')
        out['prev'] = (dict(pack(p), ticker=c.get('ticker')) if p else None)
    return out


def build_prompt(c, part, note=''):
    task = QA_TASK if part == 'qa' else CARD_TASK
    extra = f'\n[지난번 초안에서 고칠 점 — 반드시 반영]\n{note}\n' if note else ''
    return COMMON + task + extra, compact_call(c, with_prev=(part == 'card'))


# ───────────── Gemini ─────────────
def gem_req(url, body, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def run_gemini(instr, data, timeout_s):
    """Gemini = Antigravity CLI(agy, 구독)만 — 12/10 02:41 석스님 "안티그래비티 cli, 제미나이 채팅으로만 쓰고 유료 api 호출 하지마".
    일감 통로(core/agents/tasks/run.py)의 run_gemini_cli(키 뺀 환경)를 쓴다. 입력은 늘
    임시 작업 폴더의 input.json으로 넘겨 그 파일을 읽게 한다. API는 부르지 않는다."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'agents', 'tasks'))
        import run as T
    except Exception as e:
        return {'error': f'agy 통로 못 불러옴: {type(e).__name__}'}
    blob = json.dumps(data, ensure_ascii=False)
    work = tempfile.mkdtemp()
    # 12/29: 서버에서 긴 입력을 인자로 넘긴 아홉 건은 모두 곧바로 '파일 없음'으로 끝나고, 파일로 넘긴 것은 됨 → 늘 파일로
    open(os.path.join(work, 'input.json'), 'w', encoding='utf-8').write(blob)
    prompt = instr + '\n[입력 JSON]은 작업 폴더의 input.json 파일이다. 파일 읽기 도구로 끝까지 읽고 그 내용으로만 답한다. 명령은 쓰지 않는다.'
    model = T.gemini_model({'model': 'neon'})
    tmo = int(min(timeout_s, max(120, int(left()) - 60)))
    res = T.run_gemini_cli(prompt, 'json', tmo, model=model, cwd=work)
    if res.get('error') and model and res.get('why') == 'fail' and left() > 300:
        res = T.run_gemini_cli(prompt, 'json', int(min(timeout_s, max(120, int(left()) - 60))), cwd=work)
    shutil.rmtree(work, ignore_errors=True)
    if res.get('error'):
        return {'error': res['error']}
    return {'data': res['data'], 'model': res.get('model'), 'route': 'cli', 'usage': res.get('usage')}


# ───────────── GPT (Codex CLI, 읽기 전용 — 입력은 작업 폴더 파일) ─────────────
def run_gpt(instr, data, timeout_s):
    """입력은 표준 입력으로(12/8 첫 실행에서 읽기 전용 샌드박스가 작업 폴더 파일을 못 읽음)."""
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    prompt = instr + '\n[입력 JSON — 웹 검색 쓰지 말고 이 내용으로만]\n' + json.dumps(data, ensure_ascii=False)
    sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
    import seoks_codex as SC  # 12/13 codex exec → seoks_codex.py(난이도별 모델 자동 선택) — 초안 정리는 analysis 갈래
    try:
        for task in ('analysis', 'default'):
            r = subprocess.run(SC.argv(task=task) + ['--skip-git-repo-check', '-s', 'read-only', '--output-last-message', last, '-'],
                               cwd=work, input=prompt, capture_output=True, text=True, timeout=timeout_s)
            if r.returncode == 0 or (os.path.exists(last) and open(last, encoding='utf-8').read().strip()):
                break
        txt = open(last, encoding='utf-8').read() if os.path.exists(last) else r.stdout
        d = jfrom(txt) or jfrom(r.stdout)
        if d is None:
            return {'error': f'JSON 없음(rc={r.returncode})'}
        return {'data': d, 'model': 'codex'}
    except FileNotFoundError:
        return {'error': 'codex 명령 없음'}
    except subprocess.TimeoutExpired:
        return {'error': f'{timeout_s}초 넘음'}
    except Exception as e:
        return {'error': f'{type(e).__name__}: {str(e)[:200]}'}


def bad_result(part, d):
    """모양이 틀린 답(예: {'error': '파일을 못 읽음'})은 실패로 본다."""
    if not isinstance(d, dict):
        return '답이 JSON 객체가 아님'
    if part == 'qa' and not isinstance(d.get('qa'), list):
        return '답에 qa 목록 없음: ' + str(d.get('error') or list(d)[:5])[:150]
    if part == 'card' and not any(k in d for k in ('prepared', 'claims', 'changed', 'tone')):
        return '답에 카드 칸 없음: ' + str(d.get('error') or list(d)[:5])[:150]
    return None


# ───────────── 쓰기·올리기 ─────────────
def push(ledger, paths, msg):
    if not os.environ.get('RUNNER_JOB'):
        return
    with LOCK:
        g = lambda *a: subprocess.run(['git', *a], cwd=ledger, capture_output=True, text=True, timeout=120)
        g('add', *paths)
        if g('diff', '--cached', '--quiet').returncode == 0:
            return
        g('commit', '-qm', msg)
        for _ in range(3):
            g('pull', '--rebase', '--autostash', '-q', 'origin', 'main')
            if g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
                return
            time.sleep(5)
        print('바로 올리기 실패(마지막에 실행기가 올림):', msg)


QUOTA = re.compile(r'print_timeout|DEADLINE_EXCEEDED|quota|한도|남은 양|rate.?limit|429|upgrade your subscription', re.I)


def todo(ledger, plan, only):
    items = []
    redo = plan.get('redo', {})
    for who in ('gemini', 'gpt'):
        keys = plan.get(who) or []
        if keys == 'all':
            keys = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ledger, 'radar', 'calls_in', '*.json')))
        for key in keys:
            if only and key not in only:
                continue
            for part in ('qa', 'card'):
                r = redo.get(f'{key}.{part}') or {}
                if r.get('who') and r['who'] != who:
                    r = {}
                v = int(r.get('v', 1))
                base = os.path.join(ledger, 'radar', 'calls_ko', 'draft', f'{key}.{part}.{who}.v{v}')
                if os.path.exists(base + '.json'):
                    try:
                        if not bad_result(part, json.load(open(base + '.json')).get('result')):
                            continue
                    except Exception:
                        pass
                if os.path.exists(base + '.err.json'):
                    e = json.load(open(base + '.err.json'))
                    if e.get('tries', 0) >= MAX_TRY and not QUOTA.search(e.get('error') or ''):  # 한도 실패는 횟수로 막지 않음(12/12)
                        continue
                if not os.path.exists(os.path.join(ledger, 'radar', 'calls_in', key + '.json')):
                    continue
                items.append({'key': key, 'part': part, 'who': who, 'v': v, 'note': r.get('note', ''), 'base': base})
    return items


CHAT_REQ = os.path.join(HUB, 'core', 'agents', 'gemchat', 'req')
CHAT_OUT = os.path.join(HUB, 'core', 'agents', 'gemchat', 'out')
CHAT_WAIT_H = float(os.environ.get('RADAR_CHAT_WAIT_H', '3'))


def chat_json(txt):
    """채팅 결과 문서에서 JSON 한 덩어리 — ```json 블록 먼저, 없으면 첫 { 부터 마지막 } 까지."""
    m = re.search(r'```(?:json)?\s*(\{.*\})\s*```', txt, re.S)
    raw = m.group(1) if m else txt[txt.find('{'): txt.rfind('}') + 1]
    return json.loads(raw)


def chat_route(it, instr, data):
    """제미나이 채팅 통로 — ('done', res) | ('wait', 일감 번호) | ('late', 일감 번호). 일감 번호 t-radar-<키>-<부분>-v<판>."""
    cid = f"t-radar-{it['key']}-{it['part']}-v{it['v']}"
    out = os.path.join(CHAT_OUT, cid + '.md')
    if os.path.exists(out):
        try:
            d = chat_json(open(out, encoding='utf-8').read())
            return 'done', {'data': d, 'model': 'gemini-chat'}
        except Exception as e:  # noqa: BLE001
            return 'late', cid + f'(결과 JSON 아님: {e})'
    p = os.path.join(CHAT_REQ, cid + '.md')
    if not os.path.exists(p):
        os.makedirs(CHAT_REQ, exist_ok=True)
        open(p, 'w', encoding='utf-8').write(
            f"# 실적 레이더 어닝콜 풀이 {it['key']} {it['part']}\n<!-- 보냄 {int(time.time())} -->\n- 제목: 실적 레이더 어닝콜 풀이 {it['key']} {'질의응답' if it['part'] == 'qa' else '카드'}\n"
            f"- 급함: 오늘 안\n- 깊이: 보통\n- 결과 모양: JSON\n"
            f"- 할 일: 아래 지시와 자료 그대로. 답은 JSON 한 덩어리만 ```json 블록 안에(설명 글 없이). 웹 검색 하지 않음 — 자료 안의 말만.\n"
            f"- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호\n\n## 지시\n{instr}\n\n## 자료(JSON)\n```json\n{json.dumps(data, ensure_ascii=False)}\n```\n")
        return 'wait', cid
    m = re.search(r'<!-- 보냄 (\d+) -->', open(p, encoding='utf-8').read(3000))  # 서버는 매번 새로 받아 파일 시각이 안 맞음 — 안에 적은 시각으로
    age_h = (time.time() - int(m.group(1))) / 3600 if m else 0
    return ('wait' if age_h < CHAT_WAIT_H else 'late'), cid


def lane(ledger, jobs):
    for it in jobs:
        if left() < 330:
            print(it['key'], it['part'], it['who'], '시간 예산 모자라 다음 실행으로')
            continue
        c = json.load(open(os.path.join(ledger, 'radar', 'calls_in', it['key'] + '.json'), encoding='utf-8'))
        instr, data = build_prompt(c, it['part'], it['note'])
        t0 = now()
        fn = run_gemini if it['who'] == 'gemini' else run_gpt
        res = fn(instr, data, int(min(20 * 60, left() - 60)))
        engine = it['who']
        # 12/12 11:25 석스님 "안티그래비티 한도가 찬 거지? 채팅쪽은 엄청 여유로워..gemini.. 그쪽으로 먼저 보내"
        # agy 한도면 → ① 제미나이 채팅 통로(gemchat)에 같은 지시를 보내고 결과를 기다림 → ② CHAT_WAIT_H 시간 안에 안 오면 GPT(codex)
        if it['who'] == 'gemini' and res.get('error') and QUOTA.search(res['error']):
            # 12/29: 채팅 통로는 녹취가 공개 저장소를 거치므로 새로 보내지 않는다. 이미 온 답만 쓰고, 없으면 아스트라가 바로 잇는다
            #        (10:23 석스님 "너무 빨리 연산이 차면 아스트라랑 오퍼스가 짐을 나눠져"). 비공개 길이 생기면 RADAR_CHAT=1
            cid = f"t-radar-{it['key']}-{it['part']}-v{it['v']}"
            open_chat = os.environ.get('RADAR_CHAT') == '1' or os.path.exists(os.path.join(CHAT_OUT, cid + '.md'))
            st, chat = chat_route(it, instr, data) if open_chat else ('late', cid)
            if st == 'done':
                res, engine = chat, 'gemchat'
            elif st == 'wait':
                print(it['key'], it['part'], '제미나이 채팅에 보냄·기다리는 중 —', chat)
                continue
            elif left() > 240:
                print(it['key'], it['part'], '네온 한도 → 아스트라가 이어 씀')
                res = run_gpt(instr, data, int(min(20 * 60, left() - 60)))
                engine = 'gpt'
        if not res.get('error') and isinstance(res.get('data'), list):  # 목록으로 감싼 답(12/8 v2 일부)
            dd = res['data']
            if len(dd) == 1 and isinstance(dd[0], dict) and (('qa' in dd[0]) or it['part'] == 'card'):
                res['data'] = dd[0]
            elif it['part'] == 'qa':
                res['data'] = {'qa': dd}
        if not res.get('error'):
            why = bad_result(it['part'], res.get('data'))
            if why:
                res = {'error': why, 'model': res.get('model')}
        meta = {'key': it['key'], 'part': it['part'], 'who': it['who'], 'engine': engine, 'v': it['v'], 'model': res.get('model'),
                'started': t0.isoformat(timespec='seconds'), 'finished': now().isoformat(timespec='seconds'),
                'src': c.get('src'), 'prev_src': (c.get('prev') or {}).get('src'), 'usage': res.get('usage'), 'finish': res.get('finish')}
        os.makedirs(os.path.dirname(it['base']), exist_ok=True)
        if res.get('error'):
            if os.path.exists(it['base'] + '.json'):
                os.remove(it['base'] + '.json')
            ep = it['base'] + '.err.json'
            old = json.load(open(ep)) if os.path.exists(ep) else {}
            json.dump(dict(meta, error=res['error'], tries=old.get('tries', 0) + (0 if QUOTA.search(res['error']) else 1)), open(ep, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            p, msg = ep, f"레이더 요지 실패 {it['key']}.{it['part']}.{it['who']}: {res['error'][:80]}"
        else:
            p = it['base'] + '.json'
            json.dump(dict(meta, result=res['data']), open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            ep = it['base'] + '.err.json'
            if os.path.exists(ep):
                os.remove(ep)
            msg = f"레이더 요지 초안 {it['key']}.{it['part']}.{it['who']} v{it['v']}"
        print(msg, f"({(now() - t0).seconds}초)")
        push(ledger, [os.path.relpath(p, ledger)] + ([os.path.relpath(ep, ledger)] if os.path.exists(ep) else []), msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--plan', default=os.path.join(HERE, 'ko_plan.json'))
    ap.add_argument('--only', action='append', default=[])
    ap.add_argument('--check', action='store_true', help='할 일이 없으면 0, 있으면 1(실행기 skip_if)')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--lanes', type=int, default=int(os.environ.get('RADAR_KO_LANES', '4')), help='Gemini 동시 줄 수')
    a = ap.parse_args()
    ledger = os.path.realpath(a.ledger)
    plan = json.load(open(a.plan, encoding='utf-8'))
    items = todo(ledger, plan, set(a.only))
    if a.check:
        sys.exit(1 if items else 0)
    print(f'할 일 {len(items)}건:', ', '.join(f"{i['key']}.{i['part']}.{i['who']}" for i in items[:80]))
    if a.dry or not items:
        if a.dry and items:
            instr, data = build_prompt(json.load(open(os.path.join(ledger, 'radar', 'calls_in', items[0]['key'] + '.json'))), items[0]['part'])
            print('프롬프트 길이', len(instr), '입력 글자', len(json.dumps(data, ensure_ascii=False)))
        return
    gem = [i for i in items if i['who'] == 'gemini']
    gpt = [i for i in items if i['who'] == 'gpt']
    n = max(1, a.lanes)
    groups = [gem[k::n] for k in range(n)] + [gpt]
    ths = [threading.Thread(target=lane, args=(ledger, g)) for g in groups if g]
    for t in ths:
        t.start()
    for t in ths:
        t.join()


if __name__ == '__main__':
    main()
