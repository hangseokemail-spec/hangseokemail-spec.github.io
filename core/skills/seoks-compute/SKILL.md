---
name: "seoks-compute"
description: "석스님 일을 새로 시작하거나 큰 작업(협의체·코드 개편·조사·검수·시험)을 짤 때, 계정 A(본진)·B·GPT·제미나이·서버 API에 연산을 나누고 주간 사용량이 한 곳에서 바닥나지 않게 할 때 사용."
---

# 연산 배분 — 계정 A는 본진, 나머지는 A의 연산 보조

> 판 2026-12-22 · 원본: 허브 `core/skills/seoks-compute/SKILL.md`. 계정에 저장된 사본을 읽고 있다면, 열 수 있을 때 원본(허브 또는 https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/skills/seoks-compute/SKILL.md)의 판 날짜를 보고 더 새것이면 그 글을 따른다. 못 열면 이 글대로 한다.

석스님(12/8): "하나만 다 써서 거기서 돌아가는 일이 멈추지 않도록 … 계정 A를 메인으로, 다른 계정들은 이 계정을 위한 연산 보조 장치로 적극 활용해." · (12/9): "2가지 상위 연산 모델은 너랑 능력치가 비슷하니 … 기획이나 코드 검토, 아이디어 차용, 자료 분석, 소스 검색 등 다양한 분야에서 적극 활용해봐" · (12/20): "각자 잘하는 쪽으로 … 한쪽에 몰아서 쓰지 않고 골고루 … 클로드가 기획 … 내가 특정한 일은 다른 아이를 기획으로."

**누가 무엇을 맡는지의 표·순위·기준은 여기 옮겨 적지 않는다** — 정본은 허브 `core/compute/README.md`(기계용 `strengths.json`), 그때그때 규칙은 `core/agents/COMPUTE_NOTICE.md`, 돈은 `core/agents/api_budget.json`.

## 새 일을 받으면
1. **공지·계기판**: `COMPUTE_NOTICE.md` → `python3 core/tools/compute.py status`. '실측 없음'이 붙은 줄의 남은 양은 **모르는 것으로 본다**(추정이라 넉넉해 보여도 여유로 치지 않는다).
2. **쪼개기·고르기**: 일을 종류로 나눠 조각마다 `python3 core/compute/pick.py pick <일 종류> [--lead <석스님이 정한 AI>] --oid <지시 번호> --log`. 고르는 도구는 이것 하나다(`compute.py pick`은 쓰지 않는다). 나온 `- 배정: …` 줄을 일감에 그대로 붙인다.
3. **보내기**
   - GPT·제미나이 → **CLI만**. 스킬 seoks-cli-agents 순서대로(`pick.py`가 다른 길을 알려 줘도 그 스킬이 먼저).
   - 계정 B → `core/signal/a-takeover/inbox/`(틀 `core/b/CHANNEL.md` 2절, `- 목표:`·`- 마감:`·상한 %·원천 호출 몫 꼭).
   - 정해진 틀의 반복 → 서버 Claude API(일감에 `- 실행: API`). 기계적인 일 → 서버 코드(토큰 0).
   - 바깥 에이전트 → `core/agents/EXTERNAL.md`·`PLAYBOOK.md`.
4. **적기**: 보낸 뒤·끝난 뒤 `compute.py spend <A|B|C|D> <%> "<일>"`. 소모 눈금은 `core/agents/CAPACITY.md`.

원칙: **A는 생각하고, 나머지는 손발.** 같은 일을 두 줄에 주지 않는다(교차 확인만 예외 — '교차' 표시). 배분은 석스님께 묻지 않는다.

## 남은 양은 석스님께 묻는다 (12/8 14:01 "필요할 때마다 말해, 내가 남은 양을 줄 테니")
큰 작업을 나누기 전 · 추정 남은 양 30% 아래 · 리셋 하루 전 · 마지막 실측이 3일 넘었을 때 한 줄로 "A·B 남은 % 알려 주세요". 받으면 `compute.py read <줄> <쓴 %> --by 석스님`. 제미나이 남은 양은 서버가 3시간마다 스스로 읽으니 묻지 않는다.

## 아끼는 규칙
- **A 보호선**: 남은 양 25% 아래면 새 큰 일을 받지 않는다(예약·석스님 대화·급한 화면만). 주말 몫이 남도록 주중에 절반을 넘기지 않는다.
- **B**는 목요일 07:00 리셋 전에 다 쓴다 — 48시간 안에 15% 넘게 남았으면 미뤄 둔 일을 당긴다.
- **두 번째 시각 한 번**(12/8 17:09): 코드 50줄↑·서버·돈·키·발행 경로, 석스님께 내는 숫자·계획·글은 `core/tools/second_opinion.py ask --kind code|fact|plan|polish`(CLI로 돈다). 받을 것은 받고 나머지는 까닭 한 줄 — 되묻지 않는다. CLI가 없으면 seoks-cli-agents 순서로.
- **협의체**에는 GPT·제미나이 각 1자리 이상(잘하면 2~3). 최종 판단은 클로드.
- 제미나이·GPT 결과를 쓴 뒤에는 `python3 core/agents/gemini_eval.py verdict <id> <채택|부분|버림> "<까닭>"`로 성적을 남긴다.
- 이미 받은 조사·결과를 먼저 본다. 남는 양을 채우려고 의미 없는 일을 만들지 않는다.
- 한 줄이 바닥나면 `pick.py`가 주는 다음 순위로. A가 바닥나면 발행 시각이 있는 예약만 남기고 석스님께 한 줄.

키·보유 종목·비중·법률·건강·가족 본문은 다른 AI에게 보내지 않는다. 허브를 못 붙이는 세션은 이 규칙만으로 정하고 소모 어림을 전략실 편지로 남긴다.

원본: 허브 `core/skills/seoks-compute/SKILL.md`. 12/22 전의 줄별 표·바닥 대처표는 `core/compute/README.md`와 git 이력에 있다.
