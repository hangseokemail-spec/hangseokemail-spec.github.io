"""상장한 지 얼마 안 된 회사의 화면 자료(new.json). 판정, 점수, 순위, 채점에는 들어가지 않는다.
숫자는 engine/listed.json에 사람이 SEC 원문에서 옮긴 것만 쓰고, 여기서는 마지막 종가를 곱하고 나누기만 한다."""
import json, os
import datetime as dt
import eight, engine, pool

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
    o['newq'] = eight.fresh(t, Q[-1]['end'], dt.date.today().isoformat())   # 새 실적이 나왔는데 아직 옮기지 못했다
    return o


LETTER = """# 펀더멘털 저울: {n}({t})의 새 실적 옮기기

- 처리할 곳: 계정 B 즉시 회차
- 바로 B: 예
- 마감: 나온 날부터 하루
- 상한: 주간 사용량의 1%
- 모델: judge 등급
- 보낸 곳: 서버 코드 fund/engine/listed.py

## 할 일
{d}에 새 분기 실적이 나왔다(8-K 2.02나 실적 달력). 월간 숫자 같은 다른 발표면 고치지 말고 결과에 그렇게 적는다. 화면에는 '새 실적 반영 전'이라고 떠 있다.
1. SEC 원문(8-K 첨부 보도자료, 나왔으면 10-Q나 10-K)을 직접 열어 `fund/engine/listed.json`의 `q`에 분기 한 줄을 더하고, `y`의 누적 숫자와 `src`, `doc`, `checked`를 고친다. 앞 분기들과 같은 줄에서 같은 뜻의 숫자를 옮긴다. 회사가 앞 분기 숫자를 고쳐 냈으면 그것도 바꾼다.
2. `fund/web/app.js`의 `FRESH.{t}` 글에서 숫자와 어긋난 문장을 고친다. 이 회사가 클로드를 만든 곳이면 판단하는 문장은 아스트라에게 따로 보인다.
3. `python3 fund/tests/test_listed.py`를 돌리고 초안 PR로 낸다. 분기가 아홉 개가 되고 이익률이 2%를 넘으면 판정 계산에 넣을 수 있는지 PR에 적는다.
"""


def ask(hub, today):
    """새 실적이 나온 회사마다 한 번만 일감을 낸다"""
    out = []
    for t, v in load().items():
        d = eight.fresh(t, v['q'][-1]['end'], today)
        p = f'{hub}/core/b/inbox/{(d or "").replace("-", "")}-2359-금융-저울-새실적-{t}.md'
        if d and not any(os.path.exists(x) for x in (p, p.replace('/inbox/', '/inbox/done/'))):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f: f.write(LETTER.format(n=v['name'], t=t, d=d))
            out.append(t)
    return out


def build(out):
    D = {t: view(t, v) for t, v in load().items()}
    json.dump(D, open(out + '/new.json', 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return [dict(t=t, n=v['name'], e=v['en'], w=v['what']) for t, v in D.items()]
