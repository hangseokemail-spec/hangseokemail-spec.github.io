# 블로그 그림 만드는 도구

무엇을 어떤 모습으로 만들지는 [결고르기.md](../결고르기.md)를 먼저 읽는다. 여기는 돌리는 법이다.

## 준비
- 파이썬: `pip install opencv-python-headless numpy pillow`
- 노드: `npm i playwright && npx playwright install chromium`(클로드 클라우드에는 이미 있다)
- 글꼴은 이 폴더에 들어 있어 따로 받지 않는다.

## 한 번 돌려 보기
```
python3 본보기.py /tmp/blog
```
다섯 장이 `/tmp/blog`에 생긴다. 표지, 막대와 빨간 펜, 쉬운 돈, 분석 그래프, 보고서 그림이다. "이상 없음"이 다섯 번 나오면 된다. 약 10초 걸린다.

## 새 글의 그림
1. 사진을 찾는다. `python3 사진.py 찾기 /tmp/blog "gas ship" "lng tanker"` 뒤에 `찾은것.jpg`를 열어 번호를 고른다. 작가가 직접 찍은 사진인지 주소를 열어 확인한다. 사람 얼굴과 회사 상표가 주인공인 사진은 피한다.
2. `python3 사진.py 받기 /tmp/blog 12 배`로 받는다. 작가와 허락은 `사진목록.json`에 남으니 그 이름을 그림 설명에 옮긴다.
3. `python3 사진.py 오리기 /tmp/blog/배.jpg /tmp/blog/배.webp 40 200 980 560`으로 오린다. 네 숫자는 원래 사진에서 물건을 감싼 네모다. `확인.jpg`에서 가장자리에 배경이 남았는지 본다. 남았으면 뒤에 `"빼기=60,130;400,130;400,190;60,190"`처럼 배경 자리를 알려 준다. 두세 번 해도 지저분하면 배경이 단순한 다른 사진을 고른다.
4. `본보기.py`를 이 폴더에 다른 이름으로 베껴 고친다. 그림 이름은 `1-무엇`, `2-무엇`, `3-무엇`이다. `1-`은 대표 그림이라 목록에서 잘리는지도 두 모양(정사각형, 가로 3 세로 2)으로 검사한다.
5. 돌려서 "고칠 것"이 없어질 때까지 자리와 크기를 고치고, `보기.jpg`와 원래 크기의 그림을 눈으로 본다. 검사는 글자의 크기와 자리만 본다. 사진이 글자를 가리는지, 숫자가 맞는지는 보지 못한다.

막대와 선의 자리는 눈대중하지 않고 본보기처럼 숫자에서 계산한다. 색 이름은 `RED` 오름, `BLU` 내림, `INK` 글자다.

## 글꼴 (둘 다 SIL OFL 1.1, 함께 나눠도 됨)
| 글꼴 | 쓰는 곳 | 온 곳 | 허락 |
|---|---|---|---|
| Black Han Sans | 제목, 숫자 | https://github.com/zesstype/Black-Han-Sans (npm @fontsource/black-han-sans) | `글꼴/blackhansans/LICENSE` |
| 히조이 Black | 손글씨 | https://noonnu.cc/font_page/2003 | `글꼴/heejoy-LICENSE.txt` |

허락은 2026-12-29에 글꼴 파일 안의 이름표와 온 곳에서 확인했다. 글꼴 파일만 따로 팔 수 없다.

## 들어 있는 사진 (모두 저작권을 포기했거나 공개한 것)
| 파일 | 작가 | 허락 | 주소 |
|---|---|---|---|
| 철골, 철판 | AnnSophieQ | CC0 | https://www.flickr.com/photos/141281588@N05/54362523565/ |
| 불도저 | photographymontreal | 퍼블릭 도메인 표시 | https://www.flickr.com/photos/montrealprotest/19907199293/ |
| 1엔동전 | cogdogblog | CC0 | https://www.flickr.com/photos/cogdog/2909723810/ |

본보기에 쓰려고 넣은 것이다. 새 글에는 그 글의 물건을 새로 찾는다.
