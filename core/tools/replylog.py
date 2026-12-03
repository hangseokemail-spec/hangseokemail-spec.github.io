#!/usr/bin/env python3
"""회신 한 줄 장부 — 정상 완료·진행 보고는 파일 대신 한 줄로 (O-hq-군살빼기 ①, 2026-12-03 선생님 13:35).

회신 파일(core/orders/replies/*.md)은 아래 넷 중 하나가 있을 때만 쓴다:
  ⓐ 막힘  ⓑ 지휘 본부·선생님 판단 필요  ⓒ 선생님 할 일  ⓓ 채팅 몫(예약 고치기처럼 채팅만 할 수 있는 일)
그 밖의 정상 완료·진행·재확인 보고는 이 도구로 core/orders/replies/log.jsonl 에 한 줄만 남긴다.

  python3 core/tools/replylog.py add <주문 또는 일> <누가> "<결과 한 줄>" [--commit <해시>] [--app <앱>]
  python3 core/tools/replylog.py tail [N]          # 최근 N줄(기본 20)
  python3 core/tools/replylog.py since "2026-12-03 13:00"   # 그 시각(KST) 뒤 줄

한 줄 모양: {"t":"2026-12-03 13:50","order":"O-hq-군살빼기","by":"A 실행기","result":"…","commit":"abc1234","app":"hq"}
- 파일은 추가만 한다(고치지 않음). 잘못 적었으면 "정정: …" 줄을 더한다.
- 같은 주문의 재시험·재확인을 파일로 써야 할 때(막힘이 이어질 때)는 새 파일을 만들지 말고 그 주문의 회신 파일 끝에 덧붙인다.
"""
import datetime as dt
import json
import os
import sys

KST = dt.timezone(dt.timedelta(hours=9))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # core/
LOG = os.path.join(ROOT, "orders", "replies", "log.jsonl")


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


def read():
    if not os.path.exists(LOG):
        return []
    out = []
    for line in open(LOG, encoding="utf-8"):
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "add":
        commit = opt(args, "--commit")
        app = opt(args, "--app")
        if len(args) < 3:
            print("쓰는 법: replylog.py add <주문> <누가> \"<결과>\" [--commit 해시] [--app 앱]", file=sys.stderr)
            return 2
        rec = {"t": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M"), "order": args[0], "by": args[1],
               "result": " ".join(args[2:])}
        if commit:
            rec["commit"] = commit
        if app:
            rec["app"] = app
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    if cmd == "tail":
        n = int(args[0]) if args else 20
        for r in read()[-n:]:
            print(json.dumps(r, ensure_ascii=False))
        return 0
    if cmd == "since":
        t = args[0] if args else ""
        for r in read():
            if r.get("t", "") > t:
                print(json.dumps(r, ensure_ascii=False))
        return 0
    print("모르는 명령:", cmd, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
