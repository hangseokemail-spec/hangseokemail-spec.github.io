# 서버 확인 묶음 결과 (a-takeover 일감 20261220-1020) — API 실행기

- 한 곳: 서버 작업 사본·서버 로그(/srv/seoks/logs, /srv/seoks/state) · 2026-12-20 11:25~11:50 KST
- 커밋: cea439af1 계열(1·2번), seokonomy-judge(4번), workroom-state own_clone(1번 덧) — 모두 core/runner/jobs.json 한 파일

## 1. workroom-state 연속 실패 → 고침
- 첫 오류: 12/18 17:13 뒤 `set -e` 아래 `chgrp -R`이 서버 API가 만든 orders/done(다른 사용자 소유)에서 실패 → python까지 못 감. 이 부분은 12/20 09:11 보고길 점검 커밋(192ac35fe)이 `|| true`로 이미 고침.
- 새로 찾은 것: 그 뒤에도 **05:50 뒤 한 번도 돌지 않음**(state-quick last_end 05:50, 로그도 05:50이 끝). 고친 명령을 손으로 돌리면 rc=0·state.json 정상(구성원 10·프로젝트 6·소식 185).
- 까닭: 허브 사본 잠금(repo-허브@main)을 api-exec·agent-tasks(한 번에 10~60분)와 같이 씀 — 그 사이 매 2분 칸이 잠금을 못 잡고 넘어감. 명령은 그 사본을 쓰지 않고 `$RUNNER_HUB`만 읽음.
- 고침: `own_clone: "watch"`(signal-watch·deploy-watch와 같은 짧은 사본 잠금, 디스크 더 안 듦) + `starve_min: 10`(우선 6이라 차례에서도 밀려서). 손으로 한 번 돌려 state.json을 지금 값으로 맞춤.
- 확인: 12:04:57 서버 회차 성공(rc=0, fail_streak 0, state.json 갱신) — 424번 연속 실패 끝.

## 2. 꺼진 작업
- shadow-hk: `enabled: false` + off_note(19번 연속 실패 — HK_COOKIE 없음 + 한경 목록 HTTP 403, 지면 영향 0. 쿠키가 들어오면 다시 켬). 두 회차(21:40·03:20) 모두 한 작업이라 같이 꺼짐.
- etf-krx-probe: `enabled: false` — 깨우기 파일로만 도는 한 번짜리 시험이고 12/12 22:08 probe_datagokr_etf.json에 성공(1196건)이 이미 있어 할 일 끝남.
- chart-weekly: **끄지 않음**(일감 문구와 다르게 판단) — 계산은 12/5·12/12 모두 끝까지 성공하고 '올리기 5번 실패(부딪힘)'만 났음. 끄면 Picker 주간 검토가 멈춘다. 대신 둘째 커밋(chart/data·db)에도 `theirs`(첫째와 같게), 12/19 10:43 칸이 자리 다툼으로 기록 없이 사라져 `late_ok_min: 600`. 다음 토 12/26 10:43 회차가 확인.

## 3. 실적 레이더 CVX·TTE 매출 → 이미 처리됨(다시 안 함)
- 12/20 05:18 크로스체크 커밋 7a7c278b2: CVX revenue는 coverage.py FIX(FY2026Q3 65,237 — 보도자료 Sales and other operating revenues, 우리 옛 값은 Total revenues and other income), TTE revenue는 KNOWN(61,859 — 원문 Revenues from sales, 소비세 제외 / Yahoo는 소비세 포함). 무게·문턱 그대로.

## 4. 석코노미 안티그래비티 채점 답이 안 온 까닭
- 일감 기록 에러 아님. **12/19 11:05 ask 칸 자체가 안 돎**(그날 seokonomy-judge 기록은 15:30 read 한 번뿐 — 자리 다툼에 late_ok_min 60을 넘겨 칸이 조용히 사라짐) → 일감 `20261219-gem-석코노미판정`이 만들어지지 않아 15:30 '판정 결과 아직 없음', 12/20 05:09 합치기는 페이블 한 자리(82 pass)만.
- 고침: late_ok_min 240(15:30 read 전엔 줍게)·우선 8. 12/19 호는 이미 일요일 07:00 공개 지나 다시 묻지 않음.
- 전략실 몫: 12/20 석스님 절대 규칙(GPT·제미나이는 CLI로, 서버 일감 통로로 새로 보내지 않음)에 따라 judge_v3 ask를 agy CLI 직접 부르기로 바꿀지 결정.

## 5. 12/20 00:59 시한 넘김 5건
- 실행기 전체 정지 아님 — 12/19 하루 큰 자리는 매시 작업을 돌렸음(로그 수백 건). **agent-tasks 한 작업만 12/18 22:05 → 12/20 00:59 약 27시간 차례를 못 받음**(큰 자리를 배포 등이 계속 잡음). 00:59에 겨우 돌며 쌓인 21건을 한꺼번에 시한 넘김으로 닫음(travel 여행핀패널 3·so-code·so-film2 포함).
- 이미 12/20 07:00 커밋 2f7b14d14(starve_min 30)로 고쳐졌고, 그 뒤 07:42~11:09 여섯 번 정상으로 돎.

## 석스님 손
- 없음(HK_COOKIE는 넣고 싶을 때만 — 지면 영향 없음).
