#!/usr/bin/env python3
"""claim.py 시험 — 임시 저장소에서 평소 선점과 작업 갈래에서 멈추기. python3 core/tools/test_claim.py"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
ID = ["-c", "user.name=t", "-c", "user.email=t@t"]


def sh(d, *a, ok=True):
    r = subprocess.run(a, cwd=d, capture_output=True, text=True)
    if ok and r.returncode:
        raise SystemExit(f"{a}: {r.stderr}")
    return r


def git(d, *a):
    return sh(d, "git", *ID, *a).stdout.strip()


def claim(d, *a):
    return sh(d, sys.executable, "core/tools/claim.py", *a, ok=False).returncode


def copy(name):
    git(T, "clone", "-q", "hub.git", name)
    return os.path.join(T, name)


def commit(d, f):
    open(os.path.join(d, f), "w").close()
    git(d, "add", f)
    git(d, "commit", "-qm", f)


def on_main(f):
    return f in git(os.path.join(T, "hub.git"), "ls-tree", "-r", "-z", "--name-only", "main").split("\0")


N = 0


def ok(what, cond):
    global N
    N += 1
    if not cond:
        raise SystemExit("실패: " + what)


git(T, "init", "-q", "--bare", "-b", "main", "hub.git")
a = copy("a")
git(a, "checkout", "-q", "-B", "main")
os.makedirs(os.path.join(a, "core/tools"))
shutil.copy(os.path.join(HERE, "claim.py"), os.path.join(a, "core/tools/claim.py"))
git(a, "add", "-A")
git(a, "commit", "-qm", "처음")
git(a, "push", "-q", "-u", "origin", "main")
b = copy("b")

ok("main에서 선점", claim(a, "take", "일", "--by", "가") == 0 and on_main("core/claims/일.json"))
ok("남이 잡은 것은 못 잡음", claim(b, "take", "일", "--by", "나") == 1)
ok("남의 선점은 못 풂", claim(b, "release", "일", "--by", "나") == 1)
ok("내 선점 풀기", claim(a, "release", "일", "--by", "가") == 0 and not on_main("core/claims/일.json"))
commit(a, "main에서-한-일")
ok("main에 아직 안 올린 커밋이 있어도 예전처럼 됨", claim(a, "take", "둘", "--by", "가") == 0 and on_main("main에서-한-일"))
git(b, "pull", "-q", "origin", "main")
git(b, "checkout", "-q", "-b", "작업", "--no-track")
ok("커밋이 없는 갈래에서는 됨", claim(b, "take", "셋", "--by", "나") == 0)
commit(b, "검토-전")
head = git(b, "rev-parse", "HEAD")
ok("커밋이 있는 갈래에서는 멈춤", claim(b, "take", "넷", "--by", "나") == 6 and claim(b, "release", "셋", "--by", "나") == 6)
ok("멈추면 아무것도 바뀌지 않음", not on_main("검토-전") and git(b, "rev-parse", "HEAD") == head and not git(b, "status", "--porcelain"))
ok("파일만 쓰는 선점은 갈래에서도 됨", claim(b, "take", "다섯", "--by", "나", "--no-git") == 0)
git(b, "worktree", "add", "-q", "--detach", os.path.join(T, "c"), "origin/main")
ok("깨끗한 사본에서는 됨", claim(os.path.join(T, "c"), "take", "넷", "--by", "나") == 0 and not on_main("검토-전"))
import datetime as dt, json
def minutes(key):
    r = json.load(open(os.path.join(a, "core", "claims", key + ".json"), encoding="utf-8"))
    return (dt.datetime.fromisoformat(r["until"]) - dt.datetime.fromisoformat(r["at"])).total_seconds() / 60
claim(a, "take", "b-20261225-0435-A한도-grok", "--by", "가", "--ttl", "1380", "--no-git")
claim(a, "take", "b-20261225-0435-디자인연구", "--by", "가", "--ttl", "1380", "--no-git")
ok("매일 도는 A한도 몫의 선점은 90분을 넘지 않고, 다른 일은 그대로", minutes("b-20261225-0435-A한도-grok") == 90 and minutes("b-20261225-0435-디자인연구") == 1380)
for k in ("b-20261225-0435-A한도-grok", "b-20261225-0435-디자인연구"):
    os.remove(os.path.join(a, "core", "claims", k + ".json"))
git(a, "checkout", "-q", "-b", "다른-이름", "--track", "origin/main")
commit(a, "main을-따라가는-갈래")
ok("origin/main을 따라가는 갈래는 예전처럼 됨", claim(a, "take", "여섯", "--by", "가") == 0 and on_main("main을-따라가는-갈래"))
ok("끝낸 세션은 이름에 끝남 표시를 붙여 다시 올림", claim(a, "take", "여섯", "--by", "가 · 끝남, 허브 PR #9") == 0
   and "끝남, 허브 PR #9" in git(os.path.join(T, "hub.git"), "show", "main:core/claims/여섯.json"))
ok("표시가 붙어도 남은 못 잡고 본인 것으로 봄", claim(a, "take", "여섯", "--by", "나 · 끝남, 허브 PR #9") == 1 and claim(a, "mine", "여섯", "--by", "가") == 0)
shutil.rmtree(T)
print(f"선점 시험 {N}개 통과")
