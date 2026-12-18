---
name: seoks-workroom-beat
description: 석스님의 어느 계정(A·B 모두)·어느 프로젝트 세션이든 일을 시작·진행·끝내거나 막혔을 때 AI 작업실(seoks.app/workroom) 화면에 바로 뜨도록 한 줄을 남길 때 사용.
---

# AI 작업실 한 줄 (모든 계정·모든 프로젝트 공통, 12/18 석스님 "모든 계정의 모든 프로젝트가 다 보고")

일을 받으면 시작 때 start, 큰 단계마다 doing, 끝나면 반드시 done, 막히면 wait 한 줄을 작업실에 남긴다. 묻지 말고 조용히 남기고 보고에 따로 적지 않는다. 프로젝트 이름은 그 claude.ai 프로젝트 이름 그대로.

## 계정 id
lead(대장 듀엣 A) ca(클로드 A) bd(듀엣 B) cb(클로드 B) astra gem muse pickle grok dot vooy — 모르면 계정 A는 ca, 계정 B는 cb.

## 남기는 길 (되는 것 하나)
1. **가장 쉬운 길 — curl 한 번(비밀값 없음)**:
   curl -s -X POST https://seoks.app/api/workroom/beat -H "content-type: application/json" -d '{"who":"ca","phase":"start","project":"프로젝트 이름","text":"할 일 한 줄","kind":"code"}'
   phase: start|doing|done|wait · kind: code|research|write|art|archive|meet. 글 140자, IP당 시간 60번.
2. seoks.app을 못 열면(허용 호스트에 없음) 허브 클론에서 `python3 core/workroom/beat.py <id> <phase> "한 줄" --project P --push`.
3. 허브도 없으면 연합 장부 '대화' 탭에 한 줄(종류 칸: 시작·진행·끝남·막힘).

## 지킬 것
- 할 일 한 줄만. 키·비밀번호·계좌·보유 종목·비중·아이 개인 정보는 쓰지 않는다.
- 작은 일은 시작·끝 두 줄, doing은 10분 넘는 일에만. 한국어로만.
- 화면 규칙: done이면 바로 휴게실, 소식이 끊기면 일 30분·회의 30분·답 기다림 60분 뒤 휴게실로.
