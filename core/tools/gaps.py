#!/usr/bin/env python3
"""gaps — 내 앱들 공개 자료의 빈 칸·낡은 칸 세기(O-hq-빈칸채우기 1, 2026-12-08 B 실행기). 표준 라이브러리, 토큰 0.

서버 작업 gaps-scan 이 매일 22:40 KST 부른다:
  python3 core/tools/gaps.py --out core/ops/gaps.json
읽는 곳(서버 사본 $RUNNER_ROOT/repos/all/<저장소>@main 먼저, 없으면 공개 주소 — 비공개 저장소는 서버에서만):
  TOP100   top100 data/top100.json(빈 칸·snap 14일↑) · top100-work narr/<T>_edited.json(명단에 있는데 글 없는 티커)
  13F      guru13f data/stats.json·firms/*.json(곳 수 30 대비·빈 칸)
  브리프   허브 core/brief/series_map.json 계열마다 마지막 관측일 vs freq 허용(d 4일·w 10일·m 45일)
           px: 공동 시세 풀(prices.get_daily allow_fetch=False) · fred: 서버 장부(ledger.get_series) · ecos:/json: 허브 core/series
  레이더   허브 core/radar/universe.json 중 시총 50위·실 핵심(비공개 뺌) vs seoks-ledger radar/cards_api·calls_ko 카드
  Stock    허브 stock/data/*.json 'updated'(노후 설계·전략 실험실이 읽음) 4일↑
못 읽은 곳은 items 대신 unchecked 에 이유와 함께. 결과 칸: app·file·field·ticker·why(빈 값|낡음|없음) — 값·보유는 쓰지 않음.
  --dry 는 파일을 쓰지 않고 요약만 찍는다.
"""
import argparse, datetime as dt, glob, json, os, sys, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ROOT = os.environ.get('RUNNER_ROOT', '/srv/seoks')
RAW = 'https://raw.githubusercontent.com/hangseokemail-spec/{repo}/main/{path}'
TOL = {'d': 4, 'w': 10, 'm': 45}
TODAY = dt.datetime.now(KST).date()
items, unchecked = [], []


def repo_dir(repo):
    p = os.path.join(ROOT, 'repos', 'all', repo + '@main')
    return p if os.path.isdir(p) else None


def read_json(repo, path, public=True):
    """(자료, 어디서) — 서버 사본 → 공개 주소(public일 때만)."""
    d = repo_dir(repo) if repo != 'hub' else HUB
    if d and os.path.exists(os.path.join(d, path)):
        try:
            return json.load(open(os.path.join(d, path), encoding='utf-8')), '사본'
        except Exception as e:  # noqa: BLE001
            return None, f'읽기 실패 {e}'
    if public and repo != 'hub':
        try:
            req = urllib.request.Request(RAW.format(repo=repo, path=path), headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read()), '공개 주소'
        except Exception as e:  # noqa: BLE001
            return None, f'공개 주소 실패 {e}'
    return None, '서버 사본 없음'


def add(app, file, why, field='', ticker='', kind='', kwhy='', kinds=None):
    it = {'app': app, 'file': file, 'field': field, 'ticker': ticker, 'why': why}
    if kind:   # fill_gaps 규칙: na(원래 없는 값)·blocked(원천 없음)·open(원인 미확인)
        it['kind'], it['kind_why'] = kind, kwhy
    if kinds:
        it['kinds'] = kinds
    items.append(it)


try:   # 빈 칸 까닭 규칙(같은 폴더) — 없으면 예전처럼 세기만
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fill_gaps as fg  # noqa: E402
except Exception:  # noqa: BLE001
    fg = None


def empty(v):
    return v is None or v == '' or v == [] or v == {}


def ddate(s):
    s = str(s)
    try:
        return dt.date.fromisoformat(s[:10] if len(s) >= 10 else s[:7] + '-01')  # 월간 'YYYY-MM'은 그달 1일
    except ValueError:
        return None


def top100():
    d, how = read_json('top100', 'data/top100.json')
    if not d:
        unchecked.append({'app': 'top100', 'why': how}); return
    f = 'top100/data/top100.json'
    snap = ddate(d.get('snap', ''))
    if not snap or (TODAY - snap).days > 14:
        add('top100', f, '낡음', 'snap', '')
    rows = d.get('rows', [])
    for r in rows:
        kinds = {k: (kind, why) for k, kind, why in fg.classify_top100(r, d)} if fg else {}
        for k, v in r.items():
            if empty(v):
                add('top100', f, '빈 값', k, r.get('t', ''), *kinds.get(k, ('', '')))
    w = repo_dir('top100-work')
    if w and os.path.isdir(os.path.join(w, 'narr')):
        for r in rows:
            t = r.get('t', '')
            if t and not os.path.exists(os.path.join(w, 'narr', f'{t}_edited.json')):
                add('top100', 'top100-work/narr', '없음', 'narr', t)
    else:
        unchecked.append({'app': 'top100', 'part': '기업 글(narr)', 'why': 'top100-work 서버 사본 없음(비공개)'})


def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f'{path}.{k}' if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o[:200]):
            yield from walk(v, f'{path}[]')
    elif empty(o):
        yield path


def guru13f():
    d = repo_dir('guru13f')
    if not d:
        unchecked.append({'app': 'guru13f', 'why': 'guru13f 서버 사본 없음(비공개)'}); return
    firms = sorted(glob.glob(os.path.join(d, 'data', 'firms', '*.json')))
    if len(firms) < 30:
        add('guru13f', 'guru13f/data/firms', f'없음 — {len(firms)}곳(목표 30)', 'firms', '')
    hp = fg.price_checker() if fg else None
    for p in firms + [os.path.join(d, 'data', 'stats.json')]:
        try:
            o = json.load(open(p, encoding='utf-8'))
        except Exception:  # noqa: BLE001
            continue
        seen, kinds = {}, {}
        if fg:
            for path, kind, _ in fg.classify_13f(o, hp):
                path = path[3:] if path.startswith('[].') else path
                seen[path] = seen.get(path, 0) + 1
                kinds.setdefault(path, {}).setdefault(kind, 0)
                kinds[path][kind] += 1
        else:
            for path in walk(o):
                seen[path] = seen.get(path, 0) + 1
        for path, n in seen.items():
            add('guru13f', 'guru13f/data/' + os.path.relpath(p, os.path.join(d, 'data')), f'빈 값 {n}개', path,
                os.path.basename(p)[:-5] if '/firms/' in p else '', kinds=kinds.get(path))


def last_date_json(name, key):
    p = os.path.join(HUB, 'core', 'series', name + '.json')
    if not os.path.exists(p):
        return None, '파일 없음'
    o = json.load(open(p, encoding='utf-8'))
    if key:
        b = o.get('board', {})
        node = b.get(key.split('.')[0]) if key.split('.')[0] in b else None
        if isinstance(node, dict) and node.get('date'):
            return ddate(node['date']), ''
        h = o.get('hist', {}).get(key.split('.')[0])
        if isinstance(h, list) and h:
            x = h[-1]
            return ddate(x[0] if isinstance(x, list) else x.get('date', '')), ''
        return None, f'키 {key} 없음'
    rows = o.get('rows') or []
    if rows:
        x = rows[-1]
        return ddate(x[0] if isinstance(x, list) else x.get('date', '')), ''
    return ddate(o.get('updated', '')), ''


def brief():
    m = json.load(open(os.path.join(HUB, 'core', 'brief', 'series_map.json'), encoding='utf-8'))
    f = 'core/brief/series_map.json'
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    try:
        import prices  # noqa: E402
        pool = prices.pool_dir()
    except Exception:  # noqa: BLE001
        prices, pool = None, None
    try:
        import ledger  # noqa: E402
    except Exception:  # noqa: BLE001
        ledger = None
    since = (TODAY - dt.timedelta(days=60)).isoformat()
    skipped = {}
    for alias, s in m.get('series', {}).items():
        src, tol = s.get('series', ''), TOL.get(s.get('freq', 'd'), 4)
        kind, _, rest = src.partition(':')
        last, why = None, ''
        try:
            if kind == 'px':
                if not pool:
                    skipped['px'] = skipped.get('px', 0) + 1; continue
                r = prices.get_daily([rest], since=since, allow_fetch=False)
                b = r.get(rest) if hasattr(r, 'get') else None
                last = ddate(b.last) if b is not None and getattr(b, 'last', None) else None
                why = '' if last else '풀에 없음'
            elif kind == 'fred':
                if not ledger or not os.path.isdir(ROOT):  # 서버 밖 장부(허브 store)는 시험용이라 세지 않음
                    skipped['fred'] = skipped.get('fred', 0) + 1; continue
                rows = ledger.get_series('fred:' + rest, since=since).get('fred:' + rest, [])
                last = ddate(rows[-1]['date']) if rows else None
                why = '' if last else '장부에 없음'
            elif kind == 'ecos':
                last, why = last_date_json('ecos_' + rest, '')
            elif kind == 'json':
                name, _, key = rest.partition('#')
                last, why = last_date_json(name, key)
            else:
                skipped[kind] = skipped.get(kind, 0) + 1; continue
        except Exception as e:  # noqa: BLE001
            if kind in ('px', 'fred'):
                skipped[kind] = skipped.get(kind, 0) + 1; continue
            why = f'읽기 실패 {e}'
        if not last:
            add('brief', f, '없음 — ' + why, alias, src)
        elif (TODAY - last).days > tol:
            add('brief', f, f'낡음 — 마지막 {last.isoformat()}(허용 {tol}일)', alias, src)
    for k, n in skipped.items():
        unchecked.append({'app': 'brief', 'part': f'{k}: 계열 {n}개', 'why': '시세 풀·장부 없음(서버에서만)'})


def radar():
    u = json.load(open(os.path.join(HUB, 'core', 'radar', 'universe.json'), encoding='utf-8'))
    want = [e for e in u.get('entries', []) if not e.get('private') and
            ((e.get('group') in ('top100', 'outside') and (e.get('rank') or 999) <= 50) or e.get('group') == 'core')]
    L = repo_dir('seoks-ledger')
    if not L:
        unchecked.append({'app': 'radar', 'why': 'seoks-ledger 서버 사본 없음(비공개)', 'want': len(want)}); return
    have = set()
    for p in glob.glob(os.path.join(L, 'radar', 'cards_api', '????-??-??-*.json')):
        have.add(os.path.basename(p)[11:-5])
    for p in glob.glob(os.path.join(L, 'radar', 'calls_ko', '*-FY*.json')):
        have.add(os.path.basename(p).split('-FY')[0].split('-')[-1])
    for e in want:
        if e['ticker'] not in have:
            add('radar', 'core/radar/universe.json', '없음 — 카드 없음', e.get('group', ''), e['ticker'])


def stock():
    for p in sorted(glob.glob(os.path.join(HUB, 'stock', 'data', '*.json'))):
        try:
            o = json.load(open(p, encoding='utf-8'))
        except Exception:  # noqa: BLE001
            continue
        if isinstance(o, dict) and o.get('updated'):
            d = ddate(o['updated'])
            if d and (TODAY - d).days > 4:
                add('stock', os.path.relpath(p, HUB), f'낡음 — {d.isoformat()}', 'updated')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HUB, 'core', 'ops', 'gaps.json'))
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    for fn in (top100, guru13f, brief, radar, stock):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            unchecked.append({'app': fn.__name__, 'why': f'오류 {e}'})
    summ = {}
    for it in items:
        k = it['why'].split(' —')[0]
        summ.setdefault(it['app'], {}).setdefault(k, 0)
        summ[it['app']][k] += 1
    kind_n = {}   # 칸 단위: na 원래 없음 · blocked 원천 없음 · open 원인 미확인(채울 일감)
    for it in items:
        b = kind_n.setdefault(it['app'], {})
        if it.get('kinds'):
            for k, n in it['kinds'].items():
                b[k] = b.get(k, 0) + n
        else:
            k = it.get('kind') or 'open'
            b[k] = b.get(k, 0) + 1
    summ = {a: {**v, '칸별': kind_n.get(a, {})} for a, v in summ.items()}
    out = {'_설명': 'core/tools/gaps.py가 만든 빈 칸·낡은 칸 표(O-hq-빈칸채우기). 값·보유는 쓰지 않음. blocked는 원천이 없거나 키가 막힌 칸(손으로 덧붙임 — gaps.py가 지우지 않음).',
           'made_at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'root': ROOT if os.path.isdir(ROOT) else '(서버 아님)',
           'summary': summ, 'unchecked': unchecked, 'items': items}
    if os.path.exists(a.out):
        try:
            out['blocked'] = json.load(open(a.out, encoding='utf-8')).get('blocked', [])
        except Exception:  # noqa: BLE001
            pass
    out.setdefault('blocked', [])
    print(json.dumps({'summary': summ, 'unchecked': unchecked}, ensure_ascii=False, indent=1))
    if not a.dry:
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('씀:', os.path.relpath(a.out, HUB), len(items), '줄')


if __name__ == '__main__':
    main()
