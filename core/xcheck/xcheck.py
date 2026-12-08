"""발행 숫자 교차 확인(서버 작업 xcheck — 선생님 지시 2026-11-30 20:09 "발간된 정량적 지표들 정확한지 제미나이·GPT와 다 같이 크로스체크").

req/<날짜>.json(지휘 본부 확인 예약이 씀)의 항목마다 GPT(Codex CLI + 웹 검색)와 Gemini(API + 구글 검색)에게
**발행 값을 보여 주지 않고** 같은 지표의 값을 따로 찾게 한 뒤, 발행 값과 비교해 out/<날짜>.json 에 쓴다.
표준 라이브러리만. 키 값은 출력하지 않는다.

req 모양: {"date": "2026-12-01", "items": [{"id": "paper.spx", "app": "Seok's Paper", "label": "S&P 500 종가",
           "asof": "2026-11-30 (미국 날짜)", "value": 6812.3, "unit": "pt", "tol_pct": 0.3, "tol_abs": null}]}
"""
import datetime as dt, glob, json, os, re, subprocess, sys, tempfile, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
GEM_BASE = 'https://generativelanguage.googleapis.com/v1beta'
GPT_TIMEOUT = int(os.environ.get('XCHECK_GPT_TIMEOUT', '900'))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))


def ask_text(items):
    lines = [f'{i+1}. id={it["id"]} | {it["label"]} | 기준: {it.get("asof", "")} | 단위: {it.get("unit", "")}'
             for i, it in enumerate(items)]
    return ('너는 금융 자료 검증원이다. 아래 지표마다 웹에서 믿을 만한 출처(거래소·발행 기관·주요 금융 매체·FRED·Yahoo Finance 등)를 찾아 '
            '그 기준 시점의 값을 스스로 찾아라. 추측하지 말고, 못 찾으면 value를 null로 둔다. 숫자는 출처에 있는 그대로.\n'
            + '\n'.join(lines) +
            '\n\n마지막 답으로 JSON 하나만 출력하라(설명·코드 울타리 없이): '
            '{"items": [{"id": "...", "value": 숫자 또는 null, "unit": "...", "asof": "출처의 기준 날짜", '
            '"source": "출처 이름", "url": "https://...", "note": "짧은 메모"}]}')


def jfrom(text):
    m = re.search(r'\{.*\}', text or '', re.S)
    return json.loads(m.group(0)) if m else None


def run_gpt(prompt):
    """Codex CLI — 읽기 전용 샌드박스 + 마지막 답(--output-last-message는 CLI가 직접 씀). 서버 Codex가 파일 쓰기를 막는 일(11/30~)을
    피하는 길(news-data reddit_research.py·research_gpt.py와 같은 방식, O-hq-재발방지). 실패하면 종료 코드·끝 줄(토큰 줄 뺌)을 남긴다."""
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    base = ['codex', 'exec', '--skip-git-repo-check', '-s', 'read-only', '-c', 'tools.web_search=true']
    try:
        r = subprocess.run(base + ['--output-last-message', last, prompt], cwd=work, capture_output=True, text=True, timeout=GPT_TIMEOUT)
        if r.returncode != 0 and 'output-last-message' in (r.stderr or ''):
            r = subprocess.run(base + [prompt], cwd=work, capture_output=True, text=True, timeout=GPT_TIMEOUT)
        txt = open(last, encoding='utf-8').read() if os.path.exists(last) else r.stdout
        data = jfrom(txt) or jfrom(r.stdout)
        if not data:
            tail = [l for l in (r.stdout + r.stderr).splitlines() if 'token' not in l.lower() and 'key' not in l.lower()][-4:]
            return {'error': f'JSON 없음(rc={r.returncode}): ' + '\n'.join(tail)[-300:]}
        return data
    except FileNotFoundError:
        return {'error': 'codex 명령 없음'}
    except subprocess.TimeoutExpired:
        return {'error': f'{GPT_TIMEOUT}초 넘음'}
    except Exception as e:
        return {'error': f'{type(e).__name__}: {str(e)[:200]}'}


def gem_req(url, body=None, timeout=240):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def run_gemini(prompt):
    key = os.environ.get('GEMINI_RESEARCH_KEY') or os.environ.get('GEMINI_API_KEY')
    if not key:
        return {'error': 'Gemini 키 없음'}
    try:
        ms = gem_req(f'{GEM_BASE}/models?pageSize=200&key={key}', timeout=30).get('models', [])
        names = [m['name'].split('/', 1)[1] for m in ms if 'generateContent' in (m.get('supportedGenerationMethods') or [])]
    except Exception as e:
        names = []
    def score(n):  # 정확도가 먼저: pro → flash(lite 아님) → 나머지, 숫자 큰 판 먼저
        v = re.findall(r'(\d+(?:\.\d+)?)', n)
        ver = float(v[0]) if v else 0
        tier = 0 if 'pro' in n else 1 if ('flash' in n and 'lite' not in n) else 2
        bad = any(w in n for w in ('image', 'tts', 'audio', 'embedding', 'live', 'thinking-exp', 'learnlm', 'gemma'))
        return (bad, tier, -ver)
    order = sorted([n for n in names if n.startswith('gemini')], key=score)[:4] or ['gemini-2.5-pro', 'gemini-2.5-flash']
    err = ''
    for model in order:
        try:
            body = {'contents': [{'parts': [{'text': prompt}]}], 'tools': [{'google_search': {}}],
                    'generationConfig': {'temperature': 0.1, 'maxOutputTokens': 8192}}
            res = gem_req(f'{GEM_BASE}/models/{model}:generateContent?key={key}', body)
            cand = (res.get('candidates') or [{}])[0]
            txt = ''.join(p.get('text', '') for p in (cand.get('content') or {}).get('parts', []))
            data = jfrom(txt)
            if data:
                data['model'] = model
                return data
            err = f'{model}: JSON 없음'
        except urllib.error.HTTPError as e:
            err = f'{model}: HTTP {e.code}'
        except Exception as e:
            err = f'{model}: {type(e).__name__}'
    return {'error': err}


def num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r'-?\d[\d,]*\.?\d*', str(v))
    return float(m.group(0).replace(',', '')) if m else None


def close(a, b, it):
    if a is None or b is None:
        return None
    if it.get('tol_abs') is not None:
        return abs(a - b) <= float(it['tol_abs'])
    tol = float(it.get('tol_pct', 0.3))
    return abs(a - b) <= abs(b) * tol / 100 + 1e-9


def code_first(req):
    """수치 자동화 6(12/9 B): 코드 대조 먼저 — 항목에 series(브리프 토큰 몸통, 예 'spx|last|num2')가 있으면 core/tools/numcheck.py가
    공동 풀로 판정한다. 코드가 '맞음'으로 가린 항목은 GPT·제미나이에 보내지 않는다(토큰 절약). 틀림·풀에 없음·series 없는 항목만 웹 확인.
    numcheck를 못 불러오면(풀 없음 등) 전부 웹 확인으로 — 예전과 같음."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
        import numcheck
        rows, left = numcheck.xcheck_code(req)
    except Exception as e:  # 코드 대조가 깨져도 교차 확인은 멈추지 않는다
        print('코드 대조 건너뜀:', type(e).__name__, str(e)[:160])
        return {}, list(req.get('items', []))
    return {r['id']: r for r in rows}, left


def build(req, gem, gpt, t0, code=None):
    """gpt가 None이면 아직 대기(Gemini만으로 먼저 판정). code = code_first의 {id: 코드 판정}."""
    items = req.get('items', [])
    code = code or {}
    gi = {x.get('id'): x for x in ((gpt or {}).get('items') or [])}
    mi = {x.get('id'): x for x in (gem.get('items') or [])}
    rows = []
    for it in items:
        c = code.get(it['id'])
        if c and c.get('verdict') == '맞음':
            rows.append({'id': it['id'], 'app': it.get('app'), 'label': it['label'], 'published': num(it.get('value')),
                         'code': c.get('pool'), 'code_asof': c.get('pool_asof'), 'by': 'code', 'verdict': '맞음'})
            continue
        pub = num(it.get('value'))
        g, m = gi.get(it['id'], {}), mi.get(it['id'], {})
        gv, mv = num(g.get('value')), num(m.get('value'))
        cg, cm = close(pub, gv, it), close(pub, mv, it)
        got = [c for c in (cg, cm) if c is not None]
        verdict = ('확인 못 함' if not got else '맞음' if all(got) else '틀림 의심' if not any(got) else '갈림')
        rows.append({'id': it['id'], 'app': it.get('app'), 'label': it['label'], 'published': pub,
                     'gpt': gv, 'gpt_src': g.get('source'), 'gpt_url': g.get('url'), 'gpt_asof': g.get('asof'),
                     'gemini': mv, 'gemini_src': m.get('source'), 'gemini_url': m.get('url'), 'gemini_asof': m.get('asof'),
                     'code': (c or {}).get('pool'), 'code_verdict': (c or {}).get('verdict'), 'code_why': (c or {}).get('why'),
                     'verdict': verdict})
    return {'date': req.get('date'), 'started': t0.isoformat(timespec='seconds'),
            'finished': dt.datetime.now(KST).isoformat(timespec='seconds'),
            'gpt_state': '대기' if gpt is None else ('오류' if gpt.get('error') else 'ok'),
            'gpt_error': (gpt or {}).get('error'), 'gemini_error': gem.get('error'), 'gemini_model': gem.get('model'),
            'gemini_raw': {k: v for k, v in gem.items() if k != 'model'},
            'summary': {v: sum(r['verdict'] == v for r in rows) for v in ('맞음', '갈림', '틀림 의심', '확인 못 함')},
            'by_code': sum(1 for r in rows if r.get('by') == 'code'),
            'rows': rows}


def push_now(msg):
    """서버(실행기 안)에서만: Gemini 결과를 GPT를 기다리지 않고 바로 올린다. 실패해도 계속(마지막 커밋은 실행기가)."""
    if not os.environ.get('RUNNER_JOB'):
        return
    g = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, timeout=120)
    g('add', 'core/xcheck/out')
    if g('diff', '--cached', '--quiet').returncode == 0:
        return
    g('commit', '-qm', msg)
    g('pull', '--rebase', '-q', 'origin', 'main')
    r = g('push', '-q', 'origin', 'HEAD:main')
    print('Gemini 먼저 올림' if r.returncode == 0 else 'Gemini 먼저 올리기 실패(마지막에 실행기가 올림)')


def main():
    """순서(O-hq-12월2일준비 ⑪, 12/1): Gemini 먼저 → out/<날짜>.json(gpt_state '대기')을 바로 올림 → GPT(Codex) 결과가 오면 덧붙여 다시 씀.
    out이 '대기'로 남아 있으면(지난번 GPT가 중간에 끊김) 다음 실행에서 Gemini 결과는 그대로 두고 GPT만 다시."""
    only_gem = '--gemini-only' in sys.argv
    todo = []
    for p in sorted(glob.glob(os.path.join(HERE, 'req', '*.json'))):
        op = os.path.join(HERE, 'out', os.path.basename(p))
        old = json.load(open(op, encoding='utf-8')) if os.path.exists(op) else None
        if old is None or (old.get('gpt_state') == '대기' and not only_gem):
            todo.append((p, op, old))
    if not todo:
        print('할 일 없음')
        return
    for p, op, old in todo:
        req = json.load(open(p, encoding='utf-8'))
        code, left = code_first(req)
        t0 = dt.datetime.now(KST)
        if not left:  # 코드가 전부 가림 — 웹 확인 없이 끝
            out = build(req, {}, {}, t0, code)
            out['gpt_state'] = '불필요(코드 대조로 끝)'
            json.dump(out, open(op, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(os.path.basename(p), '코드 대조만으로 끝:', out['summary'])
            continue
        prompt = ask_text(left)
        if old and old.get('gemini_raw') is not None:
            gem = dict(old['gemini_raw'], model=old.get('gemini_model'))
        else:
            gem = run_gemini(prompt)
            first = build(req, gem, None, t0, code)
            json.dump(first, open(op, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(os.path.basename(p), 'Gemini 먼저:', first['summary'], 'gemini오류 ' + str(gem.get('error')) if gem.get('error') else '')
            push_now(f"교차 확인 {req.get('date')} — Gemini 먼저(GPT 대기)")
        if only_gem:
            continue
        gpt = run_gpt(prompt)
        out = build(req, gem, gpt, t0, code)
        json.dump(out, open(op, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(os.path.basename(p), out['summary'], 'gpt오류 ' + str(gpt.get('error'))[:200] if gpt.get('error') else 'GPT 덧붙임')


if __name__ == '__main__':
    main()
