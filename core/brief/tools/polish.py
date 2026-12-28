#!/usr/bin/env python3
"""석스 브리프 윤문 — 내용은 클로드, 표현 검토는 제미나이, 최종 반영은 클로드 (2026-12-08 석스님).

석스님 12/8 16:52 "브리프 글 쓸 때 윤문은 gemini한테 맡겨봐 … 내용은 클로드가 쓰지만 윤문.. 즉 표현은 제미나이가 한번 검토하게
하고 검토의견 반영해서 최종 글 작성하자", 16:53 "표현이 뭘 전달하고자 하는지 좀 애매하고 잘 안 읽혀 … 쉽게 읽히면서도 의미 전달이
잘 될 수 있도록".

흐름(RUN-front 5-1절 · RUN-judge 2-1절):
  1) req    글 칸을 뽑아 일감 통로(core/agents/tasks/req/<id>.json, rules:"polish")에 올림 → 서버 agent-tasks가 제미나이(agy CLI 먼저)로 돌림
  2) wait   결과(out/<id>.gemini.json)가 올 때까지 git pull로 기다림 — 기한 넘으면 끝 코드 3(제미나이 없이 클로드가 같은 기준으로 스스로 다듬음)
  3) show   제안을 짧게 펼쳐 봄(클로드가 하나씩 판정)
  4) apply  클로드가 쓴 판정 파일(decisions)을 원고에 반영 — 토큰·숫자가 한 글자라도 달라지면 그 칸은 막고 원문 유지

    python3 core/brief/tools/polish.py req   --id 20261209-gem-polish-front --src D/hot-1.json D/hot-2.json … D/street.json [--due 07:56]
    python3 core/brief/tools/polish.py req   --id 20261209-gem-polish-judge --src H/front.json H/brief.json --only summary,meaning,cal_look,desk_reads,regime,signals,noise,ifthen
    python3 core/brief/tools/polish.py wait  --id … [--until 07:56]     (빼면 req의 기한 — rules_by_date.json polish_due 07:56)
    python3 core/brief/tools/polish.py show  --id …
    python3 core/brief/tools/polish.py apply --id … --decisions D/polish-front-decisions.json [--dry]
    python3 core/brief/tools/polish.py items --src …      (뽑힐 글 칸만 보기)
    python3 core/brief/tools/polish.py tone  --src …      (12/22 말투 점검 — 어색한 말 횟수, 알림뿐)
    python3 core/brief/tools/polish.py finish --draft D --out H --date <판> [--rehearsal] [--out-root <임시 뿌리> — 리허설]
        (결정 7번 — 윤문 적용(자동·직접 모두) 뒤 반드시: 재조립 → select check → numfill lint → checks layout2 → lock --pre,
         끝에 검사본 지문(fp)을 찍는다. 08:20 잠금이 이 지문과 잠금 대상 지문을 대조해 check 결과 fp_match에 남김)

판정 파일 모양: [{"path": "hot-3.meaning", "verdict": "accept|adapt|reject", "final": "최종 문장(accept·adapt)", "note": "짧은 까닭"}]
  묵은 날짜 안내("자료는 12/21까지다")를 지우는 칸은 "drop_date": true를 붙인다. 날짜가 줄어드는 것만 허용하고, 다른 숫자가 바뀌거나 새 날짜가 생기면 그대로 막는다.
  path는 req가 매긴 것 그대로(<파일 이름>.<칸>.<번호>…). final을 비우면 제미나이 제안(after)을 그대로 쓴다.
기록: core/brief/polish/<id>.json (제안·판정·막힌 칸 — 주간 효율화 보고에 수용률을 씀). 표준 라이브러리만.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
LOG = os.path.join(ROOT, 'core', 'brief', 'polish')
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]

# 글로 다듬을 칸(끝 열쇠) — 그 밖(출처·id·계열·라벨·숫자 칸)은 건드리지 않는다
ALLOW = {'title', 'fact', 'meaning', 'line', 'why', 'ai', 'semi', 'cyber', 'text', 'link', 'wrong_if', 'would_show',
         'q', 'claim', 'known', 'unknown', 'verdict', 'summary', 'what', 'if', 'then'}
DICT_VALUES = {'cal_look', 'reads', 'desk_reads'}          # 값이 한 줄 글인 사전
SKIP = {'src', 'street', 'preds', 'pred', 'seats', 'split', 'review', 'nums', 'checks', 'revisions', 'cards', 'members',
        'exposure', 'numrow', 'research', 'locked_seat', 'base', 'check', 'ref'}
# 12/22 석스님 "말투가 너무 구린데" — 화면에 먼저 보이는 격자(grid)·짧은 상세(short)도 윤문한다. 글자 상한은 cap_over가 막는다.
SHORT_KEYS = {'title', 'one', 'core', 't'}
CAPS = {'grid.title': 30, 'grid.one': 130, 'short.core': 90, 'short.lines': 150, 'short.caution': 120, 'short.next': 150}   # checks.GRID_MAX·SHORT_MAX와 같은 값
TOK = re.compile(r'⟦[^⟧]*⟧|\{\{n\d+\}\}')
NUM = re.compile(r'[-+−]?\d+(?:[.,]\d+)*')  # 부호까지(등락 방향이 바뀌면 막음 — 제미나이 검토 12/8)
_MD = r'(?:0?[1-9]|1[0-2])', r'(?:0?[1-9]|[12]\d|3[01])'
DATE = re.compile(rf'(?<![\d/.\-])(?:20\d\d-{_MD[0]}-{_MD[1]}|{_MD[0]}/{_MD[1]})(?![\d/%]|[.\-]\d)|(?<!\d)(?:20\d\d년 ?)?{_MD[0]}월 ?{_MD[1]}일')  # drop_date가 뺄 수 있는 날짜

GUIDE = """너는 한국어 경제 아침 신문의 윤문 기자다. 아래는 오늘 아침 '석스 브리프'(미국 증시 아침 신문)에 실릴 글이다.
내용·판단은 다른 기자가 이미 정했다. 너는 **말투와 표현만** 고친다. 단어 몇 개를 바꾸는 일이 아니라, 사람이 쓴 신문 기사처럼 읽히게 문장을 다시 쓰는 일이다.

독자: 미국 주식에 투자하는 고등학교 교사. 출근길에 한 번 읽고 바로 이해해야 한다.
편집국장 지적(12/22): "브리프의 말투가 너무 구리다." → 아래 기준은 그 지적을 받고 새로 정했다.

갈래(core/polish/STYLE.md)
- summary·meaning·regime은 **총평**이다. 경제지 사설처럼 논설위원 한 사람이 이름을 걸고 쓴 의견으로 읽혀야 한다. 한 가지 논지가 처음부터 끝까지 이어지게 문장을 잇고, 여러 의견을 늘어놓은 요약처럼 읽히면 이음을 고친다. 원문에 없는 주장·단정은 더하지 않는다.
- 나머지는 경제지 **기사체**다. 첫 문장에 누가 무엇을 했고 얼마나 움직였는지, 이유는 '~에 힘입어', '~면서', '~한 영향이다'로 잇는다.

고치는 기준
1. 무슨 일이 있었나 → 숫자 → 그래서 무슨 뜻인가 순서로, 회사·사람·기관을 주어로 쓴다. 금리·돈·시장 같은 말을 사람처럼 움직이게 하지 않는다('금리가 반등을 돕지 않았다', '돈이 종목을 가린다', '길을 좁힌다').
2. 시장에서 늘 쓰는 말을 쓴다. 이유(까닭 ✗), 가격(토큰 값 ✗), 비중(몫 ✗), 상승·하락(오름·내림 ✗), 고점(꼭대기 ✗), 반등했다(되올랐다 ✗), 가능성(공산 ✗), 의심·문제(물음 ✗).
3. 이어지는 내용은 이어서 쓴다. 짧은 문장을 셋 넘게 연달아 끊지 않는다. 100자 안에서 술술 읽히면 한 문장으로 두고, 두 번 읽어야 하면 나눈다.
4. 비유는 뜻을 곧장 말하는 문장으로 바꾼다('닫힌 문에 자물쇠를 하나 더 단 셈이다' → '이미 팔지 않는 칩의 수출을 법으로 한 번 더 막는 셈이다').
5. 글쓴이 자기 이야기를 뺀다('이 해석은 틀린다', '이번 자료에 없다'). 틀릴 조건은 앞일이면 '○○이면 이 전망은 빗나간다', 지금 상황을 읽은 것이면 '○○이면 중립 전망과 맞지 않는다'처럼 무엇이 틀리는지 이름을 대고, 기사마다 다르게 잇는다. 확인하지 못한 것은 '아직 확인되지 않았다'로 쓴다.
6. 기사마다 같은 틀을 되풀이하지 않는다('반대로 볼 근거도 있다', '두 경우에 틀린다. 첫째 … 둘째 …', '~라는 뜻이다', '~하는 쪽이다').
7. 제목(path가 .title로 끝남)과 짧은 글(grid·short)은 화면에 가장 먼저 보인다. 제목만 읽어도 무슨 일인지 알게 쓴다. 글자 상한은 grid.title 30·grid.one 130·short.core 90·short.lines 150·short.caution 120·short.next 150자(자리표 하나는 6자로 셈), 그 밖의 제목은 25~40자.
8. 번역투('~에 있어서', '~를 통해', '~라는 점에서'), 부풀린 의의, 마무리 상투구, 빈 완충어('다소', '어느 정도')를 없앤다(core/WRITING.md 2절).
9. 등락 자리표에는 부호(-2.4%)까지 들어간다. '⟦…⟧ 움직였다', '⟦…⟧ 조정했다', '등락률은 ⟦…⟧였다'로 쓰지 말고, 방향은 동사로 쓰고 자리표는 괄호에 넣는다('12/22에는 다시 내렸다(⟦…⟧)', '매출 추정치도 낮췄다(⟦…⟧)'). 원문과 이웃 문장에서 방향을 알 수 없으면 그대로 둔다.

견본(전 → 후)
- 회사채 시장이 반등을 믿지 않는다는 어제 근거는 거둔다. 금리는 이번 반등을 돕지 않았다. → 이번 반등의 가장 큰 부담은 다시 오른 장기 금리다.
- 토큰 값은 11월 저점에서 약 ⟦…⟧ 되올랐다. 쓰는 돈과 받는 값이 함께 돌아섰다. → 토큰 가격은 11월 저점에서 약 ⟦…⟧ 반등했다. 기업 지출과 토큰 가격이 함께 오르기 시작했다.

절대 지킬 것
- 사실·숫자·날짜·회사 이름·출처·조건·주장의 방향과 세기(단정/가설)를 바꾸지 않는다. 원문에 없는 정보·예시·숫자를 더하지 않고, 있던 단서와 예외를 빼지 않는다.
- 지난 판과 달라진 사실·판단은 빼지 않는다. 다만 글쓴이가 자기 글을 고친다고 말하지 않고 바뀐 내용을 기사 문장으로 바로 쓴다. '이 판단은 바로잡는다', '어제 이 지면은', '어제 2위 기사의 설명을 거둔다'는 쓰지 않는다(12/27 석스님 "이런 표현 너무 거슬리고"). 예: '결정 기한도 어제 쓴 1/3이 아니라 1/1로 바로잡는다' → '결정 기한은 당초 알려진 1/3이 아니라 1/1이다'.
- 100자가 넘는 문장은 나눈다(자리표 하나는 6자).
- **한 번 읽고 결론을 안다**(12/27 석스님 "이 결론이 뭔 의미지? 몇번 읽어도 모르겠음", "글만 보면 이해가 되야지 뭘 풀어서 얘기해"). 제목과 결론을 앞뒤 글 없이 한 번만 읽고, 누가 무엇을 하는지, 그래서 좋은지 나쁜지, 다음에 무엇을 볼지가 바로 떠오르지 않으면 그 문장을 다시 쓴다. 풀이를 덧붙이지 않는다: '계약 파기 가격과는 격차가 크며 납기가 연기될 위험이 있다' → '가격이 고객이 계약을 파기할 만큼 내리지는 않았다. 다만 고객이 제품을 늦게 받겠다고 하면 메모리 회사의 매출이 먼저 줄어든다'.
- **문어체로 쓴다**(12/27 석스님 "법이 될 가능성이 크다..라는 표현 이상함.. 문어체로 써야지"). 말하듯 쓴 곳을 고친다: '법이 될' → '법률로 확정될', '허가가 끝난다' → '허가가 만료된다', '적다는 게' → '적다는 점이', '낮아졌는데도' → '낮아졌으나', '좀 더' → '조금 더', '못 갚는' → '상환하지 못하는'. 문장 끝은 '~다'. 다만 '하향 조정', '~로 인해', '여부' 같은 보고서 말로 바꾸지 않는다(STYLE.md 2-1절).
- ⟦…⟧ 와 {{n숫자}} 는 숫자가 들어갈 자리표다. 글자 하나 바꾸지 말고 그대로 옮긴다(문장 안 위치는 옮겨도 되지만, 지우거나 새로 만들거나 두 번 쓰지 않는다).
- 원문에 있는 숫자(날짜·연도·'10년물' 같은)도 개수까지 그대로 둔다. 새 숫자를 쓰지 않는다.
- 문단 수와 순서(빈 줄로 나뉜 것), 글의 길이는 지킨다.
- 총평 마지막 문단이 '내일 갈림길'로 시작하면 그 첫머리는 그대로 둔다(화면이 그 말로 문단을 가른다).
- 사라·팔라·비중 같은 행동 권유를 넣지 않는다. 한다체 유지.
- 이미 잘 읽히는 칸은 고치지 않는다(items에 넣지 않음). 고칠 때는 칸 전체를 다시 써서 after에 넣는다.

출력: JSON 하나만.
{"overall": "글 전체 말투에 대한 총평 2~3문장(가장 자주 보인 문제)",
 "items": [{"path": "받은 path 그대로", "after": "고친 칸 전체", "why": "무엇을 왜 고쳤나 한 줄", "level": "must|nice"}]}
must = 안 고치면 어색하거나 잘못 읽힘, nice = 더 매끄러워짐.

다듬을 문장(path → 원문):
"""


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def args_after(name):
    if name not in A:
        return []
    out = []
    for x in A[A.index(name) + 1:]:
        if x.startswith('--'):
            break
        out.append(x)
    return out


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def now():
    return dt.datetime.now(KST)


def key_of(path):
    return os.path.splitext(os.path.basename(path))[0]


PARTS = {}  # 문자열 path → 실제 칸 열쇠 배열(열쇠에 점이 든 'BRK.B' 같은 경우를 위해 — 제미나이 검토 12/8)


def cap_over(path, text):
    """격자·짧은 상세의 글자 상한을 넘나 → 까닭 또는 ''. 자리표 하나는 6자로 센다(checks._len과 같게)."""
    m = re.search(r'\.(grid|short)\.([a-z]+)', path or '')
    mx = CAPS.get(f'{m.group(1)}.{m.group(2)}') if m else None
    n = len(TOK.sub('0' * 6, text))
    return f'글자 상한 넘음 {n} > {mx}' if mx and n > mx else ''


def walk(node, path, out, parent=None, parts=()):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in SKIP:
                continue
            if k in DICT_VALUES and isinstance(v, dict):
                for kk, vv in v.items():
                    if isinstance(vv, str) and vv.strip():
                        PARTS[f'{path}.{k}.{kk}'] = list(parts) + [k, kk]
                        out.append((f'{path}.{k}.{kk}', vv))
                    elif isinstance(vv, dict):          # 12/22 새 첫 장: {when, what, text, branch:[{if,then}]} — 글 칸만
                        walk({x: vv[x] for x in ('text', 'branch') if x in vv}, f'{path}.{k}.{kk}', out, kk, tuple(parts) + (k, kk))
                continue
            if k == 'keys' and parent == 'meaning' and isinstance(v, list):   # 12/22 총평 핵심 셋 [{h,t}]
                for i, o in enumerate(v):
                    for x in ('h', 't'):
                        if isinstance(o, dict) and isinstance(o.get(x), str) and o[x].strip():
                            PARTS[f'{path}.{k}.{i}.{x}'] = list(parts) + [k, i, x]
                            out.append((f'{path}.{k}.{i}.{x}', o[x]))
                continue
            walk(v, f'{path}.{k}', out, k, tuple(parts) + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, f'{path}.{i}', out, parent, tuple(parts) + (i,))
    elif isinstance(node, str) and node.strip() and (parent in SHORT_KEYS if {'grid', 'short'} & set(parts) else parent in ALLOW):
        PARTS[path] = list(parts)
        out.append((path, node))


def items_of(srcs):
    """[(path, text)] — path 맨 앞은 파일 이름(확장자 뺌)."""
    out, seen = [], set()
    for p in srcs:
        doc = jload(p)
        if doc is None:
            raise SystemExit(f'읽기 실패: {p} — 일감을 만들지 않는다')
        if key_of(p) in seen:
            raise SystemExit(f'같은 파일 이름 두 개: {key_of(p)} — 한 번에 하나만(다른 폴더면 따로 req)')
        seen.add(key_of(p))
        walk(doc, key_of(p), out)
    return out


def get_at(doc, parts):
    for x in parts:
        doc = doc[int(x)] if isinstance(doc, list) else doc[x]
    return doc


def set_at(doc, parts, val):
    for x in parts[:-1]:
        doc = doc[int(x)] if isinstance(doc, list) else doc[x]
    last = parts[-1]
    if isinstance(doc, list):
        doc[int(last)] = val
    else:
        doc[last] = val


def guard(before, after, drop_date=False):
    """토큰·숫자가 그대로인가 → (ok, 까닭). drop_date면 날짜가 줄어드는 것만 봐준다."""
    if Counter(TOK.findall(before)) != Counter(TOK.findall(after)):
        return False, '자리표(⟦⟧·{{n}}) 달라짐'
    before, after_n = TOK.sub(' ', before), TOK.sub(' ', after)
    if drop_date:
        if Counter(DATE.findall(after_n)) - Counter(DATE.findall(before)):
            return False, '없던 날짜가 생김'
        before, after_n = DATE.sub(' ', before), DATE.sub(' ', after_n)
    nb, na = Counter(NUM.findall(before)), Counter(NUM.findall(after_n))
    if nb != na:
        return False, '숫자 달라짐'
    if not after.strip():
        return False, '빈 문장'
    return True, ''


def cmd_items():
    for p, t in items_of(args_after('--src')):
        print(f'{p}\t{len(t)}자\t{t[:60]}')
    return 0


def due_default():
    """윤문 요청 기한 = 기다림 끝(결정 7번) — rules_by_date.json polish_due(07:56). 못 읽으면 07:56."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import edrules
        return str(edrules.get('polish_due', now().date().isoformat(), '07:56'))
    except Exception:  # noqa: BLE001
        return '07:56'


def cmd_req():
    rid, srcs = arg('--id'), args_after('--src')
    if not rid or not srcs:
        print('--id 와 --src 가 필요'); return 1
    its = items_of(srcs)
    only = [x for x in (arg('--only') or '').split(',') if x]
    if only:  # 칸 이름 앞부분으로 거름(예 meaning,summary,regime,signals) — 파일 이름 뒤 첫 칸 기준
        its = [(p, t) for p, t in its if p.split('.', 1)[-1].split('.')[0] in only]
    if not its:
        print('다듬을 글 칸 없음'); return 1
    body = '\n'.join(json.dumps({'path': p, 'text': t}, ensure_ascii=False) for p, t in its)
    if len(body) > 45000:
        print(f'경고: {len(body)}자 — 길어서 제미나이가 시간 안에 못 끝낼 수 있음(--only로 나눠 보내기 권함)')
    req = {'id': rid, 'to': 'gemini', 'rules': 'polish', 'want': 'json', 'timeout_min': int(arg('--timeout', '12')), 'api_fallback': False,
           'title': f'석스 브리프 윤문 검토 {rid}', 'use': '석스 브리프 표현 검토(내용은 클로드, 최종 반영도 클로드)',
           'prompt': GUIDE + body,
           'src': [os.path.relpath(os.path.abspath(p), ROOT) for p in srcs], 'n_items': len(its),
           'due': _due(), 'made': now().isoformat(timespec='minutes')}
    rp = os.path.join(REQ, f'{rid}.json')
    jsave(rp, req)
    jsave(os.path.join(LOG, f'{rid}.json'), {'id': rid, 'made': req['made'], 'src': req['src'],
                                            'items': [{'path': p, 'parts': PARTS.get(p), 'before': t} for p, t in its]})
    print(f'일감 {os.path.relpath(rp, ROOT)} · 글 칸 {len(its)} · {sum(len(t) for _, t in its)}자 — 커밋·푸시하면 서버 agent-tasks가 1~2분 안에 돎')
    return 0


def _due():
    d, cap = arg('--due'), due_default()
    if d and d > cap:   # 요청 기한이 기다림 끝보다 늦으면 늦은 제안을 버리게 됨(07:58 ↔ 07:56) — 하나로
        print(f'--due {d} → {cap}(윤문 기한 통일, rules_by_date.json polish_due)')
        return cap
    return d or cap


def result_path(rid):
    return os.path.join(OUT, f'{rid}.gemini.json')


def cmd_wait():
    rid = arg('--id')
    until = arg('--until') or (jload(os.path.join(REQ, f'{rid}.json'), {}) or {}).get('due') or due_default()
    end = None
    if until:
        h, m = map(int, until.split(':'))
        end = now().replace(hour=h, minute=m, second=0, microsecond=0)
        if end < now() - dt.timedelta(hours=12):
            end += dt.timedelta(days=1)
    while True:
        g = subprocess.run(['git', '-C', ROOT, 'pull', '-q', '--rebase', '--autostash'], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if g.returncode:
            print('git pull 실패:', (g.stderr or '').strip()[-200:])
            subprocess.run(['git', '-C', ROOT, 'rebase', '--abort'], capture_output=True)
        if os.path.exists(result_path(rid)):
            print(f'제미나이 결과 옴: {os.path.relpath(result_path(rid), ROOT)}')
            return 0
        err = os.path.join(OUT, f'{rid}.gemini.err.json')
        if os.path.exists(err) and (jload(err, {}) or {}).get('tries', 0) >= 2:
            print('제미나이 두 번 실패 — 클로드가 같은 기준(polish.py GUIDE)으로 스스로 다듬고 넘어간다'); return 3
        if end is None or now() >= end:
            print('기한까지 결과 없음 — 클로드가 같은 기준(polish.py GUIDE)으로 스스로 다듬고 넘어간다'); return 3
        time.sleep(30)


def suggestions(rid):
    r = jload(result_path(rid)) or {}
    res = r.get('result') if isinstance(r.get('result'), dict) else r
    return (res or {}).get('overall', ''), [x for x in (res or {}).get('items', []) if isinstance(x, dict) and x.get('path')], r


def cmd_show():
    rid = arg('--id')
    log = jload(os.path.join(LOG, f'{rid}.json'), {}) or {}
    before = {x['path']: x['before'] for x in log.get('items', [])}
    overall, its, meta = suggestions(rid)
    if not its and not overall:
        print('결과 없음'); return 1
    print(f'[총평] {overall}  (route {meta.get("route")}, 모델 {meta.get("model")})')
    for x in its:
        b = before.get(x['path'])
        after = x.get('after') if isinstance(x.get('after'), str) else ''
        ok, why = guard(b, after) if b is not None else (False, '원문에 없는 path — 받지 말 것')
        b = b if b is not None else '(원문 못 찾음)'
        print(f'\n■ {x["path"]} [{x.get("level", "")}]' + ('' if ok else f'  ⚠ {why} — 받으면 막힘'))
        print(f'  전: {b}')
        print(f'  후: {x.get("after", "")}')
        print(f'  까닭: {x.get("why", "")}')
    return 0


def cmd_apply():
    rid, dp = arg('--id'), arg('--decisions')
    log_p = os.path.join(LOG, f'{rid}.json')
    log = jload(log_p, {}) or {}
    srcs = [os.path.join(ROOT, s) for s in log.get('src', [])]
    docs = {key_of(p): (p, jload(p)) for p in srcs}
    _, its, meta = suggestions(rid)
    sugg = {x['path']: x for x in its}
    if dp:
        try:
            decs = json.load(open(dp, encoding='utf-8'))
        except Exception as e:  # noqa: BLE001
            print(f'판정 파일을 못 읽음({dp}): {type(e).__name__} — 아무것도 바꾸지 않음'); return 1
    else:
        decs = []
    parts_of = {x['path']: x.get('parts') for x in log.get('items', []) if isinstance(x, dict)}
    dirty = set()
    if not decs and '--accept-all' in A:
        decs = [{'path': p, 'verdict': 'accept'} for p in sugg]
    done, blocked = [], []
    for d in decs:
        path, verdict = d.get('path'), d.get('verdict')
        if verdict not in ('accept', 'adapt', 'reject', 'self'):
            blocked.append({'path': path, 'why': f'verdict 모름: {verdict}'}); continue
        if verdict == 'reject':
            done.append({'path': path, 'verdict': 'reject', 'note': d.get('note', '')}); continue
        if not isinstance(path, str) or '.' not in path:
            blocked.append({'path': path, 'why': 'path 형식 틀림'}); continue
        key = path.split('.', 1)[0]
        parts = parts_of.get(path) or path.split('.')[1:]
        if key not in docs or docs[key][1] is None:
            blocked.append({'path': path, 'why': '원고 파일 없음'}); continue
        try:
            cur = get_at(docs[key][1], parts)
        except Exception:  # noqa: BLE001
            blocked.append({'path': path, 'why': '칸 못 찾음'}); continue
        if verdict in ('adapt', 'self') and not d.get('final'):
            blocked.append({'path': path, 'why': f'{verdict}인데 final 없음'}); continue
        final = d.get('final') or (sugg.get(path) or {}).get('after') or ''
        if not isinstance(cur, str) or not isinstance(final, str):
            blocked.append({'path': path, 'why': '글 칸이 아님'}); continue
        ok, why = guard(cur, final, d.get('drop_date') is True)
        if ok and cap_over(path, final):
            ok, why = False, cap_over(path, final)
        if ok and cur.count('\n\n') != final.count('\n\n'):
            ok, why = False, '문단 수 달라짐(short.ref가 문단 번호를 가리킴)'
        if not ok:
            blocked.append({'path': path, 'why': why}); continue
        set_at(docs[key][1], parts, final)
        dirty.add(key)
        done.append({'path': path, 'verdict': verdict, 'before': cur, 'final': final, 'note': d.get('note', ''),
                     **({'drop_date': True} if d.get('drop_date') is True else {})})
    if '--dry' not in A:
        for key in dirty:
            jsave(docs[key][0], docs[key][1])
    n = Counter(x['verdict'] for x in done)
    log.update({'applied': now().isoformat(timespec='minutes'), 'route': meta.get('route'), 'model': meta.get('model'),
                'suggested': len(sugg), 'decisions': done, 'blocked': blocked,
                'rate': {'accept': n['accept'], 'adapt': n['adapt'], 'reject': n['reject'], 'self': n['self']}})
    if '--dry' not in A:
        jsave(log_p, log)
    print(f'반영 — 받음 {n["accept"]} · 고쳐 받음 {n["adapt"]} · 버림 {n["reject"]} · 클로드 자체 {n["self"]} · 막힘 {len(blocked)}'
          + (' (시험 — 쓰지 않음)' if '--dry' in A else ''))
    for b in blocked:
        print(f'  막힘 {b["path"]}: {b["why"]}')
    return 0


def cmd_tone():
    """말투 점검(12/22 석스님) — style.json tone 목록의 말이 몇 번 나오나. 알림뿐이고 발행을 막지 않는다(끝 코드 늘 0)."""
    tone = (jload(os.path.join(ROOT, 'core', 'brief', 'style.json'), {}) or {}).get('tone') or []
    its = items_of(args_after('--src'))
    total = 0
    for t in tone:
        rx = re.compile(t['rx'])
        hits = [(p, m.group(0)) for p, x in its for m in rx.finditer(x)]
        if len(hits) > t.get('max', 0):
            total += len(hits)
            print(f'· {hits[0][1]} {len(hits)}번 → {t["say"]}  ({", ".join(sorted({p for p, _ in hits})[:6])})')
    print(f'말투 점검: 글 칸 {len(its)} · 고쳐 볼 곳 {total}')
    return 0


def cmd_finish():
    """윤문 뒤 끝 순서(결정 7번): assemble → select check → numfill lint → checks layout2 → lock --pre. 하나가 실패해도 끝까지 돌리고 모아 알림."""
    D, H, ed = arg('--draft'), arg('--out'), arg('--date')
    if not (D and H and ed):
        print('--draft D --out H --date <판> 필요'); return 1
    T = os.path.dirname(os.path.abspath(__file__))
    py = sys.executable
    reh = '--rehearsal' in A
    steps = [('재조립', [py, os.path.join(T, 'brief_select.py'), 'assemble', '--draft', D, '--out', H]),
             ('select check', [py, os.path.join(T, 'brief_select.py'), 'check', H]),
             ('numfill lint', [py, os.path.join(T, 'numfill.py'), 'lint', H]),
             ('layout2', [py, os.path.join(T, 'checks.py'), 'layout2', H, '--ed', ed]),
             ('lock --pre', [py, os.path.join(T, 'lock.py'), '--pre'] + (['--src', os.path.dirname(os.path.abspath(H))] if reh else ['--date', ed])
              + (['--src', os.path.dirname(os.path.abspath(H)), '--out', arg('--out-root')] if arg('--out-root') and not reh else []))]   # --out-root: 리허설(실전 check 폴더를 안 건드림)
    bad = []
    for name, cmd in steps:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        tail = ((r.stdout or '') + (r.stderr or '')).strip().splitlines()[-3:]
        print(f"{'✓' if r.returncode == 0 else '✗'} {name} (끝 코드 {r.returncode})" + ''.join(f'\n    {t[:200]}' for t in tail))
        if r.returncode:
            bad.append(name)
            if name == '재조립':
                break
    base = os.path.abspath(arg('--out-root')) if arg('--out-root') else ROOT
    ck = os.path.join(ROOT, 'core', 'brief', 'rehearsal', ed, 'check', f'{ed}.json') if reh else os.path.join(base, 'core', 'brief', 'check', f'{ed}.json')
    fp = (jload(ck, {}) or {}).get('fp')
    print(f"검사본 지문 {fp or '없음'} — 잠금(08:20)이 같은 지문인지 대조(check 결과 fp_match). 고친 뒤에는 finish를 다시")
    return 1 if bad else 0


def main():
    for c, fn in (('req', cmd_req), ('wait', cmd_wait), ('show', cmd_show), ('apply', cmd_apply), ('items', cmd_items), ('tone', cmd_tone), ('finish', cmd_finish)):
        if A and A[0] == c:
            return fn()
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
