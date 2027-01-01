"""把 shop_pop_0101.py 做好的圖打包進遊戲：shop-pop（彈窗卷軸）、shop-bg（商店底圖）、tab-<k>(-sel)（分頁按鈕），轉 webp、寫進 assets.json 的 img。
python3 -I pack_shop_0101.py ART_DIR GAME_DIR"""
import sys, json, os
from PIL import Image
ART, G = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
man = json.load(open(G + 'assets.json'))
def put(key, src, q=90):
    im = Image.open(src).convert('RGBA'); f = f'img/{key}.webp'
    im.save(G + f, 'WEBP', quality=q, alpha_quality=100, method=6)
    man['img'][key] = {'f': f, 'w': im.width / 2, 'h': im.height / 2, 's': 2}; print(key, im.size, os.path.getsize(G + f) // 1024, 'KB')
put('shop-pop', ART + 'shop-pop.png', 88)
put('shop-bg', ART + 'shop-bg.png', 90)          # 招牌「商店」＋下方沒有卷軸（說明改在彈窗）
for k in ('bait', 'rod', 'food', 'line', 'float'):
    put('tab-' + k, ART + f'tab-{k}.png', 92); put('tab-' + k + '-sel', ART + f'tab-{k}-sel.png', 92)
json.dump(man, open(G + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
