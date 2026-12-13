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
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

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


def argv(task="auto", model=None):
    """부르는 쪽(파이썬)이 쓰는 앞머리: [python3, seoks_codex.py, --task, task, --, (-m model)] + 기존 exec 인수."""
    return [sys.executable, os.path.abspath(__file__), "--task", task, "--", *(["-m", model] if model else [])]


def main(args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=["auto", "default", *MODELS], default="auto")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("rest", nargs=argparse.REMAINDER)
    opts = parser.parse_args(args)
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
    if data is not None:  # 분류하느라 읽은 표준 입력을 codex에 그대로 다시 준다(임시 파일 → fd 0)
        tmp = tempfile.TemporaryFile()
        tmp.write(data)
        tmp.seek(0)
        os.dup2(tmp.fileno(), 0)
    sys.stdout.flush()
    os.execv(shutil.which(argv[0]) or argv[0], argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
