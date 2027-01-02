# 되풀이 구간을 잘라 이음매를 겹쳐 붙이고, 앞뒤에 이어질 소리를 덧대 저장한다
import numpy as np,subprocess,sys,json
from scipy.signal import stft
SR=48000;PRE=.2;POST=.35;TARGET=-15.3
S=dict(cloud=[(9.05,59.05)],king=[(34.78,63.27)],neon=[(40.84,45.85)],pixel=[(48.92,81.16)],swing=[(36.26,72.84)],station=[(15.20,78.857)],stars=[(17.89,38.71)])
name=sys.argv[1];seg=S[name]
raw=subprocess.run(['ffmpeg','-v','error','-i',f'/tmp/w/mus/{name}.mp3','-ar',str(SR),'-ac','2','-f','f32le','-'],capture_output=True).stdout
x=np.frombuffer(raw,'f4').reshape(-1,2);m=x.mean(1)
def ons(c,w):  # 5ms 단위 소리 시작 세기
    H=240;a=int((c-w)*SR);s=m[a:a+int(2*w*SR)+1024];_,_,Z=stft(s,SR,nperseg=1024,noverlap=1024-H,boundary=None,padded=False)
    o=np.maximum(0,np.diff(np.log(abs(Z)+1e-3),axis=1)).sum(0);return o
def best(a,b):  # b를 a에 맞추는 어긋남(초)
    A=ons(a,1.2);r=[]
    for d in np.arange(-.09,.0901,.005):
        B=ons(b+d,1.2);n=min(len(A),len(B));r.append((np.corrcoef(A[:n],B[:n])[0,1],d))
    c,d=max(r);print('  맞춤 곡선',' '.join('%.1f'%(v*10) for v,_ in r[::3]))
    # 파형으로 한 번 더
    i=int((a-1)*SR);q=[]
    for e in range(-240,241,8):
        j=int((b+d-1)*SR)+e;q.append((np.corrcoef(m[i:i+2*SR],m[j:j+2*SR])[0,1],e/SR))
    w,e=max(q);return (d+e if w>.35 else d),c,w
info=[];st=[a for a,_ in seg];en=[a+l for a,l in seg];n=len(seg)
for k in range(n):
    nx=(k+1)%n;d,c,w=best(st[nx],en[k]);en[k]+=d
    # 가장 센 박 바로 앞에서 잇는다
    o=ons(st[nx],.9);t=np.argmax(o)*.005-.9+.0107;sh=t-.03;info.append((round(d,3),round(float(c),2),round(float(w),2),round(sh,2)))
    en[k]+=sh;st[nx]+=sh
F=int(.024*SR);t=np.linspace(0,np.pi/2,F)[:,None];parts=[]
for k in range(n):
    a,b=int(st[k]*SR),int(en[k]*SR);pr=(k-1)%n;y=x[a:b].copy()
    # 앞머리: 지난 토막이 이어지는 소리와 겹친다
    p=int(en[pr]*SR);y[:F]=y[:F]*np.sin(t)+x[p:p+F]*np.cos(t);parts.append(y)
y=np.concatenate(parts);L=len(y)
out=np.concatenate([y[-int(PRE*SR):],y,y[:int(POST*SR)]])
tmp=f'/tmp/w/mus/{name}.f32';out.astype('f4').tofile(tmp)
e=subprocess.run(['ffmpeg','-hide_banner','-f','f32le','-ar',str(SR),'-ac','2','-i',tmp,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr
I=float([l for l in e.splitlines() if l.strip().startswith('I:')][-1].split()[1]);g=TARGET-I
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i',tmp,'-af',f'volume={g}dB,alimiter=limit=0.89:level=0:latency=1','-map_metadata','-1','-b:a','112k',f'/tmp/w/mus/out_{name}.mp3'],check=True)
print(name,json.dumps(dict(LOOP=round(L/SR,5),gain=round(g,1),joint=info)))
