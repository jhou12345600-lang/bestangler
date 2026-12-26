"""官方 2026-12-26 card.rar（角色簡介卡）＋數值表「裝備-食物」的圖示、商店「食物」分頁按鈕 → img/*.webp，寫進 assets.json 的 img。
card.rar：card.png（卡框）、character-<角色>.jpg（立繪 546x536）、name-<角色>-tw.png（名牌）、button-ok／back(-press).png；
「角色簡介」標題從官方示意圖（bg.jpg 上疊圖）用背景相減取出（title-intro.png）。背景 bg.jpg 與選角畫面的 select-bg 相同，不另外放。
python3 -I stamina_1226.py CARD_DIR ART_DIR OUT_DIR   （ART_DIR：title-intro.png、food-1..16.png、label-food(-selected).png）"""
import sys, os, json
from PIL import Image
CARD, ART, OUT = [a.rstrip('/') + '/' for a in sys.argv[1:4]]
man = json.load(open(OUT + 'assets.json'))
IDS = {'johnson': 'johnson', 'giloria': 'gloria', 'anthony': 'anthony', 'ruolan': 'ruolan', 'kaori': 'kaori'}
def put(key, path, s=1, q=90, lossless=False):
    im = Image.open(path); alpha = im.mode in ('RGBA', 'LA', 'P'); im = im.convert('RGBA' if alpha else 'RGB'); f = 'img/' + key + '.webp'
    kw = {'lossless': True} if lossless else {'quality': q, **({'alpha_quality': 100} if alpha else {})}
    im.save(OUT + f, 'WEBP', method=6, **kw)
    man['img'][key] = {'f': f, 'w': im.width / s, 'h': im.height / s, 's': s}
    print(key, im.size, os.path.getsize(OUT + f) // 1024, 'KB')
put('card-frame', CARD + 'card.png', q=92)
for cid, n in IDS.items():
    put('card-' + cid, CARD + f'character-{n}.jpg', q=88)
    put('card-name-' + cid, CARD + f'name-{n}-tw.png', lossless=True)
for b in ('ok', 'ok-press', 'back', 'back-press'): put('card-btn-' + b, CARD + f'button-{b}.png', lossless=True)
put('title-intro', ART + 'title-intro.png', q=92)
for i in range(1, 17): put(f'food-{i}', ART + f'food-{i}.png', s=2, q=90)
put('label-food', ART + 'label-food.png', s=2, q=92); put('label-food-selected', ART + 'label-food-selected.png', s=2, q=92)
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
