#!/usr/bin/env python3
"""공개 문 — 보고·허락·멈춤·내리기는 전략실(12/20 08:09 석스님 "공개전에 전략실에 보고 필수.. 전략실 허락 없이 올리는건 안됨.. 내리라는 판단도 전략실의 몫").
모든 공개 코드(weekly.py release · release.py · core/tools/publish.py · 레이더 다시 짓기 · 리서치 신호)가 공개 직전에 부른다. 규칙 core/publish/README.md.

  allowed(root, app, key, sha=None) → (bool, 까닭)   멈춤 → 내림 → 허락 순서로 본다. 허락은 by가 '전략실'로 시작하는 것만, 지문(sha)이 적혀 있으면 지금 판과 같아야.
  stopped(root, app, key=None)      → (bool, 까닭)   멈춤만(허락 문이 없는 앱용)
  sha_of(root, app, key)            → 잠근 판 지문(석코노미 = 대기판 지문, 브리프 = 잠근 파일 지문)
  log(root, app, key, what, why='')                   core/publish/log.jsonl 한 줄
  tell(root, name, text)                              텔레그램 한 줄(core/notify/out — 서버 notify-relay가 보냄, 같은 이름은 한 번만)
  python3 core/publish/gate.py stopped <앱> [판]      끝 코드 3 = 멈춤, 0 = 아님
앱 코드는 ok·stop·down을 쓰거나 지우지 않는다(읽기만).
"""
import datetime as dt
import hashlib
import json
import os
import sys

KST = dt.timezone(dt.timedelta(hours=9))
BAD = object()


def load(p):
    """없으면 None, 깨졌으면 BAD — 깨진 멈춤·허락 파일을 '없음'으로 보지 않는다."""
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return BAD


def flag(root, kind, name, field):
    o = load(os.path.join(root, 'core', 'publish', kind, name + '.json'))
    if o is None:
        return False, ''
    if o is BAD or not isinstance(o, dict):
        return True, f'{kind}/{name}.json을 못 읽음 — 멈춘 것으로 봄'
    return o.get(field, True) is not False, str(o.get('why') or '')[:200]


def stopped(root, app, key=None):
    for n in [app] + ([f'{app}-{key}'] if key else []):
        yes, why = flag(root, 'stop', n, 'stop')
        if yes:
            return True, f'멈춤(전략실) stop/{n}.json {why}'.strip()
    return False, ''


def downed(root, app, key):
    yes, why = flag(root, 'down', f'{app}-{key}', 'down')
    return yes, f'내린 판(전략실) {why}'.strip() if yes else ''


def sha_of(root, app, key):
    p = os.path.join(root, 'core', app, 'locked', f'{key}.json')
    o = load(p)
    if not isinstance(o, dict):
        return None
    s = (o.get('checks') or {}).get('hold_sha') if app == 'seokonomy' else None
    if s:
        return s
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def allowed(root, app, key, sha=None):
    for f in (stopped, downed):
        yes, why = f(root, app, key)
        if yes:
            return False, why
    g = load(os.path.join(root, 'core', 'publish', 'gate.json'))
    if not isinstance(g, dict):
        return False, '문 설정 core/publish/gate.json을 못 읽음 — 공개하지 않음'
    if app not in (g.get('on') or []):
        return True, '허락 문이 꺼진 앱'
    o = load(os.path.join(root, 'core', 'publish', 'ok', f'{app}-{key}.json'))
    if not isinstance(o, dict):
        return False, f'전략실 허락 없음(core/publish/ok/{app}-{key}.json)'
    if not str(o.get('by') or '').startswith('전략실'):
        return False, f"전략실이 쓴 허락이 아님(by {o.get('by')!r}) — 무시"
    if o.get('ok') is not True:
        return False, '전략실 보류: ' + str(o.get('note') or '')[:200]
    if o.get('sha') and o['sha'] != (sha or sha_of(root, app, key)):
        return False, '허락 뒤에 판이 바뀜 — 다시 요청해야 함'
    return True, f"허락 {o.get('by') or ''} {o.get('at') or ''}".strip()


def log(root, app, key, what, why=''):
    with open(os.path.join(root, 'core', 'publish', 'log.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'app': app, 'key': key, 'what': what, **({'why': why[:200]} if why else {})}, ensure_ascii=False) + '\n')


def tell(root, name, text):
    d = os.path.join(root, 'core', 'notify', 'out')
    p = os.path.join(d, f'{name}.md')
    if os.path.exists(p):
        return False
    os.makedirs(d, exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text.strip() + '\n')
    return True


if __name__ == '__main__':
    if sys.argv[1:2] == ['stopped'] and len(sys.argv) > 2:
        yes, why = stopped(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')), *sys.argv[2:4])
        print(why or '멈춤 없음')
        sys.exit(3 if yes else 0)
    print(__doc__)
    sys.exit(2)
