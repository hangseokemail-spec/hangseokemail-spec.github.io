---
name: "seoks-hub-register"
description: "석스님이 링크(주소)를 주면 seoks.app 홈페이지(옛 가판대)의 맞는 탭에 카드·표지를 등록하고 Cloudflare에 바로 배포까지 할 때 사용. '홈페이지에 올려줘', '가판대에 올려줘', '놀이 탭에 올려줘', '이것도 넣어줘'+주소 요청."
---

# 홈페이지(seoks.app) 등록

> 판 2026-12-22 · 원본: 허브 `core/skills/seoks-hub-register/SKILL.md`. 계정에 저장된 사본을 읽고 있다면, 열 수 있을 때 원본(허브 또는 https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/skills/seoks-hub-register/SKILL.md)의 판 날짜를 보고 더 새것이면 그 글을 따른다. 못 열면 이 글대로 한다.

석스님이 주소(와 짧은 설명)를 주면 카드 등록부터 seoks.app 배포·확인까지 끝까지 알아서 한다. 중간에 묻지 않는다(확신 80 미만일 때만 "확신 ○○ — 이유, 제가 고르면 A"로). 모든 글·커밋은 한국어. 저장소 `tools/GUIDE.md`(가판대 지침)가 이 스킬보다 우선한다.

화면은 GitHub Pages가 아니라 **Cloudflare(seoks.app)** 다. 허브에 푸시하면 서버 작업 `deploy-site`가 바뀐 것을 알아채 몇 분 안에 배포한다(7절).

## 0. 준비 (짧게)
- 가판대 저장소를 push 권한으로 붙여 `/home/claude/hangseokemail-spec.github.io`에 받고 `git pull --rebase`.
- 저장소 `tools/GUIDE.md`를 읽는다(2026-12-22 맨 위 `CLAUDE.md`에서 옮김, 절 번호 그대로). 인수인계서는 결정 이력·남은 일이 필요할 때만.
- 큰 파일(`hub.js`·`index.html`)은 `grep -n`으로 자리를 찾고 근처만 읽는다.

## 1. 사이트 파악
- 그 앱이 가판대 저장소 안 폴더인지(`ls`) 별도 저장소인지(`list_repos`) 확인.
- 읽기는 공개 주소 `curl`로: 제목·설명, 목록 JSON(호가 있는가), 앱 색, `home.js` 줄이 이미 있는가, 잠금(비밀번호) 여부, 화면 전체를 덮는 발표 화면이 있는가.
- 일정은 그 앱의 CLAUDE.md/README에서 확인한다(추측 금지). 별도 저장소는 **단추 줄을 넣어야 할 때만** push로 붙인다.

## 2. 어떤 카드로
- 호가 있고 목록 JSON이 열려 있다 → `index` 어댑터(요약은 그 앱 목록 JSON 항목의 `summary` 칸을 `"summary": "{summary}"`로 연결 — 앱이 발행 때 직접 씀).
- 매일 바뀌는 공개 데이터가 있는 도구 → 전용 어댑터(Stock·Picker처럼) 고려.
- 잠겨 있거나 호가 없다 → `static`. 잠긴 앱은 데이터를 읽지 않고 카드·표지에 내용(종목·작품·사람 이름, 수치)을 쓰지 않는다. 정해진 주기가 있으면 `cad`.
- 탭: 지금 탭은 `projects.json`의 `tabs`와 저장소 `tools/GUIDE.md` 맨 위 문장이 기준이다(2026-12-01 현재 오늘·금융·놀이·사람·생명·서재 — 게임·재미로 만든 것 = 놀이, 투자 = 금융, 성향·사람 이해 = 사람, 생명과학 = 생명, 읽을거리 = 서재). 맞는 탭이 없으면 새 탭(`tabs`에 id·name·note). **카드가 한 줄을 넘어도 탭을 나누지 않는다(2026-12-03 20:43 석스님 고정 결정 — 11/26 "7장이면 나누기"를 바꿈).** 프로그램에 `shelf`(정보지 `read`·도구 `tool`·놀이 `play`, 12/22 석스님)를 꼭 적고, 탭에 `subs`가 있으면(놀이) 맞는 갈래에 새 id를 넣고 프로그램에 `added: <오늘 날짜>`를 적는다. 접힌 목록은 없고 앱이 늘면 칸이 나뉜다(12/24). 탭 `order`가 있으면 거기에 넣고, 그 탭 `note`에 새 앱을 한 구절 넣는다.
- 숫자(단계·그림·문제 수 등)는 앱 페이지의 JS 자료를 직접 세어 쓴다(추측 금지).
- `projects.json`은 기존 들여쓰기 그대로 쓰고(파이썬으로 고칠 때 indent 맞추기) diff가 추가 줄만 나오는지 본다.

## 3. 카드 문구
- `name`은 한 줄에 들어가게(길면 줄임), `source.label`·`statusText`도 한 줄.
- 제목(`source.title`)과 요약은 겹치지 않게. 요약은 핵심 생각을 완결된 한 문장, 80자 안팎, 말줄임표·"~를 다룹니다" 금지. 말투: Nova·해요체 앱(결·모둠결·단골·오목·구구탑)은 해요체, 나머지 한다체.
- **요약은 앱이 직접 써서 준 문장을 그대로 싣는다(2026-12-02 선생님 결정 — 가판대·본부가 따로 읽고 쓰지 않는다).** 등록·업데이트 편지의 '카드 요약'을 `source.summary`에 넣거나(도구·게임), 앱 자료의 `summary` 칸을 연결한다(호가 있는 앱). 글자 수·한 줄 맞춤만 손본다.
- 편지에 요약이 없으면 그 앱 받는 길(`core/signal/<앱>/inbox/` 등)로 "카드 요약 한 문장(원칙: 위 줄)을 보내 달라" 답장하고, 카드는 요약 칸을 비운 채 설명만으로 먼저 올린다. 석스님이 대화에서 설명을 주면 그 문장을 그대로 쓴다.

## 4. 겉모습은 `tile` 한 칸 (2026-12-24 새 첫 화면)
- 탭마다 모양이 다르다: 읽을거리(`shelf: read`)는 책, 도구는 책장 칸, 놀이는 만화 칸, 사람은 책상 위 물건, 생명은 한 장. 앱은 `projects.json`의 `tile`만 채우면 그 모양에 맞춰 들어간다. 칸마다의 뜻은 `tools/GUIDE.md` 맨 위 12/24 상자.
- 꼭 채울 것: `line`(열 글자 안팎) · `img`(앱의 진짜 그림, `icons/tile/<id>.webp`, 긴 변 900px쯤·200KB 아래) · `bg`(앱의 실제 색) · `tone`(그 위 글자가 `light`인지 `dark`인지) · `find`(찾기말). 게임은 배경을 지운 주인공 `fg`와 `pop`까지 있으면 칸 밖으로 나온다. 도구는 그림 대신 `hub.js` `DRAW`에 그 앱의 그래프를 그려도 된다.
- 잠긴 앱은 `lock: true`, 그림에 내용(종목·작품·사람 이름, 수치)을 넣지 않는다. 옛 3:4 표지(`cover`, `xxxSVG`)는 새로 만들지 않는다.
- `hub.js`나 `index.html`을 고쳤으면 `node --check hub.js` 뒤 `python3 tools/copy_tabs.py`(탭 전용 주소 다섯 곳과 `?v=` 꼬리표를 맞춤).

## 5. 가판대 단추
- 앱 `index.html` 끝에 `tools/GUIDE.md` 5절의 두 줄. 이미 있거나, 앱에 '‹ 가판대' 링크가 있거나, 아이들 전체 화면 게임이면 넣지 않는다.
- 아래쪽 고정 단추와 겹치면 `data-lift`, 전체 화면 발표 모드가 있으면 `data-hide-over="선택자"`.
- 다른 저장소면 그 지침/README에 "지우지 말 것" 한 줄.

## 6. 점검·올리기
- `python3 tools/check.py <탭>` → 문제 없으면 `python3 tools/check.py` 전체 한 번(문제 줄만 나옴. 0건이어야 올린다).
- `/tmp/hub_check/`에 남은 아이패드 가로(`ipadpro11_h_<탭>.png`)와 휴대폰(`phone_v_<탭>.png`) 그림을 열어 이름과 그림이 겹치지 않는지 본다.
- `git pull --rebase` → 커밋(CLAUDE.md의 커밋 신원) → `git -c push.negotiate=true push origin HEAD:main`.

## 7. seoks.app 배포 (GitHub Actions 먼저, 서버·집 PC는 대신)
- **배포 3중 길(12/20 석스님)**: 1순위 GitHub Actions `.github/workflows/deploy-site.yml`(허브 main 푸시 즉시·10분 살피기) → 2순위 서버 `deploy-site`(25분 넘게 안 나가면, `core/tools/deploy_standby.py`) → 3순위 집 PC(45분). 급하면 `python3 core/tools/deploy_standby.py kick` 한 줄. 새 자동 작업은 1·2·3순위와 넘김 시간을 작업표에 같이 적는다.
- 허브에 푸시하면 서버 작업 `deploy-site`(`core/runner/jobs.json`)가 변경을 알아채 보통 몇 분 안에 배포한다(배포 사이 5분 간격, 하루 상한 있음). 5분이 지나도 안 보이면 `core/runner/kick/deploy-site.txt` 내용을 지금 시각 한 줄로 바꿔 푸시한다(`core/runner/kick/README.md`).
- 작업 공간에서 `core/tools/deploy_cf.py`를 직접 돌리는 것은 서버가 멈췄을 때만 쓰는 비상 길이다. 그 파일의 `SUBSITES`·`EXTRA`에 적힌 저장소를 모두 받아 `--dry`로 '빠진 저장소 없음'을 확인한 뒤에만 올린다(하나라도 빠진 채 올리면 그 주소가 사라진다). 열쇠(seoks-ledger `secrets/cloudflare.env`)는 어디에도 출력·커밋하지 않는다.
- 확인: `https://seoks.app/projects.json`에 새 id, `https://seoks.app/icons/tile/<id>.webp`, 그 탭 화면(`https://seoks.app/<탭주소>/`) 한 장. 반영될 때까지 1분 간격으로 몇 번만 다시 본다.

## 8. 문서 (바뀐 줄만)
- `tools/GUIDE.md` 맨 위 탭 배치 문장(예: 놀이 = …)에 id, 3절 표에 한 줄, 5절 단추 안 넣는 곳(해당하면)에 한 구절. `README.md` '프로그램별 읽는 곳' 표에 id. 문서 고친 것도 같은 커밋에.
- 프로젝트 「Seoks App(통합 전략팀)」 `claude/가판대-인수인계서.md`의 결정 이력에 한 줄(시각·탭·자리·표지·커밋), 남은 일이 생기면 한 줄. 문서를 새로 늘리지 않는다.

## 9. 보고
- 어디(탭·순서)에 무엇(제목·요약 한 줄)을 넣었는지, 표지, 단추, seoks.app 반영 확인 결과. 문제는 구체적인 대안과 함께. 짧게.