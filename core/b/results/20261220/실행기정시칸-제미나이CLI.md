# 실행기 정시 칸 고침(39b8e70·97b4a4f) — 제미나이 CLI(agy) 검토 · 12/20 13:50

- 돌린 곳: 석스님 PC Remote Control, agy gemini-4-neon-xhigh plan 모드, 허브 823974b. 지시문은 core/agents/tasks/req/20261220-gpt-실행기정시칸.json + ④(cycle-watch). 서버 일감 통로에서 GPT가 대신 본 제미나이 몫을 진짜 제미나이로 다시 받음.
- 검증: PC 세션이 runner.py due()·starved()·cron_aged()를 직접 불러 보고 core/ops/runner_log.jsonl(13:25까지)과 맞춤.

## 맞음(재현·기록 확인)
1. 깨우기 한 번에 최대 3번 돎 — wealth-beta 12/20 10:07(queue)·10:13(watch)·10:25(cron 07:35 칸). queue·watch·after는 last_slot을 안 올리고 창 720분이라 칸이 살아 있음.
2. cycle-watch starve_min 90 < 주기 180 → 정상 칸마다 맨 앞 → **240으로 고침(이 커밋)**.
3. 깨우기 파일 스캔은 큰 자리에서만 — 큰 자리가 긴 작업 중이면 작은 자리 작업 깨우기가 안 읽힘.
4. 네 작업 모두 server.morning.order 밖 — 06:00~08:45에는 목록 작업보다 뒤(morning_rank가 starve보다 앞 열).
5. since는 후보가 밀려도 차례를 다 보면 now로 감 — 놓친 칸 구제는 자리가 오래 막혔을 때만.
6. seokonomy-pool은 starve_min이 없어 11:00에야 승격.
7. wealth-turn이 저녁에 돌면 08:00 알림이 그때 나감(push.py는 send_at 지난 것을 보내고 이틀 넘은 것만 버림).
8. pending이 not_before로 보류 중이면 cron 검사까지 막히고, 새 감시가 slot·not_before를 덮어씀.
9. wealth-beta는 장부만 잠가 prices-daily(1200MB)·api-exec(900MB)와 동시에 돌 수 있음, 작은 자리는 남은 메모리를 안 봄. 실측 rss 40MB·cg 376MB(turn rss 34·cg 341).
10. 감시 사본(watch)은 signal-watch·mailbox-bridge·workroom-state·deploy-watch가 같이 씀 — cycle-watch 실제 시간 재 보고 길면 따로(ops) 사본.

## 일부만·확인 못 함
- wealth-ports-track 빠진 원인: 두 잠금 동시 실패만으로는 기록과 안 맞음(08:05~09:35 잠금·작은 자리가 모두 빈 시간 12/17 31분·12/18 30분·12/19 22분). 다른 원인 남음 → 사라진 칸에 missed 한 줄(까닭 lock·rank·morning) 남겨야 가려짐.
- cycle-watch 12:48: 허브 사본 93% 잠김(api-exec 12:52:47~13:24:57), 장부 14% — 허브 잠금이 주원인 맞음. 칸은 14:48까지 유효해 '놓침'이 아니라 '그때까지 못 돎'. 13:30 실제로 돎.

## 추천 순서(제미나이)
① cycle-watch starve_min 210~240(**했음**) ② 비-cron 성공 시 그날 지난 cron 칸 소진(3번 도는 것 막기) ③ 깨우기 스캔을 작은 자리에서도 ④ 사라진 칸 missed 한 줄 ⑤ wealth-turn 창 720분보다 짧게(아침 알림이 저녁에 나가지 않게) ⑥ cycle-watch 시간 보고 길면 own_clone 따로.

## 누가
- ②⑤와 wealth-*·seokonomy-pool 창·morning.order 배치: 「금융 데이터 신선도 감시」 몫(그 작업들을 고친 스레드).
- ①⑥: 「석스 금융 앱 정보 연계 점검」(cycle-watch).
- ③④(runner.py 공용): 다음 순서로 연계 점검 스레드가 시험과 함께 — 이번엔 손대지 않음.
