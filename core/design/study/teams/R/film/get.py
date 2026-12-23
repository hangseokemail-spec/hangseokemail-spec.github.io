import json,sys,re,subprocess,os
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
n,i=sys.argv[1:]
f='j-'+n+'.json'
for k in range(3):
    subprocess.run(['curl','-sL','-m','40',f'https://www.loc.gov/item/{i}/?fo=json','-o',f])
    try:d=json.load(open(f));break
    except Exception:subprocess.run(['sleep','4'])
u=re.search(r'fsac/(\w+/\w+/\w+?)(?:v|r|_150px|t)\.',json.dumps(d['item'].get('image_url') or d['resources'])).group(1)
for sfx in('u.tif',):
    r=subprocess.run(['curl','-sL','-m','100','-w','%{http_code}','-o','t-'+n+'.tif',f'https://tile.loc.gov/storage-services/master/pnp/fsac/{u}{sfx}'],capture_output=True,text=True).stdout
try:
    m=Image.open('t-'+n+'.tif');s=m.size;m=m.convert('RGB');m.thumbnail((3000,3000),Image.LANCZOS);m.save(n+'.jpg',quality=93);print(n,u,r,s,m.size)
except Exception as e:print(n,u,r,e)
os.path.exists('t-'+n+'.tif') and os.remove('t-'+n+'.tif')
