#!/usr/bin/env python3
"""금융 앱끼리 서로의 분석을 알게 하는 공용 게시판. 규칙은 README.md. 표준 라이브러리만, 토큰 0, 어느 앱의 답도 바꾸지 않는다.

  board.py build [--guru D] [--top100 D] [--ledger L]            앱마다 낸 것을 모은다(--ledger면 비공개 몫만 장부에)
  board.py read <앱> --of <이미 저장한 내 결과물>… [--on <대상>…] [--ledger L]     지금 막 다시 모아 읽고, 어느 회차에 무엇을 받았는지 남긴다
  board.py look <대상>… [--ledger L]                             한 회사나 시장(MARKET)을 앱마다 어떻게, 왜 그렇게 봤는지 세부까지 모두 본다
  board.py answer <앱> --from <앱> --on <대상> --did 참고|다르게봄|틀린곳찾음 --why "한 줄" [--src 원자료] [--ledger L]
  board.py check [--ledger L] [--fix]                            안 낸 앱·늦은 앱·안 받은 앱을 찾는다(--fix면 이어지는 끊김을 담당에게 편지로 알린다)
  board.py show"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import facts as F  # noqa: E402
from givers import GIVERS, MARKET, READERS, TAKERS, load, short, until, uses  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
RULES = 'share/1'
TOLD = '2026-12-26T00:00+09:00'           # 이때부터 나온 결과물은 쓰기 전에 사실을 봤는지도 묻는다
START = '2026-12-24T00:00+09:00'          # 이보다 앞서 나온 결과물은 받은 기록을 묻지 않는다
DID = ('참고', '다르게봄', '틀린곳찾음')
GRACE, LAG, LIMIT = 6, 3, 24                 # 결과물이 나온 뒤 읽기를 기다리는 시간, 장이 끝난 뒤 새 종가를 기다리는 시간, 받은함 한 칸의 최대 줄 수(넘는 만큼은 개수로 적는다)
SLOTS = [((1, 2, 3, 4, 5), 9, 50), ((0, 1, 2, 3, 4, 5, 6), 19, 0), ((5,), 11, 0), ((6,), 8, 0)]   # 서버가 모으는 때(월=0). jobs.json share-board와 같아야 한다(시험이 견준다)
SHRINK, MANY = .85, 20                      # 쪽지가 스무 장 넘는 앱에서 쪽지 수나 세부 줄 수가 평소의 이만큼 아래로 줄면 말없이 빠진 것으로 본다
EVERY = {'brief': 4, 'seokonomy': 9, 'stance': 10}      # 이만큼(날) 한 번도 안 읽으면 멈춘 것으로 본다. 자산관리사는 물어볼 때만 돌아 정해 두지 않는다
SPARE = [((1, 2, 3, 4), 11, 20)]           # 아침 자료나 앞 회차가 늦은 날을 위한 덤. 빠져도 끊긴 것으로 세지 않는다


def write(path, d, lines=False):
    """다 쓴 뒤에 바꿔 끼운다. 쓰다가 멈춰도 앞 파일이 남는다"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if lines:                                                     # 쪽지 한 장에 한 줄. 바뀐 줄만 깃에 남는다
        head = json.dumps({k: v for k, v in d.items() if k != 'notes'}, ensure_ascii=False, indent=1)[:-2]
        s = head + ',\n "notes": [\n' + ',\n'.join(json.dumps(n, ensure_ascii=False, separators=(',', ':')) for n in d['notes']) + '\n]}\n'
    else:
        s = json.dumps(d, ensure_ascii=False, indent=1) + '\n'
    tmp = f'{path}.{os.getpid()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(s)
    os.replace(tmp, path)


def add(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def rows(pattern):
    """깨진 줄은 건너뛴다. 한 줄 때문에 점검 전체가 멈추지 않게"""
    out = []
    for f in sorted(glob.glob(pattern)):
        for x in open(f, encoding='utf-8'):
            try:
                out.append(json.loads(x))
            except ValueError:
                pass
    return out


when = dt.datetime.fromisoformat


def clock(s):
    """시간대까지 있는 시각만 받는다. 손으로 적는 칸이라 틀릴 수 있어, 못 읽으면 None"""
    try:
        t = when(s)
        return t if t.tzinfo else None
    except (TypeError, ValueError):
        return None


def dated(a, now):
    """자료 날짜. 그 뒤로 장이 한 번이라도 더 끝났으면 묵은 것임을 함께 적는다"""
    return f"{a['asof']} 자료" + (', 묵음: 그 뒤에 끝난 장의 종가는 아직 안 들어감' if old(a, now) else '')


def old(a, now):
    return bool(a.get('until')) and when(now) >= when(a['until'])


def days(a, b):
    return (dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days


def place(ledger=None):
    """장부는 허브 밖에 있는 진짜 장부여야 한다. 길을 잘못 주면 비공개 글이 공개 저장소에 남는다"""
    if not ledger:
        return HERE
    real, hub = os.path.realpath(ledger), os.path.realpath(HUB)
    if os.path.commonpath([real, hub]) == hub or not os.path.isdir(os.path.join(real, 'wealth')):
        raise SystemExit(f'비공개 장부가 아닙니다: {ledger}')
    return os.path.join(real, 'share')


# ── 모으기 ──
def collect(hub, extra, now, private, before, only=None):
    """앱마다 한 번씩 읽는다. 한 앱이 깨져도 나머지는 모으고, 깨진 앱은 지난 쪽지를 남기되 '정상'에서 뺀다.
    only를 주면 그 앱들만 새로 읽고 나머지는 지난 게시판 그대로 둔다(그 자리에서 못 읽는 저장소가 있을 때)"""
    had, was = {(n['app'], n['on']): n for n in (before or {}).get('notes', [])}, (before or {}).get('apps', {})
    apps, notes = {}, []
    for key, a in GIVERS.items():
        if bool(a.get('private')) != private:
            continue
        old, prev = was.get(key) or {}, [n for (k, _), n in had.items() if k == key]
        if only is not None and key not in only:
            if old:
                apps[key], notes = old, notes + prev
            continue
        for n in prev:                                            # 앱이 답의 이름만 바꾼 것은 답이 바뀐 것이 아니다
            n.update({x: a.get('renamed', {}).get(n[x], n[x]) for x in ('k', 'say', 'was') if x in n})
        mine, state, asof, names = prev, '자료 없음', old.get('asof'), old.get('names')
        try:
            got = a['read'](hub, extra)
            if got:
                names = a['names'](hub, extra) if 'names' in a else None
                age = days(got[0], now)
                fresh = tidy(key, *got, had)
                mine, asof, state = fresh, got[0], '늦음' if age > a['late'] else '날짜가 앞섬' if age < -1 else '정상'
        except (KeyError, TypeError, ValueError, IndexError, AttributeError, OSError, StopIteration) as e:
            state = f'읽기 실패({type(e).__name__})'
        seen = {n['on'] for n in mine}
        apps[key] = {'name': a['name'], 'way': a['way'], 'root': a['root'], 'uses': list(a.get('uses', ())), 'asof': asof, **({'until': until(hub, asof)} if a.get('us') and state in ('정상', '늦음') else {}), 'state': state, 'n': len(mine), **({'names': names} if names else {}), 'gone': sorted(n['on'] for n in prev if n['on'] not in seen)[:40],
                     'left': {**{on: at for on, at in (old.get('left') or {}).items() if on not in seen and days(at, now) <= 14}, **{n['on']: now for n in prev if n['on'] not in seen}}}
        notes = notes + [{**n, 'at': n.get('at', now)} for n in mine]
    return apps, notes


def tidy(key, asof, got, had):
    """since 그 말을 시작한 자료 날짜 · at 게시판이 그 말을 처음 본 때 · was 앞서 한 말 · fixed 같은 일의 사실 문장이 고쳐짐"""
    out, seen = [], set()
    for on, d, k, say, *rest in got:
        if on in seen:                                            # 한 앱은 한 대상에 한마디
            continue
        seen.add(on)
        p, n = had.get((key, on)), {'app': key, 'on': on, 'd': d, 'k': k, 'say': say}
        if d not in ('up', 'mid', 'down', None) or not say:
            raise ValueError(on)
        if not p or (p['k'], p['d']) != (k, d):
            n.update({'since': asof}, **({'was': p['k']} if p else {}))
        elif d is None and p['say'] != say:
            n.update({'since': p['since'], 'fixed': True})
        else:
            n.update({x: p[x] for x in ('since', 'at', 'was', 'fixed') if x in p})
        if rest and rest[0]:
            n['more'] = rest[0]
        out.append(n)
    return out


def save(out, d):
    """세부는 detail.json에 따로 둔다. 화면이 읽는 board.json에는 첫 이유 한 줄만 남긴다. 세부를 먼저 써서 게시판이 앞서지 않게 한다"""
    more = {}
    for n in d['notes']:
        if n.get('more'):
            more.setdefault(n['app'], {})[n['on']] = n['more']
    write(os.path.join(out, 'detail.json'), {'made': d['made'], 'notes': [{'app': a, 'on': on, 'more': m} for a, v in more.items() for on, m in v.items()]}, lines=True)
    write(os.path.join(out, 'board.json'), {**d, 'notes': [{**{k: v for k, v in n.items() if k != 'more'}, **({'why': short(n['more'][0], 110)} if n.get('more') and n['on'] != MARKET else {})} for n in d['notes']]}, lines=True)


def board(out):
    b, more = load(out, 'board.json'), {(n['app'], n['on']): n['more'] for n in (load(out, 'detail.json') or {}).get('notes', [])}
    for n in (b or {}).get('notes', []):
        n.pop('why', None)
        if (n['app'], n['on']) in more:
            n['more'] = more[n['app'], n['on']]
    return b


def about(notes):
    out = {}
    for n in notes:
        out.setdefault(n['on'], []).append(n)
    return out


def opinions(ns, apps):
    """한 대상에 대한 근거별 의견: {뿌리: {방향들}}. 합친 답과 정상이 아닌 답은 빼고, 뿌리가 같으면 한 근거로 묶되 안에서 갈린 방향은 모두 남긴다"""
    out = {}
    for n in ns:
        a = apps[n['app']]
        if n['d'] and a['state'] == '정상' and not GIVERS[n['app']].get('mix'):
            out.setdefault(a['root'], set()).add(n['d'])
    return out


def split(ns, apps):
    """서로 다른 근거가 정반대로 말하는가"""
    o = opinions(ns, apps)
    return any('up' in o[a] and 'down' in o[b] for a in o for b in o if a != b)


# ── 받은함 ──
def inbox(app, apps, notes, now, since=None):
    """한 앱이 알아 둘 것만 추린다. 내가 낸 것은 빼고, 같은 쪽지는 한 번만 싣는다.
    since는 이 앱이 지난번에 받은 때. 그 뒤에 새로 나왔거나 바뀐 것만 new로 준다(처음 읽을 때는 그 밖의 사실도 함께)"""
    by, mine, used = about(notes), {n['on']: n for n in notes if n['app'] == app}, set()
    ok = lambda n: apps[n['app']]['state'] == '정상'  # noqa: E731
    others = lambda on: [n for n in by.get(on, []) if n['app'] != app]  # noqa: E731

    def line(n):
        return {'app': n['app'], 'on': n['on'], 'd': n['d'], 'say': n['say'], 'since': n['since'], 'asof': apps[n['app']]['asof'], **{x: n[x] for x in ('was', 'fixed') if x in n},
                **({'maybe_mine': True} if app in uses(n['app']) else {}), **({} if ok(n) else {'state': apps[n['app']]['state']})}

    def take(ns):
        out = [n for n in ns if (n['app'], n['on']) not in used]
        used.update((n['app'], n['on']) for n in out)
        return [line(n) for n in out]
    # 내 답과 정반대인 회사. 근거가 다른 앱의 반대만 '다른 근거'이고, 같은 자료를 달리 읽은 것과 합친 답은 따로 적는다
    clash = []
    for on, m in mine.items():
        far = [n for n in others(on) if {m['d'], n['d']} == {'up', 'down'} and ok(n) and ok(m) and app not in uses(n['app'])]
        kind = lambda n: '합친 답' if GIVERS[n['app']].get('mix') or GIVERS[app].get('mix') else '같은 근거' if apps[n['app']]['root'] == apps[app]['root'] else '다른 근거'  # noqa: E731
        if on != MARKET and far:
            clash.append({'on': on, 'mine': m['say'], 'others': [{**line(n), 'kind': kind(n)} for n in far]})
    clash.sort(key=lambda x: (-sum(o['kind'] == '다른 근거' for o in x['others']), x['on']))
    tickers = [on for on in by if on != MARKET and not on.startswith('업종:')]
    scope = set(mine) if app not in READERS and any(on in tickers for on in mine) else set(tickers)
    market, sector = take(others(MARKET)), take([n for n in notes if n['app'] != app and n['on'].startswith('업종:')])
    new = [n for n in notes if n['app'] != app and n['on'] in scope and ok(n) and (n['at'] >= since if since else 'was' in n or 'fixed' in n) and (n['app'], n['on']) not in used]
    new.sort(key=lambda n: (n['d'] is None, 'was' in n, n['at']), reverse=True)    # 드문 사실 먼저, 그다음 말이 바뀐 것
    got = take(new[:LIMIT])
    facts = sorted((n for n in notes if n['app'] != app and n['d'] is None and n['on'] in scope and ok(n) and not since and (n['app'], n['on']) not in used), key=lambda n: n['at'], reverse=True)
    apart = sorted((on for on in tickers if on in scope and split(others(on), apps)), key=lambda on: (any(len(v) > 1 for v in opinions(others(on), apps).values()), on))   # 근거마다 한목소리인 회사 먼저
    return {'app': app, 'market': market, 'sector': sector, 'opposite': clash[:LIMIT], 'opposite_n': len(clash), 'new': got, 'new_n': len(new), 'rest': [n for n in new if (n['app'], n['on']) not in used], 'facts': take(facts[:LIMIT]), 'facts_n': len(facts),
            'apart': apart[:LIMIT], 'apart_n': len(apart), 'gone': {k: v for k, a in apps.items() if k != app and (v := sorted(on for on, at in (a.get('left') or {}).items() if not since or at >= since))}, 'from': [k for k in apps if k != app]}


def build(hub, extra, now, out=None):
    out, private = out or place(extra.get('ledger')), bool(extra.get('ledger'))
    before = board(out)
    apps, notes = collect(hub, extra, now, private, before)
    d = {'rules': RULES, 'made': now, 'about': '앱마다 스스로 낸 답과 사실을 한자리에 모은 것. 받아들일지는 받은 앱이 정한다', 'apps': apps}
    if not private:
        by = about(notes)
        both = [on for on, ns in by.items() if len(opinions(ns, apps)) > 1]
        d['count'] = {'notes': len(notes), 'subjects': len(by), 'compared': len(both), 'apart': sum(split(by[on], apps) for on in both)}
    d['notes'] = notes
    save(out, d)
    if not private:
        keep(out, apps, notes, now)
    return d


def keep(out, apps, notes, now):
    """하루 한 줄. 서로 다른 근거가 정반대로 본 회사 수와, 앱 둘씩 얼마나 같은 답을 했는지. 누가 맞았는지는 매기지 않는다(그 일은 core/evo)"""
    if any(r['day'] == now[:10] for r in rows(os.path.join(out, 'log/*.jsonl'))):
        return None
    by = {a: {n['on']: n['d'] for n in notes if n['app'] == a and n['d'] and n['on'] != MARKET} for a in apps if apps[a]['state'] == '정상'}
    by = {a: v for a, v in by.items() if v}
    alike = {}
    for i, a in enumerate(by):
        for b in list(by)[i + 1:]:
            both = [t for t in by[a] if t in by[b]]
            if both and a not in uses(b) and b not in uses(a):
                alike[f'{a}+{b}'] = [sum(by[a][t] == by[b][t] for t in both), len(both)]
    apart = sum(split(ns, apps) for on, ns in about(notes).items() if on != MARKET)
    row = {'day': now[:10], 'made': now, 'asof': {a: apps[a]['asof'] for a in by}, 'alike': alike, 'apart': apart}
    add(os.path.join(out, 'log', f'{now[:7]}.jsonl'), row)
    return row


# ── 읽기와 답하기 ──
def private_app(app, ledger):
    """비공개 앱이면 장부 자리를, 공개 앱이면 허브 자리를 준다"""
    if app not in READERS:
        raise SystemExit(f'읽는 앱은 {", ".join(READERS)}')
    if not (TAKERS.get(app) or {}).get('private'):
        return False
    if not ledger:
        raise SystemExit(f'{app}은(는) 비공개라 --ledger가 있어야 합니다')
    return True


def finished(app, files):
    """이미 저장한 내 결과물과 그 지문. 남의 답을 먼저 보면 모두 비슷해지므로 순서를 기록으로 남긴다(잠그는 장치는 아니다)"""
    out = {}
    for f in files or []:
        d = load(f)
        i = READERS[app]['id'](os.path.abspath(f), d) if isinstance(d, dict) and d else None
        if not i:
            raise SystemExit(f'저장을 마친 결과물이 아닙니다: {f}')
        out[i] = hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]
    if not out:
        raise SystemExit('내 결과물을 먼저 저장하고 그 파일을 --of로 알려 준 뒤에 읽습니다')
    return out


def fresh(hub, ledger, now):
    """그 자리에서 다시 모은 게시판. 구루와 TOP100은 다른 저장소라 서버가 모은 것을 쓴다. 장부를 주면 비공개 쪽지까지"""
    b = board(HERE)
    if not b:
        raise SystemExit('게시판이 아직 없습니다')
    apps, notes = collect(hub, {}, now, False, b, only=[k for k in GIVERS if k not in ('guru', 'top100')])
    if ledger:
        p = board(place(ledger))
        if not p:
            raise SystemExit('장부의 비공개 게시판이 아직 없습니다(서버 share-private)')
        apps, notes = {**apps, **p['apps']}, notes + p['notes']
    return apps, notes


def deep(on, apps, notes, now, but=None):
    """한 대상을 앱마다 어떻게, 왜 그렇게 봤는지"""
    out = []
    for n in notes:
        if n['on'] == on and n['app'] != but:
            a = apps[n['app']]
            out += [f"- {a['name']}: {n['say']} ({a['way']}. {dated(a, now)}{'' if a['state'] == '정상' else ', ' + a['state']})"] + [f'  · {m}' for m in n.get('more') or []]
    return out


def look(hub, subjects, ledger, now):
    apps, notes = fresh(hub, ledger, now)
    return '\n'.join(x for on in subjects for x in [f'## {on}'] + (deep(on, apps, notes, now) or ['- 말한 앱이 없음']))


def letter_for(hub, app, files, ledger, now, subjects=None):
    """결과물을 낸 AI가 읽는 글. 그 자리에서 다시 모으므로 가장 새 것이다. 비공개 쪽지는 비공개 앱에만 준다"""
    secret, mine = private_app(app, ledger), finished(app, files)
    apps, notes = fresh(hub, ledger if secret else None, now)
    seen = os.path.join(place(ledger if secret else None), 'seen', f'{app}.jsonl')
    last = (rows(seen) or [{}])[-1]
    x = inbox(app, apps, notes, now, last.get('at'))
    nm, mark = lambda k: apps[k]['name'], {'up': '좋게', 'mid': '기다림', 'down': '나쁘게', None: '사실'}  # noqa: E731

    def row(n):
        tail = [dated(apps[n['app']], now)] + ([n['state']] if n.get('state') else []) + (['내 답이 이미 섞여 있을 수 있음'] if n.get('maybe_mine') else []) + ([f"앞서는 {n['was']}"] if n.get('was') else []) + (['고쳐진 사실'] if n.get('fixed') else [])
        return f"- {nm(n['app'])} [{mark[n['d']]}] {'' if n['on'] == MARKET else n['on'] + ' '}{n['say']} ({', '.join(tail)})"
    known = load(HERE, 'facts.json')
    mine_on = {n['on'] for n in notes if n['app'] == app} | set(subjects or ())
    told, ids, end = F.brief(known, now, last.get('at'), mine_on, last.get('upto')) if known else (['## 사실', '- 사실 파일(facts.json)이 없어 실적과 매크로 발표를 확인하지 못함'], [], last.get('upto'))
    out = told + ['', f'# 다른 앱이 본 것 ({now[:16]}에 모음)', '받아들일 의무는 없다. 의견이 다르면 내 답을 그대로 둔다. 내 글의 사실이 틀렸을 때만 원자료를 확인하고 고친다. 수가 많다고 따라가지 않는다.', '', '## 시장'] + [row(n) for n in x['market']]
    for k, t in (('sector', '업종'), ('new', f"지난번에 읽은 뒤 새로 나왔거나 바뀐 것 {x['new_n']}개 가운데"), ('facts', f"그 밖의 사실 {x['facts_n']}개 가운데")):
        if x[k]:
            out += ['', f'## {t}'] + [row(n) for n in x[k]]
    if x['rest']:                                                 # 다 싣지 못한 것도 이름은 빠짐없이 준다
        out += ['', '## 새로 바뀐 나머지(이름만, 자세히는 look)'] + [f"- {nm(k)}: {', '.join(n['on'] for n in x['rest'] if n['app'] == k)}" for k in dict.fromkeys(n['app'] for n in x['rest'])]
    if x['apart_n']:
        by = about(notes)
        out += ['', f"## 서로 다른 근거가 정반대로 보는 회사 {x['apart_n']}곳 가운데"] + [f"- {on}: " + ', '.join(f"{r} {'·'.join(mark[d] for d in sorted(v))}" for r, v in opinions(by[on], apps).items()) for on in x['apart']]
    focus = [MARKET] + list(dict.fromkeys(subjects or [n['on'] for n in notes if n['app'] == app and n['on'] != MARKET][:12]))      # 내가 다룬 회사는 왜 그렇게 봤는지까지
    for on in focus:
        d = deep(on, apps, notes, now, but=app)
        if d:
            out += ['', f"## {'시장' if on == MARKET else on}, 왜 그렇게 봤나"] + d
    if x['gone']:
        out += ['', '## 거둬들인 말'] + [f"- {nm(k)}: {', '.join(v)}" for k, v in x['gone'].items()]
    out += ['', f'다른 회사도 보려면: python3 core/share/board.py look <티커>… 남길 말이 있을 때만: python3 core/share/board.py answer {app} --from <앱> --on <대상> --did {"|".join(DID)} --why "한 줄"', '앱 이름: ' + ', '.join(f'{k}={v["name"]}' for k, v in apps.items())]
    text = '\n'.join(out)
    return text, seen, {'at': now, 'of': mine, 'got': len(x['market']) + len(x['sector']) + len(x['new']) + len(x['facts']), 'apps': sorted(x['from']), 'facts': ids, 'upto': end}


def read(*a, **k):
    """글을 다 내보낸 뒤에 받은 기록을 남긴다. 결과물은 지문만"""
    text, seen, row = letter_for(*a, **k)
    print(text, flush=True)
    add(seen, row)
    return text


def answer(app, frm, on, did, why, src, ledger, now):
    """남길 말이 있을 때만. 받은 적이 있는 앱이, 게시판에 있는 쪽지에 대해서만 답한다"""
    secret = private_app(app, ledger)
    here = place(ledger if secret else None)
    if did not in DID or not (why or '').strip() or frm == app:
        raise SystemExit('다른 앱 이름, --did 세 가지 중 하나, --why 한 줄이 모두 있어야 합니다')
    if did == '틀린곳찾음' and not (src or '').strip():
        raise SystemExit('틀린 곳을 찾았으면 확인한 원자료를 --src에 적습니다')
    last = (rows(os.path.join(here, 'seen', f'{app}.jsonl')) or [None])[-1]
    notes = (load(HERE, 'board.json') or {}).get('notes', []) + ((load(here, 'board.json') or {}).get('notes', []) if secret else [])
    if not last or not any((n['app'], n['on']) == (frm, on) for n in notes):
        raise SystemExit('먼저 read로 받은 쪽지에만 답할 수 있습니다')
    add(os.path.join(here, 'answers', f'{now[:7]}.jsonl'), {'at': now, 'app': app, 'of': sorted(last['of']), 'from': frm, 'on': on, 'did': did, 'why': why.strip()[:200], **({'src': src.strip()[:200]} if src else {})})


# ── 점검 ──
def last_slots(now, back=8):
    """지난 여드레 동안 서버가 모았어야 하는 때. 두 시간까지는 기다린다"""
    t, out = when(now), []
    for i in range(back + 1):
        d = t.date() - dt.timedelta(days=i)
        out += [dt.datetime(d.year, d.month, d.day, h, m, tzinfo=KST) for dow, h, m in SLOTS if d.weekday() in dow]
    return sorted(x for x in out if x + dt.timedelta(hours=2) <= t)


def check(hub, now, ledger=None, out=None, runs=()):
    """끊긴 곳. 공개 회차는 공개 앱만, 장부 회차는 비공개 앱만 본다"""
    out = out or place(ledger)
    b, bad = load(out, 'board.json') or {}, []
    if not b or when(now) - when(b['made']) > dt.timedelta(hours=26):
        bad.append({'kind': '게시판', 'app': 'board', 'why': '하루 넘게 새로 모으지 못함'})
    if not ledger:
        if runs:                                                  # 저녁 회차가 살아 있어도 아침 회차가 빠지면 드러난다
            slots = [s for s in last_slots(now) if s >= when(min(runs))]
            miss = [s for s, nxt in zip(slots, slots[1:] + [when(now) + dt.timedelta(minutes=1)]) if not any(s - dt.timedelta(minutes=5) <= when(r) < nxt - dt.timedelta(minutes=5) for r in runs)]
            bad += [{'kind': '회차 빠짐', 'app': 'board', 'product': s.isoformat(), 'why': f'{s:%m/%d %H:%M} 회차에 모으지 못함'} for s in miss]
    for k, a in (b.get('apps') or {}).items():
        if a['state'] != '정상':
            bad.append({'kind': '안 냄', 'app': k, 'state': a['state'], 'why': f"{a['name']}: {a['state']}" + (f"(마지막 자료 {a['asof']})" if a.get('asof') else '')})
        elif old(a, now) and when(now) - when(a['until']) > dt.timedelta(hours=LAG):
            bad.append({'kind': '묵음', 'app': k, 'why': f"{a['name']}: {a['asof']} 종가에 머물러 있음(그 뒤에 끝난 장이 안 들어감)"})
    known = load(HERE if ledger else out, 'facts.json')
    if not ledger and (known or out == HERE):                     # 시험용 임시 자리에만 사실 파일이 없을 수 있다
        bad += F.problems(known, now)
    if out == HERE:
        d = load(out, 'drill.json') or {}
        if not d or when(now) - when(d['made']) > dt.timedelta(days=8):
            bad.append({'kind': '1주 점검', 'app': 'drill', 'why': f"정보 연동 1주 점검이 여드레 넘게 돌지 않음(마지막 {(d.get('made') or '없음')[:10]})"})
    readers = {}
    for k, r in READERS.items():
        if bool((TAKERS.get(k) or {}).get('private')) != bool(ledger):
            continue
        name, made, got, log = (GIVERS.get(k) or TAKERS.get(k) or {}).get('name', k), r['made'](hub, ledger), {}, rows(os.path.join(out, 'seen', f'{k}.jsonl'))
        for s in log:
            for i in s.get('of') or ():
                if clock(s.get('at')):
                    got.setdefault(i, clock(s['at']))
        blind = [i for i, at in made.items() if not clock(at)]
        if not made or blind:
            bad.append({'kind': '결과물', 'app': k, 'why': f"{name}: 결과물이 나온 시각을 읽지 못함({', '.join(blind) or '결과물 없음'})"})
        done = {}
        for i, at in made.items():
            if clock(at) and clock(at) >= when(START):
                end = clock(at) + dt.timedelta(hours=GRACE)
                done[i] = ('받음' if got[i] <= end else '늦게 받음') if i in got else '안 받음' if when(now) > end else '기다림'
        readers[k] = {'name': name, 'products': done}
        left = unread(known, log, now)
        if left:
            readers[k]['facts_left'] = len(left)
            bad.append({'kind': '사실 안 받음', 'app': k, 'why': f"{name}: 마지막으로 읽을 때 들어와 있던 사실 {len(left)}개를 받지 못함({', '.join(left[:5])})"})
        base = max([clock(s['at']) for s in log if clock(s.get('at'))] + [when(F.BORN)])
        if k in EVERY and when(now) - base > dt.timedelta(days=EVERY[k]):
            bad.append({'kind': '오래 안 읽음', 'app': k, 'why': f'{name}: {EVERY[k]}일 넘게 게시판과 사실을 읽지 않음(마지막 {base:%m/%d %H:%M})'})
        pre = rows(os.path.join(out, 'seen/told', f'{k}.jsonl'))
        bad += [{'kind': '쓰기 전에 사실 안 봄', 'app': k, 'product': i, 'why': f'{name}: {i} 결과물을 쓰기 전 열두 시간 안에 사실 파일을 본 기록이 없음'} for i, at in made.items()
                if clock(at) and clock(at) >= when(TOLD) and when(now) > clock(at) + dt.timedelta(hours=GRACE) and not any(clock(s.get('at')) and dt.timedelta(0) <= clock(at) - clock(s['at']) <= dt.timedelta(hours=12) for s in pre)]
        bad += [{'kind': '안 받음', 'app': k, 'product': i, 'why': f'{name}: {i} 결과물을 낸 뒤 게시판을 받은 기록이 없음'} for i, v in done.items() if v == '안 받음']
    return bad, readers


def unread(known, log, now):
    """마지막으로 읽던 때 이미 들어와 있었는데 넘겨받지 못한 사실. 받은 번호를 남기기 시작한 뒤의 기록만 본다"""
    log = [s for s in log if s.get('upto') is not None and clock(s.get('at'))]
    if not known or not log:
        return []
    had = {i for s in log for i in s.get('facts') or []}
    start, end = when(log[0]['at']), when(log[-1]['at'])
    return [f['id'] for f in known['facts'] if f['state'] == F.ACTUAL and f.get('in_at') and start < when(f['in_at']) <= end and not (f.get('first') and f.get('rev', 1) == 1) and F.live(f, log[-1]['at'])
            and f['id'] + (f"#{f['rev']}" if f.get('rev', 1) > 1 else '') not in had]


def shape(b):
    """앱마다 쪽지 수와 쪽지 한 장의 세부 줄 수"""
    more, out = {}, {}
    for n in (b or {}).get('notes', []):
        more.setdefault(n['app'], []).append(len(n.get('more') or []))
    for k, v in more.items():
        out[k] = [len(v), round(sum(v) / len(v), 2)]
    return out


def shrunk(shapes, b):
    """앱이 문구나 칸 이름을 바꿔 내용이 말없이 빠졌는가. 지난 열 번의 가운데 값과 견준다"""
    bad, mid = [], lambda v: sorted(v)[len(v) // 2]  # noqa: E731
    here = shape(b)
    for k in sorted({k for s in shapes for k in s} - set(here)):
        if sum(k in s for s in shapes) >= 3:
            bad.append({'kind': '내용 줄어듦', 'app': k, 'product': '쪽지 수', 'why': f"{GIVERS[k]['name'] if k in GIVERS else k}: 늘 내던 쪽지가 하나도 없음"})
    for k, now in here.items():
        past = [s[k] for s in shapes if k in s]
        if len(past) < 3 or mid([p[0] for p in past]) < MANY:
            continue
        for i, what in ((0, '쪽지 수'), (1, '쪽지 한 장의 세부 줄 수')):
            usual = mid([p[i] for p in past])
            if usual and now[i] < usual * SHRINK:
                bad.append({'kind': '내용 줄어듦', 'app': k, 'product': what, 'why': f"{GIVERS[k]['name'] if k in GIVERS else k}: {what}가 평소 {usual:g}에서 {now[i]:g}(으)로 줄어듦. 앱의 자료 칸 이름이 바뀌었는지 본다"})
    return bad


def letter(hub, bad, state, now, ledger=None):
    """같은 끊김이 두 번 이어지면 담당에게 알린다. 편지는 하루 한 장에 모으고, 지나간 회차는 한 번만 적는다. 장부 회차의 편지는 장부에만 쓴다.
    남의 서버 작업은 건드리지 않는다. 밀린 작업을 다시 돌리는 일은 실행기와 fin-watch가 한다"""
    old, out = state or {}, {}
    for x in bad:
        p = dict(old.get(f"{x['kind']}:{x['app']}:{x.get('product', '')}") or {'first': now, 'n': 0})
        p['n'] += 1
        out[f"{x['kind']}:{x['app']}:{x.get('product', '')}"] = p
    out['편지'] = old.get('편지') or ''
    send = [(x, p) for x, p in zip(bad, out.values()) if p['n'] >= 2 and not ('product' in x and p.get('told'))]
    if send and out['편지'] != now[:10]:
        out['편지'] = now[:10]
        for _, p in send:
            p['told'] = now[:10]
        at = now[:16].replace('-', '').replace('T', '-').replace(':', '')
        box = os.path.join(ledger, 'mail/finance/in') if ledger else os.path.join(hub, 'core/signal/finance/inbox')
        os.makedirs(box, exist_ok=True)
        with open(os.path.join(box, f'{at}-share-끊김.md'), 'w', encoding='utf-8') as f:
            f.write(f"# 앱끼리 정보 주고받기에서 끊긴 곳 {len(send)}개\n- 보낸 곳: 서버 core/share/board.py\n- 받는 곳: finance\n- 급함: 다음 정기\n- 종류: 점검\n\n" + ''.join(f"- {x['why']}\n" for x, _ in send) + '\n고치는 법은 core/share/README.md 「끊겼을 때」.\n')
    return out


def status(out, bad, readers, state, runs, now):
    past = (load(out, 'status.json') or {}).get('shapes') or []
    log, ans = rows(os.path.join(out, 'log/*.jsonl')), [a for a in rows(os.path.join(out, 'answers/*.jsonl')) if days(a['at'], now) <= 28]
    pair = {}
    for r in log:
        for k, (a, n) in r['alike'].items():
            pair.setdefault(k, []).append((a, n))
    rate = lambda v: round(sum(a for a, _ in v) / sum(n for _, n in v), 3)  # noqa: E731
    b = load(out, 'board.json') or {}
    d = {'rules': RULES, 'made': now, 'ok': not bad, 'bad': bad, 'count': b.get('count'), 'apps': {k: {x: a[x] for x in ('name', 'asof', 'until', 'state', 'n') if x in a} for k, a in (b.get('apps') or {}).items()},
         'readers': readers, 'answers': {x: sum(a['did'] == x for a in ans) for x in DID}, 'alike': {k: {'first20': rate(v[:20]), 'last20': rate(v[-20:]), 'days': len(v)} for k, v in pair.items()}, 'runs': runs, 'shapes': past, 'state': state}
    write(os.path.join(out, 'status.json'), d)
    return d


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=['build', 'read', 'answer', 'check', 'look', 'show'])
    a.add_argument('app', nargs='*')
    for k in ('of', 'on'):
        a.add_argument(f'--{k}', nargs='+')
    for k in ('hub', 'ledger', 'guru', 'top100', 'from', 'did', 'why', 'src', 'now'):
        a.add_argument(f'--{k}')
    a.add_argument('--fix', action='store_true')
    x = a.parse_args()
    hub, now = x.hub or HUB, x.now or dt.datetime.now(KST).isoformat(timespec='seconds')
    one = (x.app or [None])[0]
    if x.do == 'build':
        d = build(hub, {'ledger': x.ledger, 'guru': x.guru, 'top100': x.top100}, now)
        for v in d['apps'].values():
            print(f"{v['name']}: {v['state']} · {dated(v, now)} · 쪽지 {v['n']}장")
        print(d.get('count') or '')
    elif x.do == 'read':
        read(hub, one, x.of, x.ledger, now, x.on)
    elif x.do == 'look':
        print(look(hub, x.app, x.ledger, now))
    elif x.do == 'answer':
        answer(one, getattr(x, 'from'), (x.on or [None])[0], x.did, x.why, x.src, x.ledger, now)
    elif x.do == 'check':
        out = place(x.ledger)
        old, made = load(out, 'status.json') or {}, (load(out, 'board.json') or {}).get('made')
        runs = sorted(set(old.get('runs') or []) | ({made} if made else set()))[-30:]
        bad, readers = check(hub, now, x.ledger, runs=runs)
        bad += shrunk(old.get('shapes') or [], board(out))
        d = status(out, bad, readers, old.get('state') or {}, runs, now)                       # 점검 결과부터 남기고
        d['shapes'] = (d['shapes'] + [shape(board(out))])[-10:]
        write(os.path.join(out, 'status.json'), d)
        if x.fix:                                                                             # 그다음에 알린다
            d = status(out, bad, readers, letter(hub, bad, old.get('state'), now, x.ledger), runs, now)
        print('끊긴 곳 없음' if d['ok'] else '\n'.join(f"{b['kind']} · {b['why']}" for b in bad))
    else:
        print(json.dumps(load(place(x.ledger), 'status.json'), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
