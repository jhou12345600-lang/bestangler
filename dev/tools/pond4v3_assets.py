"""戰鬥池新版素材（官方 2026-12-09 pond4.rar：小鎮河堤遠景、清澈河水連堤邊浪花、水泥堤岸、救生圈木樁、爬梯扶手、堤邊綠葉）
→ OUT/img + OUT/assets.json. The far strip and the quay are made seamless (their ends cross-faded).
python3 -I pond4v3_assets.py OUT_DIR"""
import sys, json
import numpy as np
from PIL import Image
OUT = sys.argv[1].rstrip('/') + '/'
R = '/home/claude/raw/Bestfisher/images/pond4v3/'
man = json.load(open(OUT + 'assets.json'))
def save(key, im, q=88):
    f = 'img/' + key + '.webp'; im.save(OUT + f, 'WEBP', quality=q, method=5)
    man['img'][key] = {'f': f, 'w': im.width, 'h': im.height, 's': 1}
def seamless(a, B):
    a = a.astype(np.float32); W = a.shape[1] - B
    out = a[:, :W].copy(); t = (np.arange(B) / B)[None, :, None]
    out[:, :B] = a[:, W:W + B] * (1 - t) + a[:, :B] * t
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
save('p4-top', seamless(np.array(Image.open(R + 'bg-top.png').convert('RGBA')), 60))
# the water texture's first rows are half transparent: lay them on the river colour
w = Image.open(R + 'bg-water.png').convert('RGBA'); w = w.crop((1, 0, w.width - 1, w.height))   # its outer columns are empty
base = Image.new('RGBA', w.size, (52, 150, 160, 255)); base.alpha_composite(w)
save('p4-water', base.convert('RGB'))
save('p4-path', seamless(np.array(Image.open(R + 'path.png').convert('RGBA')), 60))
for key, src in [('p4-buoy', 'Lifebuoy.png'), ('p4-leaf', 'leafs.png'), ('p4-pipe1', 'Water Pipe.png'), ('p4-pipe2', 'Water Pipe2.png')]:
    save(key, Image.open(R + src).convert('RGBA'))
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok')
