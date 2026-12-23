#!/usr/bin/env python3
"""공용 윤문 도구 — 이미 있는 글을 경제지 말투로 다듬는다. 12/23~12/29 오퍼스 셋, 12/30~1/5 소넷 둘(core/polish/DAILY.md). 코드가 대조하고, 의심되는 문장은 다른 윤문 담당이 본다. (2026-12-23 석스님)

방법 전체는 core/polish/README.md. 글 칸 파일(items)은 [{"path": "화면.칸", "text": "글"}] 목록이다.

  python3 core/polish/polish_edits.py prep   --app brief --items items.json --out W/      # 이미 다듬은 글은 빼고 W/prompt.md를 씀
  python3 core/polish/polish_edits.py check  --app brief --items items.json --out W/ [--all]   # W/edits.json을 대조 → W/suspects.json
  python3 core/polish/polish_edits.py finish --app brief --items items.json --out W/ [--verdicts W/verdicts.json]
                                              # W/final.json(바뀐 칸만), W/returns.json(쓴 쪽에 돌려보낼 것), 기록
  python3 core/polish/polish_edits.py stats  [--days 7]
  python3 core/polish/polish_edits.py selftest

--all: 바뀐 문장을 모두 확인 자리에 보낸다(자산관리사 매수·매도 글). 확인하지 않은 의심 문장은 원문으로 되돌린다.
기록에는 글을 남기지 않는다(공개 저장소) — 건수·토큰·글의 지문만. W/는 저장소 밖(/tmp 등)에 둔다. 표준 라이브러리만.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SEEN = os.path.join(HERE, 'seen')
LOG = os.path.join(HERE, 'log.jsonl')
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]

TOK = re.compile(r'⟦[^⟧]*⟧|\{\{[^}]*\}\}')
NUM = re.compile(r'[-+−]?\d+(?:[.,/:]\d+)*%?')
KNUM = re.compile(r'(?:[두세네]|한|다섯|여섯|일곱|여덟|아홉|열)\s?(?:달|배|곳|가지|건|주|해|번째|분기)|(?:하루|이틀|사흘|나흘|닷새|엿새|이레)|[이삼사오육칠팔구]분의 [일이삼사오육칠팔구]|절반')
LAT = re.compile(r'[A-Za-z][A-Za-z0-9&.\-]*')
BUY = re.compile(r'매수|사[는세려자야기고도]|사지 |산 |삼\b|담[으을는기아]|편입|불타기|물타기')
SELL = re.compile(r'매도|파[는세려]|팔[아았려기고지 ]|팖|덜어|익절|손절|줄이[세자기]')
FLIP = re.compile(r'매수|매도|익절|손절')
UP = re.compile(r'상승|올랐|오르|오른|올라|오름|반등|급등|강세|늘었|늘어|늘고|늘 |증가|커졌|커지|높아')
DOWN = re.compile(r'하락|내렸|내리|내린|내려|내림|급락|약세|밀렸|밀리|밀린|줄었|줄어|감소|작아|낮아|떨어|꺾')
NEG = re.compile(r'않|없|못[하한했 ]|아니|안 ')
SOFT = re.compile(r'추정|전망|가능성|수 있|수도|듯|보인다|것으로|예상|공산|아직')
CAUSE = re.compile(r'때문|탓|덕분|그래서|따라서|덕에|영향으로|이유|까닭')
CONTRA = re.compile(r'다만|그러나|하지만|반면|반대로|그래도|지만|는데도')
COND = re.compile(r'[가-힣]면[ ,]|경우')

RULES = """너는 경제지 교열 기자다. 석스님 말씀: "비즈니스 경제지들이 사용하는 말투와 표현을 하면 좋겠어. 표현이 좋아야 글을 읽는 사람이 편하게 할 수 있어." 그리고 "윤문이 새로운 내용을 바꾸면 안되.. 그냥 있는 문장을 다듬을 뿐이지".

말투 기준(core/polish/STYLE.md)
@@STYLE@@

어떻게 고치나
- 맞춤법만 보고 끝내지 않는다. 한국경제나 매일경제 기자가 이 뜻을 어떻게 썼을지 떠올리고, 뜻은 그대로 둔 채 그 말로 고친다. 처음 보는 사람이 한 번 읽고 알아들어야 한다.
- 단추·칸 이름처럼 짧은 글도 어색하면 고친다. 길이는 원문과 비슷하게(칸이 좁다). 이미 자연스러우면 그대로 둔다. 고칠 이유를 한 마디로 댈 수 없으면 고치지 않는다.
- 금융 앱이 아니면(게임, 어린이 잡지, 여행, 가족 앱 등) 경제지 말투를 씌우지 않는다. 그 앱의 말투를 지키면서 어색한 표현만 고친다.

바꿀 말
@@TABLE@@
짝 예문
- 회사가 버는 돈에 견줘 지금 값이 맞는지 잰다 → 회사 이익에 비해 지금 주가가 적정한지 봅니다
- 오른 까닭은 금리가 숨을 골랐기 때문이다 → 금리 상승이 멈추면서 주가가 올랐다
- 값이 문턱을 넘으면 알린다 → 주가가 기준선을 넘으면 알려 드려요
- 이 신호는 매수에 있어서 중요한 의미를 가진다 → 이 신호는 매수할 때 중요하다

절대 지킬 것
- 뜻이 같아야 한다. 숫자·날짜·기간·회사 이름·티커·출처·방향(상승/하락, 매수/매도)·조건·원인·단정의 세기('추정', '수 있다', '아직')를 그대로 둔다. 원문에 없는 설명·이유·결론을 붙이지 않고, 있던 단서와 예외·정정을 빼지 않는다.
- 뜻이 애매한 문장, 내용이 틀렸거나 논리가 약해 보이는 문장은 짐작해서 고치지 말고 returns에 적는다.
- 큰따옴표 안 사람 말 인용, 공시 원문, 지표·상품 고유 이름은 고치지 않는다.
- ⟦…⟧ 와 {…} 는 화면에서 숫자나 이름이 들어갈 자리다. 한 글자도 바꾸지 않고 **순서도 그대로** 둔다. 자리 뒤 조사는 받침이 있을 수도 없을 수도 있으니 새로 만들지 않는다.
- \\n, \\', &nbsp; 같은 코드 표시는 그대로 둔다. 줄 앞뒤 빈칸도 그대로 둔다.
- 말높이(한다체·해요체·합니다체)는 원문을 따른다.

출력: 아래 JSON 하나만. **바꾼 문장만** 적는다.
{"edits": [{"path": "받은 path", "before": "원문 문장 그대로(한 글자도 다르지 않게)", "after": "고친 문장", "kind": "무엇이 어색했나", "sure": true}],
 "returns": [{"path": "…", "sentence": "원문 문장", "why": "쓴 사람이 봐야 할 이유 한 줄"}],
 "layout": [{"where": "화면에서 어디", "what": "정렬·자간·줄바꿈·잘림(화면 사진을 받았을 때만)"}]}
kind는 다음 가운데 하나: 직역투 · 겹친 피동 · 명사 나열 · 낯선 낱말 · 뜻 모를 줄임말 · 비유 · 토막 문장 · 긴 문장 · 군말 · 이어짐 · 맞춤법 · 말높이.
before는 한 문장(짧은 칸은 칸 전체)이다. 두 문장을 이을 때는 이어진 문장을 함께 넣는다(최대 세 문장). 빈 줄은 넘지 않는다.
뜻이 조금이라도 달라졌을까 싶으면 sure를 false로 한다.
"""
def style():
    t = open(os.path.join(HERE, 'STYLE.md'), encoding='utf-8').read()
    return re.sub(r'(?m)^## ', '### ', t[t.index('## 1.'):t.index('## 4.')]).strip()


RULES = RULES.replace('@@STYLE@@', style())
RULES = RULES.replace('@@TABLE@@', '\n'.join(f'- {r["bad"]} → {r["good"]}' for r in json.load(open(os.path.join(HERE, 'plain.json'), encoding='utf-8'))['rows']))


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, o):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


def fp(t):
    return hashlib.sha1(t.encode('utf-8')).hexdigest()[:12]


def seen_path(app):
    return os.path.join(SEEN, f'{re.sub(r"[^A-Za-z0-9_-]", "", app)}.json')


def hard(b, a):
    """코드가 바로 원문으로 되돌리는 것 → 이유 또는 ''."""
    if not a.strip():
        return '빈 문장'
    if Counter(TOK.findall(b)) != Counter(TOK.findall(a)):
        return '숫자 자리표'
    x, y = TOK.sub(' ', b), TOK.sub(' ', a)
    if Counter(NUM.findall(x)) != Counter(NUM.findall(y)):
        return '숫자·날짜'
    if set(LAT.findall(x)) != set(LAT.findall(y)):
        return '티커·영문 이름'
    fx, fy = set(FLIP.findall(x)), set(FLIP.findall(y))
    if fx != fy and (('매수' in fx and '매도' in fy and '매도' not in fx) or ('매도' in fx and '매수' in fy and '매수' not in fx)):
        return '매수·매도가 뒤바뀜'
    if re.findall(r'⟦[^⟧]*⟧|\{[^}]*\}', b) != re.findall(r'⟦[^⟧]*⟧|\{[^}]*\}', a):
        return '자리 순서'
    if b.count('\\') != a.count('\\') or b.count('\n\n') != a.count('\n\n'):
        return '문단 나눔·코드 표시'
    return ''


def doubt(e):
    """뜻이 달라졌을 수 있어 확인 자리로 보내는 이유 목록."""
    b, a, why = e['before'], e['after'], []
    if e.get('sure') is False:
        why.append('윤문 담당이 표시')
    if Counter(re.sub(r'\s', '', x) for x in KNUM.findall(b)) != Counter(re.sub(r'\s', '', x) for x in KNUM.findall(a)):
        why.append('우리말 수·기간')
    for name, rx in (('방향(오름)', UP), ('방향(내림)', DOWN), ('조건', COND), ('원인', CAUSE)):
        if bool(rx.search(b)) != bool(rx.search(a)):
            why.append(name)
    for name, rx in (('사는 말', BUY), ('파는 말', SELL)):
        if bool(rx.search(b)) != bool(rx.search(a)):
            why.append(name)
    for name, rx in (('부정', NEG), ('단정의 세기', SOFT), ('단서', CONTRA)):
        if len(rx.findall(b)) != len(rx.findall(a)):
            why.append(name)
    r = len(a) / max(1, len(b))
    if r > 1.35 or r < 0.7:
        why.append(f'길이 {r:.2f}배')
    words = lambda t: {w[:2] for w in re.findall(r'[가-힣]{2,}', t)}  # noqa: E731
    new, old = words(a) - words(b), words(a)
    if len(new) >= 4 and len(new) / len(old) > 0.4:
        why.append('새 낱말 많음')
    return why


def load_items():
    its = jload(arg('--items'))
    if not isinstance(its, list):
        raise SystemExit('글 칸 파일(--items)을 못 읽음')
    return its


def cmd_prep():
    app, W = arg('--app'), arg('--out')
    its = load_items()
    seen = set(jload(seen_path(app), []) or [])
    todo = [x for x in its if fp(x['text']) not in seen]
    body = '\n'.join(json.dumps({'path': x['path'], 'text': x['text']}, ensure_ascii=False) for x in todo)
    os.makedirs(W, exist_ok=True)
    with open(os.path.join(W, 'prompt.md'), 'w', encoding='utf-8') as f:
        f.write(RULES + '\n다듬을 글(path와 원문):\n' + body + '\n')
    print(f'글 칸 {len(its)} · 이미 다듬은 것 {len(its) - len(todo)} 뺌 · 보낼 것 {len(todo)}칸 {sum(len(x["text"]) for x in todo)}자')
    return 0 if todo else 4      # 4 = 보낼 것이 없음


def cmd_check():
    W = arg('--out')
    text = {x['path']: x['text'] for x in load_items()}
    r = jload(os.path.join(W, 'edits.json'))
    if not isinstance(r, dict):
        print('edits.json을 못 읽음 — 원문 그대로 쓴다'); return 1
    rows = []
    for i, e in enumerate(r.get('edits') or []):
        b, a, t = e.get('before') or '', e.get('after') or '', text.get(e.get('path'))
        if b == a:
            continue
        if t is None or not b or t.count(b) != 1:
            st, why = 'revert', ['원문에서 그 문장을 못 찾음']
        elif hard(b, a):
            st, why = 'revert', [hard(b, a)]
        else:
            why = doubt(e)
            st = 'ask' if why or '--all' in A else 'ok'
        rows.append({'n': i, 'path': e.get('path'), 'before': b, 'after': a, 'kind': e.get('kind') or '', 'state': st, 'why': why})
    jsave(os.path.join(W, 'checked.json'), rows)
    ask = [{k: x[k] for k in ('n', 'before', 'after')} for x in rows if x['state'] == 'ask']
    jsave(os.path.join(W, 'suspects.json'), ask)
    c = Counter(x['state'] for x in rows)
    print(f'바뀐 문장 {len(rows)} · 그대로 통과 {c["ok"]} · 확인할 것 {c["ask"]} · 코드가 되돌림 {c["revert"]}')
    return 0


def cmd_finish():
    app, W = arg('--app'), arg('--out')
    its = load_items()
    rows = jload(os.path.join(W, 'checked.json'))
    if rows is None:
        print('checked.json 없음 — check 먼저'); return 1
    ver = {x.get('n'): x.get('same') is True for x in (jload(arg('--verdicts', ''), []) or []) if isinstance(x, dict)}
    text = {x['path']: x['text'] for x in its}
    out, n = dict(text), Counter()
    for x in rows:
        ok = x['state'] == 'ok' or (x['state'] == 'ask' and ver.get(x['n']))
        if ok and out[x['path']].count(x['before']) == 1:
            out[x['path']] = out[x['path']].replace(x['before'], x['after'], 1); n['kept'] += 1
        else:
            n['reverted'] += 1
            n['by_code' if x['state'] == 'revert' else 'by_reader'] += 1
    jsave(os.path.join(W, 'final.json'), [{'path': p, 'text': t} for p, t in out.items() if t != text[p]])
    ret = (jload(os.path.join(W, 'edits.json'), {}) or {})
    jsave(os.path.join(W, 'returns.json'), {'returns': ret.get('returns') or [], 'layout': ret.get('layout') or []})
    if '--dry' not in A:
        seen = jload(seen_path(app), []) or []
        jsave(seen_path(app), (seen + [h for h in dict.fromkeys(fp(t) for t in out.values()) if h not in set(seen)])[-5000:])
        rec = {'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'app': app, 'cells': len(its),
               'chars': sum(map(len, text.values())), 'edits': len(rows), 'asked': sum(x['state'] == 'ask' for x in rows),
               'kept': n['kept'], 'reverted': n['reverted'], 'by_code': n['by_code'], 'by_reader': n['by_reader'],
               'returns': len(ret.get('returns') or []),
               'tok_sonnet': int(arg('--tok-sonnet', '0')), 'tok_opus': int(arg('--tok-opus', '0'))}
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(f'받음 {n["kept"]} · 원문으로 되돌림 {n["reverted"]}(코드 {n["by_code"]}, 확인 자리 {n["by_reader"]}) · 쓴 쪽에 돌려보낼 것 {len(ret.get("returns") or [])}')
    return 0


def cmd_stats():
    lim = (dt.datetime.now(KST) - dt.timedelta(days=int(arg('--days', '7')))).isoformat()
    rows = []
    try:
        rows = [json.loads(x) for x in open(LOG, encoding='utf-8') if x.strip()]
    except OSError:
        pass
    by = {}
    for r in rows:
        if r['at'] >= lim:
            c = by.setdefault(r['app'], Counter()); c['runs'] += 1
            c.update({k: v for k, v in r.items() if isinstance(v, int)})
    for app, c in sorted(by.items()):
        print(f'{app}: {c["runs"]}번 · {c["chars"]}자 · 바뀐 문장 {c["edits"]} · 확인 {c["asked"]} · 되돌림 {c["reverted"]} · 소넷 {c["tok_sonnet"]} · 오퍼스 {c["tok_opus"]} 토큰')
    if not by:
        print('기록 없음')
    return 0


def cmd_selftest():
    ok = [('금리가 {{n1}} 올랐다.', '금리는 {{n1}} 상승했다.')]
    bad = [('금리가 {{n1}} 올랐다.', '금리가 {{n2}} 올랐다.'), ('12/3에 나온다.', '12/4에 나온다.'), ('AMD를 본다.', 'NVDA를 본다.'),
           ('매수 구간이다.', '매도 구간이다.'), ('3% 올랐다.', '3 올랐다.')]
    ask = [('주가가 올랐다.', '주가가 내렸다.'), ('늘 수 있다.', '늘어난다.'), ('넉 달, 두 배다.', '넉 달, 세 배다.'), ('확인하지 못했다.', '확인했다.')]
    for b, a in ok:
        assert not hard(b, a) and not doubt({'before': b, 'after': a}), (b, a)
    for b, a in bad:
        assert hard(b, a), (b, a)
    for b, a in ask:
        assert not hard(b, a) and doubt({'before': b, 'after': a}), (b, a, hard(b, a))
    print('selftest 통과')
    return 0


if __name__ == '__main__':
    f = {'prep': cmd_prep, 'check': cmd_check, 'finish': cmd_finish, 'stats': cmd_stats, 'selftest': cmd_selftest}.get(A[0] if A else '')
    sys.exit(f() if f else print(__doc__))
