# 종이비행단 v1.0.4 서버 설치

주소 https://plane.seoks.app (DNS는 석스님이 넣으신 뒤), 그 전에는 임시 주소 https://plane.3-34-169-45.sslip.io. 우르릉 사냥단 서버를 가져다 고쳤고 딸린 꾸러미가 없다(Node 22 이상, node:sqlite).

| 무엇 | 어디 |
|---|---|
| 화면 | `/opt/game/plane/www` (저장소의 `app/`) |
| 서버 프로그램 | `/opt/game/plane/server`, 사용자 `plane`, 서비스 `plane.service`, 127.0.0.1:18420 |
| 기록 | `/opt/game/plane/data/plane.db` (하루 한 번 사본) |
| 쿠키 | `plane_s` (400일), 브라우저 저장 이름은 모두 `plane.`으로 시작 |
| 드라이브 | `AI/Seoks App/종이비행단 기록` 시트 셋, 10분마다, 바뀐 것이 있을 때만 |

설치는 `install.sh` 하나로 끝난다(root). 파일을 받은 뒤 지문을 맞춰 보고, 서버 시험 42개가 모두 맞아야 다음으로 간다. Caddy는 다른 주소들의 응답이 앞뒤로 똑같을 때만 남기고, 다르면 되돌린다.

## 기록과 점수
- 저장하는 것은 아이디(별명), 비밀번호(scrypt), 한 판 기록뿐이다. 진짜 이름이나 메일은 받지 않는다.
- 점수 셈은 `score.js` 하나다. 화면(`app/score.js`)과 서버(`server/score.js`)가 같은 파일이어야 하고, 서버가 받은 기록으로 점수를 다시 셈해 저장한다. 고칠 때는 둘을 함께 바꾼다.
- 거르는 것: 너무 빨리 깬 판, 날아간 시간에 견줘 너무 많은 적이나 색종이, 없는 판.
- 1.0.4: 동물 점수는 한 마리 평균(90점)이 아니라 그 판, 난이도, 시간에 나올 수 있는 가장 큰 값(`Score.most`)으로 거른다. 전에는 복어 한 마리만 잡은 판이 버려졌다. 끝없이 날기에서 첫 보스를 이긴 뒤 시계가 멈춰 오래 난 판이 버려지던 것도 고쳤다(`game.js`의 `S.clk`).
- 순위: 판마다, 끝없이 날기, 여덟 판을 모두 더한 점수. 각각 이번 주(월요일 0시부터)와 지금까지.

## 어른이 쓰는 도구
`sudo -u plane node --no-warnings /opt/game/plane/server/admin.js /opt/game/plane/data list | reset <아이디> | delete <아이디>`

## 되돌리기
처음 올리는 판이라 되돌릴 앞 판은 없다. 끄려면 `systemctl disable --now plane plane-drive.timer`, 주소는 `/etc/caddy/Caddyfile.bak.<때>-plane`을 되돌리고 `systemctl reload caddy`. 다음 판부터는 화면 `www.bak.<때>`, 서버 `server.bak.<때>`를 제자리로 옮기고 `systemctl restart plane`. `data`는 손대지 않는다.
