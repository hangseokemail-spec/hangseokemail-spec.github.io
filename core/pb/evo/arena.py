#!/usr/bin/env python3
"""순위 후보들의 겨루기: 날마다 쌓인 점수(log/)로 후보마다 "내 방법대로 줄을 세웠다면"을 다시 만들어 채점한다.

    python3 core/pb/evo/arena.py [--out pb/evo.json]

채점 규칙 pb.evo/2(2026-12-25). 순위를 펀더멘털과 변화로 세우기로 바꾸면서 올렸고, 그날부터의 기록만 센다. 그 전에 채점된 날은 하루도 없다. 고치면 이름을 올린다.
- pb.evo/1과 다른 것은 무리 하나다. "사세요" 대신 "가격이 맞는 회사"(사세요이거나 두 AI의 어닝콜 확인만 남은 곳)에서 겨룬다. 12/24부터 "사세요"가 두세 곳뿐이라 그대로 두면 영영 채점되지 않는다.
  그래서 이 성적은 "사세요"의 성적이 아니라 줄 세우는 방법의 성적이다.
- 후보의 힘은 순서뿐이므로 순서만 잰다. 그날 가격이 맞는 회사를 후보의 방법으로 줄 세워 위 10곳을 다음 거래일 종가에 똑같이 나눠 산다.
  견주는 값은 그날 그 무리 전부를 산 것과의 차이다. 아무렇게나 줄을 세우면 이 차이의 기댓값이 0이다. 무리가 20곳보다 적은 날은 고를 것이 없어 뺀다.
- 재는 것: 20·60·252거래일 수익(배당 포함), 60거래일 안에 종가로 20% 넘게 빠진 회사의 비율. 판정에는 60거래일 것만 쓴다.
- 후보는 태어난 날과 그 뒤의 기록으로만 채점하고, 챔피언과 견줄 때는 둘 다 살아 있던 날만 쓴다.
- 산 뒤에 시세가 끊긴 회사(상장폐지 등)는 빼지 않고 마지막 종가로 끝내므로 큰 손실이 그대로 남는다. 판단 다음 거래일의 종가가 없어 아예 살 수 없던 회사만 차이 0으로 세고,
  다음 순위로 메우지 않는다. 어느 회사가 며칠 그랬는지는 lost에, 후보마다 그런 자리가 몇 번이었는지는 missed에 적는다.
- 챔피언을 바꿀 만한가: 겹치지 않는 60거래일 묶음 12개 이상, 잔잔한 날과 긴장한 날이 저마다 20일 이상일 때만 판정한다.
  묶음을 다시 뽑은 95% 구간(후보 여럿 가운데 가장 좋은 것을 고르는 우연까지 보정)에서
  ① 60일 수익 차이의 아래 끝이 0보다 크거나 ② 급락 비율 차이의 위 끝이 0보다 작고 수익 차이의 아래 끝이 -0.5%p보다 높으면 "바꿀 만함"이라고 적는다.
  이 프로그램은 적기만 하고 스스로 바꾸지 않는다.
- 다른 눈(EYES, 2026-12-22): 비중이 아니라 재료나 고르는 규칙이 다른 후보. 똑같이 채점한다. 비중만 바꾼 열두 벌은 고른 회사로 재면 1.1명 몫이라 따로 두었다.
  서로 다른 날 다섯 날치 기록이 쌓이면, 지금 비중과 다른 눈들의 모임에 저마다 있을 때와 없을 때의 실효 수(core/div/RULES.md의 "몇 사람 몫")를 견줘 0.3명 몫도 못 보태는 눈은
  "겹침"으로 적고 챔피언 후보에서 뺀다. 그 전에는 들이되 채점만 한다. 과거에 더 벌었다는 증거로 고른 눈이 아니며, 문턱은 결과를 보기 전에 정했다.
- 실제 "사세요"의 성적은 따로 적는다(bought). 회사가 둘뿐인 날도 센다. 사는 방법도 같은 날 같은 회사로 견준다: 모두 한 번에 산 것과, 답이 말한 방법대로 한 번에 또는 두 번에(42거래일 간격, 기다리는 돈은 이자 0) 산 것. 두 번째는 go_on()의 조건을 지난 때만 산다.
- 견줌용 셋(늘 반반, 펀더멘털만, 차트만)은 함께 채점하지만 챔피언이 되지 않는다.
- 차트로 줄을 세우는 후보(genes.json의 control)도 12/25부터 견줌용이다. 차트는 순위가 아니라 어떻게 살지만 정하기로 했다. 버리지 않고 계속 채점해, 차트를 뺀 것이 손해였는지 본다.
"""
import argparse
import glob
import json
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.dirname(HERE))
import blend  # noqa: E402

RULES = 'pb.evo/2'
SPANS, JUDGE, TOP, LEAST = (20, 60, 252), 60, 10, 20
BLOCKS, EACH, CRASH, SLACK = 12, 20, -.2, -.005
LATER = 42                              # 두 번에 나눠 살 때 나머지 절반을 사는 날
NEW, SEEN = .3, 5                       # 이만큼은 보태야 다른 눈 / 이만큼의 날이 쌓여야 닮음을 말한다
CONTROLS = [{'id': 'c-half', 'name': '늘 반반', 'q': .5}, {'id': 'c-value', 'name': '펀더멘털만', 'q': 1.0}, {'id': 'c-chart', 'name': '차트만', 'q': 0.0}]

# 다른 눈: (이름, 고르는 법, 들 자격, 큰 것부터 세울 값). x는 그날 기록의 재료(board.MADE_OF). 자격이 없는 회사는 뒤에 같은 값으로 세운다
EYES = {
    'ride': ('오름 타기', '오르는 추세에 있고 1년 동안 많이 오른 순서', lambda x: x['gap50'] > 0 and x['slope'] > 0, lambda x: x['mom']),
    'dip': ('눌림목', '오르는 추세에서 50일선 아래로 눌린 순서', lambda x: x['gap50'] < 0 and x['slope'] > 0, lambda x: -x['gap50']),
    'turn': ('돌아서기', '크게 빠졌다가 50일선 위로 올라온 순서', lambda x: x['high'] < -.2 and x['gap50'] > 0, lambda x: x['gap50']),
    'calm': ('잔잔한 회사', '하루 출렁임이 작은 순서', None, lambda x: -x['vol']),
    'grow': ('성장', '앞으로 5년 매출이 빨리 늘 것으로 보는 순서', None, lambda x: x['g5']),
    'margin': ('이익률', '이익률이 높은 순서', None, lambda x: x['mg']),
    'cheap': ('과거보다 싼 값', 'PER이 자기 과거에서 낮은 쪽인 순서', None, lambda x: -x['pp']),
    'spread': ('업종 고르게', '제 비중대로 세우되 한 업종에서 한 곳씩 먼저', None, None),
    'er': ('기대 수익', '지금 주가에서 해마다 기대되는 수익이 큰 순서', None, lambda x: x['er']),
}


def read_log(folder):
    out = []
    for p in sorted(glob.glob(os.path.join(folder, '*.jsonl'))):
        with open(p, encoding='utf-8') as f:
            out += [json.loads(x) for x in f if x.strip()]
    return sorted(out, key=lambda d: d['date'])


def entered(day):
    """그날 겨루는 회사의 줄. ok가 없던 옛 기록은 "사세요"로 대신한다(닮음만 잴 때 쓴다)."""
    at = {c: i for i, c in enumerate(day['cols'])}
    return [r for r in day['rows'] if (r[at['ok']] if 'ok' in at else r[at['a']] == 'buy')]


def order(gene, day):
    """→ (펀더멘털의 몫, 그날 가격이 맞는 회사를 이 후보가 세운 차례). 매크로 점수는 모든 회사가 같아 차례를 바꾸지 않는다."""
    eye = gene.get('eye')
    if eye and EYES[eye][3]:
        return None, look(eye, day)
    at = {c: i for i, c in enumerate(day['cols'])}
    if 'lead' in gene:                                     # 펀더멘털과 변화. 변화 점수를 적기 전의 기록은 펀더멘털만으로 세운다
        w = gene['lead']
        n = lambda r: r[at['n']] if 'n' in at else 0  # noqa: E731
        names = [r[at['t']] for r in sorted(entered(day), key=lambda r: (-round(w['f'] * r[at['f']] + w['n'] * n(r), 1), -r[at['f']], r[at['t']]))]
        return None, by_sector(names, day) if eye == 'spread' else names
    q = gene['q'] if 'q' in gene else (lambda w: w['f'] / (w['f'] + w['t']))(blend.weights(gene, day))
    rows = [(r[at['t']], r[at['f']], r[at['c']]) for r in entered(day)]
    names = [t for t, _, _ in sorted(rows, key=lambda r: (-(q * r[1] + (1 - q) * r[2]), -r[1], r[0]))]
    return q, by_sector(names, day) if eye == 'spread' else names


def by_sector(names, day):
    """업종마다 첫 회사, 그다음 업종마다 둘째 회사"""
    at = {c: i for i, c in enumerate(day['cols'])}
    sector, n, turn = {r[at['t']]: r[at['sector']] for r in day['rows']} if 'sector' in at else {}, {}, {}
    for t in names:
        turn[t] = n[sector.get(t)] = n.get(sector.get(t), 0) + 1
    return sorted(names, key=turn.get)


def look(eye, day):
    _, _, fit, value = EYES[eye]

    def key(x):
        try:
            return 0 if not fit or fit(x) else 1, -value(x), x['t']
        except (TypeError, KeyError):                       # 재료가 없는 회사
            return 2, 0, x['t']
    return [x['t'] for x in sorted((dict(zip(day['cols'], r)) for r in entered(day)), key=key)]


def heads(genes, log):
    """고른 회사로 잰 실효 수. core/div/ruler.py의 report와 같은 셈(닮음 표 고윳값 합의 제곱 ÷ 제곱의 합)이고 numpy 없이 쓴다."""
    rows = {g['id']: [] for g in genes}
    for day in log:
        for g in genes:
            names = order(g, day)[1]
            if len(names) >= LEAST:
                top = set(names[:TOP])
                rows[g['id']] += [(t in top) - TOP / len(names) for t in sorted(names)]
    v = [r for r in rows.values() if any(r)]
    norm = [math.sqrt(sum(x * x for x in r)) for r in v]
    c = sum((sum(x * y for x, y in zip(a, b)) / na / nb) ** 2 for a, na in zip(v, norm) for b, nb in zip(v, norm))
    return len(v) ** 2 / c if v else 0.0


def outcome(bars, cal, i, span):
    """i번째 거래일 다음 날 종가에 사서 span거래일 뒤까지 → (수익, 가장 깊이 빠진 폭). 살 값이 없으면 None"""
    a = bars.get(cal[i + 1])
    if not a:
        return None
    path = [bars[d] / a - 1 for d in cal[i + 1:i + 2 + span] if bars.get(d)]
    return path[-1], min(path)


def daily(genes, log, prices, cal):
    """→ ({후보: {날짜: {r20, r60, r252, crash}}}, {살 값이 없던 회사: 날 수}, {후보: 위 10곳 가운데 못 산 자리 수}). 값은 위 10곳에서 "사세요" 전부를 뺀 차이"""
    at, out, lost, cache = {d: i for i, d in enumerate(cal)}, {g['id']: {} for g in genes}, {}, {}
    miss = {}
    for day in log:
        i = at.get(day['date'])
        ready = [h for h in SPANS if i is not None and i + 1 + h < len(cal)]
        if not ready:
            continue
        got = {}
        for t in order(CONTROLS[0], day)[1]:
            if t not in cache:
                cache[t] = prices(t) or {}
            v = {h: outcome(cache[t], cal, i, h) for h in ready}
            if v[ready[0]] is None:
                lost[t] = lost.get(t, 0) + 1
            else:
                got[t] = v
        if len(got) < LEAST:
            continue
        for g in genes:
            if day['date'] < g.get('born', ''):
                continue
            top = order(g, day)[1][:TOP]                    # 순위에서 먼저 고른다. 살 값이 없는 회사 자리를 11등으로 메우면 나중에야 알 일로 순위를 고치는 셈이다
            miss[g['id']] = miss.get(g['id'], 0) + sum(t not in got for t in top)

            def edge(f):
                every = statistics.fmean(f(v) for v in got.values())
                return statistics.fmean(f(got[t]) - every if t in got else 0 for t in top)      # 못 산 자리는 차이 0
            s = {f'r{h}': edge(lambda v: v[h][0]) for h in ready}
            if JUDGE in ready:
                s['crash'] = edge(lambda v: v[JUDGE][1] <= CRASH)
            out[g['id']][day['date']] = s
    return out, lost, miss


def go_on(day, t):
    """두 달 뒤 나머지 절반을 사나. "사지 마세요"이거나, 회사가 나빠졌거나(팔라는 답, 실적이나 어닝콜 확인에서 걸림), 시장이 막으면 멈춘다. 주가가 올라 "기다리세요"가 된 것만으로는 멈추지 않는다"""
    c = {k: n for n, k in enumerate(day['cols'])}
    r = next((r for r in day['rows'] if r[c['t']] == t), None)
    return bool(r) and day['m'] != 'avoid' and r[c['a']] != 'avoid' and r[c['sa']] not in ('trim', 'sell') and r[c['w']] not in ('moat', 'quality')


def bought(log, prices, cal):
    """실제 "사세요"만 → {n, r60, over(그날 가격이 맞는 회사 평균과의 차이), split: {n, once, way}}. 사는 방법은 1년 뒤에 견준다. 아직 때가 안 됐으면 n이 0"""
    at, cache, r60, over, pairs, on = {d: i for i, d in enumerate(cal)}, {}, [], [], [], {d['date']: d for d in log}
    for day in log:
        i, c = at.get(day['date']), {k: n for n, k in enumerate(day['cols'])}
        if i is None or i + 1 + JUDGE >= len(cal) or 'way' not in c:
            continue
        got = {}
        for r in entered(day):
            t = r[c['t']]
            if t not in cache:
                cache[t] = prices(t) or {}
            v = outcome(cache[t], cal, i, JUDGE)
            if v:
                got[t] = v[0]
            if v and r[c['way']] == 'split' and i + 253 < len(cal) and cal[i + LATER] in on:
                a, b = outcome(cache[t], cal, i, 252)[0], go_on(on[cal[i + LATER]], t) and outcome(cache[t], cal, i + LATER, 252 - LATER)
                pairs.append((a, (a + (b[0] if b else 0)) / 2))
        mine = [got[r[c['t']]] for r in day['rows'] if r[c['a']] == 'buy' and r[c['t']] in got]
        r60 += mine
        over += [statistics.fmean(mine) - statistics.fmean(got.values())] if mine else []
    f = lambda v: round(statistics.fmean(v), 4) if v else None  # noqa: E731
    return {'n': len(r60), 'days': len(over), 'r60': f(r60), 'over': f(over), 'split': {'n': len(pairs), 'once': f([x[0] for x in pairs]), 'way': f([x[1] for x in pairs])}}


def compare(score, ids, champ, cal, stress, seed=7, draws=4000):
    """챔피언과의 차이 → {후보: {days, blocks, r60, crash, ready, better}}. 구간은 묶음 재추출, 여러 후보를 함께 본 최대 통계량"""
    at, out, rnd = {d: i for i, d in enumerate(cal)}, {}, random.Random(seed)
    for g in ids:
        days = sorted(d for d in score[g] if 'r60' in score[g][d] and 'r60' in score[champ].get(d, {}))
        block = {}
        for d in days:
            block.setdefault((at[d] - at[days[0]]) // JUDGE, []).append(d)
        diff = {k: {b: statistics.fmean(score[g][d][k] - score[champ][d][k] for d in v) for b, v in block.items()} for k in ('r60', 'crash')}
        calm, tense = sum(stress[d] < .35 for d in days), sum(stress[d] >= .65 for d in days)
        out[g] = {'days': len(days), 'blocks': len(block), 'ready': len(block) >= BLOCKS and min(calm, tense) >= EACH, '_': diff,
                  **{k: statistics.fmean(v.values()) if v else None for k, v in diff.items()}, 'better': None}
    ready = [g for g in ids if out[g]['ready']]
    for k in ('r60', 'crash'):
        if not ready:
            break
        se, sims = {}, {g: [] for g in ready}
        for _ in range(draws):
            pick = [rnd.random() for _ in range(max(out[g]['blocks'] for g in ready))]      # 후보끼리 같은 묶음을 뽑아야 닮은 정도가 살아 있다
            for g in ready:
                v = [out[g]['_'][k][b] for b in sorted(out[g]['_'][k])]
                sims[g].append(statistics.fmean(v[int(p * len(v))] for p in pick[:len(v)]) - out[g][k])
        for g in ready:
            se[g] = statistics.pstdev(sims[g]) or 1e-12
        top = sorted(max(abs(sims[g][n]) / se[g] for g in ready) for n in range(draws))[int(.95 * draws)]
        for g in ready:
            out[g][k + '_ci'] = [out[g][k] - top * se[g], out[g][k] + top * se[g]]
    for g in ready:
        r, c = out[g]['r60_ci'], out[g]['crash_ci']
        out[g]['better'] = r[0] > 0 or (c[1] < 0 and r[0] > SLACK)
    for v in out.values():
        v.pop('_')
    return out


def run(pool, log, prices, cal):
    genes, champ, last = pool['genes'], pool['champion'], log[-1]
    everyone = genes + [{**c, 'born': min(g['born'] for g in genes)} for c in CONTROLS]
    fresh = [d for d in log if d['date'] >= pool.get('since', '')]
    score, lost, missed = daily(everyone, fresh, prices, cal)
    versus = compare(score, [g['id'] for g in everyone if g['id'] != champ], champ, cal, {d['date']: d['stress'] for d in log})
    lead = order(next(g for g in genes if g['id'] == champ), last)[1][:TOP]
    seen = [d for d in log if 'sector' in d['cols']][-60:]                                  # 닮음은 성적이 아니라서 태어나기 전 기록도 쓴다
    old, team = [g for g in genes if 'eye' not in g and 'lead' not in g], [g for g in genes if 'eye' in g or 'lead' in g or g['id'] == champ]     # 비중만 다른 벌은 한 사람이라 챔피언만 넣어 잰다
    many = {'weights': round(heads(old, seen[-1:] or [last]), 2), 'team': round(heads(team, seen), 2) if seen else None, 'size': len(team), 'days': len(seen), 'enough': len(seen) >= SEEN}
    adds = {g['id']: round(heads(team, seen) - heads([x for x in team if x is not g], seen), 2) for g in team} if seen else {}
    rows = []
    for g in everyone:
        q, names = order(g, last)
        s = score[g['id']]
        mean = {k: round(statistics.fmean(v), 4) for k in ('r20', 'r60', 'r252', 'crash') if (v := [x[k] for x in s.values() if k in x])}
        rows.append({'id': g['id'], **({'name': g['name'], 'control': True} if 'q' in g else {'eye': g['eye'], 'name': EYES[g['eye']][0], 'say': EYES[g['eye']][1], 'born': g['born'], 'adds': adds.get(g['id']),
                                                                                         'twin': many['enough'] and adds[g['id']] < NEW} if 'eye' in g else {'lead': g['lead'], 'born': g['born']} if 'lead' in g else {'split': g['split'], 'target': g['target'], 'born': g['born']}),
                     'share': None if q is None or 'eye' in g else round(q, 4), 'top': names[:3], **({'missed': missed[g['id']]} if missed.get(g['id']) else {}), 'same': len(set(names[:TOP]) & set(lead)), 'days': len(s), **mean,
                     **({'control': True} if g.get('control') else {}), **({'versus': {k: [round(x, 4) for x in v] if isinstance(v, list) else round(v, 4) if isinstance(v, float) else v for k, v in versus[g['id']].items()}} if g['id'] != champ else {})})
    rows.sort(key=lambda r: (bool(r.get('control')), -r.get('r60', r.get('r20', 0)), r['id'] != champ))
    born = [d['date'] for d in fresh if d['date'] >= min(g['born'] for g in genes)]
    done = {h: sum(1 for d in born if d in cal and cal.index(d) + 1 + h < len(cal)) for h in SPANS}
    return {'schema': RULES, 'asof': last['date'], 'champion': champ, 'since': pool['champion_since'], 'generation': pool['generation'],
            'logged': len(born), 'graded': done, 'lost': lost, 'bought': bought(fresh, prices, cal), 'heads': many, 'rows': rows}


def pool_prices(since):
    """공동 시세 풀의 배당 반영 종가 {날짜: 값}. 새로 받아 오지 않는다."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    import prices
    return lambda t: {r['date']: float(r['adjclose']) for r in prices.get_daily([t], since=since, app='pb', allow_fetch=False).get(t) or [] if r['adjclose']}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=os.path.join(HUB, 'pb', 'evo.json'))
    ap.add_argument('--log', default=os.path.join(HERE, 'log'))
    o = ap.parse_args()
    with open(os.path.join(HERE, 'genes.json'), encoding='utf-8') as f:
        pool = json.load(f)
    log = read_log(o.log)
    if not log:
        sys.exit('쌓인 기록이 없습니다')
    prices = pool_prices(log[0]['date'])
    cal = sorted(prices('SPY'))
    if not cal:
        sys.exit('SPY 시세가 없어 거래일을 셀 수 없습니다')
    out = run(pool, log, prices, cal)
    with open(o.out + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(o.out + '.tmp', o.out)
    print(out['asof'], f'기록 {out["logged"]}일, 채점', out['graded'], '앞선 후보', out['rows'][0]['id'], '바꿀 만함', [r['id'] for r in out['rows'] if r.get('versus', {}).get('better') and not r.get('control') and not r.get('twin')])


if __name__ == '__main__':
    main()
