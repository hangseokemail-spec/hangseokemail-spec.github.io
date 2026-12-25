# 견본 틀 쓰는 법
카드 폴더에 `scene.js`만 쓴다. 그다음 `node /home/user/r/kit/build.js r-이름` → `demo.html`(혼자 열림), `demo.jpg`(시각별 여섯 칸). **demo.jpg를 Read로 열어 본다.**
```js
FILM({title:'수법 이름',note:'무엇을 보면 되는지 한두 문장',dur:12,cuts:[2,3.4,5],      // cuts: 시각 막대에 찍는 컷 자리
 shots:[.5,1.9,2.1,3.5,5.2,8],   // demo.jpg에 담을 시각(수법이 드러나는 순간)
 before:(k,t)=>{…}, beforeName:'흔한 방법: 1초 겹쳐 넘기기',   // 있으면 왼쪽에 나란히 놓고 견준다. 웬만하면 넣는다(석스님: 비교는 한 화면에)
 draw:(k,t)=>{ const s=k.shot(t,[2,1.4,1.6,3]);              // 지금 몇째 컷인지 {i,t,d,u}
   k.photo('fam-three',{z:k.lerp(1,1.12,k.u(t,0,2,'soft')),cx:.4,cy:.35}) },
 sound:[{t:0,type:'pad',f:220,d:4,v:.3},{t:2,type:'kick'}]   // 소리가 핵심인 수법만. kick tick tone pad noise chime
})
```
- 화면은 1280×720. `k.photo(이름,{box:[x,y,w,h],cx,cy,z,a,rot,blur,mode,tone,fit:'in',flip,free})`, `k.u(t,시작,끝,곡선)`(0~1; 곡선 lin io out in soft 또는 k.bez(a,b,c,d)), `k.lerp`, `k.rect`, `k.bars(2.39,u)`, `k.text(글,x,y,{size,w,al,a,col,serif,track,shadow})`, `k.glow(x,y,r,색,a)`, `k.vig(a)`, `k.clip(g=>g.rect(..),()=>{..})`, `k.rnd(i)`(정해진 난수), `k.g`는 캔버스 2d 그대로. Math.random과 Date는 쓰지 않는다(되감으면 같은 그림이어야 함).
- 사진은 `photos.jpg`(모음판)를 열어 고른다. 이름을 따옴표로 적으면 알아서 들어간다. 사진 여덟 장 안팎이면 2MB를 안 넘는다. 옛 가족 사진(fam-*, siblings, boy-hat, father-feed, supper, skate-a·b·c 등)은 미국 의회도서관 공공 영역, 나머지는 Unsplash. skate-a·b·c는 같은 자리 세 장이고 fam-six와 fam-six-far, father-feed와 father-feed2는 같은 날 두 장이라 이어지는 순간을 보일 때 좋다.
- 다른 사진이 필요하면 코드로 그린다. 바깥 주소를 부르지 않는다.
- 견본 하나는 8~20초. 화면에 설명 글을 덕지덕지 얹지 않는다. 수법이 눈에 보여야 한다.
