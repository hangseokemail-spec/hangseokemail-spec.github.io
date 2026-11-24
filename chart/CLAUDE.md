# Seok's Chart — 이 폴더를 고치는 Claude에게

https://hangseokemail-spec.github.io/chart/ 는 미국 주식 티커를 넣으면 차트만으로 **판단 결과 · 지금 볼 것 · 앞으로 계획**을 보여 주는 정적 웹앱이다. 근거(9개 각도, 판정자 의견, 보조지표, 패턴, 수치, 용어 풀이)는 접어 두고 누르면 펼친다.
같은 저장소의 가판대·stock·question 파일은 고치지 않는다. 설계 근거는 claude.ai 프로젝트 「기술적 분석 앱」의 `claude/ta-db/` 문서.

## 규칙
- 화면 글·커밋 메시지·보고는 한국어. 마이너스는 U+2212(−). 상승 빨강·하락 파랑(한국식).
- 화면에는 AI 모델 이름을 쓰지 않고 **판정자 A·B·C**와 **의견 종합**(내부 이름 D)으로만 쓴다(A 추세·국면, B 패턴·매매 가격, C 위험·반대 근거, D 의견 종합: 세 판정자 가격 비교·중앙값·총평·최종 조언).
- 올리기 전 `git pull --rebase`, 커밋 신원은 저장소 맨 위 CLAUDE.md와 같게. 공개 저장소다. 키·비밀번호를 쓰지 않는다.
- 수치는 코드로 계산하고, AI는 해석과 판정만 한다. 차트 그림을 보고 수치를 읽지 않는다.
- 판단 공식은 표본 밖 검증(해마다 과거로만 학습 → 다음 해 시험)으로만 바꾼다. 화면은 투자 자문이 아니라는 고지를 유지한다.
- **'기업 분석' 탭**(2026-11-25 선생님 결정): 선생님의 다른 앱 「미국 초거대 기업 TOP100」(`/top100/`, 저장소 hangseokemail-spec/top100)을 iframe으로 띄우기만 한다. top100의 코드·자료는 고치지도 복사하지도 않는다(시세·기업 추가는 그쪽에서 자동). 안쪽 주소: 목록 `#top`, 기업 `#co-{티커 소문자}`(BRK-B → `#co-brk-b`), 특정 탭 `#co-{티커}--{sum·biz·grow·mvr·res·mix·cap·comp·val·senti·tech·cal·src}`. 상세 분석이 없으면 '기본 정보'만, 목록에 없으면 "찾지 못했다"가 나오는 것이 정상.

## 주기 작업
| 주기 | 문서 | 하는 일 |
|---|---|---|
| 화~토 07:10 KST | `.github/workflows/chart-daily.yml` | GitHub Actions: 시세 받기 → 전 종목 특징 계산 → **시총 상위 100 + 요청 종목** 파일만 다시 씀(`engine.py <시세 폴더> --daily`), db/log 기록. AI 판정(view)은 9일 안이면 그대로 둔다 |
| 평일 미국 장 시간 15분마다 | `.github/workflows/chart-live.yml` | `tools/live.py`: 상위 100 + 요청 종목 + SPY 지금 가격만 `data/live.json`에(15~30분 지연). 판정은 바꾸지 않고 화면 가격·계획 거리·가격 사다리·보드 칸에만 쓴다. 토큰 사용 없음 |
| 매주 토요일 10:43 | `WEEKLY.md` | 시총 상위 100 + 요청 종목: 시세 갱신, 전 종목 분석, 판정자 A·B·C(갈리면 D) 판단, 기록·채점, 보고서 |
| 매달 2일 | `MONTHLY.md` | 모델 재학습(채택 규칙), 지표 예측력(IC), 판정자 가중치 조정, 논문 검토·새 기법 시험 |
| 요청 때 | 아래 | "XXX 분석" → `db/watch.json`에 더하고 그 종목만 A·B·C(처음 보는 종목이면 D) 판단 |

요청 종목 하나 판단: 시세 받기(`fetch.py <시세 폴더> --only XXX,SPY,…`; 시장 폭 계산을 위해 universe 전체 시세가 필요하면 전체를 받는다) → `engine.py <시세 폴더> XXX` → `packets.py`로 묶음 → `prompts/judges.md`대로 A·B·C → `aggregate.py week` → 필요하면 D → 다시 `aggregate.py week`.

## 파일
| 파일 | 하는 일 |
|---|---|
| `index.html` `style.css` `app.js` | 화면. 주소에 티커가 없으면 **시총 상위 100 보드**(시장 요약, 판정 분포, 분류 탭, 판정 색 칸, 판단 성적표). 티커 화면: 맨 위(판단·확신도·볼 것·계획·가격 사다리·비중 제안) + 차트(일봉·주봉·월봉, 이동평균·매수매도손절·지지·저항·매매 콜 화살표·패턴 표시 선택, 십자선 정보, 지금 차트 읽기, 콜 성공률) + 접는 근거(각도 → 항목 → 뜻·읽는 법). 최근 본 종목은 기기에만 저장(`seoks-chart-recent-v1`). 머리 바로 아래 탭 **차트 분석 \| 기업 분석**: 기업 분석은 `#app`(차트 쪽 전부)을 숨기고 `#co-pane`의 iframe 한 칸만 보인다(높이 = 100dvh − 머리 − 탭 줄, `--co-top`). iframe은 처음 그 탭을 열 때 만들고 그 뒤엔 숨기기만, 종목이 바뀌면 `contentWindow.location`의 # 만 바꾼다(replace, 다시 불러오지 않음). 보드면 `#top`. 마지막 탭은 `seoks-chart-tab-v1`(주소 #티커에는 넣지 않음). 오른쪽 '새 창으로 열기'는 iframe의 지금 주소. CSS·JS를 고치면 index.html의 `?v=` 값을 올린다 |
| `data/h/{티커}.json` | 주봉 300·월봉 240개 + 매매 콜(표본 밖 예측 상위 2% 매수 ▲, 하위 2% 매도 ▼, 20거래일 뒤 시장 대비 채점)과 성공률. 전 종목 갱신(주간) 때 `history.py`로 씀 |
| `data/features_ko.json` | 판단 항목 86개의 이름·각도·표시 형식·뜻·읽는 법(화면 설명) |
| `db/calls_oos.json` | 2012~ 표본 밖 매매 콜 전체(월간 재학습 때 `history.py calls`로 다시 만듦) |
| `data/index.json` | 종목 목록(판정·출처·국면·시총 순위·AI 판정 여부) |
| `data/t/{티커}.json` | 종목 분석: `view`(화면 맨 위), `model`(확률·10단계·각도별 기여), `indicators`(보조지표 24종), `patterns`, `levels`, `chart`(320봉 OHLCV + 200일선. 20·50일선·RSI·MACD는 화면이 계산 — 매일 올리는 파일 크기를 줄이려고), `ai`(A·B·C·D) |
| `data/model/` | 다각도 모델(LightGBM 3개: 20일 시장 대비 상승, 바닥 근처, 고점 근처) + `meta.json`(특징 목록, 10단계 경계·성적표, 검증 결과, 중요도) |
| `data/glossary.json` | 용어 풀이(패턴 59종 + 용어). 화면에서 이름을 누르면 나온다 |
| `data/stats.json` | 패턴 20년 검증 통계(신호 × 시장 국면 × 변동성) |
| `db/universe.json` `db/sp500.csv` `db/watch.json` | 분석 대상(S&P 500 + 미국 상장 시총 상위 100 + 요청 종목) |
| `db/log/{날짜}.json` | 그날 모든 종목의 모델 판정 기록(채점용) |
| `db/judgments/{날짜}.json` | AI 판정 기록(A·B·C 표, 집계, D, 최종) |
| `db/grades.json` | 채점: 출처(모델·판정자 A·B·C·D·AI 최종)·판정·국면·기간별 5·20·60거래일 성적, 매수가 체결·손절·목표 도달 |
| `db/weights.json` | 판정자 가중치(월간 조정) |
| `db/indicator_ic.json` | 지표별 예측력(alphalens IC) 전체·최근 12개월 |
| `db/papers.json` `db/papers_seed.txt` | 논문 DB(한 번 본 논문은 다시 찾지 않음) |
| `db/reviews/` `db/model_decisions.json` `db/model_history/` `db/ideas.json` | 주간·월간 보고서, 모델 교체 기록, 새 기법 시험 기록 |
| `tools/universe.py` `fetch.py` | 종목 목록(나스닥 전체 시총 순위) · 시세(야후, 증분) |
| `tools/features.py` | 다각도 특징 86개(추세·모멘텀·되돌림·보조지표·거래량·변동성·상대강도·시장·패턴). TA-Lib + ta + pandas-ta-classic |
| `tools/model.py` | 학습·걷어가기 검증·보정표·저장 |
| `tools/engine.py` | 전 종목 분석 → data/t, index.json, db/log |
| `tools/grade.py` `aggregate.py` `packets.py` `weekly.py` `monthly.py` `ic.py` `papers.py` | 채점 · A·B·C·D 집계 · AI 자료 묶음 · 주간/월간 코드 단계 · 지표 IC · 논문 DB |
| `prompts/judges.md` | 판정자 A·B·C·D 지시문 |

## 검증 결과(2026-11-24, 2012~2026 표본 밖)
- 다각도 모델 AUC 0.518(최근 3년 0.535, 최근 1년 0.571). 10단계 종목 20일 뒤 시장 대비 적중 53.7%, 1단계 48.7%(평균 50.3%).
- 이전 규칙 점수(v0.1)는 AUC 0.494로 우연보다 못해 폐기. 변곡점(바닥·고점 근처) 예측은 AUC 0.50 안팎으로 판단에 쓰지 않음(매달 재시험).
- 단일 보조지표의 예측력은 매우 약함(IC 0.02 안팎). RSI·스토캐스틱·볼린저 위치는 높을수록 약간 덜 오름(되돌림).

## 남은 일
- 매일 갱신은 시총 상위 100 + 요청 종목만(2026-11-24 선생님 결정). 저장소가 하루 약 1MB씩 늘어난다 — 1년 뒤 용량을 보고 오래된 db/log를 월별로 묶는다.
- 상장 1년 미만 종목(ANT 등)은 분석 제외 또는 제한 표시.
