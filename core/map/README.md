# 금융 앱 노선도

화면은 https://seoks.app/map/ (잠김, 다른 금융 앱과 같은 비밀번호). 내용은 비공개 장부 `finance-map/`에만 있고 이 저장소에는 코드만 있다. 주인은 「금융 앱 노선도 관리하기」 스레드.

## 로직을 바꿨으면 여기에 알린다
금융 앱의 로직, 자료 원천, 앱 사이 연결을 바꾸거나 새 앱을 만들면 **코드와 같은 커밋에** `core/map/inbox/YYYYMMDD-HHMM-<앱>.json` 하나를 넣는다.

```json
{"app": "pb", "what": "무엇이 바뀌었나 한 문장", "why": "왜 바꿨나 한 문장", "file": "core/pb/policy.py", "by": "바꾼 스레드 이름", "live": true}
```
- `app`은 앱 이름표: radar research chart ta fund top100 etf guru future brief seoko regime wind criteria stance pb ports acct alert. 새 앱이면 새 이름을 적는다. pb는 석스 콜이다. 자산관리사의 계좌별 추천(`core/wealth/acct*.py`, `wealth/pb.js`)은 acct, 추천 포트 넷은 ports로 적는다.
- 이 폴더는 공개다. 계좌, 보유, 가족, 연금 같은 개인 사정은 적지 않는다.
- 여러 건이면 `[{…}, {…}]`로 한 파일에 담는다. `app`에 앱 이름을 한글로 적어도 된다.
- `live`는 지금 켜졌으면 true, 만들기만 했으면 false.
- 공개 저장소다. 보유 종목, 비중, 금액, 계좌, 가족 이야기는 적지 않는다.

잊어도 근거 코드가 바뀐 것은 서버가 스스로 알아챈다. 다만 왜 바꿨는지는 알림에만 남는다.

## 바뀐 것이 화면에 닿는 길
1. 서버 작업 `finance-map`이 금융 코드, 알림, 가판대 등록이 바뀌면 돈다(예비로 30분마다).
2. `build.py`가 연결을 코드와 대조하고, 근거 코드의 지문을 앞과 비교하고, 지금의 답을 다시 읽는다.
3. 바뀐 칸은 '설명을 다시 확인하고 있습니다'로 보이고, 고칠 일감이 장부 `finance-map/todo.json`에 쌓인다.
4. 주인 스레드가 원본 `finance-map/map.json`을 고치고 그 칸의 `checked`에 때(2026-12-25T09:10+09:00)를 찍으면 표시가 풀린다.

## 앱 담당은 일을 시작할 때 이것부터 읽는다
비공개 장부 main의 `finance-map/apps/<앱 이름표>.md`. 내 앱에 걸린 바뀐 것, 고칠 것(끊긴 곳과 약한 곳), 받는 것과 넘기는 곳이 한 장에 있다. 화면에서는 노선도의 그 앱을 누르면 아래에 나온다.

## 앱이 읽는 법
장부 `finance-map/out.json`. `nodes[].weight`가 중요도다: `direct` 바로 받아 쓰는 앱, `all` 멈추면 함께 흔들리는 앱, `goal` 계좌 추천에 닿는지. `nodes[].stage`가 위치, `holes`가 끊긴 곳이다.
