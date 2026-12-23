import re,io
from f import get
from PIL import Image
S={"ganadi":"dyu-ganadi-9","utang":"dashing-utang-3","eong":"little-eongsoongi-2","chiiemo":"small-cute-chiikawa-7","heun":"daily-life-in-hhnm","duck":"the-duck-ver-19","bear":"broken-bear-ver-6","zan":"zanmang-loopy-ver16"}
import sys
for k in sys.argv[1:]:
    b=get("https://e.kakao.com/t/"+S[k]).decode("utf8","ignore")
    u=list(dict.fromkeys(re.findall(r'https://item\.kakaocdn\.net/do/[0-9a-f]+',b))); n=0
    for x in u[2:48]:
        d=get(x)
        try: im=Image.open(io.BytesIO(d))
        except: continue
        f=getattr(im,"n_frames",1)
        if f>1:
            du=[]
            for i in range(f): im.seek(i); im.load(); du.append(im.info.get("duration",0))
            open(f"../anim/{k}{n}.webp","wb").write(d); print(k,n,im.format,im.size,f,"장",sum(du),"ms",du[:30],flush=True); n+=1
        if n>=6: break
    if not n: print(k,"움직이는 것 없음",len(u))
