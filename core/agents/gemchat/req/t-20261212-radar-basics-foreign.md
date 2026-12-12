# 실적 레이더 기본 지표 크로스 체크 ② 외국 회사·EPS 빈칸 — 보도자료 숫자
- 제목: 실적 레이더 기본 지표 크로스 체크 ② 외국 회사·EPS 빈칸 — 보도자료 숫자
- 급함: 다음 예약
- 깊이: Deep Research
- 결과 모양: JSON
- 할 일: 아래 지시 그대로(일감 통로 20261212-radar-basics-foreign — Antigravity가 못 해서 넘어옴: agy 주간 한도 아낌)
- 하지 않을 것: 매수·매도 권유, 보유 종목 언급, 키·비밀번호

## 지시
너는 기업 실적 자료 확인원이다. 아래 회사마다 가장 최근 발표한 분기(회사가 마지막으로 실적을 발표한 분기)의 숫자를 회사 공식 보도자료·IR 자료에서 찾아 JSON으로만 답한다. 칸: {"by": {"티커": {"quarter": "회사가 쓴 분기 이름", "period_end": "YYYY-MM-DD", "currency": "통화", "revenue": 분기 매출(백만 단위 숫자), "gross_margin_pct": GAAP·IFRS 매출총이익률 또는 null, "op_margin_pct": 영업이익률 또는 null, "eps_diluted": 희석 주당순이익(보고 통화, ADR이면 ADR 1주 기준이라고 note) 또는 null, "capex": 분기 설비투자(백만) 또는 null, "source_url": "원문 주소", "note": "정의 메모"}}}. 원문에 없는 숫자는 null, 계산·추정 금지, 조정(non-GAAP) 값이면 note에 밝힌다.
회사와 빈 칸: TSM(eps,capex); AVGO(gm,op_margin,eps,capex); BRK-A(eps); SKHY(revenue,eps,capex); V(eps); ASML(revenue,eps,capex); COST(gm,op_margin,capex); HSBC(revenue,eps); NVS(eps); AMAT(rev_yoy,gm,op_margin,eps,capex); AZN(eps); SHEL(eps); RY(revenue,eps); TM(revenue,eps,capex); SAP(revenue,eps,capex); MUFG(revenue,eps); DIS(eps); TD(revenue,eps); C(eps); ARM(eps); TTE(eps); ADI(eps); BHP(revenue,eps,capex); QCOM(eps); NEE(eps); DE(rev_yoy,gm,op_margin,eps,capex); SONY(revenue,eps,capex); TJX(op_margin); KKR(eps)

[공통 규칙 — 반드시 지킬 것]
- 한국어로 쓴다(고유명사·지표 이름은 원어 병기 가능).
- 사실마다 출처를 단다: 출처 이름·발표/기사 날짜·주소(URL). 출처를 못 찾은 내용은 쓰지 않거나 [추정]이라 밝힌다.
- 추정·전망·해석은 [추정] 표시. 숫자는 출처에 있는 그대로 옮긴다.
- 특정 종목의 매수·매도를 권하지 않는다.
- 석스님(의뢰인)의 보유 종목·비중은 언급하거나 추측하지 않는다.
- 시각은 미국 일정이면 미국 동부 시각과 함께 한국 시각(KST)도 적는다.
- 마지막 답으로 JSON 하나만 출력한다(설명·코드 울타리 없이). 항목마다 출처 칸을 채운다.
