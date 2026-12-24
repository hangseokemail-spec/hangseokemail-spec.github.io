---
name: seoks-dev
description: 석스님의 앱·게임·시뮬레이터·서버 코드를 새로 짜거나 고칠 때(기능 추가·버그 고치기·개편) 사용 — 짧은 계획, 계산 코드는 확인부터, 원인부터 찾는 고치기, 실제 화면을 사용자처럼 눌러 본 뒤에만 '끝' 보고.
---

# 석스 개발 규율 — "구현 완료했습니다"를 믿을 수 있게

> 판 2026-12-22 · 원본: 허브 `core/skills/seoks-dev/SKILL.md`. 계정에 저장된 사본을 읽고 있다면, 열 수 있을 때 원본(허브 또는 https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/skills/seoks-dev/SKILL.md)의 판 날짜를 보고 더 새것이면 그 글을 따른다. 못 열면 이 글대로 한다.

obra/superpowers(MIT)의 계획·테스트 먼저·원인 찾기·완료 전 검증과, Playwright로 사용자처럼 눌러 보기를 석스님 규칙에 맞게 줄였다. **Superpowers와 다른 점: 사람 승인 관문이 없다.** 석스님 규칙대로 확신 80 이상이면 묻지 않고 끝까지 한다(미만이면 "확신 N — 이유, 제가 고르면 A"). 아이디어를 캐묻는 일은 석스님이 '그릴해줘'라고 부를 때만(grill-me).

## 1. 짧은 계획 — 파일 2개 이상이거나 단계 3개 이상일 때만
5~15줄로: 바꿀 파일 · 순서 · 단계마다 **통과 증거**(어떤 명령·화면이 무엇을 보이면 끝) · 멈출 곳. 주문서·일감에 그대로 붙인다. 작은 고침은 계획 없이 바로.

## 2. 계산 코드는 확인부터 (테스트 먼저)
- 점수·판정·수익률·환산처럼 숫자를 내는 코드는 바꾸기 전에 **알려진 답으로 실패하는 확인**(짧은 assert 몇 줄)을 먼저 만들고 → 실패를 보고 → 고치고 → 통과를 본다.
- 확인 파일은 그 코드 옆(`tests/` 또는 `tools/`)에 남겨 다음 세션도 돌린다. 화면 꾸미기·문구는 이 절 대신 4절.

## 3. 고치기는 원인부터
- 재현 → 로그·자료에서 원인 한 줄 → 그 원인을 고침 → 같은 재현으로 확인.
- 증상 덮기 금지: 오류를 try/except로 삼키기, 숫자 박아 넣기, 점검식 끄기.
- 두 번 고쳐도 안 되면 가정이 틀린 것 — 처음부터 다시 본다. 같은 고장이 두 번째면 재발을 막는 점검식이나 서버 작업을 같이 넣는다.

## 4. 사용자처럼 눌러 보기 — '끝' 보고 전에 반드시
웹 화면을 바꿨으면 실제 브라우저(Playwright)로 연다. 빌드·테스트 통과만으로 끝이라고 하지 않는다.
- 가판대(seoks.app): `python3 tools/check.py <탭>` — 기기 11가지, 오류·높이·넘침.
- 모든 화면: `python3 core/ui/audit_textfit.py --url <주소>` — 들쭉 0.
- 그 밖의 앱·게임·시뮬레이터: `python3 core/tools/userflow.py <주소>`(있으면, 없으면 같은 항목을 짧은 Playwright 코드로) —
  ① 아이패드 프로 먼저, 휴대폰·PC까지 열기 ② 콘솔·페이지 오류 0 ③ 버튼·탭을 하나씩 눌러 반응 확인 ④ 가로 넘침 없음 ⑤ 로그인·저장·게임 한 판 같은 핵심 흐름 한 바퀴 ⑥ 스크린샷을 Read로 직접 본다.
- 화면 디자인 검수(미감·실용·요즘다움·석스 원칙 네 항목, 평균 8점)는 스킬 seoks-design 4절 — 기능 검수와 같이 끝 보고 전에.
- 숫자가 나오는 화면은 화면 숫자를 풀(`core/data`) 값과 대조한다.
- 움직임(애니메이션·게임)은 녹화하거나 장면을 뽑아(스킬 seoks-watch) 본다.

## 4-1. 잠금 앱 — 같은 기기 1년 기억 (2026-12-19 석스님 "비번 치고 들어가는 모든 앱들 동일")
- 비밀번호 화면은 서버가 주는 HttpOnly·Secure 쿠키(Max-Age 1년)로 기억하고, 비밀번호를 바꾸면 모든 기기가 다시 묻게(서명 열쇠에 해시를 섞음). Caddy basic_auth를 새로 쓰지 않는다(아이패드가 앱을 닫으면 잊음) — 서버 사이트는 공용 `core/server/auth/`(seoks-auth, `install.sh` 다시 돌리면 새 basic_auth도 바꿈). 서버가 없는 앱(Apps Script·정적)은 localStorage가 사파리에서 7일 안 쓰면 지워질 수 있다는 한계를 화면 안내·HANDOVER에 적는다.
- **/api/keep 쓰는 법(12/19 — 사파리 7일 정리 막기, seoks.app 위 화면은 처음부터 이 길)**: localStorage에 열쇠·세션을 둘 때 `const seoksKeep = async () => window.SeoksKeep || (await import('/core/ui/keep.js?v=1').catch(() => 0), window.SeoksKeep);` 한 줄을 두고, 저장할 때 `K.set('<앱>', 문자열)`, 지울 때(로그아웃·비번 틀림) `K.del('<앱>')`, localStorage가 비었을 때만 `await K.get('<앱>')`으로 되살린다. 쿠키는 Pages 함수(`core/radar/cf_functions/api/keep`)가 서버 비밀 KEEP_SECRET으로 잠근 암호문(HttpOnly·Secure·SameSite=Lax·1년)이라 비밀번호·해시가 평문으로 안 남는다. 앱 이름은 `[a-z0-9-]` 24자, 값은 1500자 안. github.io·오프라인이면 조용히 null(예전처럼 localStorage만). 점검 `node core/tools/test_keep_fn.mjs`.

## 5. 끝 보고
- 실제로 돌린 명령과 결과를 한 줄씩. 돌리지 않은 것은 '안 돌림'으로 적는다.
- '확인한 것'과 '못 확인한 것(까닭·대안)'을 나눈다.
- 50줄↑·서버·발행 경로 코드는 기존 규칙대로 `second_opinion.py ask --kind code`.

원본: 허브 `core/skills/seoks-dev/SKILL.md` (2026-12-18 전략실).
