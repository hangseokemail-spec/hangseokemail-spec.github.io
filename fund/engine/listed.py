"""상장한 지 얼마 안 된 회사의 화면 자료(new.json). 판정, 점수, 순위, 채점에는 들어가지 않는다.
숫자는 engine/listed.json에 사람이 SEC 원문에서 옮긴 것만 쓰고, 여기서는 마지막 종가를 곱하고 나누기만 한다."""
import json, os
import engine, pool

HERE = os.path.dirname(os.path.abspath(__file__))
load = lambda: {k: v for k, v in json.load(open(HERE + '/listed.json')).items() if k != 'about'}
PES, YRS = (20, 25, 30), 10


def view(t, v):
    """배당 없이 10년 뒤 그 PER로 팔아 해마다 BUY(9%)나 AVOID(6.5%)를 벌려면 그해 순이익이 얼마여야 하나까지. 예측이 아니라 거꾸로 센 값
    (아스트라 검토 2026-12-25, 프로젝트 폴더 fundamental/review/ant/)."""
    c = pool.close(t); Q = v['q']; L = Q[-4:]; s = lambda k: sum(x[k] for x in L); o = dict(v, t=t, ttm=dict(rev=s('rev'), oi=s('oi')), yoy=Q[-1]['rev'] / Q[-5]['rev'])
    Y = v['y']; y = Q[-1]['end'][:4]; a, b, c9 = Y[f'{int(y) - 1}'], Y[f'{int(y) - 1}-9M'], Y[f'{y}-9M']   # 최근 4분기 = 지난해 - 지난해 9개월 + 올해 9개월
    o['ttm'] |= {k: a[k] - b[k] + c9[k] for k in ('cfo', 'capex', 'prepay')}
    R = pool.rows('NVDA')[-4:]; o['ref'] = dict(n='엔비디아', end=R[-1]['end'], ni=sum(r['ni'] for r in R) / 1e6)
    if c:
        mc = {k: c[1] * v['sh'][k] / 1e6 for k in ('out', 'all')}; f = lambda m, r, p: m * (1 + r) ** YRS / p
        o |= dict(price=c[1], price_d=c[0], mc=mc, ps={k: m / o['ttm']['rev'] for k, m in mc.items()}, ps1={k: m / (4 * Q[-1]['rev']) for k, m in mc.items()},
                  need=[[p, f(mc['all'], engine.BUY, p), f(mc['out'], engine.BUY, p)] for p in PES], need65=f(mc['all'], engine.AVOID, 25))
    return o


def build(out):
    D = {t: view(t, v) for t, v in load().items()}
    json.dump(D, open(out + '/new.json', 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return [dict(t=t, n=v['name'], e=v['en'], w=v['what']) for t, v in D.items()]
