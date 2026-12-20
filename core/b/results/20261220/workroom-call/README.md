# 작업실 — 일 넘김 빛 점선 → 대장 전화 (12/20 09:49~09:53 B 실행기(즉시))
석스님 09:41 "이상한 화살표 … 대장만 쓸 수 있는 스킬로 … 대장이 누군가에게 전화하는 느낌".

## 바꾼 것 (`workroom/wr.js` `fx()`·`phoneCall()`·`tickChar`, `wr.css` `.ch .ph`, index.html 꼬리표 wr.js v74·wr.css v63)
- 빛 점선 곡선 `handLine()`과 날아가는 종이(`fly('doc')`)를 일 시작에서 뺐다(`.hline` CSS도 지움).
- 시킨 사람(asker)이 **대장**(roster `leader:true`, 지금 ca)일 때만: 대장이 그 자리에 2.4초 멈춰 'talk' 동작 + 귀에 📱(흔들림), 받는 친구 머리 위에 흰 동그라미 📞가 2초 흔들린 뒤 일어나 정해진 길로 그 방에 간다. 선·화살표 없음. 대장이 이미 통화 중이면 겹쳐 걸지 않음.
- 대장 아닌 동료가 시킨 일·바깥 편지는 지금처럼 배달원 종이 편지(courierBring → 우편실).
- 스스로 정함: 전화 칸 그림을 새로 만들지 않고 기존 'talk' 칸 + 전화기 그림 글자로 — 아틀라스에 전화 칸이 없지만 즉시 회차는 힉스필드 그림 받기가 403(CHANNEL 12/19 실측)이고, 작은 지도(44px)에서는 손에 든 전화기 표시만으로 통화로 읽힘. 크레딧 0.

## 검수
- `check.js 60`: float·wall·shut·jump·two·north·courOut·empty·lampBad·vanish·pJump·pOther 모두 0, 오류 0, **빛 점선(hline) 0**, 대장 통화 3·울림 3, 대장 아닌 전화(callBad) 0. check.js에 hline·call·ring·callBad 셈을 더함.
- 사진: `1-대장-통화.jpg`(오퍼스 A 귀에 📱), `2-받는친구-울림.jpg`(아스트라 머리 위 📞). 다시 찍기 `call-shots.js`.
