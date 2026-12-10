# RISE 원천 찾기 — 결과 (2026-12-10 14:55 KST, API 실행기·서버에서)
일감: core/b/inbox/done/20261210-1127-수신기판정-20261210-1055.md

## 앞선 메모(11:31 B 실행기(즉시))
- B 클라우드 세션은 riseetf.co.kr에 프록시 403 — 서버 API 실행기 몫으로 넘김.

## 서버에서 본 것 (14:54~14:58)
- DNS는 풀림: www.riseetf.co.kr·riseetf.co.kr → 3.37.207.153·43.202.22.12, kbam.co.kr → 54.116.126.56·3.37.137.36.
- 그러나 **서버에서도 KB 호스트 넷 모두 TCP 443 연결 시간 초과**(HTTPS·HTTP·루트 페이지·`/api/products/etfs/44K3/holdings?base_dt=20261209` 모두 25초 무응답). 같은 때 kiwoometf.com·tigeretf.com은 0.1초 안에 응답 → 서버 망은 정상, **KB 쪽이 이 서버 IP 대역을 받지 않는 것**(12/5부터 kbam 시간 초과와 같은 원인으로 봄).
- 따라서 보유 응답 형식 확인·rise_pdf 주소/파서 보정은 **할 수 없음**. etf-tracker는 고치지 않음(2db3f1a의 RISE_HOSTS 둘째 호스트는 그대로 두어도 해 없음 — 다만 실패 때 호스트마다 20초씩 더 기다림). jobs.json은 건드리지 않음.
- 오늘 20:10 판 site_probe에서도 rise_br·rise_api_44K3는 시간 초과로 찍힐 것으로 예상.

## 대안 (순서대로 권함)
1. **KIS(한국투자증권) ETF 구성종목 API** `FHKST121600C0`(`/uapi/etfetn/v1/quotations/inquire-component-stock-price`) — etf-tracker `pipeline/kis.py` `etf_components()`가 이미 있고 `kis_probe.py`에서만 씀. KB 사이트를 거치지 않으니 서버에서 닿음. RISE 세 개(0176E0·495940·459750)를 rise_pdf 실패 때 KIS 구성종목으로 받는 갈래를 넣는 코드 일감(B, 키는 서버 환경으로만 — 일감에 키를 적지 않음). 단 KIS 구성종목에 해외 종목 ISIN·비중이 다 오는지는 먼저 kis_probe로 한 번 봐야 함.
2. 지금처럼 집 컴퓨터 원천(seoks-ledger snap/etf/home/RISE-<날짜>.json) → 없으면 WiseReport. 손 안 대도 돌아감.
3. RISE_HOSTS 기본값을 비워(환경변수 `RISE_HOSTS=https://kbam.co.kr`) 실패 때 40초 대기를 20초로 줄이는 정도는 서버 설정 몫.

- 소모: 14:54~14:59, 웹 검색 0, 도구 호출 약 12, 원천 호출 0(KB 사이트에 GET 시도만).
