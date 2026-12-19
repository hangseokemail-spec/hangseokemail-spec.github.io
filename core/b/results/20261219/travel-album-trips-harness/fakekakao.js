(function(){
function LatLng(a,b){this.a=+a;this.b=+b}LatLng.prototype.getLat=function(){return this.a};LatLng.prototype.getLng=function(){return this.b};
function Bounds(){this.p=[]}Bounds.prototype.extend=function(l){this.p.push(l)};
const H={};const event={addListener(o,ev,f){(o._ev||(o._ev={}))[ev]=(o._ev[ev]||[]).concat(f)}};
const fire=(o,ev)=>((o._ev||{})[ev]||[]).forEach(f=>f());
function Map(el,o){this.el=el;this.c=o.center;this.lv=o.level;this.max=14;this.min=1;el.style.background='#cfe3d6';el.style.overflow='hidden';
  this.svg=document.createElementNS('http://www.w3.org/2000/svg','svg');this.svg.setAttribute('style','position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:1');el.appendChild(this.svg);
  this.lay=document.createElement('div');this.lay.style.cssText='position:absolute;inset:0;z-index:2';el.appendChild(this.lay);
  this.ovs=new Set();this.pls=new Set();setTimeout(()=>this._r(),0)}
Map.prototype={
 scale(){return 111000/(0.25*2**this.lv)},
 pt(l){const s=this.scale(),w=this.el.clientWidth,h=this.el.clientHeight;return {x:w/2+(l.b-this.c.b)*s*0.82,y:h/2-(l.a-this.c.a)*s}},
 getProjection(){return {containerPointFromCoords:l=>this.pt(l)}},
 setMaxLevel(v){this.max=v},setMinLevel(v){this.min=v},
 setLevel(v){this.lv=Math.max(this.min,Math.min(this.max,v));this._r();fire(this,'zoom_changed');fire(this,'idle')},getLevel(){return this.lv},
 setCenter(l){this.c=l;this._r();fire(this,'idle')},getCenter(){return this.c},panTo(l){this.setCenter(l)},
 setBounds(b,p){if(!b.p.length)return;const la=b.p.map(x=>x.a),lo=b.p.map(x=>x.b);this.c=new LatLng((Math.max(...la)+Math.min(...la))/2,(Math.max(...lo)+Math.min(...lo))/2);
   const w=this.el.clientWidth-2*p,h=this.el.clientHeight-2*p;let lv=13;while(lv>1){const s=111000/(0.25*2**lv);if((Math.max(...lo)-Math.min(...lo))*s*.82>w||(Math.max(...la)-Math.min(...la))*s>h)break;lv--}this.lv=lv+1;this._r();fire(this,'idle')},
 relayout(){this._r()},addControl(){},getNode(){return this.el},
 _r(){for(const o of this.ovs)o._p(this);this.svg.innerHTML='';for(const p of this.pls)p._d(this)}
};
function CustomOverlay(o){this.o=o;this.m=null;this.box=document.createElement('div');this.box.style.position='absolute';this.box.appendChild(o.content);this.box.style.zIndex=o.zIndex||3}
CustomOverlay.prototype={setMap(m){if(this.m){this.m.ovs.delete(this);this.box.remove()}this.m=m;if(m){m.ovs.add(this);m.lay.appendChild(this.box);this._p(m)}},
 setPosition(l){this.o.position=l;if(this.m)this._p(this.m)},setZIndex(z){this.box.style.zIndex=z},
 _p(m){const p=m.pt(this.o.position);this.box.style.left=p.x+'px';this.box.style.top=p.y+'px'}};
function Polyline(o){this.o=o;this.m=null}
Polyline.prototype={setMap(m){if(this.m)this.m.pls.delete(this);this.m=m;if(m){m.pls.add(this);m._r()}},
 _d(m){const e=document.createElementNS('http://www.w3.org/2000/svg','polyline');e.setAttribute('points',this.o.path.map(l=>{const p=m.pt(l);return p.x+','+p.y}).join(' '));
  e.setAttribute('fill','none');e.setAttribute('stroke',this.o.strokeColor);e.setAttribute('stroke-width',this.o.strokeWeight);e.setAttribute('stroke-opacity',this.o.strokeOpacity);e.setAttribute('stroke-linecap','round');e.setAttribute('stroke-linejoin','round');
  if(this.o.strokeStyle==='shortdash')e.setAttribute('stroke-dasharray','8 8');if(this.o.strokeStyle==='shortdot')e.setAttribute('stroke-dasharray','2 6');m.svg.appendChild(e)}};
window.kakao={maps:{load:f=>setTimeout(f,0),LatLng,LatLngBounds:Bounds,Map,CustomOverlay,Polyline,event,ZoomControl:function(){},ControlPosition:{BOTTOMRIGHT:1}}};
})();
