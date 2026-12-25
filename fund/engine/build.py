#!/usr/bin/env python3
"""화면이 읽을 자료: index.json(모든 회사 한 줄씩) + g0~g7.json(회사 자세히, 여덟 묶음) + 화면 파일. 발행할 것은 이 12개뿐이다.
d/<티커>.json은 검사용. 판정은 앱 폴더의 record/<날짜>.json에 남겨 나중에 채점한다."""
import datetime as dt, hashlib, json, os, shutil
import band, engine, evolve, held, model, pool, report, score, track, when, listed
from panel import ttm

def reads(r):
    """그날 쓰인 두 AI의 답을 날마다의 기록에 남긴다. a는 맞춘 결과, me는 클로드, as_는 아스트라가 세 물음(버틸 돈, 고객, 주주 몫)에 낸 답."""
    if not r or not r.get('q'): return dict(rd=dict(a=r['a'])) if r else {}
    return dict(rd=dict(a=r['a'], call=r['call'], me=[q['me'] for q in r['q']], as_=[q['as_'] for q in r['q']]) | ({'first': r['first']} if r.get('first') else {}))   # first는 반대 증거를 놓고 다시 답하기 전의 답


def r4(x): return round(x, 4) if isinstance(x, float) else [r4(v) for v in x] if isinstance(x, (list, tuple)) else {k: r4(v) for k, v in x.items()} if isinstance(x, dict) else x

def view(o, today, L=None):
    R = pool.rows(o['t'], o['asof']); i = len(R) - 1; E, C = report.reasons(o); nc, guess = report.nextcheck(o, today)
    yrs = [dict(end=R[k]['end'], rev=ttm(R, k, 'rev'), m=(lambda f: f['m'] if f else None)(model.feat(R, k)), ni=ttm(R, k, 'ni')) for k in range(i % 4 if i < 32 else i - 32, i + 1, 4) if ttm(R, k, 'rev') and not R[k - 3].get('old')]
    v = {k: o.get(k) for k in ('t', 'name', 'name_en', 'what', 'desc', 'sector', 'status', 'kind', 'reason', 'price', 'price_d', 'mc', 'end', 'filed', 'late', 'use', 'y0', 'g_ttm', 'm', 'mb', 'dm', 'er_keep', 'fcf', 'rev', 'ni', 'checks', 'own', 'hist', 'said', 'track', 'cyc', 'gs', 'plain', 'ms', 'gsrc', 'g5', 'g5lo', 'g5hi', 'g5past', 'g_need', 'er', 'er_lo', 'er_hi', 'er_own', 'core_pe', 'buy_px', 'avoid_px', 'rf_px', 'buy_lo', 'buy_hi', 'entry', 'why', 'holder', 'bad', 'edge', 'p', 'sh', 'roe', 'roe_avg', 'roes', 'dmr', 'read', 'newq', 'halt')} | ({'est': 1} if o.get('sh_guess') and o.get('entry') else {})
    if o.get('out'): v['mc'] = o['price'] * o['out']   # 화면의 시가총액은 실제 발행 주식 수로. 한 주의 가치는 희석분을 더한 sh로 센다
    v |= dict(years=yrs, odd=[dict(end=r['end'], v=r['odd'].get(o['use'][:2])) for r in R[-8:] if (r.get('odd') or {}).get(o['use'][:2])], sample=(o.get('ginfo') or {}).get('sample', [])[:8], base=(o.get('ginfo') or {}).get('base'), label=report.label(o), line=report.line(o), evidence=E, counter=C, next=nc['date'], next_guess=guess, trust=report.trust(o['entry']) if 'entry' in o and o['why'] != 'moat' else None, spin=engine.SPIN.get(o['t']))
    v['q'] = [[q['end'], q['rev'], q['y'], q['m'], q['gm']] for q in o['q'][-13:]]
    at = lambda p: engine.analyze(o['t'], price=p, lib=L); v['when'] = [w for w in when.conditions(o) if not when.held(w, at)]; v['back'] = when.back(o, at) if v['when'] else []; v['checks'] = [{k: c.get(k) for k in ('id', 'name', 'ok', 'text')} | dict(st=when.stamp(o, c)) for c in o['checks']]; v['q'] = r4(v['q']); er = v.get('er'); v = r4(v)
    if er is not None: v['er'] = round(er, 6)
    if o['status'] == 'partial': v['hold'] = held.explain(o, nc['date'], guess); v['checks'] = held.mask(v['checks'], v['hold']['off'])
    return v

def strip(v):
    """공개 화면용: 어닝콜 원문 인용은 뺀다(콜 원문은 공개 화면에 두지 않는 규칙)."""
    for k in ('guide', 'changed', 'facts'):
        for x in (v.get('said') or {}).get(k) or []: x.pop('quote', None)
    return v

def main(out, public=False):
    if not os.path.isdir(pool.LEDGER + '/radar/cards_api'): raise SystemExit('어닝콜 카드가 있는 원장을 찾지 못했습니다. 카드 없이 만들면 판정이 달라지므로 멈춥니다: ' + pool.LEDGER)
    L = engine.library(); today = dt.datetime.now(report.KST).date().isoformat(); os.makedirs(out + '/d', exist_ok=True) if not public else os.makedirs(out, exist_ok=True); I = []; log = {}; GD = {}; LR = []; SC = {}; until = []; asof = []; G = [{} for _ in range(8)]; root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    T, sets = pool.screen()
    est = band.estimates(today); os.makedirs(out + '/band', exist_ok=True)
    for t in T:
        o = engine.analyze(t, lib=L)
        b = dict(t=t, n=o['name'], e=o.get('name_en'), w=o.get('what'), s=o.get('sector'), st=o['status'], r=o.get('reason'))
        if o['status'] == 'unsupported': b |= dict(d=o.get('desc'), h=held.explain(o))
        if o['status'] != 'unsupported':
            v = view(o, today, L); v = strip(v) if public else v
            if not public: json.dump(v, open(f'{out}/d/{t}.json', 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
            f = f'{out}/band/{t}.json'; x = band.pack(o, est, json.load(open(f)) if os.path.exists(f) else None); v['band'] = bool(x)
            if x: json.dump(x, open(f, 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
            b['g'] = len(I) % 8; G[b['g']][t] = v
            b |= {k: v.get(k) for k in ('entry', 'holder', 'why', 'label', 'er', 'price', 'buy_px', 'g5', 'g_need', 'm', 'next', 'next_guess', 'edge', 'end', 'est', 'newq', 'late') if k not in ('est', 'newq', 'late') or v.get(k)} | dict(rd=(o.get('read') or {}).get('say'), rd1=(o.get('read') or {}).get('st'), rk=(o.get('read') or {}).get('a'), pe=o['own']['pe'].get('now'), pp=o['own']['pe'].get('pct'), pd=o['price_d'])
            log[t] = {k: v.get(k) for k in ('entry', 'holder', 'er', 'er_lo', 'er_hi', 'price', 'price_d', 'end')}
            if o.get('holder') and o['er'] < engine.RF:   # 옛 규칙(v1.2)이 가진 사람에게 했을 답. 두 규칙을 나중에 같은 날 자료로 견준다
                x = {c['id']: c for c in o['checks']}; log[t] |= dict(hp='sell' if 'oneoff' not in o['bad'] and ('growth' in o['bad'] or (x['margin'].get('low') if 'low' in x['margin'] else x['margin']['ok'] is False)) else 'trim', ek=round(o['er_keep'], 6) if o.get('er_keep') is not None else None)
            if v.get('est') or o.get('sh_hold'): log[t]['est'] = 1   # 주식 수를 추정한 답은 채점하지 않는다
            if o.get('entry'): log[t] |= dict(p='buy' if o['why'] == 'moat' else o['entry']) | reads(o.get('read'))   # p는 가격과 확인 항목만 본 옛 규칙(v1.1)의 답. 두 규칙과 두 AI를 나중에 같은 날 자료로 견준다
            if o.get('bad'): b['ckf'] = next((c for c in o['bad'] if c != 'fcf'), o['bad'][0])   # 순위 줄에 적을 까닭 하나
            sig = report.signal(o); sc = score.scores(o)
            hc = score.recheck(o)
            if hc:   # 규칙의 답(holder)은 기록에 그대로 두고 화면에만 확인 중이라고 말한다
                v['hchk'] = hc['why']; b['hc'] = hc['short']
            if sc: v['gd'] = score.grades(o); GD[t] = [x[0] for x in v['gd']]; SC[t] = sc; until.append(sig['valid_until']); asof.append(sig['data_as_of']); LR.append(dict(ticker=t, name=o['name'], status='ok', entry=o['entry'], holder=o['holder'], label=sig['verdict']['label'], line=sig['verdict']['line'], price=round(o['price'], 2)))
        if t not in SC: LR.append(dict(ticker=t, name=o['name'], status='partial' if o['status'] == 'partial' else 'unsupported', reason=o.get('reason') or '값을 잴 수 없어 판정하지 않았습니다'))
        b = r4(b); b |= dict(er=round(o['er'], 6)) if o.get('er') is not None else {}; I.append(b)
    for t in sorted(set(sets['sp500']) - set(T)):   # 명단에는 있으나 공시에서 분기 매출을 읽지 못한 회사도 까닭과 함께 보인다
        q = pool.profile().get(t) or {}; r = '리츠는 이 방법으로 값을 재지 않습니다' if 'REIT' in (q.get('industry') or '') else '공시에서 분기 매출을 자동으로 읽을 수 없습니다'; n = engine.NAMES['name'].get(t) or q.get('name_ko') or q.get('name') or t
        I.append(dict(t=t, n=n, e=q.get('name'), w=q.get('industry_ko'), s=q.get('sector'), st='unsupported', r=r, d=q.get('desc_ko'), h=held.explain(dict(reason=r)))); LR.append(dict(ticker=t, name=n, status='unsupported', reason=r))
    score.rank(SC); now = dt.datetime.now(report.KST).replace(microsecond=0).isoformat()
    for r in LR:
        if r['ticker'] in SC: r['scores'] = score.public(SC[r['ticker']])
    for b in I:
        if b['t'] in SC:
            s = SC[b['t']]; b |= dict(sb=s['buy']['value'], rb=s['buy']['rank'], ss=s['sell']['value'], rs=s['sell']['rank'], ar=s['areas'], pb=[[p['points'], p['max']] for p in s['buy']['parts']], ps=[[p['points'], p['max']] for p in s['sell']['parts']], tx=[p['text'] for p in s['buy']['parts']], gd=GD.get(b['t']))
            log[b['t']] |= dict(sb=s['buy']['value'], ss=s['sell']['value'], ar=s['areas'])   # 영역 점수도 남겨, 나중에 다른 몫으로 매긴 순위를 같은 날 자료로 견준다
    LR.sort(key=lambda r: -r['scores']['buy']['value'] if 'scores' in r else 1)
    json.dump(score.listing(LR, max(max(asof), min(until)), min(asof), now, f'{model.VERSION}/{engine.RULES}'), open(root + '/list.json', 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    out_sh = sorted(t for t, x in log.items() if x.get('est'))   # 주식 수를 믿을 수 없어 판정을 미뤘거나 추정한 회사. 채점에서 빠지며 수를 늘 함께 밝힌다(SCORING.md)
    os.makedirs(root + '/record', exist_ok=True); json.dump(dict(rules=engine.RULES, model=model.VERSION, score=score.VERSION, date=track.day(), v=log, held=out_sh), open(f'{root}/record/{track.day()}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    try: tk = track.brief(track.update()); tk and tk.update(held=len(out_sh))   # 네 방법의 성적(SCORING.md). 시세 풀에 탈이 나도 화면은 만든다
    except Exception as e: print('네 방법의 성적을 재지 못함:', repr(e)); tk = None
    json.dump(dict(built=dt.datetime.now(report.KST).isoformat(timespec='minutes'), price_d=max(x.get('pd') or '' for x in I), P=model.P, BUY=engine.BUY, AVOID=engine.AVOID, RF=engine.RF, model=model.VERSION, rules=engine.RULES, score=score.VERSION, proof=score.PROOF, of=len(SC), sets=sets, evo=evolve.brief(), rec=report.REC, tk=tk, fresh=listed.build(out), rows=I), open(out + '/index.json', 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    for i, g in enumerate(G): json.dump(g, open(f'{out}/g{i}.json', 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    for f in ('index.html', 'app.js', 'band.js', 'textfit.js'): shutil.copyfile(f'{root}/web/{f}', f'{out}/{f}')
    # 주소에 내용 지문을 붙여, 브라우저가 기억한 옛 스크립트가 새 화면과 섞이지 않게 한다
    h = open(out + '/index.html').read()
    for f in ('app.js', 'band.js', 'textfit.js'): h = h.replace(f'src="{f}"', f'src="{f}?v={hashlib.sha256(open(f"{out}/{f}", "rb").read()).hexdigest()[:10]}"')
    open(out + '/index.html', 'w').write(h)
    print(len(I), '개 회사,', sum(os.path.getsize(f'{out}/g{i}.json') for i in range(8)) // 1024, 'KB')
