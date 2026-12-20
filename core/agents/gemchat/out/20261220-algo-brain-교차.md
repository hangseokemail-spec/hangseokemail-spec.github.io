<!-- 제미나이 채팅 결과 · 일감 20261220-algo-brain-교차 · 보냄 2026-12-20T13:29:20+09:00 · 받음 2026-12-20 14:51 KST · 드라이브 [제미나이결과] 20261220-algo-brain-교차.txt -->
# 석스 금융 앱 '뇌의 기억' 로직 — 설계 문서와 코드가 같은지 교차 점검

MEMORY.md 및 구현 코드 교차 점검 보고서
자료석 | 설계(MEMORY.md)와 구현(memory.py·gate.py) 교차 검증 결과 요약
1. 개요 요약
설계(MEMORY.md)와 구현(memory.py·gate.py)을 줄 단위로 교차 점검한 결과, 즉시 수정이 필요한 버그 6건과 2027-01-15 동결 이후 검토할 구조·튜닝 항목 4건을 찾았습니다.


가장 위험한 문제는 JSONL 손상 시 _jl()이 빈 목록을 돌려주고 덮어써 단기 기억이 증발하는 경로, 보유 종목(hold) 마스킹으로 인한 misses 중복 집계, 다축 대상 _covered()의 비결정성입니다. 승격 문(gate.py)의 대리 500·가족 p·M5 시드 분리·p>=1/e BF 상한·에피소드 미래값 차단은 설계와 일관되게 구현되어 있습니다.
2. 결함 및 개선 과제 요약
ID
	구분
	심각도
	대상 파일
	위치
	문제 요약
	B-01
	Bug
	High
	core/thesis/memory.py
	92-104, 246, 297, 317
	JSONL 파싱 에러 무시로 인한 단기 기억 영구 유실
	B-02
	Bug
	High
	core/thesis/memory.py
	1249, 1276, 1279, 1316
	보유 종목(hold) 대상 misses 중복 누적 기록
	B-03
	Bug
	High
	core/thesis/memory.py
	1092, 1102
	다축 대상(px:SMH 등) 커버 여부 검사 비결정성
	B-04
	Bug
	Medium
	core/thesis/memory.py
	394-413, 448-458, 465-482, 489-491
	연속 발화 사건에 대한 일별 중복 강화 집계
	B-05
	Bug
	Medium
	core/thesis/memory.py
	107-111, 120-123
	비원자적 파일 덮어쓰기 및 핸들 미닫힘 손상 위험
	B-06
	Bug
	Medium
	core/thesis/gate.py
	243-256, 284-285
	null_max() 캐시 키 정보 부족으로 대리 분포 오염
	D-01
	Design
	Medium
	core/thesis/memory.py
	599-605, 637-650
	판과 어긋난 방향에 대한 문턱 2배 규칙 미반영
	D-02
	Design
	Medium
	core/thesis/memory.py
	305-315
	장기 감쇠 시 빈도·고정 면제·국면 가속 미적용
	D-03
	Tuning
	Medium
	core/thesis/memory.py
	832-845, 877-888
	그림자 고리 에피소드 미채점으로 인한 lo 승격 불가
	D-04
	Design
	Low
	core/thesis/memory.py
	790-807, 1650-1651
	판당 고리 수 상한 미구현 및 top 정렬 비결정성
	3. 상세 내역
B-01: JSONL 손상 시 조용한 빈 목록 반환 및 영구 덮어쓰기
* 구분 및 심각도: Bug | High
* 대상 파일: core/thesis/memory.py (92-104, 246, 297, 317행)
* 문제점: short.jsonl 등 JSONL 파일이 손상되었을 때 조용히 빈 기억/부분 기억이 되고, 직후 쓰기에서 원본을 덮어써 기억이 영구 유실됨.
* 증거: load_long()(323-329행)은 long.json 파싱 실패 시 RuntimeError로 덮어쓰기를 막지만, _jl()(92-104행)은 ValueError를 pass로 무시하고 빈 리스트나 일부 줄만 반환하며 add()(246행)·decay()(317행)·replay()(912행)가 그대로 _wjl(P['short'], ...)로 덮어씀.
* 해결 방안: _jl()에 strict=True 옵션을 두어 short.jsonl·archive.jsonl·misses.jsonl 로드 시 JSON 파싱 오류가 있으면 예외를 발생시키거나 .bak 백업 후 중단하도록 변경.
B-02: 보유 종목 마스킹으로 인한 misses 중복 누적
* 구분 및 심각도: Bug | High
* 대상 파일: core/thesis/memory.py (1249, 1276, 1279, 1316행)
* 문제점: 보유 종목(hold) 큰 움직임이 misses.jsonl에 매 실행마다 중복 기록됨.
* 증거: 1279행은 보유 종목의 target을 'hold'로 마스킹해 저장하지만, 1276행 중복 검사는 원 티커 tg로 (day, tg, kind) in done을 확인함. 프로세스 재실행 시 done에는 (day, 'hold', kind)만 로드되어 lookback=3 구간 내 같은 사건이 반복 추가됨.
* 해결 방안: 보유 종목은 target='hold'로 저장하더라도 중복 키를 (day, 'hold' if hold else tg, kind)로 맞추거나 비공개 해시(salted hash) 기반 dedup 키를 사용.
B-03: 다축 대상의 커버 검사(_covered) 비결정성
* 구분 및 심각도: Bug | High
* 대상 파일: core/thesis/memory.py (1092, 1102행)
* 문제점: 다축 대상(px:SMH 등)의 버퍼 흔적 커버 여부(_covered)가 실행마다 비결정적으로 누락됨.
* 증거: 1092행에서 px:SMH의 ax는 {'semi', 'ai'} 2개 원소 set인데, 1102행이 set(AXIS_REP.get(next(iter(ax)), []))로 임의의 1개 축만 뽑아 비교함. Python 해시 시드에 따라 'semi' 또는 'ai' 중 한 축이 검사에서 빠짐.
* 해결 방안: next(iter(ax)) 대신 {x for a in ax for x in AXIS_REP.get(a, [])}로 모든 해당 축의 대표 계열을 합집합으로 비교.
B-04: 사건 연속 발생 시 일별 중복 강화 집계
* 구분 및 심각도: Bug | Medium
* 대상 파일: core/thesis/memory.py (394-413, 448-458, 465-482, 489-491행)
* 문제점: 같은 사건이 여러 날에 걸쳐 서로 다른 날의 독립 강화로 중복 집계됨(comove·card·scout).
* 증거: surprise만 432행에서 ev=d0을 넘겨 중복 강화를 막고 있으나, scan_comove의 comove(412행)는 20일 롤링 상관이 상위 5%에 며칠 머물면 매일 다른 day로 강화됨. scan_cards(439행, days=7)와 scan_scout(465행, days=7)도 ev 없이 day=today로 넣어 7일간 같은 카드·탐사 후보가 매일 최대 7회 누적 강화됨.
* 해결 방안: scan_cards는 최신 카드 날짜(ev), scan_scout는 파일 날짜(ev=day)를 add()에 전달하고, comove는 연속 발화 구간(예: 5거래일 내 재발화)을 동일 사건으로 묶어 중복 강화를 차단.
B-05: 비원자적 파일 덮어쓰기 및 핸들 리소스 누수
* 구분 및 심각도: Bug | Medium
* 대상 파일: core/thesis/memory.py (107-111, 120-123행)
* 문제점: 비원자적 파일 덮어쓰기 및 _wj() 파일 핸들 미닫힘으로 크래시 시 기억 파일 손상 위험.
* 증거: _wj()(122행)는 json.dump(obj, open(p, 'w', ...))로 with 문 없이 대상 파일을 즉시 절단(truncate)하며, _wjl()(109행)도 임시 파일+os.replace 없이 직접 덮어씀. gate.py 609행도 동일.
* 해결 방안: 같은 디렉터리에 임시 파일을 with 문으로 쓰고 flush·fsync 후 os.replace(tmp, p)로 원자적 교체.
B-06: null_max() 캐시 키 정보 누락으로 인한 분포 혼입
* 구분 및 심각도: Bug | Medium
* 대상 파일: core/thesis/gate.py (243-256, 284-285행)
* 문제점: null_max() 캐시 키에 diff 여부와 날짜 틀 정보가 빠져 cache=True 호출 시 대리 분포가 섞일 수 있음.
* 증거: 284행 cache_key는 (pair.ma.key(), pair.mb.key(), len(pair.specs))만 포함해 diff_a/diff_b 및 _maps의 실제 날짜 간격·결측 패턴을 구분하지 못함. 균일한 m5() 외 실제 풀에서 cache=True를 쓰면 오판 가능.
* 해결 방안: cache_key에 (pair.da, pair.db, tuple(len(m) for *_, m in pair.specs))를 포함.
D-01: 설계상 '판과 어긋나면 증거 두 배' 규칙 미반영
* 구분 및 심각도: Design | Medium
* 대상 파일: core/thesis/memory.py (599-605, 637-650행)
* 문제점: 설계(MEMORY.md 16행)의 '판과 어긋나면 증거 두 배' 규칙이 단기 재생 문턱(_need)에 미구현.
* 증거: MEMORY.md 16행은 살아 있는 판과 같은 방향이면 문턱 낮게, 어긋나면 증거 두 배를 명시하나, _need()(603-604행)는 방향(sign)을 보지 않고 _frame_of(a, b)가 있으면 무조건 s *= 0.75만 적용함(반대 방향 -0.7은 장기 _lo_init 648행에만 존재).
* 해결 방안: 동결 해제 후 _need()에서 판 내 기존 사람 고리와 방향이 반대인 흔적은 문턱을 2배(또는 days/src 상향)로 적용할지 설계와 코드 중 하나를 정합화.
D-02: 장기 감쇠 감쇠식의 파라미터 미반영
* 구분 및 심각도: Design | Medium
* 대상 파일: core/thesis/memory.py (305-315행)
* 문제점: 장기 감쇠(decay)에 빈도 맞춤·pinned 면제·국면 깃발(τ 절반)이 반영되지 않음.
* 증거: 단기 _decay_one()(284-292행)은 pinned 면제, _gap() 빈도 맞춤, _slow(today) 국면 τ 절반을 모두 적용하지만, 장기 감쇠(305-315행)는 고정 TAU_LONG=182 및 G.decay_lo(e, days)만 호출함.
* 해결 방안: 동결 해제 후 장기 고리에도 느린 발표 주기(월/분기) 보정과 국면 깃발 시 감쇠 가속 여부를 명시적으로 결정해 반영.
D-03: 그림자 고리 에피소드 채점 누락으로 인한 lo 갱신 불가
* 구분 및 심각도: Tuning | Medium
* 대상 파일: core/thesis/memory.py (832-845, 877-888행)
* 문제점: 그림자 고리는 에피소드 채점에서 제외되어 6주 동안 로그오즈 lo가 갱신되지 않음.
* 증거: 878행이 state=='그림자'인 고리를 에피소드 채점에서 건너뛰므로, 837행의 공식 승격 조건(formal_p_ok & sigmoid(lo)>=0.5 & 6주)을 만족하려면 초기 lo0+ln(BF)만으로 이미 >=0이어야 함(stat 사전값 lo0=-3.48에 최대 ln(20)=+3.00을 더해도 -0.48로 0 미만이라 단독 승격 불가).
* 해결 방안: 동결 해제 후 그림자 고리도 에피소드(lo)만 비공개 채점하거나, 28일 이후 재검증(add_evidence)이 그림자 고리에 정기 호출되도록 경로를 열어 승격 가능성을 확보.
D-04: 판당 장기 고리 상한 미구현 및 동점 정렬 안정성 결여
* 구분 및 심각도: Design | Low
* 대상 파일: core/thesis/memory.py (790-807, 1650-1651행)
* 문제점: 설계(MEMORY.md 36행)의 판당 장기 고리 상한(4~7개) 미구현 및 top(buf, 7) 동점 정렬 미정의.
* 증거: MEMORY.md 36행은 판마다 장기 고리 4~7개 상한과 약한 고리 보관함 이동을 규정하나 replay()에 해당 제한이 없음. 또한 top()(1650행)은 key=lambda t: -t['s']만 사용해 동점 시 입력 순서에 의존.
* 해결 방안: 동결 해제 후 replay() 말미에 판별 장기 고리 상한 점검을 추가하고, top() 정렬 키를 (-t['s'], -len(t.get('hits') or []), t.get('last', ''))로 안정화.
