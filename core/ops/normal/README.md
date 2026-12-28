# 자료 정상 검사 (12/25)

파일이 있고 작업이 성공했다고 적혀 있어도 내용이 틀릴 수 있다. 이 검사는 날짜, 칸 이름, 건수, 값의 범위까지 본다. 자료는 읽기만 한다.

```
python3 core/ops/normal/check.py run --hub <허브> --ledger <장부> --out <폴더> --repo top100=<폴더> --repo seoks=<폴더> --repo guru13f=<폴더>
python3 core/ops/normal/test_check.py
```

- 한 번 도는 데 1초가 안 걸린다. 시세 창고는 `--prices`, `PRICE_POOL_DIR`, `$RUNNER_ROOT/data/prices`, `/srv/seoks/data/prices` 순서로 찾고, 없으면 허브 `stock/data/px`의 종가만 본다.
- `--out`은 회차가 바뀌어도 남는 폴더여야 한다. 그 안의 `last.json`으로 어제와 견준다. 숫자만 담긴다.
- `normal.json`은 공개해도 된다(id, state, why, at). 상세는 장부 `finance-map/health/detail.json`에 쓴다. 장부에 쓰지 않으려면 `--no-detail`.
- `--repo`로 주지 않은 저장소의 자료는 '모름'이 된다. 정상으로 치지 않는다.

## 상태
고장(값이나 칸이 틀림) > 늦음(묵음) > 모름(볼 수 없음) > 정상. 한 id에서 가장 나쁜 것을 쓴다. `acct`는 `acct.*` 열넷을 합친 것이고, `check`는 검사 자신이다.

줄어든 것은 지난 하루의 가장 큰 값과 견준다. 10분마다 조금씩 줄어도 잡힌다. 하루가 지나면 줄어든 값을 새 기준으로 삼는다.
덧붙이기만 하는 파일과 차례 번호는 이제까지의 가장 큰 값과 견주고, 되돌아올 때까지 계속 알린다. 일부러 줄였다면 `last.json`에서 그 이름을 지운다.

## criteria.json
| 칸 | 뜻 |
|---|---|
| repo, path, how | 저장소와 자리(glob이면 이름순 마지막). how는 json, jsonl(줄마다), glob(이름의 날짜) |
| time, time_kind | 시각 칸. at 만든 시각, date 날짜, asof_us·asof_kr 거래일(마감 뒤 12시간부터 새것을 기다림). `@name`은 파일 이름의 날짜 |
| job, grace_min | jobs.json의 cron에서 마지막 예정 시각을 찾아, 여유를 넘겨도 그 뒤의 것이 아니면 늦음 |
| after_us | 미국 장이 쉰 다음 날은 돌지 않는 작업(브리프) |
| max_h, late_days, fresh | 시간으로 재는 기준, 봐주는 거래일 수, none이면 늦음을 재지 않음 |
| ahead_h | 앞날로 적혀도 되는 시간(다음 날 호를 전날 만드는 자료) |
| fields, count, ranges, values | 있어야 할 칸, 건수(drop_pct = 하루에 줄어도 되는 비율), 값의 범위, 정해진 말 |
| evidence, note, unknown | 근거 코드 줄, 메모, 확인하지 못한 것(짐작으로 채우지 않음) |

기준표(장부 `finance-map/health/정상기준-추천길.md`)와 다르게 본 것: 글 소식의 목록은 `items[]`가 아니라 `stories[]`, 바뀐 답의 `rule`은 계산법이 바뀐 줄에만 있어 모든 줄에 요구하지 않는다.

## 되살리기 (heal.py, 12/28)
서버 작업 `data-normal`이 하루 세 번 check.py 다음에 돌린다(AI 0). 고장이나 늦음이면 그 자료를 만드는 작업을 하루 두 번까지 깨우고, 하루 넘게 낫지 않으면 전략실 편지 한 장을 쓴다.
꺼 둔 작업, 내보내는 작업(이름에 release), AI를 부르는 작업은 깨우지 않는다. 요약은 `core/ops/normal_state.json`, 기록은 서버 `state/data-normal/heal.json`. 시험은 `python3 core/ops/normal/test_heal.py`.
