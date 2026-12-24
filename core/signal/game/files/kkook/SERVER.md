# 꼬옥! 이불공방 서버에 올리기 (v1.1.1, 로그인과 순위)

아이디와 비밀번호만 받는다. 이름, 이메일, 나이는 받지 않는다. 비밀번호는 scrypt 해시로, 기기 열쇠는 sha256 해시로만 둔다. 딸린 꾸러미는 없고 Node 22 이상이면 된다.

12/24 20:27 서버에 올라감. 설치 대본은 허브 main의 `core/game/deploy/20261224-kkook-v1.1.0.sh`와 `20261224-kkook-addr.sh`, 앞 화면은 `/opt/game/kkook/www.bak.1224-202511`. 다음 판도 이 대본을 고쳐 쓴다.

## 자리
| 무엇 | 어디 |
|---|---|
| 화면 `app/` | `/opt/game/kkook/www` (지금 자리를 바꿔 넣기) |
| 서버 `server/` | `/opt/game/kkook/server` |
| 기록 | `/opt/game/kkook/data` (사용자 kkook, 700, 웹에 내보내지 않음) |
| 서비스 | `server/deploy/kkook.service`, 127.0.0.1:18400 (비어 있는지 확인하고 `core/runner/ports.md`에 적기) |
| 주소 | `kkook.seoks.app`, 그 전까지 `kkook.3-34-169-45.sslip.io` (`server/deploy/caddy-block.txt`) |
| 드라이브 | `server/deploy/kkook-drive.sh`를 `/usr/local/sbin/kkook-drive`로 두고 `kkook-drive.timer`가 10분마다 root로 돌린다. `AI/Seoks App/꼬옥 기록`에 아이디별 기록, 점수 기록, 이번 주 순위 |

쿠키 이름은 `kkook_s`이고 이 주소에서만 쓴다. 브라우저 저장 이름은 모두 `kkook`으로 시작한다.

## 차례
1. 사용자 kkook과 폴더를 만들고 `app/`과 `server/`를 넣는다. `node -v`가 22 이상인지 본다.
2. 서버에서 `node --no-warnings server/test.js`를 돌린다. 빈 임시 폴더로 시험하고 스스로 지운다(41개 모두 맞음).
3. 서비스를 켜고 `curl 127.0.0.1:18400/health`를 본다.
4. Caddy 블록을 더한다. DNS가 아직 없으면 sslip 주소만 먼저 넣는다.
5. 새 주소를 확인한 뒤에만 `game.seoks.app/kkook/`을 `server/move/index.html` 한 장으로 바꾼다. 이 쪽은 그 기기에 남은 이름표 기록을 주소의 # 뒤에 담아 새 주소로 넘긴다. 받는 주소는 `kkook.seoks.app`이므로 DNS가 되기 전에는 바꾸지 않는다. 그동안 옛 주소에서는 새 판도 로그인 없이 이름표로 돌아간다.
6. `kkook-drive.sh`를 `/usr/local/sbin/kkook-drive`로 넣고 타이머를 건다. root 서비스가 표를 만드는 kkook과 rclone 설정이 있는 seoks를 이어 준다. 두 번 올려도 같은 시트 셋만 고쳐지는 것을 확인했다(12/24).

## 확인할 것
- 새 아이디를 만들고, 브라우저를 껐다 켜도 들어와 있는지
- 2분 겨루기 한 판 뒤 순위에 오르는지, 드라이브 표에 그 판이 있는지
- `https://주소/data/`와 `/server/`가 404인지
- 확인에 쓴 아이디는 `node server/admin.js /opt/game/kkook/data delete <아이디>`로 지운다(서비스를 켠 채로 됨, kkook 사용자로)

## 비밀번호를 잊었을 때
들어와 있는 기기가 있으면 「누가 놀까?」의 연필에서 바꾼다. 아이디도 같은 곳에서 바꾸고 기록은 그대로 남는다. 없으면 `node server/admin.js /opt/game/kkook/data reset <아이디>`가 새 비밀번호를 한 번 보여 준다.

## 가져다 쓴 것
- 명화 탐정: 비밀번호 해시(scrypt)와 기기를 기억하는 열쇠 방식
- 구구탑: node:sqlite 기록, Caddy 뒤에서 접속 주소를 세어 막는 방식
- 드라이브: 이미 서버에 있는 rclone 연결 `seoks-drive:`

공개 저장소이므로 아이들 아이디, 기록, 비밀번호는 여기에 올리지 않는다.
