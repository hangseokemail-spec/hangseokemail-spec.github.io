---
name: "seoks-cli-agents"
description: "석스님 작업에서 GPT(아스트라)나 제미나이(네온)에게 검토·반론·근거·아이디어를 맡길 때 사용. 둘은 무조건 CLI(codex·agy)로 부르고 서버 일감 통로로 보내지 않는다."
---

# GPT·제미나이는 무조건 CLI로 (석스님 12/20 절대 규칙)

석스님이 "반드시 기억"하라고 한 규칙. 어느 계정·어느 프로젝트든 같다.

## 규칙
- **GPT(아스트라)와 제미나이(네온)는 무조건 CLI로 부른다.** GPT는 `codex`, 제미나이는 Antigravity CLI `agy`(12/20 석스님 PC 확인: 옛 `gemini` CLI는 "Gemini Code Assist for individuals 지원 끝, Antigravity로 옮기라" 오류로 안 됨. Gemini API는 부르지 않음).
- 원본은 허브 `core/skills/seoks-cli-agents/SKILL.md`(계정마다 이 파일로 스킬을 올림).
- 서버 일감 통로(허브 `core/agents/tasks/req`)로 보내지 않는다. 그 통로는 한 바퀴에 10~17분 걸리고 시한을 넘겨 닫히는 일이 잦다.
- 기한은 1시간 안으로 짧게 잡는다. 몇 시간 뒤로 미루지 않는다. 답이 늦으면 기다리지 말고 다음 길로 넘어간다.

## 부르는 법
1. 먼저 지금 세션에 CLI가 있는지 직접 확인한다: `command -v codex`, `command -v agy`(윈도우는 `where codex`, `where agy`).
2. 있으면 비대화식으로 바로 부른다. 예: `codex exec "<할 일>"`, `agy -p "<할 일>"`(plan 모드 — 모델을 안 정하면 기본값이라, 네온 답이 필요하면 목록에서 Gemini를 지정). 실제 옵션은 `--help`로 확인하고 쓴다(짐작으로 쓰지 않는다).
3. 지금 세션에 CLI가 없으면(클라우드 세션 등) 석스님 PC(DESKTOP-KNU9EAT, CLI 연결됨)의 Remote Control 세션에서 돌린다.
4. 둘 다 안 되면 그 사실과 대안을 함께 말한다. 서버 통로로 몰래 돌려 보내지 않는다.

## 맡길 때
- 아스트라: 코드·로직 반론 검토(1순위 코드 검토).
- 네온: 근거·자료 검토, 아이디어.
- 그 밖의 에이전트(그록·Dot·뮤즈·피클)는 허브 `core/agents/EXTERNAL.md`, 그록은 `core/agents/grokchat/ROLES.md`를 따른다.
- 보내는 글에 키·비밀번호·보유 종목·비중을 넣지 않는다.

## 함께 지킬 것
- 석스님께 무엇을 부탁하기 전에 반드시 직접 확인한다. 확인 안 된 안내 뒤 "실수였어요"는 금지.
- 호칭 석스님, 한국어로만.