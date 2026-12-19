# 뇌의 기억 시스템 코드 점검 — 교차(제미나이 자료석)
- 제목: 석스 금융 앱 '뇌의 기억' 로직 — 설계 문서와 코드가 같은지 교차 점검
- 급함: 오늘 안 (가능하면 1시간 안 — 2026-12-20 10:00 KST까지)
- 깊이: 보통
- 결과 모양: JSON {"seat":"자료석","summary":"세 줄","findings":[{"id","kind":"bug|tuning|design","severity","file","line","problem","evidence","fix"}]} (최대 10개)
- 할 일: 아래 공개 주소 세 파일을 열어 읽는다(못 열면 못 열었다고만 적고 추정하지 않는다).
  - https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/thesis/MEMORY.md (설계)
  - https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/thesis/memory.py (코드)
  - https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/thesis/gate.py (승격 문)
  설계와 코드가 다른 곳, 기억 세기 갱신·감쇠(시간 단위·KST), 같은 사건을 여러 번 세는 곳, 인출 상위 k, 승격 문(대리 귀무·최대값·두 단계·거짓 통과 ≤10%), 미래값이 새는 곳, 파일이 깨졌을 때 조용히 빈 기억이 되는 곳을 줄 번호로 짚는다. 이 로직은 2027-01-15까지 동결이라 kind를 꼭 단다(bug = 지금 고칠 것, tuning = 무게·문턱 의견, design = 구조 제안).
- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호
