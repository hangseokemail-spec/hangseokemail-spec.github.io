# 금융 연계 깊이 점검 12-20 07:32 KST — 빈 곳 9

- 기준: 최근 10일 실적 3건 · 쌓임 14일 · '숫자만' = 이름은 있고 콜 내용 낱말 15% 미만

## 깊이(실적 내용이 끝까지 가나)
- **추천 포트 협의체 안건(core/wealth/ports_council.py)가 레이더 넘김 묶음(radar/handoff.json)을 읽지 않음 — 가이던스·콜 요지가 이 길로 못 감** → Pool이 radar/handoff.json을 읽어 fund_of에 verdict.line·guide·changed·warnings를 붙임
- **대세 협의체 재료(core/stance/stance.py)가 레이더 넘김 묶음(radar/handoff.json)을 읽지 않음 — 가이던스·콜 요지가 이 길로 못 감** → radar_cards가 briefs.json에 없는 콜은 handoff.json left·changed·guide로 채움
- **MU 레이더 요지(radar/briefs.json)가 콜 다음 날 09시보다 36시간 늦게 나옴 — 그 사이 대세 재료는 숫자만 받음** → 대세 재료(core/stance/stance.py radar_cards)가 briefs.json이 없을 때 handoff.json left·changed를 대신 쓰게
- **MU 대세 재료 2026-12-17에 숫자 줄만 있고 콜 내용 0줄 — 판단이 수치만 보고 남** → stance.py radar_cards: briefs.json에 없으면 handoff.json left·changed·guide로 채우고, 둘 다 없으면 radar_wait에 넣어 기다리게
- **MU 추천 포트 협의체 2026-W52 안건 펀더 줄에 실적 서프라이즈 숫자만 — 가이던스·콜 요지가 추천 판단까지 안 감(JUDGE.md 14절 ①은 레이더 결과·가이던스를 약속)** → core/wealth/ports_council.py Pool에 radar/handoff.json을 읽어 fund_of에 verdict.line·guide·changed·warnings를 붙임
- **COST 레이더 요지(radar/briefs.json)가 콜 다음 날 09시보다 60시간 늦게 나옴 — 그 사이 대세 재료는 숫자만 받음** → 대세 재료(core/stance/stance.py radar_cards)가 briefs.json이 없을 때 handoff.json left·changed를 대신 쓰게

## 쌓임(나중에 채점할 수 있나)
- **대세 협의체 2026-12-18가 열렸는데(마감 12-19 09:06) 결정 기록 core/stance/log/2026-12-18.json 없음 — 그날 대세가 채점에서 빠짐** → stance-decide·stance-apply 실행 기록 확인, 늦게라도 decide 한 번
- **2026-12-19 토요일 포트 협의체(2026-W51) 안건 묶음 없음 — 그 주 추천 판단 기록이 비어 채점 불가** → wealth-ports-weekly(토 07:20) 기록 확인 + ports_council.py dossier --week 2026-W51로 늦게라도 묶음
- **포트 협의체 2026-W52 안건이 12-19 14:39에 만들어졌는데 볼 주가 2026-12-21~2026-12-25(아직 안 온 주) — 늦게 돈 회차가 다음 주로 밀려 그 주 실적·주가가 비었음** → ports_council.saturday_for: 토 11:00 뒤 회차는 다음 주가 아니라 그 주(지난 월~금)로 묶고 마감만 미루게

## 회사별 길(브리프·석코노미 낱말 적중 / 대세 내용 줄 / 협의체)
- MU 2026-12-17 · 브리프 27% · 석코노미 47% · 대세 0줄 · 협의체 0% · 요지 지연 36.5h · 원본 있음
- ORCL 2026-12-14 · 브리프 33% · 석코노미 27% · 대세 5줄 · 협의체 포트 밖 · 요지 지연 2.9h · 원본 있음
- COST 2026-12-10 · 브리프 안 나옴 · 석코노미 20% · 대세 4줄 · 협의체 포트 밖 · 요지 지연 60.2h · 원본 있음
