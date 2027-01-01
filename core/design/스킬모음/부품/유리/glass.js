/* 유리 부품 2판 (2027-01-01, 석스 디자인팀)
 * 사진, 그림판(canvas), 영상 위에 놓는 유리 단추와 스위치. 묶음 설치 없이 이 파일 하나만 붙인다.
 * 굴절을 WebGL2로 직접 그려서 사파리와 크롬에서 같은 모양이 나온다. 안 되는 기기에서는 흐린 유리(CSS)로 바뀐다.
 *
 * 쓰는 법은 옆의 README.md. 코드는 새로 썼고, 식과 값은 아래에서 배웠다(저작권 줄은 LICENSE-배운곳.txt).
 *  - 둥근 테두리에서 휘는 식 1-√(1-t²), 색 일곱 갈래: Kyant0/AndroidLiquidGlass (Apache 2.0)
 *  - iOS 27에서 잰 휘는 폭과 세기(높이의 1/4, 1/2), 스위치 63×28: sdegenaar/liquid_glass_widgets (MIT)
 *  - 테두리 빛 1.22px, 왼쪽 위에서 오는 빛, 사파리에서는 직접 그리기: 0kzh/glisse (MIT)
 *  - WebGL 하나를 나눠 쓰고 멈추면 그리지 않기, 물방울 합치기: bilalgursen/liquid-glass (MIT)
 *  - 부드럽게 합치는 거리 식: AndrewPrifer/liquid-dom (MIT)
 */
(function (global) {
  'use strict';

  var HEAD = '#version 300 es\nprecision highp float;\n';
  var VERT = '#version 300 es\nprecision highp float;\nuniform vec4 quad;uniform vec2 view;out vec2 p;' +
    'void main(){vec2 c=vec2(float(gl_VertexID&1),float(gl_VertexID>>1));p=quad.xy+c*quad.zw;' +
    'vec2 n=p/view*2.-1.;gl_Position=vec4(n.x,-n.y,0.,1.);}';
  var BOX = 'float box(vec2 q,vec4 b,float r){vec2 d=abs(q-b.xy)-b.zw+r;return length(max(d,0.))+min(max(d.x,d.y),0.)-r;}\n';

  var GLASS = HEAD + 'in vec2 p;out vec4 o;' +
    'uniform vec2 view;uniform sampler2D back;uniform sampler2D done;uniform float hasDone;' +
    'uniform vec4 media;uniform float gain;uniform float texel;' +          // media: 바탕이 놓인 자리(x, y, 폭, 높이)
    'uniform vec4 a;uniform float ar;uniform vec4 b;uniform float br;uniform float k;' + // 몸통과 덧붙는 방울
    'uniform float bevel;uniform float bend;uniform float blur;uniform float split;uniform float zoom;' +
    'uniform vec4 tint;uniform float sat;uniform float shine;uniform float shade;uniform float alpha;uniform vec3 glow;\n' + BOX +
    'float melt(float x,float y){if(k<.01)return min(x,y);float h=max(k-abs(x-y),0.)/k;return min(x,y)-h*h*k*.25;}' +
    'float shape(vec2 q){float d=box(q,a,ar);return b.z>0.?melt(d,box(q,b,br)):d;}' +
    // 휘는 방향은 모서리를 조금 더 둥글게 보고 잰다. 그래야 네모의 대각선에 꺾인 자국이 없다
    'float soft(vec2 q){float d=box(q,a,min(ar*1.5,min(a.z,a.w)));return b.z>0.?melt(d,box(q,b,min(br*1.5,min(b.z,b.w)))):d;}' +
    'vec2 way(vec2 q){vec2 e=vec2(.5,0.);vec2 g=vec2(soft(q+e.xy)-soft(q-e.xy),soft(q+e.yx)-soft(q-e.yx));return g/max(length(g),1e-4);}' +
    'vec3 over(vec2 q,vec3 c){if(hasDone<.5)return c;vec4 t=textureLod(done,vec2(q.x,view.y-q.y)/view,0.);return c*(1.-t.a)+t.rgb;}' +
    'vec3 raw(vec2 q,float l){return min(textureLod(back,(q-media.xy)/media.zw,l).rgb*gain,1.);}' +
    'vec3 see(vec2 q){float l=log2(max(blur*texel,1.));if(l<.5)return over(q,raw(q,0.));' +
    'float f=max(l-.6,0.);vec2 s=vec2(exp2(f)/texel);vec3 c=raw(q,f)*4.;' +
    'c+=(raw(q+vec2(s.x,0.),f)+raw(q-vec2(s.x,0.),f)+raw(q+vec2(0.,s.y),f)+raw(q-vec2(0.,s.y),f))*2.;' +
    'c+=raw(q+s,f)+raw(q-s,f)+raw(q+vec2(s.x,-s.y),f)+raw(q+vec2(-s.x,s.y),f);return over(q,c/16.);}' +
    'vec3 one(vec2 q){return over(q,raw(q,log2(max(blur*texel,1.))));}' +
    'void main(){float d=shape(p);float cover=clamp(.5-d*DPR,0.,1.);' +
    'float ds=max(shape(p-vec2(0.,5.)),0.);float sh=shade*exp(-ds*ds/260.)*(1.-cover);' +
    'if(cover<=0.){o=vec4(0.,0.,0.,sh*alpha);return;}' +
    'float deep=max(-d,0.);vec2 n=way(p);vec2 q=a.xy+(p-a.xy)/zoom;' +
    'float t=clamp(1.-deep/max(bevel,.01),0.,1.);float pull=(1.-sqrt(max(1.-t*t,0.)))*bend;vec3 c;' +
    'if(pull>.05&&split>.01){vec2 s=n*pull;float w=split*.12;' +
    'vec3 c0=one(q-s*(1.+w*3.)),c1=one(q-s*(1.+w*2.)),c2=one(q-s*(1.+w)),c3=one(q-s),c4=one(q-s*(1.-w)),c5=one(q-s*(1.-w*2.)),c6=one(q-s*(1.-w*3.));' +
    'c=vec3((c0.r+c1.r+c2.r)/3.5+c6.r/7.,c1.g/7.+(c2.g+c3.g+c4.g)/3.5,(c4.b+c5.b+c6.b)/3.);}' +
    'else c=see(q-n*pull);' +
    'float g=dot(c,vec3(.2126,.7152,.0722));c=clamp(mix(vec3(g),c,sat),0.,1.);c=mix(c,tint.rgb,tint.a);' +
    'c+=glow.z*exp(-dot(p-glow.xy,p-glow.xy)/1800.);' +
    'float f=abs(n.x+n.y);float al=deep/(1.22*sqrt(max(1.,f)));' +
    'float li=al<1.?shine*pow(min(1.,f),1.5)*(1.-pow(al,1.5)):0.;' +
    'float ln=.16*clamp((.6-deep)*DPR,0.,1.)*(1.-li);' +
    'c=mix(c,vec3(0.),ln);c=mix(c,vec3(1.),li);c+=shine*.09*exp(-deep/3.)*min(1.,f);' +
    'float al2=cover*alpha;o=vec4(min(c,1.)*al2,al2+sh*alpha*(1.-cover));}';

  // 스위치와 밀대의 길. x가 cut보다 왼쪽이면 앞 색
  var FLAT = HEAD + 'in vec2 p;out vec4 o;uniform vec4 a;uniform float ar;uniform vec4 c1;uniform vec4 c2;uniform float cut;\n' + BOX +
    'void main(){float v=clamp(.5-box(p,a,ar)*DPR,0.,1.);vec4 c=mix(c2,c1,clamp((cut-p.x)*DPR+.5,0.,1.));o=vec4(c.rgb*c.a,c.a)*v;}';

  // 글자. clip 안쪽만(mode 1) 또는 바깥만(mode 0)
  var INK = HEAD + 'in vec2 p;out vec4 o;uniform sampler2D ink;uniform vec4 at;uniform vec4 clip;uniform float cr;uniform float mode;uniform vec3 color;\n' + BOX +
    'void main(){float i=clamp(.5-box(p,clip,cr)*DPR,0.,1.);float v=texture(ink,(p-at.xy)/at.zw).a*mix(1.-i,i,mode);o=vec4(color*v,v);}';

  var calm = global.matchMedia ? global.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  var solid = global.matchMedia ? global.matchMedia('(prefers-reduced-transparency: reduce)') : { matches: false };

  function Spring(x, stiff, damp) { this.x = this.to = x; this.v = 0; this.k = stiff || 420; this.c = damp || 28; }
  Spring.prototype.step = function (dt) {
    if (calm.matches) { this.x = this.to; this.v = 0; return false; }
    var n = Math.max(1, Math.ceil(dt / 0.006)), h = dt / n;
    for (var i = 0; i < n; i++) { this.v += (this.k * (this.to - this.x) - this.c * this.v) * h; this.x += this.v * h; }
    if (Math.abs(this.to - this.x) < 0.0015 && Math.abs(this.v) < 0.02) { this.x = this.to; this.v = 0; return false; }
    return true;
  };

  var mix = function (a, b, t) { return a + (b - a) * t; };
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  function hex(s) { if (s.length === 4) s = '#' + s[1] + s[1] + s[2] + s[2] + s[3] + s[3]; var n = parseInt(s.slice(1), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; }
  function lin(v) { return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }
  function luma(r, g, b) { return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b); }
  function contrast(a, b) { return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); }

  var LOOK = { bend: 1, blur: 7, split: 0.35, tint: 0.2, guard: true };
  var WHITE = [1, 1, 1], DARK = [0.055, 0.065, 0.09];

  function Stage(root, options) {
    options = options || {};
    this.root = root;
    this.look = Object.assign({}, LOOK, options.look);
    this.accent = options.accent || '#0a5fd8';
    this.gain = 1;
    this.items = [];
    this.stats = { draws: 0, ms: 0 };
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'lg-canvas';
    this.canvas.setAttribute('aria-hidden', 'true');
    root.classList.add('lg-stage');
    this.small = document.createElement('canvas');
    this.pen = this.small.getContext('2d', { willReadFrequently: true });
    var self = this;
    this.tick = function (now) { self.frame(now); };
    this.offs = [];
    this.start();
    this.backdrop(options.backdrop, options.live);
    [].forEach.call(root.querySelectorAll('[data-glass]'), function (el) { self.add(el); });
    var fit = function () { self.fit(); };
    if (global.ResizeObserver) { this.watch = new ResizeObserver(fit); this.watch.observe(root); }
    this.listen(global, 'resize', fit);
    if (document.fonts) { this.listen(document.fonts, 'loadingdone', fit); document.fonts.ready.then(fit); }
    if (solid.addEventListener) this.listen(solid, 'change', function () { if (!self.ctx) self.start(); self.plain(solid.matches || !self.ctx); });
    this.fit();
  }

  /** 다 쓴 화면을 치울 때 destroy()가 한꺼번에 떼도록 적어 둔다. */
  Stage.prototype.listen = function (to, name, fn, opt) { to.addEventListener(name, fn, opt); this.offs.push(function () { to.removeEventListener(name, fn, opt); }); };

  Stage.prototype.start = function () {
    var self = this, gl = null;
    if (!solid.matches) gl = this.canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'low-power' });
    if (gl) {
      this.gl = this.ctx = gl;
      try { this.build(); } catch (e) { this.gl = this.ctx = gl = null; if (global.console) console.warn(e); }
    }
    if (!gl) { this.gl = null; this.root.classList.add('lg-plain'); return; }
    this.root.insertBefore(this.canvas, this.root.firstChild);
    this.listen(this.canvas, 'webglcontextlost', function (e) { e.preventDefault(); self.plain(true); });
    this.listen(this.canvas, 'webglcontextrestored', function () {
      self.items.forEach(function (i) { i.ink = null; });
      self.gl = self.ctx; self.glass = self.flat = self.inkp = null;
      try { self.build(); } catch (e) { self.plain(true); return; }
      self.plain(solid.matches);
    });
  };

  /** 참이면 휘지 않는 흐린 유리로, 거짓이면 휘는 유리로. 그래픽이 고장 나도 글자와 조작은 남는다. */
  Stage.prototype.plain = function (on) {
    this.gl = on ? null : this.ctx; on = !this.gl;
    this.root.classList.toggle('lg-plain', on); this.root.classList.remove('lg-live'); this.canvas.style.display = on ? 'none' : '';
    if (!on) this.items.forEach(function (i) { [i.el, i.drop, i.word, i.key, i.list].forEach(function (e) { if (e && e.style) e.style.backgroundColor = ''; }); });
    this.fresh = true; this.fit();
  };

  Stage.prototype.destroy = function () {
    this.dead = true; this.offs.forEach(function (f) { f(); }); this.offs = []; if (this.watch) this.watch.disconnect();
    var lose = this.ctx && this.ctx.getExtension('WEBGL_lose_context'); if (lose) lose.loseContext();
    this.gl = this.ctx = null; this.items = []; this.canvas.remove(); this.root.classList.remove('lg-stage', 'lg-plain', 'lg-live');
  };

  Stage.prototype.build = function () {
    var gl = this.gl, dpr = this.dpr = Math.min(global.devicePixelRatio || 1, 2);
    function program(frag) {
      var pr = gl.createProgram();
      [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, frag.replace(/DPR/g, dpr.toFixed(3))]].forEach(function (s) {
        var sh = gl.createShader(s[0]); gl.shaderSource(sh, s[1]); gl.compileShader(sh);
        if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error('유리 셰이더: ' + gl.getShaderInfoLog(sh));
        gl.attachShader(pr, sh);
      });
      gl.linkProgram(pr);
      if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error('유리 셰이더: ' + gl.getProgramInfoLog(pr));
      var at = {}, n = gl.getProgramParameter(pr, gl.ACTIVE_UNIFORMS);
      for (var i = 0; i < n; i++) { var u = gl.getActiveUniform(pr, i); at[u.name] = { loc: gl.getUniformLocation(pr, u.name), type: u.type }; }
      return { pr: pr, at: at };
    }
    [this.glass, this.flat, this.inkp].forEach(function (q) { if (q) gl.deleteProgram(q.pr); });
    this.glass = program(GLASS); this.flat = program(FLAT); this.inkp = program(INK);
    this.back = this.texture(true); this.done = this.texture(false); this.doneSize = '';
    gl.bindVertexArray(gl.createVertexArray());
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  };

  Stage.prototype.texture = function (mips) {
    var gl = this.gl, t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.MIRRORED_REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.MIRRORED_REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    return t;
  };

  /** 유리 뒤에 있는 것(img, canvas, video). 화면을 object-fit: cover로 채우고 있어야 한다. 움직이는 것이면 live를 true로. */
  Stage.prototype.backdrop = function (el, live) {
    this.media = el; this.live = !!live; this.fresh = true; this.sampled = 0;
    var self = this;
    // 늦게 온 그림과 영상은 도착한 뒤에 글자 색까지 다시 정한다
    if (el && !this.size()[0]) this.listen(el, el.tagName === 'VIDEO' ? 'loadeddata' : 'load', function () { if (self.media === el) { self.fresh = true; self.read(); self.wake(); } }, { once: true });
    this.wake();
  };

  Stage.prototype.set = function (look) { Object.assign(this.look, look); this.read(); this.wake(); };

  Stage.prototype.size = function () { var m = this.media; return m && !(m.readyState < 2) ? [m.videoWidth || m.naturalWidth || m.width || 0, m.videoHeight || m.naturalHeight || m.height || 0] : [0, 0]; };

  Stage.prototype.cover = function () {
    var s = this.size(), z = Math.max(this.w / s[0], this.h / s[1]);
    return [(this.w - s[0] * z) / 2, (this.h - s[1] * z) / 2, s[0] * z, s[1] * z];
  };

  Stage.prototype.fit = function () {
    var r = this.root.getBoundingClientRect(), self = this;
    if (!r.width || !r.height) return;
    this.w = r.width; this.h = r.height;
    if (this.gl) {
      if (this.dpr !== Math.min(global.devicePixelRatio || 1, 2)) { this.items.forEach(function (i) { i.ink = null; }); this.build(); this.fresh = true; }   // 확대하거나 다른 화면으로 옮긴 때
      var W = Math.round(r.width * this.dpr), H = Math.round(r.height * this.dpr);
      if (this.canvas.width !== W || this.canvas.height !== H) { this.canvas.width = W; this.canvas.height = H; }
    }
    this.items.forEach(function (i) { i.measure(self); });
    this.read(); this.wake();
  };

  /** 바탕을 작게 줄여 읽고, 글자 색과 유리 진하기를 정한다. */
  Stage.prototype.read = function () {
    var s = this.size(); if (!s[0] || !this.w) return;
    // 흐리지 않은 유리는 작은 글씨까지 비치므로 더 촘촘히 본다
    var w = this.look.blur < 4 ? 360 : 96, h = Math.max(8, Math.round(w * this.h / this.w)), c = this.cover(), z = w / this.w;
    if (this.small.width !== w || this.small.height !== h) { this.small.width = w; this.small.height = h; }
    try {
      this.pen.drawImage(this.media, c[0] * z, c[1] * z, c[2] * z, c[3] * z);
      this.pixels = this.pen.getImageData(0, 0, w, h).data;
    } catch (e) { this.pixels = null; }          // 다른 주소의 그림은 읽을 수 없다
    var self = this;
    this.items.forEach(function (i) { if (i.reads) self.judge(i, w, h, z); });
    this.sampled = performance.now();
  };

  Stage.prototype.judge = function (item, w, h, z) {
    var b = item.box, px = this.pixels, list = [], sum = 0, x, y, base = this.look.tint;
    if (!px) { item.dark = false; item.tintTo.to = 0.8; item.paint(); return; }
    var x0 = clamp(Math.floor(b.x * z), 0, w - 1), x1 = clamp(Math.ceil((b.x + b.w) * z), x0 + 1, w);
    var y0 = clamp(Math.floor(b.y * z), 0, h - 1), y1 = clamp(Math.ceil((b.y + b.h) * z), y0 + 1, h);
    for (y = y0; y < y1; y++) for (x = x0; x < x1; x++) {
      var i = (y * w + x) * 4, g = this.gain / 255, c = [Math.min(1, px[i] * g), Math.min(1, px[i + 1] * g), Math.min(1, px[i + 2] * g)];
      list.push(c); sum += luma(c[0], c[1], c[2]);
    }
    var mean = sum / list.length;
    // 글자 색은 한 번 정하면 조금 넘어가도 바꾸지 않는다(깜빡임 막기)
    var edge = item.dark === undefined ? 0.26 : item.dark ? 0.34 : 0.2;
    item.dark = item.color ? contrast(1, luma(item.color[0], item.color[1], item.color[2])) >= 4.5 : mean < edge;   // 밝은 색 단추에는 짙은 글자. dark: 어두운 유리에 흰 글자
    var under = item.color || (item.dark ? DARK : WHITE), ink = item.dark ? 1 : luma(DARK[0], DARK[1], DARK[2]), t = item.color ? Math.max(0.72, base) : base;
    function worst(t) {
      var low = 99;
      for (var j = 0; j < list.length; j++) { var c = list[j]; low = Math.min(low, contrast(ink, luma(mix(c[0], under[0], t), mix(c[1], under[1], t), mix(c[2], under[2], t)))); }
      return low;
    }
    if (this.look.guard) while (t < 0.96 && worst(t) < 4.9) t += 0.02;   // 4.5에 여유를 조금 더
    item.tintTo.to = t; item.under = under; item.contrast = worst(t);
    item.paint();
  };

  Stage.prototype.add = function (el) {
    var Kind = KINDS[el.getAttribute('data-glass')]; if (!Kind) return null;
    var item = new Kind(el, this); this.items.push(item); return item;
  };

  Stage.prototype.wake = function () { if (!this.on && !this.dead) { this.on = true; this.last = 0; requestAnimationFrame(this.tick); } };

  Stage.prototype.frame = function (now) {
    if (this.dead) return;
    var dt = this.last ? Math.min(0.034, (now - this.last) / 1000) : 0.016, moving = false, self = this;
    this.last = now;
    if (this.live && now - this.sampled > 400) this.read();
    this.items.forEach(function (i) { if (i.step(dt)) moving = true; });
    var t0 = performance.now();
    if (this.gl && this.w) { this.draw(); this.stats.draws++; }
    this.stats.ms = performance.now() - t0;
    if (this.onframe) this.onframe(this.stats);
    if (moving || this.live) requestAnimationFrame(this.tick); else this.on = false;   // 멈추면 그리지 않는다
  };

  Stage.prototype.use = function (p, values) {
    var gl = this.gl; gl.useProgram(p.pr);
    for (var name in values) {
      var u = p.at[name], v = values[name]; if (!u) continue;
      if (u.type === gl.SAMPLER_2D) gl.uniform1i(u.loc, v);
      else if (u.type === gl.FLOAT) gl.uniform1f(u.loc, v);
      else gl['uniform' + v.length + 'fv'](u.loc, v);
    }
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  };

  Stage.prototype.draw = function () {
    var gl = this.gl, s = this.size(), self = this;
    if (!s[0]) return;
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.back);
    if (this.fresh || this.live) {
      try { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.media); gl.generateMipmap(gl.TEXTURE_2D); this.fresh = false; }
      catch (e) { this.ctx = null; this.plain(true); return; }
    }
    this.place = this.cover(); this.texel = s[0] / this.place[2];
    this.items.forEach(function (i) { if (i.shown !== false) i.draw(self); });
    if (!this.lit || !this.root.classList.contains('lg-live')) { this.lit = true; this.root.classList.add('lg-live'); }   // 첫 그림이 나온 뒤에만 원래 글자를 감춘다
  };

  /** 유리 한 장. o: {a:[x,y,hx,hy], r, b, br, k, ...}. over가 참이면 지금까지 그린 것까지 비춘다. */
  Stage.prototype.pane = function (o) {
    var gl = this.gl, L = this.look, h = Math.min(o.a[2], o.a[3]) * 2, pad = o.shade === 0 ? 2 : 34;
    var x0 = o.a[0] - o.a[2], x1 = o.a[0] + o.a[2], y0 = o.a[1] - o.a[3], y1 = o.a[1] + o.a[3];
    if (o.b) { x0 = Math.min(x0, o.b[0] - o.b[2]); x1 = Math.max(x1, o.b[0] + o.b[2]); y0 = Math.min(y0, o.b[1] - o.b[3]); y1 = Math.max(y1, o.b[1] + o.b[3]); }
    if (o.over) {
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.done);
      var W = this.canvas.width, H = this.canvas.height, key = W + 'x' + H, d = this.dpr;
      if (this.doneSize !== key) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); this.doneSize = key; }
      var m = 30, cx = Math.max(0, Math.floor((x0 - m) * d)), cy = Math.max(0, Math.floor(H - (y1 + m) * d));
      var cw = Math.min(W - cx, Math.ceil((x1 - x0 + 2 * m) * d)), ch = Math.min(H - cy, Math.ceil((y1 - y0 + 2 * m) * d));
      if (cw > 0 && ch > 0) gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, cx, cy, cx, cy, cw, ch);
    }
    this.use(this.glass, {
      quad: [x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad], view: [this.w, this.h], back: 0, done: 1, hasDone: o.over ? 1 : 0,
      media: this.place, gain: this.gain, texel: this.texel, a: o.a, ar: o.r, b: o.b || [0, 0, 0, 0], br: o.br || 0, k: o.k || 0,
      bevel: o.bevel === undefined ? Math.min(0.25 * h, 20) : o.bevel,                       // iOS 27에서 잰 값
      bend: (o.bend === undefined ? Math.min(0.5 * h, 60) : o.bend) * L.bend,
      blur: o.blur === undefined ? L.blur : o.blur, split: (o.split === undefined ? 1 : o.split) * L.split, zoom: o.zoom || 1,
      tint: o.tint, sat: o.sat || 1.3, shine: o.shine === undefined ? 0.6 : o.shine, shade: o.shade === undefined ? 0.08 : o.shade,
      alpha: o.alpha === undefined ? 1 : o.alpha, glow: o.glow || [0, 0, 0]
    });
  };

  Stage.prototype.bar = function (a, r, c1, c2, cut) {
    this.use(this.flat, { quad: [a[0] - a[2] - 1, a[1] - a[3] - 1, a[2] * 2 + 2, a[3] * 2 + 2], view: [this.w, this.h], a: a, ar: r, c1: c1, c2: c2, cut: cut });
  };

  // ── 부품 ────────────────────────────────────────────────

  function base(item, el, stage) {
    item.el = el; item.stage = stage; item.tintTo = new Spring(stage.look.tint, 90, 19);
    var c = el.getAttribute('data-tint'); item.color = c ? hex(c) : null;
    item.under = item.color || WHITE;
  }
  function rect(stage, el) {
    var r = stage.root.getBoundingClientRect(), b = el.getBoundingClientRect();
    return { x: b.left - r.left, y: b.top - r.top, w: b.width, h: b.height };
  }
  function pane(b, grow) { return [b.x + b.w / 2, b.y + b.h / 2, b.w / 2 + (grow || 0), b.h / 2 + (grow || 0)]; }
  function ink(item) {
    item.el.style.color = item.dark ? '#fff' : '#0e1117';
    item.el.setAttribute('data-ink', item.dark ? 'light' : 'dark');
    if (item.stage.gl) return;                                  // 흐린 유리로 바뀐 때의 색
    var u = item.under, bg = 'rgba(' + u.map(function (v) { return Math.round(v * 255); }).join() + ',' + (solid.matches ? 0.97 : Math.max(0.3, item.tintTo.to)).toFixed(2) + ')';
    (item.drop ? [item.drop, item.word] : [item.face || item.el]).forEach(function (e) { e.style.backgroundColor = bg; });
  }
  function tint(item) { return item.under.concat(item.tintTo.x); }
  /** 처음 누른 손가락 하나만 따라간다. up의 둘째 값이 참이면 스크롤 따위로 끊긴 것이라 앞의 값으로 되돌린다. */
  function press(el, down, move, up) {
    var id = null;
    el.addEventListener('pointerdown', function (e) {
      if (e.button || id !== null) return;
      id = e.pointerId; down(e);
      function m(e) { if (e.pointerId === id && move) move(e); }
      function u(e) {
        if (e.pointerId !== id) return; id = null;
        global.removeEventListener('pointermove', m); global.removeEventListener('pointerup', u); global.removeEventListener('pointercancel', u); up(e, e.type === 'pointercancel');
      }
      global.addEventListener('pointermove', m); global.addEventListener('pointerup', u); global.addEventListener('pointercancel', u);
    });
  }
  /** 끌고 난 뒤 따라오는 누름 한 번을 흘려보낸다. 다음에 누르면 바로 풀린다. */
  function skip(item) { item.skip = true; clearTimeout(item.skipping); item.skipping = setTimeout(function () { item.skip = false; }, 350); }

  /** 단추와 카드. 단추는 누르면 부풀고 손가락 쪽으로 조금 끌려온다. */
  function Pane(el, stage) {
    base(this, el, stage); this.reads = true;
    this.card = el.getAttribute('data-glass') === 'card';
    this.size = new Spring(0, 520, 24); this.dx = new Spring(0, 380, 26); this.dy = new Spring(0, 380, 26); this.at = [0, 0];
    var self = this;
    if (!this.card) press(el, function (e) { self.size.to = 1; self.start = [e.clientX, e.clientY]; self.spot(e); }, function (e) {
      self.dx.to = clamp((e.clientX - self.start[0]) * 0.12, -9, 9); self.dy.to = clamp((e.clientY - self.start[1]) * 0.12, -9, 9); self.spot(e);
    }, function () { self.size.to = self.dx.to = self.dy.to = 0; stage.wake(); });
  }
  Pane.prototype = {
    spot: function (e) { var r = this.stage.root.getBoundingClientRect(); this.at = [e.clientX - r.left, e.clientY - r.top]; this.stage.wake(); },
    measure: function (s) { var t = this.el.style.transform; this.el.style.transform = 'none'; this.box = rect(s, this.el); this.el.style.transform = t; this.r = Math.min(parseFloat(getComputedStyle(this.el).borderTopLeftRadius) || 0, this.box.h / 2, this.box.w / 2); },
    paint: function () { ink(this); },
    step: function (dt) {
      var m = [this.tintTo, this.size, this.dx, this.dy].map(function (s) { return s.step(dt); }).some(Boolean);
      if (!this.card) this.el.style.transform = this.size.x || this.dx.x || this.dy.x ? 'translate(' + this.dx.x.toFixed(2) + 'px,' + this.dy.x.toFixed(2) + 'px) scale(' + (1 + 0.05 * this.size.x).toFixed(4) + ')' : '';
      return m;
    },
    draw: function (s) {
      var a = pane(this.box, this.card ? 0 : 3.2 * this.size.x); a[0] += this.dx.x; a[1] += this.dy.x;
      if (!this.card) { a[2] += Math.abs(this.dx.x) * 0.35 - Math.abs(this.dy.x) * 0.15; a[3] += Math.abs(this.dy.x) * 0.35 - Math.abs(this.dx.x) * 0.15; }
      s.pane({ a: a, r: Math.min(this.r + 3.2 * this.size.x, a[2], a[3]), tint: tint(this), glow: [this.at[0], this.at[1], 0.22 * Math.max(0, this.size.x)], over: this.el.hasAttribute('data-over') });
    }
  };

  /** 물방울 단추. 둥근 방울이 단추에 녹아들며 일을 시작하고, 끝나면 글이 바뀐다.
   *  <button data-glass="drop"><i>그림</i><b data-done="저장됨">저장</b></button>, el.work = 약속(Promise)을 돌려주는 함수 */
  function Drop(el, stage) {
    base(this, el, stage); this.reads = true; this.near = new Spring(0, 260, 17); this.size = new Spring(0, 520, 24);
    this.drop = el.querySelector('i'); this.word = el.querySelector('b'); var self = this, first = this.word.textContent, busy = false;
    this.word.setAttribute('data-first', first);
    this.word.setAttribute('aria-live', 'polite');
    press(el, function () { self.size.to = 1; stage.wake(); }, null, function () { self.size.to = 0; stage.wake(); });
    el.addEventListener('click', function () {
      if (busy) return; busy = true; self.near.to = 1; stage.wake();
      Promise.resolve().then(function () { return el.work && el.work(); }).then(function () { self.word.textContent = self.word.getAttribute('data-done'); el.setAttribute('data-state', 'done'); return new Promise(function (r) { setTimeout(r, 1600); }); },
        function () { self.word.textContent = '다시'; return new Promise(function (r) { setTimeout(r, 1600); }); })
        .then(function () { self.word.textContent = first; el.removeAttribute('data-state'); self.near.to = 0; busy = false; stage.wake(); });
    });
  }
  Drop.prototype = {
    measure: function (s) { this.drop.style.transform = ''; this.box = rect(s, this.el); this.d = rect(s, this.drop); this.b = rect(s, this.word); },
    paint: function () { ink(this); },
    step: function (dt) { var m = [this.tintTo, this.near, this.size].map(function (s) { return s.step(dt); }).some(Boolean); this.drop.style.transform = 'translateX(' + (this.go() * this.near.x).toFixed(2) + 'px)'; return m; },
    go: function () { return this.b.x - this.d.x - this.d.w + 16; },
    draw: function (s) {
      var g = 2.5 * this.size.x, a = pane(this.b, g), b = pane(this.d, g); b[0] += this.go() * this.near.x;
      s.pane({ a: a, r: a[3], b: b, br: b[3], k: 9 + 17 * clamp(this.near.x, 0, 1), tint: tint(this) });
    }
  };

  /** 스위치 63×28. 손잡이는 평소 흰색이다가 누르면 투명한 유리로 부풀어 길을 비춘다. 안에 <input type="checkbox" role="switch"> */
  function Switch(el, stage) {
    base(this, el, stage); this.input = el.querySelector('input'); this.pos = new Spring(this.input.checked ? 1 : 0, 380, 27); this.lift = new Spring(0, 420, 25);
    var self = this, moved = false, x0, p0;
    press(el, function (e) { self.skip = false; self.lift.to = 1; moved = false; x0 = e.clientX; p0 = self.input.checked ? 1 : 0; stage.wake(); }, function (e) {
      if (Math.abs(e.clientX - x0) > 4) moved = true;
      if (moved) { self.pos.to = clamp(p0 + (e.clientX - x0) / 22, 0, 1); stage.wake(); }
    }, function (e, cut) {
      self.lift.to = 0;
      if (cut) self.pos.to = self.input.checked ? 1 : 0;
      else if (moved) { var want = self.pos.to > 0.5; skip(self); if (want !== self.input.checked) { self.input.checked = want; self.input.dispatchEvent(new Event('change', { bubbles: true })); } self.pos.to = want ? 1 : 0; }
      stage.wake();
    });
    el.addEventListener('click', function (e) { if (self.skip) { e.preventDefault(); self.skip = false; } }, true);
    this.input.addEventListener('change', function () {
      self.pos.to = self.input.checked ? 1 : 0;
      if (!self.lift.to && !calm.matches) { self.lift.to = 1; setTimeout(function () { self.lift.to = 0; stage.wake(); }, 170); }   // 톡 눌러도 유리가 보이게
      stage.wake();
    });
  }
  function thumb(s, x, y, hw, hh, up, v, max) {
    var st = clamp(v * 0.012, -0.22, 0.22), g = Math.max(0, up);
    var w = hw * (1 + 0.42 * g) * (1 + Math.abs(st)), h = hh * (1 + 0.42 * g) * (1 - Math.abs(st) * 0.5);
    s.pane({ a: [x, y, w, h], r: h, tint: [1, 1, 1, clamp(1 - g, 0.04, 1)], blur: 0, bevel: h * 0.75, bend: h * 1.1 * clamp(g, 0, 1), split: 1.4, shine: 0.25 + 0.55 * clamp(g, 0, 1), shade: 0.13, sat: 1, over: true });
  }
  Switch.prototype = {
    measure: function (s) { this.box = rect(s, this.el); },
    paint: function () { },
    step: function (dt) { var a = this.pos.step(dt), b = this.lift.step(dt); return a || b; },
    draw: function (s) {
      var x = this.box.x + this.box.w / 2, y = this.box.y + this.box.h / 2, c = hex(s.accent), p = clamp(this.pos.x, 0, 1), off = [0.47, 0.49, 0.53];
      var t = [mix(off[0], c[0], p), mix(off[1], c[1], p), mix(off[2], c[2], p), mix(0.55, 1, p)];
      s.bar([x, y, 31.5, 14], 14, t, t, 0);
      thumb(s, x + mix(-10, 10, this.pos.x), y, 19.5, 12, this.lift.x, this.pos.v * 2.4);
    }
  };

  /** 밀대. 안에 <input type="range">. 손잡이가 길을 비춘다. */
  function Slider(el, stage) {
    base(this, el, stage); this.input = el.querySelector('input'); this.pos = new Spring(this.part(), 900, 52); this.lift = new Spring(0, 420, 25);
    var self = this;
    this.input.addEventListener('input', function () { self.pos.to = self.part(); stage.wake(); });
    press(this.input, function () { self.lift.to = 1; stage.wake(); }, null, function () { self.lift.to = 0; stage.wake(); });
  }
  Slider.prototype = {
    part: function () { var i = this.input, a = i.min === '' ? 0 : +i.min, b = i.max === '' ? 100 : +i.max; return b > a ? (i.value - a) / (b - a) : 0; },
    measure: function (s) { this.box = rect(s, this.input); },
    paint: function () { },
    step: function (dt) { var a = this.pos.step(dt), b = this.lift.step(dt); return a || b; },
    draw: function (s) {
      var b = this.box, y = b.y + b.h / 2, x = b.x + 19 + (b.w - 38) * this.pos.x, c = hex(s.accent).concat(1);
      s.bar([b.x + b.w / 2, y, b.w / 2, 3], 3, c, [0.47, 0.49, 0.53, 0.55], x);
      thumb(s, x, y, 19, 12, this.lift.x, this.pos.v * 3);
    }
  };

  /** 묶음 단추. 고른 표시가 유리 렌즈가 되어 글자를 휘며 옮겨 간다. 끌어도 된다. 안에 <button aria-pressed>들 */
  function Tabs(el, stage) {
    base(this, el, stage); this.reads = true; this.keys = [].slice.call(el.querySelectorAll('button')); this.now = Math.max(0, this.keys.findIndex(function (k) { return k.getAttribute('aria-checked') === 'true'; }));
    this.x = new Spring(0, 330, 27); this.wd = new Spring(0, 330, 27); this.lift = new Spring(0, 340, 24);
    el.setAttribute('role', 'radiogroup'); var self = this, moved, x0, c0;
    this.keys.forEach(function (k, n) {
      k.setAttribute('role', 'radio');
      k.addEventListener('click', function () { if (!self.skip) self.pick(n, true); });
      k.addEventListener('keydown', function (e) { var d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); var t = (n + d + self.keys.length) % self.keys.length; self.pick(t, true); self.keys[t].focus(); } });
    });
    press(el, function (e) { self.skip = false; moved = false; x0 = e.clientX; c0 = self.x.to; var r = stage.root.getBoundingClientRect().left, b = self.at[self.now]; self.hold = Math.abs(e.clientX - r - b.x - b.w / 2) < b.w / 2; if (self.hold) { self.lift.to = 1; stage.wake(); } }, function (e) {
      if (!self.hold) return; if (Math.abs(e.clientX - x0) > 5) moved = true;
      if (moved) { var f = self.at[0], l = self.at[self.at.length - 1]; self.x.to = clamp(c0 + e.clientX - x0, f.x + f.w / 2, l.x + l.w / 2); stage.wake(); }
    }, function (e, cut) {
      self.lift.to = 0; self.hold = false;
      if (cut) self.pick(self.now); else if (moved) { skip(self); var best = 0; self.at.forEach(function (b, n) { if (Math.abs(b.x + b.w / 2 - self.x.to) < Math.abs(self.at[best].x + self.at[best].w / 2 - self.x.to)) best = n; }); self.pick(best, true); }
      stage.wake();
    });
  }
  Tabs.prototype = {
    pick: function (n, tell) {
      var was = this.now, self = this, s = this.stage; this.now = n;
      this.keys.forEach(function (k, i) { k.setAttribute('aria-checked', String(i === n)); k.tabIndex = i === n ? 0 : -1; });
      var b = this.at[n]; this.x.to = b.x + b.w / 2; this.wd.to = b.w / 2;
      if (was !== n && !this.lift.to && !calm.matches) { this.lift.to = 1; clearTimeout(this.wait); this.wait = setTimeout(function () { self.lift.to = 0; s.wake(); }, 210); }
      if (tell && was !== n) this.el.dispatchEvent(new CustomEvent('pick', { detail: n, bubbles: true }));
      s.wake();
    },
    measure: function (s) {
      var self = this; this.box = rect(s, this.el); this.at = this.keys.map(function (k) { return rect(s, k); });
      this.pick(this.now); this.x.x = this.x.to; this.wd.x = this.wd.to;
      if (!s.gl) return;
      // 렌즈가 글자까지 휘게 하려고 글자를 그림으로 떠 둔다. 읽어 주는 글과 누르는 자리는 원래 단추 그대로
      var gl = s.gl, c = document.createElement('canvas'), d = Math.min(global.devicePixelRatio || 1, 3), g = c.getContext('2d'); c.width = Math.ceil(this.box.w * d); c.height = Math.ceil(this.box.h * d);
      this.inkAt = [this.box.x, this.box.y, c.width / d, c.height / d];
      g.scale(d, d); g.textAlign = 'center'; g.textBaseline = 'middle';
      this.keys.forEach(function (k, n) { var t = getComputedStyle(k), b = self.at[n]; g.font = t.fontWeight + ' ' + t.fontSize + ' ' + t.fontFamily; g.fillText(k.textContent.trim(), b.x - self.box.x + b.w / 2, b.y - self.box.y + b.h / 2 + 1); });
      if (!this.ink) this.ink = s.texture(false);
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.ink); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    },
    paint: function () { ink(this); },
    step: function (dt) { return [this.tintTo, this.x, this.wd, this.lift].map(function (s) { return s.step(dt); }).some(Boolean); },
    draw: function (s) {
      var gl = s.gl, b = this.box, a = pane(b), g = clamp(this.lift.x, 0, 1.2), st = clamp(Math.abs(this.x.v) * 0.00016, 0, 0.18), y = b.y + b.h / 2;
      s.pane({ a: a, r: a[3], tint: tint(this) });
      var hw = this.wd.x * (1 + st) + 5 * g, hh = (b.h / 2 - 5) * (1 - st * 0.5) + 9 * g, clip = [this.x.x, y, hw, hh], fg = this.dark ? WHITE : DARK;
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.ink);
      var o = { quad: this.inkAt, view: [s.w, s.h], ink: 2, at: this.inkAt, clip: clip, cr: hh, color: fg, mode: 0 };
      s.use(s.inkp, o);
      var on = this.dark ? DARK : WHITE, pill = (this.dark ? WHITE : DARK).concat(0.95 * clamp(1 - g, 0, 1));   // 밝은 유리에는 짙은 표시, 어두운 유리에는 흰 표시
      if (pill[3] > 0.01) s.bar(clip, hh, pill, pill, 1e5);
      o.color = on.map(function (v, n) { return mix(v, fg[n], clamp(g * 1.6, 0, 1)); }); o.mode = 1; s.use(s.inkp, o);
      if (g > 0.01) s.pane({ a: clip, r: hh, tint: [1, 1, 1, 0.05], blur: 0, bevel: hh * 0.6, bend: hh * 0.95, split: 1.5, shine: 0.75, shade: 0.14, sat: 1.05, alpha: clamp(g * 2.5, 0, 1), over: true });
    }
  };

  /** 메뉴. 단추가 그대로 커져 목록이 된다. <div data-glass="menu"><button>…</button><div role="menu"><button role="menuitem">…</button></div></div> */
  function Menu(el, stage) {
    base(this, el, stage); this.reads = true; this.key = el.querySelector('button'); this.list = el.querySelector('[role=menu]'); this.open = new Spring(0, 300, 24); this.face = this.key;
    var self = this; this.key.setAttribute('aria-haspopup', 'menu'); this.key.setAttribute('aria-expanded', 'false'); this.list.inert = true;
    this.key.addEventListener('click', function () { self.toggle(true); });
    this.list.addEventListener('click', function (e) { if (e.target.closest('[role=menuitem]')) self.toggle(false, true); });
    stage.listen(document, 'pointerdown', function (e) { if (self.open.to && !el.contains(e.target)) self.toggle(false); });
    el.addEventListener('keydown', function (e) {
      if (!self.open.to) return; var all = [].slice.call(self.list.querySelectorAll('[role=menuitem]')), n = all.indexOf(document.activeElement);
      if (e.key === 'Escape') self.toggle(false, true); else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); all[(n + (e.key === 'ArrowDown' ? 1 : -1) + all.length) % all.length].focus(); }
    });
  }
  Menu.prototype = {
    toggle: function (on, back) {
      this.open.to = on ? 1 : 0; this.open.k = on ? 300 : 480; this.open.c = on ? 24 : 40;      // 닫을 때는 더 빠르게
      this.key.setAttribute('aria-expanded', String(on)); this.list.inert = !on; this.el.classList.toggle('is-open', on); this.box = on ? this.big : this.small;
      this.face = on ? this.list : this.key; if (!this.stage.gl) this.key.style.backgroundColor = '';
      if (on) this.list.style.visibility = 'visible';                                          // 보여야 초점이 간다
      if (on) this.list.querySelector('[role=menuitem]').focus({ preventScroll: true }); else if (back) this.key.focus({ preventScroll: true });
      this.stage.read(); this.stage.wake();
    },
    measure: function (s) { this.small = rect(s, this.key); var t = this.list.style.transform; this.list.style.transform = 'none'; this.big = rect(s, this.list); this.list.style.transform = t; this.r = parseFloat(getComputedStyle(this.list).borderTopLeftRadius) || 22; this.box = this.open.to ? this.big : this.small; },
    paint: function () { ink(this); },
    step: function (dt) {
      var m = [this.tintTo, this.open].map(function (s) { return s.step(dt); }).some(Boolean), o = this.open.x;
      this.list.style.opacity = clamp((o - 0.45) / 0.4, 0, 1).toFixed(3); this.list.style.visibility = this.open.to || o > 0.3 ? 'visible' : 'hidden'; this.key.style.opacity = clamp(1 - o / 0.3, 0, 1).toFixed(3);
      return m;
    },
    draw: function (s) {
      var o = Math.max(0, this.open.x), a = pane(this.small), z = pane(this.big), h = clamp(o * 1.15, 0, 1.08), w = o;
      var L = mix(this.small.x, this.big.x, w), R = mix(this.small.x + this.small.w, this.big.x + this.big.w, w), T = mix(this.small.y, this.big.y, h), B = mix(this.small.y + this.small.h, this.big.y + this.big.h, h);
      var hx = (R - L) / 2, hy = (B - T) / 2, big = clamp(o, 0, 1);
      s.pane({ a: [L + hx, T + hy, hx, hy], r: Math.min(mix(a[3], this.r, big), hx, hy), tint: tint(this), over: true, blur: mix(s.look.blur, s.look.blur + 3, big), split: 1 - 0.4 * big });
    }
  };

  /** 돋보기. 끌면 사진을 휘어 키운다. */
  function Lens(el, stage) {
    base(this, el, stage); this.x = new Spring(0, 520, 34); this.y = new Spring(0, 520, 34); this.lift = new Spring(0, 420, 22); this.off = [0, 0]; var self = this, s0, o0;
    press(el, function (e) { e.preventDefault(); s0 = [e.clientX, e.clientY]; o0 = self.off.slice(); self.lift.to = 1; stage.wake(); }, function (e) { self.move(o0[0] + e.clientX - s0[0], o0[1] + e.clientY - s0[1]); }, function () { self.lift.to = 0; stage.wake(); });
    el.addEventListener('keydown', function (e) { var d = { ArrowLeft: [-16, 0], ArrowRight: [16, 0], ArrowUp: [0, -16], ArrowDown: [0, 16] }[e.key]; if (d) { e.preventDefault(); self.move(self.off[0] + d[0], self.off[1] + d[1]); } });
  }
  Lens.prototype = {
    move: function (x, y) { var b = this.box, s = this.stage; this.off = [clamp(x, -b.x, s.w - b.x - b.w), clamp(y, -b.y, s.h - b.y - b.h)]; this.x.to = this.off[0]; this.y.to = this.off[1]; s.wake(); },
    measure: function (s) { var t = this.el.style.transform; this.el.style.transform = 'none'; this.box = rect(s, this.el); this.el.style.transform = t; if (this.off[0] || this.off[1]) this.move(this.off[0], this.off[1]); },
    paint: function () { },
    step: function (dt) { var m = [this.x, this.y, this.lift].map(function (s) { return s.step(dt); }).some(Boolean); this.el.style.transform = 'translate(' + this.x.x.toFixed(1) + 'px,' + this.y.x.toFixed(1) + 'px)'; return m; },
    draw: function (s) {
      var a = pane(this.box, 5 * this.lift.x), v = clamp(this.x.v * 0.00012, -0.1, 0.1), w = clamp(this.y.v * 0.00012, -0.1, 0.1); a[0] += this.x.x; a[1] += this.y.x; a[2] *= 1 + Math.abs(v) - Math.abs(w) * 0.6; a[3] *= 1 + Math.abs(w) - Math.abs(v) * 0.6;
      s.pane({ a: a, r: Math.min(a[2], a[3]), tint: [1, 1, 1, 0.02], blur: 0, bevel: a[3] * 0.42, bend: a[3] * 0.6, split: 0.7, zoom: 1.5, shine: 0.85, sat: 1.08, over: true });
    }
  };

  var KINDS = { button: Pane, card: Pane, drop: Drop, 'switch': Switch, slider: Slider, tabs: Tabs, menu: Menu, lens: Lens };

  global.Glass = { stage: function (root, options) { return new Stage(root, options); } };
})(window);
