// 1번부터 10번까지 조금씩 어려워지게 맞추는 수. dev/meas.js 로 잰 뒤에 고친다
// mob 졸개 체력, boss 보스 수정 체력, pace 공격과 공격 사이를 쉬는 빠르기(1보다 작으면 뜸해진다), calm 한꺼번에 덤비는 상대를 줄이는 수(0보다 작으면 늘린다)
// 예고 시간과 판정은 바꾸지 않는다
export const BAL={
 1:{mob:0.92,boss:0.97,pace:0.6,calm:2},
 2:{mob:0.97,boss:1,pace:0.55,calm:2},
 3:{mob:1.25,boss:1.05,pace:2.4,calm:-1},
 4:{mob:0.95,boss:1,pace:0.7,calm:1},
 5:{mob:1.15,boss:1,pace:1.6},
 6:{mob:1.05,boss:1,pace:1.2},
 7:{mob:1,boss:1,pace:0.7},
 8:{mob:1,boss:1,pace:1.05},
 9:{mob:1.15,boss:1.03,pace:2.6,calm:-2},
 10:{mob:1,boss:1,pace:1.15}};
