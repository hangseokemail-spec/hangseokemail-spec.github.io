#!/usr/bin/env python3
"""한 번 받은 응답을 잠깐 함께 쓰는 자리 (2026-12-29 석스님 "같은걸 다른 곳에서 2번 모으게 하지마").

여러 작업이 같은 주소를 부를 때 먼저 받은 쪽의 원문을 서버에 두고, 뒤에 오는 쪽은 그것을 읽는다.
  body = once.fetch(url, lambda: 직접_받기(url), max_age=600)   # bytes
서버 밖이거나 저장이 안 되면 그냥 직접 받는다. 키가 든 주소는 저장하지 않는다.
어느 자료를 누가 맡는지는 core/data/owners.json, 겹침 검사는 core/tools/dup_check.py.
"""
import gzip
import hashlib
import os
import re
import time

KEEP = 26 * 3600
SECRET = re.compile(r'[?&][^=&]*(key|token|secret|auth|sig)[^=&]*=', re.I)
_used = []


def root():
    base = os.environ.get('SEOKS_DATA_DIR') or (os.path.join(os.environ['RUNNER_ROOT'], 'data') if os.environ.get('RUNNER_ROOT') else None)
    return os.path.join(base, 'once') if base else None


def _path(url):
    r = root()
    return os.path.join(r, hashlib.sha256(url.encode()).hexdigest()[:32] + '.gz') if r and not SECRET.search(url) else None


def _prune(d):
    """하루 지난 원문을 지운다(한 시간에 한 번)."""
    mark = os.path.join(d, '.pruned')
    now = time.time()
    if os.path.exists(mark) and now - os.path.getmtime(mark) < 3600:
        return
    with open(mark, 'w'):
        pass
    for f in os.listdir(d):
        p = os.path.join(d, f)
        if f != '.pruned' and now - os.path.getmtime(p) > KEEP:
            os.remove(p)


def fetch(url, getter, max_age):
    """max_age초 안에 누가 받은 원문이 있으면 그것을, 없으면 getter()로 받아 두고 돌려준다."""
    p = _path(url)
    if p:
        try:
            at = os.path.getmtime(p)
            if 0 <= time.time() - at <= max_age:
                with gzip.open(p, 'rb') as f:
                    body = f.read()
                _used.append(at)
                return body
        except (OSError, EOFError):
            pass
    at = time.time()
    body = getter()
    _used.append(at)
    if p:
        _save(p, body, at)
    return body


def put(url, body):
    """목록으로 한꺼번에 받은 것을 낱개 주소로도 찾을 수 있게 둔다. 시각은 방금 쓴 원문의 받은 시각."""
    p, at = _path(url), _used[-1] if _used else time.time()
    if p:
        _save(p, body, at)


def _save(p, body, at):
    tmp = f'{p}.{os.getpid()}.tmp'
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with gzip.open(tmp, 'wb', compresslevel=5) as f:
            f.write(body)
        os.utime(tmp, (at, at))
        os.replace(tmp, p)
        _prune(os.path.dirname(p))
    except OSError:
        pass


def oldest():
    """이 실행에서 쓴 원문 가운데 가장 먼저 받은 시각(초)."""
    return min(_used) if _used else None
