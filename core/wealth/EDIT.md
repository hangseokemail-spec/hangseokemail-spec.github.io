# 자산관리사: 계좌 종목 직접 편집 (만드는 이: 아스트라)
기준 코드: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/1198a98e3281d8779ce02aa1d16e52e49239d428/<경로>
공개 저장소다. 실제 보유 종목, 금액, 가족 이름을 코드, 주석, 시험에 적지 않는다(시험은 AAA, BBB).

## 목표
석스님이 아이패드와 아이폰에서 계좌의 종목을 눌러 바로 고친다. 단추를 여러 번 거치지 않는다("그 글 누르면 알아서 편집되게").
성공: 수량, 평단가, 현금을 누르면 그 자리에서 입력칸이 되고, 엔터나 바깥을 누르면 저장된다. 종목을 더하고 뺄 수 있다. 잘못 고치면 한 번에 되돌린다. 고친 뒤 총액, 성적, 은퇴 목표가 사라지거나 틀어지지 않는다.

## 서버 core/wealth/book.py
1. check_post: kind 'edit'. 본문은 넷 가운데 하나만.
   - {account, kind:'edit', ticker, name, cur, was:{qty,avg}|null, now:{qty,avg}|null}  was=null 더하기, now=null 빼기. qty>0, avg는 null 가능(있으면 >0).
   - {account, kind:'edit', cash:{cur:'KRW'|'USD', was:숫자|null, now:숫자(0 이상)}}
   - {account, kind:'edit', undo:'<eid>'}
   모양이 틀리면 Reject. source는 늘 'edit'(SOURCES에 더함).
2. apply_post: 잠금 안에서 was가 지금 장부와 다르면 Reject('다른 곳에서 먼저 바뀌었습니다. 새 값을 보고 다시 고쳐 주세요.'). 견줄 때 avg는 소수 4자리로 반올림, 현금은 없는 통화와 0을 같게 본다. undo는 거울 changes에서 eid를 찾아 앞뒤를 뒤집은 op로 푼 다음, 지금 값이 그 변경의 after와 같을 때만 적용. 이미 되돌린 eid, 되돌리기 줄 자체는 Reject.
   작업 줄(ops)에는 이미 풀린 절대값을 적는다(장부 쪽 sync와 _replay가 apply_op만으로 같은 결과를 내게. 두 번 적용돼도 같은 값). eid는 os.urandom으로 만들어 op에 넣는다.
3. apply_op: kind 'edit'은 그 한 줄이나 그 통화 현금만 절대값으로 바꾸고 나머지 줄, 순서, 이름은 그대로. change에 eid, edit:{ticker,name,cur,before,after} 또는 edit:{cash:'KRW',before,after}, 되돌리기면 undo_of를 넣는다. 현금만, 평단가만 고치면 diff는 [].
4. 현금을 확인한 때: 계좌에 cash_at을 둔다. edit(어느 종류든)와 cash가 든 replace, delta는 cash_at=when. 그 밖에는 건드리지 않는다. (표에 현금이 함께 보이므로, 종목만 고쳐도 그때의 현금을 확인한 것으로 본다.) daily()도 updated와 함께 cash_at을 옮긴다.
5. core/wealth/acct.py cash_said(L, a, again): cash_at이 있는 기록은 그때를 쓰고 앞과 같은 금액이어도 '되풀이'로 버리지 않는다(같은 cash_at은 한 번만, again 목록에는 넣지 않음). cash_at이 없는 옛 기록은 지금 그대로. 이 고침이 없으면 수량을 고친 계좌의 현금이 옛것이 돼 은퇴 목표 칸이 사라진다.
6. core/wealth/duel.py load_books: undo_of가 있는 줄과 그것이 가리키는 eid 줄은 둘 다 건너뛴다(고쳤다 되돌린 것이 사고판 것으로 세어지지 않게). 계좌별 이어짐 검사는 그대로 통과해야 한다. changes.jsonl을 읽는 다른 곳(acct.py 256행 근처)도 같은지 보고 필요하면 맞춘다.

## 화면 wealth/look/view.js, look.css, look.js, app.js, book.js
1. 계좌 탭 왼쪽 「지금 담은 것」의 전환 단추를 셋으로: 「종목별」「ETF 안의 회사까지」「수량과 평단가」(data-look 0, 1, 2). 2를 고르면 원, 범례, 과거 성과 자리에 편집 표가 온다. 「종목별」 범례의 종목을 누르면 그 종목 줄로 편집 표가 열린다(계좌 탭에서만. 원 조각을 누르는 강조는 그대로).
2. 표: 종목(이름과 작은 티커) | 수량 | 평단가 | 평가액. 그 아래 현금(원), 현금(달러) 두 줄, 맨 아래 「종목 더하기」 줄. 평가액은 고칠 수 없다. 평단가는 달러면 $, 원이면 원을 붙인다. 자료는 a.raw.holdings와 a.raw.cash. 이름은 D.L.names.
3. 수량이나 평단가 글자를 누르면 그 자리가 입력칸이 된다. inputmode=decimal, 글자 16px 이상(아이폰이 화면을 키우지 않게), 누르는 자리 높이 44px 이상, 값이 모두 골라진 상태. 엔터와 바깥 누르기는 저장, Esc는 취소, 값이 같으면 아무 일도 하지 않는다. 쉼표를 받아들인다. 칸이 비거나 0 이하이면 저장하지 않고 앞 값으로. 고치는 줄에만 「이 종목 빼기」가 보인다(누를 때 blur 저장이 먼저 일어나지 않게 pointerdown 막기).
4. 수량이나 평단가가 앞 값의 10배를 넘거나 10분의 1보다 작으면 저장 전에 그 줄 아래에서 한 번 묻는다: 「120주를 1,200주로 바꿀까요?」 [바꾸기] [그대로 두기].
5. 저장 뒤 표 위에 한 줄: 「AAA 수량을 120주에서 125주로 고쳤습니다.」 [되돌리기]. 이 줄은 B.changes에서 이 계좌의 가장 나중 edit(되돌린 것 제외, 7일 안)으로 그려서, 앱을 닫았다 열어도 남는다. 되돌리면 「되돌렸습니다.」
6. 종목 더하기: 누르면 이름이나 티커 입력칸, 후보 다섯(env.search: app.js가 searchAssets로 넘김), 고르면 수량과 평단가 칸, 「넣기」. 후보에 없으면 영문 티커 1~6자는 그대로 넣을 수 있게(통화 USD, 이름은 티커). 이미 있는 종목을 고르면 그 줄의 수량을 고치게 보낸다.
7. 보내기는 env.edit(body): app.js에서 postBook 뒤 syncBook, 화면 다시 그림. 실패하면 outbox에 넣지 않고 앞 값으로 돌리고 까닭을 표 위 한 줄로 보인다. 보내는 동안 그 칸만 흐리게, 겹쳐 보내지 않는다.
8. 5초마다 도는 tick()과 render가 고치는 중인 입력칸을 지우지 않게. even()은 st.look이 2면 다른 계좌까지 그리다 입력칸을 지우지 않게.
9. 현금만 있거나 텅 빈 계좌(account()의 cash(a) 갈래, app.js frontAccs에서 빠지는 계좌)에서도 표를 열 수 있게. 마지막 종목을 빼도 계좌가 왼쪽 목록에 남아 되돌릴 수 있어야 한다(frontAccs에 a.server 계좌를 모두 넣어도 됨).
10. 금액 가리기가 켜져 있으면 수량, 평가액, 현금은 •••. 누른 칸만 값이 보인다.
11. 글은 짧은 한국어 존댓말. 줄 중간 // 주석 금지. 새 라이브러리 금지. 화면 모양은 지금 표(.mvt, .past, .hd .sw)의 선, 글자, 색을 따른다. 1180x820과 1366x1024에서는 표가 왼쪽 칸 안에서만 스크롤되고 화면 전체는 넘치지 않는다. 390x844에서는 가로로 넘치지 않는다.
12. 바꾼 파일의 ?v= 꼬리표를 올린다(부르는 쪽까지 모두 같은 판으로).

## 시험
core/wealth/test_book.py, test_acct.py, test_duel.py에 더한다: 고치기, 더하기, 빼기, 현금, was 어긋남, 되돌리기와 두 번 되돌리기, 서버 거울과 장부 sync 결과가 같음, 수량을 고친 뒤에도 worth()가 None이 아님, 고쳤다 되돌린 줄이 duel 매매로 안 세어짐.
