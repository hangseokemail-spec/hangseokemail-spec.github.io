# Seoks Daily (`/daily/`)
아침 신문이다. 로그인해야 보인다. 화면 코드만 여기 있고 글과 숫자는 비공개 장부 `seoks-ledger/daily/`에 있다. **석스님 원문, 소재 번호, 파일 이름은 판에도 이 저장소에도 넣지 않는다.**

## 나가는 길
1. 판을 장부 `daily/<날짜>.json`에 쓰고 같은 내용을 `daily/latest.json`으로 둔다.
2. 장부 main에 들어가면 서버 작업 `daily-put`이 자료 폴더에 놓고, `/api/radar/daily`가 로그인한 사람에게만 준다.
3. 되돌리기: `latest.json`을 앞 날짜의 판으로 바꾼다.

## 판의 칸
| 칸 | 담는 것 | 알맞은 길이 |
|---|---|---|
| `articles[].kick`, `h`, `dek` | 무엇에 관한 글인지, 제목(첫 화면에서 두 줄), 요지 두 줄 | 15자, 20~28자, 60~80자 |
| `ans`, `num{v,u,l}` | 답 두세 문장, 답을 받치는 숫자와 그 뜻 | 80~110자, 뜻 20자 |
| `fig{kind,t,unit,dp,src,pts}` | 그 숫자의 그림. `line`이나 `bar`, `pts`는 `[이름, 값]` | 막대는 6개까지 |
| `body[{h,p[]}]` | 소제목 넷쯤 | 모두 1,200자면 아이패드 한 화면. 넘으면 그 칸 안에서 밀어 읽는다 |
| `con`, `next[{d,t}]`, `src[{t,u}]` | 가장 센 반대 근거, 다음에 볼 날 셋, 근거 주소 | 90자 |
| `ind{h,sum,cards,out[],none,ahead[]}` | 한 줄 제목과 정리 서너 문장, 카드 다섯(`indic.py` + `why`), 방금 나온 숫자, 곧 나올 숫자 | `why` 40자 |
| `res{org,date,h,num,p[],fig,others[],split,src}` | 새 주장 하나, 다른 기관 셋이나 넷, 갈리는 곳 | 본문 600자, 기관마다 100자 |

## 도구
- `python3 core/daily/indic.py --hub . --out <파일> [--fred <폴더>]`: 지표 카드. 못 받은 값은 지난 값과 날짜로 둔다.
- `python3 core/daily/preview.py <판.json> <허브 바깥 폴더>` 뒤 `node core/ui/gate/gate.js dailyfull --dir <폴더>`: 올리기 전 검사. "통과"여야 한다.
- `node core/daily/edges.js <폴더>`: 줄 끝 글자가 단 밖으로 잘리는지 잰다. 화면 검사가 못 잡아서 따로 둔다. 실제 글을 넣은 판으로 돌려 "줄 끝 넘침 0"이어야 한다.
