# 주문서 (core/orders/)

지휘 본부(계정 A 「Seoks App」)가 각 앱에 내리는 지시를 여기에 쓴다. 계획 전체는 `../PLAN.md`, 진행은 `../STATUS.md`.

- 파일: `<앱>.md` — `hq`(지휘 본부 자신), `paper`(Paper·SEOKONOMY), `seoks`(현황판), `etf`, `top100`, `picker`, `stock`, `guru13f`. (`b-account`는 폐기 — 계정 B 없음, 2026-11-28 선생님 결정. 기록으로만 남김)
- 주문 한 개의 모양:
  ```
  ## O-<앱>-<번호> <제목>  [상태: 새로|진행|완료|막힘]
  - 할 일: …
  - 완료 기준: …
  - 실행: A 실행기 | Paper 편집국 | 선생님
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
| b-account | (폐기 — 계정 B 없음, 2026-11-28 선생님 결정. 실행하지 않음) | — |

## 예약 장부 (`handover.json`)
계정 A 단일(2026-11-28 선생님 결정: 계정 B 없음). 투자 앱 예약마다 A 예약 id(`a_trigger`)·시각·A 점검 결과(`a_check`·`a_issue`)를 적는다. `b_off`는 모두 '2026-11-28 B 없음(선생님 결정)'으로 채워져 있어 A 예약은 모두 본 실행을 한다(점검 모드 없음). `b_old`·`b_old_note`는 옛 기록.

## 예약이 쓸 수 있는 저장소 (11/27 확인)
계정 A 예약은 **만들 때 그 대화에 붙어 있던 저장소만** 쓸 수 있다(예약 실행 중에 add_repo로 새 저장소를 더할 수 없음). 새 예약은 위 표의 저장소를 모두 붙인 대화에서 만든다. 주문서 실행기(trig_01P11CDU8MKN8HUG4bZ9azLb)는 9개가 다 붙어 있다.

## 한 창구와 회신함 (2026-11-28 선생님 결정 — "너랑만 대화하고 마무리")
- **자료실 정리(O-hq-자료실, 11/29)**: 주문서 실행기 21:17 정기 실행은 맨 끝에 「자료실 정리」를 한다 — 새 힉스필드·수노를 시트 「공용 자료실 목록」과 드라이브 `AI/공용 자료실`로, `00 넣는 곳` 정리. 절차는 `core/projects/hq.md` 한 창구 원칙 10번, 규칙은 `core/assets/README.md`.
- 선생님은 지휘 본부하고만 이야기한다. 지휘 본부가 주문을 쓰고 **주문서 실행기를 곧바로 실행**한다(덧붙인 말로 주문 번호·급함을 넘김). 정기 13:17·21:17은 놓친 것을 줍는 안전망. 규칙 원본: `core/projects/hq.md`.
- **회신은 필요할 때만(O-hq-군살빼기, 2026-12-03)**: 파일은 ⓐ막힘 ⓑ지휘 본부·선생님 판단 필요 ⓒ선생님 할 일 ⓓ채팅 몫 중 하나가 있을 때만. 정상 완료·진행은 `python3 core/tools/replylog.py add <주문> <누가> "<결과>" --commit <해시>` 한 줄(`replies/log.jsonl`) — 지휘 본부는 `core/NOW.md`·`replylog.py since "<LAST_READ>"`로 본다. 같은 주문의 재시험·재확인은 그 주문 회신 파일 끝에 덧붙인다(새 파일 금지). 실행기는 주문을 시작할 때 `core/tools/claim.py take order-<번호>`, 화면·설정을 바꾸기 전 `core/tools/decision_guard.py check`.
- **회신함 `core/orders/replies/`**: 위 넷 중 하나가 있으면 주문을 처리한 쪽(실행기·예약·다른 프로젝트 대화)은 끝날 때 한 장을 남긴다. 파일 이름 `<YYYY-MM-DD>-<HHMM>-<앱>-<주문 또는 일>.md`(KST, 겹치지 않게 한 장씩 — 한 파일에 덧붙이지 않는다). 모양:
  ```
  # <앱> <주문 번호 또는 한 일 이름> — <완료|진행|막힘>
  - 누가: <A 실행기 | 예약 이름 | 프로젝트 대화>  · 언제: <시작~끝 KST>
  - 한 일: (3~6줄, 커밋·파일)
  - 막힌 곳과 대안: (없으면 '없음')
  - 선생님 할 일: (없으면 '없음' — 로그인·폴더·승인만)
  - 지휘 본부 판단 필요: (없으면 '없음')
  ```
- 지휘 본부는 대화를 시작할 때 `replies/LAST_READ`(KST 시각 한 줄) 뒤의 회신만 읽고 그 시각을 고친다. 회신은 지우지 않는다(기록).
- **편지 답장 한 줄 알림(O-hq-신호알림, 2026-11-29 선생님)**: 신호 수신기와 주문서 실행기 정기 실행(12:17·21:17)은 신호 편지·우편함 편지에 답했으면 끝낼 때 PushNotification 한 줄 — `<보낸 앱> 질문: <요지> → <한 일/답>`(못 했으면 `→ 막힘: 이유`). 답한 편지가 없으면 알리지 않는다. 앱이 편지를 보낼 때 급한 일은 `급함: 즉시`, 나머지는 `급함: 다음 정기`(`core/signal/README.md` 2절·8절).
- 정해진 매일 작업(발행·수집)은 회신을 쓰지 않는다 — 정시 기록(core/fresh)·STATUS.md로 충분. 문제가 났을 때만 한 장.
