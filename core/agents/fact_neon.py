#!/usr/bin/env python3
"""이미 올린 글의 사실 문장을 네온이 원문에서 한 번 더 찾는다(1/1 17:59 석스님 "틀린 정보를 제공하지 않도록").

  python3 fact_neon.py <장부 폴더> [todo]
물음은 장부 command/credit/사실/<이름>.md(장부 daily/문장.py ask가 만드는 모양: 지시, ---, 번호 붙은 문장, 출처). 답은 같은 이름의 .답.md.
문장을 N개씩 나눠 구글 검색과 주소 열기를 켜고 묻는다. 판정이 빠진 문장은 「못 봄」으로 적는다(맞음으로 치지 않는다).
구글이 달마다 주는 크레딧만 쓴다: 서버 AI 통로의 fact 앱으로만 묻고, 이 달에 쓴 돈이 CAP에 닿으면 멈춘다. 통로는 주소를 연 몫(toolUse)을 안 세던 때가 있어 여기서 따로 센다."""
import concurrent.futures as cf, datetime as dt, glob, json, os, re, sys, time, urllib.error, urllib.request

GATE = os.environ.get('SEOKS_AI_GATE', 'http://127.0.0.1:8860')
MODEL, IN, OUT = 'gemini-4-neon', 3.0, 15.0
DIR, LOG, N, CAP, WIDE, MINUTES = 'command/credit/사실', 'command/credit/쓴것.jsonl', 12, 7.0, 3, 20
WHO, GOT = '네온(구글 크레딧)', ('맞음', '틀림', '단서', '못 봄')
KST = dt.timezone(dt.timedelta(hours=9))
FORM = '''
위의 답 모양 대신 이렇게 쓴다: 문장마다 한 줄, 맞음도 빠뜨리지 않고, json 줄만 쓴다. 다른 말은 쓰지 않는다.
{"n": 문장 번호, "got": "맞음|틀림|단서|못 봄", "fix": "틀림과 단서일 때 고친 문장", "why": "원문의 숫자나 구절을 짧게", "src": "실제로 연 주소"}
원문은 회사 공시, 회사 발표, 정부 통계를 먼저 연다. 이 글을 옮겨 실은 곳(seoks.app, 까보니)은 근거가 아니다. 글 전체를 읽고 문장의 뜻을 알되, 아래 「이번에 볼 문장」만 판정한다.
'''


def ask(text):
    b = {'contents': [{'role': 'user', 'parts': [{'text': text}]}], 'tools': [{'google_search': {}}, {'url_context': {}}],
         'generationConfig': {'maxOutputTokens': 24000}}
    q = urllib.request.Request(f'{GATE}/google/v1beta/models/{MODEL}:generateContent', data=json.dumps(b).encode(), headers={'content-type': 'application/json', 'x-seoks-app': 'fact'})
    try:
        with urllib.request.urlopen(q, timeout=320) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'통로 {e.code} {e.read(300).decode("utf-8", "replace")[:200]}')
    except (OSError, ValueError) as e:
        raise RuntimeError(f'통로에 닿지 못함({type(e).__name__})')
    c, u = (d.get('candidates') or [{}])[0], d.get('usageMetadata') or {}
    usd = (((u.get('promptTokenCount') or 0) + (u.get('toolUsePromptTokenCount') or 0)) * IN + ((u.get('candidatesTokenCount') or 0) + (u.get('thoughtsTokenCount') or 0)) * OUT) / 1e6
    return ''.join(p.get('text', '') for p in (c.get('content') or {}).get('parts') or [] if not p.get('thought')), usd, len((c.get('groundingMetadata') or {}).get('webSearchQueries') or [])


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
    m, s = f'{dt.datetime.now(KST):%Y-%m}', 0
    try:
        with open(os.path.join(led, LOG), encoding='utf-8') as f:
            for x in f:
                r = json.loads(x) if x.strip() else {}
                if r.get('ai') == WHO and r['at'][:7] == m:
                    s += r.get('usd') or 0
    except OSError:
        pass
    return s


def todo(led):
    return [q for q in sorted(glob.glob(os.path.join(led, DIR, '*.md'))) if not q.endswith('.답.md') and not os.path.exists(q[:-3] + '.답.md')]


def one(led, q, room):
    with open(q, encoding='utf-8') as f:
        head, ss, src = read(f.read())
    nums = list(ss)
    parts = [nums[i:i + N] for i in range(0, len(nums), N)]
    whole = '\n'.join(f'{n}. {s}' for n, s in ss.items())
    t0, usd, seek, got, err = time.time(), 0, 0, {}, None

    def go(p):
        return ask(f'{head}\n{FORM}\n---\n글 전체\n{whole}\n\n출처\n{src}\n\n이번에 볼 문장: {", ".join(map(str, p))}\n')

    with cf.ThreadPoolExecutor(WIDE) as ex:
        for i in range(0, len(parts), WIDE):
            if usd >= room:
                err = '이 달 몫이 다 됨'
                break
            for p, f in [(p, ex.submit(go, p)) for p in parts[i:i + WIDE]]:
                try:
                    t, c, k = f.result()
                    usd, seek = usd + c, seek + k
                    got.update(rows(t, {n: ss[n] for n in p}))
                except RuntimeError as e:
                    err = str(e)
            if err:
                break
    name = os.path.basename(q)[:-3]
    with open(os.path.join(led, LOG), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'what': '올린 글 사실 확인 ' + name, 'ai': WHO, 'usd': round(usd, 4), 'got': f'{len(got)}/{len(ss)}곳의 답', 'left': '문장마다의 판정과 원문 주소', 'search': seek}, ensure_ascii=False) + '\n')
    if err and len(got) < len(ss) * .6:        # 다음 회차에 처음부터 다시
        print(name, '못 마침:', err, f'{usd:.2f}달러')
        return usd, False
    for n in ss:
        got.setdefault(n, {'n': n, 'got': '못 봄', 'fix': '', 'why': '판정이 오지 않음', 'src': ''})
    c = {k: sum(r['got'] == k for r in got.values()) for k in GOT}
    with open(q[:-3] + '.답.md', 'w', encoding='utf-8') as f:
        f.write(f'<!-- 답한 AI: {WHO}, {time.time() - t0:.0f}초, {usd:.2f}달러, 검색 {seek}번 -->\n' + ', '.join(f'{k} {v}' for k, v in c.items()) + '\n\n'
                + '\n'.join(json.dumps(got[n], ensure_ascii=False) for n in sorted(got) if got[n]['got'] != '맞음')
                + '\n\n## 맞다고 본 문장의 원문\n' + '\n'.join(f"- {n}번 {got[n].get('src', '')} {got[n].get('why', '')}" for n in sorted(got) if got[n]['got'] == '맞음') + '\n')
    print(name, c, f'{usd:.2f}달러', f'검색 {seek}번')
    return usd, not err


def main(led, look=False):
    qs = todo(led)
    if look:
        return 1 if qs and spent(led) < CAP else 0
    end = time.time() + MINUTES * 60
    for q in qs:
        room = CAP - spent(led)
        if room <= .1 or time.time() > end:
            print('멈춤: 이 달 몫이나 시간이 다 됨')
            break
        if not one(led, q, room)[1]:
            break
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], 'todo' in sys.argv[2:]))
