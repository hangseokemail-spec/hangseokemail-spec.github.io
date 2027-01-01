#!/usr/bin/env python3
"""실적을 발표한 날의 이익을 분기 보고서가 나오기 전에 채운다. 8-K 2.02 보도자료의 손익표를 코드로 읽는다. AI를 부르지 않는다.

  python3 core/data/fin_quick.py --hub . [--only MU]     # core/data/fin_quick.json (서버에서만. www.sec.gov의 원문을 읽는다)
  python3 core/data/fin_quick.py --hub . --test <장부/filings> <companyfacts 폴더>     # 지난 보도자료로 맞춰 보기

스스로 맞춰 보는 법: 보도자료의 표에는 지난해 같은 분기 값이 나란히 있다. 그 값이 SEC 표에 이미 있는 값과 끝자리까지 같은 줄만 쓴다.
매출과 순이익을 둘 다 못 찾으면 그 회사는 비워 두고 분기 보고서를 기다린다. 읽은 값은 분기 보고서가 나오면 fin.json이 대신하고, 달랐으면 log에 남는다.
모양: by[티커] = fin.json과 같은 줄(달라지는 칸만) + quick(발표일). 읽을 때는 fin_quick.merge(hub)를 쓴다.
"""
import argparse, datetime as dt, glob, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fin  # noqa: E402

D = fin.D
LAB = {
    'rev': r'^(total |consolidated |gaap )*(net )?(operating )?(revenues?|sales)\b|^total (net )?(revenues?|sales)|^net sales|^sales and other operating|^total revenues? and other',
    'gross': r'^(gaap |total |consolidated )*gross (profit|margin|income)\b(?!.*(percent|%|rate))',
    'cost': r'^total cost of|^cost of (net |goods |products |total |product )*(revenues?|sales|sold|goods sold)',
    'op': r'^(gaap |total |consolidated )*(operating (income|profit|earnings|\(?loss)|income \(?(loss\)? )?from operations|(loss|earnings|profit) from operations|income from operations)',
    'net': r'^(gaap |consolidated )*net (income|earnings|\(?loss|\(?earnings|\(?income)|^(income|earnings) attributable to|^(consolidated |net )*profit( \(loss\))?$|^profit attributable',
    'eps': r'diluted|assuming dilution|^(net )?(income|earnings|loss).*per.*share',
}
NUM = re.compile(r'\(?-?\$?\s*\(?\d[\d,]*\.?\d*\)?')


def nums(cells):
    out = []
    for c in cells:
        c = c.strip().replace('—', '').replace('–', '-')
        if re.fullmatch(r'[$€%)(\s]*', c) or '%' in c:
            continue
        m = re.fullmatch(r'\$?\s*(\(|-)?\s*\$?\s*(\d[\d,]*(?:\.\d+)?)\s*\)?', c)
        if not m:
            return out if out else []
        out.append(float(m[2].replace(',', '')) * (-1 if m[1] else 1))
    return out


def table(text):
    """글의 줄 → [(이름, [수…])]. 이름만 있는 줄은 다음 줄의 앞 이름으로 붙인다(희석 주당 이익이 두 줄로 나뉜 표)"""
    out, L = [], []
    for l in text.split('\n'):                              # 칸마다 줄이 바뀐 표를 한 줄로 되돌린다: 글자가 없는 줄은 앞줄에 붙는다
        if L and not re.search(r'[A-Za-z]', l) and len(L[-1]) < 600 and (l.strip().startswith('|') or '|' in L[-1]):
            L[-1] += ('' if l.strip().startswith('|') or L[-1].rstrip().endswith('|') else '|') + l
        else:
            L.append(l)
    for l in L:
        c = [x for x in l.split('|')]
        if len(c) < 3:
            continue
        name = re.sub(r'(\s*\(\w\)|\s+\d)\s*$', '', re.sub(r'\s+', ' ', c[0]).strip().lower().replace('’', "'"))
        v = nums([x for i, x in enumerate(c[1:]) if not (i + 2 < len(c) and c[i + 2].strip().startswith('%'))])
        if name and len(v) >= 2:
            out.append((name, v))
    return out


def last_year(b):
    """(마지막 분기 끝, 새 분기의 지난해 같은 분기 끝)"""
    e = b.end()
    if not e:
        return None
    want = D(e[0]) - dt.timedelta(days=364 - 91)
    ends = {k[1] for g in fin.DUR['net'] if g in b.g for k in b.rows(g)[0] if k[0]}
    c = [x for x in ends if abs((D(x) - want).days) <= 21]
    return (e, min(c, key=lambda x: abs((D(x) - want).days))) if c else None


def read(cf, text, t='', bank=False, hint=None):
    """companyfacts(새 분기 전까지)와 보도자료 글 → 분기 값 {rev, gross, op, net, eps}와 지난해 값. 못 맞추면 None"""
    b = fin.Book(cf, t, None if bank else hint)
    e = last_year(b)
    if not e:
        return None
    end, ya = e
    T = table(text)
    got, scale = {}, None

    def find(k, want, scales):
        """지난해 값 want와 끝자리까지 같은 수가 든 줄. → (이번 값, 곱)"""
        for name, v in T:
            if not re.search(LAB[k], name) or re.search(r'non-?gaap|adjusted|pro forma|comparable|core ', name):
                continue
            for sc in scales:
                for i, x in enumerate(v[:7]):
                    unit = .0051 if k == 'eps' else .51 if x == int(x) else .051
                    if abs(x * sc - want) <= unit * sc and (abs(x) >= 20 or k == 'eps'):
                        n = len(v)                       # 표의 차례: [이번, 지난해], [이번, 앞 분기, 지난해], [지난해, 이번], 다섯 분기, 누적 둘 뒤에 다섯 분기
                        j = 0 if i == 1 or i == 2 and n <= 6 or i == 4 and (n == 5 or n >= 8) else 1 if i == 0 and n in (2, 4) else 4 if i == 0 and n == 5 else 2 if i == 6 and n == 7 else None
                        if j is not None:
                            return v[j], sc
        return None
    for k in ('rev', 'net', 'op', 'gross', 'cost', 'eps'):
        for tag in (fin.PER_CO.get(t, {}).get('revenue') or [] if k == 'rev' else []) + fin.DUR[k]:
            if tag not in b.g:
                continue
            want = b.qtr(tag, ya)
            if want is None:
                continue
            r = find(k, want, (1,) if k == 'eps' else (scale,) if scale else (1e6, 1e3, 1))
            if r:
                got[k], got[k + '0'], got[k + 'tag'] = r[0] * (r[1] if k != 'eps' else 1), want, tag
                if k == 'rev':
                    scale = r[1]
                break
    if 'rev' not in got or 'net' not in got:
        return None
    sh = next((x for g in fin.SH for x in [b.qtr(g, end[0]) if g in b.g else None] if x), None)
    if 'eps' in got and sh and abs(got['eps'] * sh - got['net']) > max(abs(got['net']) * .05, sh * .02):
        del got['eps']                                       # 주식 수를 곱해 순이익과 맞지 않으면 다른 기준의 값이다
    if 'gross' not in got and 'cost' in got:
        got['gross'], got['gross0'] = got['rev'] - got['cost'], got['rev0'] - got['cost0']
    got['end'], got['ya'], got['b'] = end, ya, b
    return got


def line(cf, text, t, bank, hint, day, row):
    """읽은 분기를 지난 네 분기 합에 더하고 지난해 같은 분기를 뺀다. row는 fin.json의 지금 줄"""
    g = read(cf, text, t, bank, hint)
    if not g or row.get('mix'):
        return None
    m = lambda v: round(v / 1e6, 1)
    o = {'quick': day, 'was': row['end'], 'end': (D(g['ya']) + dt.timedelta(days=364)).isoformat()}
    for k in ('rev', 'gross', 'op', 'net', 'eps'):
        if k not in g or bank and k in ('gross', 'op'):
            for z in ('', '_1', '_q', '_q1'):
                o[k + z] = None                            # 옛 분기 값이 새 분기 것처럼 보이지 않게 비운다
            continue
        f = (lambda v: round(v, 3)) if k == 'eps' else m
        o[k + '_q'], o[k + '_q1'] = f(g[k]), f(g[k + '0'])
        o[k] = round(row[k] + f(g[k]) - f(g[k + '0']), 3) if row.get(k) is not None and (k != 'eps' or not row.get('calc')) else None
        v = g['b'].ttm(g.get(k + 'tag', ''), g['ya'], fin.DUR[k]) if g.get(k + 'tag') else None
        o[k + '_1'] = f(v) if v is not None else None
    if o['eps'] is None and o['net'] is not None and row.get('sh'):
        o['eps'], o['calc'] = round(o['net'] / row['sh'], 3), 1
    return o


def merge(hub):
    """fin.json에 아직 분기 보고서가 안 나온 회사의 발표 값을 얹는다"""
    def jl(n):
        try:
            return json.load(open(os.path.join(hub, 'core', 'data', n), encoding='utf-8')).get('by', {})
        except OSError:
            return {}
    by, q = jl('fin.json'), jl('fin_quick.json')
    return {t: {k: v for k, v in {**r, **q[t]}.items() if v is not None} if t in q and q[t].get('was') == r.get('end') else r for t, r in by.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--only', default='')
    ap.add_argument('--test', nargs=2)
    ap.add_argument('--min', type=float, default=5, help='이만큼(분) 지나면 남은 회사는 다음 회차로')
    a = ap.parse_args()
    if a.test:
        return test(a.hub, *a.test)
    sys.path.insert(0, os.path.join(a.hub, 'core', 'tools'))
    from filings_pull import to_text
    path, only = os.path.join(a.hub, 'core/data/fin_quick.json'), set(filter(None, a.only.split(',')))
    try:
        old = json.load(open(path, encoding='utf-8'))
    except OSError:
        old = {}
    by, log, tried = old.get('by', {}), old.get('log', []), old.get('tried', {})
    F = json.load(open(os.path.join(a.hub, 'core/data/fin.json'), encoding='utf-8'))['by']
    was, bad, new = json.dumps([by, log, tried]), [], []
    for t in list(by):                                      # 분기 보고서가 나왔으면 견주어 적고 내린다
        r, q = F.get(t), by[t]
        if r and r['end'] != q['was']:
            if abs((D(r['end']) - D(q['end'])).days) <= 21:
                log.append({'t': t, 'end': r['end'], 'day': q['quick'], 'diff': {k: [q[k + '_q'], r[k + '_q']] for k in ('rev', 'gross', 'op', 'net', 'eps') if None not in (q.get(k + '_q'), r.get(k + '_q')) and abs(q[k + '_q'] - r[k + '_q']) > max(abs(r[k + '_q']) * .005, .011)}})
            del by[t]
    stop = fin.time.time() + a.min * 60
    for t, (cik, bank) in fin.universe(a.hub).items():
        if fin.time.time() > stop:
            print('시간이 다 되어', t, '부터는 다음 회차')
            break
        if only and t not in only or not cik or t not in F or t in by:
            continue
        try:
            f = fin.get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json', 3 * 3600)['filings']['recent']
            c = [(d, n) for d, n, fm, it in zip(f['filingDate'], f['accessionNumber'], f['form'], f['items']) if fm == '8-K' and '2.02' in (it or '') and d > F[t]['filed'] and (D(d) - D(F[t]['end'])).days > 91]
            if not c or tried.get(t) == c[0][1]:
                continue
            day, n = c[0]
            base = f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{n.replace("-", "")}/'
            names = [x['name'] for x in json.loads(fin.raw(base + 'index.json'))['directory']['item'] if x['name'].lower().endswith(('.htm', '.html'))]
            names = sorted([x for x in names if re.search(r'ex|press|release|99', x, re.I) and 'index' not in x.lower()], key=lambda x: not re.search(r'99[-_.]?0?1|991', x))[:3]
            text = '\n'.join(to_text(fin.raw(base + x)) for x in names)
            r = line(fin.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json', 6 * 3600), text, t, bank, F[t].get('rev'), day, F[t])
            tried[t] = n
            if r:
                by[t] = {**r, 'url': base + names[0]}
                new.append(t)
            else:
                bad.append(t)
        except Exception as e:  # noqa: BLE001
            bad.append(t)
            print(t, type(e).__name__, str(e)[:120])
    if was != json.dumps([by, log, tried]):
        fin.save(path, {'at': dt.datetime.now(fin.KST).isoformat(timespec='minutes'), 'src': '8-K 2.02 보도자료', 'log': log[-400:], 'tried': tried, 'by': by})
    print(f'발표 값을 새로 채운 곳 {len(new)}: {" ".join(new)}. 분기 보고서를 기다리는 곳 {len(bad)}: {" ".join(bad)}')
    return 0


def test(hub, led, cfd):
    """장부에 받아 둔 지난 보도자료마다, 그날 전의 SEC 표만 주고 읽은 값을 나중에 나온 분기 보고서와 견준다"""
    U, ok, miss, wrong, n, thin = fin.universe(hub), 0, [], [], 0, 0
    cells = {}
    for p in sorted(glob.glob(os.path.join(led, '*', '*-8-K-*'))):
        t, day = p.split(os.sep)[-2], os.path.basename(p)[:10]
        q = os.path.join(cfd, t + '.json')
        if t not in U or not os.path.exists(q):
            continue
        fs = sorted(glob.glob(p + '/*'), key=os.path.getsize)
        text = '\n'.join(open(x, encoding='utf-8', errors='ignore').read() for x in fs)
        if 'item 2.02' not in re.sub(r'\s+', ' ', text.lower()):
            continue
        cf = json.load(open(q))
        cf = {'facts': {'us-gaap': cf['facts']['us-gaap']}}
        b0 = fin.Book(cf, t)
        past = {'facts': {'us-gaap': {g: {'units': {u: [x for x in xs if x['filed'] < day] for u, xs in v['units'].items()}} for g, v in cf['facts']['us-gaap'].items()}}}
        ey = last_year(fin.Book(past, t))
        if not ey:
            continue
        end = (D(ey[1]) + dt.timedelta(days=364)).isoformat()
        true = {k: next((v for g in fin.DUR[k] if g in b0.g for v in [b0.qtr(g, end)] if v is not None), None) for k in ('net',)}
        if true['net'] is None or not 0 <= (D(day) - D(end)).days <= 75:
            continue                                         # 아직 분기 보고서가 없거나 실적이 아닌 8-K
        if len(text) < 9000:
            thin += 1                                        # 장부에 첨부 글이 없는 것
            continue
        n += 1
        g = read(past, text, t, U[t][1])
        if not g:
            miss.append(t + ' ' + day)
            continue
        ok += 1
        for k in ('rev', 'gross', 'op', 'net', 'eps'):
            tr = b0.qtr(g[k + 'tag'], end) if g.get(k + 'tag') else None
            c = cells.setdefault(k, [0, 0, 0])
            if k not in g:
                c[2] += 1
            elif tr is not None:
                c[0] += 1
                if abs(g[k] - tr) > max(abs(tr) * .005, .011 if k == 'eps' else 0):
                    c[1] += 1
                    wrong.append((t, day, k, g[k], tr))
    print(f'첨부 글이 없어 뺀 것 {thin}. 보도자료 {n}건, 읽은 것 {ok}, 못 맞춰 비운 것 {len(miss)}\n칸마다 [견줌, 틀림, 빈 칸] {cells}\n틀림 {wrong}\n비움 {miss}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
