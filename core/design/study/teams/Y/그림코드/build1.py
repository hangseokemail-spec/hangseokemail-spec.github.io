import sys,base64,io
from PIL import Image,ImageFilter
src,q=sys.argv[1],int(sys.argv[2])
im=Image.open(src).convert('RGBA')
def b(i,q,**k):
    f=io.BytesIO();i.save(f,'WEBP',quality=q,method=6,**k);return 'data:image/webp;base64,'+base64.b64encode(f.getvalue()).decode()
bg=Image.open('/tmp/mk/obg.png').convert('RGB')
sh=Image.new('RGBA',(683,512),(0,8,40,0));a=im.getchannel('A').resize((683,512))
from PIL import ImageDraw,ImageChops
m=Image.new('L',a.size,255);ImageDraw.Draw(m).polygon([(35,95),(100,115),(108,245),(180,260),(180,345),(35,345)],fill=0);m=m.filter(ImageFilter.GaussianBlur(7));a=ImageChops.multiply(a,m)
near=a.filter(ImageFilter.GaussianBlur(9));sh.putalpha(near.point(lambda v:int(v*.62)))
t=open('/tmp/mk/t1.html').read()
t=t.replace('@BG@',b(bg,86)).replace('@OC@',b(im,q,alpha_quality=90)).replace('@SH@',b(sh,60))
open('/tmp/mk/w.html','w').write(t);print(len(t))
