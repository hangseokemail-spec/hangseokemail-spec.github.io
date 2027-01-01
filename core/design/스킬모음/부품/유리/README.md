# 유리 부품 (iOS 26·27의 리퀴드 글래스)

`glass.js`와 `glass.css` 두 파일만 붙인다. React도 설치도 필요 없다. [보기.html](보기.html)에서 눌러 본다.

**먼저 볼 것**: 유리 효과는 12/24에 석스님이 물리신 적이 있다. 앱에 넣으려면 새 말씀을 받거나 시안을 먼저 보여 드린다.

## 쓸 곳과 쓰지 않을 곳
| 쓴다 | 쓰지 않는다 |
|---|---|
| 사진, 지도, 게임, 영상 **위에 떠 있는** 단추와 메뉴 | 흰 바탕. 휠 것이 없어 흐릿한 테두리로만 보인다 |
| 켜고 끄기, 밀대처럼 만지는 것 | 읽는 글, 표, 숫자, 목록의 칸 |
| 한 화면에 몇 개 | 유리 위에 또 유리 |

신문과 금융 화면은 흰 바탕에 글과 숫자라서 맞지 않는다.

## 붙이는 법
```html
<link rel="stylesheet" href="glass.css">
<div id="stage" style="height:600px">
  <img id="bg" src="사진.webp" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover">
  <button data-glass="button">열기</button>
  <button data-glass="button" data-tint="#0a5fd8">가장 중요한 단추</button>
  <span data-glass="switch"><input type="checkbox" role="switch" aria-label="소리"></span>
</div>
<script src="glass.js"></script>
<script>
  var stage = Glass.stage(document.getElementById('stage'), { backdrop: document.getElementById('bg') });
</script>
```
| `data-glass` | 안에 넣는 것 | 알아 둘 것 |
|---|---|---|
| `button`, `card` | 글이나 아이콘 | 카드는 작은 것만 |
| `drop` | `<i>아이콘</i><b data-done="저장됨">저장</b>` | `el.work`에 Promise를 돌려주는 함수를 넣으면 그 일이 정말 끝난 뒤 글이 바뀐다 |
| `switch`, `slider` | `<input type="checkbox">`, `<input type="range">` | 값은 원래 input에서 읽는다 |
| `tabs` | `<button>` 여럿, 고른 것에 `aria-checked="true"` | `pick` 신호의 `detail`이 고른 번호 |
| `menu` | `<button>`과 `<div role="menu">` | 오른쪽 끝에 맞춰 왼쪽으로 펼친다. 화면 왼쪽에 두면 잘린다 |
| `lens` | 비움 | 끌어서 옮기는 돋보기 |

- 모양 바꾸기: `stage.set({ bend: 1, blur: 7, split: .5, tint: .2, guard: true })`(휨, 흐림, 무지갯빛, 진하기, 글자 지킴이).
- 바탕 바꾸기: `stage.backdrop(새그림)`. 유리가 비출 그림만 바뀐다. 화면 뒤의 그림은 앱이 직접 바꾼다. 게임이나 영상이면 `stage.backdrop(canvas, true)`.
- 자리를 바꾸거나 단추를 더하면 `stage.add(el)`과 `stage.fit()`. 화면을 없앨 때는 `stage.destroy()`.
- 바탕은 `object-fit: cover`에 가운데 맞춤이어야 유리 안팎의 그림이 이어진다.
- `data-tint`는 `#0a5fd8`처럼 적는다. 밝은 색을 넣으면 글자가 짙은 색으로 바뀐다.
- 메뉴 항목에는 `role="menuitem"`, 돋보기에는 `tabindex="0"`를 붙인다. 돋보기는 방향키로도 움직인다.
- 다른 유리 위에 겹치는 단추에는 `data-over`를 붙인다.

## 안 되는 것
- **비추는 것은 바탕으로 준 그림 하나뿐이다.** 그 위에 얹은 HTML 글은 유리에 비치지 않는다. 비춰야 하면 canvas에 그려 바탕으로 준다.
- 바탕 그림은 같은 주소에 있거나 CORS를 허락해야 한다. 아니면 읽지 못해 휘지 않는 흐린 유리로 바뀐다. 이때 돋보기는 사라진다.
- three.js 같은 WebGL 게임 화면은 `preserveDrawingBuffer: true`로 만들어야 할 수 있다. 게임에 붙여 보지는 않았다.
- 움직이는 바탕은 영상을 멈춰도 쉬지 않고 그린다. 멈추면 `stage.backdrop(그림)`으로 바꾼다. 아이패드에서 게임이 느려지지 않는지 먼저 잰다.

## 확인한 것 (2027-01-01)
- **사파리 엔진(WebKitGTK)과 크롬에서 같은 모양**으로 휜다. 흔히 쓰는 길(`backdrop-filter: url()`)은 사파리 엔진이 된다고 답하면서 실제로는 아무것도 그리지 않는다. [사파리-견주기.png](사파리-견주기.png) 왼쪽 둘이 크롬, 오른쪽 둘이 사파리 엔진이고, 각각 첫 칸이 휨, 둘째 칸이 흐림이다.
- 글자와 바탕의 밝기 차이: 바탕 넷과 유리 모양으로 만든 열 가지를 멈춘 화면에서 찍어 글자 자리의 점을 쟀다. 가장 낮은 값이 4.9배였다(기준 4.5배). 보기 화면에 나오는 숫자는 이것과 달리 바탕 그림으로 미리 셈한 값이다. 움직이는 동안은 0.4초마다 다시 셈한다.
- 바탕이 멈춰 있으면 움직임이 끝난 뒤 그리지 않는다. 누르는 곳은 모두 44px 이상.
- 그래픽이 끊겼다가 돌아올 때, 손가락 끌기가 도중에 끊길 때 글자와 값이 남는지 크롬에서 일부러 끊어 봤다.
- 집 컴퓨터(RTX 4060) 크롬에서 움직이는 게임 바탕이 1초에 56장. 화면 자체가 59장까지인 모니터다.
- 두 번째 의견(1판을 보고 매김, 미감/실용/요즘다움/석스 원칙): 네온 8/7/8/9, 아스트라 7.5/6/8/7. 아스트라는 견본은 합격, 앱에는 아이패드 실물을 본 뒤에 넣자고 했다. 지적을 받아 고친 것이 지금의 2판이다.
- **아이패드 실물의 속도와 모양은 재지 못했다.** 보기 화면 오른쪽 아래에 그 기기의 값이 나온다.
