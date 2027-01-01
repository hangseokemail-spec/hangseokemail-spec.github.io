#!/usr/bin/env python3
"""선점(claim) — 같은 일을 두 세션이 겹쳐 돌지 않게 (O-hq-군살빼기 ③, 2026-12-03).

  python3 core/tools/claim.py take <작업키> --by "<누가>" [--ttl 60]   # 0 = 내 차례(선점 푸시함), 1 = 남이 잡고 있음(건너뜀), 5 = 푸시 실패(남이 잡은 것 아님 — 다시 take)
                                                                        # 6 = 작업 갈래에서 돌림(main에 없는 커밋이 함께 올라가므로 멈춤 — main만 받은 깨끗한 사본에서 다시)
                                                                        # 끝냈는데 PR로만 올렸으면 같은 이름 뒤에 ' · 끝남, 허브 PR #번호'를 붙여 한 번 더 take — 서버가 다시 깨우거나 유료 API로 다시 하지 않음
  python3 core/tools/claim.py release <작업키> --by "<누가>" [--force]
  python3 core/tools/claim.py mine <작업키> --by "<누가>"                 # 일하는 도중: 0 = 아직 내 것, 3 = 남이 이어받음(멈춤), 4 = 비었음
  python3 core/tools/claim.py check <작업키>                           # 0 = 비었음(또는 만료), 1 = 잡혀 있음
  python3 core/tools/claim.py list

- 선점 파일: 허브 core/claims/<작업키>.json — {"key","by","at","until"}(KST). 먼저 푸시한 세션만 진행한다.
- ttl(기본 60분)이 지나면 만료 — 다른 세션이 가져갈 수 있다(죽은 세션이 잡고 있어도 막히지 않게).
- 작업키 예: order-O-hq-군살빼기 · signal-<편지 파일 이름> · paper-evening-2026-12-03 · bridge-brief-2026-12-04
  (주문은 order-<번호>, 편지는 signal-<파일 이름>, 정해진 매일 일은 <앱>-<일>-<날짜>)
- 허브 저장소 뿌리(core/ 위)에서 돈다. 커밋 신원은 hangseokemail-spec. 푸시가 밀리면 원격을 다시 보고,
  남이 먼저 잡았으면 내 선점 커밋만 되돌리고 1로 끝낸다(다른 바뀐 파일은 건드리지 않음).
- --no-git: 파일만 쓰고 커밋·푸시하지 않음(시험용).
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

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


def git(*a, check=True):
    r = subprocess.run(["git", *a], cwd=HUB, capture_output=True, text=True)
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
    return os.path.relpath(path(k), HUB)


def load(k, text=None):
    try:
        return json.loads(text) if text is not None else json.load(open(path(k), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def same(by, me):
    """같은 세션인가. 끝낸 세션은 이름 끝에 ' · 끝남, 허브 PR #번호'를 붙여 다시 take 한다(1/1). 서버는 이 표시를 보고 다시 깨우지 않는다."""
    return str(by or "").split(" · 끝남")[0] == str(me or "").split(" · 끝남")[0]


def alive(c):
    if not c:
        return False
    try:
        return dt.datetime.fromisoformat(c["until"]) > now()
    except (KeyError, ValueError):
        return False


def remote_claim(k):
    git("fetch", "-q", "origin", "main", check=False)
    r = git("show", f"origin/main:{rel(k)}", check=False)
    return load(k, r.stdout) if r.returncode == 0 else None


def push_with_retry(msg_paths, k, me):
    for _ in range(3):
        if git("push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            return True
        rc = remote_claim(k)
        if rc and alive(rc) and not same(rc.get("by"), me):
            return False
        if git("pull", "-q", "--rebase", "origin", "main", check=False).returncode:
            git("rebase", "--abort", check=False)
            return False
    return False


def sweep(k, days=2, most=50):
    """만료된 지 이틀 넘은 남은 선점 파일을 내 선점과 같은 커밋에서 치운다(12/22 — 310개 중 303개가 죽은 선점)."""
    out = []
    for f in sorted(os.listdir(DIR)):
        p = os.path.join(DIR, f)
        if len(out) >= most or not f.endswith(".json") or p == path(k):
            continue
        try:
            if dt.datetime.fromisoformat(json.load(open(p, encoding="utf-8"))["until"]) > now() - dt.timedelta(days=days):
                continue
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if git("rm", "-q", "--", os.path.relpath(p, HUB), check=False).returncode == 0:
            out.append(os.path.relpath(p, HUB))
    return out


def side_branch():
    """main이 아닌 갈래에 main에 없는 커밋이 있으면 멈춘다 — 선점은 HEAD를 main으로 올리므로 그 커밋까지 함께 올라간다
    (12/24 검토 전인 코드가 이렇게 main에 올라감). main이나 origin/main을 따라가는 갈래는 원래 main에 올리는 자리라 그대로 둔다."""
    if git("symbolic-ref", "-q", "--short", "HEAD", check=False).stdout.strip() == "main":
        return False
    if git("rev-parse", "--abbrev-ref", "@{u}", check=False).stdout.strip() == "origin/main":
        return False
    git("fetch", "-q", "origin", "main", check=False)
    n = git("rev-list", "--count", "origin/main..HEAD", check=False).stdout.strip()
    if n in ("", "0"):
        return False
    print(f"멈춤: 이 갈래에 main에 없는 커밋이 {n}개 있어 선점과 함께 main에 올라간다. main만 받은 깨끗한 사본에서 다시:\n"
          "  git worktree add --detach /tmp/claim origin/main && cd /tmp/claim && python3 core/tools/claim.py …")
    return True


DAILY = re.compile(r"^b-\d{8}-\d{4}-A한도-")
DAILY_TTL = 90


def cap_ttl(k, ttl):
    """매일 도는 몫(A한도 일감)은 선점을 90분으로 자른다 — 12/25 그록 일감에 23시간이 걸려
    끊긴 회차인지 하는 중인지 아무도 알 수 없었다. 살아 있는 세션은 30분마다 같은 이름으로 다시 불러 늘린다."""
    if DAILY.match(safe_key(k)) and ttl > DAILY_TTL:
        print(f"선점 시간을 {ttl}분에서 {DAILY_TTL}분으로 줄임(매일 도는 몫) — 더 걸리면 30분마다 다시 take")
        return DAILY_TTL
    return ttl


def take(k, me, ttl, nogit):
    ttl = cap_ttl(k, ttl)
    if not nogit:
        if side_branch():
            return 6
        git("pull", "-q", "--rebase", "origin", "main", check=False)
    c = load(k)
    legacy = os.path.join(DIR, safe_key(k) + ".md.json")   # 옛 '.md' 붙은 선점도 본다
    if not alive(c) and os.path.exists(legacy):
        c = load(k, open(legacy, encoding="utf-8").read())
    if alive(c) and not same(c.get("by"), me):
        print(f"잡혀 있음: {c.get('by')} · {c.get('at')} ~ {c.get('until')}")
        return 1
    t = now()
    rec = {"key": safe_key(k), "by": me, "at": t.isoformat(timespec="minutes"),
           "until": (t + dt.timedelta(minutes=ttl)).isoformat(timespec="minutes")}
    os.makedirs(DIR, exist_ok=True)
    json.dump(rec, open(path(k), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if nogit:
        print("선점(파일만):", json.dumps(rec, ensure_ascii=False))
        return 0
    git("add", rel(k))
    dead = sweep(k)
    git(*IDENT, "commit", "-q", "-m", f"선점: {rec['key']} ({me})", "--", rel(k), *dead)
    if push_with_retry(None, k, me):
        print("선점:", json.dumps(rec, ensure_ascii=False))
        return 0
    # 남이 먼저 잡음 — 내 선점 커밋만 되돌린다(다른 파일·커밋은 그대로)
    head_msg = git("log", "-1", "--format=%s").stdout.strip()
    if head_msg.startswith(f"선점: {rec['key']}"):
        git("reset", "-q", "--soft", "HEAD~1", check=False)
        git("restore", "-q", "--staged", rel(k), check=False)
        if dead:
            git("restore", "-q", "--staged", "--worktree", "--source=HEAD", "--", *dead, check=False)
    git("checkout", "-q", "origin/main", "--", rel(k), check=False)
    rc = remote_claim(k)
    if not (alive(rc) and not same(rc.get("by"), me)):   # 아무도 안 잡았는데 푸시만 안 된 것 — '잡혀 있음'으로 답하면 일감이 조용히 건너뛰어진다(12/22)
        if git("ls-files", "--error-unmatch", rel(k), check=False).returncode and os.path.exists(path(k)):
            os.remove(path(k))   # 올라가지 않은 내 선점 파일 — 남겨 두면 다음에 '내 것'처럼 보인다
        print("푸시 실패(남의 선점 아님) — 작업 폴더를 커밋하거나 정리하고 다시 take")
        return 5
    print(f"잡혀 있음(먼저 푸시한 세션): {rc.get('by')}")
    return 1


def release(k, me, force, nogit):
    if not nogit:
        if side_branch():
            return 6
        git("pull", "-q", "--rebase", "origin", "main", check=False)
    c = load(k)
    if not c:
        print("선점 없음")
        return 0
    if not same(c.get("by"), me) and not force and alive(c):
        print(f"남의 선점이라 풀지 않음: {c.get('by')}")
        return 1
    os.remove(path(k))
    if nogit:
        print("풀림(파일만)")
        return 0
    git("rm", "-q", "--cached", "--ignore-unmatch", rel(k), check=False)
    git(*IDENT, "commit", "-q", "-m", f"선점 풀기: {safe_key(k)} ({me})", "--", rel(k), check=False)
    for _ in range(3):
        if git("push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            print("풀림")
            return 0
        if git("pull", "-q", "--rebase", "origin", "main", check=False).returncode:
            git("rebase", "--abort", check=False)
            break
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
        if alive(c) and same(c.get("by"), me):
            print(f"내 것: ~ {c.get('until')}")
            return 0
        if alive(c):
            print(f"남이 이어받음: {c.get('by')} ~ {c.get('until')} — 여기서 멈추고 한 것만 푸시")
            return 3
        print("비었음(만료) — 다시 take 하거나 멈춤")
        return 4
    if cmd == "check":
        c = load(k)
        if alive(c):
            print(f"잡혀 있음: {c.get('by')} ~ {c.get('until')}")
            return 1
        print("비었음")
        return 0
    print("모르는 명령:", cmd, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
