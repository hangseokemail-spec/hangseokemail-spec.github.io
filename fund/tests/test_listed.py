"""상장 새내기 화면 자료: 옮긴 숫자끼리 맞는지, 순위와 추천에 새어 들지 않는지."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT + '/engine')
import listed

bad = []; ck = lambda c, m: bad.append(m) if not c else None
IX = json.load(open(ROOT + '/index.json')); T = {r['t'] for r in IX['rows']}; N = json.load(open(ROOT + '/new.json'))
for t, v in listed.load().items():
    for k in ('rev', 'oi', 'ni', 'comp'):
        for y in ('2025', '2026'):
            q = sum(x[k] for x in v['q'] if x['end'][:4] == y); a = v['y'].get(y) or v['y'].get(f'{y}-9M')
            ck(abs(q - a[k]) <= 1, f'{t} {y} {k}: 분기 합 {q}, 표 {a[k]}')
    ck(v['sh']['all'] > v['sh']['out'], t + ' 주식 수')
    ck(t not in T, t + '가 순위 자료에 들어 있음'); ck(not any(t in s for s in IX['sets'].values()) or t not in T, t + ' 필터')
    ck(t in N and N[t]['price'] > 0, t + ' new.json'); ck(any(x['t'] == t for x in IX['fresh']), t + ' 찾기 목록')
    L = json.load(open(ROOT + '/list.json')); ck(t not in json.dumps(L).replace('GIANT', ''), t + '가 통합 PB 목록에 있음')
    if v['sp500'] is False:
        import pool
        ck(t not in pool.screen()[1]['sp500'], t + '가 S&P 500에 들어왔으니 판정과 화면을 다시 정할 것')
print('어긋남', len(bad), *bad, sep='\n' if bad else ' '); sys.exit(bool(bad))
