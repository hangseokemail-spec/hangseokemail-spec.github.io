# 추억 영상 대본 — 아스트라(기쁨)·제미나이(일상) 받기 (12/20 06:50 B 실행기(즉시))

## 길 사정
- B 클라우드에는 GPT(codex)·제미나이 CLI·키가 없다(06:50 확인) — 아스트라(GPT)에 직접 보낼 길 없음. 허브 일감 통로(agent-tasks)는 01:03 뒤로 결과 0(req `20261220-astra-album-script-joy.json`·`20261220-gem-album-script-daily.json`은 그대로 둠 — 통로가 살아나면 out/에 옴).
- 그래서 **제미나이 앱 채팅 통로**(core/agents/gemchat)로 두 장을 보냄: `gemchat/req/20261220-album-script-daily.md`(일상), `gemchat/req/20261220-album-script-joy.md`(기쁨 — 아스트라 대신, 순서 규칙 아스트라→제미나이). 서버 gemchat-push가 드라이브로, 제미나이 매시간 작업이 처리, gemchat-pull이 `gemchat/out/<id>.md`로.
- 깨움 메일은 안 보냄(석스님 지메일 주소를 이 세션이 모름) — 매시간 작업에 맡김.

## 검사기
`python3 check.py <답.md> joy|daily <내보낼.json>` — n 목록에 있음·중복 없음·q 45↑·장면 24↑·sec 합 90↑·caption 이름·호칭·연도·월 없음. 어긋난 장면은 빼고 하한을 지키면 통과(끝 코드 0), 못 지키면 1(되물음).

## 이어서
덧붙임 일감 `core/b/inbox/20261220-0800-추억영상-대본-받기-이어서.md`(08:00 이후)가 out을 보고 검사·저장.

## 일상 편 — 제미나이 CLI로 다시 받음(12/20 12:11, a-takeover)
- `…daily-3.gemini.md`는 머리말 모델 codex:gpt-6.1-sol(GPT 대리 답) → 제미나이 몫으로 쓰지 않음(참고용으로만 남김).
- 석스님 PC(DESKTOP-KNU9EAT) Remote Control에서 `cli_now.py ask --to gemini --id 20261220-gem-album-script-daily-4`(agy, 기본 모델 — agy가 모델 이름을 돌려주지 않아 'agy'까지만 기록), 166초, 되물음 없음. codex 호출 없음.
- 원문은 JSON 울타리가 없어 울타리만 씌워 `core/agents/tasks/out/20261220-gem-album-script-daily-4.gemini.md`로 기록, 검사 통과(48장면·135.9초) → `script-daily.json`.
- 렌더 전 확인: 64·105번은 원음(audio original)을 전제로 음악을 비움 — 소리 있는지 볼 것.
