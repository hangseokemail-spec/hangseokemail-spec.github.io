# 작업실(seoks.app/workroom) — GitHub 조사: 에이전트 모니터링·가상 사무실 아이디어

조사일 2026-12-18 · 검색어 15개 · README 25개 정독(코드는 실행 안 함) · mr-mak-workspace 제외
별 수는 조사 당일 기준.

## 1) 저장소 표

| 이름 | 별 | 한 줄 요약 | 빌릴 핵심 아이디어 |
|---|---|---|---|
| [generative_agents](https://github.com/joonspk-research/generative_agents) | 22.5k | 스탠퍼드 '생성형 에이전트' 마을 원조 | 하루 일과 요약(기억→회고) |
| [cft0808/edict](https://github.com/cft0808/edict) | 17.2k | 三省六部 12 에이전트 + 실시간 칸반 | 심장박동 배지 🟢정상🟡멈춤🔴경고 + 5단계 흐름 타임라인 |
| [a16z-infra/ai-town](https://github.com/a16z-infra/ai-town) | 10.9k | AI 캐릭터가 사는 픽셀 마을 키트 | 캐릭터 머리 위 말풍선 |
| [pixel-agents-hq/pixel-agents](https://github.com/pixel-agents-hq/pixel-agents) | 10.7k | 터미널 에이전트를 픽셀 직원으로 | 남은 컨텍스트를 캐릭터별 '체력바'로 |
| [smtg-ai/claude-squad](https://github.com/smtg-ai/claude-squad) | 9.0k | 여러 CLI 에이전트를 tmux로 관리 | 세션 목록 한 줄 상태(작업/대기/준비) |
| [Claude-Code-Usage-Monitor](https://github.com/Maciek-roboblog/Claude-Code-Usage-Monitor) | 8.8k | 사용량 실시간 감시·소진 예측 | 소모 속도로 '언제 바닥나나' 예측 |
| [rullerzhou-afk/clawd-on-desk](https://github.com/rullerzhou-afk/clawd-on-desk) | 6.9k | 에이전트에 반응하는 데스크톱 펫 | 상태 12종 애니메이션, 하위 에이전트 수에 따라 저글링 |
| [ringhyacinth/Star-Office-UI](https://github.com/ringhyacinth/Star-Office-UI) | 7.6k | 픽셀 사무실 상태판(HTTP로 상태 전송) | 상태 6종을 방 구역으로 자동 이동 + '어제 일지' 카드 |
| [openclaw-mission-control](https://github.com/abhi1693/openclaw-mission-control) | 4.1k | 에이전트 배정·관리 대시보드 | 작업 흐름 관제 화면 구성 |
| [graykode/abtop](https://github.com/graykode/abtop) | 3.9k | 에이전트용 btop(터미널) | 세션별 컨텍스트 %·한도 막대, 색약용 테마 |
| [patoles/agent-flow](https://github.com/patoles/agent-flow) | 1.9k | 클로드 코드 실행을 노드 그래프로 | 일 갈라짐/돌아옴을 선으로 그리기 + 타임라인 |
| [disler/…multi-agent-observability](https://github.com/disler/claude-code-hooks-multi-agent-observability) | 1.6k | 훅 이벤트 → POST → 실시간 타임라인 | '라이브 펄스' 막대 차트(1·3·5분) + 2중 색 테두리 |
| [GreenSheep01201/claw-empire](https://github.com/GreenSheep01201/claw-empire) | 1.5k | CEO 책상에서 여러 AI 회사 운영 | 끊긴 '작업중' 상태 자동 정리 |
| [Agentshire/Agentshire](https://github.com/Agentshire/Agentshire) | 1.3k | 에이전트=3D 마을 NPC | 날씨 12종·낮밤 6구간, 완료 불꽃놀이·오류 번개 |
| [hoangsonww/Claude-Code-Agent-Monitor](https://github.com/hoangsonww/Claude-Code-Agent-Monitor) | 1.3k | 로컬 에이전트 관제실(칸반·비용) | 부모-자식 위임 트리, 비용 표시 |
| [pixtuoid/pixtuoid](https://github.com/pixtuoid/pixtuoid) | 620 | 터미널 속 아늑한 픽셀 사무실 | 도구별 모니터 빛 색, 토큰만큼 쌓이는 종이 더미 |
| [W17ant/Claude-Office](https://github.com/W17ant/Claude-Office) | 467 | 아이소메트릭 픽셀 사무실(훅 연동) | 월급·전기·기억 계량기, 배포 실패 시 사무실이 빨개짐, 계절 장식 |
| [harishkotra/agent-office](https://github.com/harishkotra/agent-office) | 447 | 스스로 사람 뽑는 AI 팀 사무실 | 행동 이모지 말풍선(💻💬😌🔧) |
| [JuniorXcoder/hermes-virtual-office](https://github.com/JuniorXcoder/hermes-virtual-office) | 196 | 부서별 책상이 있는 3D 사무실 | 상태 우선순위표(회의>대화>작업>검토>휴식), 부르는 쪽이 걸어감 |
| [weixijia/mas-office](https://github.com/weixijia/mas-office) | 145 | 팀을 보고 조종하는 사무실 + 이벤트 규약 | '나를 기다림' 한 곳에 모으기 |
| [herdr-world](https://github.com/IvoryHeart/herdr-world) | 128 | 사무실·트리·그래프·공간 4가지 보기 | 같은 자료를 보기만 바꿔 보여 주기 |
| [vitormenoli/agent-office-3d](https://github.com/vitormenoli/agent-office-3d) | 114 | 훅으로 움직이는 3D 사무실 | '정직한 상태': 소식 없음=모름, 오류는 진짜 실패만 |
| [officepals](https://github.com/guluguludog0-commits/officepals) | 104 | 기다리게 하면 파업하는 3D 동료들 | 막힌 시간에 따라 손들기→땀→연기→파업 |
| [caglarutkuguler/cubicle](https://github.com/caglarutkuguler/cubicle) | 67 | 의존성 없는 픽셀 사무실(JSON 피드) | 막힘 카드에 '무엇을 기다리는지' 한 줄 + 언제부터 |

## 2) 바로 쓸 아이디어 TOP 12

| # | 아이디어 · 출처 | 무엇이 좋은가 | 우리 화면 어디에·어떻게 | 난이도 |
|---|---|---|---|---|
| 1 | **상태→방 자동 이동 + 우선순위표** · Star-Office, hermes | 다른 곳을 보지 않아도 '어디 있나'로 상태가 읽힘 | 막힘>회의>작업>휴식 순으로 위치를 정함. 끝=휴게실, 막힘=자기 자리에서 손 들기, 같은 일 2명 이상=회의실. 일 종류 필드로 리서치실·그림방·방송실을 고름 | 하 |
| 2 | **막힘 단계적 고조** · officepals, cubicle | 소리 없이도 오래 막힌 순서가 보임 | 막힘 0~5분 손 들기 ✋, 5~20분 땀💧과 방 모니터 노란 테두리, 20분 넘으면 연기💢와 빨간 깜빡임. 오른쪽 맨 위 '기다리는 중' 카드에 '무엇을 기다리는지' 한 줄과 경과 시간, 오래된 순 정렬 | 하 |
| 3 | **정직한 상태(소식 없음 ≠ 오류)** · agent-office-3d, claw-empire, edict | 거짓 '작업중'과 거짓 경보를 막음 | 마지막 POST 후 15분이 지나면 캐릭터를 반투명 회색 '소식 없음 💤'으로. 2시간이 지나면 자동으로 휴게실로 보냄. 이름표 옆 점 🟢🟡⚪. 시험용 가짜 자료는 '시험 자료' 띠를 붙임 | 하 |
| 4 | **모니터 빛 = 일 종류** · pixtuoid | 방 9개를 색으로 한 번에 읽음 | 책상 모니터 빛: 리서치 청록, 코딩 파랑, 글 초록, 그림 분홍, 영상·음악 보라, 브라우저 주황. POST에 kind 필드 하나만 추가 | 하 |
| 5 | **연산 계량기 + 바닥 예측** · Usage-Monitor, Claude-Office, abtop, pixel-agents | 한 계정에만 몰려 소진되는 일을 미리 막음 | 캐릭터 발밑에 주간 사용량 링(초록→주황→빨강), 오른쪽 숫자 카드에 '클로드 A: 목 14시 바닥 예상'. 사용량 POST가 없는 계정은 '모름'으로 표시 | 중 |
| 6 | **일 넘김 선** · agent-flow, hermes(부르는 쪽이 걸어감) | 대장이 누구에게 무엇을 맡겼는지 보임 | POST에 from/to를 넣으면 방과 방 사이에 빛 점선이 3초 흐르고, 받는 쪽 머리 위에 📨. 끝나면 반대 방향으로 초록 선이 돌아옴. 오늘 넘긴 횟수는 대장실에 작게 | 중 |
| 7 | **하위 일꾼 꼬마** · officepals, clawd-on-desk | 병렬 작업 수가 직관적으로 보임 | 계정이 하위 에이전트를 띄우면 작은 분신이 옆에 나타남(3개 넘으면 '×5' 숫자). 끝나면 사라짐 | 하 |
| 8 | **라이브 펄스 띠** · disler | 지금 사무실이 바쁜지 한가한지 한눈에 | 아래 상태 줄 바로 위에 높이 20px 띠를 두고 최근 30분 POST를 계정 색 막대로. 막힘은 빨간 점 | 중 |
| 9 | **일 한 건의 마디 타임라인 + 어제 일지** · edict, Star-Office | 끝난 일의 흐름이 남고 아침에 훑어보기 좋음 | 칸반 카드를 누르면 시작→진행→막힘→끝 마디와 걸린 시간. 아침 6시에 '어제 한 일' 카드(계정별 끝 N건, 막힘 N건) | 중 |
| 10 | **완료·오류 이펙트** · Agentshire, Claude-Office | 바뀐 순간을 놓치지 않음 | 끝이면 그 방에 작은 폭죽 1초. 막힘이 처음 생기면 번개⚡ 한 번. 3명 이상 막히면 지도 가장자리가 붉게 숨 쉼 | 하 |
| 11 | **같은 일 같은 색 + 2중 테두리** · pixtuoid, disler | 누가 같은 프로젝트를 하는지 보임 | 이름표 바깥 테두리는 계정 색, 안쪽 띠는 프로젝트 색. 칸반 카드에도 같은 규칙 | 하 |
| 12 | **계절·명절 장식 + 날씨 6구간** · Claude-Office, Agentshire, pixtuoid | 매일 보고 싶은 화면이 됨(정보 방해 없음) | 원주 날씨에 맞춰 창밖에 비·눈, 새벽·아침·낮·노을·저녁·밤 6단계 빛. 12월 트리, 설날 등 장식 1~2개만 | 하 |

## 3) 피해야 할 것

1. **명령·조작 기능을 섞지 말 것**: 대부분의 저장소(claw-empire, cubicle, CCAM, Claude-Office)가 결국 실행·승인 버튼을 붙여 복잡해졌습니다. 우리는 '보기 전용'을 지켜야 화면이 단순하고 POST 토큰이 새도 위험이 작습니다.
2. **LLM이 움직이는 자율 연출은 쓰지 말 것**(ai-town, generative_agents, agent-office, Agentshire 'Soul 모드'): 토큰을 쓰고, 실제 상태와 무관한 잡담·산책이 진실을 흐립니다. 위치와 동작은 POST만 보는 규칙(상태 기계)으로 정합니다.
3. **정보 과잉과 남의 그림 가져오기를 피할 것**: 도구 호출 로그를 줄줄이 흘리기, 1인칭 걷기(agent-office-3d), 미니게임 같은 것은 아이패드 한 화면에서 한눈에 보기를 깹니다. 또 Star-Office 그림(비상업 전용), Dunder Mifflin 팬아트, LimeZu·Metro City 에셋은 가져오지 말고 우리 캐릭터만 씁니다.

## 부록: POST 한 줄에 더하면 좋은 필드(위 아이디어용)
`kind`(리서치/코딩/글/그림/영상/브라우저) · `to`·`from`(일 넘김) · `waiting_on`(막힘 이유 한 줄) · `project` · `usage_pct`(있으면) · `subagents`(숫자)
