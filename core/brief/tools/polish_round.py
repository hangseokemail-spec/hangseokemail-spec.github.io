#!/usr/bin/env python3
"""윤문 한 바퀴 — 제미나이·뮤즈·피클에게 나란히 맡기고, 제때 온 것만 넣고, 늦게 온 것은 나간 판을 고친다.

석스님 2026-12-27 "이거 제미나이도 의뢰해.. 시간안에 안오면 일단 빼고 올리고 나중에 업데이트해.. 그리고 애들한테 주기적으로 이거 하라고
예약을 걸어두라고 해..이거랑 석코노미 둘다" · "윤문팀이 글자정렬도 보라고 해"

    auto                                                        지금 시각에 맞는 원고를 대기판에서 연다(서버 polish-open: 화~토 06:45 front · 07:20 judge · 08:42 page, 토 11:20 week)
    open  --stage front|judge|week|page --date D [--src 파일…]  읽을 원고를 core/polish/read/에 두고 제미나이 일감을 만든다(커밋·푸시는 부른 쪽)
    fetch                                                       드라이브 'AI/Seoks App/윤문 답'에 온 문서를 넣는다(서버 polish-fetch)
    put   --stage S --date D --pick 고른글.json --into 파일…    고른 것({path: 고친 글})을 초안·대기판에서 원문과 똑같은 칸에 넣는다
    take  --stage S --date D --who muse|pickle --file 답.txt    메일·드라이브로 온 답을 넣는다(JSON이 글에 섞여 있어도 찾는다)
    show  --stage S --date D                                    온 답을 칸마다 모아 보여 준다(숫자가 달라지는 제안은 뺀다)
    late  --date D [--write 고친글.json]                         늦은 답을 나간 판의 칸에 맞춰 준다 → 보고 고른 뒤 polish_pub.py apply
    status --date D                                              누가 언제 답했나(끝 코드 1 = 안 온 답 있음)

원고 자리(늘 같은 주소, 뮤즈·피클이 예약으로 읽는다): core/polish/read/{brief-front,brief-judge,seokonomy,page}.md
답: 드라이브 `AI/Seoks App/윤문 답`에 `[윤문답] muse 윤문-<YYYYMMDD>-<stage>`(안 되면 석스님 메일 `[결과:muse] …`), 본문은 {"items":[{"path","after","why"}],"layout":[…]}.
기한: front 07:35 · judge 07:55 · page 09:00 · week 토 21:30. 기한이 되면 온 것만 넣고 나간다.
원고에 넣지 않는 것: 보유 종목·비중·비공개 자료(앞으로 공개될 판의 글만). 기록: core/brief/polish/round/<YYYYMMDD>-<stage>.json
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import polish as P      # noqa: E402
import polish_pub as Q  # noqa: E402
sys.path.insert(0, os.path.join(P.ROOT, 'core', 'polish'))
import must  # noqa: E402

ROOT = P.ROOT
A = P.A      # polish.arg()와 같은 목록 — auto·fetch가 여기에 날짜를 더한다
READ = os.path.join(ROOT, 'core', 'polish', 'read')
LOG = os.path.join(ROOT, 'core', 'brief', 'polish', 'round')
STAGE = {'front': ('brief-front', '07:35', '석스 브리프 핫이슈·증권가'), 'judge': ('brief-judge', '07:55', '석스 브리프 총평·판단'),
         'week': ('seokonomy', '토 21:30', '석코노미'), 'page': ('page', '09:00', '나간 화면')}
WHO = ('gemini', 'muse', 'pickle')
PAGES = {'page': 'https://seoks.app/brief/', 'week': 'https://seoks.app/seokonomy/'}
# 비공개가 섞이면 원고를 만들지 않는다
PRIVATE = re.compile(r'보유\s?비중|내 계좌|평단|보유 종목|평가 ?손익')

RULE = """# {title} 윤문 원고 · {date} 판
- 번호: 윤문-{day}-{stage}
- 기한: {due}(늦어도 보내 주세요. 나간 뒤에 고쳐 넣습니다)
- 답: 구글 드라이브 `AI/Seoks App/윤문 답` 폴더에 문서 하나. 제목 `[윤문답] muse 윤문-{day}-{stage}` 또는 `[윤문답] pickle 윤문-{day}-{stage}`. 드라이브가 안 되면 hangseokemail@gmail.com 으로 메일(제목 `[결과:muse] 윤문-{day}-{stage}`)
- 본문: JSON 하나. {{"items": [{{"path": "아래 자리 그대로", "after": "고친 칸 전체", "why": "까닭 한 줄"}}], "layout": [{{"where": "화면 자리", "problem": "무엇이 어긋나 보이나"}}], "check": {{"M01": "없음" 또는 "고침: 무엇을", …}}}}. **check는 꼭 채운다**

## 할 일
1. 소리 내어 읽었을 때 걸리는 문장만 고친다. 잘 읽히는 칸은 넣지 않는다.
2. 숫자, 날짜, `⟦…⟧`·`{{{{n1}}}}` 같은 자리표, 회사 이름, 조건, 판단의 방향과 세기는 그대로 둔다. 새 사실을 더하지 않는다.
3. 100자가 넘는 문장은 나눈다. "바로잡는다", "이 판단은", "어제 우리는"처럼 글쓴이가 자기 글을 말하는 문장은 바뀐 사실만 남긴다.
4. 신문에 실리는 문어체로 쓴다. 말하듯 쓴 곳을 찾아 고친다("법이 될 가능성" → "법률로 확정될 가능성", "허가가 끝난다" → "허가가 만료된다", "적다는 게" → "적다는 점이", "좀 더" → "조금 더"). 문장 끝은 "~다". "하향 조정", "~로 인해" 같은 보고서 말로 바꾸지는 않는다.
5. {look}

{must}

{habits}

## 원고
"""
LOOK = {'page': '화면을 볼 수 있으면 {url} 을 휴대폰 폭(390)과 넓은 화면(1194)에서 열어 글자 정렬을 본다: 낱말 사이가 벌어진 줄, 한 글자만 떨어진 줄, 들쭉날쭉한 오른쪽 끝, 잘린 글자. 넓은 화면은 1376×1032에서도 열어 일정 단추를 하나씩 눌러 보고, 칸 아래나 줄 오른쪽이 비어 보이는 곳, 기업 이름을 눌렀을 때 TOP100의 다른 기업이 열리는 곳도 적는다. 못 보면 "layout"은 비운다.',
        'week': '일요일 07:00 뒤에는 {url} 화면의 글자 정렬도 본다: 벌어진 낱말 사이, 한 글자만 떨어진 줄, 잘린 글자, 비어 보이는 칸.',
        '': '글자 정렬은 나간 뒤 원고 「나간 화면」(core/polish/read/page.md)에서 본다. 여기서는 "layout"을 비운다.'}


def day():
    return P.arg('--date').replace('-', '')


def log_path(stage):
    return os.path.join(LOG, f'{day()}-{stage}.json')


def hold_srcs(stage):
    d = P.arg('--date')
    if stage == 'week':
        return [os.path.join(ROOT, 'core', 'seokonomy', 'hold', d, 'seokonomy.json')]
    h = os.path.join(ROOT, 'core', 'brief', 'hold', d)
    return [os.path.join(h, 'front.json')] + ([os.path.join(h, 'brief.json')] if stage == 'judge' else [])


def cells_of(stage, srcs):
    if stage == 'page':
        return [(p, t) for p, _, t in Q.cells(P.jload(Q.ed_path(P.arg('--date'))) or {})]
    if stage == 'week':
        sys.path.insert(0, os.path.join(ROOT, 'core', 'polish'))
        import voice
        return voice.items(P.jload(srcs[0]) or {})
    its = P.items_of(srcs)
    top = ('front.summary', 'front.meaning', 'brief.')   # 총평과 판단은 07:13 무렵에야 대기판에 든다
    if stage in ('front', 'judge') and any(os.path.basename(s) == 'front.json' for s in srcs):
        its = [(p, t) for p, t in its if p.startswith(top) == (stage == 'judge')]
    return its


def cmd_open():
    stage, srcs = P.arg('--stage'), P.args_after('--src')
    if not srcs and stage != 'page':
        srcs = hold_srcs(stage)
    if any(not os.path.exists(x) for x in srcs):
        print('대기판이 아직 없음:', *[os.path.relpath(x, ROOT) for x in srcs if not os.path.exists(x)])
        return 0 if '--auto' in A else 1
    name, due, title = STAGE[stage]
    due = P.arg('--due') or due
    its = cells_of(stage, srcs)
    if not its:
        print('원고에 글 칸이 없음')
        return 1
    hit = [(p, m.group(0)) for p, t in its for m in [PRIVATE.search(t)] if m]
    if hit:
        print('비공개로 보이는 말이 있어 원고를 만들지 않음:', hit[:5])
        return 2
    sys.path.insert(0, os.path.join(ROOT, 'core', 'polish'))
    import plain
    look = LOOK.get(stage, LOOK['']).format(url=PAGES.get(stage, ''))
    os.makedirs(READ, exist_ok=True)
    out = os.path.join(READ, f'{name}.md')
    head = RULE.format(title=title, date=P.arg('--date'), day=day(), stage=stage, due=due, look=look, habits=plain.repeated(6), must=must.text('화면' if stage == 'page' else '글'))
    open(out, 'w', encoding='utf-8').write(head + '\n'.join(json.dumps({'path': p, 'text': t}, ensure_ascii=False) for p, t in its) + '\n')
    old = P.jload(log_path(stage)) or {}
    P.jsave(log_path(stage), {'stage': stage, 'date': P.arg('--date'), 'opened': P.now().isoformat(timespec='minutes'), 'due': due, 'src': [os.path.relpath(os.path.abspath(s), ROOT) for s in srcs],
                              'got': old.get('got') or {}, 'items': [{'path': p, 'before': t} for p, t in its]})
    if '--no-gemini' not in A:
        rid = f'{day()}-gem-round-{stage}'
        P.jsave(os.path.join(P.REQ, f'{rid}.json'), {
            'id': rid, 'to': 'gemini', 'rules': 'polish', 'want': 'json', 'timeout_min': 14, 'api_fallback': False, 'due': due if ':' in due and ' ' not in due else '',
            'title': f'{title} 윤문 {P.arg("--date")}', 'use': '윤문 한 바퀴(polish_round.py) — 숫자·판단은 그대로',
            'prompt': P.GUIDE + '\n'.join(json.dumps({'path': p, 'text': t}, ensure_ascii=False) for p, t in its), 'n_items': len(its), 'made': P.now().isoformat(timespec='minutes')})
    print(f'원고 {os.path.relpath(out, ROOT)} · 글 칸 {len(its)} · {sum(len(t) for _, t in its)}자 · 기한 {due}')
    return 0


def parse(txt):
    """글에 섞인 JSON에서 items·layout을 찾는다."""
    txt = re.sub(r'```(?:json)?', '', txt)
    dec = json.JSONDecoder()
    for m in re.finditer(r'[\[{]', txt):
        try:
            x, _ = dec.raw_decode(txt[m.start():])
        except ValueError:
            continue
        if isinstance(x, list) and x and isinstance(x[0], dict) and 'path' in x[0]:
            return {'items': x}
        if isinstance(x, dict) and ('items' in x or 'layout' in x):
            return x
        if isinstance(x, dict) and isinstance(x.get('result'), dict):
            return x['result']
    return None


def cmd_take():
    stage, who = P.arg('--stage'), P.arg('--who')
    log = P.jload(log_path(stage))
    if not log or who not in WHO:
        print('열린 바퀴가 없거나 이름이 틀림')
        return 1
    f = P.arg('--file')
    r = parse(sys.stdin.read() if f == '-' else open(f, encoding='utf-8').read())
    if r is None:
        print('답에서 JSON을 못 찾음')
        return 1
    put_answer(stage, who, log, r)
    return 0


def put_answer(stage, who, log, r):
    log['got'][who] = {'at': P.arg('--at') or P.now().isoformat(timespec='minutes'), 'items': [x for x in r.get('items') or [] if isinstance(x, dict) and x.get('path') and isinstance(x.get('after'), str)],
                       'layout': r.get('layout') or [], 'check': r.get('check') or {}}
    kind = '화면' if stage == 'page' else '글'
    log['got'][who]['check_missing'] = must.missing(log['got'][who]['check'], kind)
    P.jsave(log_path(stage), log)
    print(f"{who} 답 {len(log['got'][who]['items'])}칸 · 정렬 {len(log['got'][who]['layout'])}곳" + (f" · 확인표 빈 줄 {', '.join(log['got'][who]['check_missing'])} → 그 줄만 다시 부탁한다" if log['got'][who]['check_missing'] else ' · 확인표 다 채움'))


def pull_gemini(stage, log):
    if 'gemini' in log['got']:
        return
    for ext in ('json', 'md'):
        p = os.path.join(P.OUT, f'{day()}-gem-round-{stage}.gemini.{ext}')
        if os.path.exists(p):
            raw = open(p, encoding='utf-8').read()
            r = parse(raw)
            if r is None:
                try:
                    r = parse((json.loads(raw).get('result') or '') if ext == 'json' else raw)
                except (ValueError, TypeError, AttributeError):
                    r = None
            if r:
                at = (P.jload(p) or {}).get('at') if ext == 'json' else None
                log['got']['gemini'] = {'at': at or P.now().isoformat(timespec='minutes'), 'items': [x for x in r.get('items') or [] if isinstance(x, dict) and x.get('path') and isinstance(x.get('after'), str)], 'layout': r.get('layout') or [], 'check': r.get('check') or {},
                                        'check_missing': must.missing(r.get('check'), '화면' if stage == 'page' else '글')}
                P.jsave(log_path(stage), log)
                return


def gathered(stage, log):
    """{path: (원문, [(누구, 고친 글, 까닭)])} — 자리표·숫자가 달라진 제안은 뺀다."""
    pull_gemini(stage, log)
    be = {x['path']: x['before'] for x in log['items']}
    out, drop = {}, []
    for who in WHO:
        for x in (log['got'].get(who) or {}).get('items') or []:
            b = be.get(x['path'])
            if b is None:
                drop.append((who, x['path'], '없는 자리'))
                continue
            why = Q.guard(x['path'], b, x['after'])
            if why:
                drop.append((who, x['path'], why))
            elif x['after'].strip() != b.strip():
                out.setdefault(x['path'], (b, []))[1].append((who, x['after'], x.get('why') or ''))
    return out, drop


def cmd_show():
    stage = P.arg('--stage')
    log = P.jload(log_path(stage))
    if not log:
        print('열린 바퀴가 없음')
        return 1
    out, drop = gathered(stage, log)
    for p, (b, xs) in out.items():
        print(f'\n■ {p}\n  원문: {b}')
        for who, a, why in xs:
            print(f'  {who}: {a}\n     까닭: {why}')
    for who, g in log['got'].items():
        for x in g.get('layout') or []:
            print(f'정렬 · {who}: {json.dumps(x, ensure_ascii=False)}')
    print(f"\n제안이 있는 칸 {len(out)} · 뺀 제안 {len(drop)} · 답한 곳 {', '.join(log['got']) or '없음'}")
    for d in drop[:20]:
        print('  뺌', *d)
    return 0


def flat(t):
    return re.sub(r'\s+', '', P.TOK.sub('◇', t))


def cmd_put():
    """고른 것만, 원문과 글자까지 같은 칸에. 초안(D)과 대기판(H)에 함께 넣어 다시 엮어도 사라지지 않는다."""
    log = P.jload(log_path(P.arg('--stage'))) or {'items': []}
    be = {x['path']: x['before'] for x in log['items']}
    pick, want = P.jload(P.arg('--pick')) or {}, {}
    for p, a in pick.items():
        why = '없는 자리' if p not in be else Q.guard(p, be[p], a)
        if why:
            print('  막힘', p, why)
        else:
            want[be[p]] = a
    hit = set()

    def go(x):
        if isinstance(x, dict):
            return {k: go(v) for k, v in x.items()}
        if isinstance(x, list):
            return [go(v) for v in x]
        if isinstance(x, str) and x in want:
            hit.add(x)
            return want[x]
        return x
    for f in P.args_after('--into'):
        d = P.jload(f)
        n = go(d)
        if n != d:
            P.jsave(f, n)
    print(f'넣은 칸 {len(hit)} / 고른 칸 {len(pick)}')
    return 0 if len(hit) == len(pick) else 1


def cmd_auto():
    """서버가 시각마다 부른다 — 대기판이 없으면 조용히 끝."""
    n = P.now()
    hm, wd = n.strftime('%H:%M'), n.weekday()
    if wd == 5 and hm >= '10:30':
        stage = 'week'
    elif wd == 6 and hm >= '07:00':
        stage = None
    else:
        stage = 'front' if hm < '07:10' else 'judge' if hm < '08:20' else 'page'
    if not stage:
        return 0
    A.extend(['--date', n.strftime('%Y-%m-%d'), '--stage', stage, '--auto'])
    if stage == 'page' and not os.path.exists(Q.ed_path(P.arg('--date'))):
        print('오늘 판이 아직 안 나감')
        return 0
    return cmd_open()


def cmd_fetch():
    """드라이브 폴더 하나만 본다. 받은 문서는 '받음'으로 옮긴다."""
    sys.path.insert(0, os.path.join(ROOT, 'core', 'agents', 'gemchat'))
    import gemchat as G
    box, n = 'AI/Seoks App/윤문 답', 0
    r = G.rclone(['lsjson', G.REMOTE + box, '--files-only', '--no-mimetype', '--max-depth', '1'])
    if r.returncode:
        G.rclone(['mkdir', G.REMOTE + box])
        return 0
    for it in json.loads(r.stdout or '[]'):
        m = re.match(r'\[(?:윤문답|결과:\w+)\]\s*(muse|pickle|gemini)?\s*윤문-(\d{4})(\d\d)(\d\d)-(front|judge|week|page)', it.get('Name', ''))
        who = m and (m.group(1) or next((w for w in WHO if w in it['Name']), None))
        if not who:
            continue
        c = G.rclone(['cat', f"{G.REMOTE}{box}/{it['Name']}"])
        if c.returncode or not c.stdout.strip():
            continue
        A[:] = ['take', '--date', '-'.join(m.group(2, 3, 4)), '--stage', m.group(5), '--who', who]
        log, a = P.jload(log_path(m.group(5))), parse(c.stdout)
        if not log or a is None:
            print('못 넣음:', it['Name'])
            continue
        put_answer(m.group(5), who, log, a)
        G.move(box, it['Name'], box + '/받음')
        n += 1
    print(f'받은 답 {n}')
    return 0


def cmd_late():
    """늦은 답 → 나간 판의 칸. 원고의 자리표(⟦…⟧)와 판의 자리표({{n}})는 나온 차례로 짝짓는다."""
    doc = P.jload(Q.ed_path(P.arg('--date'))) or {}
    at = {}
    for p, _, t in Q.cells(doc):
        at.setdefault(flat(t), []).append((p, t))
    fix = {}
    for stage in ('front', 'judge', 'page'):
        log = P.jload(log_path(stage))
        if not log:
            continue
        out, _ = gathered(stage, log)
        for p, (b, xs) in out.items():
            for cp, ct in at.get(flat(b), []):
                pair = dict(zip(P.TOK.findall(b), P.TOK.findall(ct)))
                for who, a, why in xs:
                    fix.setdefault(cp, []).append({'who': who, 'before': ct, 'after': P.TOK.sub(lambda m: pair.get(m.group(0), m.group(0)), a), 'why': why})
    for p, xs in fix.items():
        print(f"\n■ {p}\n  지금: {xs[0]['before']}")
        for x in xs:
            print(f"  {x['who']}: {x['after']}\n     까닭: {x['why']}")
    print(f'\n늦은 답이 닿는 칸 {len(fix)} — 읽어 보고 고른 것만 {{path: 고친 글}}로 적어 polish_pub.py apply --date {P.arg("--date")} --fix …')
    if P.arg('--write'):
        P.jsave(P.arg('--write'), fix)
    return 0


def cmd_status():
    miss = 0
    for stage in STAGE:
        log = P.jload(log_path(stage))
        if not log:
            continue
        pull_gemini(stage, log)
        got = [f"{w} {log['got'][w]['at'][11:16]} {len(log['got'][w]['items'])}칸" + (' (확인표 빈 줄 ' + ', '.join(log['got'][w]['check_missing']) + ')' if log['got'][w].get('check_missing') else '') if w in log['got'] else f'{w} 안 옴' for w in WHO]
        miss += sum(w not in log['got'] for w in WHO)
        print(f"{STAGE[stage][2]}(기한 {log['due']}): " + ' · '.join(got))
    return 1 if miss else 0


if __name__ == '__main__':
    fn = {'auto': cmd_auto, 'fetch': cmd_fetch, 'put': cmd_put, 'open': cmd_open, 'take': cmd_take, 'show': cmd_show, 'late': cmd_late, 'status': cmd_status}.get(A[0] if A else '')
    sys.exit(fn() if fn and (P.arg('--date') or A[0] in ('auto', 'fetch')) else (print(__doc__), 2)[1])
