# 놓침 장부 대조 목록 — 외부 주요 매체 머리기사 원천 (계정 B 일감 4)

- 만든 때: 2026-12-07 KST, 계정 B
- 쓰임: 매일 '우리가 안 다룬 큰 사건'을 코드가 세기 위해, 외부 매체 머리기사(제목·링크·시각)만 읽는다. 본문은 가져오지 않는다.
- '확인' 칸: **확인** = 이번에 피드가 살아 있음을 직접 보았거나(WebFetch), 2026년 9~10월에 작동을 점검했다는 제3자 목록(Feeder 지식베이스)에 주소가 있음 / **주소만** = 관행상 쓰이는 주소지만 이번에 살아 있는지 확인 못 함 → 첫 실행 때 HTTP 200·최근 항목 날짜를 먼저 볼 것.
- '자동 수집' 칸은 이용약관 원문을 읽지 못했으면 '불분명'. 머리기사 제목·링크를 내부 집계에만 쓰고 다시 퍼뜨리지 않는다는 전제에서도 판단을 미룬 것이다. 공개 화면에 제목을 그대로 싣지 말고 '건수·주제'만 쓰는 쪽이 안전하다.
- 서버(Lightsail)에서 돌릴 때는 매체마다 요청 간격을 두고(예: 15분 이상), User-Agent에 연락처를 적는다.

## A. 미국 경제지·방송 (6)

| 매체 | 주소(머리기사) | 갱신 | 로그인 | 자동 수집 | 확인 |
|---|---|---|---|---|---|
| WSJ 마켓 | https://feeds.content.dowjones.io/public/rss/RSSMarketsMain | 수시(12/6 확인 때 61건, 최신 2026-12-06 16:13 GMT) | 피드는 필요 없음, 본문은 유료 | 불분명(다우존스 약관 미확인) | 확인(WebFetch 2026-12-07) |
| MarketWatch 주요 기사 | https://feeds.content.dowjones.io/public/rss/mw_topstories (옛 주소 https://feeds.marketwatch.com/marketwatch/topstories) | 수시 | 피드 필요 없음 | 불분명 | 주소만(다우존스 새 피드 경로가 WSJ와 같아 살아 있을 가능성 높음 — 추정) |
| CNBC 톱뉴스 | https://www.cnbc.com/id/100003114/device/rss/rss.html | 수시, 피드마다 최신 30건 | 필요 없음 | 불분명 | 확인(Feeder 2026-10-03 점검 목록). 주의: 끝이 `/device/rss`인 옛 주소는 2024-12 이후 멈춤 |
| 블룸버그 마켓 | https://feeds.bloomberg.com/markets/news.rss | 수시 | 피드 필요 없음, 본문 유료 | 불분명 | 주소만(Feeder는 블룸버그가 전체·8개 섹션 피드를 2026-10-03 확인했다고 적음, 이 경로 자체는 오픈소스 코드에서 확인) |
| 뉴욕타임스 비즈니스 | https://rss.nytimes.com/services/xml/rss/nyt/Business.xml | 수시 | 피드 필요 없음 | 불분명(NYT RSS는 개인·비상업 이용 조건이 붙는 것으로 알려짐 — 원문 확인 필요) | 주소만 |
| 파이낸셜타임스 | https://www.ft.com/rss/home (마켓: https://www.ft.com/markets?format=rss) | 수시 | 피드 필요 없음, 본문 유료 | 불분명 | 주소만 |

후보(교체용): 이코노미스트 금융·경제 https://www.economist.com/finance-and-economics/rss.xml (확인 — Feeder 2026-10-03, 무료·키 없음, 제목·한 줄 요약만), Axios https://www.axios.com/feeds/feed.rss (주소만), BBC 비즈니스 http://feeds.bbci.co.uk/news/business/rss.xml (주소만). 야후 뉴스 https://www.yahoo.com/news/rss 는 2025-11부터 자동 접근이 막혔다는 보고가 있어 쓰지 않는다.

## B. 통신사 (5)

| 매체 | 주소(머리기사) | 갱신 | 로그인 | 자동 수집 | 확인 |
|---|---|---|---|---|---|
| 로이터 | 자체 RSS 없음(feeds.reuters.com은 2020-06 중단). 대안: 구글 뉴스 검색 피드 `https://news.google.com/rss/search?q=when:24h+site:reuters.com/markets&ceid=US:en&hl=en-US&gl=US` (world·business도 같은 꼴) | 구글 뉴스 수집 주기(수시, 지연 있음) | 필요 없음 | 로이터 사이트 직접 긁기는 자동 방문 차단이 많아 쓰지 않음. 구글 뉴스 피드 약관도 불분명 | 확인(Feeder 2026-09 점검) |
| AP 통신 | 자체 피드(apnews.com/index.rss 등)는 신뢰 불가 — 2026년 7월 이후 새 글이 안 들어온다는 보고. 대안: `https://news.google.com/rss/search?q=when:24h+site:apnews.com&ceid=US:en&hl=en-US&gl=US` | 수시 | 필요 없음 | 불분명 | 대안 주소는 로이터와 같은 방식(주소만) |
| 블룸버그 통신 | A표 블룸버그 피드 + 구글 뉴스 `site:bloomberg.com` 검색 피드로 이중화 | 수시 | 본문 유료 | 불분명 | 주소만 |
| AFP | 공식 RSS 꺼짐(과거 중단 보도). 대안: 구글 뉴스 `site:afp.com` 또는 AFP 기사를 싣는 매체(france24 등) | — | — | 불분명 | 주소만 |
| 연합뉴스(국문·영문) | 국문 경제: https://www.yna.co.kr/rss/economy.xml · 영문 전체: https://en.yna.co.kr/RSS/news.xml | 수시 | 필요 없음 | 불분명(연합뉴스 RSS 이용 조건 원문 미확인) | 국문은 주소만(Feeder에 '연합뉴스 경제 최신기사' 피드가 살아 있으나 주소는 못 봄), 영문은 주소만(Feedspot 목록) |

## C. 국내 경제지 (6)

| 매체 | 주소(머리기사) | 갱신 | 로그인 | 자동 수집 | 확인 |
|---|---|---|---|---|---|
| 매일경제 | 전체 https://www.mk.co.kr/rss/50000001/ · 증권 https://www.mk.co.kr/rss/50200011/ | 전체 하루 약 27건, 증권 약 37건(Feeder 집계) | 필요 없음 | 불분명 | 확인(Feeder, '작동 중') |
| 한국경제 | https://www.hankyung.com/feed/economy (전체 https://www.hankyung.com/feed/all-news) | 수시 | 필요 없음 | 불분명 | 주소만 |
| 이데일리 | 경제·정책 피드(Feeder에 '이데일리 - 경제/정책뉴스' 살아 있음, 정확한 주소는 사이트 RSS 안내에서 확인 필요) | 수시 | 필요 없음 | 불분명 | 피드 존재만 확인 |
| 비즈니스포스트 | 전체 https://www.businesspost.co.kr/rss/Article.xml · 시장과머니 https://www.businesspost.co.kr/rss/Article_5.xml · 글로벌 https://www.businesspost.co.kr/rss/Article_1.xml | 수시 | 필요 없음 | 불분명(공식 RSS 안내 페이지는 '독자가 리더로 받아 보는 서비스'로 설명) | 확인(공식 RSS 안내 페이지) |
| 세계파이낸스(세계일보 경제) | 금융 https://www.segyefn.com/views/rss/finance.xml · 세계일보 경제 https://www.segye.com/Articles/RSSList/segye_economy.xml | 수시 | 필요 없음 | 불분명 | 확인(공식 RSS 안내 segye.com/rssInfo) |
| 구글 뉴스 한국 경제(집계용 보조) | https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ko&gl=KR&ceid=KR:ko | 수시 | 필요 없음 | 불분명 | 주소만(Feeder에 '경제 - Google News' 피드 존재) |

참고: SBS 뉴스 경제 피드는 항목마다 'RSS 피드는 개인 리더 이용 목적' 문구를 붙인다 — 국내 언론사 RSS 상당수가 비슷한 조건을 걸 가능성이 있어 C표 '자동 수집'을 모두 불분명으로 두었다. 서울경제·머니투데이는 이번에 피드 주소를 확인하지 못해 넣지 않았다.

## 구현 메모(코드가 셀 때)
1. 매체별 최근 24시간 머리기사 제목·링크·시각만 모은다(본문 금지).
2. 같은 사건 묶기: 제목 핵심어(고유명사·숫자) 겹침으로 군집 → 3곳 이상이 다룬 군집만 '큰 사건' 후보.
3. 우리 발행물(Paper·Bridge·브리프)의 같은 날 제목·본문 핵심어와 대조 → 안 겹친 군집 수가 '놓침' 건수.
4. 피드가 24시간 넘게 새 항목이 없으면 그 매체는 그날 계산에서 빼고 '원천 멈춤'으로 기록(로이터·AP처럼 조용히 멈추는 사례가 있었음).

## 출처
- WSJ 마켓 피드 직접 확인(WebFetch, 2026-12-07)
- Feeder 지식베이스: CNBC 피드(2026-10-03 점검) https://feeder.co/knowledge-base/rss-content/cnbc-rss-feeds/
- Feeder 지식베이스: 로이터 피드 대안·AP 피드 상태(2026-09 점검) https://feeder.co/knowledge-base/rss-content/reuters-rss-feeds/
- Feeder 지식베이스: 블룸버그 피드 https://feeder.co/ko/knowledge-base/rss-content/bloomberg-rss-feeds/
- Feeder 지식베이스: 이코노미스트 피드(2026-10-03) https://feeder.co/ko/knowledge-base/rss-content/the-economist-rss-feeds/
- Feeder 지식베이스: 야후 뉴스 피드 차단 https://feeder.co/ko/knowledge-base/rss-content/yahoo-news-rss-feeds/
- Feeder 매일경제 피드 https://feeder.co/fr/discover/02667031e1/mk-co-kr · 증권 https://feeder.co/es/discover/cf3be01381/mk-co-kr
- Feeder 이데일리 경제/정책 https://feeder.co/discover/0b8cf456e8/edaily-co-kr-news-economy
- Feeder SBS 뉴스(이용 조건 문구) https://feeder.co/discover/096b0d8ee5/news-sbs-co-kr
- 비즈니스포스트 RSS 안내 https://businesspost.co.kr/2022/sub/rss.jsp?left_menu=14
- 세계일보 RSS 안내 https://segye.com/rssInfo
- Feedspot 한국 뉴스 RSS(연합 영문) https://rss.feedspot.com/south_korea_news_rss_feeds/
- docs.rs finance-query(블룸버그·FT 피드 경로) https://docs.rs/finance-query/2.4.3/src/finance_query/feeds/mod.rs.html
- SitePoint(AFP RSS 중단) https://www.sitepoint.com/it-was-a-good-idea-for-the-afp-to-turn-off-rss/
