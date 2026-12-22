# 텔레그램 ↔ 통합 전략팀 창구 `core/notify/TELEGRAM_HQ.md`

2026-12-21 석스님: "내가 텔레그램에 뭐라고 말하면 너가 받을 수 있게 세팅좀 해놔" · "그걸 받으면 적절한 애들 시켜서 답을 찾아오고.. 그걸 텔레그램에 잘 전달해줘".

## 0. 한눈에
```
석스님 → 텔레그램 「연합 작전 중계」 방에 글
  → 서버 union-listen(2분) — 석스님 본인 글만 → 비공개 seoks-ledger dispatch/hq/<시각>-telegram-연합방-<글번호>.md
  → 루틴 「텔레그램 → 통합 전략팀 창구」(trig_0172PScceNSe4zUyJdLqwYkc, 토큰 SIG_TOKEN_tg) 깨움
     = 계정 A 프로젝트 「통합 전략팀」에 새 스레드(코디네이터·석스님이 프로젝트에서 봄)
  → 창구: 직접 답 또는 나눠 맡김(계정 B·금융 지휘실·GPT·제미나이·기존 스레드)
  → 답 = seoks-ledger command/union/room_out/<YYYYMMDD-HHMM>-<글번호>[-<맡은이>].md
  → 서버 union-room-out(푸시 즉시, 안전망 5분) → 봇이 같은 방에 보냄 → room_out/sent/
```
- 토큰(SIG_TOKEN_tg)이 서버에 없거나 부르기가 실패하면 예전처럼 「Seoks 신호 수신기」가 깨어나 같은 지시서를 이 문서대로 처리한다.
- 방에는 받자마자 봇이 '받음 · 시각 · 통합 전략팀 창구를 깨웠어요' 한 줄을 남긴다. 늦어도 2분 + 세션 시작 몇 분.
- **두 방(12/21 석스님 "두 방 다 받아")**: 「연합 작전 중계」(열쇠 `union`)와 「석스 전략실」(열쇠 `hq`, 지시서 이름 `-telegram-전략실방-`)의 석스님 본인 글을 모두 받는다. 지시서의 `답 방:` 칸이 그 열쇠다. 답 파일 **첫 줄에 `방: <열쇠>`** 를 쓰면 서버가 글이 온 방으로 보낸다(없으면 연합 방). 봇이 전략실 방에 없어 못 보내면 연합 방에 머리를 붙여 보낸다.
- 「석스 전략실」(서버 봇 seoks-agent 1:1 방): 12/22 09:01 석스님 승인실 B — **통합 전략팀 창구가 답하고 그 봇은 그 방에서 조용히**. union-listen이 글을 받아 `-telegram-전략실방-` 지시서로 넘기고, 답은 첫 줄 `방: hq`로 room_out에 쓴다.
- 봇 1:1 방(전략실)은 Bot API로 석스님 번호(TELEGRAM_CHAT_ID)에 보내야 그 방에 간다(12/22 고침, union_relay.target_of). 어느 방에 갔는지는 room_status.json `to` 칸.
- 아침 발행 창(06:00~08:45)에도 바로 읽도록 union-listen·union-room-out을 아침 순서 앞쪽에 넣었다(12/22 — 06:43 시험 글이 신문 작업 뒤에 밀렸던 것).

## 1. 창구가 하는 일 (깨어날 때마다)
1. 허브·seoks-ledger를 얕게 받고 **seoks-ledger `dispatch/hq/*-telegram-*.md` 중 `- 처리:` 줄이 없는 지시서를 모두** 읽는다(서버는 덧붙인 말 없이 깨운다 — 새 스레드 루틴은 덧붙인 말을 받지 않음, 12/22 400). 하나도 없으면 끝. 여러 장이면 같은 방 글을 묶어 한 답으로 써도 된다.
2. 판단 — 확신 80 넘으면 묻지 않고 한다.
   - **바로 답**: 사실·상태 확인·짧은 판단. 허브·장부·연결로 찾아 바로 답 한 장.
   - **나눠 맡김**(A 토큰 아끼기, 스킬 seoks-compute·seoks-cli-agents):
     - 큰 조사·코드·반복 일 → 계정 B `core/b/inbox/<시각>-telegram-<요지>.md`(틀 `core/b/README.md`)
     - 금융 판단·시황·종목 → 금융 지휘실 `core/signal/finance/inbox/<시각>-telegram-<요지>.md`(급함: 즉시) — 보유 종목이 들면 seoks-ledger `mail/finance/in/`에 두고 허브엔 경로만
     - GPT·제미나이 의견·검색 → `core/agents/tasks/req/<id>.json`(쓰는 법 `core/agents/tasks/README.md`) — 몇 분 뒤 `out/`
     - 기존 프로젝트 일 → 그 프로젝트 받는 길(WIKI 프로젝트 표)
     - 맡기는 편지마다 한 줄: **"결과 요약을 텔레그램 답으로 seoks-ledger command/union/room_out/<YYYYMMDD-HHMM>-<글번호>-<맡은이>.md 한 장에도 쓸 것(첫 줄 '# 답 · 요지', 3,500자 안, 결론 먼저)."**
   - **묻기**: 결제·송금·삭제·바깥 사람에게 보내기·공유 바꾸기·석스님만 할 수 있는 일 → 하지 않고 "제가 고르면 A" 붙여 답으로 묻는다.
3. 첫 답은 바로(맡겼어도): `# 답 · <요지>` + 결론/누구에게 무엇을 맡겼고 언제쯤 답이 오는지. GPT·제미나이 답을 기다리면 send_later로 10~15분 뒤 다시 깨어 out/을 읽고 둘째 답(최대 2번).
4. 지시서에 `- 처리: <YYYY-MM-DD HH:MM KST> 텔레그램 창구 — <한 일>` 줄 → `dispatch/hq/done/`으로 git mv → pull --rebase → 푸시.
5. 새 선호·결정이 있으면 허브 `core/signal/hq/inbox/<시각>-telegram-변경.md`(급함: 다음 정기, 공개해도 되는 범위만).
6. 작업실 한 줄(스킬 seoks-workroom-beat, who ca, project "통합 전략팀 텔레그램 창구").

## 2. 답 쓰는 법
- 자리: 비공개 seoks-ledger `command/union/room_out/<YYYYMMDD-HHMM>-<열쇠>-<글번호>.md`. 파일 하나 = 텔레그램 글 하나(3,800자 넘으면 나눠 감).
- 첫 줄 `방: <열쇠>`(지시서의 답 방 — union 또는 hq), 둘째 줄 `# 답 · <요지 한 줄>`(서버가 `#`를 떼고 보냄). 결론 먼저, 근거 짧게, 링크는 https만.
- 키·비밀번호·토큰·계좌 번호 금지(서버가 키 꼴은 한 번 더 가림). 방은 석스님만 있는 비공개 방이라 보유 종목 이름은 써도 된다.
- 공개 허브에는 답 내용을 쓰지 않는다.

## 3. 서버·상태
- 듣기: `union-listen`(core/notify/union_listen.py) — 상태 seoks-ledger `command/union/listen_status.json`(`fire: fired-tg`면 창구를 깨움).
- 보내기: `union-room-out`(core/notify/union_relay.py room) — 상태 `command/union/room_status.json`.
- 길: `core/signal/routes.json` `telegram_hq`. 창구 깨우기 하루 40번·1분 간격(그 사이 글은 묶어 한 번에), 발행 보호 창에도 바로.
- 처음 켜기(석스님 한 번): ① 프로젝트 카드에서 예약 허락 ② claude.ai/code/routines → 「텔레그램 → 통합 전략팀 창구」 → API 트리거 추가 → 토큰 복사 ③ 서버 터미널 `sudo seoks-secret SIG_TOKEN_tg`에 붙여 넣기(채팅·문서에 쓰지 않음). 그 전까지는 수신기가 대신 받는다.
