# 지메일 정리 규칙표 (석스님 지메일)

2026-12-07 석스님 지시("지메일도 전권 줄 테니 알아서 분류해서 옮겨놔, 안 읽은 편지가 막 생기지 않도록")로 만든 표. 다음 정리 때 이 표대로 한다. 공개 저장소라 개인 주소·이름은 쓰지 않고 **보낸 곳 도메인·종류**만 적는다.

## 하는 일 / 안 하는 일
- 함: 라벨 붙이기, 받은편지함에서 보관(INBOX 떼기), 읽음 표시(UNREAD 떼기), 명백한 스팸만 스팸 표시.
- 안 함: 영구 삭제·휴지통, 답장·전달·새 메일, 구독 해지 클릭, 링크 열기, 첨부 내려받기.
- 본문은 분류에 꼭 필요할 때만 연다. 대부분 보낸 곳·제목으로 판단.

## 라벨
| 라벨 | 뜻 |
|---|---|
| 석스-리서치 | 투자 리서치 — 브리프 저녁 소화가 읽음 |
| 시킹 알파 · FactSet · 야데니 QuickTakes | 기존 출처 라벨 — 있으면 석스-리서치와 함께 |
| 확인 필요 | 석스님이 직접 봐야 함 — **받은편지함에 안 읽음으로 둔다** |
| 결제·영수증 | 영수증·청구·구매 확인·거래 요약 |
| 서비스 알림 | 깃허브·클라우드·AI 서비스 자동 메일, 지난 보안 알림 |
| 소식·광고 | 뉴스레터(투자 외)·광고·커뮤니티 |

## 보낸 곳별 규칙
| 보낸 곳(도메인·종류) | 라벨 | 처리 |
|---|---|---|
| seekingalpha.com | 시킹 알파 + 석스-리서치 | 보관·읽음 |
| factset.com | FactSet + 석스-리서치 | 보관·읽음 |
| yardeni-research (ghost.io) | 야데니 QuickTakes + 석스-리서치 | 보관·읽음 |
| substack.com (투자 필자·요약) | 석스-리서치 | 보관·읽음 |
| themiilk.com · investingmail.com · marketscreener.com · earningswhispers.com · gurufocus.com · tipranks.com | 석스-리서치 | 보관·읽음 |
| Google 알리미(googlealerts-noreply) — 종목 뉴스 | 석스-리서치 | 보관·읽음 |
| 자기 자신이 보낸 자동 요약(유튜브 Top 7 등) | 석스-리서치 | 보관·읽음 |
| 자기 자신이 보낸 `[제미나이깨움] <일감 번호>` 메일(12/8 석스님 승인 — 제미나이 작업 '지메일 감시'를 깨우는 신호) | 제미나이깨움 | 보낸 지 1시간 지나면 보관·읽음(제미나이가 먼저 보게 바로 치우지 않음) |
| 자기 자신이 보낸 `[뮤즈깨움] <일감 번호>` 메일(12/12 O-hq-뮤즈통로 ③ — 뮤즈를 깨우는 신호. 지메일 연결 세션이 `core/agents/muse/state.json` `wake_pending`의 번호마다 본인 주소로 한 통(본문은 번호만) 보내고 그 번호를 목록에서 지워 커밋) | 뮤즈깨움 | 보낸 지 1시간 지나면 보관·읽음(뮤즈가 먼저 보게 바로 치우지 않음) |
| 영수증·청구·구매 확인(suno·cloudflare·link.com·openai 결제 등) | 결제·영수증 + 확인 필요 | **받은편지함에 둠** — 같은 종류 지난 것은 결제·영수증만 붙여 보관 |
| 보안·로그인·새 기기·2단계 인증·토큰 변경(accounts.google.com, openai, higgsfield, notion, cloudflare, github 보안) | 확인 필요 | **서비스마다 가장 최근 1통만 받은편지함**, 지난 같은 알림은 서비스 알림으로 보관 |
| "Google 계정 데이터를 ○○에 공유" (noreply-accounts) | 서비스 알림 | 보관 — 처음 보는 낯선 서비스면 확인 필요로 남김 |
| 자녀 계정 새 기기 로그인(families-noreply) | 확인 필요 | 가장 최근 1통만 받은편지함 |
| 개인정보 유출 안내·약관 변경 중 계정 영향 큰 것 | 확인 필요 | 받은편지함 |
| 관공서·공공기관(go.kr·or.kr, 한국은행 등) | 확인 필요 | 받은편지함 |
| 은행·증권사 계좌·거래 공지 | 확인 필요 | 받은편지함 |
| 사람이 직접 보낸 메일(가족·동료·학교·학부모·학생), 답이 필요한 메일 | 확인 필요 | 받은편지함 |
| github.com 알림(이슈·Actions 실패), 깃허브 지원 일반 | 서비스 알림 | 보관 — 계정 정지·복구처럼 계정 자체 문제는 확인 필요 |
| google cloud·AI Studio·NotebookLM·Google One·openrouter·finnhub·readme·equibles·roic·palantir·TMDB 가입·안내 | 서비스 알림 | 보관 |
| Anthropic·OpenAI 제품 변경 공지(기능 종료 등) | 확인 필요 | 받은편지함(쓰는 도구라) |
| ChatGPT 작업 결과 메일([Task Update]) | 서비스 알림 | 보관 |
| 그록 예약 작업 결과(보낸 곳 x.ai·grok.com, 또는 제목·본문 `[그록답]`) (12/11 추가) | 그록답 | **먼저 `core/agents/grokchat/README.md` 2절대로 답을 허브 `out/`·판·hq 편지로 옮긴 뒤** 보관·읽음 |
| glassdoor · reddit · jamanetwork · consensus · onesignal · alpaca 광고 · googlecloud/googledev 마케팅 · youtube · maily 뉴스레터 · Google Play 안내 | 소식·광고 | 보관·읽음 |
| Google 서치콘솔 월간 실적(sc-noreply@google.com) · alpaca 점검·API 안내 | 서비스 알림 | 보관·읽음 |
| 닌텐도 계정 비밀번호 변경 안내(ccg.nintendo.com) 등 게임 계정 보안 | 확인 필요 | 가장 최근 1통만 받은편지함 |
| 광고 탭(프로모션) 일반 | 소식·광고 | 보관·읽음 |
| linkedin 인맥 알림 · email.claude.com 마케팅 뉴스레터 · m.higgsfield.ai 마케팅 · 국내 투자 서비스 광고(스탁이지 등) (12/10 추가) | 소식·광고(linkedin·오래된 것은 라벨 없이도 됨) | 보관·읽음 |
| 서비스 지원 답신(higgsfield support 환불 등 사람이 답한 지원 메일) (12/10 추가) | 확인 필요(+결제·영수증) | 받은편지함 |
| Google AI Studio 'Action Required'(요금 한도로 API 정지 등) (12/10 추가) | 확인 필요 | 받은편지함 — 서비스 정지류, PushNotification 한 줄 |
| 스레드로 묶인 알림(구글 알리미 등)은 메시지 ID가 아니라 스레드 ID로 label_thread·unlabel_thread (12/10 추가) | — | 메시지 단위로 하면 스레드의 다른 메일이 받은편지함에 남음 |

## 오래된 것
- 14일 넘은 안 읽은 메일 중 위 '받은편지함에 둠' 종류가 아닌 것은 라벨 없이 보관·읽음(지난 뉴스·광고는 라벨 효과가 없어 토큰만 든다).

## 정리 순서(토큰 아끼기)
1. `is:unread in:inbox newer_than:2d`만 본다(매일 돌리면 하루치 20~40통).
2. 보낸 곳 묶음으로 검색(ID만) → 라벨 붙이기 + INBOX·UNREAD 떼기.
3. 확인 필요는 라벨만 붙이고 둔다.
