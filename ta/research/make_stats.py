"""검증 결과(result2_*.json) → 화면·엔진이 읽는 ../stats.json. 숫자를 손으로 고치지 않는다.
   python make_stats.py 봉인.json 확인.json 설계.json <2017년 상위 1500 가운데 자료가 없는 종목 수>
합격 판정도 여기서 PROTOCOL.md의 기준대로 계산한다. 떨어진 항목은 화면이 근거로 쓰지 않는다."""
import json, os, sys

R = [json.load(open(p)) for p in sys.argv[1:4]]
S, MISSING = R[0], int(sys.argv[4])


def cell(x):
    return dict(n=x['n'], win20=x['20']['win'], win60=x['60']['win'], mean60=x['60']['mean'], ex20=x['20']['excess'], t20=x['20']['t'],
                ex60=x['60']['excess'], t60=x['60']['t'], drop20=x['dd20'], **({'share': x['share']} if 'share' in x else {}))


def ym(d):
    return f'{d[:4]}년 {int(d[5:7])}월'


def passed(r):
    a, b, k, d = r['dd20_buy_vs_wait'], r['dd20_buy_vs_rest'], r['risk']['20'], r['buy_vs_wait']['20']
    real = [y for _, y in k['deciles']]
    return dict(drop=all(x['diff'] < 0 and x['t'] < -2 for x in (a, b)),
                risk=k['auc'] >= .70 and all(q >= p - .005 for p, q in zip(real, real[1:])),
                gain=d['diff'] > 0 and d['t'] > 2)


ST = ('buy', 'wait', 'edge', 'avoid')
out = dict(version=S['version'], sealed=S['data'] in ('B', 'all'), start=S['start'], end=S['end'], period=f'{ym(S["start"])}~{ym(S["end"])}', stocks=S['stocks'], stock_days=S['stock_days'],
           missing=MISSING, bias=f'지금 상장된 종목만 담겨 있어 실제보다 좋게 나왔을 수 있습니다.',
           passed=passed(S), all=cell(S['all']), states={k: cell(S['states'][k]) for k in ST}, rest=cell(S['no_trend']), classic={k: cell(v) for k, v in S['classic'].items()},
           **{k: S[k] for k in ('buy_vs_wait', 'buy_vs_rest', 'dd20_buy_vs_wait', 'dd20_buy_vs_rest', 'wait_arrival', 'portfolio', 'per_stock', 'trades', 'by_year')},
           risk={'20': S['risk']['20']}, cost=S['cost_roundtrip'],
           periods=[dict(start=r['start'], end=r['end'], stocks=r['stocks'], passed=passed(r), all=cell(r['all']), states={k: cell(r['states'][k]) for k in ST}, rest=cell(r['no_trend']),
                         gain20=r['buy_vs_wait']['20'], dip10=r['dip_vs_nodip']['10'], auc20=r['risk']['20']['auc'], portfolio=r['portfolio'], trades=r['trades']) for r in R[::-1]])
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stats.json'), 'w'), ensure_ascii=False, indent=1)
print(out['period'], out['passed'], [p['passed'] for p in out['periods']])
