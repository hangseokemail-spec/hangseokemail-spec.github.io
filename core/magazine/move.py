#!/usr/bin/env python3
"""소재함 잡지 탭(서버 폴더)과 비공개 장부 사이를 옮기기만 한다. AI를 부르지 않는다.
  python3 move.py <서버 폴더 /var/lib/soje-magazine> <장부 폴더> [todo]
글감: 서버 out/items.json, out/files/ 에서 장부 magazine/in/ 으로. 답: 장부 magazine/out/<id>.json 에서 서버 in/<id>.json 으로.
보낸 답의 지문은 magazine/sent.json에 적어 같은 답을 두 번 보내지 않는다. 서버가 받은 기록은 magazine/received.json에 둔다."""
import hashlib, json, os, re, sys


def read(p):
    try:
        with open(p, 'rb') as f:
            return f.read()
    except FileNotFoundError:
        return None


def put(p, b, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = os.path.join(os.path.dirname(p), '.' + os.path.basename(p) + '.tmp')
    with open(t, 'wb') as f:
        f.write(b)
    os.chmod(t, mode)
    os.replace(t, p)


def main(srv, led, todo=False):
    if not os.path.isdir(srv):          # 잡지 탭이 아직 안 올라감
        return 0
    mag, jobs = os.path.join(led, 'magazine'), []
    files = os.path.join(srv, 'out/files')
    names = sorted(os.listdir(files)) if os.path.isdir(files) else []
    pairs = [(os.path.join(files, n), os.path.join(mag, 'in/files', n)) for n in names
             if not n.startswith('.') and os.path.isfile(os.path.join(files, n)) and not os.path.islink(os.path.join(files, n))]
    # 사진을 먼저, 글감 목록을 나중에
    for a, b in pairs + [(os.path.join(srv, 'out/items.json'), os.path.join(mag, 'in/items.json')), (os.path.join(srv, 'out/received.json'), os.path.join(mag, 'received.json'))]:
        x = read(a)
        if x is not None and x != read(b):
            if a.endswith('.json'):
                json.loads(x)
            jobs.append((b, x))
    sp = os.path.join(mag, 'sent.json')
    sent, new = json.loads(read(sp) or b'{}'), {}
    out = os.path.join(mag, 'out')
    for n in sorted(os.listdir(out)) if os.path.isdir(out) else []:
        if re.fullmatch(r'[A-Za-z0-9_-]{1,64}\.json', n):      # <id>.fail.json은 보내지 않는다
            x = read(os.path.join(out, n))
            h = hashlib.sha256(x).hexdigest()[:16]
            if sent.get(n[:-5]) != h:
                jobs.append((os.path.join(srv, 'in', n), x))
                new[n[:-5]] = h
    if todo:
        return 1 if jobs else 0
    for p, x in jobs:
        put(p, x, 0o640 if p.startswith(os.path.join(srv, '')) else 0o644)   # 답은 소재함 그룹만 읽는다
    if new:
        put(sp, json.dumps(sent | new, ensure_ascii=False, indent=1, sort_keys=True).encode())
    print('옮김', len(jobs), '개, 그 가운데 답', len(new), '개')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2], 'todo' in sys.argv[3:]))
