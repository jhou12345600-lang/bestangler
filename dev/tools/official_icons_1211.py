"""官方 2026-12-11 images.rar：新版魚頭（搏魚畫面左上角，張嘴版）、裝備圖示（5 尺手竿 SR、0.2/0.4 號線、小物浮標、青荻）、
地圖上的小物池按鈕。Written to an extra atlas page img/ui-official2.webp; the ui keys point at it (they replace the old
ones). The 0.5 spool (no official art) is re-lettered from the official 0.2 spool so the line icons match.
Must run after extra_icons.py.   python3 -I official_icons_1211.py OUT_DIR"""
import sys, json, glob, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1].rstrip('/') + '/'
R = '/home/claude/raw/Bestfisher/images/official1211/'
man = json.load(open(OUT + 'assets.json'))
items = {}
for f in sorted(glob.glob(R + 'fish-head/*.png')):
    items['fighting-top-UI/' + os.path.basename(f)[:-4]] = Image.open(f).convert('RGBA')
T = R + 'tackle-icons/'
items['tackle-icons/rods/5feet'] = Image.open(T + 'rods/SR.png').convert('RGBA')
items['tackle-icons/lines/0.2'] = Image.open(T + 'lines/0.2.png').convert('RGBA')
items['tackle-icons/lines/0.4'] = Image.open(T + 'lines/0.4.png').convert('RGBA')
items['tackle-icons/floats/small'] = Image.open(T + 'floats/small.png').convert('RGBA')
items['tackle-icons/baits/青荻'] = Image.open(T + 'baits/青荻.png').convert('RGBA')   # 2026-12-16: the bait's own key is 青荻 (金寶螺 is a different bait)
items['lobby/button-pond5'] = Image.open(R + 'button-pond5.png').convert('RGBA')
# 0.5: the official 0.2 spool, its number cleared (each row of the label band takes the spool colour from beside it)
a = np.array(items['tackle-icons/lines/0.2']).astype(float)
x0, x1, y0, y1 = 19, 53, 36, 60
for y in range(y0, y1):
    l = a[y, x0 - 4:x0].mean(0); r = a[y, x1:x1 + 4].mean(0)
    for x in range(x0, x1): t = (x - x0) / (x1 - x0 - 1); a[y, x] = l * (1 - t) + r * t
im = Image.fromarray(a.astype(np.uint8))
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 23)
ImageDraw.Draw(im).text((36, 48), '0.5', font=f, fill=(10, 10, 10), anchor='mm', stroke_width=2, stroke_fill=(255, 255, 255))
items['tackle-icons/lines/0.5'] = im
# pack (shelf rows)
W = 1024; x = y = rh = 0; place = {}
for k, im in items.items():
    if x + im.width > W: x = 0; y += rh + 2; rh = 0
    place[k] = (x, y); x += im.width + 2; rh = max(rh, im.height)
page = Image.new('RGBA', (W, y + rh))
for k, im in items.items(): page.paste(im, place[k])
name = 'img/ui-official2.webp'
if name in man['atlas']: ai = man['atlas'].index(name)
else: man['atlas'].append(name); ai = len(man['atlas']) - 1
man['ui'].pop('tackle-icons/baits/金寶螺', None)   # (an older run stored the 青荻 icon under this key)
for k, im in items.items(): man['ui'][k] = {'a': ai, 'x': place[k][0], 'y': place[k][1], 'w': im.width, 'h': im.height, 's': 1}
page.save(OUT + name, 'WEBP', quality=95, method=6)
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok', len(items), page.size)
