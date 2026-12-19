# film2 — 가족 추억 영상 2판 엔진 (계정 B, 2026-12-19)

사진과 동영상을 섞어서 곡 박자에 맞춰 자르고, 말소리를 알아채 음악을 내리는 편집 엔진이다. 성장 앨범 프로젝트의 「가족 사진으로 추억 영상 만들기」에 끼워 쓴다.
**시험은 모두 가짜 자료로 했다**(`film2/fake.py` — 색 그림, 동그라미 가짜 얼굴, 합성 말소리, 합성 곡). 실제 가족 사진·영상·이름·장소는 이 폴더에 없다. 이름은 '첫째·둘째'만 쓴다.

> **2판 이어서(12/19 21:50 일감, B 22:00~)**: 아스트라 답·제미나이 조사를 `grammar.json`(version `2026-12-19-astra1`)·새 `stories.json`(이야기 틀 8개·테마 다섯)·`music_brief`에 반영했다. 계획은 이제 시간순이 아니라 **막(발단→전개→절정→여운)** 순서로 재료를 고르고, 편 종류 `mode: photo_mix | video_only`가 생겼다. 앨범 서버에 바로 붙는 `film2/album_adapter.py`(zip 안에서 흘려 꺼내기·분석 캐시·장면 목록 JSON·'오늘의 한 장' 순서 JSON)를 더했다. 아래 '2판 이어서' 절과 '서버에 붙이는 법'이 새 내용이다.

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
| `film2/stories.json` | **(2판)** 주간 테마 다섯(시간·성장·장소·기쁨·일상 — 제목·컨셉 한 문장과 바꿔 쓸 문장·어울리는 이야기 틀·보이는 모양·자막 문장·마지막 문장·곡 요청 `music_brief`)과 이야기 틀 8개(막마다 역할·길이 비율·고를 재료 조건) |
| `film2/album_adapter.py` | **(2판)** 앨범 서버 자료(테이크아웃 zip·index.jsonl·quality.json·skip.json) → 한 편 mp4 + `<mp4>.json`(앱 '장면 고르기') / `--short-json`('오늘의 한 장' 추억 재생 순서) / `--analyze-only`(밤 분석) |
| `run_adapter_demo.py` | **(2판)** 가짜 앨범(가짜 zip 2개·index.jsonl 62줄·quality·skip)으로 어댑터 끝까지 — photo_mix 1편·video_only 1편·short-json·4K HEVC 분석 시간·1.17GB 흘려 꺼내기 |
| `demo_adapter/` | **(2판)** 어댑터 시험 결과: 편마다 `plan.json`·`adapter_report.json`·`<mp4>.json`·`contact.png`·`sound.png`, `today.json`, `music_log.json`, `_timing.jsonl`, `adapter_summary.json` |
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

## 편집 규칙 — 1판 출발점(2판에서 바뀐 숫자는 아래 「2판 이어서」가 우선)

- **최소 기준**: 한 편에 장면 24개 이상, 90초 이상이어야 한다. 재료가 모자라면 범위를 하루 → 그 주 → 그 달 → 같은 계절 다른 해 순서로 넓힌다. 그래도 모자라면 만들지 않고 이유를 남긴다(시험 `F_none`). 짧은 판은 10장면, 20초가 기준이다.
- **콜드 오픈**: 사람 소리가 가장 많은 영상 구간(3~7초)을 원음으로 먼저 보여 준다. 음악은 그 뒤 첫 박에서 0.4초 동안 커지며 들어오고, 첫 장면은 플래시로 연다.
- **길이**: 사진은 구간마다 마디 수를 따로 정한다(도입 1.5~2마디, 벌스 1~2, 후렴 0.5~1, 브리지 1.5~2, 끝 2~3). 영상은 2~6초, 말소리가 있으면 8초까지 쓴다. 장면은 마디 첫 박(짧으면 박)에서 바뀐다. 테마의 `pace`가 마디 길이를 늘이거나 줄인다. 남은 시간을 남은 재료 수로 나눈 '알맞은 길이'에 가까울수록 점수를 더 준다(재료 압박).
- **몽타주**: 후렴에서 55% 확률로 사진 4~8장을 1~2박씩 빠르게 넘긴다. 한 번 나오면 다음 6장면 동안은 다시 안 나온다.
- **전환**: 하드컷이 62%로 기본이다. 매치컷 8, 줌 펀치 8, 화이트 플래시 7, 디졸브 5, 스피드 램프 6(영상만), 필름 번 4를 섞는다. 구간과 테마에 따라 이 비중이 달라진다. 하드컷은 4번까지 이어질 수 있고, 다른 전환은 2번 연속 금지다. 직전 5장면 안에 나온 특수 전환은 덜 고른다. 브리지와 끝 구간의 첫 장면은 디졸브로 바꾼다.
- **배치**: 세로 사진은 2분할(0.45)·3분할(0.2)·흐린 배경(0.35)으로 놓는다. 세로 영상은 흐린 배경이나 세로 영상 둘 나란히 놓는다. 가로 사진이 많이 남으면 가로 2분할도 쓴다. 켄 번스 움직임은 5가지(줌 인·줌 아웃·왼쪽·오른쪽·위로)이고, 직전 사진과 같은 움직임은 고르지 않는다.
- **반복 점수 `rep`**: 직전 5장면과 비교해 종류·배치·특수 전환·길이(±12%)·움직임이 같을 때마다 점수를 더한다. 가까운 장면일수록 무겁게 친다. 장면 점수에서 0.45×rep을 빼서 덜 뻔한 쪽을 고른다. 사진 대 영상 비율은 0.6:0.4를 목표로 하고, 벗어나면 보정 점수를 준다(테마 `video_boost`로 영상 쪽을 늘릴 수 있다).
- **컨셉**: 테마 5개가 있다(`warm_film` 필름 한 롤, `pop_energy` 통통 튀는 날, `quiet_diary` 조용한 일기장, `documentary` 우리 집 다큐, `cinema` 작은 영화). 테마마다 컨셉 문장, 색 필터, 글꼴, 전환 비중, 속도, 레터박스가 다르다. `film.choose_theme`은 직전 4편이 쓴 테마를 피한다.
- **곡**: `film.choose_song`은 아직 쓰지 않은 곡을 먼저 고른다. 곡이 모자라 다시 써야 하면 `music.arrange`가 정한다. 예전 편이 시작한 구간과 덜 쓴 구간을 피해서 시작하고, 같은 구간을 연속으로 두지 않고, 같은 라벨이 3번 이어지지 않게 하고, 끝 구간은 맨 끝에만 둔다. 이 판단의 근거는 `music_log.json`이다.

## 소리 — 1판(2판 덕킹 표는 아래)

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
8. **아스트라 답**: 12/19 2판 이어서에서 반영함(`grammar.json` version `2026-12-19-astra1`). 서버 붙이기는 아래 「서버에 붙이는 법」.


---

# 2판 이어서 (12/19 21:50 일감 — 협의체 답 반영 + 앨범 서버 어댑터)

## 1. 무엇이 바뀌었나

| 곳 | 바뀐 것 | 근거 |
|---|---|---|
| `grammar.json` | version `2026-12-19-astra1`. 사진:영상 비율을 **화면 시간**으로, 테마별(시간 .55·성장 .50·장소 .45·기쁨 .30·일상 .35, ±10%p) | 아스트라 1.1 |
| | 사진 길이를 템포 띠로 묶음(60~79 BPM 4~7초 … 140+ 1.5~3초), 단체 사진 3초 이상, 8초까지. 1초 미만 장면은 한 편 6개·연속 3개까지 | 1.2 |
| | 사진만 15초·영상만 30초 넘게 이어지지 않게(말소리 영상은 예외) | 1.1 |
| | 전환: 하드컷 76% 기본(목표 65~85), 150초당 상한(매치컷 7·디졸브 4·플래시 1·번 1·줌 2·램프 2), 화려한 효과 합계 4개·18초 간격·같은 효과 35초 간격·연달아 금지·**말하는 장면엔 효과 금지**, 매치컷은 0초(하드컷형) | 1.5 |
| | 사진 움직임: 정지 35%·느린 확대(1.00→1.06) 20%·느린 축소(1.07→1.00) 10%·이동 11%(3~6%), 단체 사진은 정지 쪽 2배, 해상도 모자라면 확대 안 함, 같은 움직임 연속 2번까지 | 1.6 |
| | 반복: 같은 길이 연속 3개·같은 배치 연속 2개·같은 사건(30분 안) 연속 3개·한 아이 얼굴만 연속 3개 넘으면 감점. **같은 영상은 한 편에 한 번**(60초 넘는 긴 영상은 두 번, 영상만 편은 세 번까지·붙여 놓지 않음). 3분할은 한 편 2번까지 | 1.7·1.10 |
| | 말소리 구간은 말 시작 0.35초 전 ~ 끝난 뒤 0.65초까지, 문장이 끝날 때까지(박자보다 말 우선), 말 장면 최대 10초 | 1.3·1.9 |
| | 소리 덕킹 표(아래 3절) · 음악 끔은 한 편의 35%까지(영상만 편 60%) — 넘으면 -18dB로 | 2.2 |
| | 최근 8편 기록, **최근 4편에 쓴 사진·영상은 뺌**(모자라면 그대로), 직전 편과 같은 도입 피함, 곡 재사용 금지가 기본(새 곡이 없을 때만 다른 구간부터 다시 쓰고 `warnings`에 남김) | 1.7·0.1 |
| | 짧은 판: 20~40초(기본 30), 8장면 이상, 사진 1.5~4초·영상 2~6초, 효과 1개·자막 2개까지, 몽타주 없음 | 5절 |
| `stories.json`(새로) | 테마 다섯 — 제목·**컨셉 한 문장** + 바꿔 쓸 문장 3개(같은 테마도 매주 다른 이유), 어울리는 이야기 틀·보이는 모양, 자막 문장, 마지막 문장, `music_brief` | 아스트라 3절·0.2, 제미나이 6절 |
| | 이야기 틀 8개: 하루의 기승전결 · '처음 ~한 날' 모음 · 같은 놀이 여러 해 · 기다림→도착 · 엉뚱한 순간 모음(기대와 현실) · 그때와 지금 · 웃음이 번진다 · 1초씩 모은 하루. 막마다 역할·길이 비율·고를 조건(시간 축 위치·시간대·소리·움직임·사진/영상·누가) | 1판 일감 15:28 목록 + 아스트라 3절 + 제미나이 1·4절 |
| `plan.py` | 시간순 나열을 없애고 **막 순서**로 고름(`act_fit`). `mode: photo_mix | video_only`. 계획 맨 위 `concept`·`story`(막마다 시각·장면 수)·`music_brief`·`theme`(이야기 테마)·`look`(보이는 모양), 장면마다 `act`. 자막: 첫 장면 제목, 막 시작마다 테마 문장, 시간·성장·장소 편은 해가 바뀌면 '2021년 봄'(나이는 쓰지 않음), 끝은 마지막 문장 | 1판 일감 추가분(15:28·15:30 — 1판에서 빠졌던 것) |
| | 재료가 일찍 바닥나도 끝 장면은 마지막 막(여운)으로 맺고 최대 8초. 시간은 찼는데 장면이 모자라면 목표 길이를 늘려 두 번까지 다시 짬 | 시험에서 찾음 |
| `render.py` | 음악 덕킹을 **비대칭**으로: 말 시작 down_ms 전부터 내리고, 끝난 뒤 hold_ms 기다렸다 up_ms 동안 올림. 다음 말까지 0.8초 안이면 낮은 채로. 정지 사진은 한 장만 그려 되풀이(빨라짐) | 2.2·2.3 |
| `film.py` | 편 기록(music_log.json 한 파일)에 이야기·컨셉·모양·도입·끝·쓴 재료 id. `render_film()` 따로 뺌(어댑터가 꺼낸 경로로 바꾼 뒤 렌더) | |

`music_brief` 예(가짜 시험 일상 편): `일상 — 나중에 가장 그리워질 순간이 어쩌면 이런 평범한 하루일지도 모른다. 포근하고 담담함, 76~98 BPM, 드럼이 약하고 여백이 많은 연주곡, 로파이·재즈 기타, 보컬: 없음(연주곡). 흐름: 평범한 아침(약) → 일이 벌어짐(중) → 가장 크게 웃은 순간(강) → 그날 밤(약). 아이 목소리가 들어갈 자리를 비워 두는 여백 있는 편곡, 매번 새 곡.` — 일요일 18:37 곡 고르기가 이 `prompt`를 수노 요청문으로 그대로 쓰면 된다(`acts`에 막마다 시각·강약도 있음).

## 2. 반영하지 않은 제안과 까닭(B가 정함)

| 제안 | 결정 | 까닭 |
|---|---|---|
| 곡 재사용 기간 무관 금지(아스트라 0.1·1.7) | 기본 금지 + 새 곡이 없을 때만 다른 구간에서 다시 씀(`warnings`) | 석스님 12/19 15:06 "동일한 곡이라면 다른 영역" — 매주 새 곡이 들어오면 재사용은 일어나지 않음. 곡이 빠진 주에 편이 통째로 빠지는 것보다 낫다고 봄. `history.song_reuse_fallback=false`면 아예 안 만듦 |
| 제미나이 0.2~0.5초 사진 연사 6~12장(키네틱 덤프·클라이맥스 버스트) | 버림 — 몽타주는 4~6장·2~3박, 1초 미만은 한 편 6개 | 아스트라 1.2·4.2(TV에서 피로, 숏폼 속도 피하기)와 충돌. 가족이 TV·아이패드로 오래 보는 영상이라 아스트라 쪽 |
| 제미나이 '만 2세' 자동 나이 자막 | 버림 — 연도·계절만 | 생일을 모름(아스트라 1.11 "출생 연도만 알면 나이를 단정하지 않는다") |
| 제미나이 대사 -6~-12dB 같은 절대 음량 위계 | 아스트라의 '음악을 얼마나 내릴지' 표로 | 자동화에는 상대값이 정확함. 끝 loudnorm -16 LUFS·TP -1.5는 같음 |
| WebRTC VAD 병행(2.4 4단계) | 아직 안 넣음 | 서버에 webrtcvad가 있는지 모름. 지금 판정(4조건)이 가짜 10개를 모두 맞힘. 실제 아이폰 녹음으로 문턱을 맞출 때 같이 시험(다음 판) |
| 정수 프레임 계획 형식(start_f·in_ms…, 6.5절) | 지금 형식 유지 | 시각은 이미 `_fr()`로 30fps 격자에 맞춰 둠. 앱 '장면 고르기'·렌더가 읽는 형식을 바꾸지 않으려고 |
| J컷·L컷(소리 먼저/이어지기) | 다음 판 | 소리 섞기에서 앞뒤 원음을 겹쳐 깔아야 함. 덕킹 시간표(방법 A)는 이번에 넣었으니 그 위에 얹으면 됨 |
| 얼굴 위치로 매치컷 판정, 특징점 추적으로 카메라·피사체 움직임 가르기 | 다음 판 | 지금 분석은 얼굴 '수'와 전체 움직임만 남김. YuNet 좌표를 분석 JSON에 남기는 것부터(서버 분석 시간 +20% 안팎 예상) |
| 폴라로이드 겹침·그때와 지금 2칸·지도 이동선(1.10 D·E, 3.3) | 다음 판 | 렌더에 새 배치가 필요하고, '그때와 지금'은 같은 사람·같은 장소 근거(SFace·GPS)가 있어야 함(아스트라도 근거 없으면 쓰지 말라고 함) |
| 엔딩 쿠키(제미나이 4-⑩), 2-pass loudnorm | 다음 판 | 쿠키는 끝 페이드 뒤 장면 하나 더(쉬움), 2-pass는 소리만 한 번 더 재면 됨(몇 초) — 이번 마감에서 우선순위 낮음 |
| SQLite·모듈 13개로 나누기(6.2) | 버림 | 서버 한 대·주 1편이라 id별 JSON 캐시로 충분, 파일 구조를 바꾸면 A 배포가 늘어남 |
| 실제 대사 자막 | 버림 | 받아쓰기(ASR) 없음 — 지어내지 않음(아스트라 1.11) |

## 3. 소리 덕킹 표(2판, `grammar.sound.duck`)

| 분석 구간 | 음악 | 원음 | 내리기 / 대기 / 올리기(ms) |
|---|---|---|---|
| 말소리, 사람 소리 60% 이상(영상만 편은 35%) | **끔** | 0dB | 240 / 600 / 1200 |
| 말소리, 그보다 적음(또는 끔 몫 35%를 넘음) | -18dB | 0dB | 120 / 450 / 900 |
| 웃음(분석이 표시하면) | -13dB | -2dB | 150 / 350 / 700 |
| 큰 현장음(파도·환호) | -10dB | -8dB | 250 / 400 / 800 |
| 약한 생활 소리 | -5dB | -16dB | 200 / 200 / 500 |
| 조용함(바람·잡음뿐) | 그대로 | -30dB | — |
영상만 편은 말 아닌 구간도 음악을 -6dB 더 내리고 원음을 -12dB 이상으로 둔다(원음 중심, 음악은 틈에만). 스피드 램프 장면은 원음 없이 음악만.

## 4. 앨범 서버 어댑터 `film2/album_adapter.py`

```
python3 -m film2.album_adapter --theme <시간|성장|장소|기쁨|일상|auto> --mode photo_mix|video_only \
  --out <mp4> --music <mp3> --work <작업폴더> --zips <zip 폴더> --index <index.jsonl> --quality <quality.json> \
  [--skip <편 skip.json> <out/film_skip.json>] [--min-scenes 24 --min-sec 90] [--album-code /srv/album/code] \
  [--yunet <onnx>] [--anchor YYYY-MM-DD] [--who 첫째|둘째] [--look <모양>] [--story <틀 id>] [--seed N] [--log <music_log.json>]
python3 -m film2.album_adapter --theme 시간 --short-json <today.json> --work … --zips … --index … --quality …
python3 -m film2.album_adapter --analyze-only --until 06:00 --work … --zips … --index … --quality …
```
- **입력**: index.jsonl 사진 `{z, p, id, t(초), lat, lng, who[]}`·영상 `{id, video:true, dur, src, path, t, who}`(영상은 `src`=zip 이름·`path`=zip 안 경로로 읽음, `path`가 서버의 실제 파일이면 그대로 씀). quality.json은 `{id: 점수}`·`{id: {score, family}}`·`{"items": …}`·`[{id, score}]` 어느 것이든.
- **고르기(지금 film.py와 같은 기준)**: 가족 얼굴 확인(quality의 family가 있으면 그것, 없으면 who가 비지 않음) · 점수 45 미만 제외(`--min-score`, 사진은 점수가 없으면 뺌 — `--allow-unscored`) · skip(편 skip.json + 공통 film_skip.json, id·'zip/경로'·'경로'·파일 이름 모두 맞춰 봄).
- **앨범 film.py 쓰기**: `--album-code /srv/album/code`를 주면 그 폴더의 `film.py`(또는 `album/film.py`)를 불러 `week_theme()`(`--theme auto`일 때)과 `candidates()`를 부른다. 인자는 함수 서명을 보고 아는 이름만 넘긴다(`theme`·`anchor`·`date`·`index`·`quality`·`skip`·`zips` 등). 돌려준 사진 레코드의 id로 사진을 좁히고 영상은 index에서 같은 기준으로 붙인다. 실패하면 아래 기본 고르기로 돌고 `adapter_report.json` `album_hook`에 까닭을 남긴다.
- **기본 고르기(테마별 묶음)**: 시간 = 해마다 기준일 앞뒤 10→20→45일 · 성장 = 한 아이(주마다 번갈아, `--who`) 해마다 고르게 · 장소 = 집(가장 많이 찍힌 칸)이 아닌 곳 중 가장 여러 해 간 칸 · 기쁨 = 함께 나온 사진 + 영상 · 일상 = 집 근처·위치 없는 날. 사진 160·영상 48까지, 해마다 고르게. 짜 보니 장면이 모자라면 전체로 넓혀 한 번 더(`pool.why`에 남김).
- **zip 안 영상**: 4MB씩 흘려 `<work>/tmp/`에 꺼내 분석하고 바로 지운다. 분석은 `<work>/analysis/<id>.json` 캐시 — 한 번 본 영상은 다시 꺼내지 않는다. 렌더 때는 계획에 쓴 사진·영상만 `<work>/media/<편>/`에 꺼내고 끝나면 지운다. 사진 크기·세로 여부는 zip 안에서 머리만 읽어 `<work>/photo_meta.json`에 캐시.
- **출력**: `<out>`(mp4), `<out>.json` = 앱 '장면 고르기' 형식 `{kind:'w', title, made, scenes:[{id, cap}]}` + `engine·mode·theme·concept·story·duration·music_brief`, 장면 행마다 `kind·layout·t0·t1·act`(영상은 `seg:[시작,끝]`). 분할 화면은 사진마다 한 행(첫 행에만 cap). `<work>/<편>/`에 `plan.json`·`adapter_report.json`(단계별 시간·최대 메모리·밤 분석 추정)·`contact.png`·`sound.png`·`music.wav`.
- **`--short-json`**: '오늘의 한 장' 추억 재생 — 사진 24~40장을 이야기 틀의 막 순서로(막마다 그 막에 맞는 사진, 막 안은 시간순), `{kind:'short', ok, title, theme, concept, story, made, scenes:[{id, cap, act, dur}]}`. 렌더 없음. 24장이 안 되면 `ok:false`와 까닭.

## 5. 어댑터 시험(가짜 앨범, `taskset -c 0,1`, `run_adapter_demo.py` → `demo_adapter/`)

가짜 앨범: zip 2개(deflate)·index.jsonl 62줄(사진 40·영상 22, 2019~2024년에 흩음, 가짜 좌표 두 점), quality.json(둘은 30점), 가족 확인 안 된 줄 3개, skip 3개 → **51개 남음(빠짐: skip 2~3·가족 2·점수 7)** — 거르기 확인.

| 편 | 테마·틀·모양 | 길이 | 장면 | 사진 화면 시간 | 전환(하드컷 비율·화려 효과) | 음악 끔 | 렌더(2코어) | 전체 | 최대 메모리(프로세스 나무) |
|---|---|---|---|---|---|---|---|---|---|
| F2-joy (photo_mix) | 기쁨 · 웃음이 번진다 · pop_energy | 150.7초 | 32 | 0.21(목표 .30±.10) | 0.81 · 2개 | 59.6초 | 185.8초 | 189.1초 | 462MB |
| F3-daily-video (video_only) | 일상 · 하루의 기승전결 · documentary | 162.7초 | 24 | 0 | 0.67 · 3개 | 110.3초 | 204.3초 | 211.0초 | 522MB(파이썬 자체 최대 555MB) |
| today.json (short-json) | 시간 · 그때와 지금 | — | 사진 24장 | — | — | — | — | 0.3초 | 2MB |

- F2: 막 4개에 장면 11·9·8·3, 자막 4개(제목·막 문장 둘·마지막 문장), 1초 미만 2개, 같은 영상 되풀이 없음. 첫 시험에서 영상 하나가 4번 나오고 음악이 151초 꺼져 있던 것을 '같은 영상 한 번'·'끔 몫 35%'로 고쳤다.
- F3: 처음 짠 계획이 장면 23개(말소리 장면이 길어서)라 목표 길이를 165→186.5초로 늘려 다시 짜 24개로 통과(`target_tries`). 일상 묶음(집 근처)만으로는 모자랄 수 있어 '짜 보니 모자라면 전체로' 넓히는 길도 넣음.
- **밤 분석**: 가짜 영상 22개(540p, 321초 분량) 꺼내기+분석 18.4초 = 영상 1초당 0.056초. **아이폰 흉내 4K HEVC 10비트 60fps 10초는 분석 10.0초 = 영상 1초당 1.0초**(디코드가 대부분). 하룻밤 01~06시(5시간)면 4K 기준 30초 클립 약 600개·60초 클립 약 300개, 1080p가 섞이면 그 2~5배. 테이크아웃 영상이 수천 개면 첫 주에 며칠 밤 걸리고, 그 뒤엔 새로 들어온 것만.
- **큰 영상**: 1.17GB 파일을 zip에서 흘려 꺼내기 1.0초, 메모리 44MB — 통째로 안 올림.
- 접촉 시트·소리 그래프: `demo_adapter/F2-joy/contact.png`·`sound.png`, `demo_adapter/F3-daily-video/…`. 소리 그래프에서 말소리(빨강) 앞에서 음악이 먼저 내려가고, 끝난 뒤 천천히 올라오는 것을 확인.

## 6. 서버에 붙이는 법(앨범 서버 — A의 근본 대책 스레드가 이대로 배포)

경로: 코드 `/srv/album/code` · zip `/srv/album/drive` · out `/srv/album/out` · 작업 `/srv/album/film` · 결과 `/srv/album/www/films/w/`

1. **코드**: 이 폴더의 `film2/` 패키지를 통째로 `/srv/album/code/film2/`에 둔다(파이썬 파일 + `grammar.json` + `stories.json`). 앨범의 `film.py`는 그대로 두고 `--album-code /srv/album/code`로 부른다.
2. **의존성**(앨범 venv): `pip install numpy pillow opencv-python-headless==4.10.0.84 pillow_heif`, `sudo apt install ffmpeg fonts-noto-cjk`. 확인: `ffmpeg -filters | grep zscale`(있으면 HDR 톤맵), `python3 -c "import cv2; print(cv2.__version__)"`.
3. **YuNet**(있으면): `/srv/album/film/models/face_detection_yunet_2023mar.onnx` → `--yunet`.
4. **밤 분석**(매일 01:00, 06:00에 스스로 멈춤): `cd /srv/album/code && nice -n 15 ionice -c3 taskset -c 0,1 /srv/album/venv/bin/python -m film2.album_adapter --analyze-only --until 06:00 --work /srv/album/film --zips /srv/album/drive --index /srv/album/out/index.jsonl --quality /srv/album/out/quality.json` — 최근 찍은 영상부터 캐시를 채운다.
5. **주간 편**(월 02:00, 일요일 18:37 곡 고르기 뒤): `… -m film2.album_adapter --theme auto --album-code /srv/album/code --mode photo_mix --out /srv/album/www/films/w/<주>.mp4 --music /srv/album/film/songs/<주>.mp3 --work /srv/album/film --zips /srv/album/drive --index /srv/album/out/index.jsonl --quality /srv/album/out/quality.json --skip /srv/album/out/films/<주>.skip.json /srv/album/out/film_skip.json --min-scenes 24 --min-sec 90`. 영상만 편은 `--mode video_only`(격주 번갈아 쓰기 권장). 곡 요청문은 `plan.json`의 `music_brief.prompt` — 먼저 `--theme … --short-json /tmp/x.json`이나 계획만 짜서 쓰면 다음 주 곡 요청에 넣을 수 있다.
6. **오늘의 한 장**(매일): `… --theme <오늘 테마> --short-json /srv/album/www/films/today.json …` — 앱이 사진 순서·자막을 읽음.
7. **한 곳에 고정**: 곡·편 기록은 `/srv/album/film/music_log.json`(기본값). 여기를 지우면 곡 재사용·같은 재료 4편 금지·같은 도입 피하기가 다 초기화된다.
8. **메모리·디스크**: systemd 단위에 `MemoryMax=1200M`, `CPUQuota=180%` 권장(시험 최대 0.56GB, 4K HEVC 디코드 때 1판 측정 약 0.5GB 더). 임시 공간은 쓴 원본만큼(시험 225MB, 실제 4K면 편당 2~4GB) — `/srv/album/film/media/<편>`은 렌더 뒤 지워진다. 실패해서 남으면 지워도 됨.
9. **시간**: 시험(540p 가짜) 2코어 렌더 150초 편 186초. 실제 4K 원본이면 영상 장면 디코드가 늘어 한 편 10~25분으로 본다(1판 추정과 같음) — 60분 안.
10. **확인 순서**: ① `--analyze-only --until <10분 뒤>` 한 번 → `/srv/album/film/analysis/_timing.jsonl`로 실제 1초당 비용 ② `--short-json /tmp/t.json` ③ `--out /tmp/t.mp4`로 한 편 → `adapter_report.json`의 `album_hook`이 `ok: candidates()`인지(아니면 까닭) ④ 앱에서 `<mp4>.json` 장면 고르기가 열리는지.
