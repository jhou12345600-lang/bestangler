"""官方 2026-12-14 Perspective_Lens.rar：透視鏡（等魚時放大看浮標的視窗：金色外框、水面底圖、每種浮標的大圖）、
小物浮標的水面圖、以及新版浮標圖示。Written to img/ui-official3.webp (+ img/lens-wave.webp); the ui keys replace
the old icons. Must run after official_icons_1211.py.   python3 -I lens_1214.py OUT_DIR"""
import sys, json
from PIL import Image
OUT = sys.argv[1].rstrip('/') + '/'
R = '/home/claude/raw/Bestfisher/images/lens1214/'
man = json.load(open(OUT + 'assets.json'))
items = {}
for k in ['ball', 'big-ball', 'big-long', 'feeling', 'long', 'short', 'small']:
    items['tackle-icons/floats/' + k] = (Image.open(R + 'floats/' + k + '.png').convert('RGBA'), 1)
items['fishing/float-small'] = (Image.open(R + 'float-small.png').convert('RGBA'), 1)
items['lens/frame'] = (Image.open(R + 'Perspective_Lens_frame.png').convert('RGBA'), 1)
# lens art for each float (file names in the rar → our float keys)
for k, f in [('ball', 'small-ball'), ('short', 'short'), ('long', 'long'), ('feeling', 'hight-long'), ('big-ball', 'big-ball'), ('big-long', 'big-long'), ('small', 'small')]:
    items['lens/float-' + k] = (Image.open(R + 'Perspective_Lens_' + f + '.png').convert('RGBA'), 1)
W = 1024; x = y = rh = 0; place = {}
for k, (im, s) in items.items():
    if x + im.width > W: x = 0; y += rh + 2; rh = 0
    place[k] = (x, y); x += im.width + 2; rh = max(rh, im.height)
page = Image.new('RGBA', (W, y + rh))
for k, (im, s) in items.items(): page.paste(im, place[k])
name = 'img/ui-official3.webp'
if name in man['atlas']: ai = man['atlas'].index(name)
else: man['atlas'].append(name); ai = len(man['atlas']) - 1
for k, (im, s) in items.items(): man['ui'][k] = {'a': ai, 'x': place[k][0], 'y': place[k][1], 'w': im.width, 'h': im.height, 's': s}
page.save(OUT + name, 'WEBP', quality=95, method=6)
# 2026-12-15: the water drifts sideways in the lens, so the picture must join with itself. The last B px are blended
# into the first B px (a smooth cross-fade inside that band only, the rest is untouched), giving a tile T = W - B wide
# that repeats without a line; the file holds the tile plus a copy of its start, so the game draws one piece per frame.
import numpy as np
src = np.asarray(Image.open(R + 'Perspective_Lens_wave.png').convert('RGB')).astype(np.float32)
Hh, Ww = src.shape[:2]; B = 140; T = Ww - B
tile = src[:, :T].copy()
t = np.linspace(0, 1, B, dtype=np.float32); t = t * t * (3 - 2 * t)          # smoothstep
tile[:, :B] = src[:, T:T + B] * (1 - t)[None, :, None] + src[:, :B] * t[None, :, None]
PAD = 640
ext = np.concatenate([tile] + [tile] * (PAD // T + 1), axis=1)[:, :T + PAD]
wv = Image.fromarray(np.clip(ext + .5, 0, 255).astype(np.uint8))
wv.save(OUT + 'img/lens-wave.webp', 'WEBP', quality=90, method=6)
man['img']['lens-wave'] = {'f': 'img/lens-wave.webp', 'w': wv.width, 'h': wv.height, 's': 1, 'tile': T}
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok', len(items), page.size)
