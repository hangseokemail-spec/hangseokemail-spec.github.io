# 작업실 — 쉬는 대장 거실로 (12/20 B 실행기(즉시))

## 고친 것
- `workroom/wr.js` `roomOf0()` 끝의 `if (c.m.leader) return 'lead';`(12/18 '대장은 대장실에서 대기')를 뺐다. 이제 쉬는(rest·sleep)·배달(deliver) 대장도 거실, 답 기다림은 대기실. 대장실은 `work` + `kind: 'lead'`(혼자 결정)일 때만 — 분신·동시 일이면 `roomOf()`가 지금처럼 회의실로.
- `workroom/index.html` `wr.js?v=71 → 72`.
- 서버 쪽: `core/workroom/order_api.py` `room_check()`는 이미 rest·wait·sleep·off → 휴게실(거실), 대장 예외 없음 → 고칠 것 없음. `build_state.py`에는 방 고르기가 없음. beat-check rooms와 화면이 이제 같다.

## 검수
- `rest-shot.js`(이 폴더): ca 상태별 갈 방·실제 앉은 곳 — rest→거실 · sleep→거실 · deliver→거실 · wait→대기실 · work(lead)→대장실, 페이지 오류 0. 사진 `shots/ca-*.jpg`(ca-rest.jpg: 오퍼스 A가 거실 소파, 대장실 비어 있음).
- `node core/b/results/20261220/workroom-house3/check.js 60`: float·wall·shut·jump·north·courOut·vanish·pJump·pOther·err 모두 0, stuck 없음.
