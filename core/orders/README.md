# 주문서 (core/orders/)

지휘 본부(계정 A 「Seoks App」)가 각 앱에 내리는 지시를 여기에 쓴다. 계획 전체는 `../PLAN.md`, 진행은 `../STATUS.md`.

- 파일: `<앱>.md` — `hq`(지휘 본부 자신), `paper`(Paper·SEOKONOMY), `seoks`(현황판), `etf`, `top100`, `picker`, `stock`, `guru13f`, `b-account`(계정 B에서만 할 수 있는 일).
- 주문 한 개의 모양:
  ```
  ## O-<앱>-<번호> <제목>  [상태: 새로|진행|완료|막힘]
  - 할 일: …
  - 완료 기준: …
  - 실행: A 실행기 | 계정B | 선생님
  ```
- 지휘 본부만 주문을 쓰고 지운다. 실행한 쪽은 그 주문의 [상태]와 STATUS.md 자기 줄만 고친다.
- 주문서가 바뀌면 `core-orders` 액션이 `index.json`에 `pending: true`를 켠다. 실행기는 끝나면 `done_hash`를 지금 `hash`로 맞춘다(그러면 pending이 꺼진다).

## 앱과 저장소 (주문서 실행기가 붙일 저장소)

| 주문서 | 저장소(push로 붙임) | 먼저 읽을 지침 |
|---|---|---|
| hq | hangseokemail-spec/hangseokemail-spec.github.io(`core/`·`desk/`), hangseokemail-spec/seoks-ledger | 허브 CLAUDE.md, seoks-ledger README.md |
| paper | hangseokemail-spec/news-data(비공개, 원고·지침), hangseokemail-spec/news(공개판) | news-data CLAUDE.md |
| seoks | hangseokemail-spec/seoks | seoks CLAUDE.md·GUIDE.md |
| etf | hangseokemail-spec/etf-tracker | etf-tracker CLAUDE.md |
| top100 | hangseokemail-spec/top100-work(비공개), hangseokemail-spec/top100(공개판) | top100-work CLAUDE.md |
| picker | 허브 저장소 `chart/` | chart/CLAUDE.md |
| stock | 허브 저장소 `stock/` | stock/CLAUDE.md |
| guru13f | hangseokemail-spec/guru13f | guru13f CLAUDE.md |
| b-account | (계정 B만 — Paper 저녁 점검이 처리) | 이 README |

## 예약 이관 장부 (`handover.json`)
계정 B → 계정 A로 옮기는 예약마다 A 예약 id, A 점검 결과(`a_check`·`a_issue`), B 끈 날(`b_off`)을 적는다. A 예약은 `b_off`가 빈 동안 점검 모드로만 돈다. B는 `a_check`가 '통과'인 것만 끈다(O-b-1).

## 예약이 쓸 수 있는 저장소 (11/27 확인)
계정 A 예약은 **만들 때 그 대화에 붙어 있던 저장소만** 쓸 수 있다(예약 실행 중에 add_repo로 새 저장소를 더할 수 없음). 새 예약은 위 표의 저장소를 모두 붙인 대화에서 만든다. 주문서 실행기(trig_01P11CDU8MKN8HUG4bZ9azLb)는 9개가 다 붙어 있다.
