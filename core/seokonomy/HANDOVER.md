# 석코노미 인수 카드 — 마지막 갱신 2026-12-13 15:30 (계정 B)

## 12/13 16:00 — 석스님 15:22 의견 반영(공개 ffc796a)
- 앞으로 볼 것: 한 주 8개(화면 5) + 길목 6개(새 업종 가려내는 조건). 다른 탭은 관문이 막는다.
- 겹쳐 읽기: 원문 PDF 26편 직접 읽고 다시 씀(6,700자). 원문 링크 32개(겹쳐 읽기 27·길목 5)는 refs_enc로 잠금 — tools/refs_lock.mjs, 비밀번호는 석스님만 앎(환경 변수로만 넘김).
- 화면: 칼럼 전문은 전체 화면 여러 단, 카드는 줄 단위로 채움, 떠 있는 가판대 단추 없앰.
- 남은 것: 20:10 Dot 반론 반영(예약됨), 길목 4·5번 카드 여백, 마벨 rp_n441 정정(유지로)은 반영함.

## 한 줄
일요일 07:00 주간지 석코노미(seoks.app/seokonomy/). 12/13 석스님 지시로 v3 협의체 재기획 — 탭 다섯(한 주·깊이·겹쳐 읽기·세 산업·길목), 1호를 v3로 다시 엮어 공개, 넓은 가로 화면은 스크롤 없는 한 판, 매주 협의체 없이 도는 길(재료 묶음→세 자리→관문→Astra 채점→윤문·반론).

## 지금 상태
- 주소: https://seoks.app/seokonomy/ · 화면 v3.0(v3.js·weekly.js·index.html)
- 마지막으로 한 일: 협의체(Fable·Opus 셋·Astra 6.3) → 1호 v3 공개 → Astra·뮤즈(74곳) 반영 → 가로 한 판·카드·떠 있는 창 → week_pack·gate_v3·judge_v3·EDITOR.md·prompts·FEEDBACK.md·서버 작업 seokonomy-pack·judge
- 하다 만 일: Dot 반론(드라이브 AI/연합 모임/석코노미v3_재기획, 20:00 마감) 반영 — 20:10 이 대화에 알림 예약
- 알려진 문제: 아주 낮은 창(높이 940 아래)에서 세 산업·길목 카드 판은 안에서 스크롤 · 폰 세 산업 한 문단 들쭉 1 · numlink_check_test.py가 옛 v1 칸을 찾아 깨짐(고칠 것)

## 이어받는 법
1. 허브 → CLAUDE.md → 이 파일 → core/seokonomy/PLAN.md·core/brief/RUN-weekly.md 맨 위 v3 절(‘매주 도는 길’ 상자) → core/seokonomy/EDITOR.md.
2. 결정 근거: core/council/2026-12-13-seokonomy-v3/final.md(15절 Astra 반영).
3. 바로 다음 할 일: 12/20 2호가 v3로 나오는지(금 23:00 pack → 토 08:35 세 자리 → 일 06:50 잠금 gate_v3) 확인, 전략실 예약 ④⑥ 지시문이 v3 절을 따르는지.
4. 팁랭크스 인뎁스(12/13 수신기 판정 — 일감 core/b/inbox/done/20261213-1506-수신기판정-20261213-1450.md): 토 셀렉션에서 깊이 종목을 정하면 그때 core/data/tipranks.py에 deep 부르기를 kick 1회짜리로 더해 그 종목만 부른다(월 50회·RESERVE 10 안, api_budget.json `tipranks_api_calls` 12/19 몫 3회). 정하기 전에는 tr_assets·ratings 수치로 쓴다.

## 자원 (이름만)
- 서버 작업: seokonomy-week·seokonomy-agents·seokonomy-pool·seokonomy-lock·seokonomy-release (core/runner/jobs.json), 배포는 deploy-site(seokonomy/**·core/seokonomy/issues/** 즉시)
- 키 이름: 없음(이 화면 자체는)
- 회의 기록: core/council/2026-12-13-seokonomy-replan/

## 계정 B에만 있는 것
- 없음(예약은 전략실 쪽 「Seoks 통합 지휘 본부」 예약 ④)

## 지난 기록
- 2026-12-13 15:30 v3 재기획·공개·한 화면 판·매주 자동 길
- 2026-12-13 12:40 v2.1 틀·견본·제작 문서·잠금·서버 작업 올림(B 대화)
- 2026-12-13 13:35 공개 1호를 새 틀 판으로 교체
