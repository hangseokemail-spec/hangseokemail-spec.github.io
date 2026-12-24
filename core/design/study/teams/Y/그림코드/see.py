import sys
from PIL import Image
a=Image.open(f'/tmp/mk/{sys.argv[1]}.jpg');b=a.resize((1366,1024));t=a.resize((240,180));b.save('/tmp/mk/v.jpg')
if len(sys.argv)>2:
    x=[int(v) for v in sys.argv[2].split(',')];c=a.crop(x);d=Image.new('RGB',(c.width+250,c.height));d.paste(c,(0,0));d.paste(t,(c.width+5,0));d.save('/tmp/mk/v2.jpg')
