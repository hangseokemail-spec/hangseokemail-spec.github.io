#!/usr/bin/env python3
"""고친 문장 목록(core/polish/corpus/)과 규칙이 저절로 늘어나게 하는 도구.

  python3 core/polish/learn.py add --bad "나쁜 말" --good "바꿀 말" [--by 석스님] [--quote "원문"] [--mark]
        새로 지적받은 표현을 규칙으로 더한다. 좋은 글에 많이 걸리면 스스로 '표시'로 낮춘다.
  python3 core/polish/learn.py pair <고치기 전 파일> <고친 뒤 파일> --app brief [--src "12/24 판"]
        같은 모양의 두 파일(json·글)을 비교해 달라진 문장을 목록에 더한다.
  python3 core/polish/learn.py harvest [--hours 26] [--ledger 폴더]
        지난 하루 허브에서 글을 고친 커밋(말투·윤문·표현·문구·쉬운 말)과 API가 스스로 고친 문장(core/ops/ask/ledger/plain/)을 더하고 build까지 한다.
  python3 core/polish/learn.py build      목록에서 세 번 넘게 바뀐 표현을 자동 규칙(plain_auto.json, 모두 '표시')으로 만든다
  python3 core/polish/learn.py book       고친 기록에서 되풀이된 실수를 세어 book.json(글 쓰는 지시문에 저절로 붙음)과 BOOK.md(사람이 읽는 기록장)를 다시 쓴다
  python3 core/polish/learn.py log <polish_pub 기록.json> --app brief --src "12/25 판"   칸째 다시 쓴 글을 문장 짝으로 나눠 까닭(버릇 이름)과 함께 더한다
  python3 core/polish/learn.py test       규칙마다 몇 문장을 잡고, 고친 뒤 글을 잘못 잡는 비율이 얼마인지
  python3 core/polish/learn.py stats      앱별·유형별 몇 문장
  python3 core/polish/learn.py status     화면 글과 최근 브리프에 어색한 표현이 얼마나 있는지 재어 status.json에 적는다(서버 polish-daily, 매일 21:50)

비공개 앱(자산관리사·글로벌 리서치)의 문장은 공개 저장소에 두지 않는다 — 원문은 seoks-ledger polish/private.jsonl(--ledger를 줄 때만), 여기에는 유형별 수만.
표준 라이브러리만.
"""
import datetime as dt
import difflib
import glob
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import must  # noqa: E402
import plain  # noqa: E402

CORPUS = os.path.join(HERE, 'corpus')
AUTO = os.path.join(HERE, 'plain_auto.json')
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
PRIVATE = re.compile(r'^(wealth/|core/wealth/|core/toss/|core/kis/)')
# 화면 글·날마다 나가는 글이 있는 곳만 본다(일감·편지·기록은 뺌)
SCREEN = re.compile(r'^(brief|seokonomy|ta|pb|fund|regime|stock|radar|chart|wealth)/[^ ]*\.(js|html|py)$|^core/(pb|regime|wealth)/[a-z_]+\.py$|^core/brief/editions/[\d-]+\.json$')
WORDS = re.compile(r'말투|윤문|표현|문구|쉬운 말|평소 말|글 다듬|글 고침')


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def rows():
    out = []
    for p in sorted(glob.glob(os.path.join(CORPUS, '*.jsonl'))):
        for ln in open(p, encoding='utf-8'):
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def key(b, a):
    return re.sub(r'\s+', ' ', b).strip() + '\t' + re.sub(r'\s+', ' ', a).strip()


def save(new, ledger=None):
    """새 짝만 더한다 → (더한 수, 비공개라 유형만 센 수)"""
    have = {key(r['before'], r['after']) for r in rows() if 'before' in r}
    month = dt.datetime.now(KST).strftime('%Y-%m')
    pub, priv = [], []
    for r in new:
        k = key(r['before'], r['after'])
        if k in have:
            continue
        have.add(k)
        (priv if r['app'] in plain.PRIVATE else pub).append(r)
    os.makedirs(CORPUS, exist_ok=True)
    if pub:
        with open(os.path.join(CORPUS, month + '.jsonl'), 'a', encoding='utf-8') as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in pub)
    if priv:
        if ledger and os.path.isdir(ledger):
            p = os.path.join(ledger, 'polish', 'private.jsonl')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            old = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
            priv = [r for r in priv if json.dumps(r['before'], ensure_ascii=False) not in old]
            with open(p, 'a', encoding='utf-8') as f:
                f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in priv)
        c = Counter((r['app'], r.get('kind') or '표현') for r in priv)
        p = os.path.join(CORPUS, 'private_count.json')
        d = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
        for (app, k), n in c.items():
            d.setdefault(app, {})[k] = d.get(app, {}).get(k, 0) + n
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return len(pub), len(priv)


def pairs(ts1, ts2):
    """두 글 목록에서 조금 달라진 문장 짝"""
    a = [s for t in ts1 for s in plain.sentences(t)]
    b = [s for t in ts2 for s in plain.sentences(t)]
    out = []
    for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != 'replace' or j - i != m - k:
            continue      # 문장 수가 달라진 곳은 내용이 바뀐 것일 수 있어 뺀다
        for x, y in zip(a[i:j], b[k:m]):
            if 0.45 < difflib.SequenceMatcher(None, x, y).ratio() < 1 and re.findall(r'\d+', x) == re.findall(r'\d+', y) and len(x) < 400:
                out.append((x, y))
    return out


def cmd_add():
    bad, good = arg('--bad'), arg('--good')
    if not bad or not good:
        sys.exit('--bad 와 --good 이 필요합니다')
    p = os.path.join(HERE, 'plain.json')
    d = json.load(open(p, encoding='utf-8'))
    rx = arg('--rx') or r'(?<![가-힣])' + re.escape(bad).replace(r'\ ', r'\s')
    after = [r['after'] for r in rows() if 'after' in r]
    n = sum(1 for t in after if re.search(rx, t))
    lv = '표시' if '--mark' in A or n > max(3, len(after) * 0.005) else '막음'
    if any(re.search(r['rx'], bad) and r['lv'] == '막음' for r in d['rows']):
        print('이미 막는 표현입니다')
        return
    ids = [int(re.sub(r'\D', '', r['id'])) for r in d['rows']]
    d['rows'].insert(-1, {'id': f'R{max(ids) + 1:02d}', 'lv': lv, 'type': arg('--type', '옛말'), 'rx': rx, 'bad': bad, 'good': good, 'ex': [], 'guide': lv == '막음',
                          'by': arg('--by', '세션'), 'at': dt.datetime.now(KST).strftime('%Y-%m-%d'), **({'quote': arg('--quote')} if arg('--quote') else {})})
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'더함: {bad} → {good} ({lv}, 고친 뒤 글 {len(after)}문장 가운데 {n}곳에 걸림)')


def cmd_pair():
    fs = [x for i, x in enumerate(A[1:], 1) if not x.startswith('--') and not A[i - 1].startswith('--')]
    app, src = arg('--app', '?'), arg('--src', '')
    now = dt.datetime.now(KST).strftime('%Y-%m-%d')
    new = [{'app': app, 'before': b, 'after': a, 'kind': '', 'src': src, 'at': now} for b, a in pairs(plain.texts(fs[0]), plain.texts(fs[1]))]
    print('더한 문장 %d · 비공개 %d' % save(new, arg('--ledger')))


def git(*a):
    return subprocess.run(['git', '-C', HUB, *a], capture_output=True, text=True, errors='replace').stdout


def cmd_harvest():
    new, now = [], dt.datetime.now(KST).strftime('%Y-%m-%d')
    if git('rev-parse', '--is-shallow-repository').strip() == 'true':      # 서버 사본은 커밋 하나뿐이라 지난 이틀치만 더 받는다
        subprocess.run(['git', '-C', HUB, 'fetch', '-q', '--shallow-since=2 days ago', 'origin', 'main'], timeout=300)
    for ln in git('log', f"--since={arg('--hours', '26')} hours ago", '--no-merges', '--format=%h%x09%s').splitlines():
        h, _, sub = ln.partition('\t')
        if not WORDS.search(sub):
            continue
        for f in git('show', '--name-only', '--format=', h).splitlines():
            if not SCREEN.match(f) or re.search(r'test|version', f):
                continue
            x, y = git('show', f'{h}~1:{f}'), git('show', f'{h}:{f}')
            if not x or not y:
                continue
            ext = os.path.splitext(f)[1]
            app = 'wealth' if PRIVATE.match(f) else f.split('/')[1] if f.startswith('core/') else f.split('/')[0]
            try:
                got = pairs(quoted(x, ext), quoted(y, ext))
            except ValueError:
                continue
            new += [{'app': app, 'before': b, 'after': a, 'kind': '', 'src': f'커밋 {h}', 'at': now} for b, a in got]
    for p in sorted(glob.glob(os.path.join(HUB, 'core', 'ops', 'ask', 'ledger', 'plain', '*.jsonl')))[-2:]:
        new += [json.loads(ln) for ln in open(p, encoding='utf-8') if ln.strip()]
    print('더한 문장 %d · 비공개 %d' % save(new, arg('--ledger')))
    cmd_build()
    cmd_book()


def quoted(raw, ext):
    """화면 코드에서는 따옴표·태그 사이 한글만 본다"""
    if ext == '.json':
        return plain._texts(raw, ext)
    raw = re.sub(r'/\*[\s\S]*?\*/|<!--[\s\S]*?-->|(?m:^\s*//.*$)|(?m:^\s*#.*$)', ' ', raw)
    return [t for t in re.findall(r'''(?<=['"`>}])[^'"`<>{}\n]*[가-힣][^'"`<>{}\n]*(?=['"`<{$])''', raw) if len(t.strip()) >= 4]


def cmd_build():
    """되풀이해 바뀐 표현을 자동 규칙으로. 사람 글에 흔한 낱말(common.txt)과 고친 뒤 글에 남은 말은 뺀다."""
    rs = [r for r in rows() if 'before' in r]
    after = '\n'.join(r['after'] for r in rs)
    p = os.path.join(HERE, 'common.txt')
    common = set(open(p, encoding='utf-8').read().split()) if os.path.exists(p) else set()
    main = [re.compile(r['rx']) for r in json.load(open(os.path.join(HERE, 'plain.json'), encoding='utf-8'))['rows']]
    c = defaultdict(list)
    for r in rs:
        a, b = r['before'].split(), r['after'].split()
        for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op == 'replace' and j - i <= 3:
                x = ' '.join(a[i:j]).strip('.,()\'"·:‘’“” ')
                if re.fullmatch(r'[가-힣 ]{2,20}', x):
                    c[x].append((r, ' '.join(b[k:m])))
    out = []
    for x, v in sorted(c.items(), key=lambda t: -len(t[1])):
        if len({r['before'] for r, _ in v}) < 3 or x in common or x in after or any(m.search(x) for m in main):
            continue
        good = Counter(re.sub(r'[⟦⟧\d().,]', '', g).strip() for _, g in v).most_common(1)[0][0]
        if not good:
            continue
        out.append({'id': f'A{len(out) + 1:02d}', 'lv': '표시', 'type': '자동', 'rx': r'(?<![가-힣])' + re.escape(x).replace(r'\ ', r'\s') + r'(?![가-힣])',
                    'bad': x, 'good': good, 'n': len(v), 'ex': [v[0][0]['before'][:120], v[0][0]['after'][:120]]})
    json.dump({'about': 'learn.py build가 다시 쓰는 파일 — 손으로 고치지 않는다. 세 문장 넘게 같은 말을 고쳤으면 들어온다(모두 표시).', 'rows': out},
              open(AUTO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'자동 규칙 {len(out)}개')


def kind_of(b, a):
    """왜 고쳤나 — 고치기 전에는 있고 고친 뒤에는 준 버릇 이름"""
    for rx, h in plain.habits():
        if len(rx.findall(b)) > len(rx.findall(a)):
            return h['name']
    return ''


def cmd_log():
    d = json.load(open(A[1], encoding='utf-8'))
    app, src, at = arg('--app', 'brief'), arg('--src', ''), dt.datetime.now(KST).strftime('%Y-%m-%d')
    new = []
    for x in d.get('done') or d.get('decisions') or []:
        b0, a0 = x.get('before'), x.get('after') or x.get('final')
        if not isinstance(b0, str) or not isinstance(a0, str):
            continue
        B, C = plain.sentences(b0), plain.sentences(a0)
        have = set(C)
        for i, b in enumerate(B):
            if b in have or len(b) > 400:
                continue
            best = (0, '')
            for j in range(max(0, i - 3), min(len(C), i + 6)):       # 자리가 비슷한 문장 하나, 또는 나뉜 두 문장
                for t in (C[j], ' '.join(C[j:j + 2])):
                    r = difflib.SequenceMatcher(None, b, t).ratio()
                    if r > best[0]:
                        best = (r, t)
            if best[0] > .42 and best[1] != b:
                new.append({'app': app, 'before': b, 'after': best[1], 'kind': kind_of(b, best[1]), 'src': src, 'at': at})
    print('더한 문장 %d · 비공개 %d' % save(new, arg('--ledger')))
    cmd_book()


def cmd_book():
    """버릇마다 몇 번 고쳤나 → book.json, BOOK.md. 최근 14일 것을 세 번 친다(요즘 되풀이되는 실수가 위로)."""
    since = (dt.datetime.now(KST) - dt.timedelta(days=14)).strftime('%Y-%m-%d')
    rs = [r for r in rows() if 'before' in r]
    out = []
    for rx, h in plain.habits():
        hit = [r for r in rs if len(rx.findall(r['before'])) > len(rx.findall(r['after']))]
        if not hit:
            continue
        ok = [r for r in hit if not rx.search(r['after']) and 18 < len(r['before']) < (220 if h['id'] == 'H09' else 110) and len(r['after']) > 12 and not any(x['lv'] == '막음' for x, _, _ in plain.scan_text(r['after']))
              and not re.search(r'[⟦{]', r['before'] + r['after']) and .45 < difflib.SequenceMatcher(None, r['before'], r['after']).ratio() < .93]
        ok.sort(key=lambda r: (r['at'], -abs(60 - len(r['before']))), reverse=True)
        ex = (ok or hit)[:4]
        out.append({'id': h['id'], 'name': h['name'], 'n': len(hit), 'recent': sum(r['at'] >= since for r in hit), 'cap': h.get('cap'), 'tip': h['tip'],
                    'ex': [ex[0]['before'], ex[0]['after']] if ex else ['', ''], 'more': [[r['before'], r['after'], r['src']] for r in ex[1:]]})
    out.sort(key=lambda r: -(r['n'] + 2 * r['recent']))
    rowsx = [r for r in out if r['ex'][0]]
    json.dump({'about': 'learn.py book이 다시 쓰는 파일 — 손으로 고치지 않는다. plain.py --guide가 위에서부터 여섯을 글 쓰는 지시문에 붙인다.', 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'corpus': len(rs), 'rows': rowsx},
              open(os.path.join(HERE, 'book.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    lay = []
    p = os.path.join(HERE, 'layout.jsonl')
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                lay.append(json.loads(ln))
            except ValueError:
                pass
    lay = [x for x in lay if x.get('after')][-12:][::-1]
    md = ['# 윤문 기록장 — 되풀이된 실수와 고친 예', '',
          '석스님 2026-12-27 "윤문 보고 수정한 기록 다 모아 남겨놓고 같은 실수 하지 않게 글 쓸때 그거 보게해..같은 실수 반복하지 않게.."', '',
          f'고친 문장 {len(rs):,}개(`corpus/`)에서 `learn.py book`이 저절로 다시 쓴다(매일 21:50, 판을 고칠 때마다). 손으로 고치지 않는다. 버릇을 더하려면 `plain.json`의 `habits`에 넣는다.', '',
          '글 쓰는 지시문에는 위에서부터 여섯이 저절로 붙고(`plain.py --guide`), 한글 1만 자에 정해진 횟수를 넘으면 내보내기 전에 막힌다(`voice.py`).', '',
          '## 맨 먼저: 윤문팀 필수 확인표', '', '석스님 2026-12-27 "이것들 고친거 다 모아놓고.. 다음에 같은 실수 하지 않게 단단히 조치해.. 윤문팀은 필수적으로 확인하게 하고".',
          f"목록은 `must.json`, 답은 `must.py sign`으로 남긴다. 글 줄({sum(r['kind'] == '글' for r in must.rows())}개)이 하나라도 비면 {must.load()['from']} 판부터 내보내기 전 검사가 막는다.", '',
          '| 번호 | 무엇 | 볼 것 | 전 → 후 | 석스님 말씀 | 자동으로 막는 곳 |', '|---|---|---|---|---|---|']
    for r in must.rows():
        md.append(f"| {r['id']} {r['kind']} | {r['name']} | {r['look']} | {(r['before'] + ' → ' if r['before'] else '') + r['after'] or '-'} | {r['said'] and chr(34) + r['said'] + chr(34) or '윤문 규칙'} | {r['guard']} |")
    md.append('')
    for i, r in enumerate(rowsx, 1):
        md += [f"## {i}. {r['name']} — {r['n']}번 고침(최근 두 주 {r['recent']}번)", '', f"{r['tip']}." + (f" 1만 자에 {r['cap']:g}번까지." if r.get('cap') is not None else ''), '', f"- 전: {r['ex'][0]}", f"- 후: {r['ex'][1]}"]
        for b, a, _ in r['more']:
            md += [f'- 전: {b}', f'- 후: {a}']
        md.append('')
    if lay:
        md += ['## 글자 정렬에서 고친 것', '']
        for x in lay:
            md += [f"- {x['at']} {x['app']} {x['where']}: {x.get('what', '')}", f"  - 전: {x.get('before', '')}", f"  - 후: {x['after']}", f"  - 이유: {x.get('why', '')}"]
    open(os.path.join(HERE, 'BOOK.md'), 'w', encoding='utf-8').write('\n'.join(md).rstrip() + '\n')
    print('되풀이된 실수', [(r['name'], r['n']) for r in rowsx])


def cmd_test():
    rs = [r for r in rows() if 'before' in r]
    n = max(1, len(rs))
    later = {r['before'].strip() for r in rs}      # 다시 고친 문장은 '고친 뒤 글'로 세지 않는다
    na = max(1, sum(r['after'].strip() not in later for r in rs))
    b1 = a1 = b2 = a2 = 0
    per = defaultdict(lambda: [0, 0])
    for r in rs:
        hb, ha = plain.scan_text(r['before']), [] if r['after'].strip() in later else plain.scan_text(r['after'])
        b1 += any(x[0]['lv'] == '막음' for x in hb)
        a1 += any(x[0]['lv'] == '막음' for x in ha)
        b2 += bool(hb)
        a2 += bool(ha)
        for x in hb:
            per[x[0]['id']][0] += 1
        for x in ha:
            per[x[0]['id']][1] += 1
    print(f'문장 {len(rs)} · 규칙 {len(plain.RX)}')
    print(f'막음: 고치기 전 글에서 {b1}문장({b1 / n:.0%}) 잡음 · 고친 뒤 글을 잘못 잡음 {a1}문장({a1 / na:.1%})')
    print(f'막음+표시: {b2}문장({b2 / n:.0%}) · {a2}문장({a2 / na:.1%})')
    worst = [(k, v) for k, v in per.items() if v[1] > v[0]]
    if worst:
        print('고친 뒤 글을 더 많이 잡는 규칙(살펴볼 것):', worst)
    return 1 if a1 / na > 0.01 else 0


def cmd_stats():
    rs = [r for r in rows() if 'before' in r]
    print('앱별', dict(Counter(r['app'] for r in rs).most_common()))
    print('유형별', dict(Counter(r.get('kind') or '표현' for r in rs).most_common()))
    p = os.path.join(CORPUS, 'private_count.json')
    if os.path.exists(p):
        print('비공개(수만)', {k: sum(v.values()) for k, v in json.load(open(p, encoding='utf-8')).items()})


def cmd_status():
    def one(ts):
        h = plain.scan(ts)
        ko = max(1, sum(len(re.findall('[가-힣]', t)) for t in ts))
        b = sum(1 for r, _, _ in h if r['lv'] == '막음')
        return {'막음': b, '표시': len(h) - b, '1만자당': round(len(h) * 10000 / ko, 1)}
    apps = defaultdict(list)
    for f in git('ls-files').splitlines():
        if re.match(r'(brief|seokonomy|ta|pb|fund|regime|stock|radar|chart|wealth)/', f) and re.search(r'\.(js|html)$', f) and not re.search(r'test|vendor|\.min\.|/data/|/db/|textfit', f):
            try:
                apps[f.split('/')[0]] += quoted(open(os.path.join(HUB, f), encoding='utf-8').read(), os.path.splitext(f)[1])
            except (OSError, UnicodeDecodeError):
                pass
    out = {'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'rules': len(plain.RX), 'corpus': len(rows()), 'screens': {k: one(v) for k, v in sorted(apps.items())}, 'brief': {}}
    for p in sorted(glob.glob(os.path.join(HUB, 'core', 'brief', 'editions', '2*.json')))[-10:]:
        out['brief'][os.path.basename(p)[:10]] = one(plain.texts(p))
    json.dump(out, open(os.path.join(HERE, 'status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    f = globals().get('cmd_' + (A[0] if A else ''))
    if not f:
        print(__doc__)
        sys.exit(0)
    sys.exit(f() or 0)
