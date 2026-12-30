# 시험 도구
- `ST=4 node dev/bot.js gaon 420 .75` 스스로 한 판 하기. 싸움터마다 시각과 다친 수, 끝나면 점수가 나옵니다. 마지막 수는 연속기를 쓰는 비율(0.3이면 서투른 사람).
- `ST=4 node dev/bot.js gaon 420 .75 0.2,40` 장면 사진도 남기기(b0.jpg …, end.jpg)
- `ST=4 node dev/see.js woong 45 out.jpg 1` 45미터 자리에서 1초 뒤 사진, 45 대신 boss 면 보스방
- `VP=956x440 LOOK=1 TRACE=t.json SEED=7` 가로에서 영웅 키와 수정 위끝, 단추와 겹침을 재고 장면마다 적습니다. SEED 는 난수를 고정합니다.
- `GD=폴더` 로 볼 앱 폴더를 바꿉니다. playwright 와 크로미움이 있어야 합니다.
- `cover.js <이름>`: 보스 몸이 영웅을 얼마나 가리는지 34번 재서 보이는 몫을 적는다. `ST=6 LV=15 SEED=7 GD=<앱 폴더>`
