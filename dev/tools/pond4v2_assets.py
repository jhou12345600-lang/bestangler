"""戰鬥池新版素材（官方 2026-12-04 pond3.rar：河岸背景、水面、岸邊石頭、浪花石岸、水下石頭與沉木）→ OUT/img + OUT/assets.json
The shore strip is made seamless (its last 80 px cross-faded into its first 80 px, tile width 640).
python3 -I pond4v2_assets.py OUT_DIR"""
import sys, json
import numpy as np
from PIL import Image
OUT = sys.argv[1].rstrip('/') + '/'
R = '/home/claude/raw/Bestfisher/images/pond4v2/'
man = json.load(open(OUT + 'assets.json'))
def save(key, im, q=88):
    f = 'img/' + key + '.webp'; im.save(OUT + f, 'WEBP', quality=q, method=5)
    man['img'][key] = {'f': f, 'w': im.width, 'h': im.height, 's': 1}
for key, src in [('p4-top', 'bg-top.png'), ('p4-stone1', 'stone.png'), ('p4-stone2', 'stone2.png'), ('p4-stone3', 'stone3.png'),
                 ('p4-uwrock1', 'underwater1.png'), ('p4-uwrock2', 'underwater2.png'), ('p4-uwwood', 'underwater-wood.png')]:
    save(key, Image.open(R + src).convert('RGBA'))
save('p4-water', Image.open(R + 'bg-water.png').convert('RGB'))
a = np.array(Image.open(R + 'stone-path.png').convert('RGBA')).astype(np.float32)
B = 80; W = a.shape[1] - B
out = a[:, :W].copy(); t = (np.arange(B) / B)[None, :, None]
out[:, :B] = a[:, W:W + B] * (1 - t) + a[:, :B] * t
save('p4-shore', Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)))
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok')
