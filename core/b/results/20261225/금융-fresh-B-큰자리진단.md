# 큰 자리에서 밀린 작업 진단 (12/25 19:45, B 실행기(즉시))

## 결론
밀린 까닭은 멈춤이 아니라 두 가지가 겹친 것입니다.
1. **집 PC로 다시 가는 길이 막혀 있습니다.** 집 PC가 100초 안에 안 잡으면 서버가 되찾으며 `pending.home_tried: true`를 적습니다. 이 표시에는 기한이 없어 작업이 한 번 돌 때까지 집 PC에 다시 묻지 않습니다(runner.py 2009줄, 2223줄).
2. **서버 큰 자리에서는 뒤로 밀립니다.** 이 작업 대부분은 `priority` 0이고 `starve_min`이 없습니다. 켜진 작업 406개 가운데 `starve_min`이 있는 것은 88개이고, 이들은 때가 되면 늘 앞에 섭니다.

게다가 `pending`이 남은 동안에는 새 정시 칸을 보지 않습니다. 그래서 하루 여러 번 도는 작업도 첫 칸 하나에 묶입니다. runner.py의 함수를 그대로 불러 12:30, 15:30, 19:30을 넣어 보니 세 번 모두 10:20 칸이 나왔고 `home_tried`도 그대로였습니다.

### 같은 날 저절로 풀린 작업이 보여 준 것
- radar-ko: 막는 시간(17:50~19:10)에 걸리면 `pending`이 새로 쓰이는데, 이때 `home_tried`가 빠집니다. 막는 시간이 끝나고 19:12에 집 PC로 넘어가 19:13:53에 끝났습니다.
- report-global: 13:29부터 기다리다 19:33:52에 서버 큰 자리에서 한 번 돌았습니다. 표시가 지워지자 밀린 17:00 칸은 19:35에 집 PC에서 10초 만에 끝났습니다.
- wealth-council-gemini: 11:38부터 기다리다 19:39에 다시 집 PC에서 돌기 시작했습니다.

## 볼 수 없었던 것
B 클라우드에서는 서버 journal을 읽지 못합니다. `runner-journal`을 깨웠지만 집 PC로 넘어가 실패했고, 이 글을 쓸 때까지 결과가 없었습니다. 그래서 11:25~12:04의 '차례 판단 끊음'이나 '상태 잠금 못 잡음' 줄은 확인하지 못했습니다. 아래 상태 칸은 log-tail 19:36판, 차례 겨루기는 runner_log(17:45까지)를 정렬 규칙에 넣어 되짚은 것입니다. 잠금 때문에 진 회차는 추정입니다.

## 상태 칸 (19:36, 상태 파일 그대로)
| 작업 | 줄 | pending | last_start | last_end | last_slot |
|---|---|---|---|---|---|
| freeze | slow | cron, 11:44부터, home_tried, 칸 10:20 | 11:38:34 | 11:36:15 | 10:20 |
| chart-sig | main | after prices-daily, 11:46부터, home_tried | 11:44:02 | 12/24 15:00 | 12/22 07:50 |
| wealth-council-gemini | codex | cron, 11:38부터, home_tried, 칸 08:05 (19:39에 풀림) | 11:32:51 | 12/24 17:34 | 08:05 |
| tg-getfeed | slow | cron, 10:55부터, home_tried, 칸 07:17 | 10:53:14 | 05:03:54 | 07:17 |
| backup-repos | slow | cron, 03:35부터, 09:00까지 미룸, 칸 03:00 | 12/24 15:27 | 12/24 15:34 | 03:00 |
| report-global | signal | 없음(19:35에 풀림) | 19:34:51 | 19:35:34 | 17:00 |
| radar-ko | slow | 없음(19:13에 풀림) | 19:26:54 | 19:28:28 | 19:20 |
| src-ledger | paper | 없음(17:15에 풀림) | 17:14:39 | 17:15:35 | 09:20 |

- `home_run`이 남아 'wait'에 걸린 작업은 이 여덟 가운데 없습니다.
- `runs_day`: freeze와 chart-sig는 12/24에 1회로 남아 있고, src-ledger는 오늘 2회, radar-ko와 report-global은 오늘 1회입니다. 집 PC 회차는 여기에 세지 않습니다. 나머지 셋은 log-tail에서 잘려 보이지 않습니다.
- log-tail 목록에 없는 agy-usage, egzion-pickle, chart-watch-auto, stock-data, regime-reports, wealth-diary, macro-eia, wealth-perf, silicon-index, report-gpt-fetch, wealth-co-need는 상태 칸을 못 봤습니다. seat_lag와 넘김 표시로만 판단했습니다.

### 옛 줄의 유령
radar-ko는 `state-codex.json`에도 12/12 09:41의 `pending`이 남아 있습니다. 지금 줄은 slow이고 정상으로 돕니다. seat_lag의 '19,319분'은 이 유령을 센 것입니다. gh-secret-put(12/20)과 signal-watch(12/20)도 같은 꼴로 보입니다(추정, signal-watch는 매분 돌고 있음). `seat_lag.py`가 작업표의 줄을 보지 않고 모든 상태 파일을 읽기 때문입니다.

## 작업마다 까닭
| 작업 | 왜 차례에 못 들었나 |
|---|---|
| freeze | 11:39 넘김에 집 PC가 답하지 않음. 되찾은 뒤 priority 0. 큰 자리 68회 가운데 47회는 순서에서 짐 |
| egzion-pickle | 집 PC가 11:34에 실패(CalledProcessError). 되찾은 뒤 priority 0, 47회 순서에서 짐 |
| agy-usage | 12:17 넘김에 답 없음. 되찾은 뒤 priority 0, 55회 가운데 39회 짐 |
| chart-sig | 11:44 넘김에 답 없음. 되찾은 뒤 priority 0, 46회 짐. 14:39에는 순서가 앞인데 top100-daily가 돌아 허브 사본 잠금 때문으로 추정 |
| wealth-council-gemini | 11:33 넘김에 답 없음. priority 4라 5~10짜리에 짐. 48회 짐 |
| report-global | 13:23 넘김에 답 없음. priority 6, 38회 가운데 26회 짐. 19:33에 돎 |
| stock-data | 집 PC가 계산을 끝내고 올리기에서 실패(13:57쯤, 다른 푸시와 겹침). 되찾은 뒤 priority 0 |
| chart-watch-auto | 13:42 넘김에 답 없음. 40MB라 작은 자리도 되지만 priority 0이고 장부 잠금이 함께 필요 |
| tg-getfeed | 집 PC 실패(10:53). 30MB, priority 0, 장부와 허브 잠금이 함께 필요 |
| regime-reports | 15:35 넘김에 답 없음. priority 0, 장부 잠금 필요. seat_lag에는 줄 세움(queue)으로 보임 |
| wealth-diary | 17:13에 한 번 돎. 17:21 집 PC 실패는 윈도우에 `fcntl`이 없어서임 |
| radar-ko | 집 PC가 11:37에 실패. 막는 시간을 지나며 표시가 지워져 19:13에 풀림 |
| src-ledger, wealth-perf, silicon-index | 11:38~11:39 넘김에 답 없음. 작은 자리에서 17:05~17:32에 돎 |
| wealth-co-need | 13:29부터 기다리다 17:28에 작은 자리에서 돎 |
| report-gpt-fetch | 11:32부터 기다림. 그 뒤 풀려 19:34에 집 PC에서 돎(풀린 시각은 못 봄) |
| backup-repos | 집 PC 문제 아님. 09:00에 풀린 뒤에도 heavy, 250MB, priority 0이라 계속 짐. **오늘 백업이 아직 안 됨** |

'짐' 횟수는 되찾은 뒤 큰 자리에서 시작한 회차 가운데 정렬 값이 이 작업보다 앞섰던 것입니다. 나머지 회차는 거의 모두 `starve_min`이 있는 작업이라 역시 앞섰을 수 있습니다.

큰 자리는 11:44~17:45의 361분 가운데 약 310분을 작업이 쥐었습니다. fund-daily 91분(두 번 모두 실패), prices-swap-test 40분(시간 초과), api-exec 37분이 큰 몫입니다.

## 고칠 안 (실행하지 않음, 신선도 스레드 몫)
1. **권함: `home_tried`에 기한을 둡니다.** 집 PC가 답하지 않은 작업(`no_claim`)은 `took_back`에서 30분이 지나면 다시 묻습니다. 집 PC에서 실패한 작업(`home_failed`)은 지금처럼 서버에 둡니다. 두 경우를 가르려면 `pending`에 까닭을 적고, 1158줄과 1171줄에서 표시를 이어 담을 때 `took_back`과 까닭도 함께 옮겨야 합니다. 바로 다시 묻는 것이 아니어서 finance-map의 되풀이는 30분에 한 번으로 묶입니다.
2. **되찾은 작업에 굶음 규칙을 줍니다.** `took_back`에서 120분이 넘으면 `starved`와 같은 차례(-1)로 올립니다. 작업마다 `starve_min`을 넣지 않아도 됩니다. backup-repos는 되찾은 작업이 아니니 `starve_min` 1500을 따로 넣습니다.
3. **집 PC에서 못 도는 작업을 `plan.json`에서 뺍니다.** runner-journal(서버 journal이 있어야 함), disk-watch와 wealth-diary(`fcntl`), ui-probe-market(`playwright` 없음)입니다. 지금은 실패한 뒤 되찾아 1번과 같은 자리에 갇힙니다.

- 덤: `seat_lag.py`는 작업표의 줄에 맞는 상태 파일만 읽게 하면 유령 셋이 사라집니다.
- 급히 풀 때: 지금 갇힌 작업의 상태 칸에서 `home_tried`만 지우면 1번을 넣기 전에도 집 PC로 갑니다. 상태 잠금을 잡고 서버에서 해야 합니다.
