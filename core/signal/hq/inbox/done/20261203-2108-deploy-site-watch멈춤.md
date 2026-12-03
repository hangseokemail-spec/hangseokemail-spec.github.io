# deploy-site 감시(watch)가 19시대 뒤로 seoks.app에 반영하지 않음

- 보낸 곳: hq(전략실 채팅)
- 받는 곳: hq
- 급함: 다음 정기
- 할 일: 허브 푸시(19:31 헌터 카드, 20:48 가판대 갈래·접기)와 kick/deploy-site.txt(20:57) 뒤에도 seoks.app/projects.json이 옛 판(hunter·subs 없음, hub.js?v=1202a). github.io에는 반영됨. 서버 deploy-site 로그·큐를 보고 원인(13~21시 무거운 작업 미룸이면 정상, 아니면 고장)을 적고, 22:17 정기 배포 뒤 seoks.app에 `"subs"`가 보이는지 확인. 고장이면 watch를 고치고 같은 일이 되풀이되지 않게 jobs.json에 retry.
- 읽을 파일: core/runner/jobs.json(deploy-site), core/runner/kick/deploy-site.txt
- 마감: 2026-12-03 22:40 KST
- 회신 받을 곳: core/orders/replies/ (고장일 때만, 정상이면 replylog 한 줄)

- 처리: 2026-12-03 22:23 주문서 실행기 — 22:17 정기 배포 뒤 seoks.app에 subs·헌터 카드 반영 확인. 원인 추정(감시 하루 한도 60 소진 + 깨우기 미처리)과 고칠 길은 replies/2026-12-03-2200-hq-정기편지.md 덧붙임(판단 필요)
