#!/usr/bin/env python3
"""석스 글 거르기: 내보내기 전에 돌리는 검사기. 파이썬만 있으면 어디서나 돈다.

  python3 check.py scan 파일 [파일 ...]        걸리는 말을 찾는다(막음이 있으면 끝 코드 1)
  python3 check.py ask 파일 [파일 ...]         처음 보는 AI에게 그대로 줄 물음지를 찍는다
  python3 check.py gate 파일 [파일 ...] --reader 답.json --message "이 글이 전하려는 한 문장"
                                             막음 0, 읽은 뒤 고치지 않음, 막힌 곳 0을 확인한다
                                             고치고도 남긴 곳이 있으면 --left "남긴 이유"
  python3 check.py pair 고치기전 고친뒤          어느 쪽이 빨리 읽히는지 가리고 물을 물음지. 진 쪽은 버린다
  python3 check.py selftest

낱말 목록은 허브 core/polish/plain.json을 함께 쓴다(허브 밖에서는 내려받는다). 새 낱말은 거기에 더한다.
금융 글이 아니면(게임, 아이들 글) --other 1을 붙인다. 그 목록의 막음이 '봄'으로 바뀐다.
한 편씩 넣는다. 여러 편을 합치면 '잦음'이 틀린다.
파일: .md .txt .html .json .js (json은 글 칸만, js와 html은 화면에 나오는 한글만 어림으로 뽑는다)
막음 = 고치기 전에는 내보내지 않는다. 봄 = 문맥을 보고 정한다. 잦음 = 한두 번은 괜찮고 몰리면 고친다.
여기서 0이 나와도 좋은 글이라는 뜻은 아니다. 뻔한 흠만 없다는 뜻이다. 좋은지는 gate의 '처음 보는 눈'이 정한다.
"""
import hashlib, json, os, re, sys, urllib.request

PLAIN = 'core/polish/plain.json'
RAW = 'https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/' + PLAIN

# (정규식, 이렇게 고친다)
BLOCK = {
    '낯선 말': [
        (r'까닭', '이유, 때문'),
        (r'되올[라랐]', '반등했다, 다시 올랐다'),
        (r'(?:이익|미래)[가-힣 ]{0,8}(?:값을 매기|매긴 값|매길 값|값을 쳐)', 'PER(주가수익비율), 주가 수준'),
        (r'값에 (?:이미 |다 |이미 다 |많이 )?(?:들어가|들어 있|들어갔|반영)', '주가에 이미 반영됐다'),
        (r'돈줄|빚 시장|웃돈이 붙', '자금, 채권시장, 프리미엄'),
        (r'(?:큰|작은|의|폭의) 오름(?![세폭])|오름폭|내림폭', '상승, 하락, 상승폭'),
        (r'공산이', '가능성이'),
        (r'(?:내가|우리가|제가) (?:직접 )?(?:확인한|찾은|찾아본|살펴본|알아본)(?= )|(?:확인한|찾은|찾아본|살펴본|알아본|아는) (?:바로는|범위(?:에서|로)는?)', '확인했다는 말을 뺀다. 원문이 받치면 그대로 말하고, 아니면 받쳐지는 사실로 바꾼다(1/2 07:17 석스님 "신뢰도 확 떨어지잖아")'),
        (r'겁이 풀|겁을 덜|얼굴이 좁|길을 좁|길이 좁아', '불안이 줄었다, 소수 종목만 올랐다, 내리기 어려워졌다'),
    ],
    '영어 직역': [
        (r'에 있어서?(?=[ ,는])|함에 있어', '~에서, ~할 때'),
        (r'되어[지진졌집]|보여[지진졌집]|여겨[지진졌집]|쓰여[지진졌집]', '누가 무엇을 하는지 동사로'),
        (r'(?:의미|중요성|영향력|가치|특징|장점)[을를] (?:가지|가진|갖[는고])', '중요하다, 뜻이 있다'),
        (r'중 하나(?:이다|다|입니다)\b', '이름을 바로 말한다'),
        (r'[가-힣]+에 의해 [가-힣]+(?:되|된|됐|됩)', '행위자를 주어로'),
        (r'라는 (?:사실|점)(?:에서|을 고려)', '~해서, ~이므로'),
        (r'할 수 있을 것으로 (?:보인|보입|예상|기대)', '확실하면 단정하고 아니면 추정이라고 한 번만'),
    ],
    '빈말': [
        (r'결론적으로|요약하(?:면|자면)|귀추가|지켜볼 필요|주목할 (?:만|필요)|시사하는 바|중요한 전환점|새로운 국면|의미 있는 변화', '지우거나 숫자와 날짜로'),
        (r'도움이 되(?:었|셨)으면|궁금한 점이 있으|물론입니다|좋은 질문', '챗봇 말투를 지운다'),
    ],
    '만드는 쪽 말': [
        (r'점[·ㆍ,/ ]*선[·ㆍ,/ ]*면|면 장부|기대 깨짐|괴리 경보|결정판|논리 카드|세 축|축 밖|싣는 구간|열 규칙|순서 점수', '처음 보는 사람도 아는 말로'),
        (r'규칙을 만들 때|코드가 (?:매일|자동)|이 (?:칸|화면|탭)(?:에|에서)는? .{0,20}(?:적는다|보여 줍니다|보여준다|모았)', '읽는 사람에게 필요한 말만'),
    ],
    '장식': [(r'[\U0001F300-\U0001FAFF]', '지운다')],
}
LOOK = {
    '번역투': [(r'[을를] 통해|(?:으로|로) 인해|에도 불구하고|함으로써|으로부터|의 경우|필요가 있', '동사나 "~해서"로 풀 수 있으면 푼다')],
    '사물이 사람처럼': [(r'(?:금리|돈|자금|시장|숫자|지수|주가|유가|데이터|그림|표)[이가은는] (?:[가-힣]+[을를] )?(?:말해|말한|말하|묻|답하|답한|돕|도왔|믿|누르|눌렀|고르|고른|가린|기다|걱정)', '사람, 회사, 기관을 주어로')],
    '격언 흉내': [(r'[가-힣]+[이가] 곧 [가-힣]+(?:이다|다|입니다)\.|(?:때|시간|숫자|돈|방향)의 (?:문제|주인|언어)', '무슨 뜻인지 바로 쓴다')],
    '명사로 끊기': [(r'(?:할|볼|갈|온|살|쉴|팔) (?:차례|자리|대목)(?:다|이다|입니다)', '무엇을 하라는지 동사로')],
    '남은 물음': [(r'(?<![가-힣])다소(?![가-힣])|어느 정도|일정 부분', '근거가 있으면 단정')],
    '기준 없는 말': [(r'(?:예전|평소|고점|저점|발표 전|회의 전) ?수준', '그 값을 바로 붙인다')],
}
# (이름, 정규식, 한글 1만 자에 이만큼까지, 고치는 법). '값'과 '쪽'의 선은 석스님이 말투를 지적하신 12/19 판(32, 22)과 고친 12/22 판(6, 1) 사이
OFTEN = [
    ("'값'을 가격·주가·수치 대신", r'(?<![가-힣])값(?!싸|비싸|진)', 14, '가격, 주가, 수치, 요금 가운데 맞는 말로'),
    ("'~는 쪽'", r'[는은한할된] 쪽|쪽이다|쪽입니다', 8, '누구인지 이름으로'),
    ("'자리'", r'(?<![가-힣])자리(?!릿|표|에서 일어|를 잡)', 8, '수준, 상황, 위치'),
    ("'몫'", r'(?<![가-힣])몫', 5, '비중, 부분'),
    ("'셈'", r'셈(?:하|했|이|을|한|으로|입)', 6, '계산'),
    ("'A가 아니라 B'", r'[이가] 아니라', 9, 'B만 말해도 되면 B만'),
    ("'~것이다'로 맺기", r'것(?:이다|입니다)\.', 11, '평서문으로'),
    ("이음표", r'[—–]', 2, '마침표나 쉼표로'),
    ("'~라는 뜻이다'", r'뜻(?:이다|입니다)\.', 5, '앞 문장에 붙인다'),
]
STRONG = {'유력': 65, '뚜렷': 65, '가능성이 큽': 65, '가능성이 크': 65, '가능성이 높': 65, '우세': 55, '확실': 96, '틀림없': 96, '반드시': 96, '무조건': 96}
SKIP = re.compile(r'^(id|ids|url|href|link|src|sym|t|key|kind|date|at|asof|due|updated|img|icon|path|file|schema|rx|class|cls|series|frame|model|by)$')


def texts(o):
    if isinstance(o, str):
        if re.search('[가-힣]', o): yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            if not (SKIP.match(str(k)) and isinstance(v, str) and len(v) < 40): yield from texts(v)
    elif isinstance(o, list):
        for v in o: yield from texts(v)


def read(path):
    raw = open(path, encoding='utf-8').read(); ext = os.path.splitext(path)[1].lower()
    if ext == '.json': return '\n'.join(texts(json.loads(raw)))
    if ext in ('.html', '.htm'):
        raw = re.sub(r'<!--.*?-->|<(style|script)\b.*?</\1>', '\n', raw, flags=re.S | re.I)
        return '\n'.join(s.strip() for s in re.sub(r'</?(?:b|i|em|strong|span|a|u|mark|small|br)\b[^>]*>', '', raw).replace('<', '\n<').split('\n')
                         for s in [re.sub(r'<[^>]*>?', '', s)] if re.search('[가-힣]', s))
    if ext in ('.js', '.mjs', '.ts', '.jsx', '.tsx'):
        raw = re.sub(r'/\*.*?\*/|(?<![:\'"`])//[^\n]*', '', raw, flags=re.S)
        raw = re.sub(r'\$\{[^{}`]*\}', '○', raw)
        return '\n'.join(s.strip() for s in re.split(r'<[^>]*>|[\'"`{}\n]', raw) if len(re.findall('[가-힣]', s)) > 1)
    if ext == '.md': raw = re.sub(r'```.*?```|`[^`\n]*`', ' ', raw, flags=re.S)
    return raw


def plain():
    """윤문이 모으는 낱말 목록. 허브 안이면 그 파일, 밖이면 내려받고, 둘 다 안 되면 None"""
    if not hasattr(plain, 'rows'):
        plain.rows = None
        try:
            f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', PLAIN)
            raw = open(f, encoding='utf-8').read() if os.path.exists(f) else urllib.request.urlopen(RAW, timeout=10).read().decode()
            plain.rows = [(re.compile(x['rx']), x) for x in json.loads(raw)['rows']]
        except (OSError, ValueError, KeyError, re.error): pass
    return plain.rows


def digest(t): return hashlib.sha256(re.sub(r'\s+', '', t).encode()).hexdigest()[:10]


def scan(t, other=False):
    """[(수준, 갈래, 걸린 곳, 고치는 법)]"""
    out = []
    for lv, group in (('막음', BLOCK), ('봄', LOOK)):
        for name, rules in group.items():
            for rx, how in rules:
                for m in re.finditer(rx, t):
                    a = t.rfind('\n', 0, m.start()) + 1; b = t.find('\n', m.end()); b = len(t) if b < 0 else b
                    out.append((lv, name, t[max(a, m.start() - 22):m.start()] + '【' + m[0] + '】' + t[m.end():min(b, m.end() + 18)], how))
    n = len(re.findall('[가-힣]', t))
    for name, rx, cap, how in OFTEN:
        k = len(re.findall(rx, t))
        if k > max(3, cap * n / 10000): out.append(('잦음', name, f'{k}번(이 길이면 {max(3, int(cap * n / 10000))}번까지)', how))
    S = [s.strip() for s in re.split(r'(?<=[다요까죠]\.)\s+|\n+', t) if s.strip()]
    for s in S:
        ps = [float(x) for x in re.findall(r'(\d+(?:\.\d+)?)%(?!\s*포인트)', s)] if re.search('확률|가능성', s) else []
        for w, need in STRONG.items():
            if len(ps) == 1 and w in s and max(ps[0], 100 - ps[0]) < need: out.append(('봄', '확률보다 센 말', f"{ps[0]:g}%인데 '{w}': {s[:40]}", '핵심 확률에 맞춰 낮춘다(core/WRITING.md 5절)'))
        if len(s) > 120: out.append(('봄', '긴 문장', f'{len(s)}자: {s[:40]}…', '두 번 읽어야 하면 나눈다'))
    seen = {re.search('【(.*?)】', x[2])[1] for x in out if '【' in x[2]}
    for rx, x in plain() or []:
        for s in [t] if x.get('whole') else S:
            m = rx.search(re.sub(r'[“"][^”"\n]{12,}[”"]', '“…”', s))
            if not m or (x['type'] == '토막') or any(w in m[0] or m[0] in w for w in seen): continue
            i = s.find(m[0]); hit = s[max(0, i - 22):i] + '【' + m[0] + '】' + s[i + len(m[0]):i + len(m[0]) + 18] if i >= 0 else m[0]
            out.append(('막음' if x['lv'] == '막음' and not other else '봄', x['type'], hit, x['good']))
    run = 0
    for i, s in enumerate(S):
        run = run + 1 if len(s) < 26 and re.search(r'[다요]\.$', s) else 0
        if run == 4: out.append(('봄', '토막글', ' '.join(S[i - 3:i + 1])[:90], '이어지는 내용은 한 문장으로 잇는다'))
    return out


ASK = """당신은 이 글을 오늘 처음 봅니다. 앞뒤 사정도, 만든 사람도 모릅니다. 짐작으로 메우지 말고 적힌 것만으로 답하세요. 칭찬은 필요 없습니다.
답은 JSON 하나만:
{"sha": "%s", "model": "당신의 모델 이름",
 "says": "이 글이 하려는 말을 한 문장으로",
 "do": "읽은 사람이 무엇을 하거나 알면 되는지 한 문장으로. 모르겠으면 모르겠다고",
 "stuck": [{"q": "뜻을 모르겠거나, 두 가지로 읽히거나, 앞뒤가 맞지 않는 곳을 글에서 그대로 옮김", "why": "어떻게 잘못 알아들을 수 있나"}],
 "ask": [{"q": "뜻은 알겠는데 근거나 설명이 더 있으면 좋을 곳", "why": "무엇이 더 궁금한가"}],
 "odd": [{"q": "한국 경제지 기자라면 쓰지 않을 어색한 문장이나 낱말을 그대로 옮김", "better": "늘 쓰는 말로 고친 문장"}],
 "human": "사람이 처음부터 한국어로 쓴 글 같은 정도 0~10"}
글이 화면이라면 가장 먼저 눈에 들어온 것과 그다음 것을 "says" 앞에 적습니다. stuck에는 그것 때문에 글의 뜻을 거꾸로 알거나 무엇을 할지 정할 수 없는 곳만, 셋까지 적습니다. 더 알고 싶은 정도면 ask에 적습니다. 걸리는 곳이 없으면 빈 목록으로 둡니다.

글:
%s"""


PAIR = """같은 내용을 다룬 두 글입니다. 누가 썼는지는 모릅니다. 처음 보는 사람의 눈으로 고르세요. 답은 JSON 하나만:
{"clear": "뜻이 더 빨리 들어오는 쪽(가/나)", "human": "한국 경제지 기자가 쓴 글에 더 가까운 쪽(가/나)", "why": "이유를 한 문장으로"}

[가]
%s

[나]
%s"""


def main(a):
    if a[:1] == ['selftest']: return selftest()
    if len(a) < 2 or a[0] not in ('scan', 'ask', 'gate', 'pair'): print(__doc__); return 2
    opt, files, i = {}, [], 1
    while i < len(a):
        if a[i].startswith('--'): opt[a[i][2:]] = a[i + 1] if i + 1 < len(a) else ''; i += 2
        else: files.append(a[i]); i += 1
    if a[0] == 'pair':
        if len(files) != 2: print(__doc__); return 2
        x, y = map(read, files); swap = int(digest(x + y), 16) % 2
        print(PAIR % ((y, x) if swap else (x, y))); print('가 =', files[swap], '(읽는 AI에게는 알리지 않는다)', file=sys.stderr); return 0
    t = '\n\n'.join(read(f) for f in files); sha = digest(t)
    if not re.search('[가-힣]', t): print('멈춤: 읽을 한글이 없습니다'); return 2
    if a[0] == 'ask': print(ASK % (sha, t)); return 0
    r = scan(t, bool(opt.get('other'))); r.sort(key=lambda x: ('막음', '잦음', '봄').index(x[0])); block = [x for x in r if x[0] == '막음']
    if plain() is None: print('알림: 낱말 목록(core/polish/plain.json)을 못 읽어 기본 목록으로만 봄')
    if a[0] == 'scan':
        for lv, name, hit, how in r: print(f'{lv} · {name} · {hit} → {how}')
        print(f"막음 {len(block)} · 잦음 {sum(x[0] == '잦음' for x in r)} · 봄 {sum(x[0] == '봄' for x in r)} · 지문 {sha}")
        return int(bool(block))
    bad = [f'막음 {len(block)}곳'] if block else []
    try: d = json.loads(re.search(r'\{.*\}', open(opt.get('reader', ''), encoding='utf-8').read(), re.S)[0])
    except (OSError, TypeError, ValueError): d = None; bad.append('처음 본 사람의 답이 없음(--reader)')
    if not opt.get('message'): bad.append('전하려는 한 문장이 없음(--message)')
    if d is not None:
        if d.get('sha') != sha: bad.append('읽힌 뒤에 글이 바뀜. 새로 읽힐 것')
        if not str(d.get('says') or '').strip() or not isinstance(d.get('stuck'), list) or not isinstance(d.get('odd'), list): bad.append('답의 칸이 빠짐')
        else:
            hard = [f"막힘: {x.get('q') if isinstance(x, dict) else x}" for x in d['stuck']]
            if opt.get('left') and hard: print('\n'.join(hard)); print('남긴 이유:', opt['left'])
            else: bad += hard
            for x in d.get('ask') or []: print('더 궁금해함:', x.get('q') if isinstance(x, dict) else x)
            for x in d['odd']: print('어색하다고 함:', x.get('q') if isinstance(x, dict) else x)
        print('전하려던 말:', opt.get('message')); print('읽힌 말    :', d.get('says')); print('할 일      :', d.get('do'))
    for b in bad: print('걸림 ·', b)
    print('못 내보냄' if bad else f"글 거름 통과 · 지문 {sha} · 읽은 이 {d.get('model')} (위의 두 문장이 같은 뜻인지는 글쓴이가 본다)")
    return int(bool(bad))


def selftest():
    import tempfile
    bad = scan('이 방법은 효과적이라고 보여지며 중요한 의미를 가진다. 까닭은 값에 이미 들어 있다는 데 있다.')
    assert {x[1] for x in bad if x[0] == '막음'} >= {'낯선 말', '영어 직역'}, bad
    assert any(x[1] == '확률보다 센 말' for x in scan('오를 확률은 58%로 상승이 유력합니다.'))
    if plain():
        assert any(x[0] == '막음' for x in scan('사는 힘이 약하다.')) and not any(x[0] == '막음' for x in scan('사는 힘이 약하다.', True))
    good = '10년물 국채 금리가 다시 5%를 넘었다. 유가보다 연준의 추가 인상 전망이 더 크게 작용했다. 값싼 전기와 자릿수, 잠자리 이야기도 괜찮다.'
    assert not scan(good), scan(good)
    with tempfile.TemporaryDirectory() as d:
        p, q = os.path.join(d, 'a.txt'), os.path.join(d, 'r.json'); w = lambda f, s: open(f, 'w', encoding='utf-8').write(s)
        w(p, good); ans = dict(sha=digest(good), model='시험', says='금리가 올랐다', do='연준을 본다', stuck=[], odd=[])
        g = ['gate', p, '--reader', q, '--message', '금리가 올랐다']
        w(q, json.dumps(ans)); assert main(g) == 0
        w(q, json.dumps({**ans, 'stuck': [{'q': '5%'}]})); assert main(g) == 1
        assert main(g + ['--left', '자료에 없음']) == 0
        w(q, json.dumps(ans)); w(p, good + ' 덧붙인다.'); assert main(g) == 1
        assert main(['gate', p, '--message', 'x']) == 1
        h = os.path.join(d, 'a.html'); w(h, '<style>까닭</style><p>오른 <b>이유</b>는 셋이다</p>'); assert read(h) == '오른 이유는 셋이다', read(h)
        j = os.path.join(d, 'a.js'); w(j, "// 까닭\nconst a='<b>지금 사세요</b>'"); assert read(j) == '지금 사세요', read(j)
    print('selftest 통과')


if __name__ == '__main__': sys.exit(main(sys.argv[1:]) or 0)
