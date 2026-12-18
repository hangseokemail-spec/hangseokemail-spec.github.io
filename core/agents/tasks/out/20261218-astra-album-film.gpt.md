<!-- 일감 20261218-astra-album-film · gpt · 모델 codex:gpt-6.3-astra · 2026-12-18T21:56:46+09:00 → 2026-12-18T22:02:17+09:00 -->
# 가족 사진 추억 영상 렌더러 — 아스트라 검토·개선 diff

# 가족 추억 영상 `film.py` 검토 및 수정안

**작성 · 아스트라 | 2026-12-18**

검토 범위는 첨부한 `film.py` 전문이다. 실제 사진과 서버 환경은 열어 보지 않았다. 아래 수치는 따로 표시하지 않은 경우 수정안의 설정값이며, 성능 실측값은 없다.

## ① 판단 요약 — 다섯 줄

1. **사진을 고르는 기준부터 고친다.** 지금은 가장 긴 여행보다 사진이 많은 여행이 뽑힐 수 있고, 같은 해 사진만으로도 장소 편이 만들어진다.
2. **사람을 화면에 남긴다.** 무작위 확대·이동을 줄이고, 얼굴이 여럿이면 모두 들어오는 범위에서 천천히 움직인다.
3. **음악과 사진의 시간을 맞춘다.** 교차 전환의 한가운데를 가까운 박에 맞추고, 오랜만에 다시 나타나는 장소에는 조금 더 머문다.
4. 마지막 사진을 첫 장에 다시 쓰는 구성을 걷어 낸다. 첫 장에는 자막 없는 과거 사진을 따로 떼어 두고, 마지막 모습은 끝까지 아껴 둔다.
5. 2GB 서버에서는 원본 해상도 제한과 인코더 메모리 절약을 먼저 적용한다. 얼굴 검출은 사진마다 한 번이면 된다.

---

## ② 버그와 위험

### 먼저 고칠 것

| 우선순위 | 위치 | 현재 생기는 문제 | 수정 |
|---|---|---|---|
| 높음 | `burst_best` | 직전 사진과의 간격만 비교해 연사가 끝없이 이어질 수 있음 | 묶음의 첫 사진을 기준으로 비교 |
| 높음 | `pick → trip` | 사진 수에 따라 짧은 여행이 이김 | 연속 촬영 일수 우선, 동률일 때 사진 수 |
| 높음 | `pick → place` | 한 해 사진만 있어도 선정됨 | 서로 다른 두 해 이상인 장소만 허용 |
| 높음 | `find_home` | 좌표가 없으면 `IndexError` | 좌표가 없어도 성장·12월 편은 제작 |
| 높음 | `pick → december` | 대상 연도가 없으면 `years[0]`에서 중단 | 빈 결과를 설명하고 종료 |
| 높음 | `render` | 제외 목록과 문서 필터를 거친 뒤 사진이 없으면 중단 | 사진 수를 확인한 뒤 렌더 시작 |
| 높음 | `age_text` | 월말·윤일 출생 시 월령이 늦게 바뀔 수 있음 | 해당 월의 마지막 날로 기념일을 조정 |
| 높음 | `pick → grow` | 성장 구간과 실제 월령 계산법이 다름 | 같은 월령 함수 사용 |
| 높음 | `load_photo` | 원본 전체를 펼친 뒤 축소하므로 순간 메모리가 커짐 | JPEG 선축소 요청, 원본 픽셀 수 제한 |
| 높음 | `render` | 마지막 사진이 첫 장과 마지막 장에 반복됨 | 별도 사진을 첫 장으로 분리 |
| 중간 | `compose` | 얼굴 검출 전에 좌우·위아래가 잘림 | 원본에서 먼저 얼굴을 찾고 구도 결정 |
| 중간 | `kb_frame` | 무작위 이동으로 가장자리 인물이 사라질 수 있음 | 얼굴 범위를 포함하는 이동 경로 |
| 중간 | `frame_of` | 자막 투명도를 16단계로 제한하고 마스크를 여러 장 보관 | 필요한 투명도 마스크 한 장씩 생성 |
| 중간 | `render` | 자막 있는 사진으로 넘어갈 때 화면이 갑자기 어두워짐 | 추가 감광 제거 |
| 중간 | `render` | 인코딩 실패 후에도 완료 메시지가 나올 수 있음 | FFmpeg 종료 코드 확인 |

### 2-1. 실제로 잘못 고를 수 있는 사진

#### 연사 묶음

현재 조건은 다음과 같다.

```python
r["t"] - grp[-1]["t"] > gap
```

예를 들어 00분, 15분, 30분, 45분에 한 장씩 촬영했다면 기본 설정에서는 네 장이 모두 한 묶음이다. 첫 사진과 마지막 사진은 45분 차이다.

아이의 표정이 달라지고 장소가 바뀌어도 한 장만 남을 수 있다.

수정안에서는 `grp[0]`을 기준으로 묶음의 전체 길이를 제한한다.

다만 20분이라는 간격 자체도 가족 영상에는 길 수 있다. [추정] 실제 사진을 살펴본 뒤 5~10분으로 줄일 가치가 있다. 이번 패치에서는 기존 값을 유지한다.

#### 가장 긴 여행

현재 점수는 `사진 수 + 6 × 일수`다.

| 가상 여행 | 촬영 일수 | 사진 수 | 현재 점수 |
|---|---:|---:|---:|
| 여행 A | 2일 | 50장 | 62 |
| 여행 B | 5일 | 15장 | 45 |

현재는 A가 선택된다.

수정안은 `(일수, 사진 수)` 순서로 비교한다.

다만 촬영하지 않은 날과 귀가한 날은 사진만으로 구별하기 어렵다. 수정 후에도 정확한 의미는 **집에서 일정 거리 이상 떨어진 사진이 가장 여러 날 연속해서 남은 여행**이다.

#### 같은 자리, 다른 해

현재 좌표를 0.02도 간격의 칸으로 묶는다. 같은 칸 안에 서로 다른 시설이 들어갈 수 있고, 같은 시설이라도 칸 경계에 걸리면 나뉜다.

이번 패치는 최소한 두 해 이상이라는 조건만 강제한다.

다음 단계에서는 둘째 해 이후 사진을 첫해 사진의 좌표와 직접 비교하고, 거리가 가까운 사진을 우선하는 편이 좋다. 반경은 실제 좌표 오차를 본 뒤 정해야 한다.

**장소 편의 감정은 행정구역 이름보다 구도의 반복에서 나온다.** 같은 난간, 같은 계단, 같은 나무 앞에서 아이의 키가 달라진 사진이 가장 귀하다.

#### 파일 크기와 인물 태그

`score()`의 파일 크기는 선명도를 직접 측정한 값이 아니다. 기기와 압축 방식에 영향을 받는다.

또한 다음 두 가지는 현재 자료만으로 해결할 수 없다.

- `ti.match()`가 동명 파일을 서로 정확히 구분하는지
- 인물 태그가 실제로 사진 속 해당 가족을 가리키는지

얼굴 검출을 추가해도 태그의 신원까지 확인되지는 않는다. `skip.json`은 유지하는 것이 좋다.

### 2-2. 나이 계산과 자막

기존 계산은 일자가 출생일의 일자보다 작은지 비교한다.

```python
(d.day < born.day)
```

31일 출생이라면 다음 달에 31일이 없을 때 문제가 생긴다. 윤일 출생도 마찬가지다.

영상에서는 다음 기준을 권한다.

| 경우 | 표시 기준 |
|---|---|
| 출생 전 사진 | 성장 편에서 제외 |
| 태어난 당일 | 태어난 날 |
| 첫 월령 기념일 전 | 태어난 지 ○일 |
| 1~23개월 | ○개월 |
| 24개월 이상 | ○살 |
| 해당 월에 같은 일자가 없음 | 그달 마지막 날에 월령 증가 |

윤일 출생의 평년 기념일은 2월 마지막 날로 처리한다. 가족 영상에 적용할 표시 규칙으로 정한 것이다.

12월 편도 현재는 사진에 없는 아이의 나이가 나올 수 있다. 실제 해당 사진에 태그가 있는 아이에게만 나이를 붙이는 편이 자연스럽다.

### 2-3. 중복 사진

현재 중복은 세 갈래다.

| 구간 | 원인 |
|---|---|
| 후보 선정 | CRC와 파일 크기가 달라진 재저장 사본은 통과 |
| 콜드 오픈 | `shots[-1]`을 복사하고 본편에도 그대로 사용 |
| 제목·끝 카드 | 마지막 사진과 첫 사진을 다시 흐리게 사용 |

수정안에서는 콜드 오픈에 쓸 사진을 본편에서 꺼내고, 제목·끝 카드에는 단색 바탕을 사용한다.

서로 다른 압축본까지 거르려면 작은 흑백 썸네일을 이용한 유사도 비교가 추가로 필요하다. 성장 편에서는 비슷한 구도가 오히려 의미가 있으므로, 서로 다른 해의 사진을 유사하다는 이유만으로 버리면 안 된다.

### 2-4. 떨림과 색 밴딩

기존 `kb_frame()`은 소수점 아핀 변환을 쓰고 있다. 이 부분은 살릴 만하다.

다만 다음 현상이 남는다.

- 세밀한 옷 무늬나 머리카락에서 확대 중 잔떨림이 생길 가능성
- 화면 크기 계산에 사용한 `1.12`와 실제 정수 크기의 미세한 차이
- 자막이 있는 사진으로 넘어갈 때 추가 감광으로 인한 밝기 출렁임
- 8비트 채널에서 여러 번 정수 변환하면서 생기는 계조 손실
- 자막의 16단계 투명도 변화

특히 다음 한 줄은 빼는 편이 좋다.

```python
1 - 0.55 * math.sin(math.pi * w)
```

전환 중간에는 밝기가 원래의 45%까지 내려간다. 가족 사진이 잠깐씩 꺼지는 느낌을 줄 수 있다.

수정안에서는 기존 smoothstep을 남기고 추가 감광을 제거한다.

색 밴딩은 실제 인코딩 영상을 봐야 판단할 수 있다. 우선 채널별 색 변환을 한 번의 조회표로 합친다. 무작위 노이즈를 매 프레임 넣는 방식은 압축 부담과 반짝임을 늘릴 수 있어 보류한다.

### 2-5. 2GB 메모리

1080p 한 장의 픽셀 수는 2,073,600개다.

다음은 픽셀 데이터만 단순 계산한 값이다. PIL 내부 저장 방식, 임시 복사본, 파이썬 객체, FFmpeg 메모리는 제외했다.

| 데이터 | 계산상 크기 |
|---|---:|
| 1920×1080 RGB 한 장 | 약 5.93MiB |
| 1920×1080 RGBA 한 장 | 약 7.91MiB |
| 1920×1080 L 마스크 한 장 | 약 1.98MiB |
| 자막 마스크 16장 | 약 31.64MiB |
| 두 장면의 자막 마스크 32장 | 약 63.28MiB |
| 예시로 든 4800만 화소 RGB 원본 한 장 | 약 137.33MiB |

가장 큰 위험은 원본의 회전·RGB 변환·축소가 겹치는 순간이다.

현재는 다음 순서다.

```python
ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
```

고해상도 원본이 여러 번 복사될 수 있다.

수정 방향은 다음과 같다.

1. JPEG는 `draft()`로 디코더 단계에서 축소를 요청한다.
2. 실제 디코딩 전에 원본 픽셀 수를 검사한다.
3. ZIP 파일을 명시적으로 닫는다.
4. 자막 마스크를 단계별로 보관하지 않는다.
5. FFmpeg 영상 인코더 스레드를 제한한다.
6. 제목과 끝 카드용 사진 두 장의 상시 보관을 없앤다.

패치의 원본 상한은 **4천만 화소로 잡은 보수적인 초기 설정**이다. 원본 사진에 따라 조정할 수 있게 환경변수로 뺀다.

이 제한만으로 2GB 이하를 보장할 수는 없다. HEIC 디코더, FFmpeg 빌드, 서버에서 동시에 실행되는 다른 작업의 메모리 사용량은 확인 필요다.

---

## ③ 더 좋아지게

### A. 얼굴을 따라가는 켄 번즈

#### 검출기 선택

| 항목 | Haar | YuNet |
|---|---|---|
| 적용 순서 | 먼저 시험 | Haar 결과가 부족할 때 |
| 모델 파일 후보 | `haarcascade_frontalface_default.xml` | `face_detection_yunet_2023mar.onnx` |
| 처리 방식 | OpenCV CascadeClassifier | OpenCV FaceDetectorYN |
| 실행 위치 | 서버 내부 | 서버 내부 |
| 실제 검출률·속도 | 확인 필요 | 확인 필요 |

**모델 받는 주소**

첨부 자료에는 모델 파일과 배포 주소가 없다. 외부 조회 없이 본문만 사용하라는 조건에 따라, 아래는 [추정] 공식 저장소의 경로 후보로 적는다. 실제 파일 존재 여부와 버전, 라이선스는 확인 필요다.

- Haar  
  `https://github.com/opencv/opencv/blob/4.x/data/haarcascades/haarcascade_frontalface_default.xml`
- YuNet  
  `https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx`

주소 검증 전에는 자동 다운로드하지 않는다. 패치에서도 네트워크를 사용하지 않는다.

Haar 모델은 다음 순서로 찾는다.

```text
album/models/haarcascade_frontalface_default.xml
OpenCV가 제공하는 로컬 haarcascades 디렉터리
```

둘 다 없으면 기존 설치 환경에서 중앙 구도로 계속 제작한다.

#### 구도 원칙

얼굴이 하나라고 무조건 그 얼굴을 화면 정중앙으로 옮기면 가족 사진의 분위기가 사라진다. 옆에 있는 사람과 배경도 기억의 일부다.

| 검출 결과 | 시작 화면 | 끝 화면 |
|---|---|---|
| 얼굴 하나 | 주변 풍경과 함께 | 얼굴 방향으로 조금 가까이 |
| 얼굴 여럿 | 양 끝 사람까지 포함 | 전체 얼굴 범위를 유지하며 확대 |
| 얼굴이 양 끝에 있음 | 전체 사진 유지 | 확대 생략 |
| 검출 실패 | 중앙 구도 | 작은 폭의 중앙 확대 |
| 세로 사진 | 사진 전체 | 고정 또는 거의 고정 |

[추정] 시작값은 얼굴 검출용 긴 변 640px, 얼굴 여백은 검출 상자 폭·높이의 30%, 최대 확대는 6%로 제안한다.

검출과 좌표 변환은 사진을 불러올 때 한 번만 수행한다. 매 프레임에는 이미 정해 둔 시작·끝 사각형만 보간한다.

아래 패치의 `face_box()`, `fit_scene()`, `kb_frame()`이 이 작업을 맡는다.

얼굴 검출은 사람 전체 검출과 다르다. 뒷모습이나 멀리 있는 사람은 놓칠 수 있다. 이번에는 얼굴 검출 실패 시 가족이 잘릴 가능성을 줄이도록 전체 사진이 들어가는 구도를 우선한다.

### B. 음악 박자와 장면 경계

#### 입력 형식

음악에서 이미 박을 추출했다고 가정한다.

```text
작업폴더/<편>/beats.json
```

```json
{
  "beats": [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]
}
```

위 숫자는 형식 설명용 가상 데이터다. 단위는 음악 시작 이후의 초다.

교차 전환은 시작할 때보다 두 사진이 비슷한 비율로 겹치는 순간에 장면이 바뀌었다고 느끼기 쉽다.

현재 전환 길이가 1초라면 다음과 같이 맞춘다.

```text
이전 사진 ───────────────╲
                          ╳
다음 사진                ╱───────────────
                   ↑      ↑      ↑
                 시작    음악 박   끝
                         50%
```

```python
전환_시작 = 음악_박 - 전환_길이 / 2
```

패치에 적용한 규칙은 다음과 같다.

- 사진과 사진 사이만 조정한다.
- 제목과 끝 카드의 길이는 유지한다.
- 원래 전환 중심에서 ±0.30초 이내인 박만 사용한다.
- 자막 사진은 최소 3.6초, 일반 사진은 최소 3.0초를 확보한다.
- 앞 장면에서 늘어난 시간은 다음 장면에서 돌려받는다.
- 모든 경계를 30fps의 정수 프레임에 맞춘다.
- 박 목록이 없거나 잘못되면 원래 길이를 사용한다.

음악이 반복될 때 두 번째 재생 이후까지 박을 맞추려면 실제 음악 반복 주기가 필요하다. 마지막으로 검출된 박을 음악 길이로 간주하면 반복할수록 어긋날 수 있다.

이번 패치는 제공된 박 목록 구간 안에서만 작동한다.

### C. 세로 사진 두 장 나란히

세로 사진마다 같은 흐린 배경을 쓰면 장소가 바뀌어도 화면이 비슷해 보인다.

특히 장소 편에서는 세로 사진 두 장을 나란히 놓는 구성이 잘 어울린다.

```text
┌──────────────────── 1920 ────────────────────┐
│                                              │
│       ┌───────────┐     ┌───────────┐        │
│       │           │     │           │        │
│       │   예전    │     │   그 뒤   │        │
│       │           │     │           │        │
│       └───────────┘     └───────────┘        │
│           ○○년              ○○년             │
└──────────────────────────────────────────────┘
```

제안값은 다음과 같다.

| 항목 | 값 |
|---|---|
| 바탕색 | `#191715` |
| 사진 사이 간격 | 28px |
| 좌우 바깥 여백 | 최소 120px |
| 사진 최대 높이 | 864px |
| 사진 아래 연도 | 40px |
| 전환 | 두 사진을 함께 천천히 등장 |
| 확대 | 생략 |

두 장을 합칠 때의 조건이 중요하다.

- `place`는 같은 장소의 다른 해 사진만 연결한다.
- `grow`는 같은 아이의 서로 다른 성장 구간을 연결한다.
- `trip`은 같은 여행 날짜 안의 연속 사진만 연결한다.
- 두 사진 중 어느 하나라도 제외 목록에 있으면 합치지 않는다.
- 합친 사진은 본편에서 다시 사용하지 않는다.

이번 공통 패치에서는 세로 사진 한 장을 따뜻한 짙은 바탕에 온전히 보여 준다. 두 장을 연결하는 기능은 아래 별도 함수로 제안한다. 사진 선택 순서와 자막까지 함께 바뀌므로 공통 패치의 자동 선정에는 넣지 않았다.

```python
def portrait_pair(left, right, labels):
    """두 사진의 가로세로 비율을 유지해 나란히 놓는다."""
    from PIL import Image, ImageDraw, ImageOps

    board = Image.new("RGB", (W, H), (25, 23, 21))
    gap = 28
    margin = 120
    cell_w = (W - margin * 2 - gap) // 2
    cell_h = 864
    draw = ImageDraw.Draw(board)
    ft = font(FONT_SANS, 40)

    for i, (im, label) in enumerate(zip((left, right), labels)):
        pic = ImageOps.contain(
            im, (cell_w, cell_h), method=Image.LANCZOS
        )
        x0 = margin + i * (cell_w + gap)
        x = x0 + (cell_w - pic.width) // 2
        y = 48 + (cell_h - pic.height) // 2
        board.paste(grade(pic), (x, y))

        if label:
            tw = draw.textlength(label, font=ft)
            draw.text(
                (x0 + (cell_w - tw) / 2, 936),
                label, font=ft, fill=(235, 226, 210)
            )

    return board
```

좌우 사진이 서로 다른 시기에 찍혔다면 연도를 크게 꾸미지 않아도 차이가 보인다. 이 장면에서는 음악과 사진만 남겨 두는 편이 좋다.

### D. 자막 말투와 화면 디자인

#### 말투

현재 끝 자막은 가족에게 직접 말을 거는 따뜻함이 있다. 다만 매 편이 같은 방식으로 감정을 설명하면 반복해서 볼 때 힘이 빠질 수 있다.

| 편 | 현재 | 제안 |
|---|---|---|
| 12월 제목 | 12월의 우리 | 그대로 유지 |
| 12월 끝 | 그리고 올해도, / 12월의 우리 | 어느새 또 / 12월 |
| 성장 제목 | 첫째가 자라는 동안 | 첫째가 자라는 동안 |
| 성장 끝 | 첫째야, / 고마워. 이렇게 자라 줘서 | 이렇게 / 많이 컸네 |
| 장소 제목 | 같은 자리, 다른 해 | 그대로 유지 |
| 장소 끝 | 다음에 그곳에 가면, / 또 여기서 찍자 | 다음에도 / 여기서 찍자 |
| 여행 끝 | 또 가자, / 우리 넷이서 | 우리 / 또 가자 |

장소 편의 끝은 특히 짧을수록 여운이 남는다.

> 다음에도  
> 여기서 찍자

장소 이름을 다시 읽어 주지 않아도 바로 앞 사진이 장소를 설명한다.

#### 크기와 위치

1080p 기준 제안값이다.

| 항목 | 현재 | 수정안 |
|---|---:|---:|
| 제목 | 96px | 88px |
| 제목 보조 | 40px | 42px |
| 사진 주 자막 | 64px | 58px |
| 사진 보조 자막 | 42px | 40px |
| 주 자막 왼쪽 | 110px | 128px |
| 보조 자막 왼쪽 | 114px | 130px |
| 주 자막 위쪽 | 860px | 834px |
| 보조 자막 위쪽 | 944px | 910px |
| 주 자막 색 | `#FAF4E8` | 유지 |
| 보조 자막 색 | `#F0E8D8` | 유지 |
| 그림자 번짐 | 7px | 유지 |

주 자막을 조금 올려 TV 화면 가장자리와 거리를 둔다. 보조 자막은 현재 `Light`를 먼저 찾는데, 작은 글씨와 밝은 사진이 만날 때를 고려해 `Regular`를 우선한다.

글꼴 파일이 실제로 설치되어 있는지, TTC에서 한글에 알맞은 글꼴이 선택되는지는 확인 필요다.

#### 화면 평가

첨부 코드만으로 매긴 [추정] 점수다. 실제 영상과 허브 디자인 지침 원문은 확인하지 못했다.

| 기준 | 현재 / 10 | 판단 |
|---|---:|---|
| 미감 | 7.5 | 따뜻한 색과 명조체는 잘 어울림. 화면 밝기가 자주 꺼지는 부분이 아쉬움 |
| 실용 | 7 | 자막 그늘은 유용함. 인물 잘림과 작은 보조 자막이 변수 |
| 요즘다움 | 7 | 절제된 전환은 좋음. 반복되는 흐린 배경을 줄일 여지가 있음 |
| 석스 원칙 | 8 | 가족 사진을 서버 안에서 처리하는 방향이 분명함. 선택 오류와 중복 개선 필요 |

### E. 렌더 속도

효과가 클 것으로 예상하는 순서다. 실제 절감 시간은 확인 필요다.

| 순서 | 변경 | 기대 효과 |
|---|---|---|
| 1 | JPEG `draft()` | 큰 원본의 디코딩·축소 부담 감소 |
| 2 | x264 `medium` → `veryfast` | 인코딩 CPU 부담 감소 예상 |
| 3 | 카드 및 정지 사진의 기본 화면 재사용 | 불필요한 아핀 변환 감소 |
| 4 | 얼굴 검출용 작은 이미지 사용 | 검출 비용 제한 |
| 5 | 자막 마스크 상시 보관 제거 | 메모리 사용량 감소 |
| 6 | 그레이딩 조회표 통합 | 사진별 색 변환 단계 감소 |

`veryfast`는 같은 CRF에서도 결과 파일 크기와 화질이 달라질 수 있다. 패치에서는 환경변수 `FILM_PRESET`으로 기존 `medium`을 다시 선택할 수 있게 한다.

2vCPU 서버에서는 사진 처리와 인코딩이 동시에 실행된다. 우선 인코더를 1스레드로 제한하고 전체 소요 시간과 메모리를 함께 재는 편이 좋다.

---

## ④ `album/film.py` 통합 수정안

### 적용 범위

- 연사·여행·장소·월령·빈 사진 목록 처리
- 중복 콜드 오픈 제거
- 서버 내부 Haar 얼굴 검출과 얼굴 중심 구도
- 음악 박 목록에 맞춘 사진 전환
- 세로 사진 전체 보존
- 자막 크기와 말투 조정
- 원본 디코딩 및 인코더 메모리 절약
- FFmpeg 실패 확인

아래는 첨부 원문을 기준으로 작성한 unified diff다. 문맥은 세 줄 기준이다. 셸과 저장소를 열 수 없는 조건이므로 `git apply --check`, 파이썬 문법 검사, 실제 렌더 검증은 수행하지 못했다. 그대로 적용되는지는 확인 필요다.

```diff
--- a/album/film.py
+++ b/album/film.py
@@ -12,6 +12,8 @@
 - 원본은 zip에서 그때그때 읽고 1920px로 줄인 그림만 작업폴더에 둔다(위치·촬영 정보 없음).
 """
 import sys, os, io, json, math, random, hashlib, zipfile, datetime, collections, subprocess
+import calendar
+import bisect
 
 HERE = os.path.dirname(os.path.abspath(__file__))
 sys.path.insert(0, HERE)
@@ -22,7 +24,7 @@
 NAME = {"seoa": "첫째", "seowoo": "둘째", "mom": "엄마", "dad": "아빠"}  # 공개본: 실제 이름은 서버에만
 KIDS = ["seoa", "seowoo"]
 FONT_SERIF = ["/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Light.ttc"]
-FONT_SANS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Light.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]
+FONT_SANS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Light.ttc"]
 
 
 def dt(t):
@@ -57,7 +59,7 @@
     """같은 장면(20분 안) 연사는 사람 많고 큰 파일 1장만."""
     out, grp = [], []
     for r in rs:
-        if grp and r["t"] - grp[-1]["t"] > gap:
+        if grp and r["t"] - grp[0]["t"] > gap:
             out.append(max(grp, key=score)); grp = []
         grp.append(r)
     if grp:
@@ -87,10 +89,20 @@
     return {k: datetime.date.fromisoformat(v) for k, v in json.load(open(p)).items()}
 
 
+def age_months(born, d):
+    """해당 월에 같은 일자가 없으면 마지막 날을 기념일로 쓴다."""
+    if d < born:
+        return -1
+    anniversary = min(born.day, calendar.monthrange(d.year, d.month)[1])
+    return (d.year - born.year) * 12 + d.month - born.month - (d.day < anniversary)
+
+
 def age_text(born, d):
-    m = (d.year - born.year) * 12 + d.month - born.month - (d.day < born.day)
+    m = age_months(born, d)
     if m < 0:
         return None
+    if d == born:
+        return "태어난 날"
     if m < 1:
         return f"태어난 지 {(d - born).days}일"
     if m < 24:
@@ -100,8 +112,20 @@
     return f"{y}살" if y >= 2 else f"{m}개월"
 
 
+def valid_gps(r):
+    la, lo = r.get("lat"), r.get("lng")
+    return (
+        isinstance(la, (int, float))
+        and isinstance(lo, (int, float))
+        and math.isfinite(la) and math.isfinite(lo)
+        and -90 <= la <= 90
+        and -180 <= lo <= 180
+        and (la, lo) != (0, 0)
+    )
+
+
 def place_of(r, shapes, home):
-    if r["lat"] is None:
+    if not valid_gps(r) or home is None:
         return None
     if not (33 <= r["lat"] <= 38.7 and 124.5 <= r["lng"] <= 131):
         try:
@@ -123,10 +147,12 @@
 
 def find_home(rs, shapes):
     cnt = collections.Counter()
-    for r in rs[::7]:
-        if r["lat"] is not None:
+    for r in rs:
+        if valid_gps(r):
             cnt[(round(r["lat"], 2), round(r["lng"], 2))] += 1
+    if not cnt:
+        return None, None
     (la, lo), _ = cnt.most_common(1)[0]
     return ms.korea_place(shapes, la, lo), (la, lo)
 
@@ -135,6 +161,10 @@
     born = load_born(out)
     shapes = ms.load_muni(os.path.join(HERE, "muni.json"))
     home, hc = find_home(rs, shapes)
+    if not rs:
+        raise SystemExit("조건에 맞는 가족 사진이 없습니다.")
+    if kind in ("place", "trip") and hc is None:
+        raise SystemExit("장소·여행 편에 필요한 촬영 좌표가 없습니다.")
     shots, cards = [], []
 
     def add_card(at, big, small=""):
@@ -146,7 +176,9 @@
             d = dt(r["t"])
             if d.month == 12:
                 by_year[d.year].append(r)
-        years = sorted(y for y in by_year if len(by_year[y]) >= 2)
+        years = sorted(y for y in by_year if by_year[y])
+        if not years:
+            raise SystemExit("12월에 촬영한 가족 사진이 없습니다.")
         title = ("12월의 우리", f"{years[0]} — {years[-1]}")
         for y in years:
             sel = spread(burst_best(by_year[y]), 4)
@@ -155,17 +187,21 @@
                 if i == 0:
                     ages = []
                     for k in KIDS:
-                        if k in born:
+                        if k in born and k in r["who"]:
                             a = age_text(born[k], d)
                             if a:
-                                mon = (d.year - born[k].year) * 12 + d.month - born[k].month
+                                mon = age_months(born[k], d)
                                 ages.append(f"{NAME[k]} {a}" + (" · 첫 겨울" if mon < 12 else ""))
                     lines = [f"{y}년 12월", " · ".join(ages)]
                 pl = place_of(r, shapes, home)
                 shots.append({**r, "cap": lines, "place": pl})
-        ending = ("그리고 올해도,", "12월의 우리")
+        ending = ("어느새 또", "12월")
     elif kind.startswith("grow-"):
         who = kind[5:]
+        if who not in KIDS:
+            raise SystemExit("등록되지 않은 성장 편입니다.")
+        if who not in born:
+            raise SystemExit("성장 편에 필요한 생년월일 설정이 없습니다.")
         mine = [r for r in rs if who in r["who"] and len(r["who"]) <= 2]
         b = born.get(who)
         bins = collections.defaultdict(list)
@@ -173,20 +209,25 @@
             d = dt(r["t"]).date()
             if not b or d < b:
                 continue
-            m = (d.year - b.year) * 12 + d.month - b.month
+            m = age_months(b, d)
             bins[m // 3 if m < 24 else 8 + (m - 24) // 6].append(r)
         for k in sorted(bins):
             r = max(bins[k], key=lambda x: score(x) + (2 if x["who"] == [who] else 0))
             d = dt(r["t"]).date()
             shots.append({**r, "cap": [age_text(b, d) or "", f"{d.year}년 {d.month}월"], "place": place_of(r, shapes, home)})
-        title = (f"{NAME[who]}가 자라는 동안", f"{b.year} — {datetime.date.today().year}" if b else "")
-        ending = (f"{NAME[who]}야,", "고마워. 이렇게 자라 줘서")
+        if not shots:
+            raise SystemExit("성장 편에 사용할 사진이 없습니다.")
+        title = (f"{NAME[who]}가 자라는 동안", f"{b.year} — {dt(shots[-1]['t']).year}")
+        ending = ("이렇게", "많이 컸네")
     elif kind == "place":
         clus = collections.defaultdict(list)
         for r in burst_best(rs, 180):  # 장소 편은 3분 안 연사만 묶음(사진이 적어서)
-            if r["lat"] is None or ms.km((r["lat"], r["lng"]), hc) < 15:
+            if not valid_gps(r) or ms.km((r["lat"], r["lng"]), hc) < 15:
                 continue
             clus[(round(r["lat"] * 50) / 50, round(r["lng"] * 50) / 50)].append(r)  # 약 2km 칸
+        clus = {k: v for k, v in clus.items() if len({dt(r["t"]).year for r in v}) >= 2}
+        if not clus:
+            raise SystemExit("서로 다른 해에 촬영한 같은 장소 후보가 없습니다.")
         best = max(clus.values(), key=lambda v: (min(4, len({dt(r["t"]).year for r in v})), len(v)))
         pname = place_of(best[0], shapes, home) or "그곳"
         by_year = collections.defaultdict(list)
@@ -197,11 +238,13 @@
             for i, r in enumerate(spread(by_year[y], per)):
                 shots.append({**r, "cap": [f"{y}년", ""] if i == 0 else [], "place": None})
         title = ("같은 자리, 다른 해", pname)
-        ending = (f"다음에 {pname}에 가면,", "또 여기서 찍자")
+        ending = ("다음에도", "여기서 찍자")
     elif kind == "trip":
         days = collections.defaultdict(list)
         for r in burst_best(rs, 3 * 60):
-            if r["lat"] is not None and ms.km((r["lat"], r["lng"]), hc) > 25:
+            if valid_gps(r) and ms.km((r["lat"], r["lng"]), hc) > 25:
                 days[dt(r["t"]).date()].append(r)
+        if not days:
+            raise SystemExit("여행 편에 사용할 원거리 사진이 없습니다.")
         ds = sorted(days)
         trips, cur = [], []
@@ -211,7 +254,7 @@
             cur.append(d)
         if cur:
             trips.append(cur)
-        tr = max(trips, key=lambda t: sum(len(days[d]) for d in t) + 6 * len(t))  # 사진 많고 긴 여행
+        tr = max(trips, key=lambda t: (len(t), sum(len(days[d]) for d in t)))
         allr = [r for d in tr for r in days[d]]
         sel = spread(allr, min(36, len(allr)))
         last_day = None
@@ -222,7 +265,7 @@
             shots.append({**r, "cap": cap, "place": place_of(r, shapes, home)})
         pn = collections.Counter(s["place"] for s in shots if s["place"]).most_common(1)
         title = (pn[0][0] if pn else "그 여행", f"{tr[0].year}년 {tr[0].month}월")
-        ending = ("또 가자,", "우리 넷이서")
+        ending = ("우리", "또 가자")
     else:
         raise SystemExit("모르는 편: " + kind)
     return {"kind": kind, "title": title, "ending": ending, "shots": shots}
@@ -245,14 +288,27 @@
     except Exception:
         pass
     os.makedirs(cache, exist_ok=True)
-    cp = os.path.join(cache, hashlib.sha1((s["z"] + s["p"]).encode()).hexdigest()[:16] + ".jpg")
+    identity = json.dumps([s["z"], s["p"], s.get("size"), s.get("t")])
+    cp = os.path.join(cache, hashlib.sha256(identity.encode()).hexdigest()[:32] + ".jpg")
     if os.path.exists(cp):
-        return Image.open(cp).convert("RGB")
-    data = zipfile.ZipFile(os.path.join(zdir, s["z"])).read(s["p"])
-    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
-    im.thumbnail((2400, 2400), Image.LANCZOS)
-    im.save(cp, "JPEG", quality=92)  # 촬영 정보 없이 저장
-    return im
+        with Image.open(cp) as img:
+            return img.convert("RGB")
+    limit = int(os.environ.get("FILM_MAX_PIXELS", "40000000"))
+    with zipfile.ZipFile(os.path.join(zdir, s["z"])) as archive:
+        info = archive.getinfo(s["p"])
+        if info.file_size > int(os.environ.get("FILM_MAX_BYTES", "67108864")):
+            raise ValueError("압축파일 안의 사진 용량 제한을 넘었습니다.")
+        with archive.open(info) as src, Image.open(src) as raw:
+            if raw.width * raw.height > limit:
+                raise ValueError("원본 사진 화소 제한을 넘었습니다.")
+            if raw.format == "JPEG":
+                raw.draft("RGB", (2400, 2400))
+            raw.thumbnail((2400, 2400), Image.LANCZOS)
+            im = ImageOps.exif_transpose(raw).convert("RGB")
+    tmp = cp + f".{os.getpid()}.tmp"
+    im.save(tmp, "JPEG", quality=92, exif=b"")
+    os.replace(tmp, cp)
+    with Image.open(cp) as img:
+        return img.convert("RGB")
 
 
 def doc_like(im):
@@ -266,13 +322,13 @@
 
 def grade(im):
     """따뜻하고 조금 바랜 색 + 가장자리 어둡게."""
-    from PIL import Image, ImageEnhance, ImageFilter
+    from PIL import ImageEnhance
     im = ImageEnhance.Color(im).enhance(0.88)
-    r, g, b = im.split()
-    r = r.point(lambda v: min(255, int(v * 1.03 + 4)))
-    b = b.point(lambda v: int(v * 0.94 + 6))
-    im = Image.merge("RGB", (r, g, b))
-    im = im.point(lambda v: int(14 + v * (236 / 255)))  # 검정을 살짝 띄움(바랜 필름)
-    return im
+    def tone(v):
+        return round(14 + min(255, max(0, v)) * 236 / 255)
+    lut = [tone(v * 1.03 + 4) for v in range(256)]
+    lut += [tone(v) for v in range(256)]
+    lut += [tone(v * 0.94 + 6) for v in range(256)]
+    return im.point(lut)
 
 
 _VIG = None
@@ -290,42 +346,129 @@
     return _VIG
 
 
-def compose(im):
-    """1.12배 크기 화면(움직일 여유)으로 맞춘다. 세로·정사각은 흐린 배경 위에 가운데."""
-    from PIL import Image, ImageFilter
-    CW, CH = int(W * 1.12), int(H * 1.12)
-    ar = im.width / im.height
-    if ar >= 1.45:
-        s = max(CW / im.width, CH / im.height)
-        r = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
-        x, y = (r.width - CW) // 2, int((r.height - CH) * 0.35)
-        c = r.crop((x, y, x + CW, y + CH))
-    else:
-        s = max(CW / im.width, CH / im.height)
-        bg = im.resize((max(1, int(im.width * s / 8)), max(1, int(im.height * s / 8)))).filter(ImageFilter.GaussianBlur(6))
-        bg = bg.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.BILINEAR)
-        x, y = (bg.width - CW) // 2, (bg.height - CH) // 2
-        c = bg.crop((x, y, x + CW, y + CH)).point(lambda v: int(v * 0.55))
-        fh = int(CH * 0.90)
-        fg = im.resize((int(im.width * fh / im.height), fh), Image.LANCZOS)
-        c.paste(fg, ((CW - fg.width) // 2, (CH - fh) // 2))
-    c = grade(c)
-    black = Image.new("RGB", c.size, (8, 6, 4))
-    return Image.composite(c, black, vignette(c.size))
-
-
-def kb_frame(c, u, mv):
-    """u: 0→1. mv=(z0,z1,dx,dy) 확대 배율과 이동 방향. 소수점 아핀 변환으로 부드럽게."""
-    from PIL import Image
-    z0, z1, dx, dy = mv
-    e = u * u * (3 - 2 * u) * 0.35 + u * 0.65  # 살짝 느긋하게 시작·끝
-    z = z0 + (z1 - z0) * e
-    sw, sh = W / z * (c.width / (W * 1.12)), H / z * (c.height / (H * 1.12))
-    cx = c.width / 2 + dx * (c.width - sw) / 2 * (e * 2 - 1)
-    cy = c.height / 2 + dy * (c.height - sh) / 2 * (e * 2 - 1)
-    a = sw / W
-    return c.transform((W, H), Image.AFFINE, (a, 0, cx - sw / 2, 0, a, cy - sh / 2), resample=Image.BILINEAR)
+_FACE_MODEL = None
+
+
+def face_box(im):
+    """얼굴을 모두 포함하는 여백 있는 사각형을 원본 좌표로 반환한다."""
+    global _FACE_MODEL
+    if _FACE_MODEL is False:
+        return None
+    try:
+        import cv2
+        import numpy as np
+        if _FACE_MODEL is None:
+            name = "haarcascade_frontalface_default.xml"
+            paths = [os.path.join(HERE, "models", name)]
+            root = getattr(getattr(cv2, "data", None), "haarcascades", "")
+            if root:
+                paths.append(os.path.join(root, name))
+            path = next((p for p in paths if os.path.isfile(p)), None)
+            if not path:
+                raise RuntimeError("얼굴 검출 모델 없음")
+            cv2.setNumThreads(1)
+            _FACE_MODEL = cv2.CascadeClassifier(path)
+            if _FACE_MODEL.empty():
+                raise RuntimeError("얼굴 검출 모델을 읽지 못함")
+        from PIL import Image
+        t = im.copy()
+        t.thumbnail((640, 640), Image.BILINEAR)
+        gray = np.asarray(t.convert("L"))
+        boxes = _FACE_MODEL.detectMultiScale(
+            gray, scaleFactor=1.12, minNeighbors=5, minSize=(24, 24)
+        )
+        if len(boxes) == 0:
+            return None
+        sx, sy = im.width / t.width, im.height / t.height
+        return (
+            max(0, min(x - w * 0.30 for x, y, w, h in boxes) * sx),
+            max(0, min(y - h * 0.30 for x, y, w, h in boxes) * sy),
+            min(im.width, max(x + w * 1.30 for x, y, w, h in boxes) * sx),
+            min(im.height, max(y + h * 1.30 for x, y, w, h in boxes) * sy),
+        )
+    except Exception as exc:
+        print("얼굴 검출 생략:", type(exc).__name__, flush=True)
+        _FACE_MODEL = False
+        return None
+
+
+def still_scene(im):
+    from PIL import Image, ImageOps
+    board = Image.new("RGB", (W, H), (25, 23, 21))
+    pic = ImageOps.contain(im, (W, H), method=Image.LANCZOS)
+    board.paste(grade(pic), ((W - pic.width) // 2, (H - pic.height) // 2))
+    return board, None
+
+
+def fit_scene(im, reverse=False):
+    """사진이 잘리기 전에 얼굴을 찾고 두 끝 구도를 정한다."""
+    from PIL import Image
+    iw, ih = im.size
+    if iw / ih < 1.45:
+        return still_scene(im)
+    box = face_box(im)
+    sw = min(iw, ih * W / H)
+    sh = sw * H / W
+    if box is None:
+        if sw < iw * 0.92 or sh < ih * 0.92:
+            return still_scene(im)
+        box = (iw / 2, ih / 2, iw / 2, ih / 2)
+        zoom = 1.025
+    else:
+        zoom = 1.06
+    l, t, r, b = box
+    if r - l > sw or b - t > sh:
+        return still_scene(im)
+    zoom = min(zoom, sw / max(1, r - l), sh / max(1, b - t))
+
+    def crop(z, weight):
+        cw, ch = sw / z, sh / z
+        cx = iw / 2 * (1 - weight) + (l + r) / 2 * weight
+        cy = ih / 2 * (1 - weight) + (t + b) / 2 * weight
+        left = max(0, r - cw)
+        right = min(l, iw - cw)
+        top = max(0, b - ch)
+        bottom = min(t, ih - ch)
+        x = min(right, max(left, cx - cw / 2))
+        y = min(bottom, max(top, cy - ch / 2))
+        return x, y, cw, ch
+
+    start, end = crop(1.0, 0.35), crop(zoom, 0.80)
+    if reverse:
+        start, end = end, start
+    c = grade(im)
+    black = Image.new("RGB", c.size, (8, 6, 4))
+    c = Image.composite(c, black, vignette(c.size))
+    return c, (start, end)
+
+
+def kb_frame(c, u, mv):
+    """각 끝 구도의 좌표를 소수점으로 보간한다."""
+    from PIL import Image
+    if mv is None:
+        return c
+    e = u * u * (3 - 2 * u)
+    start, end = mv
+    x, y, sw, sh = (
+        a + (b - a) * e for a, b in zip(start, end)
+    )
+    return c.transform(
+        (W, H), Image.AFFINE,
+        (sw / W, 0, x, 0, sh / H, y),
+        resample=Image.BILINEAR,
+    )
 
 
 def text_layer(lines, place, kind="cap"):
@@ -336,22 +479,22 @@
     d = ImageDraw.Draw(L)
     if kind == "title" or kind == "end":
         big, small = lines
-        fb, fs = font(FONT_SERIF, 96), font(FONT_SANS, 40)
+        fb, fs = font(FONT_SERIF, 88), font(FONT_SANS, 42)
         bw = d.textlength(big, font=fb)
         d.text(((W - bw) / 2, H * 0.40), big, font=fb, fill=(250, 244, 232, 255))
         if small:
             sw = d.textlength(small, font=fs)
             d.text(((W - sw) / 2, H * 0.40 + 140), small, font=fs, fill=(235, 226, 210, 230))
     else:
-        y = H - 150
-        fb, fs = font(FONT_SERIF, 64), font(FONT_SANS, 42)
+        y = H - 176
+        fb, fs = font(FONT_SERIF, 58), font(FONT_SANS, 40)
         big = lines[0] if lines else ""
         small = lines[1] if len(lines) > 1 else ""
         if place:
             small = (small + "  ·  " if small else "") + place
         if big:
-            d.text((110, y - 70), big, font=fb, fill=(250, 244, 232, 255))
+            d.text((128, y - 70), big, font=fb, fill=(250, 244, 232, 255))
         if small:
-            d.text((114, y + 14), small, font=fs, fill=(240, 232, 216, 235))
+            d.text((130, y + 6), small, font=fs, fill=(240, 232, 216, 235))
     sh = L.split()[3].filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 0.85)))
     shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
     shadow.putalpha(sh)
@@ -367,15 +510,68 @@
     return Image.alpha_composite(shadow, L)
 
 
+def beat_timing(seq, durs, xf, path):
+    """사진 사이의 교차 전환 중심을 가까운 박에 맞춘다."""
+    beats = []
+    try:
+        with open(path, encoding="utf-8") as f:
+            data = json.load(f)
+        values = data.get("beats", []) if isinstance(data, dict) else data
+        if isinstance(values, list):
+            beats = sorted(set(
+                round(v * FPS) for v in values
+                if type(v) in (int, float) and math.isfinite(v)
+                and 0 <= v < 86400
+            ))
+    except FileNotFoundError:
+        pass
+    except (OSError, ValueError, TypeError, OverflowError):
+        print("박 목록을 읽지 못해 기본 시간을 씁니다.", flush=True)
+    frames = [round(d * FPS) for d in durs]
+    fade = round(xf * FPS)
+    if fade <= 0 or any(d < 2 * fade for d in frames):
+        raise ValueError("장면 길이와 교차 전환 길이를 확인하세요.")
+    starts = [0]
+    for d in frames[:-1]:
+        starts.append(starts[-1] + d - fade)
+    original = starts[:]
+    for i in range(1, len(seq) - 1):
+        if not beats or seq[i - 1][0] != "shot" or seq[i][0] != "shot":
+            continue
+        center = original[i] + fade / 2
+        j = bisect.bisect_left(beats, center)
+        near = beats[max(0, j - 1):j + 1]
+        beat = min(near, key=lambda v: abs(v - center))
+        if abs(beat - center) > round(0.30 * FPS):
+            continue
+        candidate = round(beat - fade / 2)
+        prev_min = round((3.6 if seq[i - 1][1].get("cap") else 3.0) * FPS)
+        next_min = round((3.6 if seq[i][1].get("cap") else 3.0) * FPS)
+        if candidate - starts[i - 1] + fade < max(prev_min, 2 * fade):
+            continue
+        if starts[i + 1] - candidate + fade < max(next_min, 2 * fade):
+            continue
+        starts[i] = candidate
+    for i in range(len(frames) - 1):
+        frames[i] = starts[i + 1] - starts[i] + fade
+    return starts, frames
+
+
 def render(plan, zdir, work, music, dst, sec=3.6, xf=1.0):
     from PIL import Image
     rnd = random.Random(7)
     cache = os.path.join(work, "img")
     shots = []
+    seen = set()
     sk = os.path.join(work, plan["kind"], "skip.json")  # 사람이 보고 뺀 사진(얼굴 이름이 잘못 붙은 것 등)
     skip = set(json.load(open(sk))) if os.path.exists(sk) else set()
     for s in plan["shots"]:
-        if s["p"] in skip:
+        key = (s["z"], s["p"])
+        if s["p"] in skip or key in seen:
             continue
         try:
             if doc_like(load_photo(zdir, s, cache)):
@@ -383,43 +579,56 @@
                 continue
         except Exception as e:
-            print("못 읽음", str(e)[:60], flush=True)
+            print("사진 읽기 실패", type(e).__name__, flush=True)
             continue
+        seen.add(key)
         shots.append(s)
-    cache = os.path.join(work, "img")
-    cold = dict(shots[-1], cap=[], place=None)
-    seq = [("shot", cold), ("title", None)] + [("shot", s) for s in shots] + [("end", None)]
-    durs = [3.2, 4.5] + [sec + (0.8 if s.get("cap") else 0) for s in shots]
+    if not shots:
+        raise SystemExit("제외 목록과 문서 필터를 통과한 사진이 없습니다.")
+    if plan["kind"] == "place" and len({dt(s["t"]).year for s in shots}) < 2:
+        raise SystemExit("제외 후 서로 다른 해의 장소 사진이 부족합니다.")
+    count = len(shots)
+    seq, durs = [], []
+    cold_idx = next(
+        (i for i, s in enumerate(shots[:-1]) if not s.get("cap")),
+        None,
+    )
+    if len(shots) >= 3 and cold_idx is not None:
+        cold = dict(shots.pop(cold_idx), cap=[], place=None)
+        seq.append(("shot", cold))
+        durs.append(3.2)
+    seq.append(("title", None))
+    durs.append(4.5)
+    seq.extend(("shot", s) for s in shots)
+    durs.extend(sec + (0.8 if s.get("cap") else 0) for s in shots)
     durs[-1] += 1.6  # 마지막 사진은 더 오래
-    durs += [6.5]
-    tail = 1.5  # 끝 검은 화면
-    total = sum(durs) - xf * (len(durs) - 1) + 1.5
-    nfr = int(total * FPS)
-    starts, t = [], 0.0
-    for dd in durs:
-        starts.append(t); t += dd - xf
-    moves = []
-    for i in range(len(seq)):
-        z0, z1 = (1.0, 1.08) if rnd.random() < 0.6 else (1.08, 1.0)
-        moves.append((z0, z1, rnd.choice([-1, -0.5, 0.5, 1]), rnd.choice([-0.4, 0, 0.4])))
-    first_img = compose(load_photo(zdir, shots[0], cache))
-    last_img = compose(load_photo(zdir, shots[-1], cache))
-    from PIL import ImageFilter, ImageEnhance
-    soft = lambda c: ImageEnhance.Brightness(c.filter(ImageFilter.GaussianBlur(14))).enhance(0.55)
+    seq.append(("end", None))
+    durs.append(6.5)
+    beat_path = os.path.join(work, plan["kind"], "beats.json")
+    start_frames, duration_frames = beat_timing(seq, durs, xf, beat_path)
+    starts = [n / FPS for n in start_frames]
+    durs = [n / FPS for n in duration_frames]
+    xf = round(xf * FPS) / FPS
+    nfr = start_frames[-1] + duration_frames[-1] + round(1.5 * FPS)
+    total = nfr / FPS
+    reverse = [rnd.random() < 0.4 for _ in seq]
     comp_cache = {}
-    tl_cache = {}
 
     def get(i):
         if i not in comp_cache:
             kind, s = seq[i]
-            if kind == "title":
-                c, tl = soft(last_img), text_layer(plan["title"], None, "title")
-            elif kind == "end":
-                c, tl = soft(first_img), text_layer(plan["ending"], None, "end")  # 가장 오래된 사진으로 돌아감
+            if kind in ("title", "end"):
+                c = Image.new("RGB", (W, H), (25, 23, 21))
+                mv = None
+                lines = plan["title"] if kind == "title" else plan["ending"]
+                tl = text_layer(lines, None, kind)
             else:
-                c = compose(load_photo(zdir, s, cache))
+                c, mv = fit_scene(load_photo(zdir, s, cache), reverse[i])
                 tl = text_layer(s.get("cap") or [], s.get("place")) if (s.get("cap") or s.get("place")) else None
             if tl is not None:
-                tl = (tl.convert("RGB"), tl.split()[3])
-            comp_cache[i] = (c, tl)
+                tl = (tl.convert("RGB"), tl.getchannel("A"))
+            comp_cache[i] = (c, tl, mv)
             for k in list(comp_cache):
                 if k < i - 1:
                     del comp_cache[k]
@@ -428,31 +637,29 @@
     enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-stream_loop", "-1", "-i", music,
                             "-filter_complex", f"[1:a]afade=t=in:d=1.5,afade=t=out:st={max(0, total - 6.5):.2f}:d=5,loudnorm=I=-16:TP=-1.5[a]",
-                            "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}",
-                            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
+                            "-map", "0:v", "-map", "[a]", "-t", f"{total:.6f}",
+                            "-c:v", "libx264", "-threads:v", "1",
+                            "-preset", os.environ.get("FILM_PRESET", "veryfast"),
+                            "-crf", "19", "-pix_fmt", "yuv420p",
                             "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", dst],
                            stdin=subprocess.PIPE)
 
     def frame_of(i, tt):
-        c, tl = get(i)
+        c, tl, mv = get(i)
         u = min(1, max(0, (tt - starts[i]) / durs[i]))
-        f = kb_frame(c, u, moves[i])
+        f = kb_frame(c, u, mv)
         if tl is not None:
-            # 자막: 0.6초 뒤 떠오르고 끝나기 1초 전 사라짐(투명도는 16단계로 미리 만들어 둠)
+            # 투명도 마스크는 현재 프레임에 필요한 한 장만 만든다.
             a = min(1, max(0, (tt - starts[i] - 0.6) / 0.8)) * min(1, max(0, (starts[i] + durs[i] - 1.0 - tt) / 0.6))
-            q = int(round(a * 16))
-            if q > 0:
-                key = (i, q)
-                if key not in tl_cache:
-                    rgb, al = tl[0], tl[1].point(lambda v: v * q // 16)
-                    tl_cache[key] = (rgb, al)
-                    for k in [k for k in tl_cache if k[0] < i - 1]:
-                        del tl_cache[k]
-                rgb, al = tl_cache[key]
+            if a > 0:
+                rgb, al = tl
+                if a < 1:
+                    al = al.point([round(v * a) for v in range(256)])
                 f = Image.composite(rgb, f, al)
         return f
 
     for n in range(nfr):
         tt = n / FPS
-        idx = [i for i in range(len(seq)) if starts[i] <= tt < starts[i] + durs[i]]
+        j = bisect.bisect_right(start_frames, n) - 1
+        idx = [i for i in (j - 1, j) if i >= 0 and n < start_frames[i] + duration_frames[i]]
         if not idx:
             f = Image.new("RGB", (W, H))
         elif len(idx) == 1:
@@ -462,8 +669,6 @@
             w = (tt - starts[b]) / xf
             w = w * w * (3 - 2 * w)
             f = Image.blend(frame_of(a, tt), frame_of(b, tt), w)
-            if seq[b][0] == "shot" and seq[b][1].get("cap") and seq[b][1]["cap"][0]:
-                f = Image.eval(f, (lambda k: (lambda v: int(v * k)))(1 - 0.55 * math.sin(math.pi * w)))
         if tt < 1.2:
             f = Image.blend(Image.new("RGB", (W, H)), f, tt / 1.2)
         if tt > total - 1.5 - 2.4:
@@ -472,8 +677,10 @@
         if n % (FPS * 10) == 0:
             print(f"{tt:.0f}s / {total:.0f}s", flush=True)
     enc.stdin.close()
-    enc.wait()
-    print(json.dumps({"out": dst, "sec": round(total, 1), "shots": len(shots)}, ensure_ascii=False))
+    rc = enc.wait()
+    if rc:
+        raise subprocess.CalledProcessError(rc, enc.args)
+    print(json.dumps({"out": dst, "sec": round(total, 1), "shots": count}, ensure_ascii=False))
 
 
 if __name__ == "__main__":
```

---

## ⑤ 적용 전후 확인표

### 사진을 쓰지 않고 확인할 수 있는 항목

| 시험 | 기대 결과 |
|---|---|
| 15분 간격으로 네 번 촬영한 가상 기록 | 기본 20분 설정에서 두 묶음 |
| 31일 출생, 다음 달 말일 | 1개월 |
| 윤일 출생, 다음 평년 2월 말일 | 12개월 |
| 출생 당일 | 태어난 날 |
| 출생 전 | 나이 자막 없음 |
| 좌표가 전부 비어 있음 | 성장·12월 편 제작 가능 |
| 서로 다른 해의 장소 사진이 없음 | 장소 편 설명 후 종료 |
| 짧고 사진 많은 여행과 길고 사진 적은 여행 | 긴 여행 선택 |
| 사진 전체가 제외 목록에 있음 | 인코더 실행 전에 종료 |
| OpenCV 미설치 | 얼굴 검출을 생략하고 제작 |
| `beats.json` 없음 | 원래 장면 길이 유지 |
| FFmpeg가 실패함 | 완료 메시지를 출력하지 않음 |

### 실제 사진으로 서버에서 확인할 항목

| 항목 | 합격 기준 |
|---|---|
| 가족이 화면 양 끝에 있는 사진 | 전환 전후 모두 얼굴이 남음 |
| 세로 사진 | 머리와 발이 임의로 잘리지 않음 |
| 안경·옆얼굴·뒷모습 | 검출 실패 시 구도가 크게 무너지지 않음 |
| 흰 벽 앞 가족 사진 | 문서로 잘못 제외되지 않음 |
| 어두운 하늘과 벽 | 띠 모양 계조가 거슬리지 않음 |
| 머리카락·옷 무늬 | 확대할 때 잔떨림이 거슬리지 않음 |
| 아이패드 | 보조 자막이 사진을 가리지 않음 |
| TV | 평소 시청 거리에서 연도와 장소가 읽힘 |
| 최대 해상도 원본 | 서버의 전체 메모리가 한도를 넘지 않음 |
| 음악 | 사진의 전환 중심과 박이 자연스럽게 일치 |

### 아직 남은 문제

1. **대표 사진을 고른 뒤 문서 필터가 실행된다.** 대표가 문서로 판정되면 그 묶음의 차순위 사진으로 보충되지 않는다. 다음 수정에서는 후보를 여러 장 보관해 순서대로 검사하는 것이 좋다.
2. **성장 편은 모든 사진에 자막이 있다.** 이번 콜드 오픈 조건에서는 성장 편의 별도 첫 장이 생략된다. 성장 편에도 첫 장이 필요하다면 선정 단계에서 여분의 사진을 따로 확보해야 한다.
3. **여행의 시작 날짜와 제목은 제외 전 기록을 따른다.** 첫날 사진이 모두 빠졌을 때의 자막은 추가 정리가 필요하다.
4. **좌표만으로 같은 촬영 지점과 실제 거주지를 확정할 수 없다.** 공개 영상이라면 장소 자막 전체를 숨길 수 있는 설정도 두는 편이 좋다.
5. **원본 제한을 넘는 사진은 제외된다.** 서버에서 실제 원본 분포를 확인한 뒤 `FILM_MAX_PIXELS`, `FILM_MAX_BYTES`를 조정해야 한다.
6. **패치의 적용 여부와 실행 결과는 미검증이다.** 외부 저장소·셸 접근 금지 조건에 따라 모델 주소 확인과 실제 성능 측정도 남아 있다.

---

## 아스트라의 최종 의견

석스님이 원하는 의외성과 아련함이 가장 잘 살아날 편은 **「같은 자리, 다른 해」**라고 본다.

처음에는 평범한 가족 사진 한 장을 보여 준다. 다음 장도 같은 장소다. 난간의 높이와 뒤쪽 풍경은 그대로인데 아이만 부쩍 자라 있다. 그제야 작은 연도가 나타난다.

그 장면에서는 확대도, 감광도, 긴 문장도 없어도 된다.

마지막에 두 장을 잠시 나란히 놓고 음악이 조금 잦아들 때 한 줄만 남긴다.

> 다음에도 여기서 찍자.
