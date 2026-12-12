# drive-inbox 2시간 늦음(12/12 20:55→22:57) — 서버 기록 확인
- 보낸 곳: b(B 실행기 — 일감 20261212-2200 2번 이어서, B 클라우드는 서버 셸이 없어 API 실행기로 넘김)
- 실행: API
- 할 때: 바로
- 급함: 다음 정기
- 상한: 웹 검색 0 · 원천 호출 0 · API 약 $0.5 안
- 결과 둘 곳: core/b/results/20261213/driveinbox-서버로그.md
- 할 일(읽기만, 고치지 않음):
  1. `$RUNNER_ROOT/state/runner_log.jsonl`(또는 서버 실행 기록)에서 12/12 20:40~23:00 사이 drive-inbox 줄(시작·끝·seat·skip 여부)과 **작은 자리(light) 차지 작업** 목록(특히 report-backlog-gemini 20:50, mem_mb 60·timeout 110분 → 작은 자리에 오래 앉았는지)을 표로.
  2. `$RUNNER_ROOT/state/drive_inbox.json`: seen에 두 문서 ID(1MFNKWLGolFOTya1dcsMwtLyvL_weA-Jc67WEbcjI8yk · 1TKtk6_VjyMWHIRR_vZh4rzDEp9E_L5Yagkd9K4Y9HTo)가 언제 들어갔나, unmoved·pending·tries·마지막 오류 한 줄.
  3. `journalctl -u 'seoks-runner@*' --since '2026-12-12 20:50' --until '2026-12-12 23:00' | grep -i 'drive-inbox\|rclone\|rateLimit\|목록 실패'` 요지 10줄 안(토큰·키 줄 빼고).
  4. 판정 한 줄: ① 작은 자리 막힘 ② rclone·드라이브 rate limit(idle의 '목록 실패 — 건너뜀'은 log_skip false라 기록 없이 0을 돌려줌) ③ 작업 멈춤 ④ 그 밖 — 중 무엇.
- 하지 않을 것: jobs.json·runner.py 고치기(판정만 — 고침은 전략실이 정함), 키·토큰 출력.
- 처리: 2026-12-13 01:50 KST API 실행기 — 판정 ④ 실행기 차례 굶주림(20:20~22:57 drive-inbox 시작 0번, 허브·장부 두 잠금+priority 5+21시 몰림), 결과 core/b/results/20261213/driveinbox-서버로그.md
