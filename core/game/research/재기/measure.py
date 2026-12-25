import subprocess,sys,re,numpy as np,os
from concurrent.futures import ThreadPoolExecutor
def lufs(f):
    e=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',f,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    s=e[e.rfind('Summary'):]
    g=lambda p:(re.search(p,s) or [0,'nan'])[1]
    d=re.search(r'Duration: (\d+):(\d+):([\d.]+)',e)
    return float(g(r'I:\s+(-?[\d.]+)')),float(g(r'LRA:\s+([\d.]+)')),float(g(r'Peak:\s+(-?[\d.]+)')),int(d[2])*60+float(d[3])
def bpm(f):
    r=subprocess.run(['ffmpeg','-v','error','-t','90','-i',f,'-ac','1','-ar','11025','-f','f32le','-'],capture_output=True).stdout
    x=np.frombuffer(r,np.float32); h=128;n=512
    if len(x)<11025*8: return 0
    F=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x,n)[::h]*np.hanning(n),axis=1)); L=np.log1p(100*F)
    o=np.maximum(0,np.diff(L,axis=0)).sum(1); o-=np.convolve(o,np.ones(43)/43,'same')
    a=np.fft.irfft(np.abs(np.fft.rfft(o,2*len(o)))**2)[:len(o)]; fr=11025/h; B=np.arange(60,200,.5)
    def v(b): 
        return sum(np.interp(k*60*fr/b,np.arange(len(a)),a)/k**.5 for k in(1,2,4))*np.exp(-.5*(np.log2(b/120)/.9)**2)
    return B[np.argmax([v(b) for b in B])]
def one(f): 
    try:return (f,)+lufs(f)+(bpm(f),)
    except Exception as e:return (f,str(e))
with ThreadPoolExecutor(4) as p:
    for r in p.map(one,sys.argv[1:]): print(*r,sep='\t',flush=True)
