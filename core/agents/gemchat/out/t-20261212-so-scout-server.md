<!-- 제미나이 채팅 결과 · 일감 t-20261212-so-scout-server · 보냄 2026-12-12T10:15:52+09:00 · 받음 2026-12-12 12:18 KST · 드라이브 [제미나이결과] t-20261212-so-scout-server.txt -->
# 두 번째 시각(code) 20261212-so-scout-server

{
"summary": "SEC 105 수집 실패 시 오경보 발생, EPSS 백필 영구 중단, YYYY-MM stale 파싱 불일치, SEC105 종단 룩어헤드 등 5건의 버그·리스크를 발견했습니다.",
"items": [
{
"where": "core/thesis/scout_fast.py:alerts & sec105_metrics",
"issue": "sec105_metrics가 수집 성공 여부와 무관하게 asof를 항상 어제 날짜로 설정합니다. fetch_sec105()가 실패해 최신 공시가 누락된 날에도 최근 구간이 0건으로 채워지며 20일 이동창이 밀려 '적어졌다'는 거짓 부호 반전 경보가 발생할 수 있습니다.",
"suggest": "sec105_metrics의 기준일을 실제 마지막 수집 성공일(st.get('sec105_fetched'))로 제한하거나, 당일 fetch_sec105() 실패 시 alerts()에서 sec105 경보 평가를 건너뛰세요.",
"severity": "high",
"confidence": 92
},
{
"where": "core/thesis/scout_fast.py:fetch_epss",
"issue": "루프 종료 후 성공 건수 검증 없이 st['epss_backfill']을 무조건 기록합니다. 최초 실행에서 403/404 또는 일시적 네트워크 오류로 과거 20주 백필이 실패해도 백필 완료로 고정되어 이후 2주만 조회하므로 chg13이 수개월간 None으로 남습니다.",
"suggest": "저장된 주간 포인트 수가 최소 기준(예: 14주 이상)을 충족하거나 백필 요청이 정상 완료됐을 때만 st['epss_backfill']을 기록하세요.",
"severity": "high",
"confidence": 90
},
{
"where": "core/thesis/scout_fast.py:fetch_sec105",
"issue": "페이지네이션이 fr < 2000에서 경고 없이 중단되어 전체 건수가 2,000건을 넘으면 뒷부분 공시가 조용히 누락됩니다. 또한 매 실행마다 2023-12-18부터 전 기간을 재조회하며, SEC_UA 미설정 시 기본값이 'contact@example.com'이라 SEC EDGAR 공정접근 정책에 의해 차단될 수 있습니다.",
"suggest": "마지막 저장일 이후만 증분 조회하도록 바꾸고, 응답 total이 2000을 초과하면 경고 로그를 남기며, SEC_UA에는 실제 연락처 이메일을 필수로 검증하세요.",
"severity": "mid",
"confidence": 88
},
{
"where": "core/factors/scout/fasttrack_20261211_server.py:next_td",
"issue": "next_td가 거래일 배열 끝을 넘는 날짜를 len(td_index) - 1로 클램핑합니다. RAMP와 EPSS는 사전에 TD[-1] 이하로 마스킹하지만 SEC105는 마스킹이 없어 TD[-1] 당일 공시에 +1일을 더한 값이 다시 TD[-1]로 매핑되는 당일 룩어헤드가 발생합니다.",
"suggest": "SEC105 신호에도 RAMP와 동일하게 next_td 호출 전 avail <= TD[-1] 마스크를 적용하세요.",
"severity": "mid",
"confidence": 85
},
{
"where": "core/thesis/scout_fast.py:indicator('rampai')",
"issue": "make_card에서는 rampai의 월 단위 날짜(YYYY-MM)에 '-01'을 붙여 _d(day + '-01')로 파싱하지만, indicator('rampai')는 m['asof']의 'YYYY-MM' 값을 그대로 _stale(m['asof'], 75)에 넘겨 _stale 내부가 YYYY-MM-DD만 허용할 경우 ValueError가 발생할 수 있습니다.",
"suggest": "_stale 호출 전 'YYYY-MM' 형식에 '-01'을 붙이거나 _stale 내부에서 7자리 월 문자열을 안전하게 정규화하세요.",
"severity": "mid",
"confidence": 82
}
]
}
