# 시합: 쌓는 것이 그냥 묻는 것보다 나은가
규칙은 `RULES.md`, 채점은 `contest.py`, 매주 묻는 일은 `ask.py`. 네 자리(단순 기준, 그냥 묻기, 잘 묻기, 쌓은 것까지)의 답을 미국 장이 열리기 전에 잠그고 20거래일 뒤에 채점한다.

- 매주 토요일 저녁 `python3 core/contest/ask.py run`: 문제지, 그날의 공시 목록(`now.py`, SEC_UA 필요), 네 자리의 답, 잠그기까지. 끝난 자리는 다시 묻지 않으므로 같은 명령을 또 돌려도 된다.
- 첫 문제지는 2027-01-02. 그 앞의 주는 저절로 `practice/`에 쌓이고 성적에 들어가지 않는다. 따로 연습할 때는 `--root`를 다른 폴더로. 물음만 보려면 `--dry`(API를 부르지 않음). 답과 기록은 `data/`에 쌓이며 고칠 수 없다.
- 시험: `python3 core/contest/contest.py test`, `python3 core/contest/test_ask.py`. 채점: `python3 core/contest/contest.py score --hub .`
- API는 자리 셋에 한 번씩만 부른다(misc 칸). 세 자리는 모델, 도구, 힘이 같고 자료만 다르다. 예산 규칙이 모델을 낮추면 묻지 않고 멈춘다. 모델이 답을 거절해도 다른 모델로 넘기지 않는다.
- `ask.py`의 지시문이나 주는 자료를 바꾸면 새 선수로 치고 처음부터 센다.
- 보유 종목과 비중은 어느 자리에도 주지 않는다. S&P 500 과거 명단 `sp500/members_history.csv`는 명단이 바뀌면 줄을 더한다.

## 서버 작업(12월 25일 석스님이 "켜기"를 고르심, jobs.json은 지휘 본부가 고침)
```json
{"name": "contest-week", "lane": "slow", "repo": "hangseokemail-spec.github.io", "where": "server", "cron": ["20 19 * * 6", "20 19 * * 0"], "env_opt": ["SEC_UA", "ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY_B"], "cmd": ["python3 core/contest/ask.py run"], "timeout_min": 180, "mem_mb": 200, "mem_src": "추정", "commit": {"paths": ["core/contest/data", "core/contest/practice"], "message": "시합: 이번 주 답 잠금 {kst_date}(서버)", "always": true}}
```
일요일 회차는 토요일에 끝나지 않은 자리만 채운다. pb-board의 토요일 18:40 회차 뒤에 돌도록 19:20으로 둔다.
