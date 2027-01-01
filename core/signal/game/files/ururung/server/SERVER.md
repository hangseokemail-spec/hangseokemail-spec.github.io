# 우르릉 사냥단 v0.7 서버 설치

주소 https://ururung.seoks.app (DNS는 석스님이 12/24에 등록), 임시 주소 https://ururung.3-34-169-45.sslip.io. 꼬옥! 이불공방 서버를 본떴고 딸린 꾸러미가 없다(Node 22 이상, node:sqlite).

| 무엇 | 어디 |
|---|---|
| 화면 | `/opt/game/ururung/www` (저장소의 `app/`) |
| 서버 프로그램 | `/opt/game/ururung/server`, 사용자 `ururung`, 서비스 `ururung.service`, 127.0.0.1:18410 |
| 기록 | `/opt/game/ururung/data/ururung.db` (하루 한 번 사본, 14일치) |
| 쿠키 | `ururung_s` (400일), 브라우저 저장 이름은 모두 `ururung_`로 시작 |
| 드라이브 | `AI/Seoks App/우르릉 기록` 시트 셋, 10분마다, 바뀐 것이 있을 때만 |

설치는 `install.sh` 하나로 끝난다(root). 파일을 받은 뒤 지문을 맞춰 보고, 서버 시험 59개가 모두 맞아야 다음으로 간다. Caddy는 다른 주소들의 응답이 앞뒤로 똑같을 때만 남기고, 다르면 되돌린다.

## 기록과 레벨
- 저장하는 것은 아이디(별명), 비밀번호(scrypt), 한 판 기록, 고른 갈래와 꾸미기뿐이다. 진짜 이름이나 메일은 받지 않는다.
- 레벨은 따로 저장하지 않고 한 판 기록에서 셈한다(`run.js`의 apply, 화면의 `xp.js`와 같음. 시험이 둘을 맞대어 본다). 그래서 레벨 셈을 바꾸면 모두에게 똑같이 다시 매겨진다.
- 난이도: 화면은 곱하기 전 점수와 `df`(0 하, 1 중, 2 상)를 보내고, 서버가 0.7, 1, 1.3을 곱해 `score`에 담는다. 등급은 곱하기 전 점수로 매긴다. `df`가 없는 옛 화면의 기록은 중이다. 「빨리 깨기」 순위에서는 하를 뺀다.
- 끼운 스킬 둘은 고른 것(`pick`)의 `eq`에 담는다. 아직 배우지 않은 스킬은 거른다. 배운 스킬은 따로 저장하지 않고 깬 기록에서 셈한다(1, 3, 5, 8번).
- v0.7을 처음 켤 때 `plays` 표에 `df` 칸을 더한다(기본값 1). 그 직전 사본이 `data/backup/before-v0.7.db`에 한 번 남는다.
- 거르는 것: 곱하기 전 33,500점 넘는 판(그래서 순위 최고점은 하 23,450, 중 33,500, 상 43,550), 1분보다 빨리 깬 판, 없는 스테이지, 싸움터 하나에 8초보다 빠른 그만둔 판. 등급은 서버가 점수로 매긴다.
- 순위: 스테이지와 영웅마다 점수, 빨리 깨기(이번 주와 지금까지), 그리고 모두 더한 점수.

## 어른이 쓰는 도구
`sudo -u ururung node --no-warnings /opt/game/ururung/server/admin.js /opt/game/ururung/data list | reset <아이디> | delete <아이디> [지울 판 수]`
`delete`는 판 수를 적기 전에는 지우지 않고 몇 판이 지워지는지 알려 준다. 지우기 바로 앞에 `data/backup/before-delete-…db`를 남긴다. `reset`은 모든 기기에서 내보낸다.

## 되돌리기
화면은 `mv www www.bad && mv www.bak.<때> www`, 서버는 `server.bak.<때>`를 같은 방법으로 돌리고 `systemctl restart ururung`. 주소는 `/etc/caddy/Caddyfile.bak.<때>-ururung`을 되돌리고 `systemctl reload caddy`. 
v0.6 서버로 되돌릴 때는 자료도 함께 되돌린다. 옛 서버는 칸 열다섯 개에 맞춰 적기 때문에 `df` 칸이 남아 있으면 새 기록이 들어가지 않는다. 서비스를 멈추고 둘 가운데 하나를 고른다.
- v0.7에서 쌓인 기록을 남기려면 `sqlite3 ururung.db 'ALTER TABLE plays DROP COLUMN df'`. 곱한 점수가 그대로 남으니 상과 하의 기록이 섞인 순위가 된다. 33,500점 넘는 기록도 그대로 있다.
- 옮기기 전으로 돌아가려면 `backup/before-v0.7.db`를 `ururung.db` 자리에 놓는다. 그 뒤의 기록은 없어진다.

모두 끄려면 `systemctl disable --now ururung ururung-drive.timer`.

## 시험용 주소 (12/31, 석스님 "ㅇㅇ그래 시험용 서버에 올려봐")
- https://ururung-test.seoks.app (임시 https://ururung-test.3-34-169-45.sslip.io). 폴더 `/opt/game/ururung-test`, 사용자와 서비스 `ururung-test`, 127.0.0.1:18411. 기록은 따로 쌓이고 드라이브에 적지 않는다. 쿠키와 브라우저 저장은 주소가 달라 섞이지 않는다. 열 스테이지가 모두 열려 있다.
- 설치와 새 판: `install-test.sh` 하나(root). 만드는 법 `bash dev/mktest.sh <커밋> > install-test.sh`.
- 걷어내기: `systemctl disable --now ururung-test`, Caddyfile에서 `ururung-test.` 묶음을 지우고 `systemctl reload caddy`.
