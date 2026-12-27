"""官方 2026-12-27 tackle.rar（「我的裝備」新版面：魚餌／浮標／釣線／釣竿分頁、4x3 格子、右側「食物」側欄）→ img/tk-*.webp，寫進 assets.json。
button-food-light.png 原檔損壞（PNG 資料流少了最後一列）：照讀得到的部分載入，最後一列用暗版同一列的外框補上。
bg-mask.png 是整片半透明遮罩，遊戲用 dim() 畫同樣的效果（寬螢幕也蓋得滿），不放。
官方 food.rar（食物圖示 86x86，16 種）→ img/food-1..16.webp（數值表順序；pizza.png = 披薩），取代先前的暫代圖示。
python3 -I tackle_1227.py TACKLE_DIR OUT_DIR [FOOD_DIR]"""
import sys, os, json, numpy as np
from PIL import Image, ImageFile
SRC, OUT = [a.rstrip('/') + '/' for a in sys.argv[1:3]]
man = json.load(open(OUT + 'assets.json'))
def load(n):
    ImageFile.LOAD_TRUNCATED_IMAGES = n == 'button-food-light'
    im = Image.open(SRC + n + '.png'); im.load(); ImageFile.LOAD_TRUNCATED_IMAGES = False
    im = im.convert('RGBA')
    if n == 'button-food-light':
        a = np.asarray(im).copy(); d = np.asarray(Image.open(SRC + 'button-food-dark.png').convert('RGBA'))
        if a[-1, :, 3].max() == 0: a[-1] = d[-1]; a[-1, 0] = a[-2, 0]      # bottom outline row from the dark one (no left border on the light tab)
        im = Image.fromarray(a)
    return im
for n in ['bg', 'lattice', 'blood-board', 'blood', 'button-close'] + [f'button-{c}-{s}' for c in ('bait', 'float', 'line', 'rod', 'food') for s in ('dark', 'light')]:
    im = load(n); key = 'tk-' + n.replace('button-', ''); f = f'img/{key}.webp'
    im.save(OUT + f, 'WEBP', lossless=True, method=6) if im.width * im.height < 20000 else im.save(OUT + f, 'WEBP', quality=92, alpha_quality=100, method=6)
    man['img'][key] = {'f': f, 'w': im.width, 'h': im.height, 's': 1}
    print(key, im.size, os.path.getsize(OUT + f) // 1024, 'KB')
FOOD_NAMES = ['糖果', '餅乾', '土司', '法國麵包', '胡椒餅', '泡麵', '蛋糕', '雞排', 'pizza', '餛飩麵', '豬排飯', '牛肉麵', '牛排', '健體膠囊', '強體丸', '爆體藥']
if len(sys.argv) > 3:
    FD = sys.argv[3].rstrip('/') + '/'
    for i, n in enumerate(FOOD_NAMES, 1):
        im = Image.open(FD + n + '.png').convert('RGBA'); f = f'img/food-{i}.webp'
        im.save(OUT + f, 'WEBP', lossless=True, method=6)
        man['img'][f'food-{i}'] = {'f': f, 'w': 120, 'h': 120, 's': im.width / 120}   # drawn at the same size as before
        print(f'food-{i}', n, im.size, os.path.getsize(OUT + f) // 1024, 'KB')
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
