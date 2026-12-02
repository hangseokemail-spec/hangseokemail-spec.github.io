"""토스 웹소켓 사전 확인 — 주문 O-hq-토스실시간 ① (2026-12-02 신호 수신기).

클라우드 세션은 developers.tossinvest.com 에 닿지 않아(프록시 막힘) 공식 문서를 서버가 대신 받는다.
  1) 문서: llms.txt 와 그 안의 링크 중 웹소켓·openapi 관련 쪽(최대 20쪽, 쪽당 2MB)을 받아
     원장 snap/toss/docs/ 에 그대로 두고, 웹소켓 낱말이 든 줄을 summary.json 에 모은다.
  2) 연결: 문서에서 찾은 wss 주소(없으면 알려진 wss://openapi-ws.tossinvest.com/ws/v1)로
     웹소켓 손잡기(HTTP Upgrade)만 해 본다 — 같은 access_token(Bearer)을 쓰는지, 응답 코드·첫 프레임.
     구독은 보내지 않는다(형식은 문서를 읽고 stream.py 에서). 토큰·비밀값은 어디에도 찍지 않는다.
쓰기: python3 ws_probe.py --ledger <원장> [--state /srv/seoks/state/toss]
"""
import argparse, base64, datetime as dt, json, os, re, socket, ssl, sys, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KST = ZoneInfo('Asia/Seoul')
UA = 'seoks-toss/1.0'
DOC_ROOT = 'https://developers.tossinvest.com'
KNOWN_WS = 'wss://openapi-ws.tossinvest.com/ws/v1'
KEYS = re.compile(r'websocket|웹소켓|wss://|subscribe|구독|ping|pong|연결 수|connection', re.I)


def fetch(url, cap=2_000_000):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.headers.get('Content-Type', ''), r.read(cap)


def safe_name(url):
    p = urllib.parse.urlparse(url)
    n = (p.netloc + p.path).strip('/').replace('/', '__') or 'index'
    return re.sub(r'[^A-Za-z0-9_.\-]', '_', n)[:120]


def get_docs(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    res = {'pages': [], 'lines': [], 'ws_urls': []}
    queue, seen = [DOC_ROOT + '/llms.txt', DOC_ROOT + '/llms-full.txt'], set()
    while queue and len(res['pages']) < 20:
        u = queue.pop(0)
        if u in seen:
            continue
        seen.add(u)
        try:
            st, ct, body = fetch(u)
        except Exception as e:  # noqa
            res['pages'].append({'url': u, 'err': type(e).__name__ + ' ' + str(e)[:120]})
            continue
        name = safe_name(u)
        open(os.path.join(out_dir, name), 'wb').write(body)
        text = body.decode('utf-8', 'replace')
        res['pages'].append({'url': u, 'status': st, 'type': ct, 'bytes': len(body), 'file': name})
        for ln in text.splitlines():
            if KEYS.search(ln) and len(res['lines']) < 400:
                res['lines'].append({'from': name, 'line': ln.strip()[:400]})
        res['ws_urls'] += [w for w in re.findall(r'wss://[^\s"\'<>)`]+', text) if w not in res['ws_urls']]
        # 웹소켓·openapi·시세 쪽 링크만 더 받는다
        for link in re.findall(r'https?://[^\s"\'<>)`]+', text):
            if 'tossinvest' in link and re.search(r'websocket|ws|openapi|swagger|spec|realtime|실시간|market-data|price', link, re.I):
                queue.append(link.rstrip('.,'))
    return res


def ws_handshake(url, token, wait=8):
    """손잡기만: 응답 줄·머리(쿠키 빼고), 101이면 첫 프레임 앞부분. 토큰은 결과에 넣지 않는다."""
    p = urllib.parse.urlparse(url)
    host, port = p.hostname, p.port or (443 if p.scheme == 'wss' else 80)
    path = (p.path or '/') + ('?' + p.query if p.query else '')
    out = {'url': url}
    key = base64.b64encode(os.urandom(16)).decode()
    raw = socket.create_connection((host, port), timeout=15)
    s = ssl.create_default_context().wrap_socket(raw, server_hostname=host) if p.scheme == 'wss' else raw
    try:
        req = (f'GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
               f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nUser-Agent: {UA}\r\n'
               + (f'Authorization: Bearer {token}\r\n' if token else '') + '\r\n')
        s.sendall(req.encode())
        s.settimeout(wait)
        buf = b''
        while b'\r\n\r\n' not in buf and len(buf) < 65536:
            c = s.recv(4096)
            if not c:
                break
            buf += c
        head, _, rest = buf.partition(b'\r\n\r\n')
        lines = head.decode('latin-1').split('\r\n')
        out['status_line'] = lines[0] if lines else ''
        out['headers'] = {k.strip(): v.strip()[:200] for k, _, v in (l.partition(':') for l in lines[1:])
                          if k.strip().lower() not in ('set-cookie', 'authorization')}
        if ' 101 ' in out['status_line']:
            try:
                while len(rest) < 2:
                    rest += s.recv(4096)
                ln = rest[1] & 0x7F
                hdr = 2 + (2 if ln == 126 else 8 if ln == 127 else 0)
                while len(rest) < hdr:
                    rest += s.recv(4096)
                n = ln if ln < 126 else int.from_bytes(rest[2:hdr], 'big')
                while len(rest) < hdr + min(n, 2000):
                    rest += s.recv(4096)
                out['first_frame'] = {'opcode': rest[0] & 0x0F, 'len': n,
                                      'text': rest[hdr:hdr + min(n, 2000)].decode('utf-8', 'replace')}
            except socket.timeout:
                out['first_frame'] = f'{wait}초 동안 서버가 먼저 보낸 프레임 없음(정상일 수 있음)'
        else:
            out['body'] = rest[:1500].decode('utf-8', 'replace')
    finally:
        s.close()
    if token:
        for k in list(out):
            if isinstance(out[k], str):
                out[k] = out[k].replace(token, '<토큰>')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--state', default=os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'state', 'toss'))
    a = ap.parse_args()
    now = dt.datetime.now(KST)
    base = os.path.join(a.ledger, 'snap', 'toss', 'docs')
    rep = {'asof_kst': now.isoformat(timespec='seconds'), 'order': 'O-hq-토스실시간'}
    try:
        rep['docs'] = get_docs(os.path.join(base, now.strftime('%Y-%m-%d')))
    except Exception as e:  # noqa
        rep['docs'] = {'err': type(e).__name__ + ' ' + str(e)[:200]}
    tok = None
    try:
        from toss import Toss
        t = Toss(a.state)
        tok = t._read_tok() or t._issue()
        rep['token'] = '있음(같은 토큰 파일 재사용)'
    except BaseException as e:  # noqa — SystemExit(비밀값 없음)도 기록만
        rep['token'] = '못 받음 ' + type(e).__name__ + ' ' + str(e)[:150]
    urls = list(dict.fromkeys((rep.get('docs') or {}).get('ws_urls', [])[:3] + [KNOWN_WS]))
    rep['ws'] = []
    for u in urls:
        for use_tok in ([True, False] if tok else [False]):
            try:
                r = ws_handshake(u, tok if use_tok else None)
            except Exception as e:  # noqa
                r = {'url': u, 'err': type(e).__name__ + ' ' + str(e)[:200]}
            r['with_token'] = use_tok
            rep['ws'].append(r)
            time.sleep(1)
    os.makedirs(base, exist_ok=True)
    json.dump(rep, open(os.path.join(base, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('문서', len((rep.get('docs') or {}).get('pages', [])), '쪽 · 웹소켓 줄', len((rep.get('docs') or {}).get('lines', [])),
          '· 손잡기', [(w.get('url'), w.get('with_token'), w.get('status_line') or w.get('err')) for w in rep['ws']])


if __name__ == '__main__':
    main()
