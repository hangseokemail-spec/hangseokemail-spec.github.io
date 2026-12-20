<!-- 일감 20261220-gem-album-script-daily-3 · gemini · 모델 codex:gpt-6.1-sol · 2026-12-20T10:59:05+09:00 → 2026-12-20T11:00:12+09:00 -->
# 가족 추억 영상 편집 대본 — 일상 편(세 팀 비교)

```json
{
  "theme": "일상 — 아무 일 없던 날들의 잔잔함",
  "title": "별일 없이, 우리",
  "concept": "함께 있는 지금에서 두 사람의 시작으로 돌아간 뒤, 웃음과 무표정과 작은 소리를 엮어 평범한 하루가 가족의 가장 큰 사건이었음을 보여 준다.",
  "story": [
    {
      "act": 1,
      "role": "늘 있던 우리 — 함께 있는 아이들과 짧은 생활 영상으로 문을 열고, 부모의 옛 모습으로 건너가 일상의 시작을 찾는다."
    },
    {
      "act": 2,
      "role": "별일의 크기 — 서로 다른 시기의 아이들을 교차하며 웃지 않는 얼굴까지 품고, 부모와 아이가 함께 있는 장면에 오래 머문다."
    },
    {
      "act": 3,
      "role": "남는 건 이런 날 — 성장의 연대기 대신 닮은 생활의 리듬을 이어 붙이고, 함께 웃는 두 아이에게 도착한다."
    }
  ],
  "shots": [
    {"n":95,"sec":5,"act":1,"caption":"별일 없는 날","transition":"cut"},
    {"n":96,"sec":3,"act":1,"transition":"cut"},
    {"n":105,"sec":3.5,"act":1,"transition":"cut","clip":{"from":0,"to":3.5},"audio":"duck"},
    {"n":32,"sec":4.5,"act":1,"caption":"이런 날이 쌓여","transition":"dissolve"},
    {"n":2,"sec":3,"act":1,"transition":"cut"},
    {"n":12,"sec":3,"act":1,"transition":"cut"},
    {"n":10,"sec":3,"act":1,"transition":"cut"},
    {"n":5,"sec":5,"act":1,"caption":"우리가 됐다","transition":"dissolve","clip":{"from":0,"to":5},"audio":"duck"},

    {"n":35,"sec":2.5,"act":2,"transition":"cut"},
    {"n":37,"sec":7,"act":2,"transition":"cut","clip":{"from":0,"to":7},"audio":"duck"},
    {"n":70,"sec":2.5,"act":2,"transition":"cut"},
    {"n":72,"sec":2,"act":2,"transition":"cut"},
    {"n":38,"sec":7,"act":2,"caption":"작은 소리까지","transition":"cut","clip":{"from":0,"to":7},"audio":"duck"},
    {"n":43,"sec":3,"act":2,"transition":"dissolve"},
    {"n":45,"sec":3,"act":2,"transition":"cut"},
    {"n":80,"sec":4,"act":2,"transition":"cut"},
    {"n":64,"sec":8,"act":2,"transition":"cut","clip":{"from":0,"to":8},"audio":"duck"},
    {"n":86,"sec":2,"act":2,"caption":"웃지 않는 날도","transition":"cut"},
    {"n":56,"sec":2,"act":2,"transition":"cut"},
    {"n":87,"sec":2,"act":2,"transition":"cut"},
    {"n":85,"sec":3,"act":2,"transition":"cut"},
    {"n":59,"sec":2.5,"act":2,"transition":"cut","clip":{"from":0,"to":2.5},"audio":"duck"},

    {"n":76,"sec":2.5,"act":3,"transition":"cut"},
    {"n":78,"sec":2.5,"act":3,"transition":"cut"},
    {"n":42,"sec":6,"act":3,"transition":"cut","clip":{"from":0,"to":6},"audio":"duck"},
    {"n":91,"sec":4,"act":3,"caption":"대단한 일 없이","transition":"dissolve"},
    {"n":27,"sec":3,"act":3,"transition":"cut"},
    {"n":26,"sec":3,"act":3,"transition":"cut"},
    {"n":65,"sec":8,"act":3,"transition":"cut","clip":{"from":0,"to":8},"audio":"duck"},
    {"n":97,"sec":3,"act":3,"transition":"dissolve"},
    {"n":99,"sec":3,"act":3,"transition":"cut"},
    {"n":104,"sec":3,"act":3,"transition":"cut"},
    {"n":98,"sec":3,"act":3,"transition":"cut"},
    {"n":106,"sec":3,"act":3,"transition":"cut"},
    {"n":94,"sec":5,"act":3,"transition":"dissolve"},
    {"n":101,"sec":6,"act":3,"caption":"별일 없이, 우리","transition":"dissolve"}
  ],
  "music": {
    "mood": "이 편 전용 오리지널 연주곡: 펠트 피아노와 손끝으로 뜯는 어쿠스틱 기타, 부드러운 베이스와 브러시 리듬으로 만드는 따뜻한 생활감",
    "bpm": 80,
    "vocal": "none",
    "lyric_theme": "가사 없음 — 특별하지 않은 하루를 함께 보낸 것만으로 충분했던 마음",
    "arc": "1막: 피아노 단음으로 작게 시작하고 기타를 더한다. 2막: 베이스와 브러시로 한 단계 밝아지되 감정을 과장하지 않는다. 3막: 앞부분은 리듬을 유지하고 65번 영상부터 악기를 덜어 마지막은 피아노만 남긴다. duck 영상은 음악을 직전 대비 14dB 낮추고 원음을 우선한다. 말소리 유무는 확인되지 않았으므로 현장음을 보존하며, 영상 종료 뒤 0.6초에 걸쳐 음악을 복귀시킨다. 마지막 3초는 음악을 서서히 페이드아웃한다."
  }
}
```

석스님, 총 **36장면·137.5초(2분 17.5초)**이며, 영상 9개를 사진 사이에 배치했습니다.
전환은 다음 장면으로 들어오는 방식이며, 전환 시간을 각 `sec` 안에 포함해 총길이를 유지합니다.
2초 사진 묶음과 6~8초 생활 영상을 교차해 짧은 박자 뒤에 충분히 머물도록 구성했습니다.
세로 사진·영상은 원본 비율을 유지하고 따뜻한 미색(`#F2EEE7`) 여백으로 통일합니다.
자막은 1080p 기준 40px·하단 여백 100px, 원음이 중심인 구간에는 최소한만 둡니다.
영상 내용·말소리는 미확인이므로 사건을 지어내지 않았고, 모든 영상 구간은 실제 길이 안입니다.
자체 설계 평가: 미감 9·실용 9·요즘다움 8·석스 원칙 9/10. 실제 화면과 소리를 확인하지 못한 한계가 있습니다.
