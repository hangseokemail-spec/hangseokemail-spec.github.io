"""「지금 사?」 화면에 내보내는 값만 고른다(12/31 22:56 석스님 "이건 비번 걸 필요 없잖아"). 잠금과 상관없이 누구에게나 같은 값.
화면이 쓰는 칸만 이름을 적어 두고 나머지는 버린다. 시험 조건의 정확한 글(lit, outer의 cond)과 새로 생긴 칸은 여기 적기 전에는 나가지 않는다."""
import json, os
RULE = 'state line gap out outgap rec open'.split()
LIST = 't ko price chg trust show ref fz passed sure rk score off hot more does sec cap c rule'.split() + RULE
FIRM = 't ko date price chg grade show ref fz passed rule off hot dip does peers c d er more note stack'.split()
FRULE = RULE + 'fall days deep far y cases ok show ref fz'.split()
OUTER = 'side easy age h w n k any'.split()  # 12/31 23:09 석스님 "누구나 보게". 신호 이름(기준 숫자 없음)과 맞은 횟수만
VAL = 'line gap out outgap open'.split()
pick = lambda x, ks: {k: x[k] for k in ks if k in x}
_c = {}


def hide(y):
    """과거로 확인된 것(show)도, 「약함, 참고만」이라고 적을 것(ref)도 아니면(둘 다 장부 plan.py가 정함) 살 값, 팔 값, 켜짐을 싣지 않는다(1/1 14:49 석스님 "매수 매도는 각 기업별 카드 만들어서 진행하는거야").
    읽어 가는 앱이 거르는 것을 잊어도 새지 않게 여기서 비운다. 들고 있던 것은 산 날만 남긴다(화면이 까닭을 적는 데 씀)"""
    if y.get('show') or y.get('ref'):
        return y
    return {**{k: v for k, v in y.items() if k not in VAL}, 'state': 'wait', **({'open': {'d': y['open'].get('d')}} if y.get('open') else {})}


def _read(p):
    """같은 파일은 한 번만 읽는다(서버 기억 용량이 작고 누구나 부를 수 있어서)"""
    m = os.stat(p).st_mtime_ns
    if _c.get(p, (0,))[0] != m:
        with open(p, encoding='utf-8') as f:
            w = json.load(f)
        if 'co' in w:
            _c[p] = (m, {t: json.dumps({'ok': True, 'firm': firm(x)}, ensure_ascii=False).encode() for t, x in w['co'].items()})
        else:
            _c[p] = (m, json.dumps({'ok': True, 'asof': w.get('asof'), 'list': [hide(pick(x, LIST)) for x in w.get('list', [])]}, ensure_ascii=False).encode())
    return _c[p][1]


def firm(x):
    y = pick(x, FIRM)
    y['rules'] = {k: hide(pick(r, FRULE)) for k, r in x.get('rules', {}).items()}
    y['outer'] = [pick(r, OUTER) for r in x.get('outer', []) if r.get('easy') and '%' not in r['easy']]
    return y


def get(folder, t=''):
    """보낼 글(바이트). 자료가 아직 없으면 {"ok": true}"""
    t = t.upper().replace('.', '-')
    t = 'BRK-B' if t == 'BRK-A' else t
    try:
        w = _read(os.path.join(folder, 'plan-firm.json' if t else 'plan-list.json'))
    except FileNotFoundError:
        return b'{"ok": true}'
    return w.get(t, b'{"ok": true, "firm": null}') if t else w
