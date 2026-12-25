"""'파세요'의 조건(규칙 v1.3): 값이 두 가정에서 모두 5% 아래이고, 매출이나 이익률이 분명히 나빠졌을 때만."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import engine, score
bad = 0


def ok(c, what):
    global bad
    bad += not c; print('맞음' if c else '틀림', what)


def D(er=.04, keep=.045, **c):
    C = [dict(id='growth', ok=c.get('g', True)), dict(id='margin', ok=c.get('m', True), sell=c.get('s', True)), dict(id='oneoff', ok=c.get('o', True))]
    return engine.decide(dict(checks=C, er=er, er_lo=er - .01, late=False, er_keep=keep))


ok(D()['holder'] == 'trim', '비싸기만 하면 일부 줄이세요')
ok(D(m=False)['holder'] == 'sell', '이익률이 두 기준 모두 나쁘면 파세요')
ok(D(m=False, s=False)['holder'] == 'trim', '이익률이 한 기준에서만 나쁘면 일부 줄이세요')
ok(D(m=False, keep=.051)['holder'] == 'trim', '지금 이익률이 이어지면 5%를 넘는 회사는 일부 줄이세요')
ok(D(g=False, o=False)['holder'] == 'sell', '일회성 손익이 있어도 매출이 줄면 파세요')
ok(D(m=False, o=False)['holder'] == 'trim', '일회성 손익이 있는 해의 이익률은 근거로 쓰지 않음')
ok(D(er=.055, g=False, m=False)['holder'] == 'hold', '5% 위면 그대로')
ok(D(er=.10, keep=.11, m=False, s=False)['entry'] == 'wait', '한 기준에서만 나빠도 사세요에서는 걸림')
ok(score.recheck(dict(holder='sell', note=None)) and not score.recheck(dict(holder='sell', note=dict(r='bad'))) and not score.recheck(dict(holder='trim')), '공시로 확인하기 전의 파세요는 확인 중')
print('모두 맞음' if not bad else f'{bad}개 틀림'); sys.exit(bool(bad))
