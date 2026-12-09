#!/usr/bin/env python3
"""레이더 해석 API(127.0.0.1:8830 ↔ Caddy radar.3-34-169-45.sslip.io)가 어디서 끊겼는지 본다 — 읽기만, 아무것도 고치지 않는다(B 12/10, 525 오류).

  python3 core/radar/server/probe.py --out core/ops/radar_api_probe.json
"""
import argparse
import datetime as dt
import json
import socket
import ssl
import subprocess
import urllib.error
import urllib.request

HOST = 'radar.3-34-169-45.sslip.io'
OK = 'picker-api.3-34-169-45.sslip.io'


def http(u):
    try:
        with urllib.request.urlopen(u, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # noqa: BLE001
        return f'{type(e).__name__}: {e}'[:160]


def tls(host):
    """이 서버 Caddy(127.0.0.1:443)에 그 이름으로 손을 내밀어 인증서가 나오는지."""
    try:
        c = ssl.create_default_context()
        with socket.create_connection(('127.0.0.1', 443), 10) as s, c.wrap_socket(s, server_hostname=host) as t:
            x = t.getpeercert()
            return {'ok': True, 'notAfter': x.get('notAfter'), 'issuer': str(x.get('issuer'))[:120]}
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'err': f'{type(e).__name__}: {e}'[:200]}


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True, timeout=20)
    return (r.stdout or r.stderr).strip()[:300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='core/ops/radar_api_probe.json')
    a = ap.parse_args()
    try:
        cf = open('/etc/caddy/Caddyfile', encoding='utf-8').read()
        block = {'readable': True, 'radar_block': any(x.strip().startswith(HOST) for x in cf.splitlines()),
                 'hosts': sum(x.rstrip().endswith('{') and not x[:1].isspace() and '.' in x for x in cf.splitlines())}
    except OSError as e:
        block = {'readable': False, 'err': type(e).__name__}
    out = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'),
           'local_health': http('http://127.0.0.1:8830/api/radar/health'), 'tls_radar': tls(HOST), 'tls_picker': tls(OK), 'caddyfile': block,
           'units': {u: sh('systemctl', 'is-active', u) for u in ('caddy', 'seoks-radar-api', 'seoks-radar-key.path')},
           'caddyfile_mtime': sh('stat', '-c', '%y', '/etc/caddy/Caddyfile'), 'backups': sh('sh', '-c', 'ls -t /etc/caddy | head -8')}
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    main()
