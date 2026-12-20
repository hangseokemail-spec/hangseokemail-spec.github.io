# 아홉 날짜 사진 → shots/seasons.jpg (마당 위·아래 띠만)
from PIL import Image, ImageDraw
N = ['03-25', '04-10', '05-20', '07-15', '09-01', '10-25', '11-15', '12-20', '01-20']
tiles = []
for n in N:
    im = Image.open('shots/' + n + '.jpg'); w, h = im.size
    t = im.crop((0, int(h * .27), w, int(h * .46))); b = im.crop((0, int(h * .84), w, int(h * .99)))
    c = Image.new('RGB', (w, t.size[1] + b.size[1]), 'white'); c.paste(t, (0, 0)); c.paste(b, (0, t.size[1]))
    c = c.resize((c.size[0] // 2, c.size[1] // 2)); d = ImageDraw.Draw(c); d.rectangle((0, 0, 44, 14), fill='white'); d.text((4, 2), n, fill='black'); tiles.append(c)
W, H = tiles[0].size; M = Image.new('RGB', (W * 3, H * 3), 'white')
for i, t in enumerate(tiles): M.paste(t, ((i % 3) * W, (i // 3) * H))
M.save('shots/seasons.jpg', quality=85)
