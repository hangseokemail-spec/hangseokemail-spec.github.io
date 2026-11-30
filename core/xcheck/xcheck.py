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
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    base = ['codex', 'exec', '--skip-git-repo-check', '-s', 'read-only', '-c', 'tools.web_search=true']
    try:
        r = subprocess.run(base + ['--output-last-message', last, prompt], cwd=work, capture_output=True, text=True, timeout=1200)
        if r.returncode != 0 and 'output-last-message' in (r.stderr or ''):
            r = subprocess.run(base + [prompt], cwd=work, capture_output=True, text=True, timeout=1200)
        txt = open(last, encoding='utf-8').read() if os.path.exists(last) else r.stdout
        data = jfrom(txt) or jfrom(r.stdout)
        if not data:
            return {'error': 'JSON 없음: ' + '\n'.join((r.stdout + r.stderr).splitlines()[-4:])[-300:]}
        return data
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


def main():
    reqs = sorted(glob.glob(os.path.join(HERE, 'req', '*.json')))
    todo = [p for p in reqs if not os.path.exists(os.path.join(HERE, 'out', os.path.basename(p)))]
    if not todo:
        print('할 일 없음')
        return
    for p in todo:
        req = json.load(open(p, encoding='utf-8'))
        items = req.get('items', [])
        prompt = ask_text(items)
        t0 = dt.datetime.now(KST)
        gpt, gem = run_gpt(prompt), run_gemini(prompt)
        gi = {x.get('id'): x for x in (gpt.get('items') or [])}
        mi = {x.get('id'): x for x in (gem.get('items') or [])}
        rows, bad = [], 0
        for it in items:
            pub = num(it.get('value'))
            g, m = gi.get(it['id'], {}), mi.get(it['id'], {})
            gv, mv = num(g.get('value')), num(m.get('value'))
            cg, cm = close(pub, gv, it), close(pub, mv, it)
            got = [c for c in (cg, cm) if c is not None]
            verdict = ('확인 못 함' if not got else '맞음' if all(got) else '틀림 의심' if not any(got) else '갈림')
            if verdict in ('틀림 의심', '갈림'):
                bad += 1
            rows.append({'id': it['id'], 'app': it.get('app'), 'label': it['label'], 'published': pub,
                         'gpt': gv, 'gpt_src': g.get('source'), 'gpt_url': g.get('url'), 'gpt_asof': g.get('asof'),
                         'gemini': mv, 'gemini_src': m.get('source'), 'gemini_url': m.get('url'), 'gemini_asof': m.get('asof'),
                         'verdict': verdict})
        out = {'date': req.get('date'), 'started': t0.isoformat(timespec='seconds'),
               'finished': dt.datetime.now(KST).isoformat(timespec='seconds'),
               'gpt_error': gpt.get('error'), 'gemini_error': gem.get('error'), 'gemini_model': gem.get('model'),
               'summary': {v: sum(r['verdict'] == v for r in rows) for v in ('맞음', '갈림', '틀림 의심', '확인 못 함')},
               'rows': rows}
        json.dump(out, open(os.path.join(HERE, 'out', os.path.basename(p)), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(os.path.basename(p), out['summary'], 'gpt오류' if gpt.get('error') else '', 'gemini오류' if gem.get('error') else '')


if __name__ == '__main__':
    main()
