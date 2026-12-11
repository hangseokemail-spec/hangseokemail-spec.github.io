# 자산관리사 — 밀린 질문 답 + 질문 길 B로 (B 실행기(즉시), 2026-12-11 10:43~10:48 KST)
> 공개 허브 — 계좌·보유·비중 없음. 답 본문은 비공개 장부에만.

## 1. 밀린 질문 답
- 비공개 장부 seoks-ledger `wealth/qa/20261211-061715-5ae1.json`에 `answer`·`status: 답함`·`answered_at 2026-12-11T10:48+09:00` (장부 커밋 07cb9ab). 서버 wealth-book이 다음 회차(5분 안)에 앱 푸시 "답이 왔어요".
- 협의체 3명(서로 안 봄): 위원1 실적·밸류 / 위원2 추세·흐름 / 위원3 반론(제미나이 자리 — 비공개 통로가 B 클라우드에서 닿지 않아 JUDGE 11절대로 Claude가 대신). 세 명 모두 같은 결론, 확신 62·62·66 → 종합 63.
- 결론 요지(공개 가능한 수준): 실적·추정치 상향은 진짜지만 한 달 +18% 급등 뒤 6개월 박스 상단 밑이라 지금은 추격 — 되돌림·돌파 확인 구간에서 나눠 담기, 같은 흐름 대안 2개 제시. 트리거 3개를 장부 `wealth/triggers.json`에(가격 구간·돌파·2월 실적).
- 자료: 허브 공동 풀(stock/data/px·core/data/yf_est·fh_reco·fh_insider·drawdown·core/radar) 12/10 기준 + 웹 검색 1회(11/12 실적 발표 확인).

## 2. 질문 길을 B로
- `core/wealth/book.py` `letters()`: 질문 편지를 `core/signal/hq/inbox/` → **`core/b/inbox/<시각>-wealth-질문-<id>.md`**(B 일감 틀 — 받는 곳 b·급함 즉시·할 때 바로·상한·결과 둘 곳, 본문엔 id만). 새 `qa_rewake()`: 거울에서 '대기'가 15분 넘으면 `-다시` 편지로 B를 한 번 더 깨움(질문마다 한 번, 표시 `wealth/in/qa_rewake/<id>`).
- `core/wealth/wbase.py` `hq_action_letter()`: 행동 알림 편지도 `core/b/inbox/`로(B가 장부 alerts.jsonl 읽고 PushNotification). 판단 요청 편지는 원래 b inbox.
- 문서: `core/wealth/JUDGE.md` 12절, `core/signal/README.md` 6-4, `core/b/CHANNEL.md` 2절 한 줄.
- 시험: test_book 60 통과(가짜 질문 → B inbox 편지·내용 0 → 15분 전엔 안 깨움 → 16분 뒤 `-다시` 한 번 → 두 번째 없음 → 장부 → 가짜 답 → '답함'·알림 줄), test_alerts 121(행동알림이 B inbox로), test_wealth 172.
