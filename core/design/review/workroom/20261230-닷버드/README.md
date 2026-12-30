# 닷과 버드 3D

전략팀의 움직임 틀(PR 801, ab115a9407)에 맞춘 몸 둘과 재질 하나다. 둘 다 바닥에서 움직인다. 지금 그림을 보고 코드로 만들었고 새 그림은 쓰지 않았다.

| 파일 | 내용 |
|---|---|
| dot.glb | 면 6,228개, 139KB |
| bird.glb | 면 12,784개, 275KB |
| 닷버드재질.js | `dotSkin`, `birdSkin`. 몸재질.js와 같은 `face()`를 쓴다 |
| 닷버드-한장.jpg | 앞, 비스듬히, 옆, 뒤, 다닐 때, 네 기분, 앉기 |
| 상황실크기.jpg | 한 칸 150픽셀에서 병아리와 견준 것 |
| 만들기/ | 몸을 굽는 코드(`node build.mjs <폴더>`)와 시험 화면 |

## 넣는 법

```js
import { dotSkin, birdSkin } from './닷버드재질.js';
glbBody('body/dot.glb',  { name: 'dot',  mat: dotSkin });
glbBody('body/bird.glb', { name: 'bird', mat: birdSkin, wing: true });
```

`radius`는 적지 않아도 된다. hip이 바닥에서 공 반지름(0.355)만큼 위에 있다.

## 뼈

- **닷**: hip(공 한가운데), ball, body, head, face, tail0~2. face는 head 아래에 달았다. hip에 바로 달면 고개를 숙이거나 갸웃하는 값이 눈에 전해지지 않기 때문이다. body와 head도 자리가 공 한가운데라서 고개를 돌려도 눈이 공에서 떨어지지 않는다. tail0~2는 더듬이다. 팔, 다리, 귀, 안경 뼈는 없다.
- **버드**: hip, body, head, earL/R, armL/R, handL/R, legL/R, footL/R, tail0~2는 앞선 캐릭터와 같다. foreL/R, tail3, glasses는 없다. 귀, 팔, 손 뼈는 자리만 있고 붙은 살이 없다.
- **버드의 날개**는 wingL/R이라는 뼈를 따로 두었다. 팔 뼈에 붙이면 생각하거나 글을 쓸 때마다 날개가 들리기 때문이다. 이 뼈는 재질이 움직이므로 전략팀이 더 할 일은 없다.

## 기분

얼굴 이름은 앞선 캐릭터와 같다(calm, joy, hello, think, sleepy, drowsy, yawn, hurt).

| 기분 | 닷 | 버드 |
|---|---|---|
| 기쁨 | 반달 눈 | 웃는 눈, 벌린 입, 날개 파닥 |
| 고민 | 눈이 위로 가고 갸웃 | 눈길이 위로 가고 갸웃 |
| 졸림 | 눈이 가늘어지고 빛이 흐려짐 | 감은 눈 |
| 막힘 | 눈이 작아지고 좌우로 흔들림 | 찡그린 눈 |

버드가 앉아 몸이 낮아지면 발은 그리지 않는다. 방 밝기를 바꾸는 `mat.color`도 그대로 듣는다.

## 볼 것

- 둘 다 물건을 쥘 손이 없다. 잔, 책, 수첩을 드는 행동(sip, read, write, hold)은 빼 주기를 권한다.
- 앞선 재질과 셰이더가 섞이지 않게 `customProgramCacheKey`를 넣었다. 지우면 닷의 무늬가 버드에 입혀진다.
- 실제 아이패드와 사파리에서는 보지 못했다.
