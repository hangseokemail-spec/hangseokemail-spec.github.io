# 이그전 서재 — 이은택(KB증권 자산배분) 자료 받기·정리 (2026-12-17 석스님)

> "이그전 자료 잘 받아와야 함~ 이거 자료 정리 잘 해줘~ 링크 잘 안열리면 피클 시켜" (12/17 15:36)

## 1. 길
| 단계 | 누가 | 언제(KST) | 어디 |
|---|---|---|---|
| 텔레그램 글·글 속 링크 | 서버 `nd-telegram`(news-data `tools/collect_telegram.py`) | 03:40 | `data/raw/<날짜>/telegram.json` 이그전 방 `links[]` |
| 서재 정리 | `tools/egzion.py build` (nd-telegram 끝 + egzion-pickle) | 03:40 뒤 · 07:55 · 18:55 | news-data `data/archive/egzion/posts.json`(본문)·`INDEX.md`(날짜·제목·세 줄 요약·자료 상태) |
| 블로그 새 글 | 같은 build가 RSS `rss.blog.naver.com/egzion.xml`(최근 50편) | 같음 | 같은 서재(텔레그램에 안 올라온 블로그 글도) |
| 못 연 링크 → 피클 | 서버 `egzion-pickle`(`core/egzion/pickle_links.py`) | 07:55·18:55 올림 | 드라이브 `AI/원장 보관/뉴스/이그전 링크/req_<YYYYMMDD>_<HHMM>.json` (폴더 id `1V2gYWltswjMU_qeMZN7fsp3OBsuWogp9`) |
| 피클이 열기 | 피클 예약 | 08:10·19:10 (req 없으면 아무것도 안 함) | 같은 폴더 `res_<YYYYMMDD>_<HHMM>.json` |
| 합치기 | 서버 `egzion-res`(새 파일 있을 때만, 12/19) · `egzion-pickle` | 07:50~08:46·18:50~19:46 4분마다 · 08:45·19:45 | 서재 `by: pickle` |
| 씀 | 아침 소화(이그전 방은 judge 재료에 본문 3,500자까지 — triage.py), 블로그 카드(feed_blogs, 허브) | 다음 소화 | 브리프 Lens·핫이슈·석코노미 |

## 2. 12/17에 고친 것
- **네이버 블로그 껍데기**: 예전에는 PostView 화면 전체를 글자로 바꿔 앞 2,500자가 메뉴·로그인 글자였고, 아침 소화가 앞 1,500자만 읽어 이그전 본문을 거의 못 봤다(12/15 소화 편지). 이제 `naver_post()`가 스마트에디터 본문 칸만 받는다(feed_blogs.py post_body와 같은 길). 차트 그림 주소(`imgs`)도 남긴다 — 이그전 글은 핵심 숫자가 차트에 있다.
- **KB 리포트 링크**: bit.ly → `rcv.kbsec.com/streamdocs/pdfview?…url=<base64>` 보기 화면이라 글자가 없었다. `url=` 칸을 풀어 PDF를 바로 받는다(12월 전략 87쪽 확인).
- **짧은 주소**(naver.me·bit.ly 등)는 먼저 풀어 네이버 글이면 본문 칸으로.
- 첫 채움 53편(블로그 본문 48편, 링크 10개 열림, 못 연 것 4개 — investing.com 403, reuters 401, 블로그 글 2편은 본문이 그림·첨부뿐).

## 3. 피클 결과 꼴
```json
{"by":"pickle","items":[{"url":"요청 주소 그대로","ok":true,"kind":"html|pdf","title":"","pages":0,"text":"본문 원문"}]}
```
요약하지 않고 원문 그대로(비공개 저장소에만 둠). 못 열면 `ok:false`, `why`. 피클이 못 연 링크는 다시 맡기지 않는다(`pickle_gave_up`). 36시간 답이 없으면 한 번 더 맡긴다.

## 4. 이상할 때
피클이 이틀 연속 res를 안 올리면 전략실이 지휘 메일 `[지휘:pickle]`로 다시 지시, 그래도 안 되면 뮤즈(브라우저)로 바꾼다(`core/agents/EXTERNAL.md` 2주 성적표).
