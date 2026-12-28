// 1번부터 10번까지 조금씩 어려워지게 맞추는 수. dev/meas.js 로 잰 뒤에 고친다
// mob 졸개 체력, boss 보스 수정 체력, pace 공격과 공격 사이를 쉬는 빠르기(1보다 작으면 뜸해진다), calm 한꺼번에 덤비는 상대를 줄이는 수(0보다 작으면 늘린다)
// 예고 시간과 판정은 바꾸지 않는다
// hi 는 「상」에서만 바꿔 쓰는 값
export const BAL={
 1:{mob:.8,boss:.93,pace:.6,calm:2,hi:{mob:.8,boss:.9,pace:.55}},
 2:{mob:.97,boss:1,pace:.6,calm:2,hi:{mob:.93,pace:.65}},
 3:{mob:1.25,boss:1.05,pace:2.4,calm:-1,hi:{mob:1,boss:.96,pace:.8,calm:1}},
 4:{mob:.95,boss:1,pace:.72,calm:1,hi:{mob:.85,boss:.88,pace:.5,calm:2}},
 5:{mob:1.15,boss:1,pace:1.6,hi:{mob:1.28,pace:2.6,calm:-1}},
 6:{mob:1.05,boss:1,pace:1.25,hi:{mob:1.15,pace:1.8,calm:-2}},
 7:{mob:.93,boss:.95,pace:.6,calm:1,hi:{mob:.93,boss:.9,pace:.75,calm:0}},
 8:{mob:1,boss:1,pace:1,hi:{mob:1.03,boss:.97,pace:1}},
 9:{mob:1.38,boss:1.15,pace:4,calm:-5,hi:{mob:1.37,boss:1.11,pace:5,calm:-5}},
 10:{mob:1.03,boss:1.02,pace:1.25,hi:{mob:1.03,boss:1.02,pace:1.2}}};
