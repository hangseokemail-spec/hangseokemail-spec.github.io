import json,concurrent.futures as cf,os,io,urllib.request
from PIL import Image
os.makedirs('th',exist_ok=True);os.makedirs('ths',exist_ok=True)
J=[('th',e['id'],['maxresdefault','hq720','sddefault','mqdefault']) for p in json.load(open('pairs.json')) for e in(p['hit'],p['plain'])]
J+=[('ths',e['id'],['frame0','oardefault']) for p in json.load(open('spairs.json')) for e in(p['hit'],p['plain'])]
def go(j):
    d,i,ns=j;f=f'{d}/{i}.jpg'
    if os.path.exists(f):return 1
    for n in ns:
        try:
            b=urllib.request.urlopen(f'https://i.ytimg.com/vi/{i}/{n}.jpg',timeout=20).read();im=Image.open(io.BytesIO(b)).convert('RGB')
            if im.width<=120:continue
            if d=='th':
                if n=='sddefault':im=im.crop((0,60,640,420))
                im=im.resize((640,360),Image.LANCZOS)
            else:im.thumbnail((360,640))
            im.save(f,quality=88);return 1
        except Exception:pass
    return 0
with cf.ThreadPoolExecutor(10) as ex:r=list(ex.map(go,J))
print(len(r),'받음',sum(r))
