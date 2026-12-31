#!/usr/bin/env python3
"""실적 레이더 API 카드기 — 녹취 정리본(+8-K 보도자료·IR 준비 원고)을 서버 Claude API로 '사실 장부 카드' 한 장으로 (O-hq-실적레이더-2판 4번, 2026-12-08).

입력(비공개 seoks-ledger)
  digest/calls/<발표일>-<티커>.json            녹취 정리본(core/earnings/README.md — sections.prepared/qa 발언 줄 speaker·role·text)
  digest/calls/live/<미 동부 날짜>-<티커>/     당일 감시(watch.py) — press.json(보도자료 글 text) · prepared.txt(IR 준비 원고)
출력(비공개)
  radar/cards_api/<발표일>-<티커>.json         카드 한 장(아래 칸). 시험은 radar/cards_api/test/
  허브 core/radar/api/runs/<YYYY-MM>/<일시>-card-<티커>-<달러>.json   비용만(토큰·달러·초 — 인용·녹취 없음) → core/tools/ask_usage.py가 'radar|api-card' 줄로 core/ops/ask/에

카드 칸
  facts         사실 장부. [{id:f1, kind:num|said|guide, ko:한국어 한 문장, quote:원문 15단어 미만, loc:P3|Q12|R4|X2, metric?, value?, unit?, period?}]
                loc = P(준비 발언 줄)·Q(문답 줄)·R(보도자료 문단)·X(IR 준비 원고 문단) + 번호. 인용·위치는 코드가 원문에서 찾아 고친다.
  left          이 발표가 실에 남긴 것 3줄 이하 [{q:병목 질문 키|null, eff:up|new|dn|risk, text, fact}]
  bneck         마디 병목 질문 5개 {sold_out 완판 기간, volume 물량 증가, capex 설비투자, price 가격, lta 장기계약 비중}
                → {value, unit, vs_prev:up|down|same|new|null, fact, ko} 또는 null(모르면)
  changed       지난 분기 대비 달라진 말 3개 이하 [{kind:up|dn|new|gone|risk, text, fact}]
  guide         앞으로의 숫자 [{item, value, vs_prev, fact, metric?, lo?, hi?, unit?, period?}]
  said_vs_done  지난 가이던스 대 이번 실제 [{item, guided, actual, diff_pct, verdict:beat|in|miss|said, fact, src:code|model}]
                — 지난 카드 guide에 숫자(lo·hi)가 있고 이번 facts에 같은 metric·period 숫자가 있으면 코드가 계산(모델 몫은 버림)
  check         {ok, errors, warnings, quotes:{n, ok, fixed_by_retry, emptied}} · cost {calls, in, out, cache_write, cache_read, usd, sec}
사실마다 주인 한 칸: 주인 칸 = left·changed·guide·said_vs_done. 같은 사실 id가 두 주인 칸에 나오면 실패(check.errors).
  코드가 먼저 정리한다 — num→said_vs_done, guide→guide, said→left, 나머지 changed 순으로 한 칸만 남김. bneck·facts는 참조표라 주인 칸이 아니다.
  같은 인용이 두 사실에 있으면 뒤 것 인용을 비우고, 같은 숫자가 주인 칸 글에 3번 나오면 실패.

모델(core/models/roles.json 등급 — 이름을 박지 않음): 추출 = 제미나이 4(agy 구독, 배치표 long_doc_extract) 먼저 → 미달·실패면 API work(12/9~12/11은 둘 다 돌려 그림자 비교 — extract()), left·bneck 판정 = judge. 호출은 공용 통로 core/tools/claude_api.py(등급·키 나눔 A 180→B 180·장부·경보)로만.
  프롬프트 캐시: 고정 지시(system) + 원문 묶음(첫 사용자 글, cache)을 앞에 → 인용 다시 묻기는 캐시를 읽음.
  인용이 원문에 없거나 15단어 이상이면 그 사실만 한 번 다시 묻고, 그래도 틀리면 인용 칸을 비움.
한도: 하루 15달러·한 달 150달러(레이더 몫) — 허브 core/radar/api/runs 합계로 판단, 넘으면 새 카드를 시작하지 않음.

  python3 core/radar/api_card.py --ledger <seoks-ledger> --auto [--backfill N] [--new-from D] [--backfill-from D]   # 새 콜 먼저, 메우기는 13~21시·05:40~09:05 밖에서만
  python3 core/radar/api_card.py --ledger <seoks-ledger> --only MU:FY2026Q4,NVDA,ORCL --test [--drive]   # 시험 3장 → cards_api/test/ (+드라이브 api-test)
  python3 core/radar/api_card.py --ledger <seoks-ledger> --check                         # 할 일 없으면 0(skip_if), API 안 부름
키는 서버 비밀값 ANTHROPIC_API_KEY·ANTHROPIC_API_KEY_B(값은 어디에도 쓰지 않음). 공개 허브에는 비용 기록만 둔다.
"""
import argparse, datetime as dt, glob, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))  # 공용 통로(O-hq-API이관 12/8) — 예전 chart/tools/claude_api.py
from qa_check import norm, nwords, num_check  # 인용·숫자 대조는 문답 요지 검사와 같은 코드
import claude_api as CA
try:
    from review_plan import done_for  # 검토 일감(review_plan) 있으면 s3 끝 표시
except Exception:
    def done_for(*a, **k):
        return None

KST = dt.timezone(dt.timedelta(hours=9))
DAY_CAP, MONTH_CAP = 15.0, 150.0
RUNS = os.path.join(HUB, 'core', 'radar', 'api', 'runs')
DRIVE_TEST = 'AI/실적 트래킹/06_레이더카드_B/api-test'
BQ = ('sold_out', 'volume', 'capex', 'price', 'lta')
BQ_KO = {'sold_out': '완판 기간', 'volume': '물량 증가', 'capex': '설비투자', 'price': '가격', 'lta': '장기계약 비중'}
OWNERS = ('left', 'changed', 'guide', 'said_vs_done')
EFFS = {'up', 'new', 'dn', 'risk'}


SCOUTS = set()   # 새로 지켜보는 회사(chains.json scouts). 12/29 19:59 석스님 "새로 받은 화면 속 기업들은 아스트라 네온 시켜서 채워": 네온이 사실을 뽑고, 코드가 인용을 원문과 맞춰 보고, 아스트라가 그 사실로 판정한다. 네온이 막히면 아스트라가 뽑는다
try:
    SCOUTS = set((json.load(open(os.path.join(HERE, 'chains.json'), encoding='utf-8')).get('scouts') or {}))
except (OSError, ValueError):
    pass
AI = os.environ.get('RADAR_CARD_AI')     # astra = 모두 아스트라, opus = 모두 오퍼스(시험), split = 회사마다 정한 AI(readers.py). 셋 다 구독이고 막히면 아스트라
ASTRA = AI in ('astra', 'opus', 'split')   # 12/29 석스님 "과도한 연산 써가면서 … 날리지 말고": 유료 API 대신 구독 아스트라 CLI


def opus_turn(L):
    """크레딧으로 읽을 차례인가. api/opus.json의 날짜부터, 첫 한 곳을 재고 나면 wide가 true일 때만 이어 간다."""
    f = jl(os.path.join(HERE, 'api', 'opus.json'), {}) or {}
    if now().strftime('%Y-%m-%d') < f.get('from', '9999'):
        return False
    return bool(f.get('wide')) or not any(((jl(p) or {}).get('cost') or {}).get('opus_tokens') for p in glob.glob(os.path.join(L, 'radar', 'cards_api', '????-??-??-*.json')))


def sub_call(meter, label, model, system, blocks, **k):
    import readers
    if (AI if AI != 'split' else 'astra' if label.split()[0] in SCOUTS else readers.who(label.split()[0])) == 'opus':
        try:
            if os.environ.get('RADAR_OPUS') == 'api':     # 달마다 거저 차는 크레딧으로 읽는 길(12/29 13:04 석스님 "시작해"). 언제부터, 어디까지는 opus_turn
                n = len(meter.calls)
                if CA.plan_call('judge', meter.bucket)[0] != CA.tier('judge'):
                    raise CA.BudgetStop('예산 속도가 앞서 오퍼스가 아닌 모델로 바뀜')
                k['max_tokens'] = max(16000, k.get('max_tokens') or 0)      # 생각하는 양도 이 안에 든다
                out = API_CALL(meter, label, tier_model('judge'), system, blocks, **k)
                for c in meter.calls[n:]:
                    c['tokens'] = c['in'] + c['cache_write'] + c['out']
                return out
            out, m, u = readers.opus('\n\n'.join(system) + '\n\n아래에 원문과 물음이 모두 있다. 처음부터 끝까지 읽고 그것만 근거로 쓴다.\n\n'
                                     + '\n\n'.join(b[0] if isinstance(b, tuple) else b for b in blocks))
            meter.calls.append({'label': label, 'model': m, 'batch': False, 'key': 'cli', 'in': u['in'], 'out': u['out'], 'cache_write': 0,
                                'cache_read': u['cached'], 'usd': 0.0, 'tokens': u['in'] + u['out']})
            print(f"  {label}: 오퍼스 {u['in'] + u['out']}토큰")
            return out
        except (RuntimeError, CA.BudgetStop) as e:
            print(f'  {label}: {e}. 아스트라가 대신 읽음')
    return astra_call(meter, label, model, system, blocks, **k)


GATE = os.environ.get('RADAR_ASTRA_GATE')   # 서버 AI 통로 주소. 있으면 아스트라를 오픈AI 크레딧으로 먼저 부른다(12/30 17:35 석스님 "지금 바로바로 써야 할 곳에 써")


def gate_call(label, prompt):
    """통로(core/ai_gate)의 cards 앱으로 묻는다. (답, 쓴 양). 안 되면 RuntimeError로 알리고 부른 쪽이 구독 아스트라로 바꾼다. 돈은 통로 장부에만 센다."""
    import urllib.error, urllib.request
    body = {'model': ASTRA_MODEL, 'input': prompt, 'reasoning': {'effort': 'medium'}, 'max_output_tokens': 32000}
    q = urllib.request.Request(GATE.rstrip('/') + '/openai/v1/responses', data=json.dumps(body).encode(), headers={'content-type': 'application/json', 'x-seoks-app': 'cards'})
    try:
        with urllib.request.urlopen(q, timeout=330) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'통로 {e.code} {e.read(300).decode("utf-8", "replace")[:160]}')
    except (OSError, ValueError) as e:
        raise RuntimeError(f'통로에 닿지 못함({type(e).__name__})')
    out = ''.join(p.get('text', '') for o in d.get('output') or [] if o.get('type') == 'message' for p in o.get('content') or [] if p.get('type') == 'output_text')
    if d.get('status') != 'completed' or not out.strip():
        raise RuntimeError(f"통로 답이 덜 옴({d.get('status')})")
    u = d.get('usage') or {}
    hit = (u.get('input_tokens_details') or {}).get('cached_tokens') or 0
    return out, {'in': max(0, (u.get('input_tokens') or 0) - hit), 'cached': hit, 'out': u.get('output_tokens') or 0}


def astra_call(meter, label, model, system, blocks, max_tokens=0, think_budget=None, **k):
    """claude_api.call과 같은 모양. 원문은 물음에만 넣고 어디에도 남기지 않는다. 돈은 0으로 적는다."""
    import tempfile
    sys.path.insert(0, os.path.join(HUB, 'core', 'home'))
    from cli import CODEX_SAFE   # 셸과 앱을 끈 읽기 전용
    work = tempfile.mkdtemp(prefix='radar-card-')
    try:
        txt = '\n\n'.join(b[0] if isinstance(b, tuple) else b for b in blocks)   # 서버의 Codex는 작업 폴더 파일을 못 읽어 물음에 함께 넣는다(12/29 시험)
        prompt = ('\n\n'.join(system) + '\n\n아래에 원문과 물음이 모두 있다. 처음부터 끝까지 읽고 그것만 근거로 쓴다. '
                  '명령, 파일, 웹, 다른 도구는 쓰지 않고 바로 답한다. 답은 JSON 하나만 쓴다.\n\n' + txt)
        if GATE:
            try:
                out, g = gate_call(label, prompt)
                meter.calls.append({'label': label, 'model': ASTRA_MODEL, 'batch': False, 'key': 'gate', 'in': g['in'], 'out': g['out'], 'cache_write': 0,
                                    'cache_read': g['cached'], 'usd': 0.0, 'tokens': g['in'] + g['out']})
                print(f"  {label}: 아스트라(크레딧) {g['in'] + g['out']}토큰")
                return out
            except RuntimeError as e:
                print(f'  {label}: {e}. 구독 아스트라로 읽음')
        last = os.path.join(work, 'last.txt')
        sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
        import seoks_codex as SC   # 아스트라2부터, 막히면 A(12/31)
        r = subprocess.run([*SC.argv(model=ASTRA_MODEL), *[x for x in CODEX_SAFE if x != 'tools.web_search=true'][:-1], '-c', 'model_reasoning_effort="medium"', '--json',
                            '--output-last-message', last, '-'], cwd=work, capture_output=True, text=True, timeout=900, input=prompt)
        out = open(last, encoding='utf-8').read() if os.path.exists(last) else ''
        if r.returncode or not out.strip():
            raise RuntimeError(f'아스트라 답 없음({r.returncode}): {(r.stderr or "")[-160:]}')
        m = re.search(r'tokens used\D*([\d,]+)', (r.stderr or '') + (r.stdout or ''))   # Codex가 끝에 적는 합계
        tok = int(m.group(1).replace(',', '')) if m else 0
        u = {'input_tokens': 0, 'cached_input_tokens': 0, 'output_tokens': 0}   # 차례마다 적는 쓴 양을 더함
        for ln in (r.stdout or '').splitlines():
            try:
                x = json.loads(ln)
            except ValueError:
                continue
            if isinstance(x, dict) and x.get('type') == 'turn.completed':
                for q in u:
                    u[q] += int((x.get('usage') or {}).get(q) or 0)
        fresh = max(0, u['input_tokens'] - u['cached_input_tokens'])
        tok = fresh + u['output_tokens'] or tok
        meter.calls.append({'label': label, 'model': ASTRA_MODEL, 'batch': False, 'key': 'cli', 'in': fresh, 'out': u['output_tokens'], 'cache_write': 0,
                            'cache_read': u['cached_input_tokens'], 'usd': 0.0, 'tokens': tok})
        print(f'  {label}: 아스트라 {tok or "?"}토큰')
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)


ASTRA_MODEL = 'gpt-6.3-astra'
API_CALL = CA.call
if ASTRA:
    CA.call = sub_call
CALL = CA.call   # 시험(api_card_test.py)이 가짜로 바꿔 끼운다

SYS_EXTRACT = """너는 실적 발표 '사실 장부' 추출기다. 아래 원문 묶음(녹취 발언 줄 P·Q, 보도자료 문단 R, IR 준비 원고 문단 X — 줄마다 [위치])만 근거로 쓴다.
목표: 이 회사가 속한 공급망 마디의 병목(공급·수요·가격·증설)과 앞으로의 숫자를 판단할 재료를 뽑는다.

규칙
- 사실(facts)은 12개 이하. 하나에 한 가지 사실. 종류 kind: num(이번 분기에 이미 나온 숫자) | said(경영진의 말·판단) | guide(앞으로의 숫자·전망).
- ko: 한국어 한 문장, 한다체, 원문에 없는 숫자를 만들지 않는다. 회사 이름은 한국어로.
- 말투: 문장을 '~했다·~이다'로 끝맺는다('~함·~임·관찰됨'이나 '여부'로 끝내지 않는다). 영어를 직역하지 않는다 — organic은 '유기적'이 아니라 회사가 밝힌 정의대로(예: 인수·매각 효과를 뺀 성장률), headwind·tailwind는 '역풍·순풍'이 아니라 무엇이 얼마나 부담·도움이 되는지로, visibility·exposure·momentum·leverage는 문맥에 맞는 우리말로 쓴다. '~로 인한·~를 통해'를 되풀이하지 않는다.
- 처음 공부하는 사람도 알아듣게 쓴다: 수주잔고는 '받아 놓은 주문', 최종 사용자 판매는 '최종 판매', 딜러는 '판매점', 상회·부합·상향은 '높다·같다·올렸다'로 쓴다.
- quote: 원문에 글자 그대로 있는 영어 구절 3~14단어(15단어 미만). 고치거나 줄임표로 잇지 않는다. loc: 그 구절이 있는 [위치].
- 아래 '지난 카드'에 '지표 이름(metric)' 목록이 있으면, 같은 지표가 이번 원문에 나올 때 반드시 그 이름 그대로 metric에 쓴다(이름을 바꾸지 않는다). 이번에 안 나온 지표는 억지로 만들지 않는다.
- 숫자 사실이면 metric(revenue|gross_margin|op_margin|eps|opex|capex|fcf|segment:<이름>|기타 영어 짧게), value(숫자), unit(USD_B|USD_M|%|USD|개월|배 등), period(FY2026Q4처럼).
- guide 사실에 범위가 있으면 value 대신 lo·hi.
- changed(3개 이하): 지난 분기와 달라졌다고 원문이 직접 말하거나, 아래 '지난 카드'와 비교해 달라진 것. kind up|dn|new|gone|risk, text 한국어 한 문장, fact 사실 id.
- guide: 앞으로의 숫자. item(한국어 짧게), value(한국어 표기), vs_prev(지난 전망 대비: 올림|내림|유지|처음|null), fact, 숫자면 metric·lo·hi·unit·period.
- said_vs_done: 경영진이 '지난 전망보다 높았다/낮았다'고 직접 말한 것만. item, verdict(beat|in|miss), fact. 없으면 [].
- 같은 사실을 두 칸에 쓰지 않는다(사실마다 주인 한 칸: changed·guide·said_vs_done 중 하나).
- 출력은 JSON 하나만: {"facts":[...],"changed":[...],"guide":[...],"said_vs_done":[...]}"""

SYS_RETRY = """앞의 원문 묶음에서, 아래 사실마다 그 뜻을 받치는 영어 구절을 원문에 글자 그대로 있는 3~14단어로 다시 골라라.
줄임표·바꿔 쓰기 금지. 찾을 수 없으면 quote를 ""로. JSON 하나만: {"fix":[{"id":"f1","quote":"...","loc":"Q3"}]}"""

SYS_JUDGE = """너는 공급망 '병목 장부' 판정자다. 한 회사의 이번 발표 사실 목록(id·종류·한국어·인용)과 지난 분기 병목 답을 받아 두 가지를 낸다.
1) bneck — 이 회사 마디의 병목 질문 5개에 대한 이번 발표의 답. 키: sold_out(완판 기간 — 언제까지 물량이 다 팔렸나), volume(물량·출하 증가율),
   capex(설비투자 금액·방향), price(판매 가격 방향·폭), lta(장기계약·선주문 비중). 각 {value, unit, vs_prev:up|down|same|new|null, fact, ko(한국어 한 문장)}.
   사실 목록에 근거가 없으면 null. 지어내지 않는다. vs_prev는 지난 분기 답이 있을 때만, 없으면 new 또는 null.
2) left — '이 발표가 실(공급망)에 남긴 것' 3줄 이하. 병목 질문에 답한 것 중 실에 의미가 큰 순서. {q:위 키 또는 null, eff:up|new|dn|risk, text:한국어 한 문장(한다체, 해석), fact}.
   eff: up=병목이 더 조여짐/수요가 더 셈, new=새로 생긴 병목·수요, dn=풀림·약해짐, risk=위험 신호. 같은 사실을 두 줄에 쓰지 않는다.
   이미 changed·guide·said_vs_done 칸 주인이 정해진 사실(목록의 owner 표시)은 left에 쓰지 않는다 — 단 bneck은 어느 사실이든 가리킬 수 있다.
출력은 JSON 하나만: {"bneck":{...},"left":[...]}"""


# ───────────────────────── 작은 도구 ─────────────────────────
def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    json.dump(obj, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def now():
    return dt.datetime.now(KST)


def tier_model(tier):
    """roles.json 등급 → 모델(옛 id는 replaced로). 가격표에 없으면 claude_api 기본 가격(opus)으로 셈."""
    r = jl(os.path.join(HUB, 'core', 'models', 'roles.json'), {}) or {}
    m = ((r.get('tiers') or {}).get(tier) or {}).get('model') or {'work': 'claude-sonnet-5-6', 'judge': 'claude-opus-5-6'}[tier]
    rep = r.get('replaced') or {}
    if m in rep:
        m = ((r.get('tiers') or {}).get(rep[m]) or {}).get('model') or m
    return m


# ───────────── 추출 먼저 제미나이(주문 O-hq-외부연산총동원 2·3번, 12/9 B — 12/10 몫을 오늘로) ─────────────
# 긴 원문 읽기 = 제미나이 4 주특기(배치표 long_doc_extract), 한국어 판정(left·bneck) = 클로드 API judge 그대로.
# 12/9~12/11 그림자: 제미나이·API 둘 다 뽑아 코드 점수(인용 원문 일치율·사실 수)로 채택을 정하고 core/agents/tasks/out/_eval.jsonl에 기록
# (verdict 채택·부분·버림 → routing_review 성적표). 12/12부터는 제미나이 먼저, 점수 미달·실패일 때만 API.
SHADOW_UNTIL = '2026-12-11'
GEM_MIN_RATE, GEM_MIN_FACTS = 0.6, 4
EXTRACT_JOB = 'long_doc_extract'
EVAL_LOG = os.path.join(HUB, 'core', 'agents', 'tasks', 'out', '_eval.jsonl')


def gem_extract(tk, bundle, head, timeout_s=360):
    """agy 제미나이(구독)로 추출 JSON — (ex, meta) 또는 (None, meta). 원문은 작업 폴더 source.txt로(인자 한도 피함). Gemini API로 넘기지 않음."""
    meta = {'who': 'gemini', 'seat': 'gemini', 'model': None, 'sec': 0}
    if (os.environ.get('RADAR_GEMINI', '1') == '0' and tk not in SCOUTS) or CALL is not CA.call:   # 시험(api_card_test.py 가짜 CALL)은 제미나이를 부르지 않음
        meta['error'] = 'RADAR_GEMINI=0' if CALL is CA.call else '시험'
        return None, meta
    t0 = time.time()
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'agents', 'tasks'))
        import run as AT
        import routing as R
        cfg = R.load()
        seat = next((x for x in R.seats(((cfg.get('jobs') or {}).get(EXTRACT_JOB) or {}).get('primary')) if x['company'] == 'gemini'), {'company': 'gemini', 'model': 'hydrogen'})
        model = AT.gemini_model({'model': 'neon'})   # 석스님 규칙: 제미나이는 네온만(12/28 20:24)
        meta['seat'] = R.label(seat)
    except Exception as e:
        meta['error'] = f'통로 못 부름: {type(e).__name__} {str(e)[:120]}'
        return None, meta
    import tempfile
    work = tempfile.mkdtemp(prefix='radar-gem-')
    try:
        open(os.path.join(work, 'source.txt'), 'w', encoding='utf-8').write(f'원문 묶음 — {tk}\n' + bundle)
        prompt = (SYS_EXTRACT + '\n\n' + AT.say_guide() + '\n\n작업 폴더의 source.txt가 원문 묶음이다(줄마다 [위치]). 파일만 읽고 다른 도구·웹은 쓰지 않는다.\n\n'
                  + head + '\n\n위 원문에서 사실 장부를 JSON으로. 마지막 답으로 JSON 하나만(설명·코드 울타리 없이).')
        res = AT.run_gemini_cli(prompt, 'json', timeout_s, model=model, cwd=work)
    except Exception as e:
        res = {'error': f'{type(e).__name__}: {str(e)[:160]}'}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    meta.update({'sec': round(time.time() - t0, 1), 'model': res.get('model') or model, 'route': res.get('route'),
                 'tokens': (res.get('usage') or {}).get('total_tokens') if isinstance(res.get('usage'), dict) else None})
    if res.get('error') or not isinstance(res.get('data'), dict):
        meta['error'] = res.get('error') or 'JSON 모양 아님'
        return None, meta
    return res['data'], meta


def norm_facts(ex):
    facts = [f for f in (ex or {}).get('facts') or [] if isinstance(f, dict)]
    for n, f in enumerate(facts, 1):
        f['id'] = str(f.get('id') or f'f{n}')
        f['kind'] = f.get('kind') if f.get('kind') in ('num', 'said', 'guide') else 'said'
    return facts


def extract_score(ex, turns):
    """코드 점수 — 인용이 원문과 맞는 사실 비율·사실 수(다시 묻기 전). 사본으로 재서 원본을 건드리지 않음."""
    facts = json.loads(json.dumps(norm_facts(ex)))
    if not facts:
        return {'n': 0, 'ok': 0, 'rate': 0.0}
    bad = verify_quotes(facts, turns)
    ok = len(facts) - len(bad)
    return {'n': len(facts), 'ok': ok, 'rate': round(ok / len(facts), 3)}


def eval_log(rows):
    if CALL is not CA.call:   # 시험은 장부에 쓰지 않음
        return
    try:
        os.makedirs(os.path.dirname(EVAL_LOG), exist_ok=True)
        with open(EVAL_LOG, 'a', encoding='utf-8') as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
    except Exception:
        pass


def extract(tk, key, bundle, head, src_block, turns, meter, W, log=print, test=False):
    """추출 JSON 하나와 기록(card['extract']). 그림자 기간이면 둘 다, 아니면 제미나이 먼저."""
    day = now().strftime('%Y-%m-%d')
    shadow = day <= SHADOW_UNTIL
    api_call = lambda: CA.parse_json(CALL(meter, f'{tk} 추출', W, [SYS_EXTRACT], [src_block, head + '\n\n위 원문에서 사실 장부를 JSON으로.'], max_tokens=12000, think_budget=4000))
    gx, gm = gem_extract(tk, bundle, head)
    gs = extract_score(gx, turns) if gx else None
    good_g = bool(gs and gs['n'] >= GEM_MIN_FACTS and gs['rate'] >= GEM_MIN_RATE)
    ax = asc = None
    t_api = time.time()
    if shadow or not good_g:
        try:
            ax = api_call()
            asc = extract_score(ax, turns)
        except Exception as e:
            if not gx:
                raise
            log(f'  {tk}: API 추출 실패 {e} — 제미나이 것 씀')
    sec_api = round(time.time() - t_api, 1)
    if gx and ax:
        use = 'gemini' if good_g and gs['rate'] >= asc['rate'] - 0.05 else 'api'   # 비슷하면 구독(제미나이)
    else:
        use = 'gemini' if gx else 'api'
    ex = gx if use == 'gemini' else ax
    rec = {'by': use, 'shadow': shadow, 'gemini': dict(gm, score=gs), 'api': {'score': asc, 'sec': sec_api} if ax is not None else None}
    at = now().isoformat(timespec='seconds')
    rid = f'radar-{key}' + ('-test' if test else '')
    rows = []
    if gx or (gm.get('error') and gm['error'] not in ('시험', 'RADAR_GEMINI=0')):
        rows.append({'at': at, 'id': rid, 'who': 'gemini', 'route': gm.get('route') or 'cli', 'model': gm.get('model'), 'sec': gm.get('sec'),
                     'tokens': gm.get('tokens'), 'kind': 'extract', 'title': f'레이더 추출 {tk}', 'job': EXTRACT_JOB,
                     'slot': 'primary', 'seat': gm.get('seat'), 'src': 'radar-api-card', 'score': gs, 'error': gm.get('error'),
                     'verdict': ('채택' if use == 'gemini' else '부분' if gx and good_g else '버림') if gx else None})
    if ax is not None:
        rows.append({'at': at, 'id': rid, 'who': 'api', 'route': 'api(work·report_card)', 'model': f'claude_api:{W}', 'sec': sec_api,
                     'kind': 'extract', 'title': f'레이더 추출 {tk}', 'job': EXTRACT_JOB, 'slot': 'alt', 'seat': 'claude_api:work',
                     'src': 'radar-api-card', 'score': asc, 'verdict': '채택' if use == 'api' else '부분' if asc and asc['rate'] >= GEM_MIN_RATE else '버림'})
    eval_log(rows)
    log(f"  {tk}: 추출 {use}" + (f" · 제미나이 {gs['ok']}/{gs['n']}" if gs else f" · 제미나이 실패({str(gm.get('error'))[:60]})")
        + (f" · API {asc['ok']}/{asc['n']}" if asc else ''))
    return ex, rec


# ───────────────────────── 비용·한도 ─────────────────────────
def spent(prefix):
    """prefix = 'YYYY-MM-DD'(하루) 또는 'YYYY-MM'(한 달). 파일 이름 끝 달러를 더한다."""
    tot = 0.0
    for p in glob.glob(os.path.join(RUNS, prefix[:7], '*.json')):
        if len(prefix) == 10 and not os.path.basename(p).startswith(prefix[8:10]):
            continue
        m = re.search(r'-(\d+\.\d+)\.json$', p)
        if m:
            tot += float(m.group(1))
    return round(tot, 3)


def budget_ok(expect=1.0):
    d, m = now().strftime('%Y-%m-%d'), now().strftime('%Y-%m')
    sd, sm = spent(d), spent(m)
    if sd + expect > DAY_CAP:
        return False, f'오늘 레이더 API ${sd:.2f} + 예상 ${expect:.2f} > 하루 상한 ${DAY_CAP:.0f}'
    if sm + expect > MONTH_CAP:
        return False, f'이번 달 레이더 API ${sm:.2f} + 예상 ${expect:.2f} > 월 상한 ${MONTH_CAP:.0f}'
    return True, ''


def save_run(meter, tk, key, sec, test=False):
    if not meter.calls:
        return None
    t = meter.started
    tok = {k: sum(c[k] for c in meter.calls) for k in ('in', 'out', 'cache_write', 'cache_read')}
    name = f"{t.strftime('%d%H%M%S')}-card{'test' if test else ''}-{re.sub(r'[^A-Za-z0-9]', '', tk)[:8]}-{meter.usd:.3f}.json"
    rec = {'at': t.isoformat(timespec='seconds'), 'app': 'radar', 'service': 'claude_api', 'job': 'api-card' + ('-test' if test else ''),
           'target': key, 'usd': meter.usd, 'sec': sec, 'tokens_in': tok['in'] + tok['cache_write'] + tok['cache_read'], 'tokens_out': tok['out'],
           'tokens': tok, 'models': sorted({c['model'] for c in meter.calls}),
           'calls': [{k: c[k] for k in ('label', 'model', 'in', 'out', 'cache_write', 'cache_read', 'usd')} for c in meter.calls]}
    jsave(os.path.join(RUNS, t.strftime('%Y-%m'), name), rec)
    return name


# ───────────────────────── 원문 묶음 ─────────────────────────
def paras(text, maxlen=900):
    """보도자료·준비 원고 글을 문단으로(빈 줄 기준, 긴 문단은 문장 경계에서 자름). 표 줄은 그대로."""
    out = []
    for blk in re.split(r'\n\s*\n', text or ''):
        b = re.sub(r'[ \t]+', ' ', blk).strip()
        while len(b) > maxlen:
            cut = b.rfind('. ', 0, maxlen)
            cut = cut + 1 if cut > maxlen // 3 else maxlen
            out.append(b[:cut].strip())
            b = b[cut:].strip()
        if b:
            out.append(b)
    return out


def load_sources(digest=None, press=None, prepared_txt=None):
    """→ (위치→글 dict(순서 유지), 모델에 줄 묶음 글, 입력 표시)."""
    turns = {}
    if digest:
        sec = digest.get('sections') or {}
        for i, r in enumerate(sec.get('prepared') or [], 1):
            turns[f'P{i}'] = (f"{r.get('speaker', '')} ({r.get('role', '')})", r.get('text') or '')
        for i, r in enumerate(sec.get('qa') or [], 1):
            turns[f'Q{i}'] = (f"{r.get('speaker', '')} ({r.get('role', '')})", r.get('text') or '')
    for i, p in enumerate(paras((press or {}).get('text') if isinstance(press, dict) else press), 1):
        turns[f'R{i}'] = ('보도자료', p)
    for i, p in enumerate(paras(prepared_txt), 1):
        turns[f'X{i}'] = ('IR 준비 원고', p)
    bundle = '\n'.join(f'[{k}] {who}: {tx}' for k, (who, tx) in turns.items())
    inputs = {'transcript': bool(digest), 'press': bool(press), 'prepared': bool(prepared_txt)}
    return {k: v[1] for k, v in turns.items()}, bundle, inputs


# ───────────────────────── 인용 대조(코드) ─────────────────────────
def find_quote(q, loc, turns, allnorm):
    """→ (ok, loc, why). 15단어 미만·3단어 이상, 원문에 글자 그대로(따옴표·공백·축약만 맞춤)."""
    if not q or not q.strip():
        return False, None, 'empty'
    w = nwords(q)
    if w >= 15:
        return False, None, f'{w}단어'
    if w < 3:
        return False, None, '너무 짧음'
    if '...' in q or '…' in q:
        return False, None, '줄임표'
    n = norm(q)
    if loc in turns and n in norm(turns[loc]):
        return True, loc, ''
    if n in allnorm:
        for k, tx in turns.items():
            if n in norm(tx):
                return True, k, 'loc 고침'
    return False, None, '원문에 없음'


def verify_quotes(facts, turns):
    allnorm = norm('\n'.join(turns.values()))
    bad = []
    for f in facts:
        ok, loc, why = find_quote(f.get('quote'), f.get('loc'), turns, allnorm)
        if ok:
            f['loc'] = loc
            f.pop('quote_why', None)
        else:
            f['quote_why'] = why
            bad.append(f)
    return bad


def near(facts, turns, k=4):
    """인용을 다시 고를 때 볼 자리만. 적힌 위치와 앞뒤, 그리고 인용·숫자가 가장 많이 겹치는 줄. 원문을 통째로 두 번 읽히지 않는다(12/29 GEV에서 한 건에 3만 토큰)."""
    locs, words = list(turns), {q: set(re.findall(r'[a-z]{4,}|\d[\d.,]*\d|\d', t.lower())) for q, t in turns.items()}
    pick = set()
    for f in facts:
        if f.get('loc') in turns:
            i = locs.index(f['loc'])
            pick.update(locs[max(0, i - 1):i + 2])
        w = set(re.findall(r'[a-z]{4,}|\d[\d.,]*\d|\d', f"{f.get('quote') or ''} {f.get('ko') or ''}".lower()))
        pick.update(sorted((q for q in locs if w & words[q]), key=lambda q: -len(w & words[q]) / (len(words[q]) + 20) ** .5)[:k])
    return '\n'.join(f'[{q}] {turns[q]}' for q in locs if q in pick)


def dedupe_quotes(facts):
    seen = set()
    for f in facts:
        n = norm(f.get('quote'))
        if n and n in seen:
            f['quote'] = ''
            f['quote_why'] = '같은 인용이 앞 사실에 있음'
        elif n:
            seen.add(n)


# ───────────────────────── 주인 한 칸 ─────────────────────────
def refs(card):
    """주인 칸마다 가리키는 사실 id 목록."""
    return {col: [x.get('fact') for x in (card.get(col) or []) if isinstance(x, dict) and x.get('fact')] for col in OWNERS}


def settle_owners(card):
    """같은 사실이 여러 주인 칸에 있으면 한 칸만 남긴다(num→said_vs_done, guide→guide, said→left, 그다음 changed)."""
    kinds = {f['id']: f.get('kind') for f in card.get('facts') or []}
    where = {}
    for col, ids in refs(card).items():
        for i in ids:
            where.setdefault(i, []).append(col)
    pref = {'num': ('said_vs_done', 'changed', 'left', 'guide'), 'guide': ('guide', 'changed', 'left', 'said_vs_done'),
            'said': ('left', 'changed', 'guide', 'said_vs_done')}
    moved = 0
    for fid, cols in where.items():
        if len(cols) < 2:
            continue
        keep = next(c for c in pref.get(kinds.get(fid), OWNERS) if c in cols)
        for col in OWNERS:
            lst, kept = [], False
            for x in card.get(col) or []:
                if x.get('fact') == fid:
                    if col == keep and not kept:
                        kept = True
                        lst.append(x)
                    else:
                        moved += 1
                    continue
                lst.append(x)
            card[col] = lst
    return moved


def check_card(card):
    """빌드 검사 — errors가 있으면 v2_build가 이 카드를 쓰지 않는다."""
    errs, warns = [], []
    ids = {f.get('id') for f in card.get('facts') or []}
    if not ids:
        errs.append('사실이 하나도 없음')   # 원문을 못 읽은 빈 답이 통과하지 않게
    owner = {}
    for col, fs in refs(card).items():
        for i in fs:
            if i not in ids:
                errs.append(f'{col}: 없는 사실 {i}')
            if i in owner:
                errs.append(f'사실 {i}가 두 칸({owner[i]}·{col})')
            owner[i] = col
    for k, v in (card.get('bneck') or {}).items():
        if k not in BQ:
            errs.append(f'bneck 모르는 키 {k}')
        elif v and v.get('fact') and v['fact'] not in ids:
            errs.append(f'bneck.{k}: 없는 사실 {v["fact"]}')
    qs = [norm(f.get('quote')) for f in card.get('facts') or [] if f.get('quote')]
    if len(qs) != len(set(qs)):
        errs.append('같은 인용 2회')
    for f in card.get('facts') or []:
        if f.get('quote') and nwords(f['quote']) >= 15:
            errs.append(f'{f["id"]} 인용 15단어 이상')
    toks = {}
    for col in OWNERS:
        for x in card.get(col) or []:
            for t in set(re.findall(r'\d[\d,.]*\s?(?:%p|%|조|억|B|M|GW|MW|배|달러|bp)', x.get('text') or x.get('value') or x.get('item') or '')):
                t = re.sub(r'[\s,]', '', t)
                toks[t] = toks.get(t, 0) + 1
    errs += [f'같은 숫자 {t} {n}회' for t, n in toks.items() if n >= 3]
    if len(card.get('left') or []) > 3:
        errs.append('left 3줄 넘음')
    if len(card.get('changed') or []) > 3:
        errs.append('changed 3개 넘음')
    for x in card.get('left') or []:
        if x.get('eff') not in EFFS:
            warns.append(f'left eff {x.get("eff")}')
    return {'ok': not errs, 'errors': errs, 'warnings': warns}


# ───────────────────────── 말 맞힘(코드) ─────────────────────────
def code_said_vs_done(card, prev):
    """지난 카드 guide(lo·hi 숫자) 대 이번 facts num(같은 metric·period). 맞는 짝이 있으면 코드 줄로."""
    if not prev:
        return []
    fq = card.get('fiscal_q')
    nums = [f for f in card.get('facts') or [] if f.get('kind') == 'num' and f.get('metric') and isinstance(f.get('value'), (int, float))]
    out = []
    for g in prev.get('guide') or []:
        lo, hi = g.get('lo'), g.get('hi')
        if not g.get('metric') or not isinstance(lo, (int, float)):
            continue
        hi = hi if isinstance(hi, (int, float)) else lo
        per = g.get('period') or fq
        hit = next((f for f in nums if f['metric'] == g['metric'] and (f.get('period') or fq) == per and (f.get('unit') or '') == (g.get('unit') or '')), None)
        if not hit:
            continue
        v, mid = hit['value'], (lo + hi) / 2
        verdict = 'beat' if v > hi else ('miss' if v < lo else 'in')
        diff = round((v - mid) / abs(mid) * 100, 1) if mid else None
        if (g.get('unit') or '') == '%':
            diff = round(v - mid, 2)   # 비율이면 %p
        out.append({'item': g.get('item') or g['metric'], 'metric': g['metric'], 'guided': f'{lo:g}~{hi:g}' if hi != lo else f'{lo:g}',
                    'actual': v, 'unit': g.get('unit'), 'diff': diff, 'diff_unit': '%p' if g.get('unit') == '%' else '%',
                    'verdict': verdict, 'fact': hit['id'], 'src': 'code'})
    return out


# ───────────────────────── 한 장 만들기 ─────────────────────────
def prev_card(L, tk, call_date):
    best = None
    for p in glob.glob(os.path.join(L, 'radar', 'cards_api', f'*-{tk}.json')):
        b = os.path.basename(p)[:10]
        if b < call_date and (best is None or b > os.path.basename(best)[:10]):
            best = p
    return jl(best) if best else None


def prev_brief(prev):
    if not prev:
        return '지난 카드: 없음'
    fs = {f['id']: f for f in prev.get('facts') or []}
    lines = [f"지난 카드({prev.get('fiscal_q')} · {prev.get('call_date')})"]
    for k, v in (prev.get('bneck') or {}).items():
        if v:
            lines.append(f"- 병목 {BQ_KO.get(k, k)}: {v.get('value')} {v.get('unit') or ''} — {v.get('ko') or ''}")
    for g in prev.get('guide') or []:
        lines.append(f"- 지난 전망 {g.get('item')}: {g.get('value')}")
    for f in list(fs.values())[:8]:
        lines.append(f"- {f.get('kind')}: {f.get('ko')}")
    ms = []
    for f in fs.values():
        m = f.get('metric')
        if m and m not in ms:
            ms.append(m)
    if ms:
        lines.append('- 지난 카드 지표 이름(metric): ' + ', '.join(ms))
    return '\n'.join(lines)


def node_of(tk):
    ch = jl(os.path.join(HERE, 'chains.json'), {}) or {}
    home = (ch.get('home') or {}).get(tk)
    if not home:
        return None, '마디 정보 없음(공급망 밖이면 그 회사 사업의 공급·수요·가격·증설로 판단)'
    cid, nid = home.split('/', 1)
    for c in ch.get('chains') or []:
        if c.get('id') != cid:
            continue
        for st in c.get('steps') or []:
            for nd in st.get('nodes') or []:
                if nd.get('id') == nid:
                    return home, f"{c.get('name', cid)} 실 · {nd.get('name', nid)} 마디 — {nd.get('role', '')}"
    return home, home


def make_card(tk, key, digest, press, prepared_txt, prev, meter, log=print):
    t0 = time.time()
    turns, bundle, inputs = load_sources(digest, press, prepared_txt)
    if not turns:
        raise ValueError('원문 없음')
    home, node_txt = node_of(tk)
    fq = (digest or {}).get('fiscal_q') or ((press or {}).get('fiscal_q') if isinstance(press, dict) else None)
    head = f"회사 {tk} · {(digest or {}).get('company') or ''} · 분기 {fq or '모름'} · 발표 {key[:10]}\n{node_txt}\n{prev_brief(prev)}"
    W, J = tier_model('work'), tier_model('judge')
    src_block = (f'원문 묶음 — {tk}\n' + bundle, True)
    meter.bucket = 'report_card'   # 예산판 칸: 1차 카드(숫자·주장 뽑기)
    ex, ex_rec = extract(tk, key, bundle, head, src_block, turns, meter, W, log=log, test=bool(getattr(meter, 'test', False)))
    facts = norm_facts(ex)
    qn = len(facts)
    bad = verify_quotes(facts, turns)
    retried = len(bad)
    if bad:
        ask = json.dumps([{'id': f['id'], 'ko': f.get('ko'), 'bad_quote': f.get('quote'), 'why': f.get('quote_why')} for f in bad], ensure_ascii=False)
        try:
            fx = CA.parse_json(CALL(meter, f'{tk} 인용 다시', W, ['너는 원문에서 근거 구절을 찾는다. 답은 JSON 하나만.'],
                                    [f'원문 조각 — {tk}\n' + near(bad, turns), SYS_RETRY + '\n\n' + ask], max_tokens=3000, think_budget=1024))
            byid = {x.get('id'): x for x in fx.get('fix') or [] if isinstance(x, dict)}
            for f in bad:
                if f['id'] in byid:
                    f['quote'], f['loc'] = byid[f['id']].get('quote') or '', byid[f['id']].get('loc') or f.get('loc')
        except Exception as e:
            log(f'  {tk}: 인용 다시 묻기 실패 {e}')
        bad = verify_quotes(bad, turns)
    for f in bad:
        f['quote'], f['quote_fail'] = '', True
    dedupe_quotes(facts)
    allsrc = '\n'.join(turns.values())
    for f in facts:
        extra, _ = num_check(f.get('ko') or '', allsrc)
        if extra:
            f['num_warn'] = extra[:4]
        f.pop('quote_why', None)
    ids = {f['id'] for f in facts}
    card = {'v': 1, 'ticker': tk, 'key': key, 'call_date': key[:10], 'fiscal_q': fq, 'home': home, 'inputs': inputs,
            'made_at': now().isoformat(timespec='seconds'), 'models': {'work': ASTRA_MODEL, 'judge': ASTRA_MODEL} if ASTRA else {'work': W, 'judge': J}, 'extract': ex_rec, 'facts': facts,
            'changed': [x for x in ex.get('changed') or [] if isinstance(x, dict) and x.get('fact') in ids][:3],
            'guide': [x for x in ex.get('guide') or [] if isinstance(x, dict) and x.get('fact') in ids],
            'said_vs_done': [dict(x, src='model') for x in ex.get('said_vs_done') or [] if isinstance(x, dict) and x.get('fact') in ids]}
    code = code_said_vs_done(card, prev)
    if code:
        card['said_vs_done'] = code
    settle_owners(card)
    owned = {i: col for col, ids in refs(card).items() for i in ids}
    flist = [{'id': f['id'], 'kind': f['kind'], 'ko': f.get('ko'), 'quote': f.get('quote'), 'owner': owned.get(f['id'])} for f in facts]
    prev_b = json.dumps((prev or {}).get('bneck') or {}, ensure_ascii=False)
    meter.bucket = 'earnings'   # 예산판 칸: '남긴 것' 3줄·병목 판정
    jd = CA.parse_json(CALL(meter, f'{tk} 병목 판정', J, [SYS_JUDGE],
                            [f'{head}\n\n지난 분기 병목 답: {prev_b}\n\n이번 사실 목록:\n' + json.dumps(flist, ensure_ascii=False, indent=0)],
                            max_tokens=6000, think_budget=3000))
    bn = jd.get('bneck') or {}
    ids = {f['id'] for f in facts}   # 사실 목록에 없는 id를 가리키는 답은 버림(지어낸 근거 막기)
    card['bneck'] = {k: (bn.get(k) if isinstance(bn.get(k), dict) and bn[k].get('fact') in ids else None) for k in BQ}
    card['left'] = [x for x in jd.get('left') or [] if isinstance(x, dict) and x.get('fact') in ids][:3]
    settle_owners(card)
    ok_q = sum(1 for f in facts if f.get('quote'))
    card['check'] = check_card(card)
    card['check']['quotes'] = {'n': qn, 'ok': ok_q, 'retried': retried, 'emptied': sum(1 for f in facts if f.get('quote_fail')),
                               'pass_rate': round(ok_q / qn, 3) if qn else None}
    sec = round(time.time() - t0, 1)
    tok = {k: sum(c[k] for c in meter.calls) for k in ('in', 'out', 'cache_write', 'cache_read')}
    toks = lambda ai: sum(c.get('tokens') or 0 for c in meter.calls if c['model'].startswith(ai))
    if ASTRA and meter.calls:       # 실제로 읽은 모델을 적는다
        card['models'] = {'work': meter.calls[0]['model'], 'judge': meter.calls[-1]['model']}
    card['cost'] = {'calls': len(meter.calls), **tok, 'usd': meter.usd, 'sec': sec, **({'astra_tokens': toks('gpt'), 'opus_tokens': toks('claude')} if ASTRA else {})}
    return card


# ───────────────────────── 할 일 고르기 ─────────────────────────
def digests(L):
    out = {}
    for p in glob.glob(os.path.join(L, 'digest', 'calls', '????-??-??-*.json')):
        b = os.path.basename(p)[:-5]
        out[b] = p
    return out


def live_for(L, tk, call_date):
    """같은 티커 ±3일 당일 감시 폴더(리허설 제외) → (press dict|None, prepared 글|None)."""
    for p in sorted(glob.glob(os.path.join(L, 'digest', 'calls', 'live', f'*-{tk}'))):
        d = os.path.basename(p)[:10]
        try:
            gap = abs((dt.date.fromisoformat(d) - dt.date.fromisoformat(call_date)).days)
        except ValueError:
            continue
        if gap <= 3:
            pr = jl(os.path.join(p, 'press.json'))
            px = os.path.join(p, 'prepared.txt')
            return pr, (open(px, encoding='utf-8').read() if os.path.exists(px) else None)
    return None, None


def card_path(L, key, test=False):
    return os.path.join(L, 'radar', 'cards_api', *(['test'] if test else []), f'{key}.json')


def todo_new(L, days=14):
    """새 콜: 발표 days일 안 정리본 또는 당일 감시 보도자료 — 카드가 없거나 입력이 늘었으면."""
    today = now().date()
    keys = {}
    for b, p in digests(L).items():
        try:
            d = dt.date.fromisoformat(b[:10])
        except ValueError:
            continue
        if (today - d).days <= days:
            keys[b] = {'digest': p}
    for p in glob.glob(os.path.join(L, 'digest', 'calls', 'live', '????-??-??-*')):
        b = os.path.basename(p)
        if b.endswith('-rehearsal') or not os.path.exists(os.path.join(p, 'press.json')):
            continue
        tk = b[11:]
        if not any(k[11:] == tk and abs((dt.date.fromisoformat(k[:10]) - dt.date.fromisoformat(b[:10])).days) <= 3 for k in keys):
            keys[b] = {'live': p}
    out = []
    for k, v in sorted(keys.items(), reverse=True):
        tk = k[11:]
        c = jl(card_path(L, k))
        pr, px = live_for(L, tk, k[:10])
        want = {'transcript': 'digest' in v, 'press': bool(pr), 'prepared': bool(px)}
        if c and all(c.get('inputs', {}).get(x) or not want[x] for x in want):
            continue
        out.append(k)
    have = {os.path.basename(p)[11:-5] for p in glob.glob(os.path.join(L, 'radar', 'cards_api', '????-??-??-*.json'))}
    newest = {}
    for p in glob.glob(os.path.join(L, 'radar', 'cards_api', '????-??-??-*.json')):      # 네온이 아닌 제미나이가 뽑은 첫 카드는 네온이 다시 뽑는다(12/29)
        if os.path.basename(p)[11:-5] in SCOUTS:
            e = (jl(p) or {}).get('extract') or {}
            if e.get('by') == 'gemini' and 'neon' not in str((e.get('gemini') or {}).get('model')) and os.path.basename(p)[:-5] not in out:
                out.append(os.path.basename(p)[:-5])
    for b in digests(L):
        if b[11:] in SCOUTS and b[11:] not in have:
            newest[b[11:]] = max(b, newest.get(b[11:], ''))
    return out + [k for k in sorted(newest.values(), reverse=True) if k not in out]   # 새 회사의 첫 카드는 발표가 14일을 넘었어도 바로


def todo_backfill(L, n):
    """메우기: 빈 마디순(AI 인프라 마디마다 카드 수가 적은 곳 먼저) → 회사마다 최근 콜부터 4분기."""
    ch = jl(os.path.join(HERE, 'chains.json'), {}) or {}
    home = ch.get('home') or {}
    scouts = ch.get('scouts') or {}   # 변화 관찰 기업은 가장 새 콜 한 장을 먼저(12/23)
    have = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(L, 'radar', 'cards_api', '????-??-??-*.json'))}
    by_tk, day = {}, lambda b: dt.date.fromisoformat(b[:10])
    for b in sorted(digests(L), key=lambda b: (b not in have, b)):     # 같은 발표가 하루이틀 다른 날짜로 두 번 들어온 것은 한 번만 읽는다
        if all(abs((day(b) - day(x)).days) > 3 for x in by_tk.get(b[11:], [])):
            by_tk.setdefault(b[11:], []).append(b)
    node_n = {}
    for b in have:
        h = home.get(b[11:])
        if h:
            node_n[h] = node_n.get(h, 0) + 1
    cand = []
    for tk, ks in by_tk.items():
        for i, k in enumerate(sorted(ks, reverse=True)[:4]):
            if k not in have:
                h = home.get(tk)
                cand.append({'k': k, 'i': i, 'h': h, 'grp': -1 if tk in scouts and i == 0 else 0 if (h or '').startswith('ai_infra/') else (1 if h else 2)})
    out = []
    while cand and len(out) < n:   # 고를 때마다 마디 카드 수를 늘려 다음 장은 더 빈 마디에서
        c = min(cand, key=lambda x: (x['grp'], node_n.get(x['h'], 0) if x['h'] else 0, x['i'], x['k']))
        cand.remove(c)
        out.append(c['k'])
        if c['h']:
            node_n[c['h']] = node_n.get(c['h'], 0) + 1
    return out


def pick_only(L, spec):
    """'MU:FY2026Q4,NVDA,ORCL' → 정리본 키. 분기가 없으면 그 회사 가장 최근 정리본."""
    ds = digests(L)
    out = []
    for s in [x.strip() for x in spec.split(',') if x.strip()]:
        tk, _, fq = s.partition(':')
        ks = sorted((b for b in ds if b[11:] == tk.upper()), reverse=True)
        if fq:
            hit = [b for b in ks if (jl(ds[b], {}) or {}).get('fiscal_q') == fq]
            if not hit and ks:
                print(f'{s}: 그 분기 정리본이 없어 가장 최근 {ks[0]}로')
            ks = hit or ks
        if ks:
            out.append(ks[0])
        else:
            print(f'정리본 없음: {s}')
    return out


def own(fn, okey, *a):
    """중복 막기(owner.py, 12/9 석스님 15:03) — job long_doc_extract · key 티커:콜 날짜. 지휘 코드라 주인 칸은 안 봄, 선점은 파일만."""
    if CALL is not CA.call:   # 시험(api_card_test.py 가짜 CALL)은 장부·선점을 건드리지 않음
        return (True, None) if fn == 'take' else None
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
        import owner
    except Exception:
        return (True, None) if fn == 'take' else None
    if fn == 'take':
        return owner.take(EXTRACT_JOB, okey, 'server:radar-api-card', *a, own=False, local=True)
    return (owner.done if fn == 'done' else owner.release)(EXTRACT_JOB, okey, 'server:radar-api-card', local=True)


def run_one(L, key, test=False, log=print, redo=False):
    tk = key[11:]
    okey = f'{tk}:{key[:10]}'
    if not test:
        ok, why = own('take', okey, 90, redo)
        if not ok:
            log(f'  {key}: 건너뜀(중복 막기 — {why})')
            return None
    good = False
    try:
        card = _run_one(L, key, tk, test, log)
        good = bool(card)
        return card
    finally:
        if not test:
            own('done' if good else 'release', okey)
            if good:
                done_for(tk, key[:10], ['s3_call'], 'api_card')


def _run_one(L, key, tk, test, log):
    dp = digests(L).get(key)
    digest = jl(dp) if dp else None
    pr, px = live_for(L, tk, key[:10])
    prev = prev_card(L, tk, key[:10])
    meter = CA.Meter('radar', 'api-card' + ('-test' if test else ''), tk)  # 장부(키 몫)에 한 줄씩 — 앱 표는 runs 파일로 세므로 ask_usage가 장부 쪽을 빼고 셈
    t0 = time.time()
    try:
        card = make_card(tk, key, digest, pr, px, prev, meter, log)
        jsave(card_path(L, key, test), card)
        q = card['check']['quotes']
        log(f"  {key}: 사실 {q['n']} · 인용 {q['ok']}/{q['n']}(다시 {q['retried']}, 비움 {q['emptied']}) · 검사 {'통과' if card['check']['ok'] else '실패 ' + '; '.join(card['check']['errors'][:3])} · ${card['cost']['usd']:.3f} · {card['cost']['sec']}초")
        return card
    except SystemExit:
        raise
    except Exception as e:
        log(f'  {key}: 실패 {type(e).__name__} {str(e)[:200]}')
        return None
    finally:
        save_run(meter, tk, key, round(time.time() - t0, 1), test)


def quiet_now():
    """메우기를 시작하지 않는 때: 13~21시(게임 시간) · 05:40~09:05(아침 브리프 창)."""
    t = now()
    hm = t.hour * 60 + t.minute
    return 13 * 60 <= hm < 21 * 60 or 5 * 60 + 40 <= hm < 9 * 60 + 5


def drive_copy(L):
    if not shutil.which('rclone'):
        return 'rclone 없음'
    try:
        rs = subprocess.run(['rclone', 'listremotes'], capture_output=True, text=True, timeout=30).stdout.split()
    except Exception as e:
        return f'rclone 실패 {e}'
    if 'seoks-drive:' not in rs:
        return 'seoks-drive: 없음'
    r = subprocess.run(['rclone', 'copy', os.path.join(L, 'radar', 'cards_api', 'test'), f'seoks-drive:{DRIVE_TEST}', '--no-traverse', '-q'],
                       capture_output=True, text=True, timeout=600)
    return 'ok' if r.returncode == 0 else 'rclone 실패 ' + (r.stderr or '')[-160:]


def main():
    global AI
    split = AI == 'split' and os.environ.get('RADAR_OPUS') == 'api'
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--auto', action='store_true', help='새 콜(발표 14일 안·당일 보도자료) 카드')
    ap.add_argument('--backfill', type=int, default=0, help='메우기 N장(13~21시·05:40~09:05엔 시작 안 함)')
    ap.add_argument('--only', default='', help='티커[:FY분기] 쉼표 목록')
    ap.add_argument('--test', action='store_true', help='cards_api/test/에 씀(정식 카드와 섞지 않음)')
    ap.add_argument('--drive', action='store_true', help='시험 카드를 드라이브 api-test 폴더로')
    ap.add_argument('--check', action='store_true', help='할 일이 없으면 0으로 끝(skip_if) — API 안 부름')
    ap.add_argument('--status', default='', help='실행 요약 json을 쓸 곳(인용 없음)')
    ap.add_argument('--max', type=int, default=0, help='한 번에 N장만. 남았고 하나라도 됐으면 kick 파일을 고쳐 스스로 다시 줄을 섬')
    ap.add_argument('--new-from', default='', help='이 날짜(KST) 전에는 새 콜 카드를 만들지 않음(12/15 리허설 전 화면에 안 섞이게)')
    ap.add_argument('--backfill-from', default='', help='이 날짜(KST) 전에는 메우기를 하지 않음(리허설 통과 뒤 12/16부터)')
    a = ap.parse_args()
    L = a.ledger
    today = now().strftime('%Y-%m-%d')
    if a.new_from and today < a.new_from:
        a.auto = False
    if a.backfill_from and today < a.backfill_from:
        a.backfill = 0
    if CA.held('radar/api-card:backfill'):   # 예산판 lean — 지난 분기 메우기만 그 달 쉼(새 콜은 그대로)
        a.backfill = 0
    new = todo_new(L) if a.auto else []
    if a.check:
        sys.exit(0 if not new and not (a.backfill and not quiet_now() and todo_backfill(L, 1)) else 1)
    if not ASTRA and not CA._keys():
        print('ANTHROPIC_API_KEY 없음 — 서버 비밀값을 넣은 뒤 다시(카드 0장)')
        return
    keys = pick_only(L, a.only) if a.only else list(new)
    if a.backfill and not a.only:
        if quiet_now():
            print('메우기: 13~21시·05:40~09:05엔 시작하지 않음 — 다음 실행에')
        else:
            keys += [k for k in todo_backfill(L, a.backfill) if k not in keys]
    last = {d.get('key') for d in ((jl(a.status) or {}).get('cards') or []) if d.get('failed')} if a.status else set()
    keys.sort(key=lambda k: k in last)          # 지난번에 못 쓴 것은 맨 뒤로(같은 것에 막히지 않게)
    left = keys[a.max:] if a.max else []
    keys = keys[:a.max] if a.max else keys
    print(f'카드 할 일 {len(keys)}장(다음으로 {len(left)}장): {", ".join(keys[:12])}{" …" if len(keys) > 12 else ""}')
    done, stop = [], ''
    for k in keys:
        ok, why = budget_ok()
        if not ok:
            stop = why
            print('멈춤:', why)
            break
        if split:
            AI = 'split' if opus_turn(L) else 'astra'
        c = run_one(L, k, a.test, redo=bool(a.only) or k[11:] in SCOUTS)   # --only = 일부러 다시
        if c:
            done.append({'key': k, 'facts': c['check']['quotes']['n'], 'quotes_ok': c['check']['quotes']['ok'],
                         'retried': c['check']['quotes']['retried'], 'emptied': c['check']['quotes']['emptied'],
                         'check_ok': c['check']['ok'], 'errors': c['check']['errors'][:5], **{k_: c['cost'].get(k_) for k_ in ('calls', 'in', 'cache_read', 'out', 'astra_tokens', 'opus_tokens')}, 'usd': c['cost']['usd'], 'sec': c['cost']['sec']})
        else:
            done.append({'key': k, 'failed': True})
    st = {'at': now().isoformat(timespec='seconds'), 'mode': 'test' if a.test else ('only' if a.only else 'auto'), 'cards': done, 'stop': stop,
          'day_usd': spent(now().strftime('%Y-%m-%d')), 'month_usd': spent(now().strftime('%Y-%m'))}
    if a.test and a.drive:
        st['drive'] = drive_copy(L)
        print('드라이브:', st['drive'])
    ok = [d for d in done if not d.get('failed')]
    if ok:
        qn = sum(d['facts'] for d in ok)
        st['summary'] = {'cards': len(ok), 'quote_pass': round(sum(d['quotes_ok'] for d in ok) / qn, 3) if qn else None,
                         'usd_per_card': round(sum(d['usd'] for d in ok) / len(ok), 3), 'sec_per_card': round(sum(d['sec'] for d in ok) / len(ok), 1)}
        print('요약:', json.dumps(st['summary'], ensure_ascii=False))
    if a.status:
        jsave(a.status, st)
    if left and ok and not stop:                 # 큰 자리를 오래 쥐지 않게 끊고, 이어서는 줄 맨 뒤에서(12/29)
        with open(os.path.join(HUB, 'core', 'runner', 'kick', 'radar-api-card.txt'), 'a', encoding='utf-8') as f:
            f.write(f'{now().isoformat(timespec="minutes")} 이어서 {len(left)}장\n')


if __name__ == '__main__':
    main()
