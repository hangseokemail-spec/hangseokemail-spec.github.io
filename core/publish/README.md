# 공개 판 `core/publish/` — 각 앱이 직접 올리되, 보고·허락·멈춤·내리기는 전략실
12/20 08:09 석스님 "공개전에 전략실에 보고 필수.. 전략실 허락 없이 올리는건 안됨.. 허락해서 올렸더라도 내리라는 판단도 전략실의 몫이야" — 규칙 원본 `core/projects/hq.md` 공통 규칙.

| 파일 | 쓰는 쪽 | 뜻 |
|---|---|---|
| `req/<앱>-<판>.json` | 앱(`core/tools/publish.py ask <앱>`) | 공개 전 보고(필수) — 판 지문 `sha`·경로·공개 시각·검사 결과 |
| `ok/<앱>-<판>.json` | **전략실만** — 승인기(`approver.py`)·채팅 | `{ok, by:"전략실…", at, sha, note}`. `by`가 전략실로 시작하지 않거나 지문이 지금 판과 다르면 공개 코드가 무시 |
| `stop/<앱>.json`·`stop/<앱>-<판>.json` | 전략실만 | `{stop:true, why}` 있으면 허락이 있어도 안 나감. 지우거나 `stop:false`면 풀림 |
| `down/<앱>-<판>.json` | 전략실만 | `{down:true, why}` 이미 나간 판 내리기 — 목록·가판대 카드·호 파일에서 빼고 배포. 지우거나 `down:false`면 그대로 되올림 |
| `gate.json` | 전략실만 | 허락 문이 켜진 앱(`on`) — 석코노미·석스 브리프(12/22 판부터) |
| `log.jsonl` | 코드 | 보고·허락·보류·공개·멈춤·내림 한 줄씩 |

## 흐름
1. 앱이 판을 잠그고 `ask` → `req`(앱은 ok를 쓰지 않는다).
2. **전략실 승인기**: 서버 `hq-approver`(req를 보고 1~2분) · 깃허브 `publish-gate.yml`(3분 뒤 남은 것만 — 서버가 죽어도) · 브리프는 08:20 잠금 직후 `brief-release` 안에서 바로. 코드 관문을 다시 돌리고(앱이 적은 결과를 믿지 않음), 통과하면 Claude API work 등급이 글을 읽어 허락·보류.
   - 석코노미 관문: 잠금 관문(gate_v3)·숫자 대조(numcheck)·글자 맞춤 들쭉 0. 브리프: 잠금 관문(숫자 대조는 어긋난 칸만 '확인 중'으로 내므로 알림).
   - 보류·답 못 받음 → hq 편지(급함: 즉시)와 텔레그램 한 줄. **답을 못 받으면 공개하지 않는다(예비 허락 없음).**
3. 공개 코드(`weekly.py release`·`release.py`)가 공개 직전에 `gate.allowed()` — 멈춤 → 내림 → 허락 순서. 어느 길(만든 세션·서버 예비 칸·깃허브 예비)로 불러도 같은 문.
4. 허락이 늦게 오면 서버 `brief-release`·`seokonomy-release`가 ok 파일을 보고 바로 낸다.

## 전략실 채팅이 쓰는 법
```
echo '{"ok": true, "by": "전략실 채팅", "at": "2026-12-27T06:50+09:00", "note": ""}' > core/publish/ok/seokonomy-2026-12-26.json     # 보류를 뒤집어 냄
echo '{"stop": true, "why": "…"}' > core/publish/stop/brief.json                                                                    # 브리프 전체 멈춤
echo '{"down": true, "why": "…"}' > core/publish/down/seokonomy-2026-12-19.json                                                      # 나간 판 내리기
```
승인기는 채팅이 쓴 허락·보류를 덮지 않는다.

## 다른 앱
- 서버 실적 레이더(`core/radar/rebuild.py`, 앱 이름 `radar`)·글로벌 리서치 신호(`core/research/hub_feed.py`, `research`)는 멈춤만 본다 — 멈추면 지난 화면 그대로.
- 다른 저장소 앱(Nova·게임 등)은 자기 공개·배포 명령 앞에 한 줄: `curl -s https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/publish/stop/<앱>.json | grep -q '"stop": *true' && { echo "멈춤(전략실)"; exit 0; }`
- 파이썬 코드는 `import gate; yes, why = gate.stopped(<허브>, '<앱>', '<판>')`, 셸은 `python3 core/publish/gate.py stopped <앱> [판]`(끝 코드 3 = 멈춤).

시험: `python3 core/publish/approver.py selftest` · `core/tools/publish.py selftest` · `core/brief/tools/release.py selftest` · `core/brief/tools/weekly.py selftest`
