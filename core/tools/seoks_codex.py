#!/usr/bin/env python3
"""GPT(Codex CLI) 작업 난이도별 모델 자동 선택 — codex exec 대신 python3 seoks_codex.py.

2026-12-13 GPT가 만든 판(석스님이 b-chat에 올림)을 서버용으로 다듬음(계정 B, 12/13):
  · 서버(리눅스)에서는 os.execv로 codex가 이 프로세스 자리를 그대로 이어받는다 — 부르는 쪽 timeout이
    codex를 바로 끊어(손자 프로세스가 남지 않음) 종료 코드·표준 출력·--output-last-message가 예전과 같다.
  · 갈래별 모델: 서버 실제 호출 시험 결과(core/ops/codex_pick_test.json 'use')가 먼저, 없으면 MODELS —
    그 모델이 서버가 아는 목록(core/ops/codex_models.json)에 없으면 같은 갈래의 다음 모델로 내려간다.
  · --task default = -m 없이(Codex 기본 모델) — 자동 고른 모델이 실패했을 때 부르는 쪽이 한 번 더 부르는 길.

예: python3 seoks_codex.py --task deep -- "설계 검증"
예: python3 seoks_codex.py --task code -- --json - < prompt.txt
-- 뒤에는 기존 exec 인수를 그대로 둔다(권한 -s·웹 검색 -c·--output-last-message 등 그대로). -m 또는 --model 이 있으면 그것이 최우선.
자동 분류는 한 줄 작업 또는 표준 입력(-)에 적용. 옵션이 많거나 공통 규칙이 붙은 지시문이면 --task 권장.
--dry-run: 고른 모델 이름만 출력(실행 안 함, 직접 지정이면 explicit).

여러 GPT 계정 이어 쓰기(2026-12-17 석스님 "gpt a 사용량 떨어지면 b가 이어서 할 수 있게"):
  · 계정 A = 기본 ~/.codex(지금처럼 codex_auth.py load가 채움). 계정 B·C… = ~/.codex-b, ~/.codex-c …(각각 CODEX_HOME,
    로그인은 core/tools/codex_login.py --account b — 기기 코드 한 번).
  · 로그인된 계정이 하나뿐이면 예전과 똑같이 os.execv(바뀐 것 없음).
  · 둘 이상이면 하위 프로세스로 주간 연산이 많이 남은 계정부터(12/31, 차이가 10%p 미만이거나 못 쟀으면 A부터) 부르고, 사용량 한도 오류(usage limit·rate limit·429 등)면 그 계정을 '다시 쓸 시각'까지
    쉬게 적고(~/.seoks_codex_state.json) 같은 인수·같은 입력으로 다음 계정이 바로 이어 한다. 쉬는 계정은 시각이 지나면 다시 맨 앞.
    부르는 쪽 timeout이 이 프로세스를 죽이면 codex도 같이 죽는다(PR_SET_PDEATHSIG).
  · python3 seoks_codex.py --accounts : 계정별 로그인·쉬는 시각만 출력(키·토큰 없음).
"""
import argparse, datetime as dt, glob, json, os, re, shutil, signal, subprocess, sys, tempfile

MODELS = dict(deep="gpt-6.3-astra", code="gpt-6.2-sol",
              analysis="gpt-6.1-sol", simple="gpt-6-luna")
# 맨 앞이 MODELS 값. 서버 목록에 없으면 뒤로 내려간다(목록 파일이 없으면 맨 앞 그대로 — PC 등).
CHAINS = dict(deep=["gpt-6.3-astra", "gpt-6.2-astra", "gpt-6-astra"],
              code=["gpt-6.2-sol", "gpt-6.1-sol", "gpt-6-sol"],
              analysis=["gpt-6.1-sol", "gpt-6-sol", "gpt-6.1"],
              simple=["gpt-6-luna", "gpt-5.6-luna"])
KNOWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ops", "codex_models.json")
TESTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ops", "codex_pick_test.json")


def classify(prompt):
    for task, pattern in [
        ("deep", r"설계|반론|교차.?검증|논리|복잡|아키텍처|architecture|counterargument"),
        ("code", r"코드|개발|구현|수정|리팩터|테스트|디버|버그|code|debug|implement|refactor"),
        ("analysis", r"분석|조사|비교|검토|평가|analy[sz]|review"),
        ("simple", r"단순|분류|정렬|중복 제거|서식 변환|classify|sort by")]:
        if re.search(pattern, prompt, re.I):
            return task
    return "analysis"


def known_models():
    try:
        names = json.load(open(KNOWN, encoding="utf-8")).get("names") or []
        return set(names) if names else None
    except Exception:
        return None


def pick(task):
    """task → 모델 이름(default면 None = Codex 기본). 부르는 쪽이 기록 칸(tag)에 같은 값을 쓰게 밖에서도 부른다."""
    if task == "default":
        return None
    try:  # 서버 실제 호출 시험(codex_pick_test.py)에서 된 모델이 있으면 그것이 먼저
        used = (json.load(open(TESTED, encoding="utf-8")).get("use") or {}).get(task)
        if used:
            return used
    except Exception:
        pass
    chain = CHAINS.get(task) or [MODELS[task]]
    names = known_models()
    if names:
        for m in chain:
            if m in names:
                return m
    return chain[0]


STATE = os.environ.get("SEOKS_CODEX_STATE") or os.path.expanduser("~/.seoks_codex_state.json")
USAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ops", "ai_usage.json")
LOGIN_RE = re.compile(r"\b401\b|unauthorized|not logged in|login required|refresh token|please (?:log|sign) in", re.I)
LIMIT_RE = re.compile(r"usage.?limit|rate.?limit|quota|too many requests|\b429\b|hit your limit|limit reached", re.I)


def accounts():
    """[(이름, CODEX_HOME 또는 None)] — A(기본 ~/.codex)는 늘 맨 앞, 나머지는 auth.json이 있는 ~/.codex-<x>만."""
    out = [("a", None)]
    for d in sorted(glob.glob(os.path.expanduser("~/.codex-*"))):
        name = os.path.basename(d)[len(".codex-"):]
        if re.fullmatch(r"[b-z]", name) and os.path.isfile(os.path.join(d, "auth.json")):
            out.append((name, d))
    return out


def _now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))


def load_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {}


def save_state(st):
    try:
        tmp = STATE + ".tmp"
        json.dump(st, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, STATE)
    except Exception:
        pass


def resting(st, name):
    until = (st.get(name) or {}).get("until")
    try:
        return bool(until) and _now() < dt.datetime.fromisoformat(until)
    except Exception:
        return False


def rest_until(text):
    """한도 오류 글에서 '다시 쓸 시각'을 어림 — 못 찾으면 60분 뒤(다시 한 번 부딪혀 보는 값이 싸다)."""
    m = re.search(r"try again in\s+(?:(\d+)\s*d(?:ays?)?)?\s*(?:(\d+)\s*h(?:ours?|rs?)?)?\s*(?:(\d+)\s*m(?:in(?:utes?)?)?)?", text, re.I)
    mins = 0
    if m and any(m.groups()):
        d, h, mi = (int(x) if x else 0 for x in m.groups())
        mins = d * 1440 + h * 60 + mi
    return _now() + dt.timedelta(minutes=max(15, min(mins or 60, 8 * 1440)))


def left(path=USAGE):
    """{'a': 주간 남은 %, 'b': …} — 상황실이 잰 값(core/ops/ai_usage.json). 12시간 넘게 묵었거나 못 읽으면 비움."""
    out = {}
    try:
        for x in json.load(open(path, encoding="utf-8")).get("ais") or []:
            m = re.fullmatch(r"astra(?:-([b-z]))?", str(x.get("id")))
            week = [w["left_pct"] for w in x.get("windows") or [] if w.get("name") == "주간"]
            if m and week and x.get("at") and _now() - dt.datetime.fromisoformat(x["at"]) < dt.timedelta(hours=12):
                out[m[1] or "a"] = float(week[0])
    except Exception:
        return {}
    return out


FIRST = "b"  # 12/31 18:42 석스님 "아스트라2는 한달만 쓰는 계정이라 일단 갸부터 써야해". 계정이 끝나면 None으로


def order(accs, st, pct=None, first=FIRST):
    """쉬지 않는 계정 가운데 first부터, 그다음은 주간 연산이 많이 남은 쪽부터(12/30 05:30 석스님 "연산량 많이 남은것부터 시켜").
    모두 재어진 값이 있고 차이가 10%p 이상일 때만 바꾸고, 아니면 예전처럼 A부터. first가 한도나 로그인으로 막히면 다음 계정이 잇는다."""
    fresh = [a for a in accs if not resting(st, a[0])]
    pct = left() if pct is None else pct
    if len(fresh) > 1 and all(a[0] in pct for a in fresh):
        v = [pct[a[0]] for a in fresh]
        if max(v) - min(v) >= 10:
            fresh = sorted(fresh, key=lambda a: -pct[a[0]])
    fresh = sorted(fresh, key=lambda a: a[0] != first)
    return fresh or sorted(accs, key=lambda a: (st.get(a[0]) or {}).get("until") or "")


def _die_with_parent():
    try:
        import ctypes
        ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGKILL)  # PR_SET_PDEATHSIG
    except Exception:
        pass


def run_failover(argv_, data, accs):
    st = load_state()
    last = None
    todo = order(accs, st)
    for i, (name, home) in enumerate(todo):
        env = dict(os.environ)
        if home:
            env["CODEX_HOME"] = home
        p = subprocess.Popen(argv_, env=env, stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=_die_with_parent)
        out, err = p.communicate(data)
        last = (p.returncode, out, err)
        txt = (err or b"").decode("utf-8", "replace") + "\n" + (out or b"").decode("utf-8", "replace")[-4000:]
        if p.returncode != 0 and LIMIT_RE.search(txt):
            until = rest_until(txt)
            st[name] = {"until": until.isoformat(timespec="minutes"), "at": _now().isoformat(timespec="minutes"), "why": "사용량 한도"}
            save_state(st)
            print(f"seoks_codex: 계정 {name.upper()} 사용량 한도 — {until:%m/%d %H:%M}까지 쉼, 다음 계정으로 이어서", file=sys.stderr, flush=True)
            continue
        if p.returncode != 0 and i + 1 < len(todo) and LOGIN_RE.search(txt):
            print(f"seoks_codex: 계정 {name.upper()} 로그인이 안 됨, 다음 계정으로 이어서", file=sys.stderr, flush=True)
            continue
        if p.returncode == 0 and (st.get(name) or {}).get("until"):
            st.pop(name, None)
            save_state(st)
        if name != "a":
            print(f"seoks_codex: 계정 {name.upper()}로 함", file=sys.stderr, flush=True)
        break
    rc, out, err = last
    sys.stdout.buffer.write(out or b"")
    sys.stdout.flush()
    sys.stderr.buffer.write(err or b"")
    sys.stderr.flush()
    return rc


def argv(task="auto", model=None):
    """부르는 쪽(파이썬)이 쓰는 앞머리: [python3, seoks_codex.py, --task, task, --, (-m model)] + 기존 exec 인수."""
    return [sys.executable, os.path.abspath(__file__), "--task", task, "--", *(["-m", model] if model else [])]


def main(args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=["auto", "default", *MODELS], default="auto")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--accounts", action="store_true", help="계정별 로그인·쉬는 시각만 출력")
    parser.add_argument("rest", nargs=argparse.REMAINDER)
    opts = parser.parse_args(args)
    if opts.accounts:
        st = load_state()
        for name, home in accounts():
            r = (st.get(name) or {}).get("until") if resting(st, name) else None
            print(f"{name.upper()}: {home or '~/.codex'} · " + (f"쉼({r}까지)" if r else "씀"))
        return 0
    rest = opts.rest
    if rest[:1] == ["--"]:
        rest = rest[1:]
    flags = rest[:rest.index("--")] if "--" in rest else rest
    explicit = any(a in ("-m", "--model") or a.startswith(("--model=", "-m="))
                   or re.match(r"^(?:-c|--config=)?model\s*=", a) for a in flags)
    data = None
    if not rest:
        rest = ["-"]
    model = None
    if not explicit:
        task = opts.task
        if task == "auto":
            prompt = rest[-1]
            if prompt == "-":
                if sys.stdin.isatty():
                    parser.error("작업 문장이나 표준 입력을 제공하세요.")
                data = sys.stdin.buffer.read()
                prompt = data.decode("utf-8", "replace")
            task = classify(prompt)
        model = pick(task)
        if model:
            rest = ["-m", model, *rest]
        if opts.dry_run:
            print(model or "default")
        else:
            print(f"seoks_codex: task={task} model={model or 'default'}", file=sys.stderr, flush=True)
    elif opts.dry_run:
        print("explicit")
    if opts.dry_run:
        return 0
    exe = shutil.which("codex")
    if not exe:
        parser.error("Codex CLI를 찾을 수 없습니다.")
    command = [exe]
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        entry = os.path.join(os.path.dirname(exe), "node_modules", "@openai", "codex", "bin", "codex.js")
        if not os.path.isfile(entry) or not shutil.which("node"):
            parser.error("npm Codex 실행 경로를 확인하세요.")
        command = ["node", entry]
    argv = [*command, "exec", *rest]
    if os.name == "nt":
        return subprocess.run(argv, input=data).returncode
    accs = accounts()
    if len(accs) > 1:  # 계정이 둘 이상일 때만 이어 쓰기 — 입력을 미리 읽어 두어야 다음 계정에도 같은 걸 준다
        if data is None and "-" in rest:
            data = sys.stdin.buffer.read()
        return run_failover(argv, data, accs)
    if data is not None:  # 분류하느라 읽은 표준 입력을 codex에 그대로 다시 준다(임시 파일 → fd 0)
        tmp = tempfile.TemporaryFile()
        tmp.write(data)
        tmp.seek(0)
        os.dup2(tmp.fileno(), 0)
    sys.stdout.flush()
    os.execv(shutil.which(argv[0]) or argv[0], argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
