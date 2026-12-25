#!/usr/bin/env python3
"""종합 점수판: 펀더멘털 앱이 답하는 S&P 500 회사 모두에 '사 말아'를 묻고, 점수를 매겨 순서대로 세운다.

    python3 core/pb/board.py build [--csv 폴더] [--out pb] [--log core/pb/evo/log]

답은 텔레그램과 똑같이 policy.py가 정하고, 순서는 펀더멘털 점수와 변화 점수로 세운다(blend.place). 차트는 순서가 아니라 어떻게 살지만 정한다. 화면(pb/index.html)과 텔레그램의 "지금 뭐 사?"가 이 결과를 읽는다.
날마다의 점수와 시기는 evo/log에 쌓아, 순서를 세우는 후보들을 태어난 뒤의 날로만 채점하는 데 쓴다. 보유 내용은 다루지 않는다.
"""
import argparse
import contextlib
import datetime as dt
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import blend  # noqa: E402
import contract  # noqa: E402
import council  # noqa: E402
import engines  # noqa: E402
import policy  # noqa: E402
import sp500  # noqa: E402
import watch  # noqa: E402
import words  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
BOARD = os.path.join(HUB, 'pb', 'board.json')
GENES = os.path.join(HERE, 'evo', 'genes.json')
MADE_OF = ('g5', 'mg', 'pp', 'mom', 'slope', 'gap50', 'high', 'vol', 'er')   # 비중과 다른 눈으로 고르는 후보의 재료(evo/arena.py EYES)
ANSWERS = ('buy', 'wait', 'avoid')
FRESH = 4                                                  # 점수판이 이 날수보다 묵었으면 점수를 말하지 않는다
MARKET = {'type': 'market', 'ticker': '^GSPC', 'name': '미국 주식시장'}


def read(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def write(path, text, mode='w'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if mode == 'a':
        with open(path, 'a', encoding='utf-8') as f:
            f.write(text)
        return
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(path + '.tmp', path)


def stress_name(x):
    return '긴장' if x >= .65 else '보통' if x >= .35 else '잔잔함'


def history(csv=None):
    """→ ([(날짜, 지수)], {날짜: 회사채 ÷ 국채}). 매크로 앱과 같은 길로 읽는다."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'regime'))
    try:
        import engine as E
        with contextlib.redirect_stdout(sys.stderr):
            spx, data, _ = E.from_csv(csv) if csv else E.from_pool(HUB)
        spx, h, i = E.clean(spx), dict(E.clean(data['HYG'], True)), dict(E.clean(data['IEF'], True))
    finally:
        sys.modules.pop('engine', None)
        sys.path.pop(0)
    return spx, {d: h[d] / i[d] for d in h if d in i}


def season(macro, csv=None):
    """지금이 어떤 시기인가. macro: 매크로 앱의 결과(pb.signal/1)"""
    spx, credit = history(csv)
    got = blend.days(spx[-1300:], credit)
    if not got or max(got) != spx[-1][0]:
        raise ValueError('시기를 잴 자료가 모자랍니다')
    day = got[spx[-1][0]]
    key = (macro.get('detail') or {}).get('verdict') or read(os.path.join(HUB, 'regime', 'verdict.json'))['verdict']
    names = ('주가지수가 200일 평균보다 낮은 정도', '최근 한 달 주가지수가 오르내린 정도', '회사채 가격이 국채보다 떨어진 정도')
    return {'date': spx[-1][0], 'above': day['above'], 'rough': day['rough'], 'bear': key not in ('up', 'top'), 'stress': round(day['stress'], 4),
            'name': stress_name(day['stress']), 'parts': [{'name': n, 'value': round(v * 100)} for n, v in zip(names, day['parts'])]}


def areas(sig):
    """펀더멘털 결과의 점수 조각에서 영역 점수를 되살린다. 점수판에 없는 회사(S&P 500 밖)를 물었을 때 쓴다"""
    p = {x['name']: 100 * x['points'] / x['max'] for x in sig['scores']['buy']['parts']}
    return {'growth': p['성장'], 'margin': p['이익률']}


def scores(d, signals, w, area=None):
    """한 종목의 종합 점수(살 때 또는 팔 때). 답을 미뤘거나 앱의 점수가 없으면 None"""
    side, key = ('buy', 'entry') if d['kind'] == 'entry' else ('sell', 'holder')
    if d['answer'] == 'unknown':
        return None
    try:
        s = {'f': signals['fundamental']['scores'][side]['value'], 't': signals['technical']['scores'][side]['value'],
             'm': (blend.MACRO if side == 'buy' else blend.MACRO_SELL)[signals['macro']['verdict'][key]],
             'n': blend.change(area or areas(signals['fundamental']), side)}
    except (KeyError, TypeError):
        return None
    return {**blend.place(w, s), 's': s}


def one(subject, sig, w, now, area=None):
    row = {'t': subject['ticker'], 'n': subject['name']}
    for kind, side in (('entry', 'buy'), ('holder', 'sell')):
        d = policy.decide(sig, kind, now)
        c = council.fallback(subject, sig, d)
        x = scores(d, sig, w, area)
        if x is None:
            why = d['why'].replace(f'{policy.NAME["fundamental"]} 자료가 온전하지 않아 지금 행동을 권하지 않습니다. ', '').replace('회사의 적정 가격을 지금 계산할 수 없어 사라고도 기다리라고도 말할 수 없습니다. ', '')
            row.setdefault('later', why if d['answer'] == 'unknown' else f'답은 "{council.WORDS[kind][d["answer"]]}"지만 점수를 매길 자료가 다 모이지 않아 순위에서 뺐습니다.')
            continue
        row[side] = {'a': d['answer'], 'v': x['value'], 's': x['s'], 'p': [[p['points'], p['max']] for p in x['parts']],
                     'line': c['line'], 'why': c['why'][:3], 're': d['recheck'],
                     'next': [{k: v for k, v in o.items() if v is not None} for o in watch.ahead(sig, d, now)[:4]],
                     'rep': watch.report(sig, d, now)}      # 다음 실적에서 무엇이 나오면 답이 바뀌나
    if 'buy' in row and 'sell' in row:
        row.pop('later', None)
        f, ta = sig['fundamental'], sig['technical']
        n = ta.get('detail', {}).get('numbers', {})
        row.update(px=n.get('close'), chg=n.get('chg'), fl=f['verdict']['label'], tl=ta['verdict']['label'],
                   say=[f['verdict']['line'], ta['verdict']['line']], f=f['verdict']['entry'], fh=f['verdict']['holder'], c=ta['verdict']['entry'],
                   cr=(ta.get('detail', {}).get('risk') or {}).get('rate'))      # 이만큼 출렁이는 회사가 석 달 안에 20% 넘게 빠진 비율
    else:
        row.pop('buy', None), row.pop('sell', None)
    return row


def made_of(f, t):
    """한 회사의 재료. f: 펀더멘털 목록의 한 줄, t: 차트 앱의 숫자. 없는 값은 None"""
    over = lambda a, b: a / b - 1 if a and b else None  # noqa: E731
    c = watch.closes(f['t'])
    v = {'g5': f.get('g5'), 'mg': f.get('m'), 'pp': f.get('pp'), 'mom': t.get('mom'), 'slope': t.get('slope200'),
         'gap50': over(t.get('close'), t.get('sma50')), 'high': over(t.get('close'), t.get('high252')), 'vol': watch.shake(c) if c else None, 'er': f.get('er')}
    return [None if v[k] is None else round(v[k], 4) for k in MADE_OF] + [f.get('s')]


def rank(rows):
    """답이 같은 회사끼리 종합 점수 높은 순서. 같으면 펀더멘털 점수, 그다음 티커. → 답, 순위 순으로 세운 목록"""
    for side in ('buy', 'sell'):
        n = {}
        for r in sorted(rows, key=lambda r: (-r[side]['v'], -r[side]['s']['f'], r['t'])):
            n[r[side]['a']] = r[side]['rank'] = n.get(r[side]['a'], 0) + 1
    return sorted(rows, key=lambda r: (ANSWERS.index(r['buy']['a']), r['buy']['rank']))


def ready(subjects, now, folder=os.path.join(HUB, 'ta', 'data', 't')):
    """타점 화면의 자료(ta-build가 만든 pb.signal/1)에서 아직 유효한 답만. 없거나 묵었거나 덜 된 것은 빼서 새로 계산하게 한다 → {티커: 결과}"""
    out = {}
    for s in subjects:
        try:
            with open(os.path.join(folder, s['ticker'] + '.json'), encoding='utf-8') as f:
                x, err = engines.accept('technical', s, f.read())
            if not err and x['status'] == 'ok' and contract.parse_time(x['valid_until']) > now:
                out[s['ticker']] = {k: v for k, v in x.items() if k != 'chart'}      # 차트 자료는 크고 여기서는 쓰지 않는다
        except OSError:
            pass
    return out


def ledger():
    """펀더멘털 계산이 읽는 장부의 자리(fund/engine/pool.py와 같은 순서)"""
    r = subprocess.run([sys.executable, '-c', 'import pool; print(pool.LEDGER)'], cwd=os.path.join(HUB, 'fund', 'engine'), capture_output=True, text=True, encoding='utf-8')
    return r.stdout.strip()


def build(o, cfg):
    now = dt.datetime.now(KST)
    cmd = cfg['engines']['macro'] + (['--csv', os.path.abspath(o.csv)] if o.csv else [])
    if not o.loose and not os.path.isdir(os.path.join(ledger(), 'radar', 'cards_api')):
        raise ValueError('비공개 장부의 어닝콜 카드를 찾지 못했습니다. 회사 전망 없이 계산하면 답이 공개 펀더멘털과 달라지므로 앞의 점수판을 그대로 둡니다. LEDGER에 장부 자리를 적어 주세요')
    macro, err = engines.run_one('macro', cmd, MARKET, None, cfg['engine_timeout'], cfg['cwd'])
    if err or macro['status'] not in ('ok', 'partial'):
        raise ValueError(f'매크로 답이 없습니다: {err or macro["reason"]}')
    z, pool = season(macro, o.csv), read(GENES)
    gene = next(g for g in pool['genes'] if g['id'] == pool['champion'])
    w = blend.weights(gene, z)
    inside, seen = sp500.members()
    listed = {r['t']: r for r in read(os.path.join(HUB, 'fund', 'index.json'))['rows'] if r['t'] in inside}
    subjects = [{'type': 'stock', 'ticker': t, 'name': r['n']} for t, r in listed.items()]
    done = ready(subjects, now)                             # 타점이 오늘 이미 계산해 둔 답은 다시 계산하지 않는다
    got = {'fundamental': engines.run_many('fundamental', cfg['engines']['fundamental'], subjects, cfg['cwd'])}      # 서버 메모리가 작아 차례로 돌린다
    got['technical'] = {**done, **engines.run_many('technical', cfg['engines']['technical'], [s for s in subjects if s['ticker'] not in done], cfg['cwd'])}
    print(f'technical: 타점의 오늘 답 {len(done)}곳을 읽고 {len(subjects) - len(done)}곳을 새로 계산', file=sys.stderr)
    rows, broken = [], []
    for s in subjects:
        try:
            rows.append(one(s, {'macro': macro, **{k: engines.held_back(k, s, cfg, v.get(s['ticker'])) for k, v in got.items()}}, w, now, listed[s['ticker']].get('ar')))
        except Exception as e:                              # 한 회사의 계산이 틀어져도 나머지는 싣는다. 많이 틀어지면 코드가 잘못된 것이라 멈춘다
            broken.append(s['ticker'])
            print(f'{s["ticker"]}: 점수를 매기지 못함 {type(e).__name__} {e}', file=sys.stderr)
            rows.append({'t': s['ticker'], 'n': s['name'], 'later': '계산하지 못해 답을 미룹니다.'})
    if len(broken) > .02 * len(subjects):
        raise ValueError(f'계산이 틀어진 회사가 {len(broken)}곳입니다({", ".join(broken[:5])})')
    con = {t: ((v.get('read') or {}).get('brief') or '') for i in range(8) for t, v in read(os.path.join(HUB, 'fund', f'g{i}.json')).items()}
    why = {t: v['hchk'] for i in range(8) for t, v in read(os.path.join(HUB, 'fund', f'g{i}.json')).items() if v.get('hchk')}
    snag = {t: v['gd'][4][1] for i in range(8) for t, v in read(os.path.join(HUB, 'fund', f'g{i}.json')).items() if len(v.get('gd') or []) > 4 and v['gd'][4][0] == 'bad'}
    for r in rows:                                          # 가격은 맞지만 어닝콜 확인이 남은 회사(펀더멘털 why=moat, 12/24 석스님 결정). 화면이 따로 모아 보인다
        x = listed[r['t']]
        if 'buy' in r and r['buy']['a'] == 'wait' and r['f'] == 'wait' and x.get('why') == 'moat':
            r['mt'] = x.get('rd') or '가격은 맞지만 어닝콜 확인이 아직 끝나지 않았습니다.'
            r['ms'] = x.get('rd1')                         # 좁은 칸에 쓰는 짧은 말(브리프)
            r['mk'] = x.get('rk')                          # none·old는 아직 읽지 않음, split·check는 읽었지만 통과 못 함
        if 'buy' in r and r['buy']['a'] == 'wait' and r['f'] == 'wait' and x.get('why') in council.WAITS:
            r['w'] = x['why']                              # 무엇을 기다리는지(가격, 어닝콜, 실적). 화면과 텔레그램은 이 말로 나눠 답한다(12/24 석스님)
            if x['why'] == 'quality' and snag.get(r['t']):
                r['ws'] = snag[r['t']]                     # 실적에서 걸린 항목 한 문장
        if 'buy' in r and x.get('buy_px'):
            r['bp'] = x['buy_px']                          # 살 만한 가격. 거리와 가까운 순서를 셈할 때 쓴다(odd면 화면에 적지 않는다)
        if 'buy' in r and x.get('est'):
            r['est'] = 1                                   # 주식 수를 추정해 계산한 회사. 답과 가격 옆에 "추정"을 적는다
        if 'buy' in r and x.get('newq') and x.get('end'):
            r['nq'] = [x['newq'], x['end']]                # 새 분기 실적이 나왔지만 아직 앞 분기로 계산한 회사: 나온 날, 계산한 마지막 분기 말일
        if 'buy' in r and x.get('hc'):
            r['hc'] = why.get(r['t']) or x['hc']           # 펀더멘털이 '팔라'의 근거를 다시 확인하는 회사. sell.a는 채점하려고 그대로 두고, 화면은 "확인 중"이라고 말한다
        if 'buy' in r and x.get('buy_px') and x.get('price') and x['buy_px'] < x['price'] / 3:
            r['odd'] = 1                                   # 살 가격이 주가의 3분의 1도 안 돼 계산을 다시 확인하는 회사(펀더멘털과 같은 기준). 가격을 기다릴 값처럼 적지 않는다
        if 'buy' in r and r['buy']['a'] == 'buy' and con.get(r['t']):
            r['con'] = con[r['t']]                         # 사세요 곁에 늘 가장 센 반대를 보인다
    ok, later = [r for r in rows if 'buy' in r], [{k: r[k] for k in ('t', 'n', 'later')} for r in rows if 'buy' not in r]
    if len(ok) < o.least:
        raise ValueError(f'점수를 매긴 회사가 {len(ok)}곳뿐입니다. 앞의 점수판을 그대로 둡니다')
    ok = rank(ok)
    # 어닝콜 자료가 없는 곳에서 돌리면 펀더멘털 답이 공개 화면과 달라진다
    shown = {r['ticker']: r['entry'] for r in read(os.path.join(HUB, 'fund', 'list.json'))['rows'] if r['status'] == 'ok'}
    odd = [r['t'] for r in ok if shown.get(r['t'], r['f']) != r['f']]
    if len(odd) > .03 * len(ok) and not o.loose:
        raise ValueError(f'펀더멘털 답이 공개 목록과 다른 회사가 {len(odd)}곳입니다({", ".join(odd[:5])}). 원장의 어닝콜 카드를 읽는지 확인')
    m = read(os.path.join(HUB, 'ta', 'data', 'members.json'))
    sets = {k: [r['t'] for r in ok if r['t'] in set(m[k])] for k in ('ndx100', 'top50')}
    try:
        big = sp500.biggest(inside)
        sets['top200'] = [r['t'] for r in ok + later if r['t'] in big]      # 브리프도 이 명단을 읽는다. 점수를 못 매긴 회사도 넣는다
    except (OSError, ValueError, KeyError) as e:
        print(f'시총 200위 명단을 만들지 못했습니다: {e}', file=sys.stderr)
    out = {'schema': 'pb.board/1', 'made': now.isoformat(timespec='seconds'), 'asof': z['date'], 'policy': policy.VERSION, 'gene': gene['id'],
           'season': z, 'weights': {**dict.fromkeys('ftm', 0), **{k: round(v, 4) for k, v in w.items()}},      # 옛 화면과 자료 점검이 세 칸을 읽으므로 쓰지 않는 점수는 0으로 남긴다
           'macro': {'entry': macro['verdict']['entry'], 'holder': macro['verdict']['holder'], 'label': macro['verdict']['label'], 'line': macro['verdict']['line']},
           'crash': next((x['detail']['risk']['base'] for x in got['technical'].values() if (x.get('detail') or {}).get('risk')), None),      # 같은 비율의 S&P 500 전체 값
           'moat': any('rd' in x for x in listed.values()),      # 펀더멘털이 두 AI의 어닝콜 확인을 사세요의 조건으로 쓰는가
           'universe': {'name': 'S&P 500', 'n': len(inside), 'asof': seen}, 'sets': sets, 'rows': ok, 'later': later}
    return words.plain(out), {r['t']: made_of(listed[r['t']], (got['technical'][r['t']].get('detail') or {}).get('numbers', {})) for r in ok}


def record(out, folder, extra):
    """그날의 세 점수와 재료. 같은 날을 두 번 돌리면 나중 것으로 바꾼다."""
    path = os.path.join(folder, out['asof'][:7] + '.jsonl')
    old = []
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            old = [x for x in f if json.loads(x)['date'] != out['asof']]
    z = out['season']
    row = {'date': out['asof'], 'policy': out['policy'], 'gene': out['gene'], 'm': out['macro']['entry'], **{k: z[k] for k in ('above', 'rough', 'bear', 'stress')},
           'cols': ['t', 'px', 'f', 'c', 'fv', 'cv', 'a', 'v', 'sa', 'sf', 'sc', *MADE_OF, 'sector', 'n', 'ok', 'way', 'w'],      # n: 변화 점수, way: 사세요를 옮기는 방법(once·split), w: 기다리는 이유(두 달 뒤 나머지 절반을 살지 채점할 때 쓴다), ok: 가격이 맞는 회사(사세요이거나 어닝콜 확인만 남음). 채점은 이 무리에서 한다
           'rows': [[r['t'], r['px'], r['buy']['s']['f'], r['buy']['s']['t'], r['f'], r['c'], r['buy']['a'], r['buy']['v'],
                     r['sell']['a'], r['sell']['s']['f'], r['sell']['s']['t'], *extra[r['t']],
                     r['buy']['s']['n'], int(r['buy']['a'] == 'buy' or bool(r.get('mt'))), council.how('entry', r['buy']['a'], r['c'], r.get('cr'), out.get('crash')), r.get('w')] for r in out['rows']]}
    write(path, ''.join(old) + json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')


def load(now, path=BOARD):
    """점수판. 없거나 묵었으면 None"""
    try:
        b = read(path)
        return b if (now.date() - dt.date.fromisoformat(b['asof'])).days <= FRESH else None
    except (OSError, ValueError, KeyError):
        return None


def standing(table, signals, d):
    """지금 답한 종목의 종합 점수와, 점수판에서 답이 같은 회사들 가운데 몇 위인지. 점수판이 없거나 점수를 매길 수 없으면 None"""
    if not table or 'fundamental' not in d['used'] or 'n' not in table['weights']:      # 옛 점수판(12/24까지)은 순서를 정하는 법이 달라 견주지 않는다
        return None
    side, t = 'buy' if d['kind'] == 'entry' else 'sell', signals['fundamental']['subject']['ticker']
    mine = next((r['buy']['s']['n'] for r in table['rows'] if r['t'] == t), None)       # 변화 점수는 주가가 움직여도 그대로라 점수판의 값을 쓴다
    x = scores(d, signals, table['weights'])
    if x is None:
        return None
    if mine is not None:
        x = {**blend.place(table['weights'], s := {**x['s'], 'n': mine if side == 'buy' else round(100 - mine, 1)}), 's': s}
    rest = [r for r in table['rows'] if r['t'] != t and r[side]['a'] == d['answer']]
    return {**x, 'rank': 1 + sum(r[side]['v'] > x['value'] for r in rest), 'of': len(rest) + 1,
            'season': table['season']['name'], 'weights': table['weights']}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['build'])
    ap.add_argument('--csv', help='시험용 지수 자료 폴더')
    ap.add_argument('--out', default=os.path.join(HUB, 'pb'))
    ap.add_argument('--log', default=os.path.join(HERE, 'evo', 'log'))
    ap.add_argument('--loose', action='store_true', help='시험용: 펀더멘털 답이 공개 목록과 달라도 만든다')
    ap.add_argument('--least', type=int, default=80, help='점수를 매긴 회사가 이보다 적으면 앞의 것을 그대로 둔다')
    o = ap.parse_args()
    import pb
    try:
        out, extra = build(o, pb.load_config())
    except ValueError as e:
        sys.exit(f'점수판을 만들지 않음: {e}')
    write(os.path.join(o.out, 'board.json'), json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    record(out, o.log, extra)
    n = {a: sum(r['buy']['a'] == a for r in out['rows']) for a in ('buy', 'wait', 'avoid')}
    print(out['asof'], out['season']['name'], out['weights'], n, f'미룸 {len(out["later"])}', '앞 다섯:', ', '.join(f"{r['t']} {r['buy']['v']}" for r in out['rows'][:5]))


if __name__ == '__main__':
    main()
