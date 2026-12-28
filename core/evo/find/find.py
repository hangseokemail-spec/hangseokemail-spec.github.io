#!/usr/bin/env python3
"""새 기준 찾기의 살림. 규칙은 README.md. 답(앱)은 바꾸지 않는다.
  python3 core/evo/find/find.py take <파일> --who <누구> [--week 20261226]   AI의 답을 장부에
  python3 core/evo/find/find.py tick --cache <폴더> [--ledger <seoks-ledger>]  서버가 날마다. 밀린 일을 스스로 찾아서 한다
  python3 core/evo/find/find.py idle [--ledger ...]                         할 일이 없으면 0
  python3 core/evo/find/find.py late                                        한 회차라도 밀렸으면 1
  python3 core/evo/find/find.py show"""
import argparse
import ast
import copy
import datetime as dt
import glob
import hashlib
import json
import os
import random
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import expr as X  # noqa: E402
import tell  # noqa: E402

BOOK, STATE, BOX = os.path.join(HERE, 'book.json'), os.path.join(HERE, 'state.json'), os.path.join(HERE, 'in')
KST = dt.timezone(dt.timedelta(hours=9))
APPS = {'brief': 'move', 'seokonomy': 'stock', 'radar': 'stock', 'etf': 'stock', 'ports': 'stock', 'chart': 'stock', 'pb': 'stock', 'wealth': 'stock', 'top100': 'stock', 'guru': 'stock',
        'stance': 'market', 'wind': 'market', 'criteria': 'market'}
SHORT = ('chart', 'etf')                                    # 한 달 뒤를 보는 앱. 나머지 종목 앱은 두세 달 뒤를 본다
SEATS, EACH, BRED = 4, 10, 3                                # 갈래마다 함께 겨루는 새 재료 수, AI 하나가 한 번에 낼 수 있는 수, 컴퓨터가 갈래마다 섞는 수
_data = {}


def load(path, empty):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except OSError:
        return empty


def save(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


# ── 날마다의 겨루기가 부르는 둘 ──
def live(app):
    """이 앱에서 지금 함께 겨룰 후보. 마지막 시험까지 넘은 것 가운데 1차에서 많이 보탠 것부터"""
    c = [c for c in load(BOOK, {'cands': {}})['cands'].values() if app in c.get('apps', ()) and (c.get('final') or {}).get('ok')]
    return sorted(c, key=lambda c: (-((c.get('first') or c['final']).get('add') or 0), c['id']))[:SEATS]


def assign(book):
    """앱마다 각각의 방식이 있어야 한다(12/23 석스님). 새 재료 하나는 앱 하나(종목 앱은 둘)에만 보낸다. 재료가 잘 맞힌 기간이 앱이 보는 기간과 같은 곳, 새 재료가 적은 곳부터.
    한 번 정한 자리는 옮기지 않는다. 마지막 시험에서는 넘었는지만 보고, 차례와 자리는 1차 점수로 정한다"""
    C = [c for c in book['cands'].values() if (c.get('final') or {}).get('ok')]
    for c in sorted((c for c in C if 'apps' not in c), key=lambda c: (-((c.get('first') or c['final']).get('add') or 0), c['id'])):
        mine = [a for a, t in APPS.items() if t == c['track']]
        by = {int(k): (v or {}).get('t', 0) for k, v in ((c.get('first') or c['final']).get('by') or {}).items()}
        short = by.get(20, 0) >= by.get(60, 0)
        busy = lambda a: sum(a in x.get('apps', ()) for x in C)  # noqa: E731
        c['apps'] = sorted(mine, key=lambda a: (busy(a) >= SEATS, c['track'] == 'stock' and (a in SHORT) != short, busy(a), mine.index(a)))[:2 if c['track'] == 'stock' else 1]


def measure(hub, app, rows, asof):
    """그날 줄마다 후보의 값을 x_<이름>으로 더한다"""
    todo = live(app)
    if not todo:
        return
    import data
    D = _data.setdefault(hub, data.Data(hub))
    for c in todo:
        v = data.ingredient(D, c, X.compile_(c['expr'], c['track']), rows, asof)
        for r, x in zip(rows, v):
            r['x_' + c['id']] = x


# ── 후보 받기 ──
def plain(text):
    """같은 식을 띄어쓰기만 다르게 적은 것을 하나로"""
    return ast.unparse(ast.parse(text.strip(), mode='eval'))


def add(book, c, who, week):
    """후보 하나 → 받았으면 id, 못 받으면 이유"""
    try:
        track, e = str(c['track']).strip(), plain(str(c['expr']))
        if track not in ('stock', 'move', 'market', 'regime'):
            return None, f'모르는 갈래 {track}'
        X.compile_(e, track)
    except (KeyError, SyntaxError, ValueError, X.Bad) as x:
        return None, str(x)[:120]
    i = hashlib.sha1(f'{track}|{e}'.encode()).hexdigest()[:6]
    if i in book['cands']:
        book['cands'][i].setdefault('also', []).append(who)
        return None, '이미 있음'
    cut = lambda k, n: re.sub(r'\s+', ' ', str(c.get(k) or '')).strip()[:n]  # noqa: E731
    book['cands'][i] = {'id': i, 'track': track, 'name': cut('name', 40) or e[:40], 'expr': e, 'parts': cut('parts', 160), 'why': cut('why', 300), 'source': cut('source', 300), 'by': who, 'week': week}
    return i, None


def parse(text):
    """답 글에서 후보 목록만. 글로 된 답도, 이미 풀린 것도 받는다"""
    if isinstance(text, dict):
        return text.get('cands') or []
    for m in re.finditer(r'\{\s*"cands"', text):
        try:
            return json.JSONDecoder().raw_decode(text[m.start():])[0]['cands']
        except (ValueError, KeyError):
            continue
    raise ValueError('답에서 {"cands": [...]}를 찾지 못함')


def take(book, text, who, week):
    got, no = [], []
    for c in parse(text)[:EACH]:
        i, why = add(book, c, who, week)
        got += [i] if i else []
        no += [] if i else [f"{c.get('expr') if isinstance(c, dict) else c}: {why}"]
    book.setdefault('takes', []).append({'who': who, 'week': week, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'got': got, 'no': no})
    print(who, '받음', len(got), '못 받음', len(no), *no, sep='\n  ' if no else ' ')
    return got


def unread(book):
    """아직 받지 않은 답 파일 [(이름, 글, 지문)]. 읽지 못한 파일은 내용이 바뀌면 같은 이름이어도 다시 읽는다"""
    out = []
    for p in sorted(glob.glob(os.path.join(BOX, '*'))):
        f = os.path.basename(p)
        if f in book.get('files', []) or f.startswith('.'):
            continue
        with open(p, encoding='utf-8', errors='replace') as h:
            text = h.read()
        k = hashlib.sha1(text.encode()).hexdigest()[:10]
        if book.get('broken', {}).get(f) != k:
            out.append((f, text, k))
    return out


def collect(book, week):
    """받은 답 폴더(in/)의 새 파일. 이름은 <누구>-<주>.json 또는 .md"""
    n = 0
    for f, text, k in unread(book):
        try:
            n += len(take(book, text, f.split('-')[0], (re.search(r'20\d{6}', f) or [week])[0]))
        except ValueError as e:
            print(f, '읽지 못함', e)
            book.setdefault('takes', []).append({'who': f.split('-')[0], 'week': week, 'got': [], 'no': [str(e)[:200]]})
            book.setdefault('broken', {})[f] = k
            continue
        book.setdefault('files', []).append(f)
        book.get('broken', {}).pop(f, None)
    return n


# ── 분해하고 섞기(컴퓨터 몫) ──
def pieces(tree):
    """식을 부품으로: 셈 하나하나"""
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id not in ('rel',) + tuple(X.MATH)]


def swap(tree, old, new):
    class S(ast.NodeTransformer):
        def visit(self, n):
            return copy.deepcopy(new) if n is old else self.generic_visit(n)
    return S().visit(tree)


def breed(book, week):
    """1차를 넘은 것과 이미 쓰는 재료를 부품으로 쪼개, 부품을 바꿔 끼우거나 날 수를 바꾸거나 하나를 다른 하나의 조건으로 건다.
    부모의 차례는 1차 점수로만 정한다. 마지막 시험의 점수를 보면 아껴 둔 자료가 다음 후보로 샌다"""
    import back
    n = 0
    for track in ('stock', 'move', 'market', 'regime'):
        C = [c for c in book['cands'].values() if c['track'] == track]
        good = [(c['expr'], c['name'], c['id']) for c in sorted(C, key=lambda c: -((c.get('first') or {}).get('add') or 0)) if (c.get('first') or {}).get('ok')][:12]
        old = [(e, '이미 쓰는 재료', None) for e in back.BASE.get(track, ['ret(c,20)/(sd(c,60)+0.001)', 'last(c,0)/ma(c,200)-1', '-depth', 'pos'])]
        if not good:
            continue
        r, made = random.Random(f'{week}:{track}'), 0
        for _ in range(200):
            if made >= BRED:
                break
            a, b = r.choice(good), r.choice(good + old)
            x, y = ast.parse(a[0], mode='eval').body, ast.parse(b[0], mode='eval').body
            pa, pb, way = pieces(x), pieces(y), r.choice(('갈아 끼움', '날 수', '조건', '견줌'))
            if way == '조건' and a[0] != b[0]:
                e = f'({a[0]}) if ({b[0]}) > 0 else 0'
            elif way == '견줌' and track in ('stock', 'move') and pa and 'c' in {q.id for q in ast.walk(x) if isinstance(q, ast.Name)}:
                e = re.sub(r'\bc\b', 'rel(c,' + r.choice(('spy', 'qqq', 'rsp')) + ')', a[0])
            elif way == '날 수' and pa:
                q = r.choice(pa)
                if not isinstance(q.args[-1], ast.Constant) or q.func.id in ('last', 'q', 'ttm', 'yoy'):
                    continue
                z = copy.deepcopy(q)
                z.args[-1] = ast.Constant(r.choice([v for v in (5, 10, 20, 60, 120, 250) if v != q.args[-1].value]))
                e = ast.unparse(swap(x, q, z))
            elif pa and pb and a[0] != b[0]:
                e = ast.unparse(swap(x, r.choice(pa), r.choice(pb)))
            else:
                continue
            i, _ = add(book, {'track': track, 'expr': e, 'name': f'{a[1][:16]} × {b[1][:16]}' if way in ('조건', '갈아 끼움') else f'{a[1][:24]} ({way} 바꿈)', 'parts': f'{a[0]} + {b[0]} ({way})' if way in ('조건', '갈아 끼움') else f'{a[0]} ({way})',
                              'why': '저마다 보탬이 된 부품을 섞어 본 것', 'source': '컴퓨터가 섞음'}, 'mix', week)
            if i:
                book['cands'][i]['from'] = [k for k in (a[2], b[2]) if k]
                made += 1
        n += made
    return n


# ── 주기 ──
def due(now):
    """지금까지 끝났어야 할 (주, 달). 주 = 토요일 12시에 시작한 찾기, 달 = 첫 일요일 14시의 마지막 시험"""
    back = (now.weekday() - 5) % 7
    sat = (now - dt.timedelta(days=back)).replace(hour=12, minute=0, second=0, microsecond=0)
    sat -= dt.timedelta(days=7) if sat > now else dt.timedelta()

    def sunday(y, m):
        d = dt.datetime(y, m, 1, 14, tzinfo=KST)
        return d + dt.timedelta(days=(6 - d.weekday()) % 7)
    s = sunday(now.year, now.month)
    if s > now:
        p = now.replace(day=1) - dt.timedelta(days=1)
        s = sunday(p.year, p.month)
    return sat.strftime('%Y%m%d'), s.strftime('%Y%m')


def jobs(S, book, now):
    """밀린 일의 목록"""
    week, month = due(now)
    w, m, out = S['weeks'].get(week, {}), S['months'].get(month, {}), []
    begun = S.get('since', '')
    if week >= begun and not w.get('asked'):
        out.append('ask')
    if unread(book):
        out.append('collect')
    test = dt.datetime.strptime(week, '%Y%m%d').replace(tzinfo=KST) + dt.timedelta(days=1, hours=14)
    if week >= begun and now >= test and not w.get('done'):
        out.append('first')
    elif any('first' not in c for c in book['cands'].values()) and now < test - dt.timedelta(days=1):
        out.append('first+')                                 # 늦게 온 답은 다음 주를 기다리지 않는다
    if month >= S.get('since_month', '') and not m.get('done'):
        out.append('final')
    return week, month, out


def cli(who, rid, prompt, title, minutes=15):
    """GPT·제미나이를 이 컴퓨터의 CLI로 바로 부른다 → 풀린 JSON. 실패하면 RuntimeError"""
    sys.path.insert(0, os.path.join(HUB, 'core', 'agents'))
    import cli_now
    req = {'id': rid, 'to': [who], 'rules': 'review', 'want': 'json', 'timeout_min': minutes, 'title': title, 'prompt': prompt, 'job': 'evo-find', **({'gmodel': 'neon'} if who == 'gemini' else {})}
    if who == 'gemini' and os.environ.get('RUNNER_JOB'):    # 서버의 agy는 로그인 열쇠를 풀어 주는 일감 통로의 길로 부른다(API로는 넘기지 않는다)
        R = cli_now._mods()[2]
        r = R.run_gemini(R.full_prompt(req), 'json', minutes * 60, model=R.gemini_model({'model': 'neon'}), api_ok=False)
        if r.get('error'):
            raise RuntimeError(str(r['error'])[:200])
        return r['data']
    msg = cli_now.run(req, [who]).get(who)
    d = load(os.path.join(cli_now.OUT, f'{rid}.{who}.json'), None)
    if not d:
        err = load(os.path.join(cli_now.OUT, f'{rid}.{who}.err.json'), {})
        raise RuntimeError(str(err.get('error') or msg)[:200])
    return d['result']


def ask_all(S, book, week, now):
    """한 주의 물음. GPT와 제미나이는 여기서 바로, 계정 B는 편지함으로, 메일로 묻는 AI들은 계정 A 예약이 보낸다"""
    import ask
    w = S['weeks'].setdefault(week, {})
    w.setdefault('who', {})
    for who in ('gpt', 'gemini'):
        if str(w['who'].get(who, '')).startswith('받음'):
            continue
        try:
            t = take(book, cli(who, f'{week}-evo-find', ask.text(who), '새 판단 기준 후보'), who, week)
            if not t:
                raise RuntimeError('쓸 수 있는 후보가 없음')
            w['who'][who] = f'받음 {len(t)}'
        except Exception as e:                               # 한 AI가 막혀도 나머지로 간다
            w['who'][who] = f'실패: {type(e).__name__} {str(e)[:160]}'
    f = os.path.join(HUB, 'core/b/inbox', f"{now:%Y%m%d-%H%M}-금융-새기준찾기.md")
    if 'claude' not in w['who']:
        with open(f, 'w', encoding='utf-8') as h:
            h.write(f"""# 이번 주 새 판단 기준 찾기 ({week})
- 보낸 곳: 서버 evo-find(core/evo/find)
- 할 때: 받은 회차
- 실행: 모델 judge
- 급함: 하루 안(토요일에 받았으면 일요일 13:00까지)
- 상한: 3%
- 결과 둘 곳: core/evo/find/in/claude-{week}.json
- 왜: 석스님 12/23 "금융 논문, 깃허브, sns, 검색을 활용해서 … 기준을 분해하고 융합하고 재조합", 매주 말하지 않아도 돌게

## 할 일
1. `python3 core/evo/find/ask.py claude`가 찍는 물음에 답한다. 웹 검색으로 논문·깃허브·X·스레드·블로그를 직접 찾아본다.
   그 전에 `python3 core/share/board.py look <티커>… MARKET`으로 앱들이 서로 다르게 본 회사와 이유를 읽고, 우리 기준이 무엇을 놓쳤나 떠올린다. 다른 앱의 답을 그대로 재료로 쓰지 않는다. 엇갈린 회사는 core/share/log에 있다.
   `python3 core/evo/find/heard.py read --ledger <장부>`로 다른 앱이 원문과 맞춰 보고 보낸 리포트 내용도 한 번 읽는다(여섯 앱 몫을 한꺼번에. 원문은 다시 읽지 않는다). 업종이나 시장에서 되풀이되는 원인을 식으로 옮길 때만 쓰고, 그 문장이나 증권사 이름은 공개 저장소에 옮기지 않는다. 후보를 다 적은 뒤 떠올리는 데 쓴 것만 파일에 적어 `heard.py done --ledger <장부> --file <파일>`로 답하고 장부 `share/lane`을 올린다.
2. 깃허브 코드는 라이선스를 확인하고 읽기만 한다. 실행하지 않는다. SNS의 수익률 주장은 근거로 쓰지 않는다.
3. 답 JSON을 위 파일에 그대로 저장해 올린다. 시험은 서버가 일요일에 한다.
4. 스레드·메일로 묻는 AI의 답({week}-새기준찾기)이 지메일에 와 있는데 in/에 없으면 함께 옮긴다(파일 이름 <muse|pickle|dot|grok>-{week}.md).
""")
        w['who']['claude'] = '맡김'
    if 'mail' not in w['who']:                                # 메일과 질문판으로 묻는 AI들의 물음. 보내고 거두는 것은 예약 fin-find
        os.makedirs(os.path.join(HERE, 'ask'), exist_ok=True)
        for who in ('muse', 'pickle', 'dot', 'grok'):
            with open(os.path.join(HERE, 'ask', who + '.txt'), 'w', encoding='utf-8') as h:
                h.write(f'일감 번호: {week}-새기준찾기\n\n' + ask.text(who) + '\n')
        board = os.path.join(HUB, 'core/agents/grokchat/board.md')
        with open(board, encoding='utf-8') as h:
            s = h.read()
        head, no = '## 열린 질문\n', f'### G-{week}-9 '
        if head in s and no not in s:
            with open(board, 'w', encoding='utf-8') as h:
                h.write(s.replace(head, head + f'''{no}투자 앱의 새 판단 기준을 식으로  [상태: 열림 · 마감 일요일 12:00 KST]
- 우리 생각: 이미 쓰는 기준(1년 오름세, 200일선, 52주 고점, 출렁임)만으로는 부족하다. X에서 퀀트와 트레이더가 쓰는 신호를 식으로 옮겨 우리 자료로 시험한다.
- 묻는 것: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/evo/find/ask/grok.txt 를 열어 거기 적힌 대로 후보 4개에서 8개. 게시물 주소 필수, 게시물의 수익률 주장은 근거로 쓰지 않는다.
- 답 모양: 그 글 끝의 JSON 하나. 답 메일 제목 [그록답] G-{week}-9.

''', 1))
        w['who']['mail'] = '물음 적음'
    ok = [k for k, v in w['who'].items() if v.startswith('받음')]
    w['tries'] = w.get('tries', 0) + 1
    if len(ok) == 2 or w['tries'] >= 3:                      # 하나라도 막혔으면 세 번까지 다시(받은 쪽에는 다시 묻지 않는다)
        w['asked'] = now.isoformat(timespec='minutes')
    return bool(ok)


def tick(cache, ledger, now, fetch=True, minutes=None):
    """밀린 일을 차례로. 하나가 막혀도 다음으로 가고, 막힌 것은 끝에서 실패로 알린다(다음 날 다시 한다)"""
    S = load(STATE, {'since': '20261219', 'since_month': '202612', 'weeks': {}, 'months': {}})
    book, bad = load(BOOK, {'cands': {}}), []
    week, month, todo = jobs(S, book, now)

    def keep():
        S['at'] = now.isoformat(timespec='minutes')
        save(BOOK, book)
        save(STATE, S)

    def exam(stage, only=None):
        import back
        import data
        D = data.Data(HUB, since='1993-01-01', cache=cache, fetch=fetch)
        n = {c['track'] for c in book['cands'].values() if stage not in c and (stage == 'first' or (c.get('first') or {}).get('ok'))}
        if n and fetch:
            back.fetch(D, n)
        back.UNTIL[0] = until
        r = back.exam(D, book, stage, only, keep=keep)
        left = [c['id'] for c in book['cands'].values() if stage not in c and (stage == 'first' or (c.get('first') or {}).get('ok'))]
        if left:
            raise RuntimeError(f'시험하지 못한 후보 {len(left)}개')
        return r
    until, more = time.monotonic() + minutes * 60 if minutes else None, ''
    for job in todo:
        t0 = time.time()
        try:
            if job == 'ask' and not ask_all(S, book, week, now):
                bad.append('GPT와 제미나이가 모두 답하지 못함')
            elif job == 'collect':
                collect(book, week)
            elif job in ('first', 'first+'):
                if job == 'first' and not S['weeks'].get(week, {}).get('bred'):
                    exam('first')                             # 새로 온 것부터 시험하고, 넘은 것을 섞는다
                    S['weeks'].setdefault(week, {})['bred'] = breed(book, week)
                    keep()                                    # 섞은 것과 섞었다는 표시를 함께 남긴다. 끊겨도 두 번 섞지 않는다
                exam('first')
                if job == 'first':
                    C = [c for c in book['cands'].values() if c.get('week') == week]
                    S['weeks'][week].update(done=now.isoformat(timespec='minutes'), tested=len(C), passed=sum(c['first']['ok'] for c in C))
                    tell.trial(HUB, now.isoformat(), 'first', S['weeks'][week])
            elif job == 'final':
                r = exam('final')
                assign(book)
                save(BOOK, book)
                import change
                S['months'].setdefault(month, {}).update(done=now.isoformat(timespec='minutes'), tested=len(r), passed=sum(c['final']['ok'] for c in r), asked=change.propose(HUB, ledger, month, now))
                tell.trial(HUB, now.isoformat(), 'final', S['months'][month])
        except Exception as e:
            if type(e).__name__ == 'Later':
                more = str(e)
            else:
                bad.append(f'{job}: {type(e).__name__} {str(e)[:160]}')
        keep()
        print(f'{job} {(time.time() - t0) / 60:.1f}분', flush=True)
        if more:                                              # 자리를 비켜 준다. 남은 것은 다음 회차가 이어서 한다
            print('시간이 되어 여기까지:', more)
            S['bad'] = bad
            keep()
            return bad
    try:
        import change
        bad += change.verify(HUB, ledger, now, cli)
    except Exception as e:
        bad.append(f'검증: {type(e).__name__} {str(e)[:160]}')
    S['bad'] = bad
    keep()
    return bad


def late(now):
    """한 회차가 이틀 넘게 밀렸거나 서버 작업이 이틀 넘게 조용하면 그 이유들"""
    S = load(STATE, None)
    if S is None:
        return ['첫 회차가 아직 없음']
    week, month = due(now - dt.timedelta(days=3))
    out = [f'{week} 주 1차 시험이 끝나지 않음'] if week >= S['since'] and not S['weeks'].get(week, {}).get('done') else []
    out += [f'{month} 마지막 시험이 끝나지 않음'] if month >= S['since_month'] and not S['months'].get(month, {}).get('done') else []
    w = S['weeks'].get(week, {})
    if w.get('done') and not w.get('tested'):
        out.append(f'{week} 주에 새로 시험한 후보가 하나도 없음')
    out += [f'읽지 못한 답 파일 core/evo/find/in/{f}(고쳐서 같은 이름으로 다시 올릴 것)' for f in load(BOOK, {}).get('broken') or {} if os.path.exists(os.path.join(BOX, f))]
    if S.get('at') and now - dt.datetime.fromisoformat(S['at']) > dt.timedelta(days=8):
        out.append('여드레 넘게 돌지 않음')
    return out


def unlisted(now, hub=HUB):
    """차트의 새 신호는 매달 2일에 시험할 것을 먼저 적어야 3일 00:30에 시험한다. 2일 저녁까지 없거나 읽을 수 없으면 그 파일 이름"""
    f = f'chart/db/xsig/prereg/{now:%Y-%m}.json'
    if (now.day, now.hour) < (2, 19) or now.strftime('%Y%m') < '202701':
        return None
    try:
        d = load(os.path.join(hub, f), None)
    except ValueError:                                       # 0바이트이거나 깨진 파일
        d = None
    return None if isinstance(d, dict) and isinstance(d.get('candidates'), list) else f


def sent(f):
    """보낸 요청서가 그 자리나 done에 있나"""
    return os.path.exists(f) or os.path.exists(os.path.join(os.path.dirname(f), 'done', os.path.basename(f)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['take', 'tick', 'idle', 'late', 'show'])
    ap.add_argument('file', nargs='?')
    ap.add_argument('--who')
    ap.add_argument('--week')
    ap.add_argument('--cache')
    ap.add_argument('--ledger')
    ap.add_argument('--no-fetch', action='store_true')
    ap.add_argument('--minutes', type=float, help='시험에 쓸 시간. 다 되면 적어 두고 물러나 다음 회차가 이어서 한다')
    o = ap.parse_args()
    now = dt.datetime.now(KST)
    if o.cmd == 'take':
        book = load(BOOK, {'cands': {}})
        with open(o.file, encoding='utf-8') as f:
            take(book, f.read(), o.who, o.week or due(now)[0])
        save(BOOK, book)
    elif o.cmd == 'idle':
        import change
        S = load(STATE, None)
        busy = S is None or jobs(S, load(BOOK, {'cands': {}}), now)[2] or change.waiting(HUB, o.ledger)
        sys.exit(1 if busy else 0)
    elif o.cmd == 'late':
        miss = unlisted(now)
        f = os.path.join(HUB, 'core/b/inbox', f'{now:%Y%m}02-1900-금융-차트-새신호-등록없음.md')
        if miss and not sent(f):
            with open(f, 'w', encoding='utf-8') as h:                # 한 달에 한 장
                h.write(f'''# 이번 달 차트 새 신호의 등록 파일이 없습니다
- 바로 B: 예
- 보낸 곳: 서버 evo-daily(core/evo/find/find.py late)
- 급함: 즉시
- 모델: judge 등급
- 할 일: chart/MONTHLY.md 2-4절대로 후보를 고르고 `{miss}`를 커밋한다. 새 후보가 없으면 `candidates`를 빈 목록으로 두고 이유를 `note`에 적는다. 3일 00:30이 지났으면 `core/runner/kick/chart-xsig-monthly.txt`를 바꿔 시험을 다시 돌린다. 이달 월간 작업 전체가 빠졌으면 그것부터 한다.
- 결과 둘 곳: core/signal/finance/inbox/ 한 장
''')
        bad = late(now)
        f = os.path.join(HUB, 'core/b/inbox', f'{due(now)[0]}-0900-금융-새기준-밀림.md')
        if bad and not sent(f):
            with open(f, 'w', encoding='utf-8') as h:                # 한 주에 한 장. 고치는 일은 계정 B에게 바로 간다
                h.write(f'''# 새 기준 찾기가 밀렸습니다: {' · '.join(bad)}
- 바로 B: 예
- 보낸 곳: 서버 evo-daily(core/evo/find/find.py late)
- 할 때: 바로
- 실행: 모델 judge
- 급함: 오늘
- 상한: 3%
- 결과 둘 곳: core/signal/finance/inbox/ 한 장
- 왜: 석스님 12/23 "그 주기로 하는 거 잘 기억해놓고 말안해도 잘 돌려"

## 할 일
1. core/evo/find/state.json의 bad와 core/ops/runner_log.jsonl의 evo-find 줄로 원인을 찾는다. 한도 때문이면 기다리면 되고(날마다 12:10에 다시 돈다), 코드나 자료 때문이면 고친다.
2. core/runner/kick/evo-find.txt에 한 줄 적어 바로 한 번 돌리고, 끝난 것을 state.json에서 확인한다.
''')
        bad += [f'이번 달 차트 새 신호의 등록 파일이 없거나 비어 있음({miss})'] if miss else []
        print(' · '.join(bad) or '밀린 회차 없음')
        sys.exit(1 if bad else 0)
    elif o.cmd == 'tick':
        bad = tick(o.cache, o.ledger, now, not o.no_fetch, o.minutes)
        if bad:
            sys.exit('다음 회차에 다시 할 것: ' + ' · '.join(bad))
    else:
        for c in load(BOOK, {'cands': {}})['cands'].values():
            print(c['id'], c['track'], c['by'], c['name'], '|', c['expr'], '|', c.get('say') or '시험 전')


if __name__ == '__main__':
    main()
