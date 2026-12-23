#!/usr/bin/env python3
"""선점(claim) — 같은 일을 두 세션이 겹쳐 돌지 않게 (O-hq-군살빼기 ③, 2026-12-03).

  python3 core/tools/claim.py take <작업키> --by "<누가>" [--ttl 60]   # 0 = 내 차례(선점 푸시함), 1 = 남이 잡고 있음(건너뜀), 5 = 푸시 실패(남이 잡은 것 아님 — 다시 take)
  python3 core/tools/claim.py release <작업키> --by "<누가>" [--force]
  python3 core/tools/claim.py mine <작업키> --by "<누가>"                 # 일하는 도중: 0 = 아직 내 것, 3 = 남이 이어받음(멈춤), 4 = 비었음
  python3 core/tools/claim.py check <작업키>                           # 0 = 비었음(또는 만료), 1 = 잡혀 있음
  python3 core/tools/claim.py list

- 선점 파일: 허브 core/claims/<작업키>.json — {"key","by","at","until"}(KST). 먼저 푸시한 세션만 진행한다.
- ttl(기본 60분)이 지나면 만료 — 다른 세션이 가져갈 수 있다(죽은 세션이 잡고 있어도 막히지 않게).
- 작업키 예: order-O-hq-군살빼기 · signal-<편지 파일 이름> · paper-evening-2026-12-03 · bridge-brief-2026-12-04
  (주문은 order-<번호>, 편지는 signal-<파일 이름>, 정해진 매일 일은 <앱>-<일>-<날짜>)
- 허브 저장소 뿌리(core/ 위)에서 돈다. 커밋 신원은 hangseokemail-spec. 푸시가 밀리면 원격을 다시 보고,
  남이 먼저 잡았으면 1로 끝낸다.
- 올리는 것은 선점 파일뿐이다(12/24). 커밋을 원격 main 바로 위에 따로 지어 올리므로, 작업 갈래에서 돌려도
  그 갈래의 커밋·고치던 파일은 올라가지도 바뀌지도 않는다. 예전에는 HEAD를 통째로 main에 올려
  승인 전 커밋이 딸려 들어갔다. 내 커밋이 없는 폴더와 main 갈래는 예전처럼 원격 최신을 받아 둔다.
- --no-git: 파일만 쓰고 커밋·푸시하지 않음(시험용).
"""
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR = os.path.join(HUB, "core", "claims")
IDENT = ["-c", "user.name=hangseokemail-spec", "-c", "user.email=hangseokemail-spec@users.noreply.github.com"]


def now():
    return dt.datetime.now(KST)


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


def flag(args, name):
    if name in args:
        args.remove(name)
        return True
    return False


def git(*a, check=True, env=None, stdin=None):
    r = subprocess.run(["git", *a], cwd=HUB, capture_output=True, text=True, input=stdin, env=dict(os.environ, **env) if env else None)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()[:300]}")
    return r


def safe_key(k):
    k = re.sub(r"[\\/:*?\"<>|\s]+", "-", k.strip())
    k = re.sub(r"(?i)\.md$", "", k)   # 일감 키는 파일 이름에서 .md를 뺀다(12/8 — '…md'와 '…'로 두 B 세션이 같은 일감을 잡은 일)
    if not k:
        raise SystemExit("작업키가 비었다")
    return k[:120]


def path(k):
    return os.path.join(DIR, safe_key(k) + ".json")


def rel(k):
    return "core/claims/" + os.path.basename(path(k))


def load(k, text=None):
    try:
        return json.loads(text) if text is not None else json.load(open(path(k), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def alive(c):
    if not c:
        return False
    try:
        return dt.datetime.fromisoformat(c["until"]) > now()
    except (KeyError, ValueError):
        return False


def fetch():
    git("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", check=False)


def seen_claim(k):
    """지금 받아 둔 원격 main의 선점. 옛 '.md' 붙은 이름도 본다."""
    found = [load(k, r.stdout) for name in (rel(k), rel(k)[:-5] + ".md.json")
             if (r := git("show", f"origin/main:{name}", check=False)).returncode == 0]
    return next((c for c in found if alive(c)), found[0] if found else None)


def remote_claim(k):
    fetch()
    return seen_claim(k)


def sync():
    """이 폴더에 원격 main을 받는다. 내 커밋이 있는 작업 갈래는 건드리지 않는다(리베이스하면 갈래가 다시 써진다)."""
    if git("rev-list", "--count", "origin/main..HEAD", check=False).stdout.strip() == "0":
        git("merge", "-q", "--ff-only", "origin/main", check=False)
    elif git("symbolic-ref", "-q", "--short", "HEAD", check=False).stdout.strip() == "main":
        if git("pull", "-q", "--rebase", "origin", "main", check=False).returncode:
            git("rebase", "--abort", check=False)


def dead_claims(k, days=2, most=50):
    """만료된 지 이틀 넘은 남은 선점 파일. 내 선점과 같은 커밋에서 치운다(12/22 — 310개 중 303개가 죽은 선점)."""
    r = subprocess.run(["git", "archive", "--format=tar", "origin/main", "core/claims"], cwd=HUB, capture_output=True)
    if r.returncode:
        return []
    out = []
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
        for m in sorted(t.getmembers(), key=lambda m: m.name):
            if len(out) >= most or not m.isfile() or not m.name.endswith(".json") or m.name == rel(k):
                continue
            try:
                if dt.datetime.fromisoformat(json.loads(t.extractfile(m).read())["until"]) > now() - dt.timedelta(days=days):
                    continue
            except (ValueError, KeyError, TypeError):
                continue
            out.append(m.name)
    return out


def push_on_main(msg, put=None, drop=()):
    """원격 main 바로 위에 put(경로→글)과 drop(지울 경로)만 담은 커밋을 지어 올린다. HEAD·스테이징·작업 파일은 쓰지 않는다."""
    with tempfile.TemporaryDirectory() as d:
        env = {"GIT_INDEX_FILE": os.path.join(d, "index")}
        git("read-tree", "origin/main", env=env)
        for name, text in (put or {}).items():
            blob = git("hash-object", "-w", "--stdin", stdin=text).stdout.strip()
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{name}", env=env)
        if drop:
            git("update-index", "--force-remove", "--", *drop, env=env)
        tree = git("write-tree", env=env).stdout.strip()
    c = git(*IDENT, "commit-tree", tree, "-p", "origin/main", "-m", msg).stdout.strip()
    return git("push", "-q", "origin", f"{c}:refs/heads/main", check=False).returncode == 0


def take(k, me, ttl, nogit):
    if nogit:
        c = load(k)
    else:
        c = remote_claim(k)
        sync()
    if alive(c) and c.get("by") != me:
        print(f"잡혀 있음: {c.get('by')} · {c.get('at')} ~ {c.get('until')}")
        return 1
    t = now()
    rec = {"key": safe_key(k), "by": me, "at": t.isoformat(timespec="minutes"),
           "until": (t + dt.timedelta(minutes=ttl)).isoformat(timespec="minutes")}
    text = json.dumps(rec, ensure_ascii=False, indent=1)
    if nogit:
        os.makedirs(DIR, exist_ok=True)
        with open(path(k), "w", encoding="utf-8") as f:
            f.write(text)
        print("선점(파일만):", json.dumps(rec, ensure_ascii=False))
        return 0
    for _ in range(5):
        if push_on_main(f"선점: {rec['key']} ({me})", {rel(k): text}, dead_claims(k)):
            sync()
            print("선점:", json.dumps(rec, ensure_ascii=False))
            return 0
        rc = remote_claim(k)
        if alive(rc) and rc.get("by") != me:
            print(f"잡혀 있음(먼저 푸시한 세션): {rc.get('by')}")
            return 1
    print("푸시 실패(남의 선점 아님) — 다시 take")   # '잡혀 있음'으로 답하면 일감이 조용히 건너뛰어진다(12/22)
    return 5


def release(k, me, force, nogit):
    if nogit:
        c = load(k)
    else:
        c = remote_claim(k)
        sync()
    for _ in range(5):
        if not c:
            print("선점 없음")
            return 0
        if c.get("by") != me and not force and alive(c):
            print(f"남의 선점이라 풀지 않음: {c.get('by')}")
            return 1
        if nogit:
            os.remove(path(k))
            print("풀림(파일만)")
            return 0
        if push_on_main(f"선점 풀기: {safe_key(k)} ({me})", drop=[rel(k)]):
            sync()
            print("풀림")
            return 0
        c = remote_claim(k)
    print("풀기 푸시 실패 — ttl이 지나면 저절로 만료")
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    me = opt(args, "--by", os.environ.get("CLAIM_BY", "이름 없는 세션"))
    ttl = int(opt(args, "--ttl", "60"))
    force = flag(args, "--force")
    nogit = flag(args, "--no-git")
    if cmd == "list":
        if os.path.isdir(DIR):
            for f in sorted(os.listdir(DIR)):
                if f.endswith(".json"):
                    c = load(f[:-5])
                    print(("살아 있음 " if alive(c) else "만료 ") + json.dumps(c, ensure_ascii=False))
        return 0
    if not args:
        print("작업키가 필요하다", file=sys.stderr)
        return 2
    k = args[0]
    if cmd == "take":
        return take(k, me, ttl, nogit)
    if cmd == "release":
        return release(k, me, force, nogit)
    if cmd == "mine":   # 12/13 B 대화 — 일하는 도중 '아직 내 일인가' 확인(원격 기준). 0 내 것 · 3 남이 이어받음 · 4 비었음/만료
        c = remote_claim(k) or load(k)
        if alive(c) and c.get("by") == me:
            print(f"내 것: ~ {c.get('until')}")
            return 0
        if alive(c):
            print(f"남이 이어받음: {c.get('by')} ~ {c.get('until')} — 여기서 멈추고 한 것만 푸시")
            return 3
        print("비었음(만료) — 다시 take 하거나 멈춤")
        return 4
    if cmd == "check":
        c = load(k)
        if not alive(c):   # 작업 갈래의 사본은 묵을 수 있어 원격도 본다
            c = remote_claim(k)
        if alive(c):
            print(f"잡혀 있음: {c.get('by')} ~ {c.get('until')}")
            return 1
        print("비었음")
        return 0
    print("모르는 명령:", cmd, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
