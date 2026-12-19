"""官方 2026-12-19 select.rar：選擇新角色畫面。
選角卡、選中框、標題、確認鈕打包成 img/ui-select.webp（ui 鍵 select/…，原尺寸 = 720 設計座標）；
背景 bg.jpg → img/select-bg.webp；五位角色的圓形頭像從選角卡臉部裁切（2 倍、銳化）→ select/head-<id>。
python3 -I select_1219.py OUT_DIR"""
import sys, json, os
from PIL import Image, ImageFilter
OUT = sys.argv[1].rstrip('/') + '/'
R = "/home/claude/raw/Bestfisher/images/select1219/"   # character-2.png: GILORIA → GLORIA (user 2026-12-19), the original kept as character-2.orig.png
man = json.load(open(OUT + 'assets.json'))

pieces = {}
for f in ['title', 'button-ok', 'button-ok-press'] + [f'character-{i}{s}' for i in range(1, 6) for s in ('', '-selected')]:
    pieces['select/' + f] = (Image.open(R + f + '.png').convert('RGBA'), 1)

# 頭像：臉的中心（選角卡座標）與裁切邊長，見 select1219 卡片
FACES = {'johnson': (1, 116, 92, 124), 'giloria': (2, 163, 98, 124), 'anthony': (3, 122, 92, 124),
         'ruolan': (4, 140, 98, 124), 'kaori': (5, 109, 104, 124)}
for cid, (n, cx, cy, sz) in FACES.items():
    card = Image.open(R + f'character-{n}.png').convert('RGBA')
    box = (cx - sz // 2, cy - sz // 2, cx + sz // 2, cy + sz // 2)
    im = card.crop(box).resize((sz * 2, sz * 2), Image.LANCZOS)
    rgb = im.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1.4, percent=55, threshold=2))
    rgb.putalpha(im.getchannel('A'))
    pieces['select/head-' + cid] = (rgb, 2)

# shelf packing
order = sorted(pieces.items(), key=lambda kv: -kv[1][0].height)
W = 2048; x = y = rowh = 0; pos = {}
for k, (im, s) in order:
    if x + im.width + 2 > W: x = 0; y += rowh + 2; rowh = 0
    pos[k] = (x + 1, y + 1); x += im.width + 2; rowh = max(rowh, im.height)
page = Image.new('RGBA', (W, y + rowh + 2))
name = 'img/ui-select.webp'
if name in man['atlas']: ai = man['atlas'].index(name)
else: man['atlas'].append(name); ai = len(man['atlas']) - 1
for k, (im, s) in pieces.items():
    px, py = pos[k]; page.paste(im, (px, py))
    man['ui'][k] = {'a': ai, 'x': px, 'y': py, 'w': im.width, 'h': im.height, 's': s}
page.save(OUT + name, 'WEBP', quality=94, alpha_quality=100, method=6)

bg = Image.open(R + 'bg.jpg').convert('RGB')
bg.save(OUT + 'img/select-bg.webp', 'WEBP', quality=88, method=6)
man['img']['select-bg'] = {'f': 'img/select-bg.webp', 'w': bg.width, 'h': bg.height, 's': 1}
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('select ok', len(pieces), page.size)
