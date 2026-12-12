# core/ui — 모든 앱이 같이 쓰는 화면 부품

| 파일 | 하는 일 |
|---|---|
| `textfit.js` | 본문 글자 맞춤 — 양쪽 정렬 + 줄마다 글자 사이 고르게(석스님 2026-12-10 17:19, 규칙 `core/WRITING.md` 3절 '문단 짜임') |
| `test_textfit.mjs` · `fixture.html` | 헤드리스 크롬 시험 |
| `audit_textfit.py` | 화면 검사 — 여러 줄 글 상자 가운데 양쪽 끝이 안 맞는 자리를 셀렉터별로 셈. 브리프 7탭 × 세로·폰(`--sizes 세로,가로,폰`, 다른 화면 `--url /seokonomy/`). '들쭉 0'이 끝낸 조건(12/12) |

## 붙이기 — 한 줄
```
<!-- 글자 맞춤(양쪽 정렬 + 줄마다 글자 사이 고르게) — 공용 core/ui/textfit.js, 지우지 마세요 -->
<script src="/core/ui/textfit.js?v=4" data-all defer></script>
```
- **`data-all`이 기본(12/12 석스님 "모든 부분")**: 제목(h1~h6)·표 칸·`summary`·글을 직접 가진 `div`까지 두 줄 넘는 글은 전부 다듬는다. 50자 안 글·왼쪽 정렬 좁은 칸·영어 글도 예외 없음, 줄마다 자간 상한 0.12em(글자 24개 폭 안 칸은 0.15em), 글자 26개 폭 안·15px 이하 글(달력 칸 등)은 글자에서 줄을 바꿈. `data-all` 없이 붙인 옛 줄은 본문(p·li·dd)만.
- seoks.app 아래 앱은 위 주소 그대로, 다른 주소(게임 서버 등)는 `https://seoks.app/core/ui/textfit.js?v=3`.
- 기본 자리: `p li dd blockquote .j [data-textfit]`. flex·grid로 짠 `li`는 안쪽 글 상자를 찾아 다듬는다. 본문이 `div`면 `data-sel=".note,.why"`.
- 빼기: 화면 전체에서 `data-skip="#pop,.tile"`, 한 자리만 그 요소에 `data-textfit="off"`.
- `data-chars=".sm"`: 아주 좁은 카드(가판대 카드 요약)처럼 낱말이 아니라 글자에서 줄을 바꾸는 자리. 줄 수를 늘리지 않는다.
- `data-nowrap="all"`: 끊기면 안 되는 덩어리 묶기를 제목·표까지 화면 전체에(브리프만).
- 안 건드리는 것: 50자 안 글(CSS가 양쪽 정렬이면 왼쪽으로), 마지막 줄, `<br>` 앞 줄, 가운데·오른쪽 정렬, 영어 글, 15자 폭보다 좁은 칸, 앱이 왼쪽 정렬로 둔 좁은 칸 가운데 양쪽 정렬하면 낱말 사이가 크게 벌어질 문단.
- 숫자·부호 뒤 조사(`−3.1%`+`다`, `값)은`)가 줄 끝에서 갈라지지 않게 글로 안 잡히는 이음표(`<tf-j>`)를 넣는다.
- **앱이 따로 자간·양쪽 정렬을 흉내 내지 않는다.** 글을 다시 그려도, 탭을 열어도, 창 폭이 바뀌어도 스스로 다시 한다. 높이를 재는 코드는 재기 전에 `TextFit.reset(el)`, 잰 뒤 `TextFit.run(root)`(가판대 hub.js `equalize`가 본보기).
- React·Vue처럼 글 조각(Text 노드)을 화면 코드가 쥐고 있는 앱에는 그대로 붙이지 않는다(글을 나눠 감싸므로 다시 그릴 때 깨질 수 있다). 그 자리는 `data-textfit="off"`로 빼고 전략실에 묻는다. 지금 앱들은 모두 `innerHTML`로 그려서 괜찮다.
- 전후 보기: 주소에 `?textfit=0`. 다듬었다가 줄 수가 달라져 되돌린 문단에는 `data-tf-back="1"`이 붙는다(검사가 셈).
- 접힌 칸(details)을 열 때·주소 `#`로 탭을 바꿀 때·옆에 뜬 상자 크기가 바뀔 때 스스로 다시 한다(12/12).

## 고친 뒤
`node core/ui/test_textfit.mjs`(동작 17가지 + 숫자), `--pages brief,lens,radarco,hub`, 아직 안 붙인 앱 미리 보기 `--inject --pages top100`, 화면 저장 `--shots <폴더>`. 고치면 붙인 화면마다 `?v=` 꼬리표를 올린다(seoks.app은 js를 4시간 캐시).
