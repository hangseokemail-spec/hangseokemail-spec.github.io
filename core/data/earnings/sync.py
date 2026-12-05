#!/usr/bin/env python3
"""어닝콜 녹취 서버 → 드라이브 복사 + 원문 없는 목록만 허브로 (서버 작업 earnings-sync, 토큰 0).

규칙 원본: core/data/earnings/README.md (2026-12-05 석스님 지시).
- 서버 /srv/seoks/data/earnings 를 드라이브 'AI/원장 보관/어닝콜' 로 rclone copy(지우지 않음).
- _ops/targets.json·index.json·routes.jsonl·checks.jsonl 을 허브 core/data/earnings/ 로 — 긴 글 칸은 잘라 원문이 공개되지 않게.
- 바뀐 게 없으면 아무 파일도 고치지 않는다(빈 커밋 없음).

  python3 core/data/earnings/sync.py [--root /srv/seoks/data/earnings] [--out core/data/earnings]
"""
import argparse, hashlib, json, os, shutil, subprocess

DRIVE_PATH = 'AI/원장 보관/어닝콜'
TEXT_KEYS = {'text', 'body', 'content', 'transcript', 'raw', 'speech'}
MAXLEN = 300


def remote():
    if not shutil.which('rclone'):
        return None, 'rclone 없음'
    try:
        rs = subprocess.run(['rclone', 'listremotes'], capture_output=True, text=True, timeout=30).stdout.split()
    except Exception as e:
        return None, f'listremotes 실패 {type(e).__name__}'
    return ('seoks-drive:', '') if 'seoks-drive:' in rs else (None, 'seoks-drive: 원격 없음')


def clean(x):
    """원문이 섞여 들어와도 공개 허브엔 짧은 칸만 남긴다."""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k.lower() not in TEXT_KEYS}
    if isinstance(x, list):
        return [clean(v) for v in x]
    if isinstance(x, str) and len(x) > MAXLEN:
        return x[:MAXLEN] + '…'
    return x


def write_if_changed(path, text):
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
    if old == text:
        return False
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.environ.get('EARN_ROOT', '/srv/seoks/data/earnings'))
    ap.add_argument('--out', default='core/data/earnings')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.root, '_ops'), exist_ok=True)
    try:
        os.chmod(a.root, 0o2775); os.chmod(os.path.join(a.root, '_ops'), 0o2775)
    except OSError:
        pass

    # 1) 드라이브로 복사(지우기 없음)
    rm, why = remote()
    drive = why or 'ok'
    if rm:
        r = subprocess.run(['rclone', 'copy', a.root, rm + DRIVE_PATH, '--exclude', '*.tmp', '--exclude', '.*',
                            '--transfers', '2', '--low-level-retries', '5', '-q'],
                           capture_output=True, text=True, timeout=1500)
        drive = 'ok' if r.returncode == 0 else ('rclone 실패 ' + (r.stderr or '')[-200:])

    # 2) 원문 없는 목록만 허브로
    os.makedirs(a.out, exist_ok=True)
    changed, counts = [], {}
    for name in ('targets.json', 'index.json'):
        p = os.path.join(a.root, '_ops', name)
        if not os.path.exists(p):
            continue
        try:
            d = clean(json.load(open(p, encoding='utf-8')))
        except Exception as e:
            counts[name] = f'읽기 실패 {type(e).__name__}'
            continue
        counts[name] = len(d.get('items', d) if isinstance(d, dict) else d)
        if write_if_changed(os.path.join(a.out, name), json.dumps(d, ensure_ascii=False, indent=1) + '\n'):
            changed.append(name)
    for jl in ('routes.jsonl', 'checks.jsonl'):
        p = os.path.join(a.root, '_ops', jl)
        if not os.path.exists(p):
            continue
        rows = []
        for line in open(p, encoding='utf-8', errors='replace').read().splitlines()[-3000:]:
            try:
                rows.append(json.dumps(clean(json.loads(line)), ensure_ascii=False))
            except Exception:
                continue
        counts[jl] = len(rows)
        if write_if_changed(os.path.join(a.out, jl), '\n'.join(rows) + ('\n' if rows else '')):
            changed.append(jl)
    files = sum(1 for _, _, fs in os.walk(a.root) for f in fs if f.endswith('.md'))
    st = {'files_md': files, 'lists': counts, 'drive': drive}
    sig = hashlib.md5(json.dumps(st, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    sig_changed = write_if_changed(os.path.join(a.out, '.sig'), sig)
    if changed or sig_changed:
        import datetime as dt
        st['at'] = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes')
        write_if_changed(os.path.join(a.out, 'status.json'), json.dumps(st, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({'changed': changed, **st}, ensure_ascii=False))


if __name__ == '__main__':
    main()
