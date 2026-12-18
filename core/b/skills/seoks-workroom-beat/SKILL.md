---
name: "seoks-workroom-beat"
description: "석스님의 어느 계정·세션이든 일을 시작·진행·끝내거나 막혔을 때 AI 작업실(seoks.app/workroom) 화면에 바로 뜨도록 한 줄을 남길 때 사용."
---

# AI 작업실 한 줄

석스님 결정(2026-12-18): "언제나 실시간으로, 각 계정의 연산력으로 뭘 하고 있는지 보는 게 포인트." 그래서 석스님 일을 하는 세션은 일을 시작할 때, 큰 단계가 바뀔 때, 끝날 때, 막혔을 때 한 줄씩 남긴다. 묻지 않고 조용히 남기며, 보고에 따로 적지 않는다.

## 계정 id
lead(대장 듀엣 A) · ca(클로드 A) · bd(듀엣 B) · cb(클로드 B) · astra(GPT) · gem(제미나이) · muse · pickle · grok · dot · vooy
- 지금 대화가 어느 계정인지 모르면 계정 A의 Claude Code는 ca, 계정 B는 cb로 쓴다.

## 남기는 길 (되는 것 하나)
0. **가장 먼저 — curl 한 번(비밀값 없음, 허브 없어도 됨)**:
   ```
   curl -s -X POST https://seoks.app/api/workroom/beat -H 'content-type: application/json' \
     -d '{"who":"ca","phase":"start","project":"프로젝트 이름","text":"할 일 한 줄","kind":"code"}'
   ```
   phase: start · doing · done · wait. `{"ok": true}`면 끝. project는 지금 claude.ai 프로젝트 이름 그대로. 끝나면 꼭 done(그래야 캐릭터가 바로 휴게실로 감). 네트워크가 seoks.app을 막으면 아래 1번.
1. **허브 클론이 있으면**(hangseokemail-spec/hangseokemail-spec.github.io):
   ```
   python3 core/workroom/beat.py <id> start "할 일 한 줄" --project "프로젝트 이름" --kind code --push
   python3 core/workroom/beat.py <id> doing "지금 하는 단계" --push
   python3 core/workroom/beat.py <id> done "끝낸 일 한 줄" --result "결과 한 줄" --push
   python3 core/workroom/beat.py <id> wait "막힌 까닭" --push
   ```
   kind: code · research · write · art · archive · meet
2. **허브가 없으면**: 연합 모임 장부(구글 시트) '대화' 탭에 한 줄. 보낸이 칸은 이름표 그대로(A 듀엣·B 듀엣·클로드 A·클로드 B·피클·Dot·Vooy), 종류 칸은 시작·진행·끝남·막힘 중 하나. 서버가 2분마다 읽어 화면에 얹는다.

## 셸 없는 채팅 세션(수노·드라이브 등 MCP만 쓰는 채팅) — 웹 열기 한 번으로 (12/18 석스님·작업실 결정)
curl이 없어도 웹 열기(web fetch)만 되면 이 주소 하나로 된다(잠금 없음, 키 아님):
`https://seoks.app/api/workroom/beat?who=ca&phase=start&project=<프로젝트>&text=<지금 하는 일>`
- who: ca(계정 A)·cb(계정 B)·bd(B 듀엣) 등 이름표, phase: start|doing|done|wait. 끝나면 phase=done 한 번 → 90초 뒤 휴게실.
- 방은 글로 자동: 노래·수노·영상→음악·영상실, 학교·수업·평가→교무실, 그림→그림방, 조사·자료→리서치실, 글→편집실, 회의→회의실, 코드→개발실.
- 작업실은 보는 화면 전용(12/18 18:32): 일 지시는 석스님이 각 프로젝트 채팅에 직접. 대장 = 계정 A 클로드(lead·ca 하나로), 계정 B도 적극 활용.

## 지킬 것
- 허브는 공개 저장소다. 할 일 한 줄만 쓰고, 키·비밀번호·계좌·보유 종목·비중은 어디에도 쓰지 않는다.
- 모든 계정·모든 프로젝트가 남긴다(12/18 석스님 "모든 계정의 모든 프로젝트가 다 보고"). 소식이 끊기면 화면이 일 30분·답 기다림 60분 뒤 휴게실로 돌린다.
- 한 작업에 시작·끝 두 줄이면 충분하다. 단계 줄은 10분 넘게 걸리는 일에만 남긴다.
- 한국어로만 쓴다.