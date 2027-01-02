#!/usr/bin/env python3
"""곧 사라질 API 크레딧을 두고두고 남는 일에 쓰기 (2026-12-31 석스님).
말씀: "리셋전에 다써", "마감시한 다가오면 우선적으로 먼저 빠르게 해야 하는 일들에 써", "낭비해서 의미없는 곳에 쓰진 말고",
      "1원칙은 두고두고 써먹을 수 있는 뭔가 남는일에 쓰는거야".

  python3 ask_credit.py <장부 폴더> [todo]
일감 목록은 장부 command/credit/일감.json. 위에서부터 꺼내고 「남는 것」이 비면 하지 않는다. 일감이 없으면 아무것도 안 쓰고 끝난다.
하루 몫 = 남은 크레딧 ÷ 사라지는 날까지 남은 날. 급한 일(urgent)은 그 몇 배까지 앞당긴다(남은 돈이 끝까지 가게 다음 날 몫이 저절로 줄어든다).
오픈AI와 클로드는 나란히 돈다. 클로드는 통로가 고르는 키(A부터)의 크레딧이 남았을 때만. 크레딧은 만료일로 끊고, renew가 있으면 그날 새로 찬 것으로 본다. 서버 AI 통로(core/ai_gate)의 credit 앱으로만 묻고, 통로가 회사마다 한도를 지킨다. 쓴 돈과 나온 것은 장부 command/credit/쓴것.jsonl."""
import concurrent.futures as cf, datetime as dt, glob, json, os, re, sys, threading, time, urllib.error, urllib.request

GATE = os.environ.get('SEOKS_AI_GATE', 'http://127.0.0.1:8860')
LEDGER = os.environ.get('GATE_LEDGER', '/srv/seoks/state/ai-gate/ledger')
KST = dt.timezone(dt.timedelta(hours=9))
LIST, LOG, MINUTES, WIDE = 'command/credit/일감.json', 'command/credit/쓴것.jsonl', 16, 6
KEEP = 5      # 우리 셈이 조금 틀려도 크레딧을 넘겨 돈을 내지 않게 남겨 두는 달러
ASTRA, OPUS = 'gpt-6.3-astra', 'judge'


def now():
    return dt.datetime.now(KST)


def http(path, body=None, timeout=320):
    q = urllib.request.Request(GATE + path, data=None if body is None else json.dumps(body).encode(), headers={'content-type': 'application/json', 'x-seoks-app': 'credit'})
    try:
        with urllib.request.urlopen(q, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'통로 {e.code} {e.read(300).decode("utf-8", "replace")[:160]}')
    except (OSError, ValueError) as e:
        raise RuntimeError(f'통로에 닿지 못함({type(e).__name__})')


def ask(engine, text, web=0):
    if engine == 'openai':
        more = {'tools': [{'type': 'web_search'}], 'max_tool_calls': min(int(web), 40)} if web else {}      # 검색 한 번 0.01달러는 통로가 안 세어 횟수로 막는다
        d = http('/openai/v1/responses', {'model': ASTRA, 'input': text, 'reasoning': {'effort': 'medium'}, 'max_output_tokens': 24000, **more})
        out = ''.join(p.get('text', '') for o in d.get('output') or [] if o.get('type') == 'message' for p in o.get('content') or [] if p.get('type') == 'output_text')
        whole = d.get('status') == 'completed'
    else:
        d = http('/v1/messages', {'model': OPUS, 'max_tokens': 16000, 'messages': [{'role': 'user', 'content': text}]})
        out = ''.join(c.get('text', '') for c in d.get('content') or [] if c.get('type') == 'text')
        whole = d.get('stop_reason') in ('end_turn', 'stop_sequence')
    if not whole or not out.strip():
        raise RuntimeError('답이 덜 옴')
    return out


# ── 얼마나 써도 되나 ──
def used_today(engine, app=None, key=None):
    t, s = now(), 0
    try:
        with open(os.path.join(LEDGER, f'{t:%Y-%m}.jsonl'), encoding='utf-8') as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if r.get('engine', 'claude') == engine and r['at'][:10] == f'{t:%Y-%m-%d}' and (not app or r.get('app') == app) and (not key or r.get('key') == key):
                    s += r.get('usd') or 0
    except OSError:
        pass
    return s


def quota(left, end, urgent, used):
    """오늘 더 써도 되는 돈. left는 지금 남은 돈(오늘 쓴 것은 이미 빠짐)."""
    days = max(1, (end - now()).total_seconds() / 86400)
    return max(0, min(left, (left + used) / days * urgent - used))


def turned(p):
    """만료일이 지났으면 새로 찬 크레딧으로 본다(renew달러, 달마다). 실제로 안 찼으면 회사가 거절하고, 그 회차는 멈춘다."""
    p, end = dict(p), dt.datetime.fromisoformat(p['end'])
    while p.get('renew') and end <= now():
        y, m = end.year + end.month // 12, end.month % 12 + 1
        p.update(seen=end.isoformat(), left=p['renew'])
        end = end.replace(year=y, month=m)
    p['end'] = end.isoformat()
    return p


def purses(status, plan, urgent):
    """{회사: 오늘 더 써도 되는 돈}. 목록에 없는 충전금은 쓰지 않는다.
    오픈AI·구글처럼 한 회사에 크레딧이 여럿이면 지갑마다 사라지는 날로 몫을 내어 더한다(1/2: 앞 지갑이 비면 뒤 지갑이 안 쓰이던 것).
    클로드는 통로가 키를 고르므로 앞의 것 하나만 본다."""
    out, more = {}, {}
    for p in map(turned, plan):
        x = next((x for x in status.get('items') or [] if x.get('id') == p['id']), None)
        end, eng = dt.datetime.fromisoformat(p['end']), p['engine']
        if not p.get('ok'):
            continue
        if eng == 'claude':
            if not x or eng in out or x.get('used_month', 0) >= p.get('month_cap', 200):
                continue                       # 통로도 이 키를 건너뛰고 다음 키로 간다
            out[eng] = round(quota(p['left'] - spent_after(p) - KEEP, end, urgent, used_today(eng, key=p.get('key'))), 2) if end > now() else 0
            continue
        if x:
            if not x.get('usable') or not isinstance(x.get('left'), (int, float)):
                continue
            left = x['left']
        elif p.get('seen') and isinstance(p.get('left'), (int, float)):
            # 통로의 credits.json에 아직 없는 새 크레딧: 받은 뒤 이 회사에 쓴 돈을 모두 뺀다(덜 남은 쪽으로 셈)
            left = max(0, p['left'] - spent_since(eng, p['seen']))
        else:
            continue
        more.setdefault(eng, []).append((end, left))
    for eng, w in more.items():
        w = sorted((x for x in w if x[0] > now()), key=lambda x: x[0])
        used, share, keep = used_today(eng), 0, KEEP
        spare = max(0, sum(x[1] for x in w) - KEEP)
        cut = []
        for end, left in reversed(w):          # 남겨 둘 돈은 가장 늦게 사라지는 지갑에서
            k = min(keep, left)
            keep -= k
            cut.append((end, left - k))
        add = used                             # 오늘 쓴 돈은 먼저 사라지는 지갑에서 나갔다
        for end, left in reversed(cut):
            if left <= 0:
                continue
            share += (left + add) / max(1, (end - now()).total_seconds() / 86400) * urgent
            add = 0
        out[eng] = round(max(0, min(spare, share - used)), 2)
    return out


def spent_since(engine, since):
    """since 뒤로 통로가 이 회사에 쓴 돈"""
    a, s = dt.datetime.fromisoformat(since), 0
    for m in sorted({a.strftime('%Y-%m'), now().strftime('%Y-%m')}):
        try:
            with open(os.path.join(LEDGER, m + '.jsonl'), encoding='utf-8') as f:
                for ln in f:
                    try:
                        r = json.loads(ln)
                    except ValueError:
                        continue
                    if r.get('engine', 'claude') == engine and str(r.get('at')) >= since:
                        s += r.get('usd') or 0
        except OSError:
            pass
    return s


def spent_after(p):
    """남은 돈을 서버가 못 보는 회사(클로드): 화면에서 본 값에서 그 뒤 그 키로 쓴 돈을 뺀다."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
    import claude_api as CA
    a = dt.datetime.fromisoformat(p['seen'])
    months = {a.strftime('%Y-%m'), now().strftime('%Y-%m')}
    return sum(float(r.get('usd') or 0) for m in months for r in CA.rows(m) if r.get('key') == p.get('key') and str(r.get('at')) >= p['seen'])


# ── 일감 ──
def questions(led, it):
    """아직 답이 없는 물음 파일들. 뒤에서부터 꺼내 구독 아스트라(앞에서부터)와 만나지 않게 한다."""
    out = []
    if not os.path.isdir(os.path.join(led, it['folder'])):   # 1/1: 서버 sask 사본은 jobs.json repos.seoks-ledger.own_only 폴더만 펼친다
        print(it.get('name'), f"폴더 {it['folder']} 가 사본에 없음 — 서버면 jobs.json own_only의 sask 목록에 더할 것")
    for q in sorted(glob.glob(os.path.join(led, it['folder'], '*.md')), reverse=True):
        b = q[:-3]
        if not b.endswith('.답') and not os.path.exists(b + '.답.md') and not os.path.exists(b + '.크레딧못함.txt'):
            out.append(b)
    return out


def ordered(qs, it, engine):
    """일감의 order(파일 이름 앞글자 묶음, 급한 것부터)와 only(그 회사가 맡는 묶음)를 지킨다."""
    who, order = (it.get('only') or {}).get(engine), it.get('order') or []
    name = os.path.basename
    qs = [b for b in qs if not who or name(b).startswith(tuple(who))]
    return sorted(qs, key=lambda b: next((i for i, x in enumerate(order) if name(b).startswith(x)), len(order)))


def tripped(led, it, engine):
    """오늘 이 일감에서 이 회사가 답을 절반 넘게 놓친 물음이 있으면 그날은 그만 묻는다(돈만 나가는 되풀이를 막는다)."""
    who = '오픈AI' if engine == 'openai' else '클로드'
    try:
        with open(os.path.join(led, LOG), encoding='utf-8') as f:
            rs = [json.loads(x) for x in f if x.strip()]
    except OSError:
        return False
    for x in rs:
        m = re.match(r'(\d+)/(\d+)', str(x.get('got')))      # 네온 사실 확인은 다른 모양의 줄을 남긴다(1/1 여기서 멈춰 아무것도 못 물음)
        if not m:
            continue
        a, b = map(int, m.groups())
        if x['at'][:10] == f'{now():%Y-%m-%d}' and x['what'].startswith(it['name'] + ' ') and who in x['ai'] and a < b * 0.6 and x['usd'] > 0.1:
            return True
    return False


def split(text):
    """회사 여럿을 한 물음에 담은 것은 회사마다 나눠 묻는다. 한 번이 짧아 끊기지 않고 답도 깊다."""
    m = re.search(r'(## 회사\n)((?:- .+\n)+)', text)
    if not m:
        return [('', text)]
    return [(ln[2:].split()[0], text[:m.start(2)] + ln + '\n' + text[m.end(2):]) for ln in m[2].strip().splitlines()]


def rules(t):
    b = re.findall(r'```json\s*(.*?)```', t, re.S)
    r = json.loads(b[-1])
    if not isinstance(r, list) or not r or not all(isinstance(x, dict) and x.get('t') and x.get('expr') for x in r):
        raise ValueError('규칙이 없음')
    return r


def join(parts):
    """회사별 답을 한 장으로. 규칙 배열은 하나로 모은다(셈하는 코드가 마지막 배열을 읽는다)."""
    if len(parts) == 1 and not parts[0][0]:
        return parts[0][1].strip() + '\n'
    alls, body = [], []
    for name, t in parts:
        alls += rules(t)
        body.append(f'## {name}\n' + re.sub(r'```json\s*.*?```', '', t, flags=re.S).strip())
    return '\n\n'.join(body) + '\n\n```json\n' + json.dumps(alls, ensure_ascii=False, indent=1) + '\n```\n'


def one(led, it, b, engine):
    with open(b + '.md', encoding='utf-8') as f:
        qs = split(f.read())
    t0, before = time.time(), used_today(engine, 'credit')

    def go(q):
        for i in range(2):
            try:
                t = ask(engine, q[1], it.get('calls') or 10) if it.get('web') is True and engine == 'openai' else ask(engine, q[1])      # web은 원문을 찾아야 하는 물음, 오픈AI만. calls는 한 물음에 여는 횟수
                if q[0]:
                    rules(t)
                return q[0], t
            except (RuntimeError, ValueError, IndexError) as e:
                err = e
                if re.search('40[12]|덜 옴|50[34]', str(e)):      # 길어서 끊긴 것은 다시 물어도 또 끊긴다(12/31 오퍼스가 15달러를 버림)
                    break
        return q[0], err

    with cf.ThreadPoolExecutor(WIDE) as ex:
        got = list(ex.map(go, qs))
    good, bad = [g for g in got if isinstance(g[1], str)], [g for g in got if not isinstance(g[1], str)]
    usd = round(used_today(engine, 'credit') - before, 4)
    stop = any(re.search(r'40[12]|닿지 못함', str(g[1])) for g in bad)      # 돈이나 통로 문제: 물음 탓이 아니니 표시하지 않고 멈춘다
    who = '아스트라(오픈AI 크레딧)' if engine == 'openai' else '오퍼스(클로드 크레딧)'
    name = os.path.basename(b)
    if good and len(good) >= len(got) * 0.6:
        miss = f', 못 받은 회사 {" ".join(g[0] for g in bad)}' if bad else ''
        with open(b + '.답.md', 'w', encoding='utf-8') as f:
            f.write(f'<!-- 답한 AI: {who}, {time.time() - t0:.0f}초, {usd:.2f}달러{miss} -->\n' + join(good))
    elif not stop:
        with open(b + '.크레딧못함.txt', 'w', encoding='utf-8') as f:
            f.write(re.sub(r'\s+', ' ', '; '.join(f'{g[0]} {type(g[1]).__name__}: {g[1]}' for g in bad))[:600] + '\n')
    os.makedirs(os.path.dirname(os.path.join(led, LOG)), exist_ok=True)
    with open(os.path.join(led, LOG), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': now().isoformat(timespec='seconds'), 'what': it['name'] + ' ' + name, 'ai': who, 'usd': usd, 'got': f'{len(good)}/{len(got)}곳의 답', 'left': it['keep']}, ensure_ascii=False) + '\n')
    print(name, who, f'{len(good)}/{len(got)}', f'{usd}달러', f'{time.time() - t0:.0f}초')
    return bool(good) or not stop


def work(led):
    with open(os.path.join(led, LIST), encoding='utf-8') as f:
        d = json.load(f)
    items = [x for x in d['items'] if x.get('on') and str(x.get('keep') or '').strip() and questions(led, x)]
    return d, sorted(items, key=lambda x: x.get('due') or '9999')


def main(led, todo=False):
    d, items = work(led)
    if todo:
        return 1 if items else 0
    end, lock, taken = time.time() + MINUTES * 60, threading.Lock(), set()

    def run(engine):
        for it in items:
            if engine not in it.get('engines', [engine]):
                continue
            while time.time() < end:
                if tripped(led, it, engine):
                    print(engine, '오늘 답을 많이 놓쳐 이 일감은 쉼')
                    break
                can = purses(http('/status', timeout=20), d['credits'], it.get('urgent', 1)).get(engine, 0)
                if can < it.get('about_usd', 1):
                    return print(engine, '오늘 쓸 몫이 없음', can)
                with lock:
                    b = next((b for b in ordered(questions(led, it), it, engine) if b not in taken), None)
                    taken.add(b)
                if not b:
                    break
                if not one(led, it, b, engine):
                    return print(engine, '답을 못 받아 멈춤')

    with cf.ThreadPoolExecutor(2) as ex:
        for f in [ex.submit(run, e) for e in ('claude', 'openai')]:
            f.result()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], 'todo' in sys.argv[2:]))
