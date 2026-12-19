/* 카카오맵 위에 Leaflet 비슷한 작은 껍데기(2026-12-18 여행-후기-앱).
   옛 앱(Leaflet)이 쓰던 만큼만: map·marker(divIcon)·layerGroup·markerClusterGroup·polyline·popup·latLngBounds·control.
   줌 숫자는 Leaflet 기준(클수록 가까움)으로 바꿔 준다: 카카오 level ≈ 20 - zoom. */
(function(){
  const K=()=>window.kakao.maps;
  const toLL=a=>Array.isArray(a)?{lat:+a[0],lng:+a[1]}:(a&&a.lat!==undefined?{lat:+a.lat,lng:+a.lng}:a);
  const kLL=a=>{const p=toLL(a);return new (K().LatLng)(p.lat,p.lng)};
  const lvOf=z=>Math.max(1,Math.min(13,Math.round(20-z)));
  const emit=(o,ev,arg)=>((o._h||{})[ev]||[]).forEach(f=>{try{f(arg)}catch(e){console.error(e)}});
  const onOf=o=>function(ev,f){(o._h||(o._h={}))[ev]=(o._h[ev]||[]).concat(f);return this};

  class Bounds{constructor(pts){this.pts=(pts||[]).map(toLL).filter(p=>p&&isFinite(p.lat)&&isFinite(p.lng))}
    extend(p){this.pts.push(toLL(p));return this}
    isValid(){return this.pts.length>0}
    toK(){const b=new (K().LatLngBounds)();this.pts.forEach(p=>b.extend(new (K().LatLng)(p.lat,p.lng)));return b}}

  /* 한 점에 붙는 HTML 표시(마커·팝업 공용) */
  class Marker{
    constructor(ll,o){this.ll=toLL(ll);this.o=o||{};this._h={};this.on=onOf(this);this.map=null;this.ov=null;this.el=null;this.vis=true}
    _build(){
      const ic=this.o.icon||{o:{}};const io=ic.o||{};
      const outer=document.createElement('div');outer.style.cssText='position:relative;width:0;height:0';
      const el=document.createElement('div');el.className=io.className||'';
      const sz=io.iconSize||[0,0],an=io.iconAnchor||[sz[0]/2,sz[1]/2];
      el.style.cssText=`position:absolute;left:${-an[0]}px;top:${-an[1]}px;${sz[0]?'width:'+sz[0]+'px;':''}${sz[1]?'height:'+sz[1]+'px;':''}`;
      el.innerHTML=io.html||'';
      if(this.o.interactive!==false){el.style.cursor='pointer';el.addEventListener('click',e=>{e.stopPropagation();emit(this,'click',{latlng:this.ll,originalEvent:e})})}
      else el.style.pointerEvents='none';
      if(this.o.title)el.title=this.o.title;
      if(this.o.riseOnHover){el.addEventListener('mouseenter',()=>this.ov&&this.ov.setZIndex(9)),el.addEventListener('mouseleave',()=>this.ov&&this.ov.setZIndex(this.o.z||3))}
      outer.appendChild(el);this.el=el;
      this.ov=new (K().CustomOverlay)({position:kLL(this.ll),content:outer,xAnchor:0,yAnchor:0,clickable:this.o.interactive!==false,zIndex:this.o.z||3});
    }
    _attach(kmap){if(!this.ov)this._build();this.map=kmap;this.ov.setMap(this.vis?kmap:null)}
    _detach(){if(this.ov)this.ov.setMap(null);this.map=null}
    _show(v){this.vis=v;if(this.ov&&this.map)this.ov.setMap(v?this.map:null)}
    getElement(){if(!this.ov)this._build();return this.el}
    getLatLng(){return this.ll}
    setLatLng(ll){this.ll=toLL(ll);if(this.ov)this.ov.setPosition(kLL(ll));return this}
    addTo(t){t.addLayer(this);return this}
    remove(){if(this._parent)this._parent.removeLayer(this);else this._detach();return this}
  }

  class Group{
    constructor(){this.items=[];this.map=null}
    addLayer(m){m._parent=this;this.items.push(m);if(this.map)m._attach(this.map._k);return this}
    removeLayer(m){const i=this.items.indexOf(m);if(i>=0)this.items.splice(i,1);m._detach();m._parent=null;return this}
    clearLayers(){this.items.forEach(m=>m._detach());this.items=[];return this}
    eachLayer(f){this.items.slice().forEach(f);return this}
    getLayers(){return this.items.slice()}
    _attach(m){this.map=m;this.items.forEach(x=>x._attach(m._k))}
    _detach(){this.items.forEach(x=>x._detach());this.map=null}
    addTo(m){m.addLayer(this);return this}
    remove(){if(this.map)this.map.removeLayer(this);return this}
  }

  /* 가까운 쪽지 묶기: 화면에서 radius 픽셀 안의 것을 한 더미로 */
  class Cluster extends Group{
    constructor(o){super();this.o=o||{};this.extra=[];this._fn=()=>this._redo()}
    addLayer(m){m._parent=this;this.items.push(m);this._later();return this}
    removeLayer(m){super.removeLayer(m);this._later();return this}
    clearLayers(){this.items.forEach(m=>m._detach());this.items=[];this._clearExtra();return this}
    _clearExtra(){this.extra.forEach(x=>x._detach());this.extra=[]}
    _attach(m){this.map=m;m._onIdle(this._fn);this._redo()}
    _detach(){if(this.map)this.map._offIdle(this._fn);this.items.forEach(x=>x._detach());this._clearExtra();this.map=null}
    _later(){clearTimeout(this._t);this._t=setTimeout(()=>this._redo(),0)}
    _redo(){
      if(!this.map)return;const km=this.map._k,pr=km.getProjection(),R=this.o.maxClusterRadius||80;
      this._clearExtra();
      const pts=this.items.map(m=>({m,p:pr.containerPointFromCoords(kLL(m.ll))}));const used=new Set();
      for(const a of pts){if(used.has(a))continue;const grp=[a];used.add(a);
        for(const b of pts){if(used.has(b))continue;if(Math.hypot(a.p.x-b.p.x,a.p.y-b.p.y)<R){grp.push(b);used.add(b)}}
        if(grp.length===1){a.m._attach(km);continue}
        grp.forEach(g=>g.m._detach());
        const lat=grp.reduce((s,g)=>s+g.m.ll.lat,0)/grp.length,lng=grp.reduce((s,g)=>s+g.m.ll.lng,0)/grp.length;
        const fake={getChildCount:()=>grp.length};
        const c=new Marker([lat,lng],{icon:this.o.iconCreateFunction?this.o.iconCreateFunction(fake):L.divIcon({html:String(grp.length)}),z:4});
        c.on('click',()=>{const b=new Bounds(grp.map(g=>g.m.ll));   /* 12/19 B: 같은 자리에 겹친 더미(사진으로 찾은 여행)는 더 확대해도 안 풀리니 목록으로 */
          const la=grp.map(g=>g.m.ll.lat),lo=grp.map(g=>g.m.ll.lng),tiny=Math.max(...la)-Math.min(...la)<.002&&Math.max(...lo)-Math.min(...lo)<.002;
          if(this.o.onCrowd&&(tiny||km.getLevel()<=2))return this.o.onCrowd(grp.map(g=>g.m));this.map.flyToBounds(b,{padding:[80,80]})});
        c._attach(km);this.extra.push(c);
      }
    }
  }

  class Polyline{
    constructor(pts,o){this.pts=pts.map(toLL);this.o=o||{};this.pl=null}
    _attach(km){if(!this.pl){const o=this.o;const dash=o.dashArray?(String(o.dashArray).split(/\s+/).map(Number)[0]<=2?'shortdot':'shortdash'):'solid';
        this.pl=new (K().Polyline)({path:this.pts.map(kLL),strokeWeight:o.weight||3,strokeColor:o.color||'#000',strokeOpacity:o.opacity==null?1:o.opacity,strokeStyle:dash})}
      this.pl.setMap(km)}
    _detach(){if(this.pl)this.pl.setMap(null)}
    addTo(t){t.addLayer(this);return this}
    remove(){if(this._parent)this._parent.removeLayer(this);else this._detach();return this}
  }

  class Popup{
    constructor(o){this.o=o||{};this.ll=null;this.html='';this.m=null}
    setLatLng(ll){this.ll=toLL(ll);return this}
    setContent(h){this.html=h;return this}
    openOn(map){map.closePopup();const off=this.o.offset||[0,0];
      this.m=new Marker(this.ll,{interactive:false,z:20,icon:{o:{className:'kpop',html:`<div class="kpop-in" style="pointer-events:auto;position:absolute;left:50%;bottom:${-off[1]}px;transform:translateX(-50%)">${this.html}</div>`,iconSize:[0,0],iconAnchor:[-off[0],0]}}});
      this.m._attach(map._k);map._pop=this;return this}
    _close(){if(this.m)this.m._detach();this.m=null}
  }

  class Map{
    constructor(id,o){this.o=o||{};this._h={};this.on=onOf(this);this._idle=[];
      const el=typeof id==='string'?document.getElementById(id):id;
      const c=this.o.center||[36.3,127.8];
      this._k=new (K().Map)(el,{center:kLL(c),level:lvOf(this.o.zoom||7)});
      if(this.o.minZoom!=null)this._k.setMaxLevel(lvOf(this.o.minZoom));
      if(this.o.maxZoom!=null)this._k.setMinLevel(Math.max(1,lvOf(this.o.maxZoom)));
      const ev=K().event;
      ev.addListener(this._k,'zoom_changed',()=>emit(this,'zoomend',{}));
      ev.addListener(this._k,'idle',()=>{emit(this,'moveend',{});this._idle.forEach(f=>f())});
      ev.addListener(this._k,'click',e=>emit(this,'click',{latlng:{lat:e.latLng.getLat(),lng:e.latLng.getLng()}}));
      this._layers=new Set();
    }
    _onIdle(f){this._idle.push(f)}
    _offIdle(f){this._idle=this._idle.filter(x=>x!==f)}
    setView(ll,z){this._k.setLevel(lvOf(z));this._k.setCenter(kLL(ll));return this}
    getZoom(){return 20-this._k.getLevel()}
    getCenter(){const c=this._k.getCenter();return {lat:c.getLat(),lng:c.getLng()}}
    flyTo(ll,z){const lv=z!=null?lvOf(z):this._k.getLevel();
      if(Math.abs(lv-this._k.getLevel())>3){this._k.setCenter(kLL(ll));this._k.setLevel(lv,{animate:{duration:350}})}
      else{this._k.setLevel(lv,{animate:true});this._k.panTo(kLL(ll))}return this}
    panTo(ll){this._k.panTo(kLL(ll));return this}
    flyToBounds(b,o){o=o||{};const bb=b instanceof Bounds?b:new Bounds(b);if(!bb.isValid())return this;
      if(bb.pts.length===1)return this.flyTo(bb.pts[0],o.maxZoom||12);
      const p=(o.padding&&o.padding[0])||40;this._k.setBounds(bb.toK(),p,p,p,p);if(this._k.getLevel()>13)this._k.setLevel(13);
      if(o.maxZoom!=null&&this._k.getLevel()<lvOf(o.maxZoom))this._k.setLevel(lvOf(o.maxZoom));return this}
    fitBounds(b,o){return this.flyToBounds(b,o)}
    invalidateSize(){this._k.relayout();return this}
    addLayer(l){this._layers.add(l);if(l._attach)l._attach(l instanceof Group||l instanceof Cluster?this:this._k);return this}
    removeLayer(l){this._layers.delete(l);if(l._detach)l._detach();return this}
    hasLayer(l){return this._layers.has(l)}
    closePopup(){if(this._pop){this._pop._close();this._pop=null}return this}
    getContainer(){return this._k.getNode?this._k.getNode():document.getElementById('map')}
  }
  /* 지도에 바로 붙는 Marker·Polyline은 kakao Map을, Group은 이 Map을 받는다 */
  const _ma=Marker.prototype._attach;Marker.prototype._attach=function(m){return _ma.call(this,m&&m._k?m._k:m)};
  const _pa=Polyline.prototype._attach;Polyline.prototype._attach=function(m){return _pa.call(this,m&&m._k?m._k:m)};

  const ZoomCtl={addTo(m){m._k.addControl(new (K().ZoomControl)(),K().ControlPosition.BOTTOMRIGHT);return this}};
  const Control={extend(proto){return function(){this.addTo=m=>{const el=proto.onAdd.call(this,m);el.style.cssText+=';position:absolute;right:56px;bottom:20px;z-index:5';m.getContainer().appendChild(el);return this}}}};

  window.L={
    map:(id,o)=>new Map(id,o),
    marker:(ll,o)=>new Marker(ll,o),
    divIcon:o=>({o:o||{}}),
    layerGroup:()=>new Group(),
    markerClusterGroup:o=>new Cluster(o),
    polyline:(p,o)=>new Polyline(p,o),
    popup:o=>new Popup(o),
    latLngBounds:p=>new Bounds(p),
    imageOverlay:()=>({addTo(){return this}}),
    control:{zoom:()=>ZoomCtl},
    Control,
    DomUtil:{create:(t,c)=>{const e=document.createElement(t);if(c)e.className=c;return e}},
    DomEvent:{disableClickPropagation:e=>{e.addEventListener('click',x=>x.stopPropagation())}}
  };
})();
