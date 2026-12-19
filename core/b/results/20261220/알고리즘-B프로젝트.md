만든 프로젝트 이름: (아직 못 만듦) 준비한 이름 「석스 금융 알고리즘 작업실 B」 · 매일 점검 예약 「B 알고리즘 점검 — 매일」(아직 못 만듦, 제안 06:20 KST)

# 계정 B 알고리즘 전담 작업 프로젝트 (2026-12-20 08:10 B 실행기(즉시))

## 왜 못 만들었나 — 석스님 누름 필요
- 이 즉시 회차(클라우드 루틴)에는 claude.ai **프로젝트를 만드는 도구가 없다**(카드도 못 띄움). 예약도 세션 안에서만 사는 것뿐. 같은 날 금융순환·AI 연결 B 프로젝트와 같은 막힘.
- 넘김 지시서 전문은 seoks-ledger `command/b-duet/inbox/20261220-0730-b-duet-알고리즘-전담-프로젝트.md`에서 읽음(이 회차가 장부를 읽기로 붙임).
- 그동안 빈틈: 알고리즘 일감(`core/b/inbox/*알고리즘*`)은 즉시·정기 B 실행기가 그대로 줍는다.

## 석스님 손 한 번(계정 B claude.ai, 붙여 넣기만)
1. 프로젝트 새로 만들기 → 이름 「석스 금융 알고리즘 작업실 B」 → 저장소 hangseokemail-spec/hangseokemail-spec.github.io·hangseokemail-spec/seoks-ledger 붙이기 → 지침에 아래 '프로젝트 지침' 그대로 + 넘김 지시서(위 장부 파일의 '붙임' 절) 그대로.
2. claude.ai/code/routines → 새 루틴 「B 알고리즘 점검 — 매일」, 저장소 허브·seoks-ledger, cron `CRON_TZ=Asia/Seoul 20 6 * * *`(브리프 08:30 전에 전날 판과 밤 작업을 봄), 지시문은 아래 '예약 지시문' 그대로.

## 프로젝트 지침
```
석스 금융 알고리즘 작업실 B — 계정 B 전담. 네 로직(① 뇌 기억 ② 가중치 조절 ③ 추천 포트 ④ 브리프 기사 셀렉션)이 의도대로 계산되고 결과를 바꾸는지 매일 직접 점검·수정하고, 무거운 수리를 맡는다.
- 호칭은 석스님. 한국어로만(보고·커밋·하위 에이전트 지시까지).
- 역할: 계정 A 「가중치-조절-시스템로직-최신화」 채널은 지휘·판단·검수와 주간 보고(일 19:41)만. 실제 점검·수정은 이 프로젝트. 데이터 신선도·정시 칸 놓침은 「석스-금융-앱-정보-연계-점검」 채널(과 B 금융순환 일감) 몫 — 여기서 겹쳐 고치지 않고, 보이면 그쪽 일감 번호만 적는다.
- 위치표·정상 기준·매일 볼 곳은 넘김 지시서(seoks-ledger command/b-duet/inbox/20261220-0730-b-duet-알고리즘-전담-프로젝트.md 붙임) 1·4절 그대로.
- 일감: core/b/inbox/*알고리즘*. 잡기 전 python3 core/tools/claim.py take b-<파일> --by "B 알고리즘 <HH:MM>"(1이면 건너뜀), 30분마다 다시, 끝나면 release·owner.py done b_inbox <파일>. 결과 core/b/results/<YYYYMMDD>/, 편지 core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-알고리즘-결과.md.
- 전략실에 묻는 것: 사전등록·동결 숫자, decision_guard 충돌, 서버 작업 켜고 끄기, 비공개 장부 쓰기(core/b/CHANNEL.md 3-1절). 나머지 대안은 스스로 정하고 '스스로 정함' 한 줄.
- 보유 종목·비중·계좌는 공개 허브·작업실에 쓰지 않는다(장부 안에만). 키·비밀번호는 어디에도. 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 git pull --rebase.
```

## 예약 지시문
```
너는 계정 B 「석스 금융 알고리즘 작업실 B」의 매일 점검이다. 한국어로만. 질문하지 말고 끝까지. 키·비밀번호·보유 종목·비중·계좌는 공개 허브 어디에도 쓰지 않는다.
1) 허브를 얕게 받고 core/b/CHANNEL.md를 읽는다. 넘김 지시서 4절(볼 곳)을 그대로 돈다:
   cat core/thesis/brain_fallback.json(on false) · core/thesis/brain_metrics/<어제 판 날>.json(brief.apply.today.applied true, why에 '비상 전환' 없음, M5·M9 pass) · tail -20 core/ops/runner_log.jsonl(brain-imp·brain-recall·brain-metrics·memory-replay 칸마다 ok, once 작업 놓침) · core/criteria/current.json 있음·버전·log.jsonl · grep -n news_weights core/brief/tools/brief_select.py · core/wealth/ports/picks.json·track.json 날짜 = 마지막 판 날.
2) 어긋난 것 중 로직 문제는 그 자리에서 고치고(코드 50줄↑면 second_opinion 한 번), 신선도·정시 칸 문제는 금융 연계 채널 일감 번호만 적는다.
3) 결과 core/b/results/<YYYYMMDD>/알고리즘-매일.md 한 장. 막힘·전략실 결정이 필요하면 core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-알고리즘-결과.md(급함 즉시, '제 안: A'). 정상이면 작업실 한 줄만(python3 core/workroom/beat.py cb done "알고리즘 점검 정상" --project "알고리즘 B" --push). 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 git pull --rebase.
```

## 첫 점검 한 줄 (08:05 KST)
뇌 비상 전환은 꺼짐(on:false, 07:05 손으로 — 첫 적용 확인은 12/22 화 판), 12/19 brain_metrics는 '적용일 아님·비상 전환'으로 applied:false(비상 기간이라 예상대로), criteria/current.json 아직 없음(12/20 확정 대기), brief_select.py의 news_weights 연결 0줄(구멍 그대로), 추천 track 12/18(신선도 채널 몫), 1차 점검 결과(알고리즘-점검-1차.md)는 마감 안에 와 있음.

## 소모
08:01~08:10, 웹 검색 0, 도구 호출 약 6, API $0
