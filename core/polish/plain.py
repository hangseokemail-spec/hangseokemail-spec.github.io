#!/usr/bin/env python3
"""어색한 표현 검사 — 고쳐 온 문장에서 뽑은 규칙(core/polish/plain.json)에 걸린 문장을 보여 준다. 고치는 것은 그 글을 쓴 모델이다.

  python3 core/polish/plain.py <글 파일 .txt·.md·.json·.html·.js·.py …>   걸린 문장과 바꿀 말. '막음'이 하나라도 있으면 끝 코드 1
  python3 core/polish/plain.py --count <파일 …>                            개수만(한글 1만 자당)
  python3 core/polish/plain.py --warn-only <파일 …>                        늘 끝 코드 0(발행을 막으면 안 되는 자리)
  python3 core/polish/plain.py --diff [가지]                               올리기 전 검사: 새로 더한 줄만(기본 origin/main과 비교)
  python3 core/polish/plain.py --guide                                     글 쓰는 지시문에 붙이는 짧은 기준(좋은 예·나쁜 예)
  python3 core/polish/plain.py --table                                     규칙 전체 표

두 단계다. '막음'은 증권사 리포트 같은 사람 글에 거의 없는 말이라 고친다. '표시'는 문맥에 따라 맞을 때가 있으니 보고 정한다.
큰따옴표 안 인용은 보지 않는다. 표준 라이브러리만. 전체 설명 core/polish/README.md.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
QUOTE = re.compile(r'“[^”\n]{12,}”|"[^"\n가-힣]{12,}"|「[^」\n]{12,}」')
SKIP_KEY = re.compile(r'^(id|ids|url|href|src|quote|orig|raw|file|path|key|sym|ticker|class|cls|en|text_en|source|rx)$')
# 글을 쓰라는 지시문은 '까닭 ✗'처럼 나쁜 예를 일부러 적는다
EXAMPLE = re.compile(r'✗|→|대신|쓰지 않|금지|나쁜 예')


def load():
    rows = json.load(open(os.path.join(HERE, 'plain.json'), encoding='utf-8'))['rows']
    auto = os.path.join(HERE, 'plain_auto.json')      # 자동으로 늘어난 규칙(learn.py) — 깨져도 본 규칙은 돈다
    if os.path.exists(auto):
        try:
            rows = rows + json.load(open(auto, encoding='utf-8'))['rows']
        except (ValueError, KeyError):
            pass
    out = []
    for r in rows:
        try:
            out.append((re.compile(r['rx']), r))
        except re.error:
            print(f"규칙 {r.get('id')} 정규식 오류 — 건너뜀", file=sys.stderr)
    return out


RX = load()


def texts(path):
    """파일 → 글 줄 목록(주석·태그·데이터 이름은 뺌)"""
    raw = open(path, encoding='utf-8').read()
    return _texts(raw, os.path.splitext(path)[1].lower())


def _texts(raw, ext):
    if ext == '.jsonl':
        return [t for ln in raw.splitlines() if ln.strip() for t in _texts(ln, '.json')]
    if ext == '.json':
        out = []

        def walk(x):
            if isinstance(x, str):
                out.append(x)
            elif isinstance(x, dict):
                [walk(v) for k, v in x.items() if not SKIP_KEY.match(str(k))]
            elif isinstance(x, list):
                [walk(v) for v in x]
        walk(json.loads(raw))
        return out
    if ext in ('.js', '.mjs', '.html', '.css'):
        raw = re.sub(r'/\*[\s\S]*?\*/|<!--[\s\S]*?-->|(?<![:"\'])//[^\n]*', ' ', raw)
        raw = re.sub(r'<[^>\n]{1,300}>', ' ', raw)
    if ext == '.py':
        raw = re.sub(r'(?m)(?<!["\'&])#[^\n]*$|^\s*"""[\s\S]*?"""', ' ', raw)
    return re.split(r'\n+', raw)


def sentences(t):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+(?=\S{0,40}[가-힣])|\n+', t) if re.search('[가-힣]', s)]


def scan_text(t):
    """글 하나 → [(규칙, 걸린 말, 문장)]"""
    hits = []
    t = QUOTE.sub('“…”', t)
    for s in sentences(t):
        for rx, r in RX:
            if r.get('whole'):
                continue
            m = rx.search(s)
            if m and not (EXAMPLE.search(s) and re.search(r"['‘’`(✗]", s)):
                hits.append((r, m.group(0), s))
    for rx, r in RX:
        if r.get('whole'):
            m = rx.search(t)
            if m:
                hits.append((r, m.group(0), m.group(0)))
    return hits


def scan(ts):
    return [h for t in ts for h in scan_text(t)]


GOOD = [
    ('지금 값이 맞는 회사 200곳', '지금 주가가 적정한 회사 200곳'),
    ('주가가 많이 움직이는 까닭을 봅니다', '주가가 많이 움직이는 이유를 봅니다'),
    ('파는 힘이 우세하다. 사는 힘은 약하다', '매도세가 매수세보다 강하다'),
    ('최근 1년에 많이 오른 종목이 위로 와요', '최근 1년에 많이 오른 종목이 상위에 올라요'),
    ('한 번뿐인 이익을 걷어 낸 숫자', '일회성 이익을 뺀 실적'),
    ('금리는 반등을 돕지 않았다', '금리가 올라 반등에 부담이 됐다'),
    ('같은 업종 중간보다 낮아 견줄 만하다', '같은 업종 중간값보다 낮다'),
]


def habits():
    try:
        return [(re.compile(h['rx']), h) for h in json.load(open(os.path.join(HERE, 'plain.json'), encoding='utf-8')).get('habits', [])]
    except (OSError, ValueError, KeyError, re.error):
        return []


def repeated(most=6):
    """되풀이된 실수와 고친 예 — learn.py book이 고친 기록에서 세어 book.json에 적은 것. 12/27 석스님 "윤문 보고 수정한 기록 다 모아 남겨놓고 같은 실수 하지 않게 글 쓸때 그거 보게해"."""
    try:
        rows = json.load(open(os.path.join(HERE, 'book.json'), encoding='utf-8'))['rows']
        rows = rows[:most] + [r for r in rows[most:] if r.get('cap') == 0]     # 한 번도 안 되는 것은 늘 보인다
    except (OSError, ValueError, KeyError):
        return ''
    return ('[되풀이된 실수] 지금까지 윤문이 가장 많이 고친 것이다. 쓰면서 피하고, 다 쓴 뒤 하나씩 찾아 고친다. 정해진 횟수를 넘으면 내보내지 못한다.\n'
            + '\n'.join(f"{i}. {r['name']}({r['n']}번 고침) — {r['tip']}\n   전: {r['ex'][0]}\n   후: {r['ex'][1]}" for i, r in enumerate(rows, 1))) if rows else ''


def guide():
    """글 쓰는 지시문 끝에 붙이는 기준 — 짧게."""
    ban = ' · '.join(f"{r['bad']}→{r['good']}" for _, r in RX if r['lv'] == '막음' and r.get('guide'))
    ex = '\n'.join(f'- 나쁨: {b}\n  좋음: {g}' for b, g in GOOD)
    return ('[말투 기준] 한국 비즈니스 경제지(한국경제·매일경제)의 말투와 표현으로, 처음 보는 사람도 한 번에 알아듣게 쓴다. 기사 문장을 베끼지는 않는다.\n'
            '- 사실을 전하는 글은 기사체: 첫 문장에 누가 무엇을 했고 얼마나 움직였는지, 이유는 "~에 힘입어·~면서·~한 영향이다"로 잇는다. 한 문장 40~70자, 한 가지 뜻. 남의 의견은 회사를 주어로 "~라고 전망했다". 제목은 주체와 방향을 앞에, 숫자나 이유를 뒤에.\n'
            '- 전체를 평가하는 글(총평·머리글)은 사설체: 논설위원 한 사람이 이름을 걸고 쓴 의견처럼 주장 하나를 끝까지 끌고 간다. 현상 → 원인 → 평가 → 반대 근거를 인정하고 답하기 → 볼 것. 의견을 늘어놓은 요약으로 쓰지 않고, 근거에 없는 단정은 넣지 않는다.\n'
            '- 단추·이름표·안내는 짧고 쉬운 말로. 화면이 쓰던 말높이를 지킨다.\n'
            '- 한자어를 피하려고 낯선 고유어를 만들지 않는다. 영어를 직역한 말투, 시장을 사람처럼 움직이게 하는 문장, 비유, 뜻 모를 줄임말, 잇달아 끊는 짧은 문장을 쓰지 않는다.\n'
            '- 다 쓰면 답하기 전에 다시 읽고 어색한 문장을 고친다. 사실·숫자·판단은 바꾸지 않는다.\n'
            '- AI 티(core/design/study/ai-tells): 콜론으로 여는 문장, 화살표, 셋씩 늘어놓기, 길이가 다 비슷한 문장, 물음을 던지고 스스로 답하기, 끝의 교훈 한 줄을 쓰지 않는다.\n'
            f'쓰지 않는 말: {ban}\n{ex}' + ('\n' + repeated() if repeated() else ''))


# ───────── API 통로가 부르는 자리(core/tools/claude_api.py) ─────────
KOREAN = re.compile(r'한국어|한다체|존댓말|해요체|우리말')
PRIVATE = {'wealth', 'ask', 'research'}      # 글을 공개 저장소에 남기지 않는 앱


def wants(system):
    s = system if isinstance(system, str) else '\n'.join(x for x in (system or []) if isinstance(x, str))
    return bool(KOREAN.search(s)) and '[말투 기준]' not in s


def fix_prompt(text, most=12):
    """막음에 걸린 문장이 있으면 (지시문, 문장 목록), 없으면 None. 문장은 답 안에 글자 그대로 한 번만 나오는 것만."""
    seen, out = set(), []
    for r, w, s in scan_text(text.replace('\\n', '\n')):
        if r['lv'] != '막음':
            continue
        m = re.search(r'[^"\\\n]*' + re.escape(w) + r'[^"\\\n]*', text)      # JSON 답이면 따옴표 안쪽만
        b = m.group(0).strip() if m else ''
        if not b or len(b) > 600 or b in seen or text.count(b) != 1:
            continue
        seen.add(b)
        out.append({'n': len(out), 'text': b, 'hit': f"{w} → {r['good']}"})
        if len(out) >= most:
            break
    if not out:
        return None
    return ('방금 네가 쓴 글에서 어색한 표현이 든 문장이다. 그 표현을 경제지에서 쓰는 말로 바꿔 문장을 자연스럽게 고친다. '
            '뜻·숫자·이름·판단의 방향과 세기는 그대로 둔다. 큰따옴표와 줄바꿈은 새로 넣지 않는다. 고칠 필요가 없으면 그 번호를 뺀다.\n'
            '출력은 JSON 배열 하나: [{"n":0,"after":"고친 문장"}]\n\n' + json.dumps(out, ensure_ascii=False)), out


def apply_fix(text, asked, answer):
    """고친 문장을 답에 넣는다. 숫자·이름·매수·매도가 달라진 문장은 버린다 → (글, [(전, 후)])"""
    import importlib.util
    sp = importlib.util.spec_from_file_location('polish_edits', os.path.join(HERE, 'polish_edits.py'))
    pe = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(pe)
    m = re.search(r'\[[\s\S]*\]', answer or '')
    done = []
    for x in json.loads(m.group(0)) if m else []:
        n, a = x.get('n'), x.get('after')
        if not isinstance(n, int) or not 0 <= n < len(asked) or not isinstance(a, str):
            continue
        b = asked[n]['text']
        a = a.strip()
        if not a or a == b or re.search(r'["\\\n]', a) or pe.hard(b, a) or text.count(b) != 1:
            continue
        text = text.replace(b, a)
        done.append((b, a))
    return text, done


def added_lines(base):
    """가지와 비교해 새로 더한 줄 {파일: [줄…]}"""
    d = subprocess.run(['git', '-C', HUB, 'diff', '-U0', '--no-color', base, '--', '*.js', '*.html', '*.py', '*.md', '*.json'], capture_output=True, text=True).stdout
    out, f = {}, None
    for ln in d.splitlines():
        if ln.startswith('+++ '):
            f = ln[6:] if ln.startswith('+++ b/') else None
        elif f and ln.startswith('+') and not re.match(r'core/(polish|b|signal|agents|orders|claims|ops)/|.*(test|CLAUDE|README)', f):
            out.setdefault(f, []).append(ln[1:])
    return out


def main():
    a = sys.argv[1:]
    if '--guide' in a:
        print(guide())
        return 0
    if '--table' in a:
        print('| 단계 | 유형 | 쓰지 않는다 | 이렇게 쓴다 |\n|---|---|---|---|')
        for _, r in RX:
            print(f"| {r['lv']} | {r['type']} | {r['bad']} | {r['good']} |")
        return 0
    if '--diff' in a:
        i = a.index('--diff')
        base = a[i + 1] if i + 1 < len(a) and not a[i + 1].startswith('--') else 'origin/main'
        src = []
        for f, ls in added_lines(base).items():
            ext = os.path.splitext(f)[1].lower()
            src.append((f, [t for ln in ls for t in _texts(ln, '.js' if ext == '.json' else ext)]))
    else:
        fs = [x for x in a if not x.startswith('--')]
        if not fs:
            print(__doc__)
            return 0
        src = [(f, texts(f)) for f in fs]
    stop = 0
    for f, ts in src:
        h = scan(ts)
        b = sum(1 for r, _, _ in h if r['lv'] == '막음')
        stop += b
        if not h and '--diff' in a:
            continue
        ko = sum(len(re.findall('[가-힣]', t)) for t in ts)
        print(f'{f}: 막음 {b} · 표시 {len(h) - b} · 한글 1만 자당 {len(h) * 10000 / max(1, ko):.1f}')
        if '--count' not in a:
            for r, w, s in sorted(h, key=lambda x: x[0]['lv'] != '막음'):
                i = s.find(w)
                print(f"  {r['lv']} [{w}] {s[max(0, i - 50):i + 70].strip()}\n      → {r['good']}")
    return 1 if stop and '--warn-only' not in a else 0


if __name__ == '__main__':
    sys.exit(main())
