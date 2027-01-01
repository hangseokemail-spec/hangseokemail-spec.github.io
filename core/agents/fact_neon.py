#!/usr/bin/env python3
"""이미 올린 글의 사실 문장을 네온이 원문에서 한 번 더 찾는다(1/1 17:59 석스님 "틀린 정보를 제공하지 않도록").

  python3 fact_neon.py <장부 폴더> [todo]
물음은 장부 command/credit/사실/<이름>.md(장부 daily/문장.py ask가 만드는 모양: 지시, ---, 번호 붙은 문장, 출처). 답은 같은 이름의 .답.md.
문장을 N개씩 나눠 구글 검색과 주소 열기를 켜고 묻는다. 판정이 빠진 문장은 「못 봄」으로 적는다(맞음으로 치지 않는다).
구글이 달마다 주는 크레딧만 쓴다: 서버 AI 통로의 fact 앱으로만 한 번에 하나씩 묻고, 물음 하나의 가장 큰 값(MOST)을 더해 CAP을 넘을 수 있으면 보내지 않는다.
도중에 멈추면 받은 판정을 .중간.json에 두고 다음 회차가 남은 문장만 잇는다. 통로는 주소를 연 몫(toolUse)을 안 세던 때가 있어 여기서 따로 센다."""
import datetime as dt, fcntl, glob, hashlib, json, os, re, sys, tempfile, time, urllib.error, urllib.request

GATE = os.environ.get('SEOKS_AI_GATE', 'http://127.0.0.1:8860')
MODEL, IN, OUT = 'gemini-4-neon', 3.0, 15.0
DIR, LOG, N, MINUTES = 'command/credit/사실', 'command/credit/쓴것.jsonl', 15, 20      # 30문장은 4~5분이 걸려 통로의 300초를 두 번 넘겼다(1/1)
CAP, MOST, LONG = 8.0, 3.4, 24000     # 달 상한, 물음 하나가 가장 많이 쓸 수 있는 돈(읽기 100만 토큰 3달러 + 쓰기 2만 4천 토큰 .36달러), 쓰기 상한
WHO, GOT = '네온(구글 크레딧)', ('맞음', '틀림', '단서', '못 봄')
KST = dt.timezone(dt.timedelta(hours=9))
FORM = '''
위의 답 모양 대신 이렇게 쓴다: 문장마다 한 줄, 맞음도 빠뜨리지 않고, json 줄만 쓴다. 다른 말은 쓰지 않는다.
{"n": 문장 번호, "got": "맞음|틀림|단서|못 봄", "fix": "틀림과 단서일 때 고친 문장", "why": "원문의 숫자나 구절을 짧게", "src": "실제로 연 주소"}
원문은 회사 공시, 회사 발표, 정부 통계를 먼저 연다. 이 글을 옮겨 실은 곳(seoks.app, 까보니)은 근거가 아니다. 글 전체를 읽고 문장의 뜻을 알되, 아래 「이번에 볼 문장」만 판정한다.
'''


class Free(RuntimeError):
    """통로나 구글이 받지 않아 돈이 안 나간 것이 분명한 실패."""


def ask(text):
    b = {'contents': [{'role': 'user', 'parts': [{'text': text}]}], 'tools': [{'google_search': {}}, {'url_context': {}}],
         'generationConfig': {'maxOutputTokens': LONG}}
    q = urllib.request.Request(f'{GATE}/google/v1beta/models/{MODEL}:generateContent', data=json.dumps(b).encode(), headers={'content-type': 'application/json', 'x-seoks-app': 'fact'})
    try:
        with urllib.request.urlopen(q, timeout=320) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        why = f'통로 {e.code} {e.read(300).decode("utf-8", "replace")[:200]}'
        if 400 <= e.code < 500:
            raise Free(why)
        raise RuntimeError(why)
    except (OSError, ValueError) as e:
        raise RuntimeError(f'통로에 닿지 못함({type(e).__name__})')
    c, u = (d.get('candidates') or [{}])[0], d.get('usageMetadata') or {}
    known = u.get('promptTokenCount') and u.get('candidatesTokenCount')
    usd = (((u.get('promptTokenCount') or 0) + (u.get('toolUsePromptTokenCount') or 0)) * IN + ((u.get('candidatesTokenCount') or 0) + (u.get('thoughtsTokenCount') or 0)) * OUT) / 1e6
    return ''.join(p.get('text', '') for p in (c.get('content') or {}).get('parts') or [] if not p.get('thought')), usd if known else MOST, len((c.get('groundingMetadata') or {}).get('webSearchQueries') or [])


def read(t):
    """물음 한 장을 (지시, {번호: 문장}, 출처)로."""
    head, rest = t.split('\n---\n', 1)
    body, _, src = rest.partition('\n출처\n')
    return head, {int(n): s for n, s in re.findall(r'^(\d+)\. (.+)$', body, re.M)}, src.strip()


def rows(t, want):
    out = {}
    for ln in t.splitlines():
        ln = ln.strip().rstrip(',')
        if ln.startswith('{'):
            try:
                r = json.loads(ln)
                n = int(r['n'])
            except (ValueError, KeyError, TypeError):
                continue
            if n in want and r.get('got') in GOT:
                if r['got'] == '맞음' and not re.match(r'https?://', str(r.get('src') or '')) and re.search(r'\d', want[n]):
                    r.update(got='못 봄', why='맞다고 했으나 연 주소를 적지 않음')
                out[n] = r
    return out


def spent(led):
    """이 달에 쓴 돈. 장부가 아직 없을 때만 0이고, 읽지 못하면 오류로 멈춘다(모르고 더 쓰지 않는다)."""
    m, p = f'{dt.datetime.now(KST):%Y-%m}', os.path.join(led, LOG)
    if not os.path.lexists(p):
        return 0
    with open(p, encoding='utf-8') as f:
        rs = [json.loads(x) for x in f if x.strip()]
    return sum(r.get('usd') or 0 for r in rs if r.get('ai') == WHO and r['at'][:7] == m)


def todo(led):
    d = os.path.join(led, DIR)
    if os.path.realpath(d) != os.path.join(os.path.realpath(led), DIR):      # 폴더 밖으로 이어진 것은 읽지 않는다
        return []
    return [q for q in sorted(glob.glob(os.path.join(d, '*.md'))) if os.path.isfile(q) and not os.path.islink(q) and not q.endswith('.답.md') and not os.path.lexists(q[:-3] + '.답.md')]


def note(led, name, usd, got, seek, at=None):
    at = at or dt.datetime.now(KST).isoformat(timespec='seconds')        # 맞추는 줄은 잡아 둔 때로 적어 달이 바뀌어도 같은 달에서 빠지게
    with open(os.path.join(led, LOG), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': at, 'what': '올린 글 사실 확인 ' + name, 'ai': WHO, 'usd': round(usd, 4), 'got': got, 'left': '문장마다의 판정과 원문 주소', 'search': seek}, ensure_ascii=False) + '\n')
    return at


def put(p, t, over=True):
    """새 임시 파일에 다 쓴 뒤 이름만 바꾼다. over가 아니면 이미 있는 것을 덮지 않는다."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix='.쓰는중-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(t)
        os.chmod(tmp, 0o644)
        if over:
            os.replace(tmp, p)
        else:
            os.link(tmp, p)
    except FileExistsError:
        pass
    finally:
        if os.path.lexists(tmp):
            os.remove(tmp)


def take(p):
    """바로가기를 따라가지 않고 읽는다."""
    with os.fdopen(os.open(p, os.O_RDONLY | os.O_NOFOLLOW), encoding='utf-8') as f:
        return f.read()


def one(led, q, end):
    """한 장. 다 물었으면 답을 쓰고 True, 도중에 멈췄으면 받은 것을 두고 False."""
    name, mid, out = os.path.basename(q)[:-3], q[:-3] + '.중간.json', q[:-3] + '.답.md'
    try:
        text = take(q)
        head, ss, src = read(text)
    except (OSError, ValueError):
        ss = {}
    if not ss:
        print(name, '물음 모양이 틀려 건너뜀(--- 줄과 번호 붙은 문장이 있어야 함)')
        return True
    key, st = hashlib.sha256(text.encode()).hexdigest()[:16], {}
    try:
        st = json.loads(take(mid))
    except (OSError, ValueError):
        pass
    if st.get('key') != key:          # 물음이 바뀌었으면 처음부터
        st = {'key': key, 'asked': [], 'got': {}, 'usd': 0, 'search': 0}
    whole, err = '\n'.join(f'{n}. {s}' for n, s in ss.items()), None
    rest = [n for n in ss if n not in st['asked']]
    for p in (rest[i:i + N] for i in range(0, len(rest), N)):
        if spent(led) + MOST > CAP:
            err = '이 달 몫이 다 됨'
        elif time.time() > end:
            err = '이번 회차 시간이 다 됨'
        if err:
            break
        at = note(led, name, MOST, '보내기 전에 잡아 둔 가장 큰 값', 0)      # 답을 못 받아 얼마인지 모르면 이대로 둔다
        try:
            t, usd, seek = ask(f'{head}\n{FORM}\n---\n글 전체\n{whole}\n\n출처\n{src}\n\n이번에 볼 문장: {", ".join(map(str, p))}\n')
        except RuntimeError as e:
            err = str(e)
            if isinstance(e, Free):
                note(led, name, -MOST, '돈이 안 나가 되돌림', 0, at)
            break
        new = rows(t, {n: ss[n] for n in p})
        st['asked'] += p
        st['got'].update({str(n): r for n, r in new.items()})
        st['usd'], st['search'] = st['usd'] + usd, st['search'] + seek
        put(mid, json.dumps(st, ensure_ascii=False))
        note(led, name, usd - MOST, f'{len(new)}/{len(p)}곳의 답. 실제 {usd:.2f}달러로 맞춤', seek, at)
    if err:
        print(name, f"{len(st['asked'])}/{len(ss)}문장에서 멈춤: {err}")
        return False
    if take(q) != text:
        print(name, '묻는 동안 글이 바뀌어 다음 회차에 새로 물음')
        return True
    got = {n: st['got'].get(str(n)) or {'n': n, 'got': '못 봄', 'fix': '', 'why': '판정이 오지 않음', 'src': ''} for n in ss}
    c = {k: sum(r['got'] == k for r in got.values()) for k in GOT}
    put(out, f"<!-- 답한 AI: {WHO}, {st['usd']:.2f}달러, 검색 {st['search']}번 -->\n" + ', '.join(f'{k} {v}' for k, v in c.items()) + '\n\n'
        + '\n'.join(json.dumps(got[n], ensure_ascii=False) for n in ss if got[n]['got'] != '맞음')
        + '\n\n## 맞다고 본 문장의 원문\n' + '\n'.join(f"- {n}번 {got[n].get('src', '')} {got[n].get('why', '')}" for n in ss if got[n]['got'] == '맞음') + '\n', over=False)
    if os.path.exists(mid):
        os.remove(mid)
    print(name, c, f"{st['usd']:.2f}달러", f"검색 {st['search']}번")
    return True


def main(led, look=False):
    if look:
        return 1 if todo(led) and spent(led) + MOST <= CAP else 0
    with open(os.path.join(tempfile.gettempdir(), f'fact-neon-{os.getuid()}-{hashlib.sha256(os.path.realpath(led).encode()).hexdigest()[:10]}.lock'), 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print('다른 회차가 도는 중')
            return 0
        end = time.time() + MINUTES * 60
        for q in todo(led):
            if not one(led, q, end):
                break
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], 'todo' in sys.argv[2:]))
