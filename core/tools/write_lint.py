#!/usr/bin/env python3
"""글 금지어 검사 — core/WRITING.md 1-1절(만드는 쪽 개념어·id)·2절(AI 티 나는 문장)을 발행 전 화면 글에서 찾는다(토큰 0).
12/9 제미나이 기획 검토 5② 채택. 걸린 문단만 고치면 윤문 왕복이 줄어든다.

  python3 core/tools/write_lint.py <파일.json|.md|.html|.txt> …  [--json] [--warn-only]
      끝 코드: 고칠 것 0이면 0, 있으면 1(--warn-only면 늘 0)
  python3 core/tools/write_lint.py selftest
  import write_lint; r = write_lint.lint_doc(obj)   # {'fix': [..], 'warn': [..]} — 브리프 lock --pre가 부름(패치 core/b/results/20261210/patches/)

수준: 고칠 것(fix) = 1-1절 개념어·id 노출, 2절 부풀린 의의·마무리 상투구·빈 완충어·만드는 쪽 사정·번역투 핵심
      경고(warn)   = 70자 넘는 문장, 느낌표·이모지, 줄표 셋 이상, '~를 통해' 같은 흔한 번역투(문맥에 따라 괜찮을 때가 있음)
JSON은 글 칸만 본다 — 데이터 칸(id·seat·series·frame·hits·check·preds·url 등)은 건너뛴다(1-1절: id는 데이터 칸에만).
"""
import json
import os
import re
import sys

# (수준, 갈래, 정규식, 고치는 법)
RULES = [
    # 1-1 만드는 쪽 개념어
    ('fix', '개념어', r'점\s*[·ㆍ,/]\s*선\s*[·ㆍ,/]\s*면', "'점·선·면' — 뜻을 풀어 쓴다"),
    ('fix', '개념어', r'(면|선)\s*장부', "'면 장부·선 장부' — '지금 믿고 있는 판단과 근거'처럼 풀어 쓴다"),
    ('fix', '개념어', r'맞수\s*면|이번\s*주의\s*면|면\s*하나를|면을\s*(세우|고치|버리)', "'면' — 판단·해석 틀을 뜻으로 풀어 쓴다"),
    ('fix', '개념어', r'기대\s*깨짐(\s*줄)?|괴리\s*경보', "'기대 깨짐·괴리 경보' — '실적은 좋은데 주가가 먼저 빠진다'처럼"),
    ('fix', '개념어', r'결정판', "'결정판' — '이번 주 판단'처럼"),
    ('fix', '개념어', r'축\s*카드|논리\s*카드|소화\s*카드|근거\s*카드', "카드 이름 — 무엇을 보고 판단했는지로"),
    ('fix', '개념어', r'\bthread\b|\bhits?\b|실\(thread\)', "'thread·hits' — 데이터 칸 이름"),
    ('fix', 'id', r'\b[FL]-[a-z0-9][a-z0-9\-]{2,}\b|\bL-\d{3,}\b|\bP-(brief|seokonomy|bridge|paper)-\d{4}-\d{2}-\d{2}-\d+\b', 'id는 데이터 칸에만'),
    ('fix', 'id', r'(?<![A-Za-z0-9])B\d{1,2}(?![A-Za-z0-9%])(?=\s*(번|생각|가설|의|은|는|이|가|을|를|$|[·,.)]))', "'B3' 같은 생각 id — 그 생각을 한 문장으로"),
    # 2절 AI 티
    ('fix', '부풀린 의의', r'중요한\s*전환점|주목할\s*만한|새로운\s*국면|의미\s*있는\s*변화|시사하는\s*바가\s*크', '무엇이 얼마나 바뀌었는지 숫자로'),
    ('fix', '마무리 상투구', r'결론적으로|요약하면|요약하자면|귀추가\s*주목|지켜볼\s*필요가\s*있|주목해야\s*할\s*것', "지울 것 — 대신 '다음에 볼 것: ○○(날짜)'"),
    ('fix', '빈 완충어', r'일정\s*부분|할\s*수\s*있을\s*것으로\s*보인다|것으로\s*보여진다|로\s*판단되어진다', '근거가 있으면 단정, 없으면 추정 한 번'),
    ('fix', '피동', r'되어진다|되어졌다|되어지는|보여진다', '누가 무엇을 하는지 동사로'),
    ('fix', '번역투', r'에\s*있어서|라는\s*점에서|에\s*해당한다', "우리말 이음으로('그래서', '~해서')"),
    ('fix', '만드는 쪽 사정', r'코드가\s*(매일|자동으로)?\s*(잰|계산|채점|판정)|서버가\s*(매일|자동으로)?\s*(잰|계산)|[0-9]~[0-9]위는\s*펼쳐', '읽는 사람에게 필요한 말만'),
    ('warn', '번역투', r'를\s*통해|을\s*통해|로\s*인해|으로\s*인해', "흔한 번역투 — '그래서'·'~해서'로 바꿀 수 있으면"),
    ('warn', '빈 완충어', r'(?<![가-힣])다소(?![가-힣])|어느\s*정도', '근거가 있으면 단정'),
]
COMP = [(lv, kind, re.compile(rx), how) for lv, kind, rx, how in RULES]
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿]')
SKIP_KEYS = re.compile(r'^(id|ids|seat|seats|pid|ed|no|link|url|href|src|cards?|research|state|asof|edition|v|fallback|check|preds|thr|window|'
                       r'axis|axes|rank|conf|confidence|tok|series|frame|frames|hits|thread|threads|claim_key|key|kind|by|at|made|made_at|'
                       r'known_at|date|updated|basis|rule|ref|vs|op|value|measure|area|horizon|sym|syms|tags?|class|cls|style|img|icon|path|file)$')
SENT_MAX = 70
TOK = re.compile(r'⟦[^⟦⟧]*⟧')


def _sentences(t):
    t = TOK.sub('x' * 6, t)
    return [s.strip() for s in re.split(r'(?<=[.?!。])\s+|(?<=다\.)|\n+', t) if s and s.strip()]


try:      # 어색한 표현 규칙(core/polish/plain.json — 12/23 석스님). 못 읽어도 이 검사는 돈다
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'polish'))
    import plain as PLAIN
except Exception:  # noqa: BLE001
    PLAIN = None


def lint_text(t, where=''):
    """→ [{'level','kind','hit','how','where'}]"""
    out = []
    if not isinstance(t, str) or not t.strip():
        return out
    try:
        for r, w, _ in PLAIN.scan_text(t) if PLAIN else []:
            out.append({'level': 'fix' if r['lv'] == '막음' else 'warn', 'kind': '어색한 표현', 'hit': w, 'how': r['good'], 'where': where})
    except Exception:  # noqa: BLE001
        pass
    for lv, kind, rx, how in COMP:
        for m in rx.finditer(t):
            out.append({'level': lv, 'kind': kind, 'hit': m.group(0), 'how': how, 'where': where})
    for s in _sentences(t):
        if len(s) > SENT_MAX and not s.startswith(('http', '<')):
            out.append({'level': 'warn', 'kind': '긴 문장', 'hit': s[:40] + '…', 'how': f'{len(s)}자 — {SENT_MAX}자 넘으면 나눈다', 'where': where})
    if '!' in t.replace('!=', '') or EMOJI.search(t):
        out.append({'level': 'warn', 'kind': '꾸밈', 'hit': (EMOJI.search(t) or re.search('!', t)).group(0), 'how': '느낌표·이모지 빼기', 'where': where})
    if t.count('—') + t.count(' - ') >= 3:
        out.append({'level': 'warn', 'kind': '꾸밈', 'hit': '줄표 남발', 'how': '줄표는 한두 개만', 'where': where})
    return out


def walk(o, path=''):
    """(경로, 글) — 데이터 칸은 건너뜀"""
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            if SKIP_KEYS.match(str(k)):
                continue
            yield from walk(v, f'{path}.{k}' if path else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f'{path}[{i}]')


def lint_doc(obj):
    """JSON 객체(판) → {'fix': [...], 'warn': [...]}"""
    fix, warn = [], []
    for p, t in walk(obj):
        for r in lint_text(t, p):
            (fix if r['level'] == 'fix' else warn).append(r)
    return {'fix': fix, 'warn': _fold_long(warn)}


def _fold_long(warn):
    """긴 문장 경고는 한 줄로 묶는다(개수 + 가장 긴 곳) — 검사 기록이 경고로 덮이지 않게."""
    lng = [w for w in warn if w['kind'] == '긴 문장']
    if len(lng) <= 1:
        return warn
    top = max(lng, key=lambda w: int(re.match(r'\d+', w['how']).group(0)))
    rest = [w for w in warn if w['kind'] != '긴 문장']
    return rest + [{'level': 'warn', 'kind': '긴 문장', 'hit': f'{len(lng)}곳', 'how': f'{SENT_MAX}자 넘는 문장 {len(lng)}개 — 가장 긴 곳 {top["where"]}({top["how"].split(" ")[0]})',
                    'where': top['where']}]


def _plain(raw, ext):
    if ext in ('.html', '.htm'):
        raw = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', raw, flags=re.S | re.I)
        raw = re.sub(r'<!--.*?-->', ' ', raw, flags=re.S)
        raw = re.sub(r'<[^>]+>', '\n', raw)
    if ext == '.md':
        raw = re.sub(r'```.*?```', ' ', raw, flags=re.S)
        raw = re.sub(r'`[^`]*`', ' ', raw)
    return raw


def lint_file(path):
    ext = os.path.splitext(path)[1].lower()
    raw = open(path, encoding='utf-8').read()
    if ext == '.json':
        return lint_doc(json.loads(raw))
    fix, warn = [], []
    for i, ln in enumerate(_plain(raw, ext).splitlines(), 1):
        for r in lint_text(ln, f'{os.path.basename(path)}:{i}'):
            (fix if r['level'] == 'fix' else warn).append(r)
    return {'fix': fix, 'warn': warn}


def line(r):
    return f"글 기준({r['kind']}): '{r['hit']}' @ {r['where']} → {r['how']}"


def selftest():
    bad = {'front': {'summary': '면 F-ai-capex-cycle이 기본 시나리오 쪽으로 기울었다. 결론적으로 귀추가 주목된다.',
                     'meaning': {'line': '기대 깨짐 줄 발동 — 결정판에 올린다'},
                     'hot': [{'fact': '반도체 매출이 늘었다(12/10 발표).', 'id': 'F-ai-capex-cycle', 'hits': [{'to': 'ai.capex4'}]}]},
           'brief': {'regime': {'frame': 'F-ai-capex-cycle', 'why': 'B3 생각이 흔들린다. 수요 둔화를 통해 일정 부분 영향이 있을 수 있을 것으로 보인다!'}}}
    r = lint_doc(bad)
    kinds = {x['kind'] for x in r['fix']}
    assert {'개념어', 'id', '마무리 상투구', '빈 완충어'} <= kinds, r['fix']
    assert not any(x['where'].startswith(('front.hot[0].id', 'brief.regime.frame')) for x in r['fix']), '데이터 칸은 건너뛰어야'
    assert any(x['kind'] == '꾸밈' for x in r['warn']) and any(x['kind'] == '번역투' for x in r['warn'])
    good = {'front': {'summary': '빅테크가 설비투자를 계속 늘릴 거라는 판단은 이번 주 더 단단해졌다.',
                      'meaning': {'line': '마이크로소프트가 내년 투자를 줄이지 않겠다고 했다(12/10 콜). 다음에 볼 것: 12/17 MU 가이던스.'}}}
    g = lint_doc(good)
    assert g['fix'] == [], g
    # 오탐 막기: '하면'·'측면'·'B2B'·'P-'가 아닌 낱말
    assert lint_text('수요가 늘면 측면 지원이 되고 B2B 매출이 는다', 'x') == [] or all(x['level'] == 'warn' for x in lint_text('수요가 늘면 측면 지원이 되고 B2B 매출이 는다', 'x'))
    print('write_lint selftest 통과')


def main():
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        return selftest()
    files = [x for x in a if not x.startswith('--')]
    if not files:
        print(__doc__)
        return 0
    nfix = 0
    allr = {}
    for f in files:
        r = lint_file(f)
        allr[f] = r
        nfix += len(r['fix'])
        if '--json' not in a:
            for x in r['fix']:
                print('고칠 것 ·', line(x))
            for x in r['warn']:
                print('경고 ·', line(x))
    if '--json' in a:
        print(json.dumps(allr, ensure_ascii=False, indent=1))
    else:
        print(f'글 기준 검사: 파일 {len(files)} · 고칠 것 {nfix} · 경고 {sum(len(r["warn"]) for r in allr.values())}')
    return 0 if (nfix == 0 or '--warn-only' in a) else 1


if __name__ == '__main__':
    sys.exit(main() or 0)
