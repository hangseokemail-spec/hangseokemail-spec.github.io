"""API 판정 결과를 올린다(GitHub Actions chart-api). 다른 자동 커밋·판정과 동시에 올라와도 부딪치지 않게:
  - data/sayo/index.json이 부딪치면 종목 파일들로 다시 만든다
  - db/watch.json이 부딪치면 두 쪽 종목을 합친다
  - 그 밖은 이번 판정 쪽을 쓴다(같은 종목을 동시에 판정한 드문 경우)
  python3 api_commit.py "<커밋 메시지>" <경로>...
"""
import os, sys, json, subprocess, time

ROOT = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()


def git(*a, check=True):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode: raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()[-400:]}")
    return r


def conflicted():
    return [x for x in git("diff", "--name-only", "--diff-filter=U").stdout.split("\n") if x]


def resolve():
    for f in conflicted():
        if f.endswith("chart/data/sayo/index.json"):
            git("checkout", "--theirs", f)
            subprocess.run([sys.executable, "sayo_api.py", "rebuild-index"], cwd=os.path.join(ROOT, "chart", "tools"), check=True)
        elif f.endswith("chart/db/watch.json"):
            a = json.loads(git("show", f":2:{f}").stdout); b = json.loads(git("show", f":3:{f}").stdout)
            a["tickers"] = list(dict.fromkeys((a.get("tickers") or []) + (b.get("tickers") or [])))
            json.dump(a, open(os.path.join(ROOT, f), "w"), ensure_ascii=False, indent=1)
        else:
            git("checkout", "--theirs", f)   # 되감기(rebase) 중 --theirs = 이번 판정 커밋
        git("add", f)


def main(msg, paths):
    git("config", "user.name", "seoks-chart-bot")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    git("add", "-A", *paths)
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        print("올릴 것 없음"); return
    git("commit", "-m", msg)
    for i in range(8):
        git("fetch", "origin", "main")
        r = git("rebase", "origin/main", check=False)
        n = 0
        while r.returncode and conflicted() and n < 20:
            resolve(); n += 1
            r = subprocess.run(["git", "-c", "core.editor=true", "rebase", "--continue"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            git("rebase", "--abort", check=False); raise SystemExit("되감기 실패: " + r.stderr[-400:])
        if git("push", "origin", "HEAD:main", check=False).returncode == 0:
            print("올림:", msg); return
        time.sleep(5 * (i + 1))
    raise SystemExit("올리기 실패(8번)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
