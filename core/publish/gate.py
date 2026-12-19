"""공개 허락 문 — 12/20 07:50 석스님 "올리기 전에 전략실 허락 받고 올려도 된다고 하면 올리는 걸로 해".
공개 코드(weekly.py release · release.py · core/tools/publish.py)가 부른다. 규칙 core/publish/README.md.

  allowed(root, app, key, sha=None) → (bool, 까닭)
켜진 앱은 gate.json on. 허락 = ok/<앱>-<판>.json 이 ok:true. 허락에 sha가 적혀 있으면 지금 판 지문과 같아야 한다(허락 뒤 고친 판은 다시 허락).
"""
import json
import os


def load(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def allowed(root, app, key, sha=None):
    g = load(os.path.join(root, 'core', 'publish', 'gate.json'))
    if not isinstance(g, dict):
        return False, '문 설정 core/publish/gate.json을 못 읽음 — 공개하지 않음'
    if app not in (g.get('on') or []):
        return True, '허락 문이 꺼진 앱'
    o = load(os.path.join(root, 'core', 'publish', 'ok', f'{app}-{key}.json'))
    if not isinstance(o, dict):
        return False, f'전략실 허락 없음(core/publish/ok/{app}-{key}.json)'
    if o.get('ok') is not True:
        return False, '전략실이 고칠 것을 남김: ' + str(o.get('note') or '')[:200]
    if o.get('sha') and sha and o['sha'] != sha:
        return False, '허락 뒤에 판이 바뀜 — 다시 허락을 받아야 함'
    return True, f"허락 {o.get('by') or ''} {o.get('at') or ''}".strip()
