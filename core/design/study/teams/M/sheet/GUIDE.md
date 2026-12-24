# 캐릭터 시트 그리는 법 (한 사람 한 장)

목표: `cast/roster.json`의 캐릭터를 SVG 코드로 그린다. 기준은 `nari.js`, `mongto.js`, `kettle.js`, `bawoo.js` 넷이다. 그만큼, 또는 그보다 매력적이어야 한다.

## 파일과 확인
- 묶음마다 `cast/gNN.js` 한 파일만 쓴다. `(function(root){ const T=root.Turn,K=root.Kit,{…}=T; … (root.Cards=root.Cards||{}).<id>={…}; })(window)`. kit.js, one.js 등 함께 쓰는 파일은 고치지 않는다(모자란 도우미는 내 파일 안에 둔다).
- 찍기: `node one-shot.js /tmp/gNN gNN <id>` 한 장, `node one-shot.js /tmp/gNN gNN - 1 "m=1&n=4"` 모음, `"m=2&n=4"` 검은 윤곽. PNG를 열어 **눈으로 보고** 고친다. 캐릭터마다 두세 번은 고칠 각오를 한다.

## 좌표
x는 보는 쪽 오른쪽(= 캐릭터의 왼쪽), y는 위, z는 캐릭터 앞. 발바닥 y=0. 단위는 자유(사람은 다리 길이 1). `ctx.R([x,y,z])`가 yaw만큼 돌린 [X,Y,Z]를 준다(Z가 크면 앞). yaw 0 정면, 90 오른쪽을 본 옆, 180 뒤. 한 번 입체로 정하면 다섯 모습이 저절로 맞는다. 뒤에만 있는 것, 앞에만 있는 것은 Z나 `cy>0`으로 가린다.

## 도우미 (kit.js, turn.js 앞부분을 먼저 읽는다)
- `c=K.ctx(o)` → `{yaw,R,cy,sy,f(표정),p(자세),put(z,svg),done()}`. 부품마다 `c.put(깊이, svg)`, 끝에 `return c.done()`.
- `K.lathe(c, 반지름함수, y0, y1, 앞뒤두께비)` 굴림 몸 → `{d,X(y),surf(방위각,y)}`. `K.prof([[y,r],…위에서 아래로])` 부드러운 반지름 표.
- `K.curve(입체점들,k).map(R)` → `K.tube(P, 반지름들, 색, 그늘색, {edge})` 팔, 다리, 꼬리, 촉수.
- `K.chain(P, 반지름들, 색, 그늘색, {edge,inner})` 끝이 둥글고 앞으로 뻗어도 찌그러지지 않는 관. 팔다리는 tube보다 이것을 먼저 쓴다. 볼록한 덩어리 `solid`, 겉면 천 조각 `patch`는 cast/g03.js, 모자 `hat`과 굽은 등 `blob`은 songhwa.js, 천 `cloth`는 seokyeok.js에서 가져다 쓴다.
- `K.armPts(sg,어깨,길이,{out,fwd}|{elbow,hand})`, `K.shoe(c,발목,{r,len,turn,pitch,col,sole}).g`, `K.hand('rest|open|point|fist|grip',x,y,각도,엄지쪽±1,크기,살,그늘)`.
- `K.head(c,{y,w,up,dn,pw,dep,chin})` → `{d,on,L}`, `K.hair(c,{y,w,top,low:[[방위각,끝높이]…-180~180],col,sh,hi,strands,flare})` → 얼굴보다 먼저 `back`, 다음에 `front`. low 값이 앞머리, 옆머리, 뒷머리 모양 전부를 정한다.
- `K.face(c,on,E)` → `{a,b}` (a는 얼굴에, b는 앞머리 위에). E 칸은 bawoo.js(style:'full'), mongto.js('dot'), kettle.js('led')를 본다. E.s는 얼굴 크기 배수. 얼굴이 특이하면 직접 그려도 되지만 f(lidU, browIn, mouthOpen, mouthCurve, look, tear, fx …)에 반응해야 한다.
- `K.faces([메모 아홉],{표정별 덮어쓰기, tiltK},yaw)` 표정 아홉. `K.turnAt(도,x,y,svg)` 기울이기. `clip(길,안쪽)` 자르기.

## 카드 칸
`{ name, role, draw(o), faces, top(전체 높이), headTop(머리 끝 높이), faceBox:{x?,y,h}(표정 칸 아래 끝 높이와 칸 높이, 얼굴이 칸을 꽉 채우게), bg(연한 바탕), accent, palette:[[이름,밝은색,그늘색]×6~8], marks:[지킬 것 넷, 15자 안팎], hero:{name:'짧은 말', o:{yaw,tilt,face,pose,…}} }`. style은 roster에 적힌 것이 저절로 씌워진다. glow면 `night`(어두운 바탕색)를 준다. ink에서 가는 선이 뭉치면 `thin: .5`로 줄인다. E.col.white, whiteS로 흰자 색을 바꾼다. 옆모습 입은 K.face가 그려 준다(직접 그리면 E.side:0). `o.bust`면 다리를 빼도 된다.

## 잘 그리는 규칙
1. **윤곽이 먼저다.** 검게 칠해도 누구인지 알아야 하고 같은 묶음의 누구와도 겹치지 않아야 한다. roster의 body와 hook을 과장해서 살린다. 나리의 몸에 옷과 색만 바꾸는 것은 실패다. 머리 크기, 어깨 폭, 다리 길이, 무게중심, 자세 버릇을 모두 다르게 한다.
2. 큰 덩어리 하나, 중간 둘, 작은 장식 셋. 장식은 이야기가 있는 것만.
3. 색은 60:30:5에 어두운 색. 캐릭터마다 주된 색을 다르게. 그늘은 오른쪽 아래, 밝은 곳은 왼쪽 위. 그늘색은 색상을 조금 돌린다.
4. 비대칭 하나. 짝짝이 귀, 한쪽 소매, 상처 하나.
5. 나이가 보여야 한다: 아기는 볼과 이마, 십대는 긴 팔다리, 노인은 처진 눈꺼풀, 주름, 굽은 등, 굵은 손마디. 눈 모양도 사람마다 다르게(크기, 간격, 처짐 E.slant, 점눈, 홑꺼풀 등).
6. 여자와 남자를 속눈썹과 리본으로 가르지 않는다. 몸집과 직업은 섞는다. 다른 문화의 옷은 존중해서, 놀림거리로 그리지 않는다.
7. 표정 아홉은 이름을 가려도 구별되게. 몬스터는 귀, 꼬리, 불빛 등으로도 감정을 말한다.
8. 대표 자세(hero)는 그 성격이 한눈에 보이는 동작으로. 차렷 금지.
9. 남의 캐릭터를 닮게 그리지 않는다. 실존 인물 금지. 아이 캐릭터는 단정한 옷.
10. 흔한 실패는 이런 것들이다. 옆모습에 입이나 코가 없음, 표정 칸에서 모자나 뿔이 잘림, 먼 쪽 볼이 얼굴 밖으로 나감, 머리카락과 얼굴 사이 흰 틈, 뒤 모습에 앞 장식이 비침, 장식이 허공에 뜸, 표정 칸에서 얼굴이 작거나 잘림, 짙은 바탕에 짙은 색.
화면 글은 짧고 자연스러운 한국어. 줄표를 쓰지 않는다.

## 게임이나 화면에 넣기

- 한 장만 필요하면 https://seoks.app/core/design/study/teams/M/sheet/ 에서 캐릭터를 열고 맨 아래 「배경 없는 그림 받기」를 누른다. 배경 없는 PNG가 내려온다.
- 여러 장은 이 폴더에서 `node cut.js <나갈 폴더> nari,noodle 1024`로 뽑는다. 묶음은 `g01,g02`, 모두는 `all`이다. Playwright가 있어야 한다.
- 캐릭터마다 15장이 나온다. 대표 자세(`hero`), 다섯 방향(`front` `front34` `side` `back34` `back`), 얼굴 아홉(`face_calm` `face_joy` `face_laugh` `face_trick` `face_surprise` `face_fluster` `face_sad` `face_angry` `face_scared`)이다.
- 온몸 여섯 장은 배율이 같다. `meta.json`의 `foot`을 기준점으로 놓으면 그림을 바꿔 끼워도 발이 흔들리지 않는다.
- 왼쪽을 보게 할 때는 좌우로 뒤집는다. 한쪽에만 있는 표시(반창고, 부러진 뿔)는 자리가 바뀌니 주인공이면 따로 그린다.
- 걷기나 뛰기 같은 움직임 그림은 들어 있지 않다. 필요하면 `cast/`의 그 캐릭터 `draw`에 다리와 팔 값을 넣어 새로 그린다.

## 옛 얼굴로 되돌리기
12/24에 볼의 분홍, 눈의 흰 점, 이유 없는 웃음을 뺐다. 화면에서 한 명을 열고 「고치기 전 얼굴」을 누르면 옛 얼굴이 나온다. 아주 되돌릴 때는 `mood.js` 맨 아래 `OLD_FACE`에 이름을 넣고 `index.html`의 `V`를 하나 올린다. 모음 그림 `cast/thumb.webp`도 다시 만든다.
