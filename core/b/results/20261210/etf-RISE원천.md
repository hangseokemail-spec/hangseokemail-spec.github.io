# RISE 원천 찾기 — B 실행기(즉시) 메모 (2026-12-10 11:31)
일감: core/b/inbox/20261210-1127-수신기판정-20261210-1055.md

- 이 세션(계정 B 클라우드)은 riseetf.co.kr에 닿지 않음: `curl https://www.riseetf.co.kr/` → 프록시 403(connect_rejected). 보유 응답 형식 확인·rise_pdf 보정 모두 못 함.
- 판정 문구대로 이 일은 **서버 API 실행기** 몫이라 선점을 풀고 일감은 inbox에 그대로 둠 → api-exec 조건 ②(올라온 지 20분, 11:47 KST 뒤)로 이어받음. 이 파일은 API 실행기가 결과로 덮어써도 됨.
- API 실행기가 할 것(일감 그대로): 서버에서 `https://www.riseetf.co.kr/api/products/etfs/<펀드>/holdings?base_dt=` 응답이 `items` 보유 JSON인지 확인 → 아니면 `pipeline/probe_web.py`로 rise_br 페이지가 부르는 pdf·excel 주소를 찾아 etf-tracker `sources.rise_pdf`에 새 경로·파서 → `pipeline/test_rise_hosts.py` 시험. jobs.json enabled는 건드리지 않음.
- 소모: 11:30~11:32, 웹 검색 0, 도구 호출 약 6, Claude API 0달러.
