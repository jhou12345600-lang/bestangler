"""官方 2026-12-16 fish-heads.rar：搏魚時上方介面的魚頭。每張都是同一個 151×154 畫布（官方已在畫布裡擺好魚頭的位置），
所以完整保留畫布、不裁切，遊戲用同一個位置、同一個比例畫，每種魚就自然對齊、大小一致。寫入 img/ui-official5.webp。
python3 -I fish_heads_1216.py OUT_DIR"""
import sys, json, glob, os
from PIL import Image
OUT = sys.argv[1].rstrip('/') + '/'
R = '/home/claude/raw/Bestfisher/images/fishheads1216/'
man = json.load(open(OUT + 'assets.json'))
fs = sorted(glob.glob(R + 'fish-UI-head-*.png'))
ims = {}
for f in fs:
    im = Image.open(f).convert('RGBA')
    assert im.size == (151, 154), (f, im.size)
    ims['fighting-top-UI/' + os.path.basename(f)[:-4]] = im
cols = 6; W, H = 151 + 2, 154 + 2
page = Image.new('RGBA', (cols * W, ((len(ims) + cols - 1) // cols) * H))
name = 'img/ui-official5.webp'
if name in man['atlas']: ai = man['atlas'].index(name)
else: man['atlas'].append(name); ai = len(man['atlas']) - 1
for i, (k, im) in enumerate(sorted(ims.items())):
    x, y = (i % cols) * W + 1, (i // cols) * H + 1
    page.paste(im, (x, y))
    man['ui'][k] = {'a': ai, 'x': x, 'y': y, 'w': 151, 'h': 154, 's': 1}
page.save(OUT + name, 'WEBP', quality=95, alpha_quality=100, method=6)
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok', len(ims), page.size)
