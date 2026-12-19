# 가족 사진첩 디자인 v2 — B 자체 조사 (2026-12-19 23:10 B 실행기(즉시)) — 01:00 취합 재료
안건: core/design/album/20261219-council-brief-v2.md · 일감: core/b/inbox/20261219-2305-사진첩디자인-v2-조사·고급시안.md
(이 즉시 회차는 바깥 사이트·그림 주소가 프록시로 막혀 화면을 직접 열지 못하고 웹 검색 7회로 기사·공식 글만 읽음. 시안·채점은 B 듀엣에 넘김 — 아래 '넘김')

## 사례 8곳 — 좋은 점 · 가져올 것
| # | 사례 | 주소 | 좋은 점(근거) | 우리 앱에 가져올 것 |
|---|---|---|---|---|
| 1 | 애플 사진(iOS 18) — 위 사진 격자 + 아래 '모음'(여행·추억·사람) | https://www.macrumors.com/guide/ios-18-photos/ · https://www.engadget.com/how-apple-redesigned-its-photos-app-around-customization-120038901.html | 한 화면에 '최근 사진'과 '자동 모음'을 위아래로, 모음 순서를 사람이 바꾸고 숨김 | 첫 화면 아래 줄을 '모음 카드 한 줄'로, 순서·숨기기는 설정에 |
| 1' | 〃 반론 | https://heise.de/-9832016 · https://www.tomsguide.com/phones/iphones/ios-18-photos-5-things-i-like-about-the-redesign-and-2-i-dont | 모음이 너무 많아 어지럽다, 추억·고정 모음·추천 사진이 같은 일을 겹쳐 함 | **버림**: 추천·추억·고정을 한 화면에 셋 다 두지 않음 — '오늘의 한 장' 하나만 크게 |
| 2 | 구글 포토 추억 캐러셀(숫자 모양 오려낸 'N년 전' 카드) | https://www.androidauthority.com/google-photos-memories-carousel-redesign-3636414 · https://9to5google.com/2024/05/08/google-photos-material-you-carousel/ | 'N년 전'을 숫자 모양 창으로 오려 한눈에 뜻이 읽힘, 넘길 때 카드가 커졌다 작아짐 | '그날의 N년 전' 카드에 큰 숫자(세리프 굵게)를 사진 위에 겹침 — 일부(놀이 같은 도형은 버림) |
| 3 | 구글 포토 '스크랩북 같은' 추억 보기 | https://blog.google/products/photos/google-photos-memories-view/ · https://blog.google/products/photos/new-look-for-memories-plus-collage-editor/ | 한 추억 = 사진 몇 장 콜라주 + 짧은 제목, 사진 넣고 빼기·숨기기 | 추억 한 편을 '대표 1장 + 보조 2~3장' 고정 틀로(콜라주 자유 배치는 버림 — 같은 줄 높이 원칙) |
| 4 | Day One '이날'(2025.3 새 디자인, 아이패드 3단) | https://dayoneapp.com/?p=89010 | 지난 기록을 '더 몰입되는' 큰 사진 중심으로, 아이패드는 3단 | 아이패드 가로를 왼쪽 목록·가운데 큰 사진·오른쪽 글 3단으로 하는 안 |
| 4' | 〃 반론(앱스토어 후기) | https://apps.apple.com/us/app/day-one/id1044867788 | "사진이 뒤섞이고 뭉치고 너무 크다" → 옛 보기 되살림 | **버림**: 사진 크기를 제각각으로 두지 않음, 한 화면 칸 수 고정 |
| 5 | Artifact Uprising 포토북 | https://www.artifactuprising.com/diy/photo-book-layout-ideas · https://time.com/shopping/article/best-photo-book-maker | 여백 넓고 단순, 한 쪽에 사진 한 장 — 리뷰마다 '사진이 주인공' | 바탕 따뜻한 미색 + 넓은 여백 + 한 장 크게, 글은 작은 세리프 한 줄(받음) |
| 6 | FamilyAlbum(미테네) / Tinybeans | https://apps.apple.com/gb/app/id935672069 · https://tinybeans.com/private-photo-sharing-app-familyalbum-tinybeans/ | 아이 나이(○살 ○개월)로 묶는 타임라인 — 가족 앱에서 가장 많이 쓰는 축 | 날짜 대신 '○살 ○개월' 큰 글자를 묶음 머리로(받음) |
| 7 | 스냅스·찍스 포토북(국내) | https://apps.apple.com/kr/app/id692816867 · https://apps.apple.com/us/app/%EC%B0%8D%EC%8A%A4-%ED%8F%AC%ED%86%A0%EB%B6%81/id1246598345?l=ko | 폰 사진 자동 배치, 레이플랫 펼침면 | '펼침면' 은유(왼쪽 큰 한 장·오른쪽 두 장)를 아이패드 가로 첫 화면에 — 일부 |
| 8 | Awwwards 포트폴리오 SOTD 2025(Olha Lazarieva 10/2 · Stefan Vitasović 9/20) | https://www.awwwards.com/websites/photography-sites/ | 큰 사진 한 장 + 아주 작은 글, 넘길 때 느린 크로스페이드 | 첫 화면 대표 사진 전환 600~800ms 크로스페이드, 글자는 13~15px 작게(일부 — 실제 화면은 뮤즈 몫으로 확인) |

## 좋은 사례 3곳 (B 의견 — 01:00에 다른 자리와 중앙값으로)
1. **Artifact Uprising** — 여백·한 장 크게·작은 세리프. '구린' 원인(빽빽한 격자·만화 장식)을 바로 고침.
2. **FamilyAlbum 나이 타임라인** — 우리 앱의 차별점(큐레이터 픽 + 엮기)에 가장 맞는 정보 축.
3. **구글 포토 'N년 전' 카드** — 보여 줄 시점(그날)을 큰 숫자 하나로 읽히게.
- 버림: 애플식 모음 여러 줄(겹침·어지러움), Day One식 제각각 크기, 구글식 자유 콜라주.

## '구린 사진 앱'이 되는 원인 3 (근거 위) → 고치는 법
1. 같은 일을 하는 칸이 여럿(추천·추억·고정) → 첫 화면에 '오늘의 한 장' 하나만.
2. 사진 크기·자르기가 제각각 → 대표 1 + 보조 2~3 고정 틀, 얼굴 기준 자르기.
3. 장식(도형·만화·스티커)이 사진보다 큼 → 장식 0, 글은 작은 세리프 한 줄, 바탕 미색.
