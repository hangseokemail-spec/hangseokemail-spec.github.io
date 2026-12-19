# film2 — 가족 추억 영상 2판 엔진 (계정 B, 2026-12-19)

사진과 동영상을 섞어서 곡 박자에 맞춰 자르고, 말소리를 알아채 음악을 내리는 편집 엔진이다. 성장 앨범 프로젝트의 「가족 사진으로 추억 영상 만들기」에 끼워 쓴다.
**시험은 모두 가짜 자료로 했다**(`film2/fake.py` — 색 그림, 동그라미 가짜 얼굴, 합성 말소리, 합성 곡). 실제 가족 사진·영상·이름·장소는 이 폴더에 없다. 이름은 '첫째·둘째'만 쓴다.

필요한 것: Python 3.12, numpy, Pillow, opencv-python-headless==4.10(분석에서 위상 상관·라플라시안·YuNet에 씀), ffmpeg 6.x(zscale이 있으면 HDR 톤맵), 한국어 글꼴(`fonts-noto-cjk`). librosa·scipy는 쓰지 않는다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `film2/analyze.py` | 영상 하나 → JSON. 길이·회전·세로 여부·HDR, 0.5초 칸마다 움직임·흔들림·선명도·장면 바뀜, 얼굴 수(YuNet 모델을 주면), 소리 구간(사람 소리·큰 현장음·조용함), 쓸 만한 구간 후보(2~8초)와 점수 |
| `film2/music.py` | 곡 → 구간(도입·벌스·후렴·브리지·끝). 영상 길이에 맞춰 마디 경계에서 다시 엮음(한 박 크로스페이드). `music_log.json`에 편마다 쓴 구간을 남김 |
| `film2/plan.py` | 편집 계획. 재료 범위 넓히기, 콜드 오픈, 박자 컷, 몽타주, 분할 화면, 전환 고르기, 반복 점수, 소리 처리 표시, 최소 기준 확인 |
| `film2/grammar.json` | 편집 문법 숫자(길이·전환 비중·연속 제한·반복 가중치·소리 dB). **아스트라 답이 오면 이 파일만 바꾼다** |
| `film2/render.py` | 계획 → mp4. 장면마다 조각을 만들어 concat(복사)로 잇고, 소리는 numpy로 섞은 뒤 loudnorm. 접촉 시트·소리 그래프도 만듦 |
| `film2/film.py` | 한 편 전체(범위 → 분석 → 곡·테마 고르기 → 곡 엮기 → 계획 → 렌더) |
| `film2/short.py` | '오늘의 한 장' 아래 칸에 넣을 20~40초 판. 원음 판과 음악만 있는 판(소리 없이 자동재생하는 경우)을 함께 만듦 |
| `film2/fake.py` | 가짜 재료: 사진 40장(세로 16), 영상 10개(말소리 4·웃음 1·조용 3·큰 현장음 2, 세로 6, 60fps 2, HEVC+HLG 1, 흔들림 1), 합성 곡 2개 |
| `film2/beats.py` | 1판 film-kit의 박 찾기(그대로 복사). beats.json 형식이 같다 |
| `run_demo.py` | 가짜 자료로 끝까지 돌린다. 본편 2편, 곡 재사용 계획, 짧은 판, 재료가 모자란 편 |
| `demo/` | 시험 결과: 편마다 `plan.json`·`report.json`·`contact.png`(4초마다 한 장, 짧은 판은 2초)·`sound.png`, `music_log.json`, `demo_summary.json` |

## 쓰는 법

```bash
python3 -m film2.analyze clip.mov --yunet face_detection_yunet_2023mar.onnx > clip.json   # 영상 하나 분석
python3 -m film2.music song.mp3 --need 150 --film F7 --log music_log.json --out arr.wav > arr.json
python3 -m film2.plan items.json arr.json --theme quiet_diary > plan.json
python3 -m film2.render plan.json arr.wav out.mp4
python3 -m film2.short items.json --songs a.mp3 b.mp3 --out out/S3 --id S3 --log music_log.json
taskset -c 0,1 python3 run_demo.py /tmp/film2_demo demo        # 가짜 자료로 전체 시험(2vCPU 흉내)
```
```python
from film2.film import make_film
rep = make_film(pool, anchor='2024-04-12T10:00:00', songs=[...], out_dir='out/F7', film_id='F7',
                log='music_log.json', cache_dir='cache/analysis', yunet='models/yunet.onnx')
```

## JSON 형식

**재료 하나(items)**: `{"id","path","kind":"photo"|"video","t":"YYYY-MM-DDTHH:MM:SS","who":"첫째"|"둘째"|"첫째·둘째"|"가족","portrait":bool,"score":0~1}`. 영상은 `analysis`(analyze.py 결과)나 `segments`를 함께 둔다. 사진의 `score`는 앨범의 '좋은 사진' 점수를 그대로 쓰면 된다.

**analyze.py 결과**
```
{path, duration, width, height, rotation, portrait, fps, codec, transfer, hdr, has_audio,
 motion_mean, shake_mean, faces_max(모델 없으면 null),
 sound: {human_ratio, loud_ratio, quiet_ratio, noise_floor_db, human:[[s,e]..], loud:[[s,e]..]},
 block_s: 0.5, blocks: {motion, shake, sharp, cut, human, loud, quiet}   (--full일 때만 출력),
 segments: [{start, end, score, motion, shake, faces, human_ratio, loud_ratio, sound: voice|loud|quiet|ambient}]}
```
- 사람 소리는 10ms마다 판단한다. 조건 네 가지를 모두 봐야 사람 소리로 친다. ① 바닥 소음보다 10dB 이상 크다 ② 300~3400Hz 대역이 전체의 0.55 이상이다 ③ 영교차율이 0.02~0.30이다 ④ 자기상관으로 본 유성음 정도가 0.35 이상이거나, 스펙트럼 평탄도가 0.08 미만이다(웃음). 그런 다음 0.3초 중앙값으로 다듬고, 말 사이에 0.4초 이하로 쉰 곳은 이어진 말로 메운다.
- 구간 점수는 움직임(0.035 근처가 가장 좋음), 흔들림이 적은 정도, 선명도, 얼굴, 사람 소리를 더하고, 장면 바뀜을 걸치거나 말 한가운데서 자르면 깎는다.

**music.prepare 결과**(= plan의 박자 입력): `{timeline:[{section,label,energy,src_start,src_end,out_start,out_end}], beats, downbeats, tempo, duration, sections_out:[{start,end,label,energy}], song, song_id, reused_song, sections_src, sequence, start_section}`. 1판 `beats.py` 결과(`beats·downbeats·sections·climax·duration`)를 그대로 넣어도 된다. 그때는 절정을 후렴으로, 처음과 끝을 도입·끝으로 친다.

**music_log.json**: `{"films":[{"film","song"(sha1 앞 12자),"song_name","sections_used":[구간 번호…],"start","at","theme"}]}`

**plan.json**(맨 위에 컨셉 한 문장)
```
{concept, film, theme, title, grade(ffmpeg 색 필터), font, letterbox, grammar(버전), seed, short, song:{name,id,reused,sequence,start_section,start_s},
 music_offset(콜드 오픈 길이), duration, scope(day|week|month|season), ok, reason,
 stats:{scenes, photo_share, layouts, transitions, rep_mean, rep_max, max_same_transition_run},
 material:{scope, tried:[{scope,items,units}]},
 scenes:[{i, kind:photo|video, layout:full|blur|split2|split3, src:[경로], ids, t0, t1, dur, section,
          transition:{type:cut|match|flash|zoom|ramp|burn|dissolve, d},
          kb:{z0,z1,c0,c1}, move:zin|zout|pan_l|pan_r|rise (사진),
          ss:[원본 시작 초], hdr, ramp:{slow_from,factor}|null (영상),
          sound:{mode:music|voice|ambient|loud|quiet, orig_db, music_db(null=음악 끔)}, caption, rep, montage, cold_open}]}
```
재료가 모자라면 `{"ok":false,"reason":"재료 부족: …","tried":[…]}`만 남기고 그 편은 만들지 않는다.

## 편집 규칙(grammar.json 기본값, 아스트라 답 전 출발점)

- **최소 기준**: 한 편에 장면 24개 이상, 90초 이상이어야 한다. 재료가 모자라면 범위를 하루 → 그 주 → 그 달 → 같은 계절 다른 해 순서로 넓힌다. 그래도 모자라면 만들지 않고 이유를 남긴다(시험 `F_none`). 짧은 판은 10장면, 20초가 기준이다.
- **콜드 오픈**: 사람 소리가 가장 많은 영상 구간(3~7초)을 원음으로 먼저 보여 준다. 음악은 그 뒤 첫 박에서 0.4초 동안 커지며 들어오고, 첫 장면은 플래시로 연다.
- **길이**: 사진은 구간마다 마디 수를 따로 정한다(도입 1.5~2마디, 벌스 1~2, 후렴 0.5~1, 브리지 1.5~2, 끝 2~3). 영상은 2~6초, 말소리가 있으면 8초까지 쓴다. 장면은 마디 첫 박(짧으면 박)에서 바뀐다. 테마의 `pace`가 마디 길이를 늘이거나 줄인다. 남은 시간을 남은 재료 수로 나눈 '알맞은 길이'에 가까울수록 점수를 더 준다(재료 압박).
- **몽타주**: 후렴에서 55% 확률로 사진 4~8장을 1~2박씩 빠르게 넘긴다. 한 번 나오면 다음 6장면 동안은 다시 안 나온다.
- **전환**: 하드컷이 62%로 기본이다. 매치컷 8, 줌 펀치 8, 화이트 플래시 7, 디졸브 5, 스피드 램프 6(영상만), 필름 번 4를 섞는다. 구간과 테마에 따라 이 비중이 달라진다. 하드컷은 4번까지 이어질 수 있고, 다른 전환은 2번 연속 금지다. 직전 5장면 안에 나온 특수 전환은 덜 고른다. 브리지와 끝 구간의 첫 장면은 디졸브로 바꾼다.
- **배치**: 세로 사진은 2분할(0.45)·3분할(0.2)·흐린 배경(0.35)으로 놓는다. 세로 영상은 흐린 배경이나 세로 영상 둘 나란히 놓는다. 가로 사진이 많이 남으면 가로 2분할도 쓴다. 켄 번스 움직임은 5가지(줌 인·줌 아웃·왼쪽·오른쪽·위로)이고, 직전 사진과 같은 움직임은 고르지 않는다.
- **반복 점수 `rep`**: 직전 5장면과 비교해 종류·배치·특수 전환·길이(±12%)·움직임이 같을 때마다 점수를 더한다. 가까운 장면일수록 무겁게 친다. 장면 점수에서 0.45×rep을 빼서 덜 뻔한 쪽을 고른다. 사진 대 영상 비율은 0.6:0.4를 목표로 하고, 벗어나면 보정 점수를 준다(테마 `video_boost`로 영상 쪽을 늘릴 수 있다).
- **컨셉**: 테마 5개가 있다(`warm_film` 필름 한 롤, `pop_energy` 통통 튀는 날, `quiet_diary` 조용한 일기장, `documentary` 우리 집 다큐, `cinema` 작은 영화). 테마마다 컨셉 문장, 색 필터, 글꼴, 전환 비중, 속도, 레터박스가 다르다. `film.choose_theme`은 직전 4편이 쓴 테마를 피한다.
- **곡**: `film.choose_song`은 아직 쓰지 않은 곡을 먼저 고른다. 곡이 모자라 다시 써야 하면 `music.arrange`가 정한다. 예전 편이 시작한 구간과 덜 쓴 구간을 피해서 시작하고, 같은 구간을 연속으로 두지 않고, 같은 라벨이 3번 이어지지 않게 하고, 끝 구간은 맨 끝에만 둔다. 이 판단의 근거는 `music_log.json`이다.

## 소리

- 말소리 구간(구간 human_ratio 0.35 이상)은 원음을 0dB 그대로 둔다. 사람 소리가 60% 이상이면 음악을 끄고, 그보다 적으면 음악을 -18dB로 내린다.
- 사람 소리가 거의 없으면 원음을 줄이고 음악을 깐다. 현장음은 -20dB, 큰 소리는 -14dB, 조용한 구간은 -30dB다. 스피드 램프 장면은 원음을 넣지 않는다.
- 음악 크기는 100Hz 곡선으로 그리고 400ms 이동 평균으로 바꾼다(그래서 300~500ms 페이드가 된다). 원음 조각은 말이면 150ms, 그 밖에는 300ms 동안 페이드한다. 끝은 곡을 4초 동안 줄인 뒤 loudnorm으로 I=-16, TP=-1.5에 맞춘다.
- sidechaincompress는 쓰지 않았다. 말소리 구간을 이미 알고 있어서 볼륨 자동화가 더 예측 가능하기 때문이다. 섞을 때 엇박 페이드를 늘리고 싶으면 `grammar.sound.duck_fade_ms`만 바꾸면 된다.

## 시험 결과(가짜 자료, `taskset -c 0,1` = 2vCPU 흉내, 이 상자 Python 3.13 / ffmpeg 6.1.1)

| 편 | 테마·곡 | 길이 | 장면 | 사진 비율 | 전환(하드컷/특수) | 반복 점수 평균·최대 | 렌더(2코어) | ffmpeg 최대 메모리 |
|---|---|---|---|---|---|---|---|---|
| F1 | warm_film · song_a.mp3 | 160.6초 | 47 | 0.72 | 32/15 | 1.944·5.28 | 462.7초 | 508.8MB |
| F2 | pop_energy · song_b.mp3 | 160.6초 | 65 | 0.78 | 45/20 | 2.578·5.142 | 200.2초 | 508.8MB |
| S1 | documentary · song_a.mp3 (다시 씀, 구간 1부터) | 34.0초 | 19 | 0.74 | 15/4 | 1.413·2.964 | 47.1초 | 508.7MB |
| F_none | — | — | — | — | — | — | 만들지 않음(재료 부족, 이유 JSON) | — |

- 같은 전환이 가장 길게 이어진 것: 하드컷 4번(규칙 상한). 특수 전환이 2번 연속된 곳은 없다. 1차 시험(움직임 종류·가로 2분할 넣기 전) F2의 반복 점수 평균은 3.25였고, 고친 뒤 2.58로 내려갔다.
- 렌더 시간 차이: F1(warm_film)은 필름 번·노이즈 필터, 디졸브용 앞 프레임 얹기, 1080p 사진 장면이 많아서 F2(pop_energy, 짧은 장면이 많고 빠른 필터)보다 2배 걸렸다.

- 소리 판정은 가짜 영상 10개 모두 클립 단위로 맞았다(말소리·웃음 5개는 human 0.63~0.77, 조용 3개는 quiet 1.0, 큰 현장음 2개는 loud 0.37·0.48). 구간 라벨은 v03(큰 소리 덩어리가 띄엄띄엄 있음)의 8초 구간 하나만 'ambient'로 나왔다. 다른 구간은 모두 정답과 같았다.
- `sound.png`에서 말소리 구간(빨강) 동안 음악 곡선(파랑)이 끝까지 내려가거나 -18dB로 내려가는 것을 확인했다.
- 곡 재사용: F1이 곡 A를 구간 0부터 썼다. 세 번째 편에 곡 A를 다시 쓰면 구간 2(36.9초)부터 시작했고, 끝 구간은 맨 끝에만 놓였다(`demo_summary.json` `reuse_check`).

## 메모리·시간 (2vCPU·2GB 서버 기준)

- 파이썬 본체는 최대 약 160MB다. 사진 한 장을 미리 줄여 들고, 프레임은 한 장씩 ffmpeg stdin으로 흘린다. 소리 배열은 4분짜리 편에 약 100MB를 더 쓴다.
- ffmpeg 한 개 최대값: 1080p x264 인코드 약 290MB, HLG→SDR 톤맵+흐린 배경 330MB. **아이폰 4K HEVC 60fps를 원본으로 넣으면 디코드에 약 480~540MB**(디코더 `-threads 2`로 묶음). 4K HEVC를 그냥 분석 디코드하면 약 310MB다. 장면은 하나씩 차례로 렌더하므로 동시에 뜨는 것은 ffmpeg 하나와 파이썬뿐이다. 합쳐서 **최대 약 0.7GB**로, 여유 1GB 안에 든다. 시험 상자의 4K 클립(2160×3840 HEVC 10비트)은 만들 때만 1.5GB가 들었다(x265 인코드). 서버에서는 만들 일이 없다.
- 시간: 가짜 자료 본편(160초)을 2코어로 만드는 데 F1이 432초, F2가 약 200초 걸렸다(아래 표). 사진 장면 1080p 프레임 만들기(PIL)와 x264 veryfast가 대부분을 차지한다. **실제 서버에서 4분짜리 한 편은 약 10~20분**으로 본다. 근거: 실제 원본은 4K HEVC라 영상 장면 디코드가 가짜(540p)보다 2~4배 느리다. 영상 장면은 전체 시간의 1/3쯤이다. 이 상자의 코어가 서버(Lightsail 2vCPU, 버스트형)보다 빠를 수 있어서 1.5배 여유를 더했다. 60분 한도 안에 넉넉히 든다. 분석은 클립 1분에 2코어로 약 3~8초(4K는 디코드 때문에 더 걸림)이고, `cache_dir`에 JSON으로 남겨 한 번만 한다.
- 임시 공간: 장면 조각(crf20)이 1분에 약 40MB다. 끝나면 `_work`를 지운다.

## 실제 서버에 붙일 때 바꿀 곳

1. **글꼴**: `sudo apt install fonts-noto-cjk`를 하면 `NotoSerifCJK-Bold.ttc`, `NotoSansCJK-Bold.ttc`를 자동으로 찾는다(`common.FONT_CANDIDATES`). 이 시험 상자에는 Noto CJK가 없어서 WenQuanYi 대체 글꼴로 찍었다.
2. **재료 목록**: 앨범의 테이크아웃 색인(사진·영상, 찍은 시각, 첫째·둘째 태그, 좋은 사진 점수)을 위 `items` 형식으로 바꾼다. zip은 풀지 않고 쓸 파일만 꺼낸다. HEIC는 `pillow_heif.register_heif_opener()`를 한 줄 넣으면 `render._prep`이 바로 연다.
3. **YuNet**: `face_detection_yunet_2023mar.onnx` 경로를 `make_film(yunet=…)`에 넘긴다. 없으면 얼굴 점수 없이 돈다.
4. **곡**: 공용 자료실 곡 목록을 `songs`로 넘긴다. `music_log.json`은 서버의 앨범 state 폴더처럼 **한 곳에 고정**해야 편마다 곡이 겹치지 않는다.
5. **HDR**: 서버 ffmpeg에 `zscale`이 있는지 `ffmpeg -filters | grep zscale`로 본다. 있으면 hable 톤맵을 쓰고, 없으면 톤맵 없이 8비트로 낮추고 대비 0.92·채도 0.85로 안전하게 처리한다.
6. **소리 문턱 맞추기**: 실제 아이폰 녹음(바람 소리, TV 소리, 노래)으로 한 번 맞춰 본다. `analyze.py --full`로 `blocks`를 보고 `classify_audio`의 0.55(말 대역 비율)와 10dB(바닥 위)를 조정한다. TV나 노래처럼 음악이 섞인 소리는 사람 소리로 잡힐 수 있다. 그 경우 결과는 음악을 내리는 쪽이라 안전하다.
7. **분량**: `plan.estimate_target`은 사진 2.4초, 영상 구간 3.8초로 어림해서 90~240초 사이에서 길이를 정한다. 앨범에서 편 길이를 정해 주면 `target`을 직접 넘기면 된다.
8. **아스트라 답**: `core/agents/tasks/out/20261219-astra-album-film2-rules.gpt.md`가 오면 숫자를 `grammar.json`에 옮기고 `version`을 바꾼다. 코드 구조는 그대로 둔다.
