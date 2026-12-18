# film-kit — 사진 슬라이드 영상 부품 두 개 (계정 B, 2026-12-18)

가족 앨범 추억 영상 렌더러에 끼우는 **일반 부품**이다. 가족 사진·이름·장소는 이 폴더에 없고, 시험은 numpy로 만든 가짜 그림과 합성음으로만 했다.
필요한 것: Python 3 + numpy + Pillow + ffmpeg(librosa·scipy 필요 없음).

| 파일 | 하는 일 |
|---|---|
| `beats.py` | 음악 → 템포·박·마디 첫 박·큰 구간 경계·절정(JSON). `cut_plan()` = 장면마다 시작·길이를 박자에 맞춤 |
| `kenburns_fast.py` | 사진 → 켄 번스 프레임(떨림 없이 빠르게). `scene_frames()` 한 장면, `render_film()` 여러 프로세스 + ffmpeg xfade로 한 편 |
| `test_beats.py` | 합성 클릭·템포가 바뀌는 곡·조용-셈-조용 곡으로 박 찾기 점검 |
| `bench_kb.py` | 속도·화질(SSIM)·떨림 비교(2vCPU = `taskset -c 0,1`) |
| `report.md` | 시험 결과 표와 추천 |

## 1. 기존 렌더러에 끼우기

지금 렌더러: 장면 목록 `[(그림 경로, 길이, 자막)]`, 전환 1초 smoothstep, 프레임을 raw RGB로 ffmpeg(libx264 crf19 30fps)에 넘김.

### 1-1. 장면 길이를 음악 박자에 맞추기 (beats.py)
```python
from beats import analyze, cut_plan
bj = analyze('music/bgm.mp3')            # 3분 곡 약 3초(2vCPU). 결과는 곡마다 한 번 json으로 저장해 두면 됨
plan = cut_plan(bj, n_shots=len(scenes))  # [{'start','dur','special'}, ...]
# 특별한 사진(가장 아끼는 한 장)을 절정 칸에 놓기
sp = next((i for i, p in enumerate(plan) if p['special']), None)
if sp is not None and best_idx is not None:
    scenes.insert(sp, scenes.pop(best_idx))
scenes = [(img, p['dur'] + 1.0, cap) if i < len(plan) - 1 else (img, p['dur'], cap)   # +1.0 = 다음 장면과 겹치는 전환 1초
          for i, ((img, _, cap), p) in enumerate(zip(scenes, plan))]
```
- 장면 바뀜(=다음 장면이 나타나기 시작하는 순간)이 마디 첫 박(없으면 박)에 떨어진다. 전환을 박 '위에서 끝나게' 하려면 `p['start'] - 1.0`부터 섞기 시작하도록 위 +1.0을 앞 장면에 붙이면 된다(위 코드가 그렇게 함).
- 길이 범위: `base=3.6, minlen=2.6, maxlen=5.2, intro=3.2, outro=6.5`(요청값 그대로). 마디 첫 박을 얼마나 더 좋아할지 `bar_bonus`(기본 0.35 — 100BPM이면 4.8초 두 마디를 고름, 0.2로 낮추면 3.6초에 더 가까운 박).
- 곡이 영상보다 짧으면 `-stream_loop`처럼 곡을 이어 붙인 박으로 계산한다(곡 시작 자리도 경계).
- 음악 처리(-stream_loop, afade, loudnorm I=-16)는 지금 그대로 두면 된다. 영상 0초 = 곡 0초여야 박이 맞는다(앞에 무음을 넣으면 그만큼 `start`를 민다).

### 1-2. 켄 번스 프레임을 빠르고 떨림 없게 (kenburns_fast.py)
**가장 작은 변경(추천 1단계)** — 지금 프레임 만드는 줄만 바꾼다:
```python
from kenburns_fast import scene_frames
for frame in scene_frames(Image.open(path), dur, fps=30, z0=1.0, z1=1.12, c0=(0.45, 0.5), c1=(0.55, 0.47)):
    ... # 지금처럼 따뜻한 색·비네팅·자막 그늘을 얹고 smoothstep 전환 후 ffmpeg stdin에 frame.tobytes()
```
- 장면마다 그림을 **한 번만** '가장 크게 확대될 때 출력의 1.3배'로 미리 줄이고, 프레임마다 `Image.resize(box=소수 좌표)`로 자르기+줄이기를 한 번에 한다. 정수 `crop()` 뒤 `resize()`는 천천히 움직일 때 1px씩 덜덜 떤다(표 참고).
- 따뜻한 색·비네팅은 프레임마다 numpy로 하면 느리다 → 1-3처럼 ffmpeg 필터(`post_vf`)로 옮기면 공짜에 가깝다. 비네팅 마스크를 numpy로 한다면 장면 밖에서 한 번 만들어 곱하기만.

**2단계(4코어 이상일 때만)** — 장면을 프로세스로 나눠 만들고 전환·인코딩은 ffmpeg가 한 번에. 2vCPU에서는 중간 파일을 두 번 인코딩해 오히려 느렸다(report.md: 184초 대 134초):
```python
from kenburns_fast import render_film
scenes = [(path, dur_with_xfade, dict(z0=1.0, z1=1.12, c0=(.45,.5), c1=(.55,.47))), ...]
render_film(scenes, 'out.mp4', xfade=1.0, workers=2, crf=19, audio='music/bgm.mp3',
            post_vf="colorbalance=rs=.04:gs=.01:bs=-.04,vignette=PI/5")   # 따뜻한 색·비네팅
```
- 자막은 ① 장면 프레임에 PIL로 그려 넣거나(그 장면 프로세스 안에서 — `scene_frames` 결과에 그리면 됨), ② `post_vf`에 `drawtext`/`subtitles=`(ASS 파일)로. 아래 그늘은 `drawbox=y=ih*0.78:h=ih*0.22:color=black@0.35:t=fill`처럼.
- xfade 전환은 `fade`(직선)다. smoothstep이 꼭 필요하면 `transition=custom:expr='A*(P*P*(3-2*P))+B*(1-P*P*(3-2*P))'`(조금 느려짐).
- 중간 파일은 무손실(x264 qp0 ultrafast, yuv444p)이라 화질 손실 없음. 1분에 임시 공간 약 0.5~1GB(끝나면 지움 — `tmpdir`를 정해 주고 지우기).
- RAM: 프로세스마다 그림 한 장(미리 줄인 것)과 프레임 1장 — 2GB 서버에서 workers=2 넉넉.

## 2. 시험 다시 돌리기
```
python3 test_beats.py
taskset -c 0,1 python3 bench_kb.py
```
