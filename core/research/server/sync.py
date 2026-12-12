#!/usr/bin/env python3
"""하루 1장 글로벌 리서치 — 비공개 장부 research/www → 서버 /srv/seoks/www/research 복사(2026-12-12 hq).

서버 실행기 작업 research-sync가 seoks-ledger 폴더에서 부른다:
  python3 -I "$RUNNER_HUB/core/research/server/sync.py" --src research/www --dst /srv/seoks/www/research
- 받는 폴더가 없으면(설치 전) '설치 전'만 찍고 0으로 끝난다.
- 바뀐 파일만 임시 파일 → 이름 바꾸기로 넣고(보는 중 깨진 파일이 안 보이게), 원본에 없는 파일은 지운다.
- 파일 640·폴더 2750(그룹은 setgid 폴더를 따라 caddy) — Caddy만 읽는다.
표준 라이브러리만 쓴다.
"""
import argparse
import hashlib
import os
import sys


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    a = ap.parse_args()
    src, dst = os.path.abspath(a.src), os.path.abspath(a.dst)
    if not os.path.isdir(dst):
        print(f"설치 전 — {dst} 없음(core/research/server/install.sh)")
        return 0
    if not os.path.isfile(os.path.join(src, "index.html")):
        print(f"원본 없음: {src}/index.html", file=sys.stderr)
        return 1
    os.umask(0o027)
    want, put, same = set(), 0, 0
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        rel = os.path.relpath(root, src)
        troot = dst if rel == "." else os.path.join(dst, rel)
        if not os.path.isdir(troot):
            os.makedirs(troot)
            os.chmod(troot, 0o2750)
        if rel != ".":
            want.add(rel)
        for fn in files:
            if fn.startswith("."):
                continue
            s = os.path.join(root, fn)
            t = os.path.join(troot, fn)
            want.add(os.path.normpath(os.path.join(rel, fn)))
            if os.path.isfile(t) and digest(s) == digest(t):
                same += 1
                continue
            tmp = t + ".part"
            with open(s, "rb") as f, open(tmp, "wb") as g:
                g.write(f.read())
            os.chmod(tmp, 0o640)
            os.replace(tmp, t)
            put += 1
    gone = 0
    for root, dirs, files in os.walk(dst, topdown=False):
        rel = os.path.relpath(root, dst)
        for fn in files:
            r = os.path.normpath(os.path.join(rel, fn))
            if r not in want:
                os.remove(os.path.join(root, fn))
                gone += 1
        if rel != "." and rel not in want and not os.listdir(root):
            os.rmdir(root)
    print(f"research-sync: 새로 {put} · 그대로 {same} · 지움 {gone}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
