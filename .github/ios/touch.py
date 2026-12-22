"""아이패드 시뮬레이터의 진짜 사파리에서 손가락 터치로 세로선을 시험한다."""
import base64, json, os, subprocess, sys, time, urllib.request
BASE = os.environ.get('BASE', 'http://localhost:8000')
os.makedirs('shots', exist_ok=True)
if BASE.startswith('http://localhost'): subprocess.Popen([sys.executable, '-m', 'http.server', '8000'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
L = json.loads(subprocess.check_output(['xcrun', 'simctl', 'list', 'devices', 'available', '-j']))['devices']
D = [(r, d) for r, v in L.items() for d in v if 'iOS' in r and d['name'].startswith('iPad Pro')]
W = os.environ.get('IOS', ''); D = [x for x in D if W in x[0]] or D; print(sorted({x[0].split('.')[-1] for x in D}), flush=True)
D.sort(key=lambda x: ('13' in x[1]['name'] or '12.9' in x[1]['name'], x[0])); R, dev = D[-1]; print(R, dev['name'], flush=True)
subprocess.run(['xcrun', 'simctl', 'boot', dev['udid']]); subprocess.run(['xcrun', 'simctl', 'bootstatus', dev['udid'], '-b'], stdout=subprocess.DEVNULL, timeout=400)
subprocess.run(['sudo', 'safaridriver', '--enable']); subprocess.Popen(['safaridriver', '-p', '4444']); time.sleep(3)
subprocess.run(['open', '-a', 'Simulator'])
for _ in range(8):
    if subprocess.run(['xcrun', 'simctl', 'openurl', dev['udid'], BASE + '/ta/#NVDA']).returncode == 0: break
    time.sleep(10)
time.sleep(40); snap = lambda n: subprocess.run(['xcrun', 'simctl', 'io', dev['udid'], 'screenshot', f'shots/{n}.png'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
snap('boot')
def wd(m, p, b=None, t=120):
    r = urllib.request.Request('http://localhost:4444' + p, method=m, data=None if b is None else json.dumps(b).encode(), headers={'content-type': 'application/json'})
    try: return json.loads(urllib.request.urlopen(r, timeout=t).read())['value']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode()[:600])
for k in range(3):
    try:
        S = wd('POST', '/session', {'capabilities': {'alwaysMatch': {'browserName': 'safari', 'platformName': 'iOS', 'safari:useSimulator': True, 'safari:deviceUDID': dev['udid']}}}, 300); break
    except Exception as e: print('세션', e, flush=True); snap(f'session{k}'); time.sleep(10)
s = '/session/' + S['sessionId']; print({k: S['capabilities'].get(k) for k in ('browserVersion', 'safari:platformVersion', 'platformName')}, flush=True)
js = lambda c, *a: wd('POST', s + '/execute/sync', {'script': c, 'args': list(a)})
REC = """window.__L=[];window.__E={};['touchstart','touchmove','touchend','touchcancel','pointerdown','pointermove','pointerup','pointercancel','contextmenu','selectionchange','click'].forEach(t=>document.addEventListener(t,e=>{__E[t]=(__E[t]||0)+1;if(t==='pointerdown')__E.type=e.pointerType+' trusted '+e.isTrusted},true));
window.__T=setInterval(()=>{const t=[...document.querySelectorAll('.skc-t')].find(e=>e.offsetParent),x=document.querySelector('#xline');const o=[[...document.querySelectorAll('[data-cur]')].some(e=>e.getAttribute('visibility')==='visible')||!!(x&&!x.hidden),t?t.innerText.replace(/\\n+/g,' | '):'',String(getSelection()),Math.round(scrollY)].join(' ~ ');if(__L[__L.length-1]!==o)__L.push(o)},50)"""
bad = 0
def press(name, sel, fx, fy, dx, dy=0, hold=700):
    global bad
    r = js("const q=[...document.querySelectorAll(arguments[0])].pop();q.scrollIntoView({block:'center'});const b=q.getBoundingClientRect();return [b.x,b.y,b.width,b.height,innerWidth,innerHeight]", sel); time.sleep(1)
    r = js("const b=[...document.querySelectorAll(arguments[0])].pop().getBoundingClientRect();return [b.x,b.y,b.width,b.height,innerWidth,innerHeight]", sel)
    x, y = round(r[0] + r[2] * fx), round(r[1] + r[3] * fy); js(REC)
    P = lambda **k: k
    A = [P(type='pointerMove', duration=0, x=x, y=y), P(type='pointerDown', button=0), P(type='pause', duration=hold)] + [P(type='pointerMove', duration=60, x=round(x + dx * i / 8), y=round(y + dy * i / 8)) for i in range(1, 9)] + [P(type='pause', duration=2500), P(type='pointerUp', button=0)]
    sh = subprocess.Popen(f"sleep {hold/1000 + 1.6}; xcrun simctl io {dev['udid']} screenshot shots/{name}.png", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wd('POST', s + '/actions', {'actions': [{'type': 'pointer', 'id': 'f1', 'parameters': {'pointerType': 'touch'}, 'actions': A}]}); time.sleep(.6); sh.wait()
    log, ev, end = js("clearInterval(__T);const r=[__L,__E];const o=__L[__L.length-1];return [r[0],r[1],o]")
    print('\n##', name, r, (x, y), json.dumps(ev), *log, sep='\n  ', flush=True)
    on = [q for q in log if q.startswith('true')]; ok = len(on) > 1 and end.startswith('false') and all(q.split(' ~ ')[2] == '' for q in log) and len({q.split(' ~ ')[1] for q in on}) > 1
    print('  ', '통과' if ok else '안 됨', flush=True); bad += not ok
def go(u, sel, t=25):
    wd('POST', s + '/url', {'url': BASE + u})
    for _ in range(t * 2):
        if js('return !!document.querySelector(arguments[0])', sel): time.sleep(2); return
        time.sleep(.5)
    print('못 찾음', u, sel, flush=True); open('shots/miss.png', 'wb').write(base64.b64decode(wd('GET', s + '/screenshot')))
def run(f):
    global bad
    try: f()
    except Exception as e: bad += 1; print('오류', e, flush=True)
def t1(): go('/ta/#NVDA', '.skc-p svg'); press('ta', '.skc-p svg', .8, .8, -120)
def t2(): press('ta-빠르게', '.skc-p svg', .5, .3, 100, 0, 60)
def t3(): go('/chart/index.html#NVDA', '#chart-macd canvas'); press('app-macd', '#chart-macd', .8, .5, -120)
def t4(): press('app-rsi', '#chart-rsi', .6, .5, 120)
def t5():
    go('/brief/#front', '.nf-ch', 40); r = js("const b=document.querySelector('.nf-ch').getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]")
    wd('POST', s + '/actions', {'actions': [{'type': 'pointer', 'id': 'f1', 'parameters': {'pointerType': 'touch'}, 'actions': [dict(type='pointerMove', duration=0, x=round(r[0]), y=round(r[1])), dict(type='pointerDown', button=0), dict(type='pause', duration=60), dict(type='pointerUp', button=0)]}]}); time.sleep(4)
    print('브리프 차트 열림', js("return !!document.querySelector('dialog.skc-d[open]')"), flush=True); press('brief', 'dialog.skc-d .skc-p svg', .7, .8, -120)
for f in (t1, t2, t3, t4, t5): run(f)
print('실패', bad); sys.exit(bad > 0)
