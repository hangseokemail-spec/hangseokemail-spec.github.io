# 석스 지식 검색

첫 판(12/30 서버)에서 뜻 18/30, 낱말 18/30으로 기준 24개에 못 미쳤다.

발행 브리프와 `check.ok`가 참인 어닝콜 카드를 찾는다. 한 조각에 주제가 여러 개 섞이지 않도록 본문을 760자에서 최대 320자로 줄이고 문장·문단 끝을 우선한다. 날짜, 제목, 회사명·티커와 분기를 앞에 붙인다. 카드는 회계분기와 콜 날짜, 브리프는 발행일 기준이다.

회사·시기를 먼저 거르고 5편 미만이면 일치한 글부터 두고 범위를 푼다. 상대 날짜는 한국 시각 기준이다. 한 글자 티커는 무시하며 흔한 영어 단어와 겹치는 티커는 `$COST`처럼 쓴다. 뜻과 BM25에서 각각 최대 25편을 뽑아 글별 순위를 합친다. 아스트라가 제목과 발췌 합계 2,400자 이내에서 5편을 고른다. 실패하면 섞은 순위를 알림과 함께 보여 준다.

## 실행

리눅스 허브 폴더에서 `seoks`로 실행한다. 앞의 세 명령은 실제 통로를 부르지 않는다.

```sh
python3 core/search/test_search.py
python3 core/search/search.py index --ledger ../ledger --dry-run
python3 core/search/search.py eval --words-ledger ../ledger
python3 core/search/search.py index --ledger ../ledger
python3 core/search/search.py ask "지난 분기 엔비디아의 공급 전망은?"
python3 core/search/search.py eval --questions core/search/questions.json
```

- `eval`은 각 방식의 상위 5편 적중, 후보 포함 여부와 최종 오답 사유를 센다. 물음당 목표는 3초·0.03달러 이내다. 공통 색인 읽기는 시간에서 빼고 통로 사용량은 각 단계까지 누적으로 표시한다. 방식별 비용은 더하지 않는다. 기본 30문항은 개발용이고 최종 평가는 별도 물음 파일로 잰다.
- 색인은 저장소 밖 `/srv/seoks/state/search/search-v2.sqlite`에 둔다(`SEARCH_STATE`로 폴더 변경). 옛 색인은 읽지 않는다. 중단 시 같은 명령으로 32조각씩 이어 만든다. 예행 토큰은 비ASCII 한 글자, ASCII 네 글자를 한 토큰으로 어림한다.
- 원문 인용·녹취와 개인 칸은 제외한다. 글과 물음은 서버 통로를 거쳐 오픈AI로 간다. 물음에 개인정보를 넣거나 결과를 공개 저장소에 올리지 않는다.
