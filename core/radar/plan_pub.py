"""「지금 사?」 화면에 내보내는 값만 고른다(12/31 22:56 석스님 "이건 비번 걸 필요 없잖아"). 잠금과 상관없이 누구에게나 같은 값.
화면이 쓰는 칸만 이름을 적어 두고 나머지는 버린다. 시험 조건의 정확한 글(lit의 what, outer의 cond)과 새로 생긴 칸은 여기 적기 전에는 나가지 않는다."""
import json, os
RULE = 'state line gap out outgap rec open'.split()
LIST = 't ko price chg trust passed score off hot more does c rule'.split() + RULE
FIRM = 't ko date price chg grade passed rule off hot dip does peers c d er more'.split()
FRULE = RULE + 'now days deep far y cases ok'.split()
LIT = 'side easy days n up base'.split()
OUTER = 'side easy age h w n k any'.split()  # 12/31 23:09 석스님 "누구나 보게". 신호 이름(기준 숫자 없음)과 맞은 횟수만
pick = lambda x, ks: {k: x[k] for k in ks if k in x}
_c = {}


def _read(p):
    """같은 파일은 한 번만 읽는다(서버 기억 용량이 작고 누구나 부를 수 있어서)"""
    m = os.stat(p).st_mtime_ns
    if _c.get(p, (0,))[0] != m:
        with open(p, encoding='utf-8') as f:
            w = json.load(f)
        if 'co' in w:
            _c[p] = (m, {t: json.dumps({'ok': True, 'firm': firm(x)}, ensure_ascii=False).encode() for t, x in w['co'].items()})
        else:
            _c[p] = (m, json.dumps({'ok': True, 'asof': w.get('asof'), 'list': [pick(x, LIST) for x in w.get('list', [])]}, ensure_ascii=False).encode())
    return _c[p][1]


def firm(x):
    y = pick(x, FIRM)
    y['rules'] = {k: pick(r, FRULE) for k, r in x.get('rules', {}).items()}
    y['lit'] = [pick(r, LIT) for r in x.get('lit', []) if r.get('easy')]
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
