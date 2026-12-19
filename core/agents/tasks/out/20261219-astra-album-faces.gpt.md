<!-- 일감 20261219-astra-album-faces · gpt · 모델 codex:gpt-6.3-astra · 2026-12-19T12:53:44+09:00 → 2026-12-19T12:57:46+09:00 · home-desktop-knu9eat -->
# 가족 앨범 얼굴 맞추기 — 우리 아이와 학생(남의 아이) 가르기 검토·개선 diff

# 가족 앨범 얼굴 오인 방지 검토 및 수정안

## ① 판단 요약

1. **학생 오인을 줄이는 첫 번째 방법은 학교 사진을 별도 음성 시험 자료로 확보하고, 학생 얼굴과 가까운 후보를 탈락시키는 것이다.**
2. **두 번째는 작은 얼굴의 이름 판정을 막고, 단체 사진에서 서로 다른 가족이 차지하는 비율을 따지는 것이다.**
3. **세 번째는 사람별·시기별로 합격선을 정하고, 기준 얼굴끼리의 일관성까지 확인하는 것이다.**
4. 출생일과 촬영 시각 제한은 유지하되, 시각이나 기준 파일이 없을 때 제한이 풀리는 구멍부터 막아야 한다.
5. 이번 용도에서는 가족 사진을 조금 놓치더라도 학생 사진이 자동으로 앨범에 들어가지 않는 쪽을 택한다.

---

## ② 현재 설계의 허점과 수정 방향

### 2.1 기존 시험으로는 학생 오탐률을 알 수 없다

기존 시험 결과를 다시 계산하면 다음과 같다.

| 항목 | 결과 |
|---|---:|
| 시험한 얼굴 | 131 |
| 올바른 가족으로 판정 | 84 |
| 다른 가족으로 판정 | 16 |
| 판정 보류 | 31 |
| 전체 중 정답률 | 64.1% |
| 이름을 붙인 것 중 정답률 | 84.0% |
| 전체 중 잘못된 이름을 붙인 비율 | 12.2% |
| 학생을 가족으로 받아들인 비율 | 측정하지 않음 |

`wrong=16`은 가족 얼굴에 다른 가족 이름을 붙인 건수다. 학생을 가족으로 잘못 받아들인 건수는 아니다.

또한 기존 `test()`는 얼굴이 검출되지 않았거나 둘 이상 검출된 사진을 시험에서 제외한다. 실제 앨범에서 문제가 된 단체 사진은 시험 대상에 들어가지 않는다.

연도별 기준으로 바꾼 뒤의 성능도 아직 알 수 없다. 기존 수치는 변경 전 결과로만 남겨야 한다.

### 2.2 항목별 검토

| 항목 | 현재 허점 | 수정 방향 |
|---|---|---|
| 0.363 임계값 | 코드에 적힌 SFace 권장값을 이 가족의 판정에 그대로 사용 | 가족별 양성·음성 점수 분포로 다시 결정 |
| 앨범 0.40 | 이미 이 점수 이상에서 학생 오인 발생 | 점수만 올리지 말고 얼굴 크기·음성 기준·사진 구성을 함께 확인 |
| 상위 5개 평균 | 비슷한 연속 사진이 다섯 자리를 모두 차지할 수 있음 | 촬영일을 분산하고 중심과의 유사도도 확인 |
| 기준 3장 | 3장과 5장 이상의 평균이 같은 합격선을 사용 | 기준 수에 따른 차이를 시험하고 부족하면 보류 |
| 2등과 0.04 차이 | 가족 중 누구와 가까운지만 비교 | 가족 외 얼굴과의 차이도 확인 |
| 연도 창 | 촬영 시각 또는 기준 시각 배열이 없으면 전체 연도로 비교 | 시각이 없으면 자동 판정 보류 |
| 아이 얼굴 변화 | 같은 ±1.5년이라도 성장 시기에 따라 얼굴 차이가 다름 | 시기별 중심을 따로 만들고 가까운 시기를 우선 |
| 엄마와 학생 | 성인 기준 창에 들어오는 학생 얼굴을 막을 근거가 부족 | 엄마로 오인된 학생을 별도 음성 시험군으로 관리 |
| 작은 얼굴 | `quality.py`는 너비 24px부터 이름 판정 | 검출용과 이름 판정용 최소 너비를 분리 |
| 단체 사진 | 가족 둘로 오인되면 인원수 제한을 통과 | 서로 다른 가족 수와 전체 얼굴 수의 비율을 함께 확인 |
| 이름표 신뢰 | `by != "scan"`이면 모두 이름표 사진으로 간주 | 실제 가족 이름표가 있는지 함께 확인 |
| 결과 재사용 | 판정 코드를 바꿔도 기존 `fv=2` 결과를 재사용 | 판정 버전을 올리고 다시 계산 |

### 2.3 상위 5개 평균의 문제

현재 판정은 다음과 같다.

```python
sc = float(np.sort(s)[-5:].mean())
```

한 사람의 기준 얼굴이 많아질수록 우연히 높은 점수를 받은 얼굴을 고를 기회도 많아진다.

특히 기준을 최신순으로 고르므로 같은 날, 같은 장소, 같은 각도에서 찍은 연속 사진이 들어갈 수 있다. 이런 사진 다섯 장의 동의는 서로 다른 날 찍은 다섯 장의 동의보다 근거가 약하다.

현재 연도별 최대 40장을 유지하면서 먼저 할 일은 다음과 같다.

- 같은 촬영일의 사진이 기준을 독점하지 않게 한다.
- 서로 다른 날짜의 사진을 먼저 한 장씩 고른다.
- 기준 중 다른 기준들과 유난히 동떨어진 얼굴은 별도로 확인한다.
- 한 사람 이름표에 얼굴 하나가 검출됐다는 이유만으로 기준 얼굴이 반드시 그 사람이라고 단정하지 않는다.

마지막 항목은 특히 중요하다. 가족과 학생이 함께 찍혔는데 작은 가족 얼굴을 검출하지 못하고 학생 얼굴만 검출했다면 학생이 가족 기준에 들어갈 수 있다.

### 2.4 2등과의 차이가 무의미해지는 경우

현재 초기값은 다음과 같다.

```python
best, bs, second = None, -1, -1
```

촬영 시각 제한과 최소 기준 수 제한을 적용한 뒤 한 사람만 남으면 `second`는 계속 `-1`이다. 이때 0.04 차이 조건은 사실상 항상 통과한다.

그렇다고 후보가 한 사람인 사진을 무조건 버리면 오래된 가족 사진을 많이 놓칠 수 있다.

현재는 이 사실을 기록해 두고, 음성 기준을 마련한 뒤에는 가족 후보가 하나뿐이어도 가족 외 얼굴과 비교해야 한다.

### 2.5 출생일 제한에 남은 구멍

현재 코드는 출생일에서 30일을 뺀다.

```python
b0 = datetime.datetime.fromisoformat(str(d)[:10]).timestamp() - 30 * 86400
```

따라서 출생 전 약 한 달의 사진에도 아이 이름이 남을 수 있다.

또 `born=None`이거나 날짜를 읽지 못하면 해당 아이의 출생일 검사를 건너뛴다.

촬영 시각에 관한 문제도 있다.

```python
if t and self.T is not None:
```

촬영 시각이 없거나 이전 형식의 기준 파일을 읽으면 연도 제한 자체가 사라진다.

수정안에서는 다음과 같이 처리한다.

- 출생일의 한국 시각 자정부터 허용한다.
- 출생 전 30일 유예를 없앤다.
- 자동 판정 사진은 촬영 시각이 없으면 보류한다.
- 자동 판정에서 출생일을 확인할 수 없는 아이는 후보에서 제외한다.
- 이름표 사진은 출생일 정보가 없다는 이유만으로 버리지 않는다.

### 2.6 640px 미리보기와 작은 얼굴

현재 세 곳의 이름 판정 조건이 다르다.

| 위치 | 얼굴 최소 너비 |
|---|---:|
| `faces.faces()` 기본값 | 40px |
| `build_ref()` | 48px |
| `quality.judge()` | 24px |

단체 사진은 `quality.py`가 가장 작은 얼굴까지 이름을 붙인다.

640px 미리보기에서 24px 얼굴은 원래 얼굴의 세부 정보가 이미 상당 부분 사라졌을 가능성이 있다. 확대해서 SFace에 넣더라도 없어진 정보가 복원되지는 않는다.

**[제안] 기존 기준 생성에 쓰는 48px를 자동 이름 판정의 최소 너비로 통일한다.**

48px가 최적이라는 측정 결과는 없다. 이번 수정에서 이미 사용하던 값을 재사용해 판정 조건을 일치시키는 것이다.

작은 얼굴도 인원수에는 포함한다. 이름을 못 붙인 학생 얼굴을 인원수에서도 빼면 단체 사진이 두 사람 사진처럼 취급될 수 있기 때문이다.

원본을 읽을 수 있다면 640px에서 애매했던 사진만 더 큰 크기로 재검사하는 방법도 있다. 전체 사진을 다시 고해상도로 처리할 필요는 없다.

### 2.7 단체 사진의 위험

학생만 있는 사진에서 우연히 가족 이름을 두 개 붙이면 현재 규칙을 통과할 수 있다.

사진에 얼굴이 많을수록 이런 기회가 늘어난다.

얼굴 하나의 오탐 확률이 \(p\)이고 서로 독립이라고 가정하면 얼굴 \(n\)개 중 하나 이상을 오인할 확률은 다음과 같다.

\[
1-(1-p)^n
\]

실제 단체 사진에서는 조명, 교복, 촬영 거리, 얼굴 크기가 비슷해 독립 가정이 성립하지 않을 수 있다. 이 식은 얼굴 수가 많아질 때 생기는 문제를 설명하는 용도로만 쓴다.

### 2.8 그 밖에 코드에서 확인한 문제

#### 기준 파일을 읽지 못해도 높은 품질 점수가 나올 수 있다

`quality.ref()`는 오류가 발생하면 `None`을 반환한다. 이후 `judge()`는 가족 확인을 건너뛴다.

`family()`를 반드시 거치면 `fam`이 없어 탈락하지만, 품질 점수만 사용하는 다른 경로가 있다면 해당 사진이 노출될 수 있다.

수정안에서는 기준을 읽지 못한 자동 판정 사진의 점수를 20 이하로 제한한다.

#### 오래된 판정 결과가 남을 수 있다

기존 `quality.json`의 `fv=2`를 그대로 두면 새 규칙이 반영되지 않는다. 기준 파일을 교체해도 버전이 같으면 기존 결과를 재사용한다.

수정안에서는 `fv=3`으로 올린다. 이후 기준 파일 자체를 다시 만들 때도 재평가가 필요하다.

#### 이름표 사진과 자동 판정 사진의 출처 구분

```python
tagged = rec.get("by") != "scan"
```

`by`가 빠진 자료도 이름표 사진으로 취급한다. 실제 가족 이름이 있는지 확인하도록 보완한다.

다만 첨부 자료에는 색인을 만드는 코드가 없다. 이름표 출처를 확정하는 필드가 따로 있는지는 확인이 필요하다.

---

## ③ 더 나은 판정 방법

### 3.1 사람별·연도별 중심과 분산

현재 `faces_ref.npz`에 저장된 세 배열로 시작할 수 있다.

| 배열 | 내용 |
|---|---|
| `V` | 길이를 정규화한 얼굴 특징 |
| `P` | 가족 구분 |
| `T` | 촬영 시각 |

사람 \(p\), 연도 \(y\)에 속하는 기준 얼굴을 \(v_1,\ldots,v_n\)이라고 하자.

#### 중심 만들기

\[
\mu_{p,y}=
\frac{\sum_i v_i}{\|\sum_i v_i\|}
\]

새 얼굴 \(x\)와 중심의 유사도는 다음과 같다.

\[
C_{p,y}(x)=x^\top\mu_{p,y}
\]

상위 5개와 비슷하더라도 해당 시기의 기준 전체와 동떨어진 얼굴을 찾는 데 쓸 수 있다.

#### 분산 구하기

각 기준 얼굴이 중심에서 떨어진 정도를 계산한다.

\[
d_i=1-v_i^\top\mu_{p,y}
\]

\[
\bar d=\frac{1}{n}\sum_i d_i
\]

\[
s^2=\frac{1}{n-1}\sum_i(d_i-\bar d)^2
\]

새 얼굴의 거리도 같은 방식으로 구한다.

\[
d(x)=1-x^\top\mu_{p,y}
\]

분산이 큰 시기는 얼굴 변화가 크거나 기준에 다른 사람이 섞였을 가능성이 있다. 분산이 크다는 이유만으로 합격 범위를 넓히면 학생까지 받아들일 수 있다.

**[제안] 중심과 분산은 합격을 쉽게 하는 용도보다 의심스러운 후보를 거르는 용도로 먼저 쓴다.**

기준 얼굴 자체의 거리 분포를 구할 때는 가능하면 자기 자신을 제외한 중심과 비교한다. 자기 자신을 포함하면 기준이 적을수록 실제보다 일관성이 높아 보인다.

#### 판정 순서

1. 촬영 시각에 맞는 사람과 기준을 고른다.
2. 현재 방식으로 상위 5개 평균을 구한다.
3. 같은 사람의 해당 시기 중심과 비교한다.
4. 기준에서 관측한 거리 분포를 크게 벗어나면 보류한다.
5. 다른 가족 및 가족 외 기준과 비교한다.
6. 사진 전체의 가족 수와 얼굴 수를 확인한다.

중심 유사도와 상위 5개 평균은 분포가 다르므로 0.40을 양쪽에 그대로 적용하지 않는다.

연도별 기준이 적으면 해당 연도만으로 분산을 믿기 어렵다. 이때는 현재 촬영 시각 창 안의 가까운 기준을 함께 사용하거나 판정을 보류한다.

128차원 전체 공분산의 역행렬을 구하는 방법은 현재 연도별 최대 40장 조건에 맞지 않는다. 우선 코사인 거리의 분산만 계산하는 편이 적절하다.

### 3.2 아이 얼굴 변화 처리

아이의 경우 연도가 바뀌는 날을 경계로 얼굴이 갑자기 달라지지 않는다.

**[제안] 연도는 기준을 고르게 모으는 단위로 쓰고, 실제 판정은 촬영 시각과의 거리로 결정한다.**

- 현재 아이 ±1.5년, 어른 ±4년 창은 우선 유지한다.
- 창 안에서 촬영 시각과 가까운 시기의 중심을 우선 확인한다.
- 어린 시기와 성장한 시기의 합격선을 시험 결과에 따라 분리한다.
- 같은 아이의 다른 시기와 비슷하다는 이유로 출생일 제한을 풀지 않는다.
- 아이 둘이 서로 바뀌는 경우와 학생이 아이로 들어오는 경우를 따로 집계한다.

### 3.3 학생 등 가족 외 얼굴을 음성 기준으로 사용

가장 먼저 확보할 자료는 이미 사고가 난 사진이다.

학생 얼굴이 `kid1` 또는 `mom`으로 높은 점수를 받았다면 어느 가족 기준과 혼동되는지 확인할 수 있다.

다만 사고 사진을 전부 음성 기준으로 넣으면 그 사진에서 성능이 좋아지는 것은 당연하다. 시험용 사진은 따로 남겨야 한다.

#### 음성 기준 수집 절차

이름표 없는 학교 시간대 사진에서 다음 조건에 맞는 사진을 서버 안에서 후보로 고른다.

- 촬영 시각을 확인할 수 있다.
- 평일 한국 시각 8시 이상 18시 미만이다.
- 얼굴이 여러 개 검출된다.
- 실제 가족 이름표가 없다.
- 얼굴 특징을 뽑기에 충분한 크기다.

이 조건만으로 학생이라고 확정하지 않는다. 평일 낮에도 가족 사진은 있을 수 있다. 특히 교사인 아빠가 학생과 함께 찍힌 사진이 가장 위험하다.

| 단계 | 처리 |
|---|---|
| 자동 수집 | 학교 사진일 가능성이 있는 사진을 별도 후보 목록에 넣음 |
| 가족 보호 | 기존 가족 기준과 가까운 얼굴은 자동 음성 등록에서 제외 |
| 반복 확인 | 다른 촬영일에도 반복해서 나오는 얼굴을 묶어 확인 |
| 어려운 사례 | 가족 점수가 높은 학생 후보는 서버 안에서 확인한 뒤 등록 |
| 시험 분리 | 음성 기준과 시험 자료는 촬영 행사와 가능하면 인물까지 분리 |

**가족 점수가 높은 얼굴을 자동으로 학생 기준에 넣어서는 안 된다.** 그렇게 하면 실제 가족을 음성 기준에 넣고 이후 가족 사진까지 계속 탈락시키게 된다.

반대로 낮은 가족 점수의 얼굴만 모으면 쉬운 사례에 치우친다. 학생 오인 방지에 가장 필요한 자료는 실제로 오인된 학생 얼굴이다. 이 부분만큼은 서버 안에서 확인하는 절차를 두는 편이 안전하다.

학생 이름이나 학번은 필요 없다. 원본 사본을 추가로 만들지 않고 서버 내부의 임시 식별자와 특징만 사용한다. 얼굴 특징도 민감한 자료로 취급하고 접근과 보관 기간을 제한한다. 수집·보관 권한은 별도로 확인해야 한다.

#### 음성 기준과 비교하는 방법

가족 1등의 점수를 \(F_1\), 가족 2등을 \(F_2\), 가족 외 기준 점수를 \(N\)이라고 하자.

기본 조건은 다음과 같다.

\[
F_1\geq\tau_p
\]

\[
F_1-F_2\geq\delta_p
\]

\[
F_1-N\geq\gamma_p
\]

- \(\tau_p\)는 사람별 합격선이다.
- \(\delta_p\)는 다른 가족과 구별하는 데 필요한 차이다.
- \(\gamma_p\)는 가족 외 얼굴과 구별하는 데 필요한 차이다.

최소한 학생 쪽 점수가 더 높으면 자동 판정을 보류한다.

여기서 가족은 상위 5개 평균이고 학생은 전체 중 최댓값이라면 점수를 공정하게 비교하기 어렵다. 학생 쪽에도 반복 얼굴별 중심이나 같은 방식의 유사도 집계를 사용해야 한다.

학생 전체를 한 중심으로 평균 내는 것도 피한다. 서로 다른 사람을 섞어 만든 중심은 특정 학생과 가족의 혼동을 설명하지 못한다.

서버 사양을 고려하면 음성 특징을 작은 묶음으로 나누어 NumPy 행렬 곱을 수행하는 방식부터 시험할 수 있다. 별도 벡터 검색 서버를 먼저 도입할 이유는 없다.

### 3.4 10대 학생과 엄마를 구별할 나이 추정 모델

**판단은 도입 보류다.**

나이 추정은 학생이 엄마로 들어오는 문제에 보조 근거가 될 수 있다. 다만 실제 촬영 당시 엄마의 나이, 얼굴 크기, 자세, 조명에 따라 효과가 달라진다.

| 항목 | 검토 결과 |
|---|---|
| 실행 방식 | OpenCV DNN의 CPU 실행 검토 |
| 모델 이름 | 확인 필요 |
| 모델 다운로드 주소 | 확인 필요 |
| 모델 이용 조건 | 확인 필요 |
| 2vCPU 처리 시간 | 서버 실측 필요 |
| 640px 미리보기에서의 정확도 | 별도 시험 필요 |

첨부 자료에는 나이 모델의 이름과 배포처가 없으므로 특정 모델이나 주소를 기재하지 않는다.

도입한다면 다음 순서가 적절하다.

1. 기존 얼굴 판정에서 가족 후보가 나온 경우에만 실행한다.
2. 얼굴이 충분히 큰 경우만 대상으로 한다.
3. 촬영 당시 예상 연령대와 크게 어긋나면 자동 등록을 보류한다.
4. 나이 추정 결과만으로 가족 이름을 새로 붙이지 않는다.
5. 학생 오탐 감소와 실제 엄마 사진 누락을 함께 측정한다.

아이와 학생의 나이대가 겹치는 시기에는 효과를 기대하기 어렵다. 음성 기준을 먼저 마련하는 편이 낫다.

### 3.5 사진 한 장 안의 가족 얼굴 비율

사진에서 검출한 얼굴 수를 \(f\), 서로 다른 가족 이름 수를 \(k\)라고 한다.

\[
R=\frac{k}{f}
\]

한 학생이 `mom`으로 잘못 판정되고 다른 학생도 `mom`으로 잘못 판정됐다면 가족 수는 한 명이다. 현재 `set()`을 사용하는 방식은 유지한다.

**[제안] 이름표 없는 사진에서 얼굴이 3개 이상이면 가족이 둘 이상이고 전체의 과반이어야 한다.**

| 전체 얼굴 | 가족 이름 수 | 기존 인원 규칙 | 제안 |
|---:|---:|---|---|
| 3 | 1 | 제외 | 제외 |
| 3 | 2 | 통과 | 통과 |
| 4 | 2 | 통과 | 제외 |
| 4 | 3 | 통과 | 통과 |
| 5 | 2 | 통과 | 제외 |
| 5 | 3 | 통과 | 통과 |
| 8 | 4 | 통과 | 제외 |

위 표는 다른 조건을 모두 통과했다고 가정한 인원 규칙만의 비교다.

과반 규칙만으로는 얼굴 셋 중 둘을 잘못 맞춘 사진을 막을 수 없다.

**[제안] 평일 8~18시에는 이름표 없는 얼굴 3개 이상 사진을 자동 등록에서 보류한다.**

학교 사진이 많은 이 집의 상황에 맞춘 보수적인 시작값이다. 실제 가족 행사나 평일 여행 사진도 함께 빠진다. 시험 결과를 보고 완화할 수 있다.

이름표가 있는 가족 단체 사진에는 새 과반 규칙과 평일 단체 사진 보류를 적용하지 않는다.

---

## ④ 학생 오탐률 시험

### 4.1 시험 자료 구성

이름표 사진만으로는 학생 오탐률을 정확히 구할 수 없다. 가족 이름표가 붙었다는 사실은 사진 안의 다른 얼굴이 학생이라는 뜻이 아니다.

특히 아빠 이름표가 붙은 학교 사진에서 아빠 이외의 얼굴을 전부 학생이라고 간주하면 다른 교사나 가족이 섞일 수 있다.

다음처럼 시험 자료를 구성한다.

| 시험군 | 확보 방법 | 측정 대상 |
|---|---|---|
| 가족 단독 | 기준에 사용하지 않은 가족 이름표 사진 | 정답·다른 가족 오인·놓침 |
| 학교 혼합 | 아빠 이름표 학교 사진에서 확인한 학생 얼굴 | 학생 얼굴 오탐 |
| 학생 단체 | 가족이 없음을 확인한 학교 사진 | 사진 단위 오탐 |
| 과거 사고 | 실제 잘못 들어간 사진 중 시험용으로 남긴 것 | 사고 재발 |
| 일반 가족 단체 | 가족 이름표가 있는 여러 사람 사진 | 새 규칙으로 인한 누락 |

시험할 때는 이름표의 이점을 제거해야 한다. `tagged=True`로 시험하면 얼굴 맞추기를 건너뛰므로 실제 자동 판정 성능을 알 수 없다.

기준 생성 전에 시험 사진을 분리한다. 가능하면 같은 날 연속 촬영한 사진도 한쪽에만 넣는다.

### 4.2 측정할 숫자

학생 얼굴 오탐률은 다음과 같다.

\[
\text{학생 얼굴 오탐률}=
\frac{\text{가족 이름이 붙은 학생 얼굴 수}}
{\text{시험한 학생 얼굴 수}}
\]

가족이 없는 학교 사진의 앨범 유입률은 다음과 같다.

\[
\text{학교 사진 유입률}=
\frac{\text{가족 사진으로 통과한 학교 사진 수}}
{\text{가족이 없는 시험 학교 사진 수}}
\]

가족 사진을 놓치는 비율도 같이 계산한다.

\[
\text{가족 누락률}=
\frac{\text{자동 판정을 통과하지 못한 가족 사진 수}}
{\text{시험한 가족 사진 수}}
\]

이번 사고와 가장 가까운 지표는 **가족이 없는 학교 사진의 앨범 유입률**이다.

학생 얼굴 오탐률이 낮더라도 한 장에 얼굴이 많으면 사진 단위 오탐이 발생할 수 있다.

### 4.3 서버 안에서 실행할 시험 스크립트

아래 스크립트는 `album/` 안에 `eval_faces.py`로 두고 실행하는 형태다. ⑤의 수정안을 적용한 뒤 사용한다.

시험 목록은 서버 안에서 `out/eval_faces.jsonl`로 준비한다. 한 줄에 객체 하나를 넣는다.

| 필드 | 내용 |
|---|---|
| `id` | 기존 `index.jsonl`의 사진 식별자 |
| `kind` | `family`, `school`, `mixed` 중 하나 |
| `students` | 확인한 학생 얼굴의 사각형 목록. 각 사각형은 미리보기 기준 `[x,y,w,h]` |
| `truth` | `family` 사진의 실제 가족 코드 목록 |

`school`은 가족이 없는 것을 확인한 사진이다. `mixed`는 가족과 학생이 함께 있는 사진이다. `students`는 두 종류 모두에서 확인한 학생 얼굴만 기록한다.

출생일 설정은 서버 내부의 기존 설정에서 가족 코드와 날짜의 대응표만 `out/eval_born.json`으로 준비한다. 이 스크립트용 파일은 새로 제안하는 형식이며 기존 설정 파일의 경로는 첨부 자료에서 확인할 수 없다.

얼굴 좌표는 검출 순서가 바뀌어도 시험 대상이 달라지지 않도록 사용한다.

```python
#!/usr/bin/env python3
import os
import json
from collections import Counter

import cv2
import numpy as np

import faces as F
import quality as Q

cv2.setNumThreads(1)
out = F.OUT


def read_jsonl(name):
    with open(os.path.join(out, name), encoding="utf-8") as fp:
        return [json.loads(line) for line in fp if line.strip()]


def iou(a, b):
    x, y, w, h = map(float, a[:4])
    X, Y, W, H = map(float, b[:4])
    dx = max(0, min(x + w, X + W) - max(x, X))
    dy = max(0, min(y + h, Y + H) - max(y, Y))
    inter = dx * dy
    return inter / max(w * h + W * H - inter, 1e-9)


def rate(a, b):
    return round(100 * a / b, 4) if b else None


tests = read_jsonl("eval_faces.jsonl")
idx = {r["id"]: r for r in read_jsonl("index.jsonl")}

with open(os.path.join(out, "eval_born.json"), encoding="utf-8") as fp:
    born = json.load(fp)

assert {"kid1", "kid2"} <= {Q.KIDS_KO.get(k, k) for k in born}
assert len({r["id"] for r in tests}) == len(tests)

ref = F.Ref()
rec = F.models()[1]
assert ref.T is not None

c = Counter()

for row in tests:
    r = idx[row["id"]]
    kind = row["kind"]
    assert kind in ("family", "school", "mixed")

    p = os.path.join(out, "thumbs", r["id"] + ".webp")
    img = cv2.imread(p) if os.path.isfile(p) else None
    if img is None:
        c["unreadable"] += 1
        continue

    t = r.get("t")
    if not t:
        c["missing_time"] += 1
        continue

    h, w = img.shape[:2]
    det = Q.det()
    det.setInputSize((w, h))
    _, found = det.detect(img)
    fs = [f for f in (found if found is not None else [])
          if f[2] >= max(16, w * 0.03)]

    available = set(range(len(fs)))
    for box in row.get("students", []):
        c["student_total"] += 1
        if not available:
            c["student_undetected"] += 1
            continue

        j = max(available, key=lambda k: iou(box, fs[k]))
        f = fs[j]
        # [제안] 시험 좌표와 검출 얼굴을 연결하는 기준
        if iou(box, f) < 0.5:
            c["student_undetected"] += 1
            continue

        available.remove(j)
        if f[2] < F.MATCH_MIN_W:
            c["student_small"] += 1
            continue

        c["student_eligible"] += 1
        v = rec.feature(rec.alignCrop(img, f)).flatten()
        v = v.astype(np.float32)
        v /= np.linalg.norm(v) + 1e-9
        who, score = ref.who(v, t)

        if who and score >= F.ALBUM_THR:
            c["student_fp"] += 1
            c["fp_" + who] += 1

    q = Q.judge(
        img, r.get("path") or r.get("name") or "",
        video=False, tagged=False, t=t
    )

    # 실제 이름표를 숨기고 자동 판정으로만 시험한다.
    scan = dict(r, by="scan", who=q.get("fam", []))
    accepted = set(Q.family(scan, q, born) or [])

    if kind == "school":
        c["school_total"] += 1
        if accepted:
            c["school_fp"] += 1
            if q["q"] >= Q.GOOD:
                c["school_good_fp"] += 1

    elif kind == "family":
        truth = set(row["truth"])
        assert truth and truth <= set(F.WHO)
        c["family_total"] += 1

        if not accepted:
            c["family_miss"] += 1
        elif not accepted & truth:
            c["family_wrong_only"] += 1
        else:
            c["family_hit"] += 1

        if accepted - truth:
            c["family_extra_name"] += 1

result = {
    "counts": dict(c),
    "student_fp_pct_all": rate(
        c["student_fp"], c["student_total"]),
    "student_fp_pct_eligible": rate(
        c["student_fp"], c["student_eligible"]),
    "school_photo_fp_pct": rate(
        c["school_fp"], c["school_total"]),
    "school_good_fp_pct": rate(
        c["school_good_fp"], c["school_total"]),
    "family_miss_pct": rate(
        c["family_miss"], c["family_total"]),
    "family_hit_pct": rate(
        c["family_hit"], c["family_total"]),
}
print(json.dumps(result, ensure_ascii=False, indent=2))
```

실행 명령은 다음과 같다.

```bash
cd album
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 eval_faces.py
```

사진이나 식별자를 출력하지 않고 집계값만 출력한다.

`fp_kid1`, `fp_kid2`, `fp_mom`, `fp_dad`는 가족 코드별 오탐 건수다. 해당 코드가 출력되지 않았다면 그 항목의 건수는 0이다.

`student_fp_pct_all`과 `student_fp_pct_eligible`을 따로 보는 이유는 검출 실패나 작은 얼굴 제외만으로 오탐률이 좋아 보이는 현상을 확인하기 위해서다.

시험용 좌표와 검출 결과가 복잡하게 겹치는 단체 사진에서는 사각형 연결이 잘못될 수 있다. `student_undetected`가 많은 경우 해당 시험 자료를 서버 안에서 다시 확인한다.

#### 시험 자료를 기준에서 제외하는 방법

기존 `faces_ref.npz`에는 사용한 사진 ID가 저장되지 않는다. 이미 만들어진 기준에서 시험 자료가 빠졌는지 확인하기 어렵다.

시험 전에는 별도 `ALBUM_ROOT`에 시험용 환경을 구성하고 `models`, `out/thumbs`, `out/index.jsonl`을 읽을 수 있게 한 뒤 다음 코드로 시험용 기준을 생성한다. 운영 기준 파일이 있는 경로에서 실행하면 덮어쓰므로 주의한다.

```python
import os
import json
import faces as F

with open(os.path.join(F.OUT, "eval_faces.jsonl")) as fp:
    held = {json.loads(line)["id"] for line in fp if line.strip()}

C = F.cand()
for w in C:
    C[w] = [r for r in C[w] if r["id"] not in held]

n, used = F.build_ref(C)
assert used.isdisjoint(held)
print(json.dumps({"ref": n, "overlap": len(used & held)}))
```

같은 행사에서 찍은 연속 사진은 위 코드의 ID 비교만으로 분리할 수 없다. 시험 목록을 만들 때 행사 단위로 제외 범위를 정해야 한다.

### 4.4 비교 순서

같은 시험 자료를 다음 순서로 비교한다.

| 시험 | 변경 내용 |
|---|---|
| A | 현재 연도별 기준 코드 |
| B | ⑤의 수정안 |
| C | B에 기준 촬영일 분산 추가 |
| D | C에 사람별·시기별 중심과 분산 추가 |
| E | D에 학생 음성 기준 추가 |
| F | 필요한 경우에만 나이 추정 추가 |

A를 시험할 때는 스크립트의 `F.MATCH_MIN_W`, `F.ALBUM_THR` 대신 당시 `quality.py`의 값인 `24`, `0.40`을 사용한다.

합격선 조정에 사용한 자료와 최종 성능을 보고할 자료는 분리한다.

학생 오탐이 0건이어도 실제 오탐 확률이 0이라는 뜻은 아니다. 독립적인 시험 \(n\)건에서 오탐이 0건이었다면 단측 95% 신뢰상한은 다음과 같다.

\[
1-0.05^{1/n}
\]

같은 날 같은 학생을 연속 촬영한 사진은 독립 시험으로 보기 어렵다. 사진 수와 함께 서로 다른 촬영 행사 수도 기록한다.

---

## ⑤ 바로 적용할 unified diff

### 수정 범위

이번 패치는 시험 자료 없이 적용할 수 있는 보수적인 변경만 포함한다.

- 자동 이름 판정 최소 얼굴 너비를 기존 기준 생성값인 48px로 통일
- 앨범 합격선 0.40을 한 곳에서 관리
- 촬영 시각이 없거나 기준 시각 배열이 없을 때 자동 판정 중단
- 기준 생성 시 작은 두 번째 얼굴이 검출된 사진 제외
- 출생일 30일 유예 제거
- 출생일을 확인하지 못한 자동 판정 아이 제외
- 평일 낮의 자동 판정 단체 사진 보류
- 나머지 자동 판정 단체 사진에 가족 과반 적용
- 기준 파일 오류 시 품질 점수 제한
- 기존 자동 판정 결과의 버전 갱신

사람별 합격선, 중심 거리 제한, 학생 음성 기준은 실제 시험값이 없으므로 패치에 임의의 수치를 넣지 않았다.

아래 diff는 첨부 본문을 기준으로 작성했다. 실제 저장소와 실행 환경을 열 수 없는 조건이므로 `git apply --check`와 서버 실행 시험은 미실시 상태다.

```diff
diff --git a/album/faces.py b/album/faces.py
--- a/album/faces.py
+++ b/album/faces.py
@@ -14,6 +14,8 @@
 MD = os.path.join(ROOT, "models")
 WHO = ["kid1", "kid2", "mom", "dad"]
 THR = 0.363  # SFace 코사인 기준(OpenCV 권장값)
+ALBUM_THR = 0.40
+MATCH_MIN_W = 48
 _det = _rec = None
 
 
@@ -27,7 +29,7 @@
     return _det, _rec
 
 
-def faces(img, minw=40):
+def faces(img, minw=MATCH_MIN_W):
     """BGR 그림 → [(특징 128, 얼굴 너비)]"""
     det, rec = models()
     h, w = img.shape[:2]
@@ -53,14 +55,22 @@
         self.T = z["T"] if "T" in z.files else None
 
     def who(self, v, t=None):
-        """한 얼굴 → (사람, 점수) 또는 (None, 점수). 사람마다 가장 닮은 기준 5개 평균.
-        t(유닉스 초)를 주면 그 무렵 기준만 비교한다(아이 ±1.5년, 어른 ±4년)."""
+        """촬영 시각과 기준 시각을 모두 확인할 수 있을 때만 판정한다."""
+        if self.T is None or not len(self.V):
+            return None, -1.0
+        try:
+            t = float(t)
+        except (TypeError, ValueError, OverflowError):
+            return None, -1.0
+        if not np.isfinite(t) or t <= 0:
+            return None, -1.0
         sims = self.V @ v
         best, bs, second = None, -1, -1
         for i, w in enumerate(WHO):
             m = self.P == i
-            if t and self.T is not None:
-                win = (1.5 if i < 2 else 4) * 365 * 86400
-                m = m & (np.abs(self.T - t) <= win)
+            win = (1.5 if i < 2 else 4) * 365 * 86400
+            m = m & (np.abs(self.T - t) <= win)
             s = sims[m]
             if len(s) < 3:
                 continue
@@ -78,7 +88,7 @@
         out = {}
         for v, _ in faces(img):
             w, s = self.who(v, t)
-            if w:
+            if w and s >= ALBUM_THR:
                 out[w] = max(out.get(w, 0), s)
         return out
 
@@ -88,7 +98,8 @@
     recs = [json.loads(l) for l in open(os.path.join(OUT, "index.jsonl"))]
     by = {w: [] for w in WHO}
     for r in recs:
-        if len(r["who"]) == 1 and not r["video"] and not r.get("thumb_err") and r.get("by") != "scan":  # 기준은 구글 이름표 사진만
+        if (len(r.get("who") or []) == 1 and r["who"][0] in by and r.get("t")
+                and not r["video"] and not r.get("thumb_err") and r.get("by") != "scan"):
             by[r["who"][0]].append(r)
     for w in by:
         by[w].sort(key=lambda r: -r["t"])
@@ -102,6 +113,7 @@
 def build_ref(C, per=PER_YEAR):
     """연도마다 per장까지(한 해에 몰리지 않게) — 아이는 해마다 얼굴이 달라서."""
     import datetime, collections
+    kst = datetime.timezone(datetime.timedelta(hours=9))
     V, P, T, n, used = [], [], [], {}, set()
     for i, w in enumerate(WHO):
         k = 0
@@ -109,14 +121,14 @@
         for r in C[w]:
-            y = datetime.datetime.fromtimestamp(r["t"]).year
+            y = datetime.datetime.fromtimestamp(r["t"], kst).year
             if yk[y] >= per:
                 continue
             img = cv2.imread(os.path.join(OUT, "thumbs", r["id"] + ".webp"))
             if img is None:
                 continue
-            fs = faces(img, minw=48)
-            if len(fs) != 1:
+            fs = faces(img, minw=max(16, img.shape[1] * 0.03))
+            if len(fs) != 1 or fs[0][1] < MATCH_MIN_W:
                 continue
             V.append(fs[0][0]); P.append(i); T.append(r["t"]); k += 1; yk[y] += 1; used.add(r["id"])
         n[w] = k
     np.savez(os.path.join(OUT, "faces_ref.npz"), V=np.array(V), P=np.array(P), T=np.array(T))
diff --git a/album/quality.py b/album/quality.py
--- a/album/quality.py
+++ b/album/quality.py
@@ -15,6 +15,7 @@
 import numpy as np, cv2
 
 ROOT = os.environ.get("ALBUM_ROOT", "/srv/album")
+FV = 3
 GOOD = 45
 SHOT = re.compile(r"스크린샷|screenshot|screen ?shot|캡처|screen_|KakaoTalk_Photo_.*캡", re.I)
 _det = None
@@ -22,13 +23,13 @@
 
 
 def ref():
-    """가족 얼굴 기준(faces.py, out/faces_ref.npz). 없으면 None — 그때는 얼굴 유무만 본다."""
+    """가족 얼굴 기준을 읽지 못하면 자동 판정을 보류한다."""
     global _ref
     if _ref is False:
         try:
             sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
             import faces as F
-            _ref = (F.Ref(), F.models()[1])
+            _ref = (F.Ref(), F.models()[1], F.MATCH_MIN_W, F.ALBUM_THR)
         except Exception:
             _ref = None
     return _ref
@@ -70,20 +71,22 @@
         if cut:
             q = min(q - 20, 40)  # 얼굴 잘린 컷은 고르지 않는다
         R = None if tagged else ref()
-        if R:  # 가족 12/19: 첫째·둘째·아내·가족 얼굴이 나온 사진만
+        if not tagged and R is None:
+            r.update(fam=[], why="가족 기준 없음")
+            q = min(q, 20)
+        elif R:
             fam = set()
             for f in fs:
-                if f[2] < 24:
+                if f[2] < R[2]:
                     continue
                 v = R[1].feature(R[1].alignCrop(img, f)).flatten().astype(np.float32)
                 who, sc = R[0].who(v / (np.linalg.norm(v) + 1e-9), t)  # 그 무렵(나이) 기준 얼굴만
-                if who and sc >= 0.40:  # 앨범 고르기는 얼굴 맞추기 기본선(0.363)보다 엄하게 — 다른 집 아이를 넣지 않게
+                if who and sc >= R[3]:
                     fam.add(who)
             r["fam"] = sorted(fam)
-            r["fv"] = 2  # 12/19 연도별 기준으로 맞춤
+            r["fv"] = FV
             if not fam:
                 q = min(q, 20)
                 r["why"] = "가족 얼굴 아님"
         r.update(fw=round(ratio * 100), cut=int(cut), sh=round(sh), fx=round((x + fw / 2) / w * 100), fy=round((y + fh / 2) / h * 100))
         if r["why"]:
             pass
@@ -109,9 +112,9 @@
     n = 0
     for rec in recs:
         i = rec["id"]
-        tagged = rec.get("by") != "scan"  # 구글이 가족 이름을 붙인 사진은 얼굴이 보이면 가족으로 믿는다(640px 미리보기 얼굴 맞추기는 작은 얼굴에 약함)
-        if i in Q and not (tagged and Q[i].get("why") == "가족 얼굴 아님") \
-                and not (not tagged and Q[i].get("fv") != 2 and Q[i].get("f", 0) > 0):  # 연도별 기준 전 점수는 다시(12/19)
+        tagged = is_tagged(rec)
+        if i in Q and not (tagged and Q[i].get("why") in ("가족 얼굴 아님", "가족 기준 없음")) \
+                and not (not tagged and Q[i].get("fv") != FV and Q[i].get("f", 0) > 0):
             continue
         tp = os.path.join(out, "thumbs", i + ".webp")
         img = cv2.imread(tp) if os.path.exists(tp) else None
@@ -130,6 +133,12 @@
 
 
 KIDS_KO = {"첫째": "kid1", "둘째": "kid2"}
+FAMILY = {"kid1", "kid2", "mom", "dad"}
+
+
+def is_tagged(rec):
+    names = set(rec.get("who") or [])
+    return rec.get("by") != "scan" and bool(names & FAMILY)
 
 
 def family(rec, q, born=None):
@@ -139,31 +148,47 @@
     - 아이는 태어나기 전 사진에 나올 수 없다(2014년 학생 얼굴이 '첫째'로 맞춰진 일, 12/19).
     - 어른 한 명(엄마 또는 아빠)만 있고 얼굴이 3개 이상이면 학교·직장 단체 사진으로 보고 뺀다.
       평일 낮(8~18시) 어른 한 명 + 다른 얼굴 하나도 뺀다(가족은 교사 — 학생 사진 금지).
-    - 밤 훑기 사진에 얼굴이 3개 이상인데 가족이 하나만 맞으면 뺀다."""
+    - 밤 훑기 단체 사진은 평일 낮에는 보류하고 그 밖에는 가족 과반을 요구한다."""
     import datetime
     if not q or q.get("why") == "스크린샷":
         return None
-    scan = rec.get("by") == "scan"
-    who = set(rec.get("who") or [])
+    scan = not is_tagged(rec)
+    who = set(rec.get("who") or []) & FAMILY
     if scan:
+        if q.get("fv") != FV:
+            return None
         who &= set(q.get("fam") or [])
-    t = rec.get("t") or 0
+    kst = datetime.timezone(datetime.timedelta(hours=9))
+    try:
+        t = float(rec.get("t") or 0)
+        d0 = datetime.datetime.fromtimestamp(t, kst) if t > 0 else None
+    except (TypeError, ValueError, OverflowError, OSError):
+        d0 = None
+    if scan and d0 is None:
+        return None
+    dates = {}
     for k, d in (born or {}).items():
         k = KIDS_KO.get(k, k)
+        if k not in ("kid1", "kid2"):
+            continue
         try:
-            b0 = datetime.datetime.fromisoformat(str(d)[:10]).timestamp() - 30 * 86400
+            dates[k] = datetime.date.fromisoformat(str(d)[:10])
         except ValueError:
             continue
-        if k in who and t < b0:
+    for k in who & {"kid1", "kid2"}:
+        if k not in dates:
+            if scan:
+                who.discard(k)
+        elif d0 is not None and d0.date() < dates[k]:
             who.discard(k)
     if not who:
         return None
     f = q.get("f", 0)
+    if scan and (f < 1 or len(who) > f):
+        return None
+    school = d0 is not None and d0.weekday() < 5 and 8 <= d0.hour < 18
     adult1 = len(who) == 1 and who <= {"mom", "dad"}
     if adult1 and f >= 3:
         return None
-    if adult1 and f == 2:
-        d = datetime.datetime.fromtimestamp(t, datetime.timezone(datetime.timedelta(hours=9)))
-        if d.weekday() < 5 and 8 <= d.hour < 18:
-            return None
-    if scan and f >= 3 and len(who) < 2:
+    if adult1 and f == 2 and school:
+        return None
+    if scan and f >= 3 and (school or len(who) < 2 or 2 * len(who) <= f):
         return None
     return sorted(who)
 
```

### 적용 전 확인 사항

위 diff의 각 변경 내용은 원문에 맞춰 작성했지만, 실제 패치 적용을 검증하지 못했다. 특히 위 본문의 일부 hunk 줄 수 표기는 아래와 같이 바로잡아야 한다. **패치로 저장할 때는 아래 정정값을 사용한다.**

| 파일 | 위 hunk 머리 | 정정 |
|---|---|---|
| `faces.py` | `@@ -53,14 +55,22 @@` | `@@ -53,14 +55,19 @@` |
| `faces.py` | `@@ -109,14 +121,14 @@` | `@@ -109,13 +121,13 @@` |
| `quality.py` | `@@ -70,20 +71,22 @@` | `@@ -70,20 +71,23 @@` |
| `quality.py` | `@@ -139,31 +148,47 @@` | `@@ -139,32 +148,50 @@` |

줄 수 재계산을 지원하는 Git에서는 다음처럼 먼저 검사할 수 있다.

```bash
git apply --recount --check album-faces.patch
git apply --recount album-faces.patch
python3 -m py_compile album/faces.py album/quality.py
```

### 적용 후 주의할 점

#### 1. 밤 훑기 호출부

`Ref.people()`과 `Ref.who()`에 촬영 시각을 전달하지 않는 호출부가 있으면 이제 자동으로 가족 이름을 반환하지 않는다.

밤 훑기 코드가 첨부되지 않았으므로 다음 형태로 호출하는지 확인해야 한다.

```python
people = ref.people(img, t=rec.get("t"))
```

#### 2. 출생일 전달

자동 판정 사진의 아이 이름을 살리려면 최종 선택 시 기존 출생일 설정을 전달해야 한다.

```python
names = family(rec, q, born=born)
```

기존에 `family(rec, q)`로 호출하는 경로가 있다면 아이만 나온 자동 판정 사진이 빠진다.

#### 3. 기준과 품질 점수 재생성

기준 생성 조건이 달라졌으므로 기존 기준과 품질 파일을 별도로 보관한 뒤 기준부터 다시 만든다.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 album/faces.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 album/quality.py
```

두 작업은 동시에 실행하지 않는다.

기존 `quality.json` 중 얼굴이 검출된 자동 판정 사진은 `fv=3`으로 다시 계산한다. 기준을 읽지 못한 사진에는 버전을 기록하지 않아 다음 실행에서 재시도한다.

#### 4. 모든 노출 경로의 최종 판정

이번 패치의 출생일, 학교 시간대, 가족 과반 규칙은 `family()`에서 적용된다.

`q >= GOOD`만 확인하는 경로가 있다면 새 규칙을 우회할 수 있다. 앨범, 영상, 위젯, 여행 목록에서 실제로 `family()`를 호출하는지는 첨부된 두 파일만으로 확인할 수 없다.

또한 `quality.py`를 다시 실행해도 기존 `index.jsonl`의 잘못된 이름 자체를 삭제하지는 않는다. 기존 색인을 수정하거나 사진을 지우는 작업은 이번 패치에 포함하지 않았다.

---

## 최종 판단

이번 사고에는 단순한 임계값 인상보다 **작은 얼굴 판정 제한, 출생일과 촬영 시각의 강제 확인, 학교 단체 사진 보류**를 먼저 적용하는 편이 낫다.

그다음 할 일은 학생 오탐 시험군을 만드는 것이다. 학생을 엄마로 받아들이는 점수와 실제 엄마를 받아들이는 점수가 얼마나 겹치는지 확인해야 합격선을 정할 수 있다.

최종적으로는 사람별·시기별 중심과 학생 음성 기준을 함께 사용한다. 나이 추정 모델은 그 뒤에도 학생 오인이 남을 때 검토한다.

현재 자료만으로는 학생 오탐이 얼마나 줄어들지 숫자로 주장할 수 없다. 판단 기준은 기존 사고의 재발 여부와 별도로 남겨 둔 학교 사진의 실제 앨범 유입률이다.
