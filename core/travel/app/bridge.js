/* 옛 앱의 claude.use('sample'|'mcp'|'assets'|'db'|'user')를 이 서버 길(/api/*)로 잇는 다리(2026-12-18 여행-후기-앱).
   12/20 「여행 계획 세우기」 공개판: 로그인하지 않은 기기는 장소 찾기·길찾기 도구(mcp)만 서버로, 가고 싶은 곳·코스는
   이 기기 브라우저(localStorage)에만 남긴다. 서버 Claude(sample)·사진 올리기(assets)·함께 쓰는 기록(서버 store)은 주인 열쇠로 연 기기만. */
(function(){
  const J=async(url,o)=>{const r=await fetch(url,Object.assign({credentials:'same-origin'},o||{}));let j=null;try{j=await r.json()}catch{}
    if(!r.ok){const e=new Error((j&&j.message)||('HTTP '+r.status));e.code=(j&&j.error)||('http_'+r.status);e.status=r.status;throw e}return j};
  const post=(url,body)=>J(url,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});

  /* Claude에게 묻기 — 서버가 공용 API 키로 부른다(웹 검색 포함). onText는 받는 동안 '생각 중' 표시용 */
  async function sample(prompt,o){o=o||{};
    let n=0;const tick=o.onText?setInterval(()=>{n+=40;try{o.onText({text:'.'.repeat(n)})}catch{}},1000):null;
    try{const r=await post('/api/ai',{prompt:String(prompt),tier:o.modelTier||'default',web:!!o.webSearch});
      return {text:r.text||'',truncated:!!r.truncated}}
    catch(e){if(e.status===429)e.code='rate_limited';throw e}
    finally{if(tick)clearInterval(tick)}}
  sample.limits=async()=>({webSearch:true});

  /* 관광공사·카카오·행안부 도구 — 같은 서버 안에서 바로 */
  const mcp={async callTool(server,tool,input){
    const r=await fetch('/api/tool/'+encodeURIComponent(tool),{method:'POST',credentials:'same-origin',headers:{'content-type':'application/json'},body:JSON.stringify(input||{})});
    let j=null;try{j=await r.json()}catch{}
    if(r.ok&&j&&!j.error)return {payload:j};
    const e=new Error((j&&j.message)||'도구 오류');e.code=r.status===401?'not_granted':'tool_error';e.result={structuredContent:j||{error:'http_'+r.status,message:''}};throw e}};

  /* 사진 올리기 → 서버 /up/<이름>.jpg */
  const assets={async upload(blob){const r=await J('/api/photo',{method:'POST',headers:{'content-type':blob.type||'image/jpeg'},body:blob});return {url:r.url}}};

  /* 기록(후기·별점·또 갈래·가고 싶은 곳) — 서버 store.json 한 벌, 식구 모두 같이 봄 */
  function collection(){return {
    doc(id){return {
      set:v=>J('/api/store/'+encodeURIComponent(id),{method:'PUT',headers:{'content-type':'application/json'},body:JSON.stringify(v)}),
      delete:()=>J('/api/store/'+encodeURIComponent(id),{method:'DELETE'}),
      get:async()=>{const a=await J('/api/store');const v=(a.docs||{})[id];return v?{exists:true,data:()=>v}:{exists:false,data:()=>null}}}},
    onSnapshot(cb,err){let stop=false,last='';
      const pull=async()=>{try{const a=await J('/api/store');const s=JSON.stringify(a.docs||{});if(s!==last){last=s;
          cb({metadata:{fromCache:false},docs:Object.entries(a.docs||{}).map(([id,v])=>({id,data:()=>v}))})}}catch(e){err&&err(e)}};
      pull();const t=setInterval(()=>{if(!stop&&!document.hidden)pull()},60000);
      return ()=>{stop=true;clearInterval(t)}}}}
  const db={collection};
  const user={id:async()=>'family'};

  /* 열쇠 없는 기기: 이 브라우저에만 저장(서버로 보내지 않음) */
  const LK='seoks-travel-plan-v1';
  const lget=()=>{try{return JSON.parse(localStorage.getItem(LK)||'{}')||{}}catch{return {}}};
  const lput=d=>{try{localStorage.setItem(LK,JSON.stringify(d))}catch{}};
  const subs=new Set();
  const emit=()=>{const d=lget();const snap={metadata:{fromCache:false},docs:Object.entries(d).map(([id,v])=>({id,data:()=>v}))};subs.forEach(cb=>{try{cb(snap)}catch{}})};
  function lcollection(){return {
    doc(id){return {
      set:async v=>{if(/^(crq_|trip_|note_)/.test(id))return;const d=lget();d[id]=v;lput(d);emit()},   // 요청 대기열·기록은 열쇠 없이는 안 만듦
      delete:async()=>{const d=lget();delete d[id];lput(d);emit()},
      get:async()=>{const v=lget()[id];return v?{exists:true,data:()=>v}:{exists:false,data:()=>null}}}},
    onSnapshot(cb){subs.add(cb);setTimeout(emit,0);return ()=>subs.delete(cb)}}}
  const ldb={collection:lcollection};
  const luser={id:async()=>'me'};

  window.claude={use:async name=>{
    const T=window.__TRAVEL__||{};
    if(T.authed)return {sample,mcp,assets:T.public?null:assets,db,user}[name]||null;
    if(T.public)return {mcp,db:ldb,user:luser}[name]||null;
    return null}};
})();
