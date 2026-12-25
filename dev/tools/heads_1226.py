"""官方 2026-12-26 heads.rar：角色頭像（圓形頭像，帽子可超出圓框）與大廳頭像框。
girl1 = 格羅麗亞、girl2 = 張若蘭、girl3 = 藤原香織、man-idle = 強森、oldman-idle = 安東尼；girl-head-panel = 大廳頭像框。
放進 img/head-<id>.webp、img/head-panel.webp（無損），寫進 assets.json 的 img。   python3 -I heads_1226.py SRC_DIR OUT_DIR"""
import sys, os, json
from PIL import Image
SRC, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
MAP = {'giloria': 'heads/girl1.png', 'ruolan': 'heads/girl2.png', 'kaori': 'heads/girl3.png', 'johnson': 'heads/man-idle.png', 'anthony': 'heads/oldman-idle.png'}
man = json.load(open(OUT + 'assets.json'))
def put(key, path):
    im = Image.open(SRC + path).convert('RGBA'); f = 'img/' + key + '.webp'
    im.save(OUT + f, 'WEBP', lossless=True, method=6)
    man['img'][key] = {'f': f, 'w': im.width, 'h': im.height, 's': 1}
    print(key, im.size)
for cid, p in MAP.items(): put('head-' + cid, p)
put('head-panel', 'girl-head-panel.png')
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
