# 스테이지 만드는 법 (v0.5)

스테이지 하나는 `stages/sN.js`(자료와 장치)와 `stages/sNboss.js`(보스) 두 파일입니다. 나머지 파일은 모든 스테이지가 함께 쓰는 손맛의 바탕이라 스테이지를 만들면서 고치지 않습니다. 본보기는 `stages/s1.js`와 `stages/s1boss.js`입니다.

여는 법: 주소 뒤에 `?s=4`. 스스로 해 보는 시험: `ST=4 node dev/bot.js gaon 420 .75` (영웅 gaon, woong, cho).

## 자리와 단위
- 길은 -z 쪽으로 뻗습니다. `u=-z`는 들머리에서 걸어온 미터입니다. 길 가운데는 `cx(z)`, 반폭은 `hw(z)`입니다.
- 길 반폭 2.5, 싸움터 반폭 5~6, 보스방 반지름 12(`BR`), 방 가운데 `BC`. 카메라와 단추는 고정입니다.
- 시간은 모두 초입니다. 여러 번 때리는 간격은 음악의 16분음 `S16`(0.102초)의 배수로 둡니다.

## stages/sN.js 가 내보내는 것
```js
export default{
 no:4, name:'달빛 갯벌',
 files:['gate','jar','crab','jelly'],   // assets/<이름>.js 가운데 쓰는 3D. gate와 jar는 꼭
 par:300,                               // 점수의 기준 시간. 300 그대로 둡니다
 curve:u=>2.4*Math.sin(u/15),           // 길이 굽는 모양(미터)
 door:155.5, spring:149, mid:88,        // 보스방 문, 약수터, 풍경이 바뀌는 곳(안 바뀌면 999)
 midGate:false,                         // 풍경이 바뀌는 곳에 돌문을 세울지
 zones:[{a:13,b:28,w:5.2,n:'이름',waves:[[['crab',6,.8,'blob']], ...], gift:1}, ...], // 넷
 jars:[[8,-1], ...],                    // [u, 어느 쪽]
 look:{a:{...}, b:{...}},               // 풍경 둘. b는 없어도 됩니다
 dress(W){},                            // 소품 심기
 kinds:['crab','jelly'],                // 미리 데워 둘 졸개 이름 전부
 boss:()=>new Boss, bossName:['꾸미는 말','이름'], bossSay:'첫 안내 한 문장', wonSay:'여덟발이가 친구가 됐어요',
 reset(){}, walk(u,dt,once){}, enter(i){}, upd(dt,u,once){}, swing(p,r){}, bossOn(b){}, king(spawn,m){}, tick(W,dt,t,pu){}, warm(){}, cap:3
}
```
- `waves`의 한 줄: `[졸개, 몇 마리, 크기, 서는 모양, 몇 초 늦게]`. 모양은 blob front back left right lanes sides ring.
- 갈고리: `reset` 판이 시작될 때(ENV와 제 변수를 여기서 처음 값으로), `walk` 싸움터 사이를 걸을 때 매 장면, `upd` 놀이 중 매 장면, `enter` 싸움터에 들어설 때, `swing` 영웅이 휘두를 때, `bossOn` 보스전이 시작될 때, `tick` 그리기 전 매 장면, `warm` 장치의 3D와 이펙트를 한 번씩 꺼내 두는 곳(안 하면 처음 나올 때 멈칫합니다).
- `cap`은 한꺼번에 공격을 준비하는 졸개 수(3, 많아도 4)입니다.
- `look` 한 벌: floor와 side(`assets/t_이름.webp`의 이름 또는 캔버스를 돌려주는 함수), form(`hill` 둔덕, `wall` 벽, `shore` 물가, `cliff` 벼랑), mist(leaf spark snow ember fire foam), top mid bot(하늘 위, 가운데, 아래), fog, sun, si(해 세기), hs hg hi(둘레 빛 위, 아래, 세기), near far(안개), lamp(어두운 곳에서 영웅을 비추는 등), floorTint sideTint.
- 소품: `W.rows(어디서,어디까지,간격,(i,u,쪽,수,수)=>…)`로 자리를 모아 `W.put(이름이나 Mesh, 높이, [{u,x,y,s,r}])`로 한 번에 심습니다. `W.round(n,f)`는 보스방 둘레, `W.glow([[x,y,z]],색)`은 박에 맞춰 숨 쉬는 빛점, `W.tufts(색)`은 풀포기입니다. 따로따로 그리는 물체는 한 화면에 30개 안으로 합니다.

## 바닥 사정 ENV
`import {ENV} from '../state.js'`. grip 영웅이 멈추는 힘, sp 영웅 빠르기, drag 몬스터가 밀리다 멈추는 힘, kb 밀려나는 힘, grav 몬스터가 떨어지는 힘. 모두 1이면 1번과 똑같습니다. `grip`과 `sp`는 되도록 1로 둡니다(조작감이 달라집니다). 판이 시작될 때 저절로 1이 되니 `reset`이나 `upd`에서 바꿉니다.

## 졸개
```js
import {reg} from '../mobs.js'; import {hop,dash,gun,leap,swipe} from '../brains.js';
reg('crab',{m:'crab',hp:48,tint:'#ffffff',think:swipe({reach:2.3,r:2.1,T:.85,rest:1.2})});
```
- `m`은 `files`에 넣은 3D 이름, 또는 `mk:()=>Object3D`(직접 만든 모양, 바닥이 0, 높이는 저절로 맞춤). hp, tint(곱하는 색), fly(나는 높이), heavy(무거움), big(왕), drop(하늘에서 떨어지는 높이), r(몸 반지름), `cr:[크기,x,y,z]`(보랏빛 수정 자리, 0이면 없음. 몸 높이가 1일 때의 자리).
- 고리: `init(m)`, `think(m,dt,d,a)`(d 영웅까지 거리, a 영웅 쪽 방향), `guard(m,from,big,up)`(참이면 85% 막음), `take(m,dmg,yaw,kb,up)`(고친 피해를 돌려줌, false면 안 맞음), `free(m)`(친구가 될 때), `gone(m)`, `tick(m,dt,rdt)`(그리는 자리 `m.b`를 마지막에 만질 수 있음).
- 상태: `m.st`는 go, aim(예고), 저마다의 것, calm(친구가 됨). `m.w`에 예고 표시를 넣으면 맞아서 끊길 때 함께 사라집니다. `m.open=초`를 주면 그동안 1.5배로 맞습니다.
- 버릇: `hop` 폴짝 와서 제 둘레 치기, `dash` 줄 돌진(나는 것도 됨), `gun` 쏘기, `leap` 뛰어올라 찍기, `swipe` 부채꼴 후리기. 값과 뜻은 `brains.js`에 적혀 있습니다. 새 버릇을 쓰면 `stages/sN.js` 안에 둡니다.
- 1번 졸개 mob(도톨이) roll burr(밤톨이) bat toad도 `files`에 3D를 넣으면 그대로 씁니다. 되풀이로 느껴지지 않게 한 스테이지에 하나까지만 섞습니다.

## 공격과 장치
- 예고 표시: `X.fx.warn('circle',자리,0,반지름,0,초)`, `('line',자리,방향,폭,길이,초)`, `('fan',자리,방향,반지름,0,초)`. 주황은 곧 맞을 바닥에만 씁니다.
- 묶음: `blastSoon(자리,반지름,초,{foes,k,on,hero})`, `lineSoon(자리,방향,길이,폭,초,{n,gap,foes,draw,on})`, 우리 편 폭발 `blast(자리,반지름,피해,{…})`. 예고와 판정과 물체가 한 묶음이라 보스의 공격이 끊기면 함께 사라집니다. 상대의 예약은 꼭 `late(초,f)`나 `lateRun(초,매장면,치우기)`로 합니다.
- 날아오는 것: `shoot(자리,방향,{sp,mk,life,dmg,back,onFoe,on})`. 영웅이 휘두르면 저절로 되받아쳐 가까운 상대에게 갑니다.
- 놓인 물건: `X.props.push({p:자리, r:크기, m:3D, strike(from){…}})`. 영웅이 휘두르거나 스킬이 지나가면 `strike`가 불립니다. 치우려면 `X.scene.remove(o.m)` 하고 목록에서 뺍니다. 새 판이면 저절로 치워집니다.
- 글과 소리: `say('한 문장',초)`, `shout('짧게',색)`, `num(자리,'글',색,크기)`, `saved('알아맞혔을 때')`(점수도 오름), 소리는 `S.heavy S.crack S.whoosh S.warn S.jar S.roar S.wind S.rock S.fire S.pop S.perfect`.

## 보스
```js
export class Boss extends Guard{
 constructor(){super({model:X.M.octo.scene,h:5,r:1.75,parts:[{n:'왼쪽',ang:1.2,at:[-1.6,2.2,.8]},…],hp:980,pats:['a','b']})}
 attack(k,d,a){ this.t=2.4; /* 이 공격이 걸리는 시간 */ this.w=X.fx.warn(…); late(1.15,()=>{…}) }
 broken(c,left){ this.pat.push('새 공격'); this.fresh='새 공격'; this.call([['crab',3,.8]]) }
 pose(dt,rdt){ /* 뼈가 없는 몸을 코드로 움직임 */ } joy(){} floor(dt){} gone(){ super.gone() }
}
```
- 수정(parts)은 셋이 기본입니다. `at`은 몸 기준 [옆, 위, 앞]. 뼈나 움직이는 몸을 따라가게 하려면 `pts()`를 다시 씁니다.
- 공략에 성공하면 `this.stun('짧은 글',3)`. 그동안 1.4배로 맞고 점수가 오릅니다. 실패해도 수정은 늘 칠 수 있어야 합니다.
- 뼈대가 있는 몸은 `clips`에 동작을 넘기고 `this.play('slam',[[동작 어디서,어디까지,몇 초]])`, `this.cycle('walk',1)`을 씁니다. 뼈대가 없으면 이 둘은 아무 일도 하지 않으니 `pose`에서 몸 `this.body`나 붙인 물체를 움직입니다.
- 바닥 밖으로 나가는 보스는 `this.free=1`, 몸이 부딪히지 않게 하려면 `this.ghost=1`.

## 지킬 기준
1. `heroes.js`의 동작, 이동, 입력, 무적, 연속기 요령을 고치지 않습니다.
2. 연속기 재사용 4.2초와 6초, 다음 단계 여유 1.15초, 회피 무적 0.35초는 그대로입니다.
3. 멈춤은 보통 20~35, 강타 60~95, 마무리 90~160, 필살 200~230밀리초.
4. 큰 빛은 0.05초에 둘, 화면 섬광은 0.5초 간격. 흔들림은 `shake`, 섬광은 `flash`로만 내야 움직임 줄이기가 지켜집니다.
5. 길 반폭 2.5, 싸움터 5~6, 보스방 12. 카메라와 단추는 고정.
6. 싸움터 넷, 무리 셋씩, 부적은 둘째와 넷째 뒤(`gift:1`). 늦게 나오는 졸개도 `waves`로만 부릅니다(`G.left`가 맞아야 길이 열립니다).
7. 졸개 예고 0.8초 이상, 보스 1초 이상. 동시에 준비하는 졸개는 넷까지.
8. 한 번에 하트 하나. 빈틈 1.5배와 기절 1.4배가 겹치지 않게.
9. 위험한 공격은 취소할 수 있는 예약으로. 판정과 예고와 물체를 함께 치웁니다.
10. 점수 셈은 공통. 세 영웅 모두 120초에서 240초 사이에 끝나야 합니다.

보라는 때릴 수정에만, 주황은 곧 맞을 바닥에만 씁니다. 죽이지 않고 친구가 됩니다. 스테이지마다 보스 공략 기회 셋 이상, 되받아칠 공격 일곱 이상을 둡니다.

## 바닥 위에서 본 검사(디자인팀, 12/24 22:35)
실제 바닥 그림에 얹어 보니 고칠 것이 있어 여기 적습니다. **편지의 표보다 이 줄이 앞섭니다.**
- 종이학 crane: `tint:'#d63a45'`(붉은 색종이). 한지 바닥과 색이 같아 날개가 사라졌습니다.
- 꼬마도깨비 gob: 무리에 넣는 크기를 1.25로. 몸이 다른 졸개보다 작아 보였습니다.
- 진주조개 clam: 3D 그림을 크림색 껍데기와 분홍 골로 바꿔 두었습니다. `tint`는 `'#ffffff'`로 둡니다.
- 구름양 sheep: 3D 두께를 1.8배로 늘려 두었습니다.
- 보랏빛 수정 자리 `cr`을 졸개마다 따로 잡습니다. 감투도깨비 hat과 고양이 cat은 기본 자리면 몸에서 떨어져 뜹니다. `cr:[크기,x,y,z]`를 넣고 앞, 뒤, 옆 사진에서 몸에 박혀 보이고 얼굴을 가리지 않는지 봅니다. 시작값은 hat `[.24,.16,.5,-.12]`, cat `[.24,0,.42,-.2]`.
- 2번 얼음 호수(`stages/s2.js`, `s2boss.js`, `s2ice.js`)가 본보기로 들어 있습니다. 4~7번의 규칙과 장치는 이것과 다르게 만듭니다.
